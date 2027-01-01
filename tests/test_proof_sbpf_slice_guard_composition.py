"""Slice-guard-composition leg
(proof/sbpf_slice_guard_composition.py).

No network: re-derives three new
executions (signer-truncated-9000 and
-8000 code 0 accepting model, and
-10358 code 1 accepting model; no new
site), census 239 executions
(3358/7024 = 47.8%), classification
(49 code 0, 190 code 1, 0 code 2,
0 code 3; holds 107, fails 132;
even cause counts 156, odd 83;
cause-count composition in
BridgeDistance, parity alone not
correspondence, not shown to hold on
unrun inputs), theorems stated, kernel
checks when Lean present and
MERIDIAN_KERNEL_TESTS=1. Equivalence
not proved.
"""


import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "proof"))

import memo_bridge as mb  # noqa: E402
import proofseat  # noqa: E402
import sbpf_signed as ss  # noqa: E402
import sbpf_site_census as sc  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_slice_guard_composition as gent  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402

RECEIPT = (ROOT / "proof" / "bridge-receipts"
           / "memo-slice-guard-composition-"
           "2026-12-31.json")
SUMMARY = (ROOT / "proof" / "bridge-receipts"
           / "memo-slice-guard-composition-"
           "2026-12-31.md")

EXPECTED = {
    "signer-truncated-9000": (
        283, 1, 234, "fault",
        "fault:unmapped-read:0x400002860+8",
        1034, False, 0, True, True),
    "signer-truncated-10358": (
        15124, 7, 2256, "exit", None,
        322, True, 1, True, False),
    "signer-truncated-8000": (
        283, 1, 234, "fault",
        "fault:unmapped-read:0x400002860+8",
        1034, False, 0, True, True),
}

EXPECTED_COUNTS = [
    7024, 3358,
    3036, 886, 1110, 0, 980, 209, 544, 37, 222, 0,
    1428, 382, 585, 0, 556, 65, 202, 10, 130, 0,
    629, 332, 165, 43, 89, 0,
    257, 172, 0, 85, 0, 0,
    544, 202, 472, 195, 72, 7, 67, 2, 5, 5,
]


def load_receipt():
    return json.loads(RECEIPT.read_text())


class SliceGuardCompositionCases(unittest.TestCase):
    def test_receipt_shape_pin_and_limits(self):
        r = load_receipt()
        self.assertEqual(
            r["kind"], "memo-slice-guard-composition")
        self.assertTrue(r["elf_pin_matches"])
        self.assertEqual(r["elf_sha256"],
                         mb.MEMO_ELF_SHA256)
        self.assertTrue(r["not_an_audit"])
        self.assertTrue(r["proved"])
        self.assertTrue(any(
            "memoCauseCount_even_iff" in u
            and "serEntry_bridge_distance_"
            "trichotomy_composition" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "239 decided" in u
            and "holds on 107" in u
            and "fails on 132" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "no unconditional" in u
            and "forall-input" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "not proved" in u
            for u in r["unchecked"]))
        self.assertEqual(
            [c["label"] for c in r["cases"]],
            list(EXPECTED))
        self.assertEqual(
            [c["agree"] for c in r["cases"]],
            gent.AGREE_PATTERN)
        summary = SUMMARY.read_text()
        self.assertIn("slice guard condition",
                      summary)
        self.assertIn("Whole-program", summary)
        self.assertIn("not proved", summary)

    def test_cases_rederive_and_classify(self):
        elf = gent.FIXTURE.read_bytes()
        cases = gent.outcome_cases(elf)
        self.assertEqual(len(cases), 3)
        for case in cases:
            (steps, chunks, distinct, halt,
             fault, final_pc, agree, code,
             model_ok, corresponds) = \
                EXPECTED[case["label"]]
            interp = case["interpreter"]
            self.assertEqual(interp["steps"], steps)
            self.assertEqual(
                len(case["chunks"]), chunks)
            self.assertEqual(
                len(set(interp["trace"])), distinct)
            self.assertEqual(interp["halt"], halt)
            self.assertEqual(interp["fault"], fault)
            self.assertEqual(
                interp["final_pc"], final_pc)
            self.assertEqual(case["agree"], agree)
            self.assertEqual(
                gent.cx.trichotomy_class_ok(
                    interp["trace"]), code)
            self.assertEqual(
                case["model"]["ok"], model_ok)
            self.assertEqual(
                gent.correspondence_ok(
                    code, case["signers"],
                    bytes.fromhex(
                        case["data_hex"])),
                corresponds)
        cls = gent.model_classification(cases)
        self.assertEqual(cls["total_cases"], 239)
        self.assertEqual(
            cls["exec_code_counts"],
            {"0": 49, "1": 190, "2": 0, "3": 0})
        self.assertEqual(
            cls["model_code_counts"],
            {"0": 155, "1": 84})
        cross = cls["cross_tab"]
        self.assertEqual(
            (cross["0:accept"], cross["0:reject"]),
            (36, 13))
        self.assertEqual(
            (cross["1:accept"], cross["1:reject"]),
            (119, 71))
        self.assertEqual(
            cls["correspondence_holds"], 107)
        self.assertEqual(
            cls["correspondence_fails"], 132)
        self.assertEqual(cls["code_equal"], 107)
        self.assertEqual(
            cls["code_equal_and_corresponds"], 107)
        self.assertEqual(
            cls["corresponds_without_code_equal"],
            0)
        self.assertEqual(
            cls["mismatch_code0_reject"], 13)
        self.assertEqual(
            cls["mismatch_nonzero_accept"], 119)
        halt_cross = cls["exec_halt_cross_tab"]
        self.assertEqual(
            (halt_cross["0:exit"],
             halt_cross["0:abort"],
             halt_cross["0:fault"]), (4, 8, 37))
        self.assertEqual(
            (halt_cross["1:exit"],
             halt_cross["1:abort"],
             halt_cross["1:fault"]),
            (144, 44, 2))
        joint = cls["joint_cross_tab"]
        self.assertEqual(
            {k: v for k, v in joint.items() if v},
            {"0:accept:abort": 8,
             "0:accept:fault": 28,
             "0:reject:exit": 4,
             "0:reject:fault": 9,
             "1:accept:exit": 105,
             "1:accept:abort": 12,
             "1:accept:fault": 2,
             "1:reject:exit": 39,
             "1:reject:abort": 32})
        self.assertEqual(
            cls["joint_cells"],
            {"0:accept": 36, "0:reject": 13,
             "1:accept": 119, "1:reject": 71,
             "2:accept": 0, "2:reject": 0,
             "3:accept": 0, "3:reject": 0})
        self.assertEqual(
            cls["cause_counts"],
            {"accept": 155, "unsigned-only": 56,
             "invalid-only": 27, "both": 1})
        cause = cls["cause_cross_tab"]
        self.assertEqual(
            (cause["0:accept"],
             cause["0:unsigned-only"],
             cause["0:invalid-only"],
             cause["0:both"]),
            (36, 12, 0, 1))
        self.assertEqual(
            (cause["1:accept"],
             cause["1:unsigned-only"],
             cause["1:invalid-only"],
             cause["1:both"]),
            (119, 44, 27, 0))
        self.assertEqual(
            (cause["2:accept"],
             cause["2:unsigned-only"],
             cause["3:accept"],
             cause["3:unsigned-only"]),
            (0, 0, 0, 0))
        # Every interpreter-accepting decided
        # execution codes 1, never 0: the
        # succeeding class is not acceptance.
        self.assertEqual(
            cls["interpreter_ok_exec_codes"], [1])
        self.assertEqual(
            cls["interpreter_ok_count"], 102)

    def test_census_and_differentials_rederive(self):
        r = load_receipt()
        census = r["census"]
        self.assertEqual(census["total_cases"], 239)
        self.assertEqual(
            census["prior_case_count"], 236)
        self.assertEqual(
            census["visited_count"], 3358)
        self.assertEqual(
            census["instruction_starts"], 7024)
        self.assertEqual(census["counts"],
                         EXPECTED_COUNTS)
        self.assertEqual(
            census["prior_census"]["counts"],
            EXPECTED_COUNTS)
        self.assertEqual(
            census["prior_census"]["total_cases"],
            236)
        for contribution in (
                census["new_case_contributions"]):
            self.assertEqual(
                contribution[
                    "new_sites_vs_prior_and_"
                    "earlier_new"], [])
        jumps = census[
            "conditional_jump_outcomes"]
        self.assertEqual(
            (jumps["both"],
             census["conditional_jump_total"]),
            (165, 629))
        rem = r["remainder"]
        self.assertEqual(rem["callx_total"], 37)
        self.assertEqual(
            len(rem["callx_visited"]), 10)
        self.assertEqual(
            len(rem["callx_unvisited"]), 27)
        self.assertEqual(rem["abort_total"], 67)
        self.assertEqual(
            rem["abort_unvisited_count"], 65)
        self.assertEqual(
            rem["opcode_af_sites"], [2985, 2992])
        bound = rem["slice_guard_composition"]
        self.assertEqual(
            bound["correspondence_holds"], 107)
        self.assertEqual(
            bound["correspondence_fails"], 132)
        diffs = {d["label"]: d
                 for d in r["differentials"]}
        self.assertEqual(
            (diffs["signer-truncated-10357"]
             ["exec_code"],
             diffs["signer-truncated-10357"]
             ["model_code"],
             diffs["signer-truncated-10357"]
             ["correspondence_ok"]),
            (1, 0, False))
        self.assertEqual(
            (diffs["signer-truncated-9500"]
             ["exec_code"],
             diffs["signer-truncated-9500"]
             ["model_code"],
             diffs["signer-truncated-9500"]
             ["correspondence_ok"]),
            (0, 0, True))
        for label, diff in diffs.items():
            self.assertEqual(
                diff["new_sites_vs_decided_"
                     "census"], [], label)

    def test_composition_mirror_and_theorems_stated(self):
        self.assertEqual(
            gent.rejection_cause(
                [True], b"hi"), "accept")
        self.assertEqual(
            gent.rejection_cause(
                [], b"hi"), "accept")
        self.assertEqual(
            gent.rejection_cause(
                [True, False], b"hi"),
            "unsigned-only")
        self.assertEqual(
            gent.rejection_cause(
                [True], bytes([0xC0, 0x80])),
            "invalid-only")
        self.assertEqual(
            gent.rejection_cause(
                [False], bytes([0xFF])), "both")
        self.assertEqual(
            gent.cause_count([True], b"hi"), 0)
        self.assertEqual(
            gent.cause_count([False], b"hi"), 1)
        self.assertEqual(
            gent.cause_count([True], bytes([0xFF])), 1)
        self.assertEqual(
            gent.cause_count([False], bytes([0xFF])), 2)
        self.assertEqual(
            gent.cause_count([True], b"hi") % 2, 0)
        self.assertEqual(
            gent.cause_count([False], b"hi") % 2, 1)
        self.assertEqual(
            gent.cause_count(
                [False], bytes([0xFF])) % 2, 0)
        cls_counts = load_receipt()["remainder"][
            "slice_guard_composition"]
        self.assertEqual(
            cls_counts["cause_count_counts"],
            {"0": 155, "1": 83, "2": 1})
        self.assertEqual(
            cls_counts["cause_parity_counts"],
            {"even": 156, "odd": 83})
        self.assertEqual(
            cls_counts["cause_parity_cross_tab"]
            ["0:even"], 37)
        self.assertEqual(
            cls_counts["cause_parity_cross_tab"]
            ["1:odd"], 71)
        self.assertEqual(
            cls_counts["cause_count_cross_tab"]
            ["0:count0"], 36)
        self.assertEqual(
            cls_counts["cause_count_cross_tab"]
            ["1:count0"], 119)
        self.assertEqual(
            cls_counts["cause_count_cross_tab"]
            ["0:count2"], 1)
        for signers, data, code in (
                gent.MODEL_VALUES):
            cause = gent.rejection_cause(
                signers, bytes(data))
            self.assertEqual(
                code == 0, cause == "accept",
                (signers, data, cause))

        for signers, data, code in (
                gent.MODEL_VALUES):
            self.assertEqual(
                gent.memo_model_code(
                    signers, bytes(data)), code,
                (signers, data))
            self.assertEqual(
                gent.correspondence_ok(
                    0, signers, bytes(data)),
                code == 0)
            self.assertEqual(
                gent.correspondence_ok(
                    1, signers, bytes(data)),
                code == 1)
        lean = (ROOT / "proof" / "Sbpf.lean"
                ).read_text()
        for name in gent.NEW_THEOREMS:
            self.assertIn(f"theorem {name}", lean)
        self.assertIn("def memoCauseCount", lean)
        self.assertIn("def memoModelCode", lean)
        self.assertIn("def memoExecCorresponds",
                      lean)
        self.assertIn("def memoAcceptsOk", lean)
        r = load_receipt()
        kernel = r["kernel_check"]
        self.assertTrue(kernel["ok"], kernel)
        self.assertTrue(
            kernel["slice_guard_composition"]["ok"])
        mutants = kernel[
            "slice_guard_composition"]["mutants"]
        self.assertTrue(all(
            m["rejected"] for m in mutants))
        self.assertTrue(any(
            m["name"] == "model-code-mutant"
            for m in mutants))

    @unittest.skipUnless(
        os.environ.get("MERIDIAN_KERNEL_TESTS") == "1",
        "heavy kernel check; receipt checked in")
    def test_kernel_decide_and_axioms(self):
        if not proofseat.find_lean():
            self.skipTest("no Lean toolchain found")
        elf = gent.FIXTURE.read_bytes()
        whole = wt.whole_text(elf)
        cases = gent.outcome_cases(elf)
        data = gent.census_data(elf, cases)
        census_result = sc.census_kernel_check(
            elf, data,
            generator="sbpf_slice_guard_"
                      "composition.py")
        self.assertTrue(census_result["checked"])
        self.assertTrue(census_result["ok"],
                        census_result)
        result = ss.kernel_check(elf, whole, cases)
        self.assertTrue(result["checked"])
        self.assertTrue(result["ok"], result)
        model_result = gent.model_kernel_check()
        self.assertTrue(model_result["checked"])
        self.assertTrue(model_result["ok"],
                        model_result)
        audit = proofseat.audit_lean(
            [ROOT / "proof" / "Sbpf.lean"])
        self.assertEqual(audit["escapes"], [])
        axioms = sbpf_slice.axiom_audit(
            ROOT / "proof" / "Sbpf.lean",
            "MeridianSbpf", gent.AXIOM_THEOREMS)
        self.assertTrue(axioms["checked"], axioms)
        self.assertTrue(axioms["standard_only"],
                        axioms)
        self.assertNotIn("sorryAx",
                         axioms["axioms_seen"])
        for name in gent.NEW_THEOREMS:
            self.assertIn(name, axioms["theorems"])


if __name__ == "__main__":
    unittest.main()
