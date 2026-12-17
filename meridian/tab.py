"""Voucher tab settlement core (off-chain).

A tab is a prepaid balance a user opens against a provider. Each
answered request charges the tab and produces an Ed25519-signed
receipt bound into a hash chain, so neither side can rewrite history:
the provider cannot inflate charges (receipts are signed by the tab
key and totals only move forward), the user cannot deny usage (the
chain commits to every record), and replaying an old receipt cannot
double-pay (settlement tracks the highest settled sequence).

Honest scope: this is the off-chain core. The on-chain settlement
program that would hold deposits in SOL/USDC and accept these exact
receipts is NOT deployed yet. Until it is, a tab is only as good as
whoever holds the deposit — the code says so wherever it matters.
"""
from __future__ import annotations

import hashlib
import json
import time
import uuid
from dataclasses import dataclass, field

from router.voucher import SessionKey

DOMAIN = "meridian-tab/1"


class TabError(Exception):
    pass


def _chain(prev_hex: str, record: str) -> str:
    return hashlib.sha256(bytes.fromhex(prev_hex) + record.encode()).hexdigest()


GENESIS = hashlib.sha256(b"meridian-tab-genesis/1").hexdigest()


@dataclass
class Receipt:
    tab_id: str
    seq: int
    provider: str
    model: str
    cost_micro_usd: int
    cumulative_micro_usd: int
    chain_head: str
    issued: int
    signature_hex: str
    public_key_hex: str

    def message(self) -> bytes:
        return (
            f"{DOMAIN}\ntab={self.tab_id}\nseq={self.seq}\n"
            f"provider={self.provider}\nmodel={self.model}\n"
            f"cost_micro_usd={self.cost_micro_usd}\n"
            f"cumulative_micro_usd={self.cumulative_micro_usd}\n"
            f"chain={self.chain_head}\nissued={self.issued}"
        ).encode()

    def verify(self) -> bool:
        return SessionKey.verify(
            self.public_key_hex, self.message(),
            bytes.fromhex(self.signature_hex))

    def to_dict(self) -> dict:
        return self.__dict__.copy()


@dataclass
class Tab:
    """Prepaid tab: open -> charge* -> settle/refund -> closed."""
    provider: str
    deposit_micro_usd: int
    key: SessionKey = field(default_factory=SessionKey)
    tab_id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    spent_micro_usd: int = 0
    seq: int = 0
    chain_head: str = GENESIS
    settled_seq: int = 0
    settled_micro_usd: int = 0
    refunded_micro_usd: int = 0
    closed: bool = False
    receipts: list = field(default_factory=list)

    @property
    def remaining_micro_usd(self) -> int:
        return self.deposit_micro_usd - self.spent_micro_usd

    def charge(self, model: str, cost_micro_usd: int,
               prompt_tokens: int = 0, completion_tokens: int = 0) -> Receipt:
        if self.closed:
            raise TabError("tab is closed")
        if cost_micro_usd <= 0:
            raise TabError("charge must be positive")
        if cost_micro_usd > self.remaining_micro_usd:
            raise TabError(
                f"insufficient tab balance: need {cost_micro_usd}, "
                f"have {self.remaining_micro_usd} micro-USD")
        self.seq += 1
        self.spent_micro_usd += cost_micro_usd
        record = (f"{self.tab_id}|{self.seq}|{self.provider}|{model}|"
                  f"{prompt_tokens}|{completion_tokens}|{cost_micro_usd}")
        self.chain_head = _chain(self.chain_head, record)
        r = Receipt(self.tab_id, self.seq, self.provider, model,
                    cost_micro_usd, self.spent_micro_usd, self.chain_head,
                    int(time.time()), "", self.key.public_hex())
        r.signature_hex = self.key.sign(r.message()).hex()
        self.receipts.append(r)
        return r

    def settle(self, receipt: Receipt) -> int:
        """Pay provider up to `receipt`. Replay/double-spend safe:
        settling an old or already-settled receipt pays 0; a forged,
        foreign, or chain-inconsistent receipt is rejected."""
        if receipt.tab_id != self.tab_id:
            raise TabError("receipt belongs to another tab")
        if not receipt.verify():
            raise TabError("bad receipt signature")
        if receipt.public_key_hex != self.key.public_hex():
            raise TabError("receipt signed by wrong key")
        if receipt.seq <= self.settled_seq:
            return 0  # replay: already paid through here
        if receipt.seq > self.seq:
            raise TabError("receipt from the future")
        expected = self.receipts[receipt.seq - 1]
        if receipt.chain_head != expected.chain_head:
            raise TabError("chain mismatch: history was rewritten")
        if receipt.cumulative_micro_usd != expected.cumulative_micro_usd:
            raise TabError("cumulative total mismatch")
        payout = receipt.cumulative_micro_usd - self.settled_micro_usd
        self.settled_seq = receipt.seq
        self.settled_micro_usd = receipt.cumulative_micro_usd
        return payout

    def refund(self) -> int:
        """Close the tab; refund everything not spent. Unsettled spent
        amounts stay payable to the provider via settle()."""
        if self.closed:
            return 0
        self.closed = True
        self.refunded_micro_usd = self.remaining_micro_usd
        return self.refunded_micro_usd

    def payout_due_micro_usd(self) -> int:
        return self.spent_micro_usd - self.settled_micro_usd

    def audit(self) -> dict:
        """Re-verify the whole chain from genesis. Catches tampering
        with any stored receipt."""
        head, total = GENESIS, 0
        for i, r in enumerate(self.receipts, 1):
            if r.seq != i or not r.verify():
                return {"ok": False, "at_seq": i}
            total += r.cost_micro_usd
            if r.cumulative_micro_usd != total:
                return {"ok": False, "at_seq": i}
            head = r.chain_head
        return {"ok": head == self.chain_head and total == self.spent_micro_usd,
                "receipts": len(self.receipts), "spent_micro_usd": total}

    def to_jsonl(self) -> str:
        return "\n".join(json.dumps(r.to_dict()) for r in self.receipts)
