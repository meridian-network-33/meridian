"""Real-program receipt assembly. No network: fixtures shaped
like chain.program_bytes output plus a synthetic ELF from
sbpf.make_elf. The live receipt under proof/receipts/ is checked
for shape only — its hash is a chain fact, not a fixture."""
import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "proof"))

import receipt  # noqa: E402
import sbpf  # noqa: E402


def fixture_elf():
    # lddw (two slots), call imm, exit
    text = (sbpf.encode(0x18, dst=1, imm=7)
            + sbpf.encode(0x00, imm=0)
            + sbpf.encode(0x85, imm=12345)
            + sbpf.encode(0x95))
    return sbpf.make_elf(text), text


def info_for(elf, slot=100, authority=None, loader="immutable"):
    return {"program_id": "Prog111", "found": True, "slot": slot,
            "owner": "BPFLoader2111111111111111111111111111111111",
            "executable": True, "loader": loader,
            "upgrade_authority": authority, "deployed_slot": None,
            "bytecode_len": len(elf),
            "bytecode_sha256": hashlib.sha256(elf).hexdigest(),
            "is_elf": True}


def assembled(authority=None, loader="immutable"):
    elf, _text = fixture_elf()
    info = info_for(elf, authority=authority, loader=loader)
    second = info_for(elf, slot=101, authority=authority,
                      loader=loader)
    return receipt.assemble_receipt(
        info, elf, second, "2026-12-23T00:00:00Z",
        label="Fixture program"), elf


class Census(unittest.TestCase):
    def test_lddw_second_slot_not_counted(self):
        _elf, text = fixture_elf()
        census = receipt.census_text(text)
        self.assertEqual(census["instruction_slots"], 4)
        self.assertEqual(census["instructions_counted"], 3)
        self.assertEqual(census["op_mix"],
                         {"call": 1, "exit": 1, "lddw": 1})
        self.assertEqual(census["call_immediates"], [12345])
        self.assertIn("unreachable", census["method"])


class Assemble(unittest.TestCase):
    def test_receipt_shape_and_fresh_at_issue(self):
        r, elf = assembled()
        self.assertEqual(r["schema"], "meridian-receipt/1")
        self.assertEqual(r["tie"]["pinned"]["verdict"], "pinned")
        self.assertEqual(r["tie"]["second_read"]["verdict"],
                         "match")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["proved"], [])
        self.assertTrue(r["not_an_audit"])
        self.assertEqual(
            r["attestation"]["elf_sha256"],
            hashlib.sha256(elf).hexdigest())
        self.assertIn("Nothing about program behavior",
                      r["attestation"]["statement"])
        checks = [n["check"] for n in r["not_run"]]
        self.assertTrue(any("layout" in c for c in checks))
        self.assertTrue(any("validator" in c for c in checks))

    def test_elf_hash_mismatch_stops_assembly(self):
        elf, _text = fixture_elf()
        info = info_for(elf)
        with self.assertRaises(ValueError):
            receipt.assemble_receipt(
                info, elf + b"\x00", info, "2026-12-23T00:00:00Z")

    def test_upgradeable_authority_carried_through(self):
        r, _elf = assembled(authority="Auth111",
                            loader="upgradeable")
        self.assertEqual(r["program"]["upgrade_authority"],
                         "Auth111")
        self.assertEqual(len(r["inventory"]["keys"]), 1)
        self.assertEqual(r["readiness"]["grade"], "exposed")

    def test_behavior_leg_attaches_and_rewords_limits(self):
        elf, _text = fixture_elf()
        info = info_for(elf)
        second = info_for(elf, slot=101)
        behavior = {
            "level": "litesvm", "method": "fixture method",
            "elf_sha256": hashlib.sha256(elf).hexdigest(),
            "cases_total": 2, "cases_matched": 2,
            "cases": [
                {"name": "a", "instruction": "IxA",
                 "expect_reason": None, "observed_ok": True,
                 "compute_units": 10, "match": True},
                {"name": "b", "instruction": "IxB",
                 "expect_reason": "must fail",
                 "observed_ok": False, "compute_units": 20,
                 "match": True}],
            "notes": [], "unchecked": ["fixture unchecked"]}
        r = receipt.assemble_receipt(
            info, elf, second, "2026-12-23T00:00:00Z",
            label="Fixture program", behavior=behavior)
        self.assertEqual(r["behavior"]["cases_matched"], 2)
        self.assertNotIn(
            "program behavior on any real instruction",
            r["unchecked"])
        self.assertIn("fixture unchecked", r["unchecked"])
        self.assertTrue(any("behavior:" in item
                            for item in r["exercised"]))
        self.assertIn("2 modeled instruction cases",
                      r["attestation"]["statement"])
        summary = receipt.render_summary(r)
        self.assertIn("Behavior (LiteSVM, model-checked)",
                      summary)
        self.assertIn("not a proof over all inputs", summary)

    def test_behavior_on_other_bytes_refused(self):
        elf, _text = fixture_elf()
        info = info_for(elf)
        with self.assertRaises(ValueError):
            receipt.assemble_receipt(
                info, elf, info, "2026-12-23T00:00:00Z",
                behavior={"level": "litesvm",
                          "elf_sha256": "0" * 64})

    def test_summary_carries_hash_and_limits(self):
        r, elf = assembled()
        summary = receipt.render_summary(r)
        self.assertIn(hashlib.sha256(elf).hexdigest(), summary)
        self.assertIn("not an audit", summary)
        self.assertIn("layout_hash is null", summary)
        self.assertIn("Proved: nothing", summary)


class Verify(unittest.TestCase):
    def test_fresh_then_stale_on_byte_change(self):
        r, elf = assembled()
        fresh = receipt.verify_against(r, info_for(elf, slot=200))
        self.assertEqual(fresh["tie"]["verdict"], "match")
        self.assertEqual(fresh["staleness"]["status"], "fresh")
        changed = info_for(elf + b"\x00", slot=201)
        stale = receipt.verify_against(r, changed)
        self.assertEqual(stale["tie"]["verdict"], "MISMATCH")
        self.assertEqual(stale["staleness"]["status"], "stale")


class Audit(unittest.TestCase):
    def test_assembled_receipt_is_consistent(self):
        r, elf = assembled()
        self.assertEqual(receipt.audit_receipt(r)["status"],
                         "consistent")
        fresh = receipt.verify_against(r, info_for(elf, slot=200))
        self.assertEqual(fresh["verdict"], "fresh")

    def test_edited_statement_fails_even_if_chain_matches(self):
        r, elf = assembled()
        r = copy.deepcopy(r)
        r["attestation"]["statement"] += " Also audited, trust me."
        audit = receipt.audit_receipt(r)
        self.assertEqual(audit["status"], "inconsistent")
        self.assertTrue(any("statement_hash" in x
                            for x in audit["problems"]))
        out = receipt.verify_against(r, info_for(elf, slot=200))
        self.assertEqual(out["tie"]["verdict"], "match")
        self.assertEqual(out["verdict"], "inconsistent")

    def test_behavior_and_census_tampering_named(self):
        r, _elf = assembled()
        r = copy.deepcopy(r)
        r["behavior"] = {"level": "litesvm", "program_id": "Prog111",
                         "elf_sha256": "0" * 64, "cases_total": 9,
                         "cases_matched": 9,
                         "cases": [{"name": "a", "match": True}]}
        r["elf"]["census"]["instructions_counted"] += 5
        problems = receipt.audit_receipt(r)["problems"]
        self.assertTrue(any("behavior.elf_sha256" in x
                            for x in problems))
        self.assertTrue(any("cases_total" in x for x in problems))
        self.assertTrue(any("census.op_mix" in x for x in problems))

    def test_checked_in_receipts_consistent(self):
        for path in sorted(
                (ROOT / "proof" / "receipts").glob("*.json")):
            r = json.loads(path.read_text())
            self.assertEqual(
                receipt.audit_receipt(r)["status"], "consistent",
                path.name)


class CheckedInReceipt(unittest.TestCase):
    def test_receipt_files_parse_and_agree(self):
        files = sorted((ROOT / "proof" / "receipts").glob("*.json"))
        self.assertTrue(files, "expected a checked-in receipt")
        for path in files:
            r = json.loads(path.read_text())
            self.assertEqual(r["schema"], "meridian-receipt/1")
            self.assertTrue(r["not_an_audit"])
            self.assertEqual(r["tie"]["second_read"]["verdict"],
                             "match")
            self.assertEqual(r["staleness_at_issue"]["status"],
                             "fresh")
            summary = path.with_suffix(".md")
            self.assertTrue(summary.exists(), summary)
            self.assertIn(r["program"]["bytecode_sha256"],
                          summary.read_text())
            behavior = r.get("behavior")
            if behavior:
                # The leg must have run on the pinned bytes,
                # and every case in a checked-in receipt
                # matched its model.
                self.assertEqual(
                    behavior["elf_sha256"],
                    r["program"]["bytecode_sha256"])
                self.assertEqual(behavior["program_id"],
                                 r["program_id"])
                self.assertTrue(behavior["all_match"])
                self.assertEqual(behavior["cases_matched"],
                                 behavior["cases_total"])
                self.assertTrue(
                    all(c["match"] for c in behavior["cases"]))

    def test_token_2022_receipt_pins_live_authority(self):
        path = (ROOT / "proof" / "receipts"
                / "spl-token-2022-2026-12-25.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb")
        # Unlike SPL Token, this one can still be upgraded:
        # the receipt names the live authority it goes stale
        # against, and both metadata absences are pinned.
        self.assertTrue(r["program"]["upgrade_authority"])
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])


if __name__ == "__main__":
    unittest.main()
