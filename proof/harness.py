"""Local account harness for the Proof seat vault.

Original to this repo. This runs the vault's instruction rules
against a small account store with the checks a real program must
make — signer present, account owned by the program, vault account
is the derived one and not a substitute, shares never overdrawn —
then reads the result against the Lean model's mirror on generated
sequences, and fires the attack cases on purpose.

Honest scope: this is a local account harness, not a validator.
It does not execute BPF bytecode and does not prove anything
about a deployed program; the bytecode tie (proof/chain.py) is
what connects a report card to live bytes. If a local validator
binary is present it is named in the output; its absence is
named too, never hidden.
"""
import hashlib
import random
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from proofseat import model_run  # noqa: E402

PROGRAM_ID = "MeridianProofVault111111111111111111111111"


def derive_vault(owner):
    """Stand-in derivation: one vault address per owner, no other
    address is accepted for that owner."""
    digest = hashlib.sha256(
        ("vault|" + PROGRAM_ID + "|" + str(owner)).encode()).hexdigest()
    return "vault-" + digest[:24]


class Refused(Exception):
    pass


class AccountStore:
    def __init__(self):
        self.accounts = {}  # address -> {owner_program, pooled, shares}

    def open_vault(self, owner):
        addr = derive_vault(owner)
        self.accounts[addr] = {"owner_program": PROGRAM_ID,
                               "pooled": 0, "shares": {}}
        return addr

    def _vault(self, addr, owner, signer):
        if signer != owner:
            raise Refused("signer is not the owner")
        if addr != derive_vault(owner):
            raise Refused("substitute account: not the derived vault")
        acct = self.accounts.get(addr)
        if acct is None:
            raise Refused("vault account does not exist")
        if acct["owner_program"] != PROGRAM_ID:
            raise Refused("account not owned by the program")
        return acct

    def deposit(self, addr, owner, amount, signer=None):
        acct = self._vault(addr, owner, owner if signer is None else signer)
        if amount < 0:
            raise Refused("negative amount")
        acct["pooled"] += amount
        acct["shares"][owner] = acct["shares"].get(owner, 0) + amount
        return acct["pooled"]

    def withdraw(self, addr, owner, amount, signer=None):
        acct = self._vault(addr, owner, owner if signer is None else signer)
        if amount < 0:
            raise Refused("negative amount")
        if amount > acct["shares"].get(owner, 0):
            raise Refused("withdrawal over shares")
        if amount > acct["pooled"]:
            raise Refused("withdrawal over pool")
        acct["pooled"] -= amount
        acct["shares"][owner] = acct["shares"].get(owner, 0) - amount
        return acct["pooled"]

    def state(self):
        pooled = sum(a["pooled"] for a in self.accounts.values())
        shares = {}
        for a in self.accounts.values():
            for k, v in a["shares"].items():
                if v:
                    shares[k] = shares.get(k, 0) + v
        return pooled, shares


def run_sequences(rounds=2000, seed=20261221):
    """Generated sequences through the harness vs the model mirror.

    Owners are shared across vaults in the model (one pool), so the
    harness opens one vault per owner and totals are compared —
    the same totals the Lean statements talk about.
    """
    rng = random.Random(seed)
    for r in range(rounds):
        ops = [(rng.choice(["deposit", "withdraw"]), rng.randrange(4),
                rng.randrange(0, 300)) for _ in range(rng.randrange(1, 25))]
        store = AccountStore()
        addrs = {o: store.open_vault(o) for o in range(4)}
        for kind, owner, amount in ops:
            try:
                getattr(store, kind)(addrs[owner], owner, amount)
            except Refused:
                pass  # refused withdrawal: state unchanged, as modelled
        if store.state() != model_run(ops):
            return {"rounds": r + 1, "agree": False, "ops": ops,
                    "harness": store.state(), "model": model_run(ops)}
    return {"rounds": rounds, "agree": True}


def attack_cases():
    """Each attack must be refused and leave state untouched."""
    out = []
    store = AccountStore()
    addr = store.open_vault("alice")
    store.deposit(addr, "alice", 100)
    attacks = [
        ("wrong signer withdraws",
         lambda: store.withdraw(addr, "alice", 50, signer="mallory")),
        ("substitute vault account",
         lambda: store.withdraw("vault-forged", "alice", 50)),
        ("over-share withdrawal",
         lambda: store.withdraw(addr, "alice", 101)),
        ("negative deposit",
         lambda: store.deposit(addr, "alice", -5)),
    ]
    # foreign-owned account at the derived address
    store2 = AccountStore()
    addr2 = store2.open_vault("bob")
    store2.accounts[addr2]["owner_program"] = "SomeOtherProgram"
    attacks.append(("foreign-owned account",
                    lambda: store2.deposit(addr2, "bob", 10)))
    for name, fn in attacks:
        before = store.state()
        try:
            fn()
            out.append({"attack": name, "refused": False})
        except Refused as e:
            out.append({"attack": name, "refused": True, "why": str(e),
                        "state_unchanged": store.state() == before})
    return out


def harness_report(rounds=2000):
    validator = shutil.which("solana-test-validator")
    return {
        "kind": "local account harness",
        "validator_binary": validator,
        "validator_note": ("local validator present" if validator else
                           "no local validator on this machine; this "
                           "run executes instruction rules against an "
                           "account store, not BPF bytecode"),
        "sequences": run_sequences(rounds),
        "attacks": attack_cases(),
        "unchecked": ["BPF bytecode execution",
                      "compute-unit cost on chain",
                      "runtime account-loading rules (rent, "
                      "writable/signer flags from a real transaction)"],
        "not_an_audit": True,
    }
