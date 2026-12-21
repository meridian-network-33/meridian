"""Executable mirror of proof/Settlement.lean.

Original to this repo. The Lean spec says: a voucher is honoured
only inside an open channel and only up to the cap; a closed
channel refuses everything; spent never goes backwards. This
module is that spec made runnable, plus the parts a program
needs around it — open with a deposit cap, settle by cumulative
total with a replay nonce, close refunds the unspent remainder.

The on-chain program source lives in proof/settlement-program/.
It is not deployed, holds no funds, and has not been compiled
with the Solana toolchain on this machine; this mirror is what
the tests exercise, and the report card says exactly that.
"""


class SettlementRefused(Exception):
    pass


class Channel:
    def __init__(self, payer, provider, cap_micro_usd):
        if cap_micro_usd <= 0:
            raise SettlementRefused("cap must be positive")
        self.payer = payer
        self.provider = provider
        self.cap = cap_micro_usd
        self.spent = 0
        self.open_ = True
        self.last_nonce = 0
        self.paid_out = 0
        self.refunded = 0

    def settle(self, cumulative_micro_usd, nonce):
        """Pay the provider up to a signed cumulative total.

        Mirrors the Lean `settle`: refused (state unchanged) when
        closed or over cap. Replay of an old nonce pays nothing.
        """
        if nonce <= self.last_nonce:
            return 0
        if not self.open_:
            raise SettlementRefused("channel closed")
        if cumulative_micro_usd < self.spent:
            raise SettlementRefused("cumulative total went backwards")
        if cumulative_micro_usd > self.cap:
            raise SettlementRefused("settle over cap")
        payout = cumulative_micro_usd - self.spent
        self.spent = cumulative_micro_usd
        self.paid_out += payout
        self.last_nonce = nonce
        return payout

    def close(self):
        """Close and refund the unspent remainder to the payer."""
        if not self.open_:
            return 0
        self.open_ = False
        self.refunded = self.cap - self.spent
        return self.refunded

    def state(self):
        return {"cap": self.cap, "spent": self.spent,
                "open": self.open_, "paid_out": self.paid_out,
                "refunded": self.refunded,
                "conservation": self.paid_out + self.refunded
                + (self.cap - self.spent if self.open_ else 0)}


def spec_properties(rounds=2000, seed=20261221):
    """The Lean statements, exercised on generated channels."""
    import random
    rng = random.Random(seed)
    for _ in range(rounds):
        cap = rng.randrange(1, 100000)
        ch = Channel("payer", "provider", cap)
        nonce = 0
        for _ in range(rng.randrange(1, 20)):
            nonce += 1
            total = rng.randrange(0, cap * 2)
            before = ch.spent
            try:
                ch.settle(total, nonce)
            except SettlementRefused:
                assert ch.spent == before, "refused settle moved spent"
            assert ch.spent <= cap, "spent over cap"
            assert ch.spent >= before, "spent went backwards"
            if rng.random() < 0.1:
                refund = ch.close()
                assert refund == cap - ch.spent
                try:
                    ch.settle(cap, nonce + 1)
                    raise AssertionError("closed channel settled")
                except SettlementRefused:
                    pass
                break
        assert ch.state()["conservation"] == cap
    return {"rounds": rounds, "properties_hold": True,
            "statements": ["settle never over cap",
                           "closed channel refused",
                           "close then settle refused",
                           "spent monotone",
                           "paid + refunded + remaining = cap"]}
