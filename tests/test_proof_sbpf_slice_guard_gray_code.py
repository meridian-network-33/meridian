"""Slice-guard-gray-code leg
(proof/sbpf_slice_guard_gray_code.py).

No network: re-derives three new
executions (signer-truncated-4450,
-4350 and -4250, all code 0 accepting
model; no new site), census 296
executions (3358/7024 = 47.8%),
classification (104 code 0, 192 code
1, 0 code 2, 0 code 3; holds 162,
fails 134 in both mismatch
directions, 13 code-0 rejection and
121 nonzero acceptance; even cause
counts 213, odd 83; Gray counts
involution 296, fixed 239,
exchanged 57, code invariant 296,
distance zero 239, distance one 57,
not shown to hold on unrun
inputs), theorems stated, kernel
checks when Lean present and
MERIDIAN_KERNEL_TESTS=1.
Equivalence not proved.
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
import sbpf_slice_guard_gray_code as gent  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402

RECEIPT = (ROOT / "proof" / "bridge-receipts"
           / "memo-slice-guard-gray-code-"
           "2027-01-01.json")
SUMMARY = (ROOT / "proof" / "bridge-receipts"
           / "memo-slice-guard-gray-code-"
           "2027-01-01.md")

EXPECTED = {
    "signer-truncated-4450": (
        283, 1, 234, "fault",
        "fault:unmapped-read:0x400002860+8",
        1034, False, 0, True, True),
    "signer-truncated-4350": (
        283, 1, 234, "fault",
        "fault:unmapped-read:0x400002860+8",
        1034, False, 0, True, True),
    "signer-truncated-4250": (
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


class SliceGuardGrayCodeCases(unittest.TestCase):
    def test_receipt_shape_pin_and_limits(self):
        r = load_receipt()
        self.assertEqual(
            r["kind"], "memo-slice-guard-gray-code")
        self.assertTrue(r["elf_pin_matches"])
        self.assertEqual(r["elf_sha256"],
                         mb.MEMO_ELF_SHA256)
        self.assertTrue(r["not_an_audit"])
        self.assertTrue(r["proved"])
        self.assertTrue(any(
            "memoGrayCode_involution_fixed" in u
            and "serEntry_bridge_distance_"
            "trichotomy_gray_code" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "296 decided" in u
            and "holds on 162" in u
            and "fails on 134" in u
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
        self.assertEqual(cls["total_cases"], 296)
        self.assertEqual(
            cls["exec_code_counts"],
            {"0": 104, "1": 192, "2": 0, "3": 0})
        self.assertEqual(
            cls["model_code_counts"],
            {"0": 212, "1": 84})
        cross = cls["cross_tab"]
        self.assertEqual(
            (cross["0:accept"], cross["0:reject"]),
            (91, 13))
        self.assertEqual(
            (cross["1:accept"], cross["1:reject"]),
            (121, 71))
        self.assertEqual(
            cls["correspondence_holds"], 162)
        self.assertEqual(
            cls["correspondence_fails"], 134)
        self.assertEqual(cls["code_equal"], 162)
        self.assertEqual(
            cls["code_equal_and_corresponds"], 162)
        self.assertEqual(
            cls["corresponds_without_code_equal"],
            0)
        self.assertEqual(
            cls["mismatch_code0_reject"], 13)
        self.assertEqual(
            cls["mismatch_nonzero_accept"], 121)
        self.assertEqual(
            cls["mismatch_by_direction"],
            {"code0-reject": 13,
             "nonzero-accept": 121})
        self.assertEqual(
            cls["mismatch_code0_by_cause"],
            {"unsigned-only": 12,
             "invalid-only": 0, "both": 1})
        self.assertEqual(
            cls["mismatch_nonzero_by_count"],
            {"0": 121, "1": 0, "2": 0})
        halt_cross = cls["exec_halt_cross_tab"]
        self.assertEqual(
            (halt_cross["0:exit"],
             halt_cross["0:abort"],
             halt_cross["0:fault"]), (4, 8, 92))
        self.assertEqual(
            (halt_cross["1:exit"],
             halt_cross["1:abort"],
             halt_cross["1:fault"]),
            (146, 44, 2))
        joint = cls["joint_cross_tab"]
        self.assertEqual(
            {k: v for k, v in joint.items() if v},
            {"0:accept:abort": 8,
             "0:accept:fault": 83,
             "0:reject:exit": 4,
             "0:reject:fault": 9,
             "1:accept:exit": 107,
             "1:accept:abort": 12,
             "1:accept:fault": 2,
             "1:reject:exit": 39,
             "1:reject:abort": 32})
        self.assertEqual(
            cls["joint_cells"],
            {"0:accept": 91, "0:reject": 13,
             "1:accept": 121, "1:reject": 71,
             "2:accept": 0, "2:reject": 0,
             "3:accept": 0, "3:reject": 0})
        self.assertEqual(
            cls["cause_counts"],
            {"accept": 212, "unsigned-only": 56,
             "invalid-only": 27, "both": 1})
        cause = cls["cause_cross_tab"]
        self.assertEqual(
            (cause["0:accept"],
             cause["0:unsigned-only"],
             cause["0:invalid-only"],
             cause["0:both"]),
            (91, 12, 0, 1))
        self.assertEqual(
            (cause["1:accept"],
             cause["1:unsigned-only"],
             cause["1:invalid-only"],
             cause["1:both"]),
            (121, 44, 27, 0))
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
            cls["interpreter_ok_count"], 104)

    def test_census_and_differentials_rederive(self):
        r = load_receipt()
        census = r["census"]
        self.assertEqual(census["total_cases"], 296)
        self.assertEqual(
            census["prior_case_count"], 293)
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
            293)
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
        bound = rem["slice_guard_gray_code"]
        self.assertEqual(
            bound["correspondence_holds"], 162)
        self.assertEqual(
            bound["correspondence_fails"], 134)
        diffs = {d["label"]: d
                 for d in r["differentials"]}
        self.assertEqual(
            (diffs["signer-truncated-4150"]
             ["exec_code"],
             diffs["signer-truncated-4150"]
             ["model_code"],
             diffs["signer-truncated-4150"]
             ["correspondence_ok"]),
            (0, 0, True))
        self.assertEqual(
            (diffs["signer-truncated-3950"]
             ["exec_code"],
             diffs["signer-truncated-3950"]
             ["model_code"],
             diffs["signer-truncated-3950"]
             ["correspondence_ok"]),
            (0, 0, True))
        for label, diff in diffs.items():
            self.assertEqual(
                diff["new_sites_vs_decided_"
                     "census"], [], label)

    def test_gray_code_mirror_and_theorems_stated(self):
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
        # Joint fibers: count 0 codes 0,
        # counts 1 and 2 code 1.
        for signers, data in (
                ([True], b"hi"),
                ([False], b"hi"),
                ([True], bytes([0xFF])),
                ([False], bytes([0xFF]))):
            self.assertEqual(
                gent.memo_model_code(signers, data),
                min(1, gent.cause_count(
                    signers, data)))
        # Mismatch directions: code 0 with
        # positive count, nonzero with
        # count 0, else correspondence.
        self.assertEqual(
            gent.mismatch_direction(
                0, [False], b"hi"), "code0-reject")
        self.assertEqual(
            gent.mismatch_direction(
                0, [True], bytes([0xFF])),
            "code0-reject")
        self.assertEqual(
            gent.mismatch_direction(
                0, [False], bytes([0xFF])),
            "code0-reject")
        self.assertEqual(
            gent.mismatch_direction(
                1, [True], b"hi"),
            "nonzero-accept")
        self.assertEqual(
            gent.mismatch_direction(
                2, [], b"hi"), "nonzero-accept")
        self.assertIsNone(
            gent.mismatch_direction(
                0, [True], b"hi"))
        self.assertIsNone(
            gent.mismatch_direction(
                1, [False], b"hi"))
        cls_counts = load_receipt()["remainder"][
            "slice_guard_gray_code"]
        self.assertEqual(
            cls_counts["cause_count_counts"],
            {"0": 212, "1": 83, "2": 1})
        self.assertEqual(
            cls_counts["cause_parity_counts"],
            {"even": 213, "odd": 83})
        self.assertEqual(
            cls_counts["count_fiber_counts"],
            {"0:accept": 212,
             "1:unsigned-only": 56,
             "1:invalid-only": 27,
             "2:both": 1})
        self.assertEqual(
            cls_counts["code_fiber_counts"],
            {"0:count0": 212,
             "1:count1": 83,
             "1:count2": 1})
        self.assertEqual(
            cls_counts["joint_image_counts"],
            {"0:0": 212, "0:1": 0,
             "1:0": 0, "1:1": 83,
             "2:0": 0, "2:1": 1})
        self.assertEqual(
            cls_counts["joint_image_excluded"],
            {"0:1": 0, "1:0": 0, "2:0": 0})
        self.assertEqual(
            cls_counts["partition_counts"],
            {"accept": 212,
             "unsigned-only": 56,
             "invalid-only": 27,
             "both": 1})
        self.assertEqual(
            sum(cls_counts["partition_counts"]
                .values()), 296)
        self.assertEqual(
            cls_counts["diamond_counts"],
            {"bottom:accept:rank0": 212,
             "atom:unsigned-only:rank1": 56,
             "atom:invalid-only:rank1": 27,
             "top:both:rank2": 1})
        self.assertEqual(
            cls_counts["monotonicity_counts"],
            {"count0:code0": 212,
             "count1:code1": 83,
             "count2:code1": 1,
             "code_is_capped_count": 296})
        self.assertEqual(
            cls_counts[
                "functional_dependency_counts"],
            {"count0:code0": 212,
             "count1:code1": 83,
             "count2:code1": 1,
             "code_determined_by_count": 296,
             "code1_fiber": 84,
             "distinct_counts_for_code1": 2,
             "distinct_codes_for_count1": 1})
        self.assertEqual(
            cls_counts["complement_counts"],
            {"count0_complements_to_2": 212,
             "count1_self_complementary": 83,
             "count2_complements_to_0": 1,
             "accept_pairs_with_both": 213,
             "single_cause_pairs": 83,
             "complement_sum_is_2": 296})
        self.assertEqual(
            cls_counts["absorption_counts"],
            {"join_absorbs_meet": 296,
             "meet_absorbs_join": 296,
             "count_absorbs_code": 296,
             "code_absorbed_by_count": 296,
             "bottom_absorbed": 296,
             "top_absorbed": 296})
        self.assertEqual(
            cls_counts["hamming_counts"],
            {"distance0_from_accept": 212,
             "distance1_from_accept": 83,
             "distance2_from_accept": 1,
             "self_distance_zero": 296,
             "complement_distance_two": 296,
             "triangle_via_both": 296})
        self.assertEqual(
            cls_counts["polynomial_counts"],
            {"code_is_polynomial": 296,
             "twice_code": 296,
             "symmetry": 296,
             "count0_code0": 212,
             "count1_code1": 83,
             "count2_code1": 1})
        self.assertEqual(
            cls_counts["joint_realization"],
            {"realized_pairs": ["0:0", "1:1",
                                "2:1"],
             "count_values": [0, 1, 2],
             "code_values": [0, 1],
             "excluded_pairs": ["0:1", "1:0",
                                "2:0"]})
        # Complement witnesses: accept
        # pairs with both, single-cause
        # cells pair, counts sum to 2.
        for (s1, d1), (s2, d2) in (
                (([True], b"hi"),
                 ([False], bytes([0xFF]))),
                (([False], b"hi"),
                 ([True], bytes([0xFF])))):
            self.assertEqual(
                gent.cause_count(s1, d1)
                + gent.cause_count(s2, d2), 2)
        self.assertEqual(
            gent.cause_count([True], b"hi"), 0)
        self.assertEqual(
            gent.cause_count(
                [False], bytes([0xFF])), 2)
        # Absorption witnesses: each cause
        # coordinate absorbs its meet under
        # join and its join under meet, and
        # count/code absorb under max/min.
        for signers, data in (
                ([True], b"hi"),
                ([False], b"hi"),
                ([True], bytes([0xFF])),
                ([False], bytes([0xFF]))):
            cause = gent.rejection_cause(
                signers, data)
            u = cause in ("unsigned-only", "both")
            v = cause in ("invalid-only", "both")
            self.assertEqual(u or (u and v), u)
            self.assertEqual(v or (v and u), v)
            self.assertEqual(u and (u or v), u)
            self.assertEqual(v and (v or u), v)
            count = gent.cause_count(signers, data)
            code = gent.memo_model_code(
                signers, data)
            self.assertEqual(max(count, code), count)
            self.assertEqual(min(count, code), code)
            self.assertEqual(max(0, count), count)
            self.assertEqual(min(2, count), count)
        # Hamming witnesses: accept is
        # distance 1 from each single-cause
        # cell and 2 from both, the
        # single-cause cells are distance 2
        # apart, distance is symmetric and
        # triangular, and count/code move
        # by at most the distance.
        cells = {}
        for signers, data in (
                ([True], b"hi"),
                ([False], b"hi"),
                ([True], bytes([0xFF])),
                ([False], bytes([0xFF]))):
            cause = gent.rejection_cause(
                signers, data)
            cells[cause] = (
                gent.cause_pair(cause),
                gent.cause_count(signers, data),
                gent.memo_model_code(
                    signers, data))
        self.assertEqual(
            gent.hamming_distance(
                cells["accept"][0],
                cells["unsigned-only"][0]), 1)
        self.assertEqual(
            gent.hamming_distance(
                cells["accept"][0],
                cells["invalid-only"][0]), 1)
        self.assertEqual(
            gent.hamming_distance(
                cells["accept"][0],
                cells["both"][0]), 2)
        self.assertEqual(
            gent.hamming_distance(
                cells["unsigned-only"][0],
                cells["invalid-only"][0]), 2)
        for left in cells.values():
            self.assertEqual(
                gent.hamming_distance(
                    left[0], left[0]), 0)
            for right in cells.values():
                dist = gent.hamming_distance(
                    left[0], right[0])
                self.assertEqual(
                    dist,
                    gent.hamming_distance(
                        right[0], left[0]))
                self.assertLessEqual(dist, 2)
                self.assertLessEqual(
                    left[1], right[1] + dist)
                self.assertLessEqual(
                    left[2], right[2] + dist)
                for third in cells.values():
                    self.assertLessEqual(
                        gent.hamming_distance(
                            left[0], third[0]),
                        dist + gent.hamming_distance(
                            right[0], third[0]))
        # Polynomial witnesses: code is
        # count times three minus count
        # over two, twice the code is the
        # numerator, and the polynomial is
        # symmetric under reflection.
        self.assertEqual(
            [gent.code_polynomial(n)
             for n in (0, 1, 2, 3)],
            [0, 1, 1, 0])
        for signers, data in (
                ([True], b"hi"),
                ([False], b"hi"),
                ([True], bytes([0xFF])),
                ([False], bytes([0xFF]))):
            count = gent.cause_count(signers, data)
            code = gent.memo_model_code(
                signers, data)
            self.assertEqual(
                code, gent.code_polynomial(count))
            self.assertEqual(
                code, count * (3 - count) // 2)
            self.assertEqual(
                2 * code, count * (3 - count))
            self.assertEqual(
                gent.code_polynomial(count),
                gent.code_polynomial(3 - count))
        # Realization witnesses: one input
        # per joint pair.
        for signers, data, pair in (
                ([True], b"hi", (0, 0)),
                ([False], b"hi", (1, 1)),
                ([True], bytes([0xFF]), (1, 1)),
                ([False], bytes([0xFF]), (2, 1))):
            self.assertEqual(
                (gent.cause_count(signers, data),
                 gent.memo_model_code(
                     signers, data)), pair)
        # Non-injectivity witnesses: same
        # count, different cells; same
        # code, different counts.
        self.assertEqual(
            gent.cause_count([False], b"hi"),
            gent.cause_count(
                [True], bytes([0xFF])))
        self.assertNotEqual(
            gent.rejection_cause([False], b"hi"),
            gent.rejection_cause(
                [True], bytes([0xFF])))
        self.assertEqual(
            gent.memo_model_code([False], b"hi"),
            gent.memo_model_code(
                [False], bytes([0xFF])))
        self.assertNotEqual(
            gent.cause_count([False], b"hi"),
            gent.cause_count(
                [False], bytes([0xFF])))
        self.assertEqual(
            cls_counts["cause_parity_cross_tab"]
            ["0:even"], 92)
        self.assertEqual(
            cls_counts["cause_parity_cross_tab"]
            ["1:odd"], 71)
        self.assertEqual(
            cls_counts["cause_count_cross_tab"]
            ["0:count0"], 91)
        self.assertEqual(
            cls_counts["cause_count_cross_tab"]
            ["1:count0"], 121)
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
        self.assertEqual(
            cls_counts["orbit_klein_counts"],
            {"orbit_size_four": 296,
             "identity": 296,
             "involution": 296,
             "composition": 296,
             "free": 296,
             "transitive": 296,
             "accept_orbit": 212,
             "both_in_orbit": 296})
        # Klein witnesses: coordinate flips
        # form the Klein four-group on the
        # cause cells; identity fixes, each
        # flip is its own inverse, composition
        # is coordinatewise XOR and abelian,
        # and the orbit of any cell is all
        # four cells, reached exactly once,
        # so the action is transitive and
        # free.
        masks = [(False, False), (True, False),
                 (False, True), (True, True)]
        cells = masks
        for cell in cells:
            self.assertEqual(
                gent.cause_flip((False, False), cell),
                cell)
            orbit = [gent.cause_flip(mask, cell)
                     for mask in masks]
            self.assertEqual(sorted(orbit),
                             sorted(cells))
            self.assertEqual(len(set(orbit)), 4)
            for mask in masks:
                self.assertEqual(
                    gent.cause_flip(
                        mask,
                        gent.cause_flip(mask, cell)),
                    cell)
                if mask != (False, False):
                    self.assertNotEqual(
                        gent.cause_flip(mask, cell),
                        cell)
                for other in masks:
                    self.assertEqual(
                        gent.cause_flip(
                            other,
                            gent.cause_flip(mask, cell)),
                        gent.cause_flip(
                            (mask[0] != other[0],
                             mask[1] != other[1]),
                            cell))
                    self.assertEqual(
                        gent.cause_flip(
                            other,
                            gent.cause_flip(mask, cell)),
                        gent.cause_flip(
                            mask,
                            gent.cause_flip(other, cell)))
        self.assertEqual(
            gent.cause_flip((True, True),
                            (False, False)),
            (True, True))
        self.assertEqual(
            cls_counts["entropy_dyadic_counts"],
            {"weight_one_quarter": 213,
             "weight_two_quarters": 83,
             "code_length_two": 296,
             "kraft_scaled": 296,
             "complement_weight_equal": 296,
             "entropy_bound": 296,
             "accept_weight": 212,
             "both_weight": 1})
        # Dyadic witnesses: count weights
        # 1, 2, 1 quarters summing to four,
        # complement counts weigh the same,
        # every cell has code length two
        # and the four lengths fill the
        # Kraft budget scaled by four.
        self.assertEqual(
            [gent.dyadic_weight(n)
             for n in (0, 1, 2, 3)],
            [1, 2, 1, 0])
        self.assertEqual(
            sum(gent.dyadic_weight(n)
                for n in (0, 1, 2)), 4)
        for signers, data in (
                ([True], b"hi"),
                ([False], b"hi"),
                ([True], bytes([0xFF])),
                ([False], bytes([0xFF]))):
            count = gent.cause_count(
                signers, data)
            self.assertEqual(
                gent.dyadic_weight(count),
                gent.dyadic_weight(2 - count))
            self.assertEqual(
                gent.dyadic_length(
                    gent.rejection_cause(
                        signers, data)), 2)
        self.assertEqual(
            sum(2 ** (2 - gent.dyadic_length(c))
                for c in ("accept",
                          "unsigned-only",
                          "invalid-only", "both")),
            4)
        self.assertEqual(
            cls_counts["swap_symmetry_counts"],
            {"involution": 296,
             "fixed": 213,
             "exchanged": 83,
             "count_invariant": 296,
             "code_invariant": 296,
             "hamming_isometry": 296,
             "complement_commute": 296,
             "accept_fixed": 212})
        # Swap witnesses: accept and both
        # fixed, single-cause cells
        # exchange, involution, count and
        # code invariant, Hamming isometry,
        # complement commute.
        self.assertEqual(
            gent.cause_swap((False, False)),
            (False, False))
        self.assertEqual(
            gent.cause_swap((True, True)),
            (True, True))
        self.assertEqual(
            gent.cause_swap((True, False)),
            (False, True))
        self.assertEqual(
            gent.cause_swap((False, True)),
            (True, False))
        for cell in cells:
            self.assertEqual(
                gent.cause_swap(
                    gent.cause_swap(cell)), cell)
            self.assertEqual(
                sum(gent.cause_swap(cell)),
                sum(cell))
            self.assertEqual(
                min(sum(gent.cause_swap(cell)), 1),
                min(sum(cell), 1))
            self.assertEqual(
                gent.hamming_distance(
                    gent.cause_swap(cell),
                    gent.cause_swap((False, False))),
                gent.hamming_distance(
                    cell, (False, False)))
            self.assertEqual(
                gent.cause_swap(gent.cause_flip(
                    (True, True), cell)),
                gent.cause_flip(
                    (True, True),
                    gent.cause_swap(cell)))
        self.assertEqual(
            cls_counts["de_morgan_counts"],
            {"not_or_is_and_not": 296,
             "not_and_is_or_not": 296,
             "accept_not_or": 212,
             "reject_or": 84,
             "both_and": 1,
             "single_or_not_and": 83,
             "complement": 296,
             "swap_invariant": 296})
        # De Morgan witnesses: accept is
        # not-or, single causes are or
        # without and, both is and, and
        # complement exchanges the
        # connectives under negation.
        self.assertFalse(
            gent.cause_or((False, False)))
        self.assertFalse(
            gent.cause_and((False, False)))
        for cell in ((True, False),
                     (False, True)):
            self.assertTrue(gent.cause_or(cell))
            self.assertFalse(gent.cause_and(cell))
        self.assertTrue(
            gent.cause_or((True, True)))
        self.assertTrue(
            gent.cause_and((True, True)))
        for cell in cells:
            self.assertEqual(
                not gent.cause_or(cell),
                (not cell[0]) and (not cell[1]))
            self.assertEqual(
                not gent.cause_and(cell),
                (not cell[0]) or (not cell[1]))
            self.assertEqual(
                gent.cause_or(gent.cause_flip(
                    (True, True), cell)),
                not gent.cause_and(cell))
            self.assertEqual(
                gent.cause_and(gent.cause_flip(
                    (True, True), cell)),
                not gent.cause_or(cell))
            self.assertEqual(
                gent.cause_or(
                    gent.cause_swap(cell)),
                gent.cause_or(cell))
        self.assertEqual(
            cls_counts["gray_code_counts"],
            {"involution": 296,
             "fixed": 239,
             "exchanged": 57,
             "code_invariant": 296,
             "distance_zero": 239,
             "distance_one": 57,
             "accept_fixed": 212,
             "both_exchanged": 1,
             "cycle_adjacent": 296})
        # Gray witnesses: accept and
        # invalid-only fixed, unsigned-
        # only and both exchanged,
        # involution, code invariant,
        # cycle steps by one coordinate.
        self.assertEqual(
            gent.cause_gray((False, False)),
            (False, False))
        self.assertEqual(
            gent.cause_gray((False, True)),
            (False, True))
        self.assertEqual(
            gent.cause_gray((True, False)),
            (True, True))
        self.assertEqual(
            gent.cause_gray((True, True)),
            (True, False))
        for cell in cells:
            self.assertEqual(
                gent.cause_gray(
                    gent.cause_gray(cell)), cell)
            self.assertEqual(
                gent.cause_or(
                    gent.cause_gray(cell)),
                gent.cause_or(cell))
            self.assertEqual(
                gent.hamming_distance(
                    cell, gent.cause_gray(cell)),
                1 if cell[0] else 0)
            self.assertEqual(
                gent.cause_gray(gent.cause_flip(
                    (True, True), cell)),
                gent.cause_flip(
                    (True, False),
                    gent.cause_gray(cell)))
        cycle = [(False, False), (False, True),
                 (True, True), (True, False)]
        for a, b in zip(cycle, cycle[1:]
                        + cycle[:1], strict=True):
            self.assertEqual(
                gent.hamming_distance(a, b), 1)
        lean = (ROOT / "proof" / "Sbpf.lean"
                ).read_text()
        for name in gent.NEW_THEOREMS:
            self.assertIn(f"theorem {name}", lean)
        self.assertIn("def memoCauseGray", lean)
        self.assertIn("def memoCauseOr", lean)
        self.assertIn("def memoCauseAnd", lean)
        self.assertIn("def memoCauseSwap", lean)
        self.assertIn("def memoDyadicWeight", lean)
        self.assertIn("def memoDyadicLength",
                      lean)
        self.assertIn("def memoCauseFlip", lean)
        self.assertIn("def memoCauseCount", lean)
        self.assertIn("def memoModelCode", lean)
        self.assertIn("def memoExecCorresponds",
                      lean)
        self.assertIn("def memoAcceptsOk", lean)
        r = load_receipt()
        kernel = r["kernel_check"]
        self.assertTrue(kernel["ok"], kernel)
        self.assertTrue(
            kernel["slice_guard_gray_code"]["ok"])
        mutants = kernel[
            "slice_guard_gray_code"]["mutants"]
        self.assertTrue(all(
            m["rejected"] for m in mutants))
        self.assertTrue(any(
            m["name"] == "gray-code-cell-mutant"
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
                      "compose.py")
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
