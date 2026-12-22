"""Known-bug regression corpus, run differentially.

Each case is a classic Solana account-validation failure class,
modeled twice: a buggy handler that skips the check and a fixed
handler that does it. The corpus passes only if the buggy version
violates the invariant on generated attacks and the fixed version
rejects every one. If a future model edit makes the buggy version
look safe, the corpus fails loudly. That is the point.

Classes: missing signer, owner substitution, PDA seed
substitution, CPI target substitution, unchecked amount wrap.
Local models only; no validator, no deployed program.
"""
import random

PROGRAM = "Prog1111111111111111111111111111111111111"
TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"


def _acct(owner=PROGRAM, signer=False, authority="alice", balance=100,
          seeds=("vault", "alice")):
    return {"owner": owner, "signer": signer, "authority": authority,
            "balance": balance, "seeds": seeds}


def _case_signer(attack, fixed):
    acct = _acct(signer=not attack)
    if fixed and not acct["signer"]:
        return "rejected"
    acct["balance"] = 0
    return "drained" if attack else "ok"


def _case_owner(attack, fixed):
    acct = _acct(owner="AttackerProgram" if attack else PROGRAM)
    if fixed and acct["owner"] != PROGRAM:
        return "rejected"
    return "accepted-foreign-account" if attack else "ok"


def _case_pda(attack, fixed):
    # attack: pass bob's vault PDA where alice's is expected
    expected = ("vault", "alice")
    got = ("vault", "bob") if attack else expected
    if fixed and got != expected:
        return "rejected"
    return "mutated-wrong-vault" if attack else "ok"


def _case_cpi(attack, fixed):
    target = "FakeTokenProgram" if attack else TOKEN_PROGRAM
    if fixed and target != TOKEN_PROGRAM:
        return "rejected"
    return "cpi-to-attacker-program" if attack else "ok"


def _case_wrap(attack, fixed):
    amount = 2**64 - 1 if attack else 10
    total = 100 + amount
    if fixed and total >= 2**64:
        return "rejected"
    return "wrapped" if total >= 2**64 else "ok"


CASES = [
    ("missing-signer", _case_signer,
     "withdraw requires authority signature"),
    ("owner-substitution", _case_owner,
     "account owner is this program"),
    ("pda-seed-substitution", _case_pda,
     "vault PDA seeds bind the expected authority"),
    ("cpi-target-substitution", _case_cpi,
     "CPI target is the expected program id"),
    ("unchecked-amount-wrap", _case_wrap,
     "amount arithmetic is checked, no u64 wrap"),
]
SAFE = {"rejected", "ok"}


def run_corpus(trials_per_case=200, seed=7):
    rng = random.Random(seed)
    results = []
    for name, handler, invariant in CASES:
        buggy_violations = fixed_violations = attacks = 0
        for _ in range(trials_per_case):
            attack = rng.random() < 0.5
            attacks += attack
            if handler(attack, fixed=False) not in SAFE:
                buggy_violations += 1
            if handler(attack, fixed=True) not in SAFE:
                fixed_violations += 1
        results.append({
            "case": name, "invariant": invariant,
            "trials": trials_per_case, "attacks": attacks,
            "buggy_violations": buggy_violations,
            "fixed_violations": fixed_violations,
            "ok": buggy_violations > 0 and fixed_violations == 0})
    return {"cases": results,
            "ok": all(r["ok"] for r in results),
            "note": "buggy must fail, fixed must reject; local "
                    "models, not validator execution"}
