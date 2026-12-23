"""Post-quantum authority-binding checks.

A second, post-quantum lock on an authority only helps if the
signature is bound to the exact action: program, authority,
action/payload hash, nonce, and expiry. A valid signature over
an unbound message is replayable onto a different action. This
checks a structured binding record and scans source for the
fields, plus the Cargo profile trap: overflow-checks left on in
a verifier crate can add six figures of CU to every verify.

Sizes/CU figures here are labelled examples, not protocol facts.
"""
import hashlib
import json
import re
import tomllib

REQUIRED = ("program_id", "authority", "action",
            "payload_hash", "nonce", "expiry_slot")
# Falcon-512 padded parameters; witness arithmetic only.
FALCON512 = {"pubkey": 897, "signature": 666,
             "status": "not a native Solana scheme; program-level "
                       "verifier required"}


def binding_digest(record):
    body = {k: record.get(k) for k in REQUIRED}
    return hashlib.sha256(json.dumps(
        body, sort_keys=True).encode()).hexdigest()


def check_binding(record, current_slot=None):
    missing = [k for k in REQUIRED if record.get(k) in (None, "")]
    failures = [f"missing binding field: {k}" for k in missing]
    if record.get("payload_hash") and not re.fullmatch(
            r"[0-9a-f]{64}", str(record["payload_hash"])):
        failures.append("payload_hash is not a sha256 hex digest")
    if (current_slot is not None and record.get("expiry_slot")
            is not None and current_slot > record["expiry_slot"]):
        failures.append("binding expired at slot "
                        f"{record['expiry_slot']}")
    if record.get("nonce") is not None and (
            not isinstance(record["nonce"], int)
            or record["nonce"] < 0):
        failures.append("nonce must be a non-negative integer")
    return {"ok": not failures, "failures": failures,
            "digest": binding_digest(record) if not missing else None,
            "note": "checks binding shape only; signature "
                    "validity is the verifier's job"}


FIELD_PATTERNS = {
    "payload_hash": r"payload_hash|message_hash|hash.*payload",
    "nonce": r"\bnonce\b",
    "expiry": r"expiry|expires|valid_until|deadline",
    "program_binding": r"program_id|crate::ID|declare_id",
    "authority_binding": r"authority.*key|key\(\).*authority",
    "verify_call": r"verify|falcon|ml_dsa|mldsa",
}


def scan_source(source):
    present = {name: bool(re.search(p, source, re.I))
               for name, p in FIELD_PATTERNS.items()}
    findings = []
    if present["verify_call"]:
        for name in ("payload_hash", "nonce", "expiry",
                     "program_binding", "authority_binding"):
            if not present[name]:
                findings.append(
                    f"PQ verify present but no {name} found; "
                    "signature may not be bound to the action")
    return {"present": present, "findings": findings,
            "note": "lexical scan; fields can live in another "
                    "file, review before concluding"}


def check_cargo(text):
    """Flag overflow-checks in release/verifier profiles."""
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        return {"ok": False, "failures": [f"unparseable: {exc}"]}
    failures, seen = [], {}
    profiles = data.get("profile") or {}
    for name, prof in profiles.items():
        if isinstance(prof, dict) and "overflow-checks" in prof:
            seen[name] = prof["overflow-checks"]
            if prof["overflow-checks"] and name != "dev":
                failures.append(
                    f"profile.{name} overflow-checks=true; in a "
                    "signature-verifier crate this can add "
                    "six-figure CU per verify — measure before "
                    "shipping, do not assume")
    pkg = (data.get("package") or {}).get("name", "")
    return {"ok": not failures, "failures": failures,
            "package": pkg, "overflow_checks": seen,
            "note": "profile check only; actual CU cost must be "
                    "measured on the built program"}


def falcon_witness(body_bytes, key_registered=True):
    """Witness bytes carried in the transaction.

    With the public key registered on chain the transaction
    carries the signature only; carrying the key too is what
    pushes a small transaction over the legacy cap.
    """
    witness = FALCON512["signature"] + 2
    if not key_registered:
        witness += FALCON512["pubkey"]
    total = body_bytes + witness
    return {"scheme": "falcon-512", "witness_bytes": witness,
            "key_registered": key_registered,
            "body_bytes": body_bytes, "total_bytes": total,
            "fits_legacy_1232": total <= 1232,
            "fits_v1_4096": total <= 4096,
            "status": FALCON512["status"]}
