"""PR proof gate: fail CI on stale receipts and vacuous invariants.

Input JSON: {"receipts": [{receipt, current}], "invariants":
[{expression, domain}]}. Exit 1 if any receipt is stale or any
invariant is trivially true / unsatisfiable in its domain.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import attestation  # noqa: E402
import vacuity  # noqa: E402


def run_gate(spec):
    failures, checked = [], 0
    for item in spec.get("receipts") or []:
        checked += 1
        out = attestation.check_staleness(item["receipt"],
                                          item["current"])
        if out["status"] != "fresh":
            failures.append({"kind": "stale-receipt",
                             "reasons": out["reasons"]})
    for item in spec.get("invariants") or []:
        checked += 1
        domain = {k: list(v) for k, v in item["domain"].items()}
        out = vacuity.check_vacuity(item["expression"], domain)
        verdict = out.get("verdict") or out.get("status")
        if verdict not in ("useful", "non-vacuous", "ok"):
            failures.append({"kind": "vacuous-invariant",
                             "expression": item["expression"],
                             "verdict": verdict})
    return {"ok": not failures, "checked": checked,
            "failures": failures}


def main(argv=None):
    argv = argv or sys.argv[1:]
    spec = json.loads(Path(argv[0]).read_text()) if argv else {}
    out = run_gate(spec)
    print(json.dumps(out, indent=2))
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
