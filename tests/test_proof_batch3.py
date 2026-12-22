import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "proof"))
import attestation
import budget

IDL = {"instructions": [{"name": "withdraw",
        "accounts": [{"name": "authority", "signer": True, "writable": False},
                     {"name": "vault", "signer": False, "writable": True,
                      "pda": {"seeds": []}}],
        "args": [{"name": "amount"}]}]}

class Batch3(unittest.TestCase):
    def test_spec(self):
        r = budget.spec_dsl(IDL)
        self.assertIn("ix withdraw(amount)", r["spec"])
        self.assertGreater(r["audit_surface"], 3)
    def test_sbpf(self):
        self.assertTrue(budget.sbpf_gate(version=3)["v3"])
        self.assertEqual(budget.sbpf_gate(version=0)["gate"], "flag")
        elf = bytes(48) + bytes([3]) + bytes(10)
        self.assertTrue(budget.sbpf_gate(elf)["v3"])
    def test_cu_over(self):
        r = budget.cu_estimate([{"name": "x", "loop_iters": 40000}])
        self.assertTrue(r["over_cap"])
    def test_cu_pq(self):
        a = budget.cu_estimate([{"name": "x", "verify": ["ed25519"]}])
        b = budget.cu_estimate([{"name": "x", "verify": ["ml-dsa-44"]}])
        self.assertGreater(b["total_cu_estimate"], a["total_cu_estimate"])
    def test_tx(self):
        r = budget.tx_size(300, ["ml-dsa-44"])
        self.assertFalse(r["fits"]["1232"])
        self.assertTrue(r["fits"]["4096"])
        self.assertGreater(r["pq_bloat_bytes"], 3000)
    def test_tx_ed(self):
        self.assertTrue(budget.tx_size(300, ["ed25519"])["fits"]["1232"])
    def test_pq_scan(self):
        r = budget.pq_scan("let k: [u8; 32] = key;\nverify ed25519 sig [u8; 64]")
        self.assertGreaterEqual(r["count"], 2)
        self.assertFalse(r["ready"])
    def test_pq_clean(self):
        self.assertTrue(budget.pq_scan("let k = key_bytes();")["ready"])
    def test_trust(self):
        r = budget.trust_receipt("spec", "lean 4", "sbpf v3", ["a"], ["b"])
        self.assertIn("spec author", r["trust"])
        self.assertTrue(r["not_an_audit"])
    def test_explorer(self):
        rec = attestation.issue_receipt("P", "abc", "A", "x<=y")
        cur = {"program_id": "P", "elf_sha256": "abc",
               "upgrade_authority": "A", "sbpf_version": 3}
        self.assertEqual(budget.explorer_attestation(rec, cur)["render"],
                         "verified")
        cur["elf_sha256"] = "def"
        self.assertEqual(budget.explorer_attestation(rec, cur)["status"],
                         "stale")
    def test_diff(self):
        r = budget.diff_corpus_report(500)
        self.assertTrue(r["ok"])
        self.assertEqual(r["differences"], 0)

if __name__ == "__main__":
    unittest.main()
