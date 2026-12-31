"""Slice-guard-joint leg
(proof/sbpf_slice_guard_joint.py).

No network: the pinned Memo ELF is the
checked-in fixture; these tests re-derive
the three new executions across the joint
cells (two-accounts-truncated-20685
faulting at class code 0 with model
rejection, third-account-duplicate-
marker-118 aborting at class code 1 with
model rejection, three-accounts-truncated-
31022 faulting at class code 0 with model
rejection; no new site and no census
movement, with the neighbouring shapes
spanning the joint cells in the
interpreter only), the census over the 212
prior kernel-decided receipt traces plus
the new cases (215 executions, census
3358/7024 = 47.8%, conditional jumps both
165 of 629, callx 10/37, abort 2/67, 0xaf
unvisited), the joint classification (37
code 0 succeeding with 25 model acceptance
and 12 model rejection; 178 code 1
unique-witness with 112 model acceptance
and 66 model rejection; 0 code 2 residual;
0 code 3 still running; correspondence
holds on 91 and fails on 124 in both
mismatch directions, so no unconditional
code-0-iff-accepts claim over the decided
set), the model code values on concrete
signer and data lists, check the joint
theorems (memoJoint_cells_exhaustive,
memoJoint_corresponds_cells,
memoJoint_fails_cells,
memoJoint_outcome_cells, memoJoint_examples,
serEntry_bridge_distance_trichotomy_joint)
are stated in proof/Sbpf.lean, and
kernel-check the census, chunks, model
values and axioms when a Lean toolchain is
present and MERIDIAN_KERNEL_TESTS=1.
Whole-program equivalence is not proved.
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
import sbpf_slice_guard_joint as gent  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402

RECEIPT = (ROOT / "proof" / "bridge-receipts"
           / "memo-slice-guard-joint-"
           "2026-12-31.json")
SUMMARY = (ROOT / "proof" / "bridge-receipts"
           / "memo-slice-guard-joint-"
           "2026-12-31.md")

EXPECTED = {
    "two-accounts-truncated-20685": (
        545, 1, 288, "fault",
        "fault:unmapped-read:0x4000050c8+8",
        882, False, 0, False, False),
    "third-account-duplicate-marker-118": (
        4338, 2, 1205, "abort", "abort",
        1832, False, 1, False, True),
    "three-accounts-truncated-31022": (
        754, 1, 288, "fault",
        "fault:unmapped-read:0x400007928+8",
        882, False, 0, False, False),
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


class SliceGuardJointCases(unittest.TestCase):
    def test_receipt_shape_pin_and_limits(self):
        r = load_receipt()
        self.assertEqual(
            r["kind"], "memo-slice-guard-joint")
        self.assertTrue(r["elf_pin_matches"])
        self.assertEqual(r["elf_sha256"],
                         mb.MEMO_ELF_SHA256)
        self.assertTrue(r["not_an_audit"])
        self.assertTrue(r["proved"])
        self.assertTrue(any(
            "memoJoint_cells_exhaustive" in u
            and "serEntry_bridge_distance_"
            "trichotomy_joint" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "215 decided" in u
            and "holds on 91" in u
            and "fails on 124" in u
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
        self.assertEqual(cls["total_cases"], 215)
        self.assertEqual(
            cls["exec_code_counts"],
            {"0": 37, "1": 178, "2": 0, "3": 0})
        self.assertEqual(
            cls["model_code_counts"],
            {"0": 137, "1": 78})
        cross = cls["cross_tab"]
        self.assertEqual(
            (cross["0:accept"], cross["0:reject"]),
            (25, 12))
        self.assertEqual(
            (cross["1:accept"], cross["1:reject"]),
            (112, 66))
        self.assertEqual(
            cls["correspondence_holds"], 91)
        self.assertEqual(
            cls["correspondence_fails"], 124)
        self.assertEqual(cls["code_equal"], 91)
        self.assertEqual(
            cls["code_equal_and_corresponds"], 91)
        self.assertEqual(
            cls["corresponds_without_code_equal"],
            0)
        self.assertEqual(
            cls["mismatch_code0_reject"], 12)
        self.assertEqual(
            cls["mismatch_nonzero_accept"], 112)
        halt_cross = cls["exec_halt_cross_tab"]
        self.assertEqual(
            (halt_cross["0:exit"],
             halt_cross["0:abort"],
             halt_cross["0:fault"]), (4, 8, 25))
        self.assertEqual(
            (halt_cross["1:exit"],
             halt_cross["1:abort"],
             halt_cross["1:fault"]),
            (134, 42, 2))
        joint = cls["joint_cross_tab"]
        self.assertEqual(
            {k: v for k, v in joint.items() if v},
            {"0:accept:abort": 8,
             "0:accept:fault": 17,
             "0:reject:exit": 4,
             "0:reject:fault": 8,
             "1:accept:exit": 98,
             "1:accept:abort": 12,
             "1:accept:fault": 2,
             "1:reject:exit": 36,
             "1:reject:abort": 30})
        self.assertEqual(
            cls["joint_cells"],
            {"0:accept": 25, "0:reject": 12,
             "1:accept": 112, "1:reject": 66,
             "2:accept": 0, "2:reject": 0,
             "3:accept": 0, "3:reject": 0})
        # Every interpreter-accepting decided
        # execution codes 1, never 0: the
        # succeeding class is not acceptance.
        self.assertEqual(
            cls["interpreter_ok_exec_codes"], [1])
        self.assertEqual(
            cls["interpreter_ok_count"], 95)

    def test_census_and_differentials_rederive(self):
        r = load_receipt()
        census = r["census"]
        self.assertEqual(census["total_cases"], 215)
        self.assertEqual(
            census["prior_case_count"], 212)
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
            212)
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
        bound = rem["slice_guard_joint"]
        self.assertEqual(
            bound["correspondence_holds"], 91)
        self.assertEqual(
            bound["correspondence_fails"], 124)
        diffs = {d["label"]: d
                 for d in r["differentials"]}
        self.assertEqual(
            (diffs["two-accounts-truncated-20687"]
             ["exec_code"],
             diffs["two-accounts-truncated-20687"]
             ["model_code"],
             diffs["two-accounts-truncated-20687"]
             ["correspondence_ok"]),
            (0, 1, False))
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

    def test_model_mirror_and_theorems_stated(self):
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
        self.assertIn("def memoModelCode", lean)
        self.assertIn("def memoExecCorresponds",
                      lean)
        self.assertIn("def memoAcceptsOk", lean)
        r = load_receipt()
        kernel = r["kernel_check"]
        self.assertTrue(kernel["ok"], kernel)
        self.assertTrue(
            kernel["slice_guard_joint"]["ok"])
        mutants = kernel[
            "slice_guard_joint"]["mutants"]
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
                      "joint.py")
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
