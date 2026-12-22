"""Fund-moving key inventory: authorities inside program state.

Upgrade authority is one key. Stored authority/admin/owner/treasury
fields are the others, and they move funds without touching the
program. Inventory them from IDL account layouts and source text:
field, account, who can rotate it, which instructions name it.
Classification is lexical and labelled as such; a field named
authority that nothing checks is still listed, marked unchecked.
"""
import json
import re

KEY_WORDS = ("authority", "admin", "owner", "treasury", "governor",
             "manager", "creator", "fee_recipient", "beneficiary",
             "withdraw_authority", "mint_authority", "freeze_authority")
ROTATE_WORDS = ("set_", "update_", "rotate", "transfer_authority",
                "change_", "new_authority")


def _fields(acct):
    return ((acct.get("type") or {}).get("fields")
            or acct.get("fields") or [])


def inventory_idl(idl):
    if isinstance(idl, (str, bytes)):
        idl = json.loads(idl)
    ixs = idl.get("instructions") or []
    keys = []
    for acct in idl.get("accounts") or []:
        for f in _fields(acct):
            name = f.get("name", "")
            typ = str(f.get("type", ""))
            if not any(w in name.lower() for w in KEY_WORDS):
                continue
            named_in = [ix["name"] for ix in ixs
                        if any(a.get("name") == name
                               for a in ix.get("accounts") or [])]
            rotation = [ix["name"] for ix in ixs
                        if any(w in ix["name"].lower()
                               for w in ROTATE_WORDS)]
            keys.append({
                "account": acct.get("name"), "field": name,
                "type": typ, "pubkey_typed": "pubkey" in typ.lower(),
                "named_in_instructions": named_in,
                "rotation_instructions": rotation,
                "risk": ("can-rotate" if rotation else
                         "no-rotation-path-in-idl"),
                "note": "stored key; whoever holds it may move "
                        "funds or change who can"})
    signers = sorted({a["name"] for ix in ixs
                      for a in ix.get("accounts") or []
                      if a.get("signer") or a.get("isSigner")})
    return {"keys": keys, "signer_accounts": signers,
            "count": len(keys),
            "level": "idl-layout, lexical",
            "not": "does not prove the program checks these keys"}


def inventory_source(source):
    hits = []
    for i, line in enumerate(source.splitlines(), 1):
        low = line.lower()
        if "pubkey" in low and any(w in low for w in KEY_WORDS):
            hits.append({"line": i, "text": line.strip()[:160]})
    checked = len(re.findall(r"has_one|constraint|require_keys_eq",
                             source))
    return {"source_hits": hits, "constraint_checks": checked,
            "level": "source lexical scan"}
