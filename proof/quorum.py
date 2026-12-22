"""Checker quorum: matching signed receipts, or a named disagreement.

Original to this repo. One checker is a claim. Here N checkers
each run the same statement independently and sign their receipt
with their own Ed25519 key; a verdict stands only when a quorum
of distinct keys agree on statement hash + verdict + escape
audit. Anyone can re-verify the bundle offline. A checker that
disagrees is printed, not dropped.

Honest scope: distinct keys on one machine are not distinct
operators. This is the receipt format and tally a provider
network would use; it does not prove independence.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from checker import check

from router.voucher import SessionKey

DOMAIN = "meridian-checker-receipt/1"


def _message(receipt):
    return (
        f"{DOMAIN}\nchecker={receipt['checker']}\n"
        f"statement={receipt['statement_sha256']}\n"
        f"verdict={receipt['verdict']}\n"
        f"escapes={len(receipt.get('escapes') or [])}"
    ).encode()


class Checker:
    def __init__(self, name, key=None):
        self.name = name
        self.key = key or SessionKey()

    def run(self, source):
        receipt = check(source)
        receipt["checker"] = self.name
        receipt["public_key_hex"] = self.key.public_hex()
        receipt["signature_hex"] = self.key.sign(_message(receipt)).hex()
        return receipt


def verify_receipt(receipt):
    try:
        return SessionKey.verify(
            receipt["public_key_hex"], _message(receipt),
            bytes.fromhex(receipt["signature_hex"]))
    except (KeyError, TypeError, ValueError, AttributeError):
        # malformed/untrusted receipt is not a valid receipt
        return False


def quorum(source, checkers, needed=None):
    """Run every checker; verdict needs `needed` agreeing keys."""
    receipts = [c.run(source) for c in checkers]
    return tally(receipts, needed)


def tally(receipts, needed=None):
    if needed is None:
        needed = len(receipts) // 2 + 1
    valid = [r for r in receipts if verify_receipt(r)]
    forged = [r.get("checker") for r in receipts if not verify_receipt(r)]
    groups = {}
    for r in valid:
        key = (r["statement_sha256"], r["verdict"],
               len(r.get("escapes") or []))
        groups.setdefault(key, []).append(r)
    best_key, best = None, []
    for key, group in groups.items():
        distinct = {r["public_key_hex"] for r in group}
        if len(distinct) > len({r["public_key_hex"] for r in best}):
            best_key, best = key, group
    agreeing = len({r["public_key_hex"] for r in best})
    dissent = [{"checker": r["checker"], "verdict": r["verdict"]}
               for r in valid if r not in best]
    verdict = best_key[1] if best_key and agreeing >= needed else "no-quorum"
    return {
        "verdict": verdict,
        "statement_sha256": best_key[0] if best_key else None,
        "agreeing_checkers": agreeing,
        "needed": needed,
        "dissent": dissent,
        "forged_or_unsigned": forged,
        "receipts": receipts,
        "bundle_sha256": hashlib.sha256(
            json.dumps(receipts, sort_keys=True, default=str)
            .encode()).hexdigest(),
        "trust_note": "distinct keys are not distinct operators; "
                      "re-run the statement yourself",
    }
