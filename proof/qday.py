"""Quantum-migration readiness checks — original to this repo.

Four small, honest tools for a Solana program facing a signature
migration. Nothing here claims a scheme is live when it is a
target, and nothing here is an audit:

  txsize     will this transaction still fit when its signers move
             to a post-quantum scheme? Sizes are the published
             FIPS 204 parameter sizes; limits are labelled
             live / target / draft, never blurred.
  witness    what does the signature bulk cost, under a convex
             price that makes each extra signer dearer than the
             last — so bloat pays for itself. Repeated public
             keys are counted once: dedup is an invariant, not
             a discount you can farm by repeating a key.
  finality   a two-epoch stake threshold check: a block counts
             only if the same signers clear the bar in its epoch
             and the next, and a missing epoch breaks the chain
             instead of being skipped over.
  readiness  a per-program report card: which keys can still
             change it, whether a recovery key was registered
             while the old scheme was trusted, and what is
             unchecked. Recovery registered late is no recovery:
             after a cutover there is no trusted way to prove
             the old key was yours.

Read-only. No keys, no signing, no transactions.
"""
import math

# Published sizes (bytes). Ed25519: 32-byte key + 64-byte signature,
# 65 with the type tag a typed witness carries. ML-DSA-44 (FIPS 204):
# 1,312-byte public key, 2,420-byte signature. SLH-DSA-128s witness
# is roughly 8,062 bytes all-in — the scheme that breaks small caps.
SCHEMES = {
    "ed25519": {"pubkey": 32, "signature": 64, "witness": 65,
                "status": "live today"},
    "ml-dsa-44": {"pubkey": 1312, "signature": 2420,
                  "witness": 1312 + 2420 + 2,
                  "status": "target — native signing targeted "
                            "Feb 2027, not protocol-live"},
    "slh-dsa-128s": {"pubkey": 32, "signature": 7856,
                     "witness": 8062,
                     "status": "draft recovery scheme, not live"},
}

# Transaction size caps, labelled by how real each one is.
LIMITS = [
    (1232, "live", "current packet cap"),
    (8192, "target", "larger transactions targeted Jan 2027"),
    (12288, "draft", "12 KiB cap proposed, not adopted"),
]


def txsize(body_bytes, signers):
    """Fit check: body + one witness per distinct signer.

    signers: one scheme name per signer key.
    """
    if body_bytes < 0:
        raise ValueError("body_bytes cannot be negative")
    for s in signers:
        if s not in SCHEMES:
            raise ValueError(f"unknown scheme: {s}")
    # one entry per signer; same scheme, different keys, each pays
    witness = sum(SCHEMES[s]["witness"] for s in signers)
    total = body_bytes + witness
    fits = [{"limit": lim, "status": st, "label": lab,
             "fits": total <= lim, "headroom": lim - total}
            for lim, st, lab in LIMITS]
    return {"body_bytes": body_bytes, "signers": list(signers),
            "witness_bytes": witness, "total_bytes": total,
            "fits": fits,
            "note": "witness = pubkey + signature + tag per signer; "
                    "a registered key carried on chain instead of "
                    "in the transaction would shrink this — that "
                    "registration is a target, not live"}


def witness_cost(pubkeys):
    """Convex price for signature bulk, in abstract fee units.

    pubkeys: list of (key_id, scheme). The same key_id repeated
    counts once. Cost is quadratic in excess bytes over the
    classical baseline, scaled per 64-byte block, so the second
    post-quantum signer costs more than the first and flooding
    a slot with bulk witnesses gets expensive fast. This is a
    pricing model to prove properties about, not a fee schedule
    anyone has adopted.
    """
    seen, excess = {}, 0
    for key_id, scheme in pubkeys:
        if scheme not in SCHEMES:
            raise ValueError(f"unknown scheme: {scheme}")
        if key_id in seen:
            continue
        seen[key_id] = scheme
        excess += max(0, SCHEMES[scheme]["witness"]
                      - SCHEMES["ed25519"]["witness"])
    blocks = math.ceil(excess / 64) if excess else 0
    return {"distinct_keys": len(seen),
            "duplicates_ignored": len(pubkeys) - len(seen),
            "excess_witness_bytes": excess,
            "fee_units": blocks * blocks,
            "model": "convex: (excess bytes in 64-byte blocks)^2; "
                     "a model, not an adopted fee schedule"}


def finality(epoch_stake, next_epoch_stake, threshold_pct=60):
    """Two-epoch threshold: same signers, both epochs, no gaps.

    epoch_stake / next_epoch_stake: dict signer -> stake share
    percent (0-100) for the signers of one block. A signer only
    counts if present in both epochs. Returns the verdict and
    the counted share per epoch.
    """
    common = set(epoch_stake) & set(next_epoch_stake)
    here = sum(epoch_stake[s] for s in common)
    nxt = sum(next_epoch_stake[s] for s in common)
    ok = here >= threshold_pct and nxt >= threshold_pct
    return {"finalized": ok, "threshold_pct": threshold_pct,
            "counted_signers": sorted(common),
            "epoch_share_pct": here, "next_epoch_share_pct": nxt,
            "note": "safety signal only — says nothing about "
                    "liveness or who led the slot; a missing "
                    "epoch breaks the chain, it is not skipped"}


def finality_chain(epoch_proofs, threshold_pct=60):
    """A run of epochs: every epoch must carry a proof.

    epoch_proofs: list of share percents, one per epoch, None
    where an epoch has no proof. One gap and everything after
    it stops counting, however strong later epochs look.
    """
    counted = 0
    for share in epoch_proofs:
        if share is None or share < threshold_pct:
            break
        counted += 1
    return {"epochs_counted": counted,
            "epochs_total": len(epoch_proofs),
            "chain_intact": counted == len(epoch_proofs),
            "note": "first weak or missing epoch ends the run"}


# Invariant templates the seat drafts for consensus-adjacent code.
# Drafts for human approval, same honesty as source intake.
CONSENSUS_TEMPLATES = [
    ("witness-dedup",
     "the same public key listed twice is charged and counted "
     "once — repetition never buys stake, fee relief, or votes"),
    ("convex-bulk",
     "each additional post-quantum signer costs strictly more "
     "than the previous one, so witness bulk cannot flood a "
     "slot at classical prices"),
    ("two-epoch-bar",
     "a finality claim needs the same signers over the bar in "
     "two consecutive epochs; one strong epoch alone proves "
     "nothing about the next validator set"),
    ("gap-breaks-chain",
     "an epoch with no proof ends the finality run — later "
     "proofs do not retroactively cover the gap"),
    ("register-before-cutover",
     "a recovery key only counts if it was committed while the "
     "classical key was still trusted; registration after a "
     "cutover proves nothing"),
    ("verify-before-lookup",
     "recovery packets are signature-checked before any account "
     "database lookup, so forged bulk cannot force expensive "
     "lookups — cheap rejection first"),
    ("size-honesty",
     "every size claim names its cap and that cap's status: "
     "live, target, or draft — a transaction that fits a draft "
     "cap does not fit today"),
]


def readiness(inventory):
    """Report card from a quantum_inventory-shaped dict.

    inventory keys used: upgrade_authority (str|None),
    pq_backup_registered (bool), recovery_registered (bool),
    fund_moving_keys_checked (bool). Missing means unchecked,
    and unchecked is printed, never assumed safe.
    """
    proved, exercised, unchecked = [], [], []
    authority = inventory.get("upgrade_authority")
    if authority is None and inventory.get("keys"):
        authority = inventory["keys"][0].get("pubkey")
    if authority:
        exercised.append(
            "upgrade authority is a classical key today; it can "
            "replace the program, so its migration is the "
            "program's migration")
        if inventory.get("pq_backup_registered"):
            exercised.append("a post-quantum backup key is "
                             "registered for the authority")
        else:
            unchecked.append(
                "no post-quantum backup registered for the "
                "upgrade authority — if classical signatures "
                "break, whoever forges first owns the upgrade")
    elif inventory.get("loader") == "native":
        exercised.append("no upgrade authority — this is a "
                         "native/builtin program, so there is "
                         "no authority key to migrate; the "
                         "implementation is selected by "
                         "validator software and feature "
                         "gates, which this inventory does "
                         "not pin")
        unchecked.append("validator software version and "
                         "feature-gate state selecting the "
                         "native implementation were not "
                         "inventoried; behavior can change "
                         "without the program account moving")
    else:
        exercised.append("no upgrade authority — the deployed "
                         "bytes cannot be replaced, so there is "
                         "no authority key to migrate")
    if inventory.get("recovery_registered"):
        exercised.append("a recovery commitment was registered "
                         "while classical keys were trusted")
    else:
        unchecked.append(
            "no recovery commitment registered — after a "
            "cutover there would be no trusted way to prove "
            "ownership of classical-key accounts")
    if not inventory.get("fund_moving_keys_checked"):
        unchecked.append("fund-moving keys inside program state "
                         "were not inventoried")
    unchecked.append("native post-quantum signing is a Feb 2027 "
                     "target, not live; every migration date "
                     "here is a target, not a promise")
    grade = ("ready" if not unchecked[:1] and authority is None
             else "exposed" if authority and not
             inventory.get("pq_backup_registered") else "partial")
    return {"grade": grade, "proved": proved,
            "exercised": exercised, "unchecked": unchecked,
            "templates": [name for name, _ in CONSENSUS_TEMPLATES],
            "not_an_audit": True}
