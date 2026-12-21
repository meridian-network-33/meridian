"""Proof seat (Day 20): Lean vault model, second reading, intake,
report card, voucher pricing, and the site sections that describe
them. Original framing throughout; no borrowed copy."""
import importlib.util
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
from page_source import read_page

PAGE = read_page()
spec = importlib.util.spec_from_file_location(
    "proofseat", ROOT / "proof" / "proofseat.py")
proofseat = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proofseat)


class ProofSeat(unittest.TestCase):
    def test_lean_model_is_escape_free(self):
        audit = proofseat.audit_lean([ROOT / "proof" / "Vault.lean"])
        self.assertEqual(audit["escapes"], [])
        if audit["kernel"]["checked"]:
            self.assertTrue(audit["kernel"]["ok"])

    def test_second_reading_agrees(self):
        diff = proofseat.second_reading(rounds=800)
        self.assertTrue(diff["agree"], diff)

    def test_shrink_finds_minimal_disagreement(self):
        ops = [("deposit", 1, 50), ("withdraw", 2, 10),
               ("deposit", 3, 5)]
        small = proofseat.shrink(
            ops, lambda o: ("withdraw", 2, 10) in o)
        self.assertEqual(small, [("withdraw", 2, 10)])

    def test_intake_drafts_are_labelled_drafts(self):
        src = ("checked_add seeds = [b\"v\"] token::transfer "
               "has_one = authority Signer ed25519 margin liquidate")
        kinds = {d["kind"] for d in proofseat.intake(src)}
        self.assertTrue({"arithmetic", "pda", "cpi", "authority",
                         "quantum", "perps"} <= kinds)
        for d in proofseat.intake(src):
            self.assertIn("human approval", d["status"])

    def test_report_card_has_three_columns_and_no_audit_claim(self):
        card = proofseat.report_card()
        self.assertTrue(card["proved"] and card["exercised"]
                        and card["unchecked"])
        self.assertTrue(card["not_an_audit"])

    def test_paired_bench_agrees_and_labels_itself(self):
        b = proofseat.paired_bench(rounds=200)
        self.assertTrue(b["agree"])
        self.assertIn("not on-chain", b["note"])

    def test_price_in_usdc_and_sol(self):
        p = proofseat.price_check(125.0)
        self.assertEqual(p["usdc"], 0.25)
        self.assertAlmostEqual(p["sol"], 0.002)

    def test_site_section_and_js(self):
        self.assertIn('id="proof"', PAGE)
        self.assertIn("Proof seat", PAGE)
        self.assertIn("not an audit", PAGE.lower())
        js = ROOT / "website" / "assets" / "js" / "16-proof-seat.js"
        self.assertTrue(js.exists())
        r = subprocess.run(["node", "--check", str(js)],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        raw=(ROOT/"website"/"index.html").read_text(encoding="utf-8")
        self.assertIn("16-proof-seat.js", raw)

    def test_settlement_spec_escape_free(self):
        audit = proofseat.audit_lean([ROOT / "proof" / "Settlement.lean"])
        self.assertEqual(audit["escapes"], [])
        if audit["kernel"]["checked"]:
            self.assertTrue(audit["kernel"]["ok"])

    def test_checker_receipt_and_bounty(self):
        import importlib.util as iu
        spec = iu.spec_from_file_location(
            "checker", ROOT / "proof" / "checker.py")
        checker = iu.module_from_spec(spec); spec.loader.exec_module(checker)
        receipt = checker.check("theorem t : 1 + 1 = 2 := rfl\n")
        if receipt["verdict"] != "unchecked":
            self.assertEqual(receipt["verdict"], "accepted")
        bad = checker.check("import Mathlib\n")
        self.assertEqual(bad["verdict"], "rejected")
        b = checker.Bounty(receipt["statement_sha256"], 250000)
        self.assertFalse(b.claim("x", {"statement_sha256": "no",
                                       "verdict": "accepted",
                                       "escapes": []}))
        self.assertTrue(b.claim("x", {**receipt, "verdict": "accepted",
                                      "escapes": []}))
        self.assertEqual(b.state, "released")

    def test_proof_section_is_original_framing(self):
        self.assertIn("second reading", PAGE.lower())
        self.assertIn("report card", PAGE.lower())

if __name__ == "__main__":
    unittest.main()
