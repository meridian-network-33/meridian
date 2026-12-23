"""CPI authority-reach check.

A lamport bound on a CPI does not bound what else the callee can
reach with the accounts it was handed: token balances, delegate
or close authority, mint authority. This scans Rust/Anchor source
for CPI sites, classifies target pinning and signer-seed use, and
flags sites where a value bound is the only stated guard while
token/authority operations are reachable in the same source.

Lexical. It does not execute the program and cannot see accounts
assembled at runtime; every hit is a review prompt.
"""
import re

REACH = [
    (r"token::transfer|transfer_checked|TransferChecked",
     "token-transfer"),
    (r"token::approve|Approve\b", "token-approve"),
    (r"close_account|CloseAccount", "close-account"),
    (r"set_authority|SetAuthority", "set-authority"),
    (r"mint_to|MintTo", "mint"),
    (r"token::burn|Burn\b", "burn"),
    (r"system_instruction::transfer|lamports.*sub|"
     r"try_borrow_mut_lamports", "lamport-move"),
    (r"invoke_signed", "pda-signed-cpi"),
    (r"\binvoke\s*\(", "cpi"),
]
PINNED = re.compile(
    r"address\s*=|key\(\)\s*==|==\s*\w+::ID|program_id\s*==|"
    r"check_id|require_keys_eq")
BOUND = re.compile(
    r"require!?\s*\([^)]*(<=|<|max|cap|limit|bound)|"
    r"checked_sub|checked_add|saturating_sub")


def scan_source(source):
    sites = []
    for m in re.finditer(r"invoke(_signed)?\s*\(|CpiContext::"
                         r"(new|new_with_signer)", source):
        window = source[max(0, m.start() - 600):m.start() + 600]
        sites.append({
            "line": source.count("\n", 0, m.start()) + 1,
            "signed": bool(m.group(1)) or "with_signer" in m.group(0),
            "target_pinned_nearby": bool(PINNED.search(window)),
            "value_bound_nearby": bool(BOUND.search(window)),
        })
    reach = sorted({name for pattern, name in REACH
                    if re.search(pattern, source)})
    authority_reach = [r for r in reach if r not in
                       ("cpi", "pda-signed-cpi", "lamport-move")]
    findings = []
    for site in sites:
        if not site["target_pinned_nearby"]:
            findings.append({**site, "finding":
                             "no CPI target pin found near site; "
                             "caller-supplied program account "
                             "would inherit these accounts"})
        if site["value_bound_nearby"] and authority_reach:
            findings.append({**site, "finding":
                             "value bound nearby, but token/"
                             "authority reach exists in source "
                             f"({', '.join(authority_reach)}); a "
                             "lamport bound does not bound that"})
        if site["signed"] and authority_reach:
            findings.append({**site, "finding":
                             "PDA-signed CPI with token/authority "
                             "reach; the PDA's authority, not "
                             "the transferred amount, is the "
                             "exposure"})
    return {"cpi_sites": sites, "reach": reach,
            "authority_reach": authority_reach,
            "findings": findings,
            "note": "lexical scan, not execution; absence of a "
                    "finding is not proof of safety"}


def snapshot_check(before, after, allowed_lamport_out=0):
    """Guard snapshot/after comparison for one guarded account.

    before/after: {lamports, token_amount, authority, delegate,
    close_authority}. Any authority-field change, token decrease,
    or lamport decrease beyond the allowance fails, even when the
    lamport bound itself held.
    """
    failures = []
    out = before.get("lamports", 0) - after.get("lamports", 0)
    if out > allowed_lamport_out:
        failures.append(f"lamports fell {out}, allowance "
                         f"{allowed_lamport_out}")
    token_out = (before.get("token_amount", 0)
                 - after.get("token_amount", 0))
    if token_out > 0:
        failures.append(f"token amount fell {token_out}; a "
                         "lamport bound never covered this")
    for field in ("authority", "delegate", "close_authority",
                  "owner"):
        if before.get(field) != after.get(field):
            failures.append(f"{field} changed: "
                            f"{before.get(field)} -> "
                            f"{after.get(field)}")
    return {"ok": not failures, "failures": failures,
            "lamports_out": out, "token_out": token_out}
