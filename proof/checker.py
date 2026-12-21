"""Proof-checker shrine: run one Lean file, return a signed-shape
receipt. Original, small, honest about its sandbox.

A provider runs this beside their model shrine. Input is untrusted
Lean, so: no imports beyond core (rejected up front), hard timeout,
temp directory, resource limits where the OS allows, and the
receipt records statement hash + escape audit + kernel verdict so
anyone can re-run and compare. It does not prove the provider ran
it honestly — quorum/reproducible receipts are the queued answer,
named in the receipt itself.
"""
import hashlib
import json
import re
import resource
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from proofseat import audit_lean, find_lean  # noqa: E402


def _limits():
    resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1 << 20, 1 << 20))


def check(source, timeout=30):
    digest = hashlib.sha256(source.encode()).hexdigest()
    if re.search(r"^\s*import\b", source, re.M):
        return {"statement_sha256": digest, "verdict": "rejected",
                "why": "imports are not accepted by this checker yet"}
    lean = find_lean()
    if not lean:
        return {"statement_sha256": digest, "verdict": "unchecked",
                "why": "no Lean toolchain on this shrine"}
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "Check.lean"
        f.write_text(source, encoding="utf-8")
        audit = audit_lean([f])
        try:
            r = subprocess.run([lean, str(f)], capture_output=True,
                               text=True, timeout=timeout, cwd=td,
                               preexec_fn=_limits)
            verdict = "accepted" if r.returncode == 0 else "refused"
            tail = (r.stderr or r.stdout)[-500:]
        except subprocess.TimeoutExpired:
            verdict, tail = "timeout", ""
    return {"statement_sha256": digest, "verdict": verdict,
            "escapes": audit["escapes"], "kernel_tail": tail,
            "trust_note": "re-run it yourself; one checker is a "
                          "claim, matching receipts are evidence"}


# --- bounty escrow model -------------------------------------------------
# State machine only: post -> claim -> kernel verdict -> release or
# refund. No chain, no money moves; the voucher rail is the queued
# settlement path and this model is what it must preserve.

class Bounty:
    def __init__(self, statement_sha256, micro_usd):
        self.statement = statement_sha256
        self.micro_usd = micro_usd
        self.state = "open"
        self.claimant = None

    def claim(self, who, receipt):
        if self.state != "open":
            return False
        if receipt.get("statement_sha256") != self.statement:
            return False
        if receipt.get("verdict") != "accepted" or receipt.get("escapes"):
            self.state = "open"  # failed claim does not burn the bounty
            return False
        self.state, self.claimant = "released", who
        return True

    def expire(self):
        if self.state == "open":
            self.state = "refunded"
            return True
        return False


if __name__ == "__main__":
    src = Path(sys.argv[1]).read_text(encoding="utf-8")
    print(json.dumps(check(src), indent=2))
