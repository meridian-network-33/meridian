import sys
import unittest
from pathlib import Path
from typing import ClassVar

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "proof"))
import attestation
import corpus
import idl
import vacuity

IDL = {"address": "Prog111", "instructions": [
    {"name": "withdraw", "accounts": [
        {"name": "vault", "writable": True,
         "pda": {"seeds": [{"kind": "const", "value": "vault"},
                           {"kind": "account", "path": "authority"}]}},
        {"name": "authority", "signer": True, "writable": True}],
     "args": [{"name": "amount", "type": "u64"}]},
    {"name": "poke", "accounts": [{"name": "state", "writable": True}],
     "args": []}],
  "accounts": [{"name": "Vault", "type": {"fields": [
      {"name": "authority", "type": "pubkey"},
      {"name": "total_pooled", "type": "u64"}]}}]}

class Idl(unittest.TestCase):
    def test_drafts(self):
        out = idl.intake_idl(IDL)
        kinds = {d["kind"] for d in out["drafts"]}
        self.assertTrue({"signer", "pda", "amount", "missing-signer",
                         "stored-authority", "conservation"} <= kinds)
        self.assertTrue(all(d["status"] == "draft" for d in out["drafts"]))
        self.assertTrue(out["warnings"])
    def test_old_format(self):
        old = {"name": "x", "instructions": [{"name": "go", "accounts": [
            {"name": "authority", "isSigner": True, "isMut": True}],
            "args": []}]}
        self.assertEqual(idl.intake_idl(old)["drafts"][0]["kind"], "signer")
    def test_empty(self):
        self.assertTrue(idl.intake_idl({})["warnings"])

class Vacuity(unittest.TestCase):
    D: ClassVar[dict] = {"pooled": range(0, 101, 50),
                        "shares": range(0, 101, 50)}
    def test_nonvacuous(self):
        r = vacuity.check_vacuity("shares <= pooled", self.D)
        self.assertEqual(r["verdict"], "non-vacuous")
        self.assertIsNotNone(r["witness"])
        self.assertIsNotNone(r["violating_state"])
    def test_trivial(self):
        r = vacuity.check_vacuity("pooled >= 0", self.D)
        self.assertEqual(r["verdict"], "trivially-true-in-domain")
    def test_unsat(self):
        r = vacuity.check_vacuity("pooled < 0", self.D)
        self.assertEqual(r["verdict"], "unsatisfiable-in-domain")
    def test_reachable_restricts(self):
        r = vacuity.check_vacuity("shares <= pooled", self.D,
                                  reachable=lambda s: s["shares"] <= s["pooled"])
        self.assertEqual(r["verdict"], "trivially-true-in-domain")
    def test_no_calls(self):
        with self.assertRaises(ValueError):
            vacuity.check_vacuity("__import__('os')", self.D)

class Attestation(unittest.TestCase):
    def setUp(self):
        self.r = attestation.issue_receipt(
            "Prog", "abc", "Auth", "shares<=pooled", slot=1)
        self.cur = {"program_id": "Prog", "elf_sha256": "abc",
                    "upgrade_authority": "Auth"}
    def test_fresh(self):
        status = attestation.check_staleness(self.r, self.cur)["status"]
        self.assertEqual(status, "fresh")
    def test_elf_stale(self):
        self.assertEqual(attestation.check_staleness(
            self.r, {**self.cur, "elf_sha256": "def"})["status"], "stale")
    def test_authority_stale(self):
        out = attestation.check_staleness(
            self.r, {**self.cur, "upgrade_authority": "Other"})
        self.assertTrue(any("authority" in x for x in out["reasons"]))
    def test_tamper(self):
        bad = {**self.r, "statement": "true"}
        self.assertEqual(attestation.check_staleness(bad, self.cur)["status"], "stale")

class Corpus(unittest.TestCase):
    def test_corpus(self):
        out = corpus.run_corpus(trials_per_case=100)
        self.assertTrue(out["ok"])
        self.assertEqual(len(out["cases"]), 5)
        for c in out["cases"]:
            self.assertGreater(c["buggy_violations"], 0)
            self.assertEqual(c["fixed_violations"], 0)

if __name__ == "__main__":
    unittest.main()
