"""Slice-guard-classexec leg
(proof/sbpf_slice_guard_classexec.py).

No network: the pinned Memo ELF is the
checked-in fixture; these tests re-derive
the three new executions across the
execution code values (signer-truncated-9200
faulting at execution code 0, trace minimum
282, no pc 46 visit and no edge, disagreeing;
third-account-duplicate-marker-117 taking the
pc 46 to pc 0 edge once then aborting at
execution code 1, exactly one witness
candidate, disagreeing; signer-truncated-10360
taking the edge twice then halting by exit
at execution code 1, exactly one witness
candidate, agreeing; no new site and no
census movement, with the neighbouring
shapes and the 150 all-signer differential
reaching new sites 636 / 642 / 643 / 644 in
the interpreter only), the census over the
203 prior kernel-decided receipt traces plus
the new cases (206 executions, census
3358/7024 = 47.8%, conditional jumps both
165 of 629, callx 10/37, abort 2/67, 0xaf
unvisited), the execution classification
(32 code 0 succeeding with exit 4, abort 8
and fault 20; 174 code 1 unique-witness with
exit 133, abort 39 and fault 2; 0 code 2
residual; 0 code 3 still running; outcome
class halted 137, fault 69, running 0;
neither observed code determines the
terminal kind), the outcome code values on
concrete pc lists and over the visited list,
check the checker-to-execution theorems
(trichotomyOutcomeOk_sound_complete,
trichotomyExecCode_eq_outcome,
trichotomyExecCode_sound_complete,
serEntry_bridge_distance_trichotomy_class_
exec) are stated in proof/Sbpf.lean, and
kernel-check the census, chunks, remainder
and axioms when a Lean toolchain is present
and MERIDIAN_KERNEL_TESTS=1. Whole-program
equivalence is not proved.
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
import sbpf_slice_guard_classexec as gent  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402

RECEIPT = (ROOT / "proof" / "bridge-receipts"
           / "memo-slice-guard-classexec-"
           "2026-12-31.json")
SUMMARY = (ROOT / "proof" / "bridge-receipts"
           / "memo-slice-guard-classexec-"
           "2026-12-31.md")

EXPECTED = {
    # label: (steps, chunks, distinct pcs,
    #         halt, fault, final pc, agree,
    #         exec code, outcome class)
    "signer-truncated-9200": (
        283, 1, 234, "fault",
        "fault:unmapped-read:0x400002860+8",
        1034, False, 0, "fault"),
    "third-account-duplicate-marker-117": (
        4338, 2, 1205, "abort", "abort",
        1832, False, 1, "fault"),
    "signer-truncated-10360": (
        15124, 7, 2256, "exit", None,
        322, True, 1, "halted"),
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


class SliceGuardClassexecCases(unittest.TestCase):
    def test_receipt_shape_pin_and_limits(self):
        r = load_receipt()
        self.assertEqual(
            r["kind"], "memo-slice-guard-classexec")
        self.assertTrue(r["elf_pin_matches"])
        self.assertEqual(r["elf_sha256"],
                         mb.MEMO_ELF_SHA256)
        self.assertTrue(r["not_an_audit"])
        self.assertTrue(r["proved"])
        self.assertTrue(any(
            "trichotomyExecCode_eq_outcome" in u
            and "serEntry_bridge_distance_"
            "trichotomy_class_exec" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "two hundred six" in u
            and "execution code 0" in u
            and "on 174" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "terminal kind is not determined" in u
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
        self.assertIn("slice-guard classexec",
                      summary)
        self.assertIn("Whole-program", summary)
        self.assertIn("not proved", summary)

    def test_cases_rederive_and_agree(self):
        elf = gent.FIXTURE.read_bytes()
        cases = gent.outcome_cases(elf)
        self.assertEqual(len(cases), 3)
        for case in cases:
            (steps, chunks, distinct, halt,
             fault, final_pc, agree, code,
             outcome) = EXPECTED[case["label"]]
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
                gent.trichotomy_outcome_ok(
                    interp["trace"], outcome), code)
            semantic = (
                gent.trichotomy_exec_semantic_ok(
                    interp["trace"], outcome))
            self.assertEqual(
                [i for i, ok in enumerate(semantic)
                 if ok], [code])
        span = gent.span_facts(cases)
        self.assertEqual(span["total_cases"], 206)
        self.assertEqual(
            span["exec_code_counts"],
            {"0": 32, "1": 174, "2": 0, "3": 0})
        self.assertEqual(
            span["outcome_class_counts"],
            {"halted": 137, "fault": 69,
             "running": 0})
        self.assertEqual(
            span["exec_sound_complete_count"], 206)
        self.assertEqual(
            span["exec_eq_class_code_count"], 206)
        cross = span["exec_cross_tab"]
        self.assertEqual(
            (cross["0:exit"], cross["0:abort"],
             cross["0:fault"]), (4, 8, 20))
        self.assertEqual(
            (cross["1:exit"], cross["1:abort"],
             cross["1:fault"]), (133, 39, 2))
        self.assertEqual(span["halt_counts"],
                         {"exit": 137, "abort": 47,
                          "fault": 22})
        self.assertEqual(
            span["trace_minima"],
            {"0": 174, "2": 5, "62": 2,
             "282": 25})
        self.assertEqual(
            span["pc46_visit_total"], 248)
        self.assertEqual(
            span["edge46_to_0_total"], 248)

    def test_census_and_differentials_rederive(self):
        r = load_receipt()
        census = r["census"]
        self.assertEqual(census["total_cases"], 206)
        self.assertEqual(
            census["prior_case_count"], 203)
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
            203)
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
        bound = rem["slice_guard_classexec"]
        self.assertEqual(
            bound["exec_classification"]
            ["exec_code_counts"],
            {"0": 32, "1": 174, "2": 0, "3": 0})
        self.assertEqual(
            bound["visited_exec_halted_code"], 2)
        self.assertEqual(
            bound["visited_exec_fault_code"], 2)
        self.assertEqual(
            bound["visited_exec_running_code"], 3)
        diffs = {d["label"]: d
                 for d in r["differentials"]}
        self.assertEqual(
            diffs["signer-truncated-9100"]
            ["interpreter"]["halt"], "fault")
        self.assertEqual(
            diffs["third-account-duplicate-"
                  "marker-116"]["interpreter"]
            ["halt"], "abort")
        self.assertEqual(
            diffs["signer-truncated-10361"]
            ["interpreter"]["halt"], "exit")
        self.assertEqual(
            diffs["all-signer-150-near-zero-keys"]
            ["new_sites_vs_decided_census"],
            [636, 642, 643, 644])
        for label, diff in diffs.items():
            if label != (
                    "all-signer-150-near-zero-keys"):
                self.assertEqual(
                    diff["new_sites_vs_decided_"
                         "census"], [], label)

    def test_outcome_mirror_and_theorems_stated(self):
        for pcs, outcome, code in (
                gent.CLASSEXEC_VALUES):
            self.assertEqual(
                gent.trichotomy_outcome_ok(
                    pcs, outcome), code,
                (pcs, outcome))
            semantic = (
                gent.trichotomy_exec_semantic_ok(
                    pcs, outcome))
            self.assertEqual(
                [i for i, ok in enumerate(semantic)
                 if ok], [code], (pcs, outcome))
            # Terminal kind is not separated.
            self.assertEqual(
                gent.trichotomy_outcome_ok(
                    pcs, "halted"),
                gent.trichotomy_outcome_ok(
                    pcs, "fault"))
        lean = (ROOT / "proof" / "Sbpf.lean"
                ).read_text()
        for name in gent.NEW_THEOREMS:
            self.assertIn(f"theorem {name}", lean)
        self.assertIn(
            "def trichotomyOutcomeOk", lean)
        self.assertIn(
            "def trichotomyExecCode", lean)
        r = load_receipt()
        bound = r["remainder"][
            "slice_guard_classexec"]
        self.assertEqual(
            [(row["pcs"], row["outcome_class"],
              row["exec_code"])
             for row in bound["exec_values"]],
            [(pcs, outcome, code)
             for pcs, outcome, code
             in gent.CLASSEXEC_VALUES])
        kernel = r["kernel_check"]
        self.assertTrue(kernel["ok"], kernel)
        self.assertTrue(
            kernel["slice_guard_classexec"]["ok"])
        mutants = kernel["slice_guard_classexec"][
            "mutants"]
        self.assertTrue(all(
            m["rejected"] for m in mutants))
        self.assertTrue(any(
            m["name"] == "exec-code-mutant"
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
                      "classexec.py")
        self.assertTrue(census_result["checked"])
        self.assertTrue(census_result["ok"],
                        census_result)
        result = ss.kernel_check(elf, whole, cases)
        self.assertTrue(result["checked"])
        self.assertTrue(result["ok"], result)
        rem = gent.remainder_facts(elf, data, cases)
        rem_result = gent.remainder_kernel_check(
            elf, whole, rem)
        self.assertTrue(rem_result["checked"])
        self.assertTrue(rem_result["ok"],
                        rem_result)
        self.assertTrue(all(
            m["rejected"]
            for m in rem_result["mutants"]))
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
