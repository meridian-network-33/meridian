"""Attestation staleness: a receipt names exact deployed bytes.

A proof receipt is only about the program it was issued for:
program id + ELF sha256 + upgrade authority + statement hash.
If the ELF changes (upgrade) or the authority changes (key
rotation, multisig change), the receipt is stale. It does not
transfer to the new bytes. Re-issue, do not reinterpret.
"""
import hashlib
import json


def statement_hash(statement):
    return hashlib.sha256(statement.encode()).hexdigest()


def issue_receipt(program_id, elf_sha256, upgrade_authority,
                  statement, slot=None, checker=None,
                  layout_hash=None):
    body = {"program_id": program_id, "elf_sha256": elf_sha256,
            "upgrade_authority": upgrade_authority,
            "statement": statement,
            "statement_hash": statement_hash(statement),
            "slot": slot, "checker": checker,
            "layout_hash": layout_hash}
    body["receipt_id"] = hashlib.sha256(
        json.dumps(body, sort_keys=True).encode()).hexdigest()
    return body


def check_staleness(receipt, current):
    """current: {program_id, elf_sha256, upgrade_authority} read
    from chain now (proof/chain.py). Returns fresh or stale+reasons."""
    reasons = []
    if receipt.get("program_id") != current.get("program_id"):
        reasons.append("program-id-mismatch")
    if receipt.get("elf_sha256") != current.get("elf_sha256"):
        reasons.append("elf-changed: deployed bytes differ from "
                       "the bytes this receipt was issued for")
    if receipt.get("upgrade_authority") != current.get("upgrade_authority"):
        reasons.append("upgrade-authority-changed: who can change "
                       "the program is not who it was at issue")
    if receipt.get("layout_hash") != current.get("layout_hash"):
        if receipt.get("layout_hash") or current.get("layout_hash"):
            reasons.append("layout-changed: account layout hash "
                           "differs from the layout this receipt "
                           "was issued against")
    if receipt.get("statement_hash") != statement_hash(
            receipt.get("statement", "")):
        reasons.append("statement-hash-mismatch: receipt body altered")
    return {"status": "stale" if reasons else "fresh",
            "reasons": reasons,
            "receipt_id": receipt.get("receipt_id"),
            "note": "stale means re-check and re-issue; the old "
                    "receipt says nothing about current bytes"}
