"""PR proof gate.

Fails CI on stale receipts, vacuous invariants, and generated
artifacts that drifted from their checked-in copy. Drift entries
carry a capped unified diff and the regeneration command, so the
failure says what changed and how to fix it, not just "stale".

Input JSON: {"receipts": [{receipt, current}], "invariants":
[{expression, domain}], "artifacts": [{path, expected, actual?,
regen}]}. Artifact actual defaults to reading path from disk.
"""
import difflib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import attestation
import vacuity


def check_artifacts(entries, read=None, max_diff_lines=60):
    """Ordered manifest: entries checked in the order given."""
    failures, checked = [], 0
    for entry in entries or []:
        checked += 1
        path = entry["path"]
        expected = entry.get("expected", "")
        if "actual" in entry:
            actual = entry["actual"]
        elif read is not None:
            actual = read(path)
        else:
            try:
                actual = Path(path).read_text(encoding="utf-8")
            except OSError:
                actual = None
        if actual is None:
            failures.append({"kind": "artifact-missing",
                             "path": path,
                             "regen": entry.get("regen")})
            continue
        if actual != expected:
            diff = list(difflib.unified_diff(
                expected.splitlines(), actual.splitlines(),
                fromfile=f"{path} (checked in)",
                tofile=f"{path} (generated)", lineterm=""))
            failures.append({
                "kind": "artifact-drift", "path": path,
                "diff": diff[:max_diff_lines],
                "diff_truncated": len(diff) > max_diff_lines,
                "regen": entry.get("regen")})
    return failures, checked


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
    drift_failures, drift_checked = check_artifacts(
        spec.get("artifacts"))
    failures.extend(drift_failures)
    checked += drift_checked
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
