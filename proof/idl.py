"""Anchor IDL intake: draft invariants from interface, not source.

IDL is what clients actually call. Accounts, signer/writable flags,
PDA seed declarations and argument types are in it. Drafts only:
a reviewer approves, edits, or drops each one. Nothing auto-claimed.
Supports current Anchor IDL (address/metadata/instructions/accounts)
and the older layout (name/instructions/accounts with isSigner/isMut).
"""
import json

AMOUNT_WORDS = ("amount", "lamports", "quantity", "shares", "price",
                "fee", "total", "balance", "stake", "deposit", "withdraw")
AUTHORITY_WORDS = ("authority", "admin", "owner", "payer", "signer",
                   "creator", "manager", "governor")


def _flag(acct, *names):
    return any(bool(acct.get(n)) for n in names)


def _draft(kind, instruction, statement, why):
    return {"kind": kind, "instruction": instruction,
            "statement": statement, "why": why,
            "status": "draft", "source": "idl"}


def intake_idl(idl):
    """Return draft invariants for an Anchor IDL dict."""
    if isinstance(idl, (str, bytes)):
        idl = json.loads(idl)
    drafts, warnings = [], []
    instructions = idl.get("instructions") or []
    if not instructions:
        warnings.append("no instructions in IDL")
    # account types: field names hint at stored authorities / totals
    account_fields = {}
    for acct in idl.get("accounts") or []:
        fields = ((acct.get("type") or {}).get("fields")
                  or acct.get("fields") or [])
        account_fields[acct.get("name", "?")] = [
            f.get("name", "") for f in fields if isinstance(f, dict)]
    for name, fields in account_fields.items():
        for f in fields:
            if any(w in f.lower() for w in AUTHORITY_WORDS):
                drafts.append(_draft(
                    "stored-authority", None,
                    f"{name}.{f} changes only in an instruction signed "
                    f"by the current {f}",
                    "stored authority field; rotation path is where "
                    "takeovers hide"))
            if any(w in f.lower() for w in ("total", "supply", "pooled")):
                drafts.append(_draft(
                    "conservation", None,
                    f"{name}.{f} equals the sum of individual balances "
                    "after every instruction",
                    "aggregate field must reconcile, not drift"))
    for ix in instructions:
        iname = ix.get("name", "?")
        accounts = ix.get("accounts") or []
        signers = [a["name"] for a in accounts
                   if _flag(a, "signer", "isSigner")]
        writable = [a["name"] for a in accounts
                    if _flag(a, "writable", "isMut")]
        if writable and not signers:
            warnings.append(
                f"{iname}: writable accounts but no signer in IDL; "
                "anyone can call it unless the program checks inside")
            drafts.append(_draft(
                "missing-signer", iname,
                f"{iname} rejects callers who are not authorized "
                "for the accounts it mutates",
                "IDL shows mutation with no signer"))
        for a in accounts:
            aname = a.get("name", "?")
            if _flag(a, "signer", "isSigner"):
                drafts.append(_draft(
                    "signer", iname,
                    f"{iname} requires {aname} to sign",
                    "signer flag in IDL; model must not drop it"))
            pda = a.get("pda")
            if pda:
                seeds = pda.get("seeds") or []
                seed_desc = ", ".join(
                    str(s.get("path") or s.get("value") or "?")
                    for s in seeds) or "declared seeds"
                drafts.append(_draft(
                    "pda", iname,
                    f"{iname}: {aname} is the PDA derived from "
                    f"[{seed_desc}] under this program id, bump canonical",
                    "seed substitution swaps whose account is mutated"))
            if any(w in aname.lower() for w in AUTHORITY_WORDS) \
                    and not _flag(a, "signer", "isSigner"):
                drafts.append(_draft(
                    "authority-not-signer", iname,
                    f"{iname}: {aname} is checked against stored "
                    "authority even though IDL does not mark it signer",
                    "authority-named account without signer flag"))
        for arg in ix.get("args") or []:
            aname, atype = arg.get("name", "?"), str(arg.get("type", ""))
            if any(w in aname.lower() for w in AMOUNT_WORDS):
                drafts.append(_draft(
                    "amount", iname,
                    f"{iname}: {aname} > 0 and arithmetic on it is "
                    "checked (no wrap, no silent truncation)",
                    f"amount-like {atype} argument"))
            if atype in ("pubkey", "publicKey") or "pubkey" in atype:
                drafts.append(_draft(
                    "pubkey-arg", iname,
                    f"{iname}: {aname} is validated, not trusted as "
                    "an account identity by itself",
                    "pubkey arguments bypass account checks if unchecked"))
    # de-dupe identical statements
    seen, unique = set(), []
    for d in drafts:
        if d["statement"] not in seen:
            seen.add(d["statement"])
            unique.append(d)
    return {"program": idl.get("address") or idl.get("name"),
            "instructions": len(instructions),
            "drafts": unique, "warnings": warnings,
            "note": "drafts only; reviewer approves before modeling"}
