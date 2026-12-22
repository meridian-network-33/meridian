"""Invariant templates: starting statements, not claims.

Each template is an expression over named state plus a domain, ready
for the non-vacuity checker. A template that passes vacuity still
needs a human to say it matches the program. Templates exist so
review starts from a falsifiable statement instead of a blank page.
"""

TEMPLATES = {
    "vault": [
        ("conservation", "pooled >= shares_total",
         {"pooled": [0, 50, 100], "shares_total": [0, 50, 100]}),
        ("withdraw-bound", "withdrawn <= shares",
         {"withdrawn": [0, 10, 100], "shares": [0, 10, 100]}),
    ],
    "amm": [
        ("k-non-decreasing", "reserve_a * reserve_b >= k_before",
         {"reserve_a": [10, 100], "reserve_b": [10, 100],
          "k_before": [100, 10000]}),
        ("out-bounded", "amount_out < reserve_out",
         {"amount_out": [0, 50, 100], "reserve_out": [50, 100]}),
    ],
    "perps": [
        ("margin-covers-loss", "margin + pnl >= 0 or liquidated == 1",
         {"margin": [0, 100], "pnl": [-200, 0, 50],
          "liquidated": [0, 1]}),
        ("funding-bounded", "funding_paid <= margin",
         {"funding_paid": [0, 50, 200], "margin": [0, 100]}),
    ],
    "multisig": [
        ("threshold", "approvals >= threshold",
         {"approvals": [0, 1, 2, 3], "threshold": [1, 2, 3]}),
        ("no-double-approve", "unique_approvers == approvals",
         {"unique_approvers": [0, 1, 2], "approvals": [0, 1, 2]}),
    ],
}


def list_templates(kind=None):
    kinds = [kind] if kind else sorted(TEMPLATES)
    out = []
    for k in kinds:
        for name, expr, domain in TEMPLATES.get(k, []):
            out.append({"kind": k, "name": name, "expression": expr,
                        "domain": domain, "status": "template"})
    return out


def check_templates(kind=None):
    import vacuity
    out = []
    for t in list_templates(kind):
        domain = {k: list(v) for k, v in t["domain"].items()}
        t = dict(t)
        t["vacuity"] = vacuity.check_vacuity(t["expression"], domain)
        out.append(t)
    return out
