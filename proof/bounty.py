"""Proof bounties on the voucher rail — no real money moves.

Original to this repo. A bounty is funded by opening a voucher
tab for the bounty amount. A claimant releases it only with a
checker-quorum bundle: quorum verdict accepted, statement hash
matching the bounty, no escapes. Release settles the tab to the
claimant; expiry refunds the poster. Every step is a signed,
hash-chained tab receipt, so neither side can rewrite it.

Honest scope: tabs are records until the settlement program is
deployed and funded. This is the money path's shape, exercised
end to end, with zero real funds at risk.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from meridian.tab import Tab  # noqa: E402


class BountyRefused(Exception):
    pass


class FundedBounty:
    def __init__(self, statement_sha256, micro_usd, poster="poster"):
        self.statement = statement_sha256
        self.micro_usd = micro_usd
        self.poster = poster
        self.tab = Tab(provider="bounty-escrow",
                       deposit_micro_usd=micro_usd)
        self.state = "open"
        self.claimant = None
        self.payout_micro_usd = 0
        self.refund_micro_usd = 0

    def claim(self, claimant, bundle):
        if self.state != "open":
            raise BountyRefused("bounty is not open")
        if bundle.get("statement_sha256") != self.statement:
            raise BountyRefused("quorum bundle names another statement")
        if bundle.get("verdict") != "accepted":
            raise BountyRefused("quorum did not accept the proof")
        for r in bundle.get("receipts", []):
            if r.get("escapes"):
                raise BountyRefused("escape found in a quorum receipt")
        receipt = self.tab.charge("proof-bounty", self.micro_usd)
        self.payout_micro_usd = self.tab.settle(receipt)
        self.state, self.claimant = "released", claimant
        return self.payout_micro_usd

    def expire(self):
        if self.state != "open":
            return 0
        self.refund_micro_usd = self.tab.refund()
        self.state = "refunded"
        return self.refund_micro_usd

    def audit(self):
        return {"state": self.state, "claimant": self.claimant,
                "payout_micro_usd": self.payout_micro_usd,
                "refund_micro_usd": self.refund_micro_usd,
                "tab": self.tab.audit(),
                "real_money_moved": False}
