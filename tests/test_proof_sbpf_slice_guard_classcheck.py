"""Slice-guard-classcheck leg
(proof/sbpf_slice_guard_classcheck.py).

No network: the pinned Memo ELF is the checked-in
fixture; these tests re-derive the three new
executions across the class-code checker values
(signer-truncated-9400 faulting on an unmapped
read at final pc 1034 with trace minimum 282,
class code 0, halt code 0 by fault, no pc 46
visit and no edge, and disagreeing;
third-account-duplicate-marker-119 taking the
pc 46 to pc 0 edge once at first hitting index
4310 then aborting, trace minimum 0, class code
1, halt code 1 by abort, exactly one witness
candidate, not residual, and disagreeing;
signer-truncated-10358 taking the edge twice at
first hitting index 13144 then halting by exit,
trace minimum 0, class code 1, halt code 1 by
exit, exactly one witness candidate, not
residual, and agreeing; no new site and no
census movement, with the neighbouring shapes
and the 150 all-signer differential reaching
new sites 636 / 642 / 643 / 644 in the
interpreter only), the visited/edge union over
the 200 prior kernel-decided receipt traces
plus the new cases (203 executions, census
3358/7024 = 47.8%, conditional jumps both 165
of 629, callx 10/37, abort 2/67, 0xaf
unvisited), the per-case pc facts and trace
spans (every trace reaches pc 7232, 172 of 203
reach pc 0, minima 0x172, 2x5, 62x2, 282x24,
maxima 7232, so the class code recount is 31
code 0 succeeding, 172 code 1 unique-witness
and 0 code 2 residual, each failing trace
first hitting pc 0 after pc 46 at a successor
index with checker true, first edge at the
witness and exactly one witness candidate
index, pc 46 visited only by failing traces
with every visit stepping to pc 0 (245 visits,
245 edge occurrences, 68 failing traces taking
the edge more than once with a unique witness
in all 68), the checker semantic conditions
recounting 31 code 0 (no edge, not residual,
halted), 172 code 1 (failing unique-witness
first-entry-from-46, halted), 0 code 2
(residual, halted) and 0 code 3 (not halted),
sound and complete on all 203, every decided
execution terminal within its fuel (136 exit,
46 abort, 21 fault) so the halt code equals
the class code on all 203 and halt code 3
occurs on none, and 31 code 0, five at minimum
2 and two at 62 below the entry pc,
twenty-four at 282 at the entry pc, none
visiting pc 46, carrying the edge or having a
witness candidate), the slice-guard classcheck
facts (class-code checker values on concrete
pc lists including the residual [282, 7, 0]
counterexample coding 2 with no edge, the
[282, 0, 46, 0] late edge coding 2 with the
edge, and the not-halted lists coding 3 in
every class, and over the visited list, class
code and halt code equality values, class code
and halt code values, succeeding checker,
residual checker and trichotomy values,
candidate checker, witness and checker values,
failing-edge checker / witness / first-edge,
edge and first-zero-from-46, succeeding /
failing class, checker and first-zero values,
pc 46 callImm opcode 133 and immediate -47;
entry values at minima 0, 2, 62, 282 at hi
7232), the remainder facts (37 callx sites
split 10 visited / 27 unvisited, abort visited
1832 / 1834, 0xaf at 2985 / 2992, 204 failing
guard sites, concrete failing site pc 323) and
guard facts, compare them against the
checked-in receipt, check the class-code
checker theorems
(trichotomyClassOk_eq_zero_iff_noEdge_not_
residual, trichotomyClassHaltOk_sound_complete,
trichotomyClassCheck_examples,
serEntry_bridge_distance_trichotomy_class_
check) are stated in proof/Sbpf.lean, and
kernel-check every chunk decide,
census/bitmap/remainder decide and tamper
mutant when a Lean toolchain is present and
MERIDIAN_KERNEL_TESTS=1.
"""


import hashlib
import itertools
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "proof"))

import memo_bridge as mb  # noqa: E402
import proofseat  # noqa: E402
import sbpf  # noqa: E402
import sbpf_bridge_distance as bd  # noqa: E402
import sbpf_fault_char as fc  # noqa: E402
import sbpf_guard_decode as gd  # noqa: E402
import sbpf_guard_discharge as gdis  # noqa: E402
import sbpf_guard_divergence as dv  # noqa: E402
import sbpf_guard_outcome as go  # noqa: E402
import sbpf_halted_char as hc  # noqa: E402
import sbpf_overlay_signers as ov  # noqa: E402
import sbpf_pc_trace as pt  # noqa: E402
import sbpf_signed as ss  # noqa: E402
import sbpf_signer_matrix as sm  # noqa: E402
import sbpf_site_census as sc  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_slice_guard as sg  # noqa: E402
import sbpf_slice_guard_bound as gb  # noqa: E402
import sbpf_slice_guard_classcode as gclasscode  # noqa: E402
import sbpf_slice_guard_classcheck as gent  # noqa: E402
import sbpf_slice_guard_classdecide as gclassdecide  # noqa: E402
import sbpf_slice_guard_compose as gcomp  # noqa: E402
import sbpf_slice_guard_edge as gedge  # noqa: E402
import sbpf_slice_guard_extremal as gext  # noqa: E402
import sbpf_slice_guard_failing_edge as gfailing  # noqa: E402
import sbpf_slice_guard_fuel as gfuel  # noqa: E402
import sbpf_slice_guard_hull as ghull  # noqa: E402
import sbpf_slice_guard_minimal as gmin  # noqa: E402
import sbpf_slice_guard_shape as gs  # noqa: E402
import sbpf_slice_guard_span as gsp  # noqa: E402
import sbpf_slice_guard_span_condition as gsc  # noqa: E402
import sbpf_slice_guard_succeeding as gsucceeding  # noqa: E402
import sbpf_slice_guard_witness as gwit  # noqa: E402
import sbpf_slice_guard_witness_residual as gresidual  # noqa: E402
import sbpf_slice_guard_witness_unique as gunique  # noqa: E402
import sbpf_static_antecedent as sa  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402

RECEIPT = (ROOT / "proof" / "bridge-receipts"
           / "memo-slice-guard-classcheck-"
           "2026-12-31.json")

EXPECTED = {
    # label: (steps, chunks, distinct pcs, new sites,
    #         halt, fault, final pc, logs, syscalls,
    #         agree)
    "signer-truncated-9400": (
        283, 1, 234, [], "fault",
        "fault:unmapped-read:0x400002860+8", 1034,
        [], {}, False),
    "third-account-duplicate-marker-119": (
        4338, 2, 1205, [], "abort",
        "abort", 1832,
        ["Panicked at: 'index out of bounds: the "
         "len is 2 but the index is 119', "
         "/Users/tyeraeulberg/.cache/solana/"
         "v0.13/rust-bpf-sysroot/src/libcore/"
         "slice/mod.rs:2717:10"],
        {"sol_log_": 1, "abort": 1}, False),
    "signer-truncated-10358": (
        15124, 7, 2256, [], "exit",
        None, 322,
        ["Signed by "
         "US517G5965aydkZ46HS38QLi7UQiSojurfbQfKCELFx",
         'Memo (len 2): "hi"'],
        {"sol_log_": 2}, True),
}

EXPECTED_COUNTS = [
    7024, 3358,
    3036, 886, 1110, 0, 980, 209, 544, 37, 222, 0,
    1428, 382, 585, 0, 556, 65, 202, 10, 130, 0,
    629, 332, 165, 43, 89, 0,
    257, 172, 0, 85, 0, 0,
    544, 202, 472, 195, 72, 7, 67, 2, 5, 5,
]

PRIOR_COUNTS = [
    7024, 3358,
    3036, 886, 1110, 0, 980, 209, 544, 37, 222, 0,
    1428, 382, 585, 0, 556, 65, 202, 10, 130, 0,
    629, 332, 165, 43, 89, 0,
    257, 172, 0, 85, 0, 0,
    544, 202, 472, 195, 72, 7, 67, 2, 5, 5,
]

VISITED_CALLX = [5303, 5330, 5571, 5702, 6029,
                 6201, 6502, 6528, 6553, 6560]
UNVISITED_CALLX = [3814, 4536, 4637, 4708, 4747,
                   4827, 4855, 4931, 4959, 5392,
                   5505, 5767, 5795, 5816, 5851,
                   5872, 5894, 5920, 5932, 6089,
                   6112, 6135, 6155, 6585, 6698,
                   6711, 6756]
OBSERVED_EDGES = [[5303, 59], [5303, 62],
                  [5303, 443], [5303, 1595],
                  [5303, 6758], [5303, 6771],
                  [5303, 6999], [5303, 7006],
                  [5330, 2068], [5571, 2068],
                  [5702, 2068], [6029, 2068],
                  [6201, 2036], [6502, 2068],
                  [6528, 2036], [6553, 2068],
                  [6560, 2036]]

NEW_THEOREMS = gent.NEW_THEOREMS


def load_receipt():
    return json.loads(RECEIPT.read_text())


def byte_map(entries):
    out = {}
    for addr, _size, data in reversed(entries):
        for i, b in enumerate(data):
            out[addr + i] = b
    return out


class SliceGuardClasscheckCases(unittest.TestCase):
    def test_receipt_shape_and_pin(self):
        r = load_receipt()
        self.assertTrue(r["elf_pin_matches"])
        self.assertEqual(r["elf_sha256"],
                         mb.MEMO_ELF_SHA256)
        self.assertTrue(r["not_an_audit"])
        self.assertTrue(r["proved"])
        self.assertTrue(any("not proved" in u
                            for u in r["unchecked"]))
        # Distinct kernel-decided inputs go one
        # hundred ninety-seven to two hundred
        # across the bridge legs, and
        # unvisited is not unreachable. The
        # computed bound is composed directly
        # into the proper-slice statement, exact
        # against the entry pc and the failing
        # lddw sites; which span an input not
        # run has is not claimed.
        self.assertTrue(any(
            "two hundred three" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "trichotomyClassHaltOk_sound_"
            "complete" in u
            and "serEntry_bridge_distance_"
            "trichotomy_class_check" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "code 2 and residual and halted" in u
            and "on 172" in u
            and "code 0 and no edge" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "two hundred" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "trichotomyClassOk_eq_iff_same_class" in u
            and "serEntry_bridge_distance_"
            "trichotomy_class_decide" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "code 2 on 0 residual" in u
            and "170 unique-witness" in u
            and "code 0 on 30 succeeding" in u
            and "29,800 of 40,000" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "one hundred ninety-seven" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "trichotomyClassOk_eq_zero_iff" in u
            and "serEntry_bridge_distance_"
            "trichotomy_class" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "code 2 on 0 residual" in u
            and "168 unique-witness" in u
            and "code 0 on 29 succeeding" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "unvisited does not mean" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "succeeding_iff_noEdge_and_not_"
            "residual" in u
            and "serEntry_bridge_distance_"
            "succeeding_no_edge_halt" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "0 residual" in u
            and "166 unique-witness" in u
            and "28 succeeding" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "witness_trichotomy" in u
            and "serEntry_bridge_distance_"
            "witness_residual" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "0 residual" in u
            and "165 unique-witness" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "failingWitnessIndex_unique" in u
            and "serEntry_bridge_distance_"
            "witness_unique" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "163 of the 188" in u
            and "25" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "failingEdge46To0Ok" in u
            and "serEntry_bridge_distance_"
            "failing_edge" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "failing_without_edge_"
            "counterexample" in u
            and "[282, 7, 0]" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "spanStartFailingFrom46" in u
            and "serEntry_bridge_distance_"
            "guard_edge" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "spanStartFirstZero_" in u
            and "_predecessor" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "predecessor entry is pc 46" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "unique least satisfying" in u
            and "input not run" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "entry282_dichotomy" in u
            and "which side" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "161 of the 185" in u
            and "24" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "failSite_in_span" in u
            and "197" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "204" in u and "failing guard" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "all-signer" in u and "27" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "what is characterized and what is not"
            in u
            and "unique least satisfying slice" in u
            and "proper satisfying slice" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "0xaf" in u and "2985" in u
            and "2992" in u
            for u in r["unchecked"]))
        self.assertTrue(any(
            "67 abort" in u and "1832" in u
            for u in r["unchecked"]))
        # Per-case pc facts: head pc is the entry
        # pc, last pc is the final pc, every pc is
        # below the slot count, the guard pc is not
        # in the trace, and the 512-slot entrypoint
        # slice covers only the first 4 steps.
        self.assertEqual(len(r["pc_bounds"]), 3)
        self.assertEqual(
            [row["last_pc"] for row in r["pc_bounds"]],
            [1034, 1832, 322])
        for row in r["pc_bounds"]:
            self.assertEqual(row["head_pc"], 282)
            self.assertEqual(row["entry_pc"], 282)
            self.assertTrue(row["head_is_entry_pc"])
            self.assertEqual(row["last_pc"],
                             row["final_pc"])
            self.assertTrue(row["last_is_final_pc"])
            self.assertEqual(row["trace_length"],
                             row["steps"])
            self.assertTrue(
                row["all_pcs_below_slot_count"])
            self.assertEqual(row["guard_pc"], 7233)
            self.assertTrue(row["guard_not_in_trace"])
            self.assertEqual(row["pc_max"], 7232)
            self.assertEqual(row["slot_count"], 7233)
            self.assertEqual(
                row["entry_slice_prefix_steps"], 4)
            self.assertEqual(
                row["entry_slice_exit_pc"], 803)
        closure = r["static_closure"]
        self.assertEqual(closure["entry_pc"], 282)
        self.assertEqual(closure["closure_size"],
                         3132)
        self.assertEqual(
            closure["closure_in_text_size"], 3132)
        self.assertEqual(closure["closure_min_pc"],
                         0)
        self.assertEqual(closure["closure_max_pc"],
                         7232)
        self.assertEqual(
            closure["closure_out_of_text_pcs"], [])
        self.assertEqual(
            closure["callx_pcs_reached"],
            [4931, 4959, 5303, 5330, 5392, 5571,
             6155])
        self.assertEqual(
            closure["entry_slice_violation_count"], 37)
        self.assertEqual(
            closure["entry_slice_first_violation"],
            [285, 803])
        self.assertEqual(
            closure["guard_slot_794_opcode"], 0x95)
        elf = gent.FIXTURE.read_bytes()
        self.assertEqual(gd.static_closure(elf),
                         closure)
        c = r["census"]
        self.assertEqual(c["prior_case_count"], 200)
        self.assertEqual(c["total_cases"], 203)
        self.assertEqual(c["prior_visited_sites"], 3358)
        self.assertEqual(c["visited_count"], 3358)
        self.assertEqual(c["instruction_starts"], 7024)
        self.assertEqual(c["counts"], EXPECTED_COUNTS)
        self.assertEqual(len(c["counts"]), 44)
        self.assertEqual(
            c["conditional_jump_outcomes"],
            {"unvisited": 332, "both": 165,
             "takenOnly": 43, "fallOnly": 89,
             "noSuccessor": 0})
        self.assertEqual(
            c["ja_outcomes"],
            {"unvisited": 172, "both": 0,
             "takenOnly": 85, "fallOnly": 0,
             "noSuccessor": 0})
        self.assertEqual(c["distinct_edges"], 3598)
        self.assertEqual(c["jump_edge_count"], 547)
        prior = c["prior_census"]
        self.assertEqual(prior["total_cases"], 200)
        self.assertEqual(prior["visited_count"], 3358)
        self.assertEqual(prior["counts"], PRIOR_COUNTS)
        self.assertEqual(
            prior["conditional_jump_outcomes"],
            {"unvisited": 332, "both": 165,
             "takenOnly": 43, "fallOnly": 89,
             "noSuccessor": 0})
        self.assertTrue(r["kernel_check"]["ok"])
        self.assertEqual(
            len(r["kernel_check"]["chunks"]), 10)
        self.assertTrue(all(
            ch["ok"]
            for ch in r["kernel_check"]["chunks"]))
        mutants = r["kernel_check"]["mutants"]
        self.assertEqual(len(mutants), 6)
        self.assertTrue(all(m["rejected"]
                            for m in mutants))
        self.assertTrue(all(m["output_tail"].strip()
                            for m in mutants))
        overlay = r["kernel_check"]["overlay"]
        self.assertTrue(overlay["ok"])
        self.assertEqual(len(overlay["boundaries"]), 7)
        self.assertEqual(len(overlay["mutants"]), 2)
        self.assertTrue(all(m["rejected"]
                            for m in overlay["mutants"]))
        census_kernel = r["kernel_check"]["census"]
        self.assertTrue(census_kernel["ok"])
        self.assertEqual(
            [d["name"]
             for d in census_kernel["decides"]],
            ["census", "bitmap"])
        self.assertTrue(all(
            d["ok"] for d in census_kernel["decides"]))
        self.assertEqual(
            [m["name"]
             for m in census_kernel["mutants"]],
            ["census-mutant-bitmap",
             "census-mutant-edge", "bitmap-mutant"])
        self.assertTrue(all(
            m["rejected"]
            for m in census_kernel["mutants"]))
        self.assertTrue(all(
            m["output_tail"].strip()
            for m in census_kernel["mutants"]))
        rem_kernel = r["kernel_check"][
            "slice_guard_classcheck"]
        self.assertTrue(rem_kernel["ok"])
        self.assertEqual(rem_kernel["callx_total"], 37)
        self.assertEqual(rem_kernel["callx_visited"], 10)
        self.assertEqual(
            rem_kernel["callx_unvisited"], 27)
        self.assertEqual(
            rem_kernel["guard_fail_count"], 204)
        self.assertEqual(
            [m["name"] for m in rem_kernel["mutants"]],
            ["remainder-callx-mutant",
             "checker-boundary-mutant",
             "witness-checker-mutant",
             "witness-first-zero-mutant",
             "witness-pc46-mutant",
             "classify-succeeding-mutant",
             "classify-failing-mutant",
             "edge-mutant",
             "first-zero-from-46-mutant",
             "failing-edge-checker-mutant",
             "failing-edge-witness-mutant",
             "first-edge-mutant",
             "witness-unique-candidate-mutant",
             "witness-unique-near-miss-mutant",
             "witness-residual-mutant",
             "witness-residual-unique-mutant",
             "succeeding-residual-mutant",
             "succeeding-halt-mutant",
             "succeeding-edge-mutant",
             "classcode-zero-mutant",
             "classcode-residual-mutant",
             "classcode-halt-mutant",
             "classdecide-eq-mutant",
             "classdecide-halt-eq-mutant",
             "classdecide-visited-mutant",
             "classcheck-code-mutant",
             "classcheck-residual-mutant",
             "classcheck-visited-mutant",
             "span-mutant",
             "minimality-mutant",
             "hull-mutant", "compose-mutant", "entry-base-mutant",
             "entry-guard-mutant",
             "entry-proper-mutant"])
        self.assertTrue(all(
            m["rejected"]
            for m in rem_kernel["mutants"]))
        rem = r["remainder"]
        self.assertEqual(rem["slot_count"], 7233)
        self.assertEqual(rem["callx_total"], 37)
        self.assertEqual(rem["callx_visited"],
                         VISITED_CALLX)
        self.assertEqual(rem["callx_unvisited"],
                         UNVISITED_CALLX)
        self.assertEqual(
            sorted(rem["callx_visited"]
                   + rem["callx_unvisited"]),
            rem["callx_sites"])
        self.assertEqual(rem["abort_total"], 67)
        self.assertEqual(rem["abort_visited"],
                         [1832, 1834])
        self.assertEqual(
            rem["abort_unvisited_count"], 65)
        self.assertEqual(rem["opcode_af_sites"],
                         [2985, 2992])
        self.assertEqual(rem["guard_fail_count"], 204)
        self.assertEqual(rem["guard_ok_count"], 7029)
        self.assertEqual(
            rem["guard_site_323"],
            {"pc": 323, "slice_base": 282,
             "slice_slots": 42, "opcode": 0x18,
             "dst": 3, "low": 0, "high": 3,
             "full": 12884901888, "next_pc": 325,
             "is_failing_site": True})
        self.assertEqual(
            rem_kernel["guard_site_323"],
            rem["guard_site_323"])
        bound = rem["slice_guard_classcheck"]
        self.assertEqual(bound["slot_count"], 7233)
        self.assertEqual(bound["last_pc"], 7232)
        self.assertEqual(bound["last_opcode"], 0x95)
        self.assertTrue(bound["last_is_exit"])
        self.assertTrue(bound["guard_decode_ok_last"])
        self.assertEqual(bound["entry_pc"], 282)
        self.assertEqual(bound["entry_opcode"], 0xBF)
        self.assertFalse(bound["entry_is_lddw"])
        self.assertTrue(
            bound["guard_decode_ok_entry"])
        self.assertFalse(
            bound["checker_proper_base282_n6950"])
        self.assertEqual(
            bound["failing_sites_in_entry_slice"],
            197)
        self.assertEqual(
            bound[
                "first_failing_site_at_or_after_entry"],
            323)
        self.assertTrue(bound["visited_contains_zero"])
        self.assertTrue(bound["visited_contains_last"])
        self.assertTrue(
            bound["checker_boundary_base0_n7232"])
        self.assertFalse(bound["checker_base1_n7232"])
        self.assertFalse(bound["checker_base0_n7231"])
        self.assertTrue(
            bound["checker_widened_base0_n7233"])
        self.assertTrue(
            bound["checker_widened_base0_n8000"])
        span = bound["span"]
        self.assertEqual(span["total_cases"], 203)
        self.assertEqual(span["reaches_last_count"],
                         203)
        self.assertEqual(
            span["reaches_both_extremes_count"], 172)
        self.assertEqual(
            span["trace_minima"],
            {"0": 172, "2": 5, "62": 2, "282": 24})
        self.assertEqual(span["trace_maxima"],
                         {"7232": 203})
        self.assertEqual(
            len(span["nonzero_minimum_cases"]), 31)
        self.assertEqual(len(span["rows"]), 203)
        for row in span["rows"]:
            self.assertEqual(row["trace_max"], 7232)
            self.assertTrue(row["reaches_last"])
            self.assertEqual(row["reaches_zero"],
                             row["trace_min"] == 0)
            self.assertEqual(row["checker_ok"],
                             not row["reaches_zero"])
            if row["reaches_zero"]:
                self.assertTrue(
                    row["first_zero_from_46"])
                self.assertGreater(row["pc46_count"], 0)
                self.assertEqual(
                    row["edge46_to_0_count"],
                    row["pc46_count"])
                self.assertEqual(
                    row["predecessor_pc"], 46)
                self.assertIsNotNone(
                    row["first_zero_index"])
                self.assertGreaterEqual(
                    row["first_zero_index"], 1)
                self.assertTrue(row["failing_edge_ok"])
                self.assertEqual(
                    row["failing_edge_witness"],
                    row["first_zero_index"] - 1)
                self.assertEqual(
                    row["first_edge_index"],
                    row["failing_edge_witness"])
                self.assertEqual(
                    row["witness_candidate_indices"],
                    [row["failing_edge_witness"]])
                self.assertEqual(
                    row["witness_candidate_count"], 1)
            else:
                self.assertFalse(
                    row["first_zero_from_46"])
                self.assertEqual(row["pc46_count"], 0)
                self.assertEqual(
                    row["edge46_to_0_count"], 0)
                self.assertIsNone(
                    row["first_zero_index"])
                self.assertIsNone(
                    row["predecessor_pc"])
                self.assertFalse(row["failing_edge_ok"])
                self.assertIsNone(
                    row["failing_edge_witness"])
                self.assertIsNone(row["first_edge_index"])
                self.assertEqual(
                    row["witness_candidate_indices"], [])
                self.assertEqual(
                    row["witness_candidate_count"], 0)
            self.assertTrue(row["boundary_hypothesis"])
            self.assertFalse(row["residual_ok"])
            self.assertEqual(
                row["trichotomy_class"],
                "unique-witness" if row["reaches_zero"]
                else "succeeding")
            self.assertIn(row["halt"],
                          ("exit", "abort", "fault"))
            self.assertTrue(row["halted_ok"])
            self.assertEqual(row["no_edge_ok"],
                             not row["reaches_zero"])
            self.assertEqual(
                row["succeeding_no_edge_halt_ok"],
                not row["reaches_zero"])
            self.assertEqual(
                row["class_code"],
                1 if row["reaches_zero"] else 0)
            self.assertEqual(
                row["class_halt_code"],
                row["class_code"])
        self.assertEqual(span["checker_true_count"],
                         31)
        self.assertEqual(span["checker_false_count"],
                         172)
        self.assertEqual(span["succeeding_count"], 31)
        self.assertEqual(span["failing_count"], 172)
        self.assertTrue(
            span["failing_first_zero_all_successor"])
        self.assertEqual(
            span["predecessor_edge_counts"],
            {"46->0": 172})
        self.assertEqual(
            span["first_zero_index_min"], 925)
        self.assertEqual(
            span["first_zero_index_max"], 20969)
        self.assertEqual(span["predecessor_pcs"],
                         [46])
        self.assertEqual(span["predecessor_counts"],
                         {"46": 172})
        self.assertEqual(span["zero_count_min"], 2)
        self.assertEqual(span["zero_count_max"], 8)
        self.assertEqual(
            span["zero_counts"],
            {"2": 104, "4": 64, "6": 3, "8": 1})
        self.assertEqual(
            span["failing_first_zero_from_46_count"],
            172)
        self.assertEqual(
            span["succeeding_pc46_visit_count"], 0)
        self.assertEqual(
            span["succeeding_edge46_count"], 0)
        self.assertEqual(span["pc46_visit_total"], 245)
        self.assertEqual(
            span["edge46_to_0_total"], 245)
        self.assertEqual(
            span["succeeding_below_entry_count"], 7)
        self.assertEqual(
            span["succeeding_at_entry_count"], 24)
        self.assertEqual(
            span["succeeding_minima"],
            {"2": 5, "62": 2, "282": 24})
        self.assertEqual(span["unique_witness_count"],
                         172)
        self.assertEqual(
            span["failing_no_witness_count"], 0)
        self.assertEqual(
            span["succeeding_no_witness_count"], 31)
        self.assertEqual(
            span["witness_candidate_total"], 172)
        self.assertEqual(
            span["failing_multiple_edge_count"], 68)
        self.assertEqual(
            span["multiple_edge_unique_witness_count"],
            68)
        self.assertEqual(span["residual_count"], 0)
        self.assertEqual(
            span["trichotomy_counts"],
            {"succeeding": 31,
             "unique-witness": 172,
             "residual": 0})
        self.assertEqual(
            span["class_code_counts"],
            {"0": 31, "1": 172, "2": 0})
        self.assertEqual(
            span["class_halt_code_counts"],
            {"0": 31, "1": 172, "2": 0, "3": 0})
        self.assertEqual(
            span["halt_counts"],
            {"exit": 136, "abort": 46,
             "fault": 21})
        self.assertEqual(span["halted_count"], 203)
        self.assertEqual(span["no_edge_count"], 31)
        self.assertEqual(span["edge_trace_count"],
                         172)
        self.assertEqual(
            span["succeeding_no_edge_halt_count"],
            31)
        self.assertEqual(
            span["succeeding_and_halted_count"], 31)
        self.assertEqual(
            span["failing_no_edge_halt_count"], 0)
        self.assertEqual(
            span["succeeding_halted_count"], 31)
        self.assertEqual(
            rem_kernel["slice_guard_classcheck"],
            {k: bound[k] for k in (
                "slot_count", "last_pc", "last_opcode",
                "last_is_exit", "guard_decode_ok_last",
                "entry_pc", "entry_opcode",
                "entry_is_lddw",
                "guard_decode_ok_entry",
                "checker_proper_base282_n6950",
                "failing_sites_in_entry_slice",
                "first_failing_site_at_or_after_entry",
                "visited_contains_zero",
                "visited_contains_last",
                "checker_boundary_base0_n7232",
                "checker_base1_n7232",
                "checker_base0_n7231",
                "checker_widened_base0_n7233",
                "checker_widened_base0_n8000",
                "span_values", "minimal_end_values",
                "minimal_values", "hull_values",
                "compose_values", "entry_values",
                "entry_classification",
                "witness_values",
                "classify_values",
                "visited_succeeding_ok",
                "visited_failing_ok",
                "classify_classification",
                "edge_values",
                "visited_edge46_to_0_ok",
                "visited_first_zero_from_46_ok",
                "edge_classification",
                "failing_edge_values",
                "visited_failing_edge_ok",
                "visited_failing_edge_witness",
                "visited_first_edge",
                "failing_edge_classification",
                "witness_unique_values",
                "visited_witness_candidate_ok_0",
                "visited_witness_candidates",
                "witness_unique_classification",
                "residual_values",
                "visited_residual_ok",
                "visited_trichotomy_class",
                "residual_classification",
                "succeeding_values",
                "visited_succeeding_no_edge_"
                "halt_ok",
                "visited_no_edge_ok",
                "succeeding_classification",
                "classcode_values",
                "visited_class_code",
                "visited_class_halt_code",
                "classcode_classification",
                "classdecide_values",
                "visited_code_eq_residual",
                "visited_code_eq_succeeding",
                "visited_halt_code_eq_residual",
                "classdecide_classification",
                "classcheck_values",
                "visited_halt_code_check",
                "visited_edge_check",
                "visited_first_zero_check",
                "visited_residual_check",
                "classcheck_classification",
                "visited_checker_ok",
                "visited_first_zero",
                "pc46_opcode", "pc46_imm",
                "pc46_target",
                "witness_classification")})
        self.assertEqual(
            gent.remainder_facts(
                elf, r["census"],
                gent.outcome_cases(elf)), rem)
        # Python checker mirror agrees at and
        # beside the boundary.
        visited = set(rem["visited_sites"])
        fail = set(gd.guard_facts(elf)["fail_sites"])
        self.assertTrue(gent.slice_guard_checker(
            visited, 0, 7232, 7233, fail))
        self.assertFalse(gent.slice_guard_checker(
            visited, 1, 7232, 7233, fail))
        self.assertFalse(gent.slice_guard_checker(
            visited, 0, 7231, 7233, fail))
        self.assertTrue(gent.slice_guard_checker(
            visited, 0, 7233, 7233, fail))
        self.assertTrue(gent.slice_guard_checker(
            visited, 0, 8000, 7233, fail))
        # The proper computed entry slice fails
        # over the union, which contains pc 0.
        self.assertFalse(gent.slice_guard_checker(
            visited, 282, 6950, 7233, fail))
        # Span boolean mirror: exact values at
        # the decided spans and the failing-hi
        # span, and the receipt rows match the
        # module table.
        self.assertEqual(
            [(row["lo"], row["hi"], row["base"],
              row["n"], row["ok"])
             for row in bound["span_values"]],
            gent.SPAN_VALUES)
        for lo, hi, base, n, ok in gent.SPAN_VALUES:
            self.assertEqual(
                gent.slice_guard_span_ok(
                    lo, hi, base, n, fail), ok,
                (lo, hi, base, n))
        # Minimal-end and minimality boolean
        # mirrors: exact values at the decided
        # spans, wider/inside and failing hi 323,
        # and the receipt rows match the module
        # tables.
        self.assertEqual(
            [(row["hi"], row["end"])
             for row in bound["minimal_end_values"]],
            gent.MINIMAL_END_VALUES)
        self.assertEqual(
            [(row["hi"], row["end"])
             for row in bound["minimal_end_values"]],
            [(7232, 7232), (322, 322), (323, 324)])
        for hi, end in gent.MINIMAL_END_VALUES:
            self.assertEqual(
                gent.slice_guard_minimal_end(hi, fail),
                end, hi)
        self.assertEqual(
            [(row["lo"], row["hi"], row["base"],
              row["n"], row["ok"])
             for row in bound["minimal_values"]],
            gent.MINIMAL_VALUES)
        for lo, hi, base, n, ok in gent.MINIMAL_VALUES:
            self.assertEqual(
                gent.slice_guard_is_minimal_ok(
                    lo, hi, base, n, fail), ok,
                (lo, hi, base, n))
        # True exactly at the span hulls; false
        # wider (satisfying but not minimal),
        # inside, and ending at failing hi 323.
        self.assertTrue(gent.slice_guard_is_minimal_ok(
            0, 7232, 0, 7232, fail))
        self.assertTrue(gent.slice_guard_is_minimal_ok(
            282, 7232, 282, 6950, fail))
        self.assertTrue(gent.slice_guard_is_minimal_ok(
            282, 323, 282, 42, fail))
        self.assertFalse(gent.slice_guard_is_minimal_ok(
            0, 7232, 0, 7233, fail))
        self.assertFalse(gent.slice_guard_is_minimal_ok(
            282, 7232, 282, 6951, fail))
        self.assertFalse(gent.slice_guard_is_minimal_ok(
            0, 7232, 0, 7231, fail))
        self.assertFalse(gent.slice_guard_is_minimal_ok(
            282, 323, 282, 41, fail))
        # Hull mirrors: exact base / end / width
        # and span / minimality at the hull for
        # the hull values, and the receipt rows
        # match the module table. The canonical
        # one-sided widenings and the minimal
        # slice with a wider slice hull to the
        # minimal slice; hulls tight on one side
        # only or on neither satisfy but are not
        # minimal; ending exactly at failing
        # hi 323 does not satisfy.
        self.assertEqual(
            [(row["lo"], row["hi"], row["base1"],
              row["n1"], row["base2"], row["n2"],
              row["hull_base"], row["hull_end"],
              row["hull_width"], row["span_ok"],
              row["is_minimal"])
             for row in bound["hull_values"]],
            gent.HULL_VALUES)
        for (lo, hi, base1, n1, base2, n2,
             hull_base, hull_end, hull_width,
             span_ok, is_minimal) in gent.HULL_VALUES:
            self.assertEqual(
                gent.slice_guard_hull_base(base1, base2),
                hull_base, (base1, base2))
            self.assertEqual(
                gent.slice_guard_hull_end(
                    base1, n1, base2, n2),
                hull_end, (base1, n1, base2, n2))
            self.assertEqual(
                gent.slice_guard_hull_width(
                    base1, n1, base2, n2),
                hull_width, (base1, n1, base2, n2))
            self.assertEqual(
                hull_base + hull_width, hull_end)
            self.assertEqual(
                gent.slice_guard_span_ok(
                    lo, hi, hull_base, hull_width,
                    fail), span_ok, (lo, hi))
            self.assertEqual(
                gent.slice_guard_is_minimal_ok(
                    lo, hi, hull_base, hull_width,
                    fail), is_minimal, (lo, hi))
            # Hull is commutative in the mirror.
            self.assertEqual(
                gent.slice_guard_hull_base(base2, base1),
                hull_base)
            self.assertEqual(
                gent.slice_guard_hull_end(
                    base2, n2, base1, n1),
                hull_end)
        self.assertEqual(
            gent.slice_guard_hull_base(282, 0), 282)
        self.assertEqual(
            gent.slice_guard_hull_width(
                282, 6951, 0, 7232), 6950)
        self.assertTrue(gent.slice_guard_span_ok(
            282, 7232, 282, 6950, fail))
        self.assertFalse(gent.slice_guard_span_ok(
            282, 323, 282, 41, fail))
        # Compose mirror: the pair computed from
        # the span alone at the decided spans and
        # the failing-hi span, span/minimality
        # booleans at the computed pair, proper
        # exactly when lo is above 0, width
        # exactly the span width except at the
        # failing-hi span, base exactly the entry
        # pc exactly at lo 282, end never a
        # failing site, and the receipt rows
        # match the module table. At lo 282 the
        # computed slice starts exactly at the
        # entry pc; at lo 0 it is the whole text.
        self.assertEqual(
            [(row["lo"], row["hi"], row["base"],
              row["width"], row["end"],
              row["span_ok"], row["is_minimal"],
              row["proper"],
              row["width_eq_span_width"],
              row["base_eq_entry"],
              row["end_in_fail_sites"])
             for row in bound["compose_values"]],
            gent.COMPOSE_VALUES)
        for (lo, hi, base, width, end, _span_ok,
             _is_minimal, proper, width_eq_span,
             base_eq_entry, end_in_fail) in \
                gent.COMPOSE_VALUES:
            self.assertEqual(
                gent.slice_guard_compose_minimal(
                    lo, hi, fail),
                (base, width), (lo, hi))
            self.assertEqual(base + width, end)
            self.assertEqual(base, lo)
            self.assertEqual(proper, lo > 0)
            self.assertEqual(width_eq_span,
                             width == hi - lo)
            self.assertEqual(base_eq_entry,
                             base == 282)
            self.assertEqual(end_in_fail,
                             end in fail)
            self.assertFalse(end_in_fail)
            # Width trapped between span width
            # and one more.
            self.assertLessEqual(hi - lo, width)
            self.assertLessEqual(width, hi + 1 - lo)
            self.assertTrue(gent.slice_guard_span_ok(
                lo, hi, base, width, fail))
            self.assertTrue(
                gent.slice_guard_is_minimal_ok(
                    lo, hi, base, width, fail))
            # One step wider satisfies but is not
            # the computed pair: minimality fails.
            self.assertFalse(
                gent.slice_guard_is_minimal_ok(
                    lo, hi, base, width + 1, fail))
        self.assertEqual(
            gent.slice_guard_compose_minimal(
                282, 7232, fail), (282, 6950))
        self.assertEqual(
            gent.slice_guard_compose_minimal(
                0, 7232, fail), (0, 7232))
        self.assertEqual(
            gent.slice_guard_compose_minimal(
                282, 323, fail), (282, 42))
        # Entry mirror: the criterion at the
        # decided minima. Minimum 0 is the
        # failing shape (reaches pc 0, computed
        # slice not proper, no proper slice
        # containing 282); 2, 62 and 282 are
        # the succeeding shapes (past pc 0,
        # computed slice proper and containing
        # 282, base exactly the entry pc
        # exactly at 282).
        self.assertEqual(
            [(row["lo"], row["base"],
              row["width"], row["end"],
              row["proper"],
              row["base_eq_entry"],
              row["contains_entry"],
              row["span_ok"], row["is_minimal"],
              row["reaches_zero"],
              row["proper_exists"])
             for row in bound["entry_values"]],
            gent.ENTRY_VALUES)
        for (lo, base, width, end, proper,
             base_eq_entry, contains_entry,
             span_ok, is_minimal, reaches_zero,
             proper_exists) in gent.ENTRY_VALUES:
            self.assertEqual(base, lo)
            self.assertEqual(width, 7232 - lo)
            self.assertEqual(end, 7232)
            self.assertEqual(proper, lo > 0)
            self.assertEqual(proper_exists, lo > 0)
            self.assertEqual(reaches_zero, lo == 0)
            self.assertEqual(base_eq_entry,
                             lo == 282)
            self.assertTrue(contains_entry)
            self.assertLessEqual(base, 282)
            self.assertLessEqual(282, end)
            self.assertTrue(span_ok)
            self.assertTrue(is_minimal)
            self.assertEqual(
                gent.slice_guard_compose_minimal(
                    lo, 7232, fail), (base, width))
        cls = bound["entry_classification"]
        self.assertEqual(cls["entry_pc"], 282)
        self.assertEqual(cls["total_cases"], 203)
        self.assertEqual(
            cls["reaches_zero_count"], 172)
        self.assertEqual(cls["past_zero_count"], 31)
        self.assertEqual(cls["failing_count"], 172)
        self.assertEqual(
            cls["succeeding_count"], 31)
        self.assertEqual(
            cls["trace_minima"],
            {"0": 172, "2": 5, "62": 2,
             "282": 24})
        self.assertEqual(
            len(cls["nonzero_minimum_labels"]), 31)
        self.assertIn("signer-truncated-9400",
                      cls["nonzero_minimum_labels"])
        self.assertIn("three-accounts-truncated-31022",
                      cls["nonzero_minimum_labels"])
        self.assertIn("two-accounts-truncated-20687",
                      cls["nonzero_minimum_labels"])
        self.assertNotIn(
            "two-accounts-truncated-20688",
            cls["nonzero_minimum_labels"])
        self.assertIn("signer-truncated-10351",
                      cls["nonzero_minimum_labels"])
        self.assertNotIn(
            "second-account-duplicate-marker-104",
            cls["nonzero_minimum_labels"])
        # Witness values: checker / first-zero
        # mirrors on concrete lists, visited
        # list false / some 0, pc 46 callImm.
        self.assertEqual(
            [(row["pcs"], row["checker_ok"],
              row["first_zero"])
             for row in bound["witness_values"]],
            gent.WITNESS_VALUES)
        for pcs, ok, first in gent.WITNESS_VALUES:
            self.assertEqual(
                gent.span_start_proper_ok(pcs), ok)
            self.assertEqual(
                gent.span_start_first_zero(pcs),
                first)
            self.assertEqual(ok, 0 not in pcs)
            if first is not None:
                self.assertEqual(pcs[first], 0)
                self.assertNotIn(0, pcs[:first])
        self.assertFalse(bound["visited_checker_ok"])
        self.assertEqual(bound["visited_first_zero"],
                         0)
        self.assertEqual(bound["pc46_opcode"], 133)
        self.assertEqual(bound["pc46_imm"], -47)
        self.assertEqual(bound["pc46_target"], 0)
        wcls = bound["witness_classification"]
        self.assertEqual(wcls["total_cases"], 203)
        self.assertEqual(wcls["checker_true_count"],
                         31)
        self.assertEqual(
            wcls["checker_false_count"], 172)
        self.assertEqual(wcls["predecessor_pcs"],
                         [46])
        self.assertEqual(wcls["predecessor_counts"],
                         {"46": 172})
        # Classify values: succeeding / failing
        # mirrors exact opposites on concrete
        # lists, visited list false / true.
        self.assertEqual(
            [(row["pcs"], row["succeeding_ok"],
              row["failing_ok"])
             for row in bound["classify_values"]],
            gent.CLASSIFY_VALUES)
        for pcs, sok, fok in gent.CLASSIFY_VALUES:
            self.assertEqual(
                gent.span_start_succeeding_ok(pcs),
                sok)
            self.assertEqual(
                gent.span_start_failing_ok(pcs), fok)
            self.assertEqual(sok, not fok)
            self.assertEqual(sok, 0 not in pcs)
        self.assertFalse(bound["visited_succeeding_ok"])
        self.assertTrue(bound["visited_failing_ok"])
        ccls = bound["classify_classification"]
        self.assertEqual(ccls["total_cases"], 203)
        self.assertEqual(ccls["succeeding_count"], 31)
        self.assertEqual(ccls["failing_count"], 172)
        self.assertTrue(
            ccls["failing_first_zero_all_successor"])
        self.assertEqual(
            ccls["predecessor_edge_counts"],
            {"46->0": 172})
        # Edge values: mirrors on concrete lists,
        # visited list false / false, recount.
        self.assertEqual(
            [(row["pcs"], row["edge46_to_0_ok"],
              row["first_zero_from_46_ok"])
             for row in bound["edge_values"]],
            gent.EDGE_VALUES)
        for pcs, eok, fok in gent.EDGE_VALUES:
            self.assertEqual(
                gent.edge46_to_0_ok(pcs), eok)
            self.assertEqual(
                gent.first_zero_from_46_ok(pcs), fok)
            if fok:
                self.assertTrue(eok)
                self.assertIn(0, pcs)
            if 0 not in pcs:
                self.assertFalse(eok)
                self.assertFalse(fok)
        self.assertFalse(
            bound["visited_edge46_to_0_ok"])
        self.assertFalse(
            bound["visited_first_zero_from_46_ok"])
        ecls = bound["edge_classification"]
        self.assertEqual(ecls["total_cases"], 203)
        self.assertEqual(ecls["succeeding_count"], 31)
        self.assertEqual(ecls["failing_count"], 172)
        self.assertEqual(
            ecls["failing_first_zero_from_46_count"],
            172)
        self.assertEqual(
            ecls["succeeding_pc46_visit_count"], 0)
        self.assertEqual(
            ecls["succeeding_edge46_count"], 0)
        self.assertEqual(ecls["pc46_visit_total"], 245)
        self.assertEqual(
            ecls["edge46_to_0_total"], 245)
        self.assertEqual(
            ecls["succeeding_below_entry_count"], 7)
        self.assertEqual(
            ecls["succeeding_at_entry_count"], 24)
        self.assertEqual(
            ecls["succeeding_minima"],
            {"2": 5, "62": 2, "282": 24})
        # Failing-edge values: checker / witness
        # / first-edge mirrors on concrete lists
        # including the [282, 7, 0]
        # counterexample, visited list
        # false / none / none, recount.
        self.assertEqual(
            [(row["pcs"], row["failing_edge_ok"],
              row["witness"], row["first_edge"])
             for row in bound["failing_edge_values"]],
            gent.FAILING_EDGE_VALUES)
        for pcs, ok, wit, first in \
                gent.FAILING_EDGE_VALUES:
            self.assertEqual(
                gent.failing_edge_ok(pcs), ok)
            self.assertEqual(
                gent.failing_edge_witness(pcs), wit)
            self.assertEqual(
                gent.first_edge_46_to_0(pcs), first)
            self.assertEqual(
                ok, gent.first_zero_from_46_ok(pcs))
            if ok:
                self.assertEqual(pcs[wit], 46)
                self.assertEqual(pcs[wit + 1], 0)
                self.assertNotIn(0, pcs[:wit + 1])
        self.assertFalse(
            bound["visited_failing_edge_ok"])
        self.assertIsNone(
            bound["visited_failing_edge_witness"])
        self.assertIsNone(bound["visited_first_edge"])
        fcls = bound["failing_edge_classification"]
        self.assertEqual(fcls["total_cases"], 203)
        self.assertEqual(fcls["succeeding_count"], 31)
        self.assertEqual(fcls["failing_count"], 172)
        self.assertEqual(
            fcls["failing_edge_count"], 172)
        self.assertEqual(
            fcls["succeeding_failing_edge_count"], 0)
        self.assertEqual(
            fcls["boundary_hypothesis_count"], 203)
        self.assertEqual(
            fcls["first_edge_equals_witness_count"],
            172)
        self.assertEqual(
            fcls["failing_edge_witness_min"], 924)
        self.assertEqual(
            fcls["failing_edge_witness_max"], 20968)
        # Witness-unique values: candidate
        # checker mirrors on concrete lists
        # including the second-edge and
        # near-miss shapes, visited list
        # candidate false at index 0 with no
        # candidate, recount.
        self.assertEqual(
            [(row["pcs"],
              [(c["k"], c["candidate_ok"])
               for c in row["candidates"]],
              row["witness"], row["checker_ok"])
             for row in bound["witness_unique_values"]],
            gent.WITNESS_UNIQUE_VALUES)
        for pcs, cands, wit, ok in \
                gent.WITNESS_UNIQUE_VALUES:
            for k, cok in cands:
                self.assertEqual(
                    gent.failing_witness_index_ok(
                        pcs, k), cok, (pcs, k))
            self.assertEqual(
                gent.failing_witness_candidates(pcs),
                [wit] if wit is not None else [])
            self.assertEqual(
                gent.failing_edge_witness(pcs), wit)
            self.assertEqual(
                gent.failing_edge_ok(pcs), ok)
            self.assertEqual(ok, wit is not None)
        # Second edge occurrence is not a
        # second candidate; near-miss edge is
        # no candidate.
        self.assertEqual(
            gent.failing_witness_candidates(
                [282, 46, 0, 46, 0]), [1])
        self.assertFalse(
            gent.failing_witness_index_ok(
                [282, 46, 0, 46, 0], 3))
        self.assertEqual(
            gent.failing_witness_candidates(
                [282, 0, 46, 0]), [])
        self.assertFalse(
            bound["visited_witness_candidate_ok_0"])
        self.assertEqual(
            bound["visited_witness_candidates"], [])
        ucls = bound["witness_unique_classification"]
        self.assertEqual(ucls["total_cases"], 203)
        self.assertEqual(ucls["succeeding_count"], 31)
        self.assertEqual(ucls["failing_count"], 172)
        self.assertEqual(
            ucls["unique_witness_count"], 172)
        self.assertEqual(
            ucls["failing_no_witness_count"], 0)
        self.assertEqual(
            ucls["succeeding_no_witness_count"], 31)
        self.assertEqual(
            ucls["witness_candidate_total"], 172)
        self.assertEqual(
            ucls["failing_multiple_edge_count"], 68)
        self.assertEqual(
            ucls["multiple_edge_unique_witness_count"],
            68)
        self.assertEqual(
            ucls["boundary_hypothesis_count"], 203)
        # Residual values: residual checker /
        # trichotomy mirrors on concrete lists
        # including the counterexample, near-miss
        # and head-entry shapes, visited list
        # residual true, recount 31 / 172 / 0.
        self.assertEqual(
            [(row["pcs"], row["residual_ok"],
              row["trichotomy_class"])
             for row in bound["residual_values"]],
            gent.RESIDUAL_VALUES)
        for pcs, rok, rcls_name in \
                gent.RESIDUAL_VALUES:
            self.assertEqual(
                gent.failing_without_witness_ok(pcs),
                rok, pcs)
            self.assertEqual(
                gent.trichotomy_class(pcs),
                rcls_name, pcs)
            self.assertEqual(
                rok, rcls_name == "residual")
        self.assertTrue(
            gent.failing_without_witness_ok(
                [282, 7, 0]))
        self.assertTrue(
            gent.failing_without_witness_ok(
                [282, 0, 46, 0]))
        self.assertTrue(
            gent.failing_without_witness_ok([0]))
        self.assertFalse(
            gent.failing_without_witness_ok(
                [282, 46, 0]))
        self.assertFalse(
            gent.failing_without_witness_ok([282]))
        self.assertTrue(bound["visited_residual_ok"])
        self.assertEqual(
            bound["visited_trichotomy_class"],
            "residual")
        rcls = bound["residual_classification"]
        self.assertEqual(rcls["total_cases"], 203)
        self.assertEqual(rcls["succeeding_count"], 31)
        self.assertEqual(
            rcls["unique_witness_count"], 172)
        self.assertEqual(rcls["residual_count"], 0)
        self.assertEqual(
            rcls["trichotomy_counts"],
            {"succeeding": 31,
             "unique-witness": 172,
             "residual": 0})
        self.assertEqual(
            rcls["boundary_hypothesis_count"], 203)
        # Succeeding values: checker mirrors on
        # concrete lists including the not-halted
        # and residual shapes, visited list
        # checker true halted though residual,
        # recount 31 / 172 / 0 with halt counts.
        self.assertEqual(
            [(row["pcs"], row["halted"],
              row["checker_ok"],
              row["succeeding_ok"])
             for row in bound["succeeding_values"]],
            gent.SUCCEEDING_VALUES)
        for pcs, halted, cok, sok in \
                gent.SUCCEEDING_VALUES:
            self.assertEqual(
                gent.succeeding_no_edge_halt_ok(
                    pcs, halted), cok, pcs)
            self.assertEqual(
                gent.span_start_succeeding_ok(pcs),
                sok, pcs)
            if not gent.failing_without_witness_ok(
                    pcs):
                self.assertEqual(cok, sok and halted,
                                 pcs)
        self.assertTrue(
            gent.succeeding_no_edge_halt_ok(
                [282, 803, 7232], True))
        self.assertFalse(
            gent.succeeding_no_edge_halt_ok(
                [282, 46, 0], True))
        self.assertFalse(
            gent.succeeding_no_edge_halt_ok(
                [282], False))
        self.assertTrue(
            gent.span_start_succeeding_ok([282]))
        # Residual counterexample: checker true
        # halted while failing, so the boundary
        # hypothesis cannot be dropped.
        self.assertTrue(
            gent.succeeding_no_edge_halt_ok(
                [282, 7, 0], True))
        self.assertFalse(
            gent.span_start_succeeding_ok(
                [282, 7, 0]))
        self.assertTrue(
            bound["visited_succeeding_no_edge_"
                  "halt_ok"])
        self.assertTrue(bound["visited_no_edge_ok"])
        scls = bound["succeeding_classification"]
        self.assertEqual(scls["total_cases"], 203)
        self.assertEqual(scls["succeeding_count"], 31)
        self.assertEqual(
            scls["unique_witness_count"], 172)
        self.assertEqual(scls["residual_count"], 0)
        self.assertEqual(
            scls["halt_counts"],
            {"exit": 136, "abort": 46,
             "fault": 21})
        self.assertEqual(scls["halted_count"], 203)
        self.assertEqual(scls["no_edge_count"], 31)
        self.assertEqual(scls["edge_trace_count"],
                         172)
        self.assertEqual(
            scls["succeeding_no_edge_halt_count"],
            31)
        self.assertEqual(
            scls["succeeding_and_halted_count"], 31)
        self.assertEqual(
            scls["failing_no_edge_halt_count"], 0)
        self.assertEqual(
            scls["succeeding_halted_count"], 31)
        self.assertEqual(
            scls["boundary_hypothesis_count"], 203)
        # Class code values: code mirrors on
        # concrete lists including the residual
        # and late-edge shapes coding 2 and the
        # not-halted shapes coding halt 3,
        # visited list code 2 halted though the
        # union is residual, recount
        # 31 / 172 / 0 with no halt code 3.
        self.assertEqual(
            [(row["pcs"], row["halted"],
              row["class_code"],
              row["class_halt_code"])
             for row in bound["classcode_values"]],
            gent.CLASSCODE_VALUES)
        for pcs, halted, code, hcode in \
                gent.CLASSCODE_VALUES:
            self.assertEqual(
                gent.trichotomy_class_ok(pcs),
                code, pcs)
            self.assertEqual(
                gent.trichotomy_class_halt_ok(
                    pcs, halted), hcode, pcs)
            self.assertEqual(
                code,
                {"succeeding": 0,
                 "unique-witness": 1,
                 "residual": 2}[
                     gent.trichotomy_class(pcs)],
                pcs)
        self.assertEqual(
            gent.trichotomy_class_ok(
                [282, 803, 7232]), 0)
        self.assertEqual(
            gent.trichotomy_class_ok(
                [282, 46, 0, 46, 0]), 1)
        self.assertEqual(
            gent.trichotomy_class_ok([282, 7, 0]),
            2)
        self.assertEqual(
            gent.trichotomy_class_ok(
                [282, 0, 46, 0]), 2)
        self.assertEqual(
            gent.trichotomy_class_halt_ok(
                [282], False), 3)
        self.assertEqual(
            gent.trichotomy_class_halt_ok(
                [282, 46, 0], False), 3)
        self.assertEqual(bound["visited_class_code"],
                         2)
        self.assertEqual(
            bound["visited_class_halt_code"], 2)
        ccode = bound["classcode_classification"]
        self.assertEqual(ccode["total_cases"], 203)
        self.assertEqual(
            ccode["class_code_counts"],
            {"0": 31, "1": 172, "2": 0})
        self.assertEqual(
            ccode["class_halt_code_counts"],
            {"0": 31, "1": 172, "2": 0, "3": 0})
        self.assertEqual(ccode["succeeding_count"],
                         31)
        self.assertEqual(
            ccode["unique_witness_count"], 172)
        self.assertEqual(ccode["residual_count"], 0)
        self.assertEqual(
            ccode["halt_counts"],
            {"exit": 136, "abort": 46,
             "fault": 21})
        self.assertEqual(ccode["halted_count"], 203)
        self.assertEqual(
            ccode["boundary_hypothesis_count"], 203)
        self.assertEqual(
            [(row["pcs"], row["pcs2"],
              row["halted"], row["halted2"],
              row["code_eq"], row["halt_code_eq"],
              row["same_class"])
             for row in bound["classdecide_values"]],
            gent.CLASSDECIDE_VALUES)
        for pcs, pcs2, halted, halted2, eq, heq, \
                same in gent.CLASSDECIDE_VALUES:
            self.assertEqual(
                gent.trichotomy_class_ok(pcs)
                == gent.trichotomy_class_ok(pcs2),
                eq, (pcs, pcs2))
            self.assertEqual(
                gent.trichotomy_class_halt_ok(
                    pcs, halted)
                == gent.trichotomy_class_halt_ok(
                    pcs2, halted2),
                heq, (pcs, pcs2))
            self.assertEqual(
                gent.trichotomy_same_class_ok(
                    pcs, pcs2), same, (pcs, pcs2))
            self.assertEqual(eq, same, (pcs, pcs2))
        self.assertTrue(
            bound["visited_code_eq_residual"])
        self.assertFalse(
            bound["visited_code_eq_succeeding"])
        self.assertTrue(
            bound["visited_halt_code_eq_residual"])
        dcode = bound["classdecide_classification"]
        self.assertEqual(dcode["total_cases"], 203)
        self.assertEqual(
            dcode["class_code_counts"],
            {"0": 31, "1": 172, "2": 0})
        self.assertEqual(
            dcode["class_halt_code_counts"],
            {"0": 31, "1": 172, "2": 0, "3": 0})
        self.assertEqual(dcode["succeeding_count"],
                         31)
        self.assertEqual(
            dcode["unique_witness_count"], 172)
        self.assertEqual(dcode["residual_count"], 0)
        self.assertEqual(
            dcode["same_code_pair_count"], 30545)
        self.assertEqual(
            dcode["diff_code_pair_count"], 10664)
        self.assertEqual(
            dcode["same_halt_code_pair_count"],
            30545)
        self.assertEqual(
            dcode["code_eq_same_class_pair_count"],
            41209)
        self.assertEqual(
            dcode["halt_counts"],
            {"exit": 136, "abort": 46,
             "fault": 21})
        self.assertEqual(dcode["halted_count"], 203)
        self.assertEqual(
            dcode["boundary_hypothesis_count"], 203)
        self.assertEqual(
            [(row["pcs"], row["halted"],
              row["halt_code"], row["edge"],
              row["first_zero"], row["residual"])
             for row in bound["classcheck_values"]],
            gent.CLASSCHECK_VALUES)
        for pcs, halted, code, edge, first, \
                residual in gent.CLASSCHECK_VALUES:
            self.assertEqual(
                gent.trichotomy_class_halt_ok(
                    pcs, halted), code, pcs)
            self.assertEqual(
                gent.edge46_to_0_ok(pcs), edge, pcs)
            self.assertEqual(
                gent.first_zero_from_46_ok(pcs),
                first, pcs)
            self.assertEqual(
                gent.failing_without_witness_ok(pcs),
                residual, pcs)
            conditions = \
                gent.trichotomy_class_check_ok(
                    pcs, halted)
            self.assertEqual(
                sum(conditions), 1, pcs)
            self.assertTrue(
                conditions[code], pcs)
        self.assertEqual(
            bound["visited_halt_code_check"], 2)
        self.assertFalse(bound["visited_edge_check"])
        self.assertFalse(
            bound["visited_first_zero_check"])
        self.assertTrue(
            bound["visited_residual_check"])
        kcode = bound["classcheck_classification"]
        self.assertEqual(kcode["total_cases"], 203)
        self.assertEqual(
            kcode["class_code_counts"],
            {"0": 31, "1": 172, "2": 0})
        self.assertEqual(
            kcode["class_halt_code_counts"],
            {"0": 31, "1": 172, "2": 0, "3": 0})
        self.assertEqual(
            kcode["code0_semantic_count"], 31)
        self.assertEqual(
            kcode["code1_semantic_count"], 172)
        self.assertEqual(
            kcode["code2_semantic_count"], 0)
        self.assertEqual(
            kcode["code3_semantic_count"], 0)
        self.assertEqual(
            kcode["checker_sound_complete_count"],
            203)
        self.assertEqual(
            kcode["halt_counts"],
            {"exit": 136, "abort": 46,
             "fault": 21})
        self.assertEqual(kcode["halted_count"], 203)
        self.assertEqual(
            span["code0_semantic_count"], 31)
        self.assertEqual(
            span["code1_semantic_count"], 172)
        self.assertEqual(
            span["checker_sound_complete_count"],
            203)
        self.assertEqual(
            span["same_code_pair_count"], 30545)
        self.assertEqual(
            span["code_eq_same_class_pair_count"],
            41209)
        # Failing lddw sites inside the computed
        # entry slice, first at pc 323.
        inside = [pc for pc in fail
                  if 282 <= pc <= 7232]
        self.assertEqual(len(inside), 197)
        self.assertEqual(min(inside), 323)
        self.assertIn(323, fail)
        self.assertNotIn(282, fail)
        self.assertNotIn(7232, fail)
        guard = r["guard"]
        self.assertEqual(guard["fail_count"], 204)
        self.assertEqual(guard["ok_count"], 7029)
        self.assertEqual(guard["entry_guard_pc"], 794)
        self.assertEqual(guard["entry_guard_opcode"],
                         0x95)
        self.assertTrue(guard["entry_guard_ok"])
        self.assertEqual(gd.guard_facts(elf), guard)
        self.assertTrue(
            r["axiom_audit"]["standard_only"])
        self.assertEqual(
            set(r["axiom_audit"]["theorems"]),
            set(gent.AXIOM_THEOREMS))
        for name in NEW_THEOREMS:
            self.assertIn(name,
                          r["axiom_audit"]["theorems"])
        self.assertEqual(r["escape_audit"]["escapes"],
                         [])
        summary = RECEIPT.with_suffix(".md").read_text()
        self.assertIn("not proved", summary)
        self.assertIn("3358 of 7024", summary)
        self.assertIn("47.8%", summary)
        for name in NEW_THEOREMS:
            self.assertIn(name, summary)
        for label in EXPECTED:
            self.assertIn(label, summary)

    def test_cases_rederive_and_agree(self):
        r = load_receipt()
        elf = gent.FIXTURE.read_bytes()
        self.assertEqual(
            hashlib.sha256(elf).hexdigest(),
            r["elf_sha256"])
        cases = gent.outcome_cases(elf)
        self.assertEqual(
            [ss._public_case(c) for c in cases],
            r["cases"])
        self.assertEqual([c["label"] for c in cases],
                         list(EXPECTED))
        contributions = {
            row["label"]: row
            for row in r["census"]
            ["new_case_contributions"]}
        for case in cases:
            (steps, chunks, distinct, new_sites,
             halt, fault, final_pc, logs, syscalls,
             agree) = EXPECTED[case["label"]]
            interp = case["interpreter"]
            # The 20686 two-account truncation
            # faults before the edge (class code
            # 0, halt code 0 by fault, no edge),
            # the duplicate-marker 120 case takes
            # the edge once and aborts (class
            # code 1, halt code 1 by abort, unique
            # witness, not residual) and the
            # 31025 three-account truncation takes
            # the edge once and halts (class code
            # 1, halt code 1 by exit, unique
            # witness, not residual), agree
            # pattern as labelled.
            self.assertEqual(case["agree"], agree,
                             case["label"])
            self.assertEqual(interp["steps"], steps)
            self.assertEqual(len(case["chunks"]), chunks)
            self.assertEqual(
                interp["trace_distinct_pcs"], distinct)
            self.assertEqual(interp["halt"], halt)
            self.assertEqual(interp["fault"], fault)
            self.assertEqual(interp["final_pc"], final_pc)
            self.assertEqual(interp["logs"], logs)
            self.assertEqual(interp["syscalls"], syscalls)
            self.assertEqual(
                contributions[case["label"]]
                ["new_sites_vs_prior_and_earlier_new"],
                new_sites)
            # No case contributes a new edge: the
            # census is unchanged.
            self.assertEqual(
                contributions[case["label"]]
                ["new_edges_vs_prior_and_earlier_new"],
                0)
            self.assertEqual(len(interp["trace"]), steps)
            self.assertLess(interp["pc_max"],
                            ss.TRACE_BASE)
            self.assertEqual(
                int(interp["packed_trace_hex"], 16),
                ss.pack_trace(interp["trace"]))
            # Every callx step of the new cases is
            # at a visited site with an observed
            # target: no unvisited callx site, no
            # 0xaf site and no new abort site.
            trace = interp["trace"]
            self.assertFalse(
                set(trace) & set(UNVISITED_CALLX))
            self.assertFalse(set(trace) & {2985, 2992})
            for a, b in itertools.pairwise(trace):
                if a in VISITED_CALLX:
                    self.assertIn([a, b], OBSERVED_EDGES)
        self.assertEqual(
            [len(c["interpreter"]["logs"])
             for c in cases], [0, 1, 2])
        self.assertEqual(
            [c["chunks"][-1]["end"].get("fault_tag", 0)
             for c in cases], [2, 1, 0])
        # Pc facts re-derive from the decided
        # traces.
        whole = wt.whole_text(elf)
        self.assertEqual(gd.pc_bounds(cases, whole),
                         r["pc_bounds"])

    def test_census_rederives(self):
        r = load_receipt()
        elf = gent.FIXTURE.read_bytes()
        cases = gent.outcome_cases(elf)
        # census_data re-ties every prior receipt
        # trace to its kernel-decided chunks (trace
        # sha, chunk coverage, packed segments)
        # before counting it, excludes this leg's
        # own receipt by name, and includes every
        # earlier census leg.
        derived = gent.census_data(elf, cases)
        self.assertEqual(derived, r["census"])
        c = derived
        self.assertEqual(len(c["prior_cases"]), 200)
        # 197 distinct labels over 200 prior
        # cases: zero-accounts-hebrew-word was
        # decided in both the halted-char and
        # composed legs.
        self.assertEqual(
            len({row["label"]
                 for row in c["prior_cases"]}), 197)
        receipts = {row["receipt"]
                    for row in c["prior_cases"]}
        self.assertNotIn(gent.OWN_RECEIPT, receipts)
        for name in (
                "memo-site-census-2026-12-27.json",
                "memo-deserialize-2026-12-27.json",
                "memo-census-push-2026-12-27.json",
                "memo-serialized-entry-2026-12-28.json",
                "memo-census-abort-2026-12-28.json",
                "memo-slice-correspondence-2026-12-28.json",
                "memo-outcome-class-2026-12-28.json",
                "memo-trace-log-2026-12-28.json",
                "memo-outcome-trace-2026-12-28.json",
                "memo-slice-p-2026-12-28.json",
                "memo-slice-guard-2026-12-28.json",
                "memo-pc-trace-2026-12-28.json",
                "memo-guard-discharge-2026-12-28.json",
                "memo-fault-char-2026-12-28.json",
                "memo-guard-fault-2026-12-28.json",
                "memo-halted-char-2026-12-28.json",
                "memo-intext-2026-12-28.json",
                "memo-composed-2026-12-28.json",
                "memo-callx-2026-12-28.json",
                "memo-guard-decode-2026-12-29.json",
                "memo-callx-reg-2026-12-29.json",
                "memo-guard-divergence-2026-12-29.json",
                "memo-bridge-distance-2026-12-29.json",
                "memo-guard-outcome-2026-12-29.json",
                "memo-static-antecedent-2026-12-29.json",
                "memo-slice-guard-bound-2026-12-29.json",
                "memo-slice-guard-shape-2026-12-29.json",
                "memo-slice-guard-span-2026-12-29.json",
                "memo-slice-guard-span-condition-"
                "2026-12-29.json",
                "memo-slice-guard-fuel-2026-12-29.json",
                "memo-slice-guard-widen-2026-12-29.json",
                "memo-slice-guard-extremal-2026-12-29.json",
                "memo-slice-guard-minimal-2026-12-29.json",
                "memo-slice-guard-hull-2026-12-30.json",
                "memo-slice-guard-compute-"
                "2026-12-30.json",
                "memo-slice-guard-compose-"
                "2026-12-30.json",
                "memo-slice-guard-entry-"
                "2026-12-30.json",
                "memo-slice-guard-witness-"
                "2026-12-30.json",
                "memo-slice-guard-classify-"
                "2026-12-30.json",
                "memo-slice-guard-edge-"
                "2026-12-30.json",
                "memo-slice-guard-failing-edge-"
                "2026-12-30.json",
                "memo-slice-guard-witness-"
                "unique-2026-12-30.json",
                "memo-slice-guard-witness-"
                "residual-2026-12-30.json",
                "memo-slice-guard-"
                "succeeding-2026-12-30.json",
                "memo-slice-guard-"
                "classcode-2026-12-30.json",
                "memo-slice-guard-"
                "classdecide-2026-12-30.json"):
            self.assertIn(name, receipts)
        # The earlier census legs still snapshot
        # their prior counts: the hull and
        # earlier receipts are in their
        # later-receipt exclusions. (This leg's
        # own receipt joining that list is the
        # integration step, so it is not asserted
        # here; census_data above already excludes
        # it by name and includes the
        # classdecide leg's 200 prior cases.)
        self.assertIn(gsucceeding.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(gresidual.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(gunique.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(gfailing.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(gedge.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(gwit.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(gcomp.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(ghull.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(gmin.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(gext.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(gsp.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(gs.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(gb.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(sa.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(go.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(bd.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(dv.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(gd.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(hc.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(gsc.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(gfuel.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(fc.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(gdis.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(sg.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        self.assertIn(pt.OWN_RECEIPT,
                      sc.LATER_RECEIPTS)
        visited = c["visited_sites"]
        self.assertEqual(visited, sorted(set(visited)))
        self.assertEqual(
            int(c["visited_bitmap_hex"], 16),
            sum(1 << pc for pc in visited))
        self.assertEqual(
            c["visited_sha256"],
            hashlib.sha256(json.dumps(
                visited).encode()).hexdigest())
        counts = c["counts"]
        self.assertEqual(sum(counts[2:12]),
                         c["instruction_starts"])
        self.assertEqual(sum(counts[12:22]),
                         c["visited_count"])
        self.assertEqual(sum(counts[23:28]), counts[22])
        self.assertEqual(sum(counts[29:34]), counts[28])
        for row, total, seen in zip(
                c["kind_rows"], counts[2:12],
                counts[12:22], strict=True):
            self.assertEqual(row["total"], total)
            self.assertEqual(row["visited"], seen)
            self.assertLessEqual(seen, total)
        # Independent outcome recomputation from the
        # visited list, jump-edge list and decoded
        # starts.
        loaded = sbpf.load_program(elf)
        text = loaded["text"]
        slots = [text[i * 8:i * 8 + 8]
                 for i in range(len(text) // 8)]
        starts = sbpf_slice.instruction_starts(slots)
        self.assertTrue(set(visited) <= set(starts))
        successors = {}
        for a, b in c["jump_edges"]:
            successors.setdefault(a, set()).add(b)
            decoded_a = sbpf_slice.decode_slot(
                slots[a], slots[a + 1])
            self.assertEqual(decoded_a["kind"], "jump")
        outcomes = {"unvisited": 0, "both": 0,
                    "takenOnly": 0, "fallOnly": 0,
                    "noSuccessor": 0}
        for pc in starts:
            decoded = sbpf_slice.decode_slot(
                slots[pc],
                slots[pc + 1]
                if pc + 1 < len(slots) else b"\0" * 8)
            if decoded["kind"] != "jump" \
                    or decoded["code"] == 0:
                continue
            if pc not in visited:
                outcomes["unvisited"] += 1
                continue
            seen = successors.get(pc, set())
            taken = pc + 1 + decoded["off"] in seen
            fall = pc + 1 in seen
            if taken and fall:
                outcomes["both"] += 1
            elif taken:
                outcomes["takenOnly"] += 1
            elif fall:
                outcomes["fallOnly"] += 1
            else:
                outcomes["noSuccessor"] += 1
        self.assertEqual(
            outcomes, c["conditional_jump_outcomes"])
        self.assertEqual(c["jump_offset_zero_sites"],
                         [])
        opcode = c["opcode_census_python_only"]
        self.assertEqual(
            opcode["distinct_opcodes_total"], 43)
        self.assertEqual(
            opcode["distinct_opcodes_visited"], 42)
        self.assertEqual(
            opcode["unvisited_opcodes"],
            [{"opcode": "0xaf", "sites": [2985, 2992]}])
        # Callx visited count in the census kind
        # rows is the visited filter size, and the
        # 37 sites split 10 / 27.
        self.assertEqual(
            len(VISITED_CALLX) + len(UNVISITED_CALLX),
            37)
        self.assertFalse(
            set(VISITED_CALLX) & set(UNVISITED_CALLX))

    def test_chunks_chain_and_boundaries_compact(self):
        r = load_receipt()
        elf = gent.FIXTURE.read_bytes()
        whole = wt.whole_text(elf)
        loaded = whole["_loaded"]
        self.assertEqual(
            b"".join(ss.pages_of(loaded["text"])),
            loaded["text"])
        for case in gent.outcome_cases(elf):
            self.assertEqual(
                b"".join(ss.pages_of(case["_buf"])),
                case["_buf"])
            chunks = case["chunks"]
            self.assertEqual(
                sum(ch["steps"] for ch in chunks),
                case["interpreter"]["steps"])
            init = chunks[0]["init"]
            self.assertEqual(init["pc"],
                             whole["entry_pc"])
            self.assertEqual(init["stack"], [])
            self.assertEqual(init["writes"], [])
            self.assertEqual(init["logs"], [])
            for prev, nxt in itertools.pairwise(chunks):
                self.assertFalse(prev["end"]["halted"])
                self.assertEqual(
                    {k: prev["end"][k] for k in (
                        "pc", "regs", "stack",
                        "logs", "return_data")},
                    {k: nxt["init"][k] for k in (
                        "pc", "regs", "stack",
                        "logs", "return_data")})
                self.assertEqual(
                    byte_map(prev["end"]["writes"]),
                    byte_map(nxt["init"]["writes"]))
            last = chunks[-1]["end"]
            self.assertEqual(
                last["pc"],
                case["interpreter"]["final_pc"])
            self.assertEqual(
                last["logs"],
                case["interpreter"]["log_bytes"])
            packed, length = 0, 0
            for chunk in chunks:
                segment = case["interpreter"]["trace"][
                    chunk["start_step"]:
                    chunk["start_step"] + chunk["steps"]]
                self.assertEqual(
                    int(chunk["packed_segment_hex"], 16),
                    ss.pack_trace(segment))
                packed += (ss.TRACE_BASE ** length) * int(
                    chunk["packed_segment_hex"], 16)
                length += chunk["steps"]
            self.assertEqual(
                packed,
                int(case["interpreter"]
                    ["packed_trace_hex"], 16))
        receipt_boundaries = r["kernel_check"][
            "overlay"]["boundaries"]
        derived = [b for case in gent.outcome_cases(elf)
                   for b in ov.boundaries(case)]
        self.assertEqual(len(derived), 7)
        for got, want in zip(derived, receipt_boundaries,
                             strict=True):
            for key in ("case", "boundary",
                        "history_entries",
                        "history_bytes",
                        "compact_entries",
                        "compact_bytes"):
                self.assertEqual(got[key], want[key], key)

    def test_differentials_rederive(self):
        r = load_receipt()
        elf = gent.FIXTURE.read_bytes()
        diffs = gent.differentials(elf, r["census"])
        self.assertEqual(diffs, r["differentials"])
        by_label = {d["label"]: d for d in diffs}
        for label, agree, new_sites in (
                ("signer-truncated-9300",
                 False, []),
                ("third-account-duplicate-marker-118",
                 False, []),
                ("signer-truncated-10359",
                 True, []),
                ("two-accounts-truncated-20684",
                 False, []),
                ("second-account-duplicate-marker-119",
                 False, []),
                ("three-accounts-truncated-31021",
                 False, []),
                # Interpreter-only at 578,187 steps:
                # reaches new sites, not kernel
                # decided, census unchanged.
                ("all-signer-150-near-zero-keys",
                 False, [636, 642, 643, 644])):
            row = by_label[label]
            self.assertEqual(
                row["new_sites_vs_decided_census"],
                new_sites, label)
            self.assertEqual(row["agree"], agree, label)

    def test_fragments_render(self):
        r = load_receipt()
        elf = gent.FIXTURE.read_bytes()
        census_fragment = sc.render_census_fragment(
            elf, r["census"],
            generator="sbpf_slice_guard_classcheck.py")
        self.assertIn("siteCensus censusPackedText 7233",
                      census_fragment)
        self.assertIn(str(EXPECTED_COUNTS),
                      census_fragment)
        self.assertIn("sbpf_slice_guard_classcheck.py",
                      census_fragment)
        loaded = sbpf.load_program(elf)
        self.assertIn(wt.packed_literal(loaded["text"]),
                      census_fragment)
        self.assertIn(r["census"]["visited_bitmap_hex"],
                      census_fragment)
        bitmap_fragment = sc.render_bitmap_fragment(
            r["census"], generator="sbpf_slice_guard_classcheck.py")
        self.assertIn("sitesBitmap censusVisited",
                      bitmap_fragment)
        self.assertNotEqual(
            sc.render_census_fragment(
                elf, r["census"], tamper="bitmap",
                generator="sbpf_slice_guard_classcheck.py"),
            census_fragment)
        self.assertNotEqual(
            sc.render_census_fragment(
                elf, r["census"], tamper="edge",
                generator="sbpf_slice_guard_classcheck.py"),
            census_fragment)
        self.assertNotEqual(
            sc.render_bitmap_fragment(
                r["census"], tamper=True,
                generator="sbpf_slice_guard_classcheck.py"),
            bitmap_fragment)
        whole = wt.whole_text(elf)
        rem_fragment = gent.render_remainder_fragment(
            elf, whole, r["remainder"])
        self.assertIn("callxSites spanFProg",
                      rem_fragment)
        self.assertIn(str(VISITED_CALLX),
                      rem_fragment)
        self.assertIn(
            "guardDecodeFailSites spanFProg",
            rem_fragment)
        self.assertIn("sbpf_slice_guard_classcheck.py",
                      rem_fragment)
        self.assertIn("sliceGuardConditionOnPcs",
                      rem_fragment)
        self.assertIn("spanFProg 0 7232 spanVisited",
                      rem_fragment)
        self.assertIn("spanFProg 1 7232 spanVisited",
                      rem_fragment)
        self.assertIn("spanFProg 0 7231 spanVisited",
                      rem_fragment)
        self.assertIn("spanFProg 0 7233 spanVisited",
                      rem_fragment)
        self.assertIn("spanFProg 0 8000 spanVisited",
                      rem_fragment)
        self.assertIn("guardDecodeOk spanFProg 7232",
                      rem_fragment)
        self.assertIn("sliceGuardSpanShapeOk",
                      rem_fragment)
        self.assertIn(
            "sliceGuardSpanShapeOk "
            "spanFProg 282 7232 282 6950 = true", rem_fragment)
        self.assertIn(
            "sliceGuardSpanShapeOk "
            "spanFProg 282 323 282 41 = false", rem_fragment)
        self.assertIn(
            "sliceGuardSpanShapeOk "
            "spanFProg 282 323 282 42 = true", rem_fragment)
        self.assertIn(
            "sliceGuardMinimalEnd "
            "spanFProg 7232 = 7232", rem_fragment)
        self.assertIn(
            "sliceGuardMinimalEnd "
            "spanFProg 322 = 322", rem_fragment)
        self.assertIn(
            "sliceGuardMinimalEnd "
            "spanFProg 323 = 324", rem_fragment)
        self.assertIn(
            "sliceGuardIsMinimalOk "
            "spanFProg 0 7232 0 7232 = true",
            rem_fragment)
        self.assertIn(
            "sliceGuardIsMinimalOk "
            "spanFProg 0 7232 0 7233 = false",
            rem_fragment)
        self.assertIn(
            "sliceGuardIsMinimalOk "
            "spanFProg 282 323 282 42 = true",
            rem_fragment)
        self.assertIn(
            "sliceGuardIsMinimalOk "
            "spanFProg 282 323 282 41 = false",
            rem_fragment)
        self.assertIn(
            "sliceGuardHullBase 282 0 = 282",
            rem_fragment)
        self.assertIn(
            "sliceGuardHullEnd 282 6951 0 7232 "
            "= 7232", rem_fragment)
        self.assertIn(
            "sliceGuardHullWidth 282 6951 0 7232 "
            "= 6950", rem_fragment)
        self.assertIn(
            "sliceGuardSpanShapeOk "
            "spanFProg 282 323 "
            "(sliceGuardHullBase 282 0) "
            "(sliceGuardHullWidth 282 41 0 324) "
            "= false", rem_fragment)
        self.assertIn(
            "sliceGuardIsMinimalOk "
            "spanFProg 282 7232 "
            "(sliceGuardHullBase 282 0) "
            "(sliceGuardHullWidth 282 6951 0 "
            "7232) = true", rem_fragment)
        self.assertIn(
            "sliceGuardComputeMinimal "
            "spanFProg 282 7232).1 = 282",
            rem_fragment)
        self.assertIn(
            "sliceGuardComputeMinimal "
            "spanFProg 282 7232).2 = 6950",
            rem_fragment)
        self.assertIn(
            "sliceGuardComputeMinimal "
            "spanFProg 0 7232).2 = 7232",
            rem_fragment)
        self.assertIn(
            "sliceGuardComputeMinimal "
            "spanFProg 282 323).2 = 42",
            rem_fragment)
        self.assertIn(
            "decide ((sliceGuardComputeMinimal "
            "spanFProg 282 7232).2 = 7232 - 282) "
            "= true", rem_fragment)
        self.assertIn(
            "decide ((sliceGuardComputeMinimal "
            "spanFProg 282 323).2 = 323 - 282) "
            "= false", rem_fragment)
        self.assertIn(
            "decide ((sliceGuardComputeMinimal "
            "spanFProg 282 7232).1 = 282) "
            "= true", rem_fragment)
        self.assertIn(
            "decide ((sliceGuardComputeMinimal "
            "spanFProg 0 7232).1 = 282) "
            "= false", rem_fragment)
        self.assertIn(
            "guardDecodeFailSites spanFProg) "
            "= false", rem_fragment)
        self.assertIn(
            "guardDecodeOk spanFProg 282 = true",
            rem_fragment)
        self.assertIn(
            "decide (0 < (sliceGuardComputeMinimal "
            "spanFProg 0 7232).1) = false",
            rem_fragment)
        self.assertIn(
            "decide (0 < (sliceGuardComputeMinimal "
            "spanFProg 282 7232).1) = true",
            rem_fragment)
        self.assertIn(
            "sliceGuardComputeMinimal "
            "spanFProg 62 7232).2 = 7170",
            rem_fragment)
        self.assertIn(
            "spanFProg 282 6950 spanVisited "
            "= false", rem_fragment)
        self.assertIn(
            "323 \u2208 guardDecodeFailSites "
            "spanFProg", rem_fragment)
        self.assertIn(".length = 197", rem_fragment)
        self.assertIn("spanStartProperOk",
                      rem_fragment)
        self.assertIn(
            "spanStartProperOk [282, 46, 0, 7232] "
            "= false", rem_fragment)
        self.assertIn(
            "spanStartFirstZero [282, 46, 0, 7232] "
            "= some 2", rem_fragment)
        self.assertIn(
            "spanStartProperOk [282, 803, 7232] "
            "= true", rem_fragment)
        self.assertIn(
            "spanStartFirstZero spanVisited",
            rem_fragment)
        self.assertIn(
            "trichotomyClassOk [282, 803, 7232] "
            "= 0", rem_fragment)
        self.assertIn(
            "trichotomyClassOk [282, 46, 0] = 1",
            rem_fragment)
        self.assertIn(
            "trichotomyClassOk [282, 7, 0] = 2",
            rem_fragment)
        self.assertIn(
            "trichotomyClassOk [282, 0, 46, 0] "
            "= 2", rem_fragment)
        self.assertIn(
            "trichotomyClassHaltOk [282] false "
            "= 3", rem_fragment)
        self.assertIn("trichotomyClassOk",
                      rem_fragment)
        self.assertIn("trichotomyClassHaltOk",
                      rem_fragment)
        self.assertIn("slotsPerPage 46) 0 = 133",
                      rem_fragment)
        self.assertIn("(-47 : Int)", rem_fragment)
        self.assertIn(
            "spanStartSucceedingOk "
            "[282, 46, 0, 7232] = false",
            rem_fragment)
        self.assertIn(
            "spanStartFailingOk "
            "[282, 46, 0, 7232] = true",
            rem_fragment)
        self.assertIn(
            "spanStartSucceedingOk "
            "[282, 803, 7232] = true",
            rem_fragment)
        self.assertIn(
            "spanStartFailingOk "
            "[282, 803, 7232] = false",
            rem_fragment)
        self.assertIn(
            "edge46To0Ok [282, 46, 0, 7232] "
            "= true", rem_fragment)
        self.assertIn(
            "firstZeroFrom46Ok [282, 46, 0, 7232] "
            "= true", rem_fragment)
        self.assertIn(
            "edge46To0Ok [282, 803, 7232] "
            "= false", rem_fragment)
        self.assertIn(
            "firstZeroFrom46Ok [282, 0, 46, 0] "
            "= false", rem_fragment)
        self.assertIn(
            "edge46To0Ok [282, 46, 47, 7232] "
            "= false", rem_fragment)
        self.assertIn("edge46To0Ok spanVisited",
                      rem_fragment)
        self.assertIn(
            "failingEdge46To0Ok "
            "[282, 46, 0, 7232] = true",
            rem_fragment)
        self.assertIn(
            "failingEdge46To0Witness "
            "[282, 46, 0, 7232] = some 1",
            rem_fragment)
        self.assertIn(
            "firstEdge46To0 [282, 0, 46, 0] "
            "= some 2", rem_fragment)
        self.assertIn(
            "failingEdge46To0Ok [282, 7, 0] "
            "= false", rem_fragment)
        self.assertIn(
            "firstEdge46To0 [282, 7, 0] "
            "= none", rem_fragment)
        self.assertIn(
            "failingEdge46To0Ok",
            rem_fragment)
        self.assertIn(
            "failingWitnessIndexOk "
            "[282, 46, 0, 46, 0] 1 = true",
            rem_fragment)
        self.assertIn(
            "failingWitnessIndexOk "
            "[282, 46, 0, 46, 0] 3 = false",
            rem_fragment)
        self.assertIn(
            "failingWitnessIndexOk "
            "[282, 0, 46, 0] 2 = false",
            rem_fragment)
        self.assertIn(
            "failingWitnessIndexOk",
            rem_fragment)
        self.assertIn(
            "failingWithoutWitnessOk "
            "[282, 7, 0] = true", rem_fragment)
        self.assertIn(
            "failingWithoutWitnessOk "
            "[282, 0, 46, 0] = true", rem_fragment)
        self.assertIn(
            "failingWithoutWitnessOk [0] = true",
            rem_fragment)
        self.assertIn(
            "failingWithoutWitnessOk "
            "[282, 46, 0, 7232] = false",
            rem_fragment)
        self.assertIn(
            "failingWithoutWitnessOk",
            rem_fragment)
        self.assertIn(str(r["census"]["visited_sites"]),
                      rem_fragment)
        with self.assertRaises(ValueError):
            sc.render_census_fragment(
                elf, r["census"], tamper="nope")

    def test_slice_guard_classcheck_theorems_stated(self):
        lean = (ROOT / "proof" / "Sbpf.lean").read_text()
        for name in NEW_THEOREMS:
            self.assertTrue(
                f"theorem {name}" in lean
                or f"def {name}" in lean, name)
        for name in (
                "trichotomyClassOk_eq_iff_same_class",
                "trichotomyClassHaltOk_eq_iff",
                "trichotomyClass_decide_examples",
                "serEntry_bridge_distance_"
                "trichotomy_class_decide"):
            self.assertIn(name, gent.AXIOM_THEOREMS)
        for name in (
                "serEntryTraceSpan_lo_eq_zero_"
                "iff_zero_mem",
                "serEntryTraceSpan_lo_pos_iff_"
                "zero_not_mem",
                "sliceGuardSpanShape_proper_"
                "containing_282_exists_iff",
                "sliceGuardComputeMinimal_"
                "entry282_concrete",
                "serEntrySliceGuardCondition_"
                "entry282_dichotomy_of_span",
                "serEntry_bridge_distance_"
                "guard_entry282"):
            self.assertIn(name, gent.AXIOM_THEOREMS)
        for name in (
                "spanStartProperOk_eq_true_iff",
                "spanStartFirstZero_eq_some_iff",
                "spanStartFirstZero_predecessor",
                "serEntry_spanStartProperOk_"
                "eq_false_iff_of_span",
                "serEntry_bridge_distance_"
                "guard_witness"):
            self.assertIn(name, gent.AXIOM_THEOREMS)
        for name in (
                "spanStartSucceedingOk_eq_true_iff",
                "spanStartFailingOk_eq_true_iff",
                "spanStart_classify_ok_dichotomy",
                "mem_traceEdges_of_getElem?_succ",
                "serEntry_spanStart_classify_of_span",
                "serEntry_bridge_distance_"
                "guard_classify"):
            self.assertIn(name, gent.AXIOM_THEOREMS)
        for name in (
                "relPc_46_neg47",
                "step_callImm_46_to_0_of_depth_lt",
                "step_callImm_46_cases",
                "edge46To0Ok_eq_true_iff",
                "firstZeroFrom46Ok_eq_true_iff",
                "serEntry_spanStartFailingFrom46_iff",
                "serEntry_spanStartSucceeding_"
                "split_of_span",
                "serEntry_bridge_distance_"
                "guard_edge"):
            self.assertIn(name, gent.AXIOM_THEOREMS)
        for name in (
                "firstEdge46To0_eq_some_iff",
                "firstEdge46To0_unique",
                "failingEdge46To0Ok_eq_true_iff",
                "failingEdge46To0Witness_unique",
                "firstZeroFrom46Ok_iff_"
                "failingEdge46To0Ok",
                "failing_without_edge_"
                "counterexample",
                "traceFuel_succ_entry_running",
                "failingEdge46To0Ok_traceFuel_"
                "before_terminal",
                "serEntry_bridge_distance_"
                "failing_edge"):
            self.assertIn(name, gent.AXIOM_THEOREMS)
        for name in (
                "failingWitnessIndex_unique",
                "failingEdge46To0Witness_eq_some_iff",
                "failingEdge46To0Ok_eq_true_iff_"
                "existsUnique",
                "spanStartSucceedingOk_true_imp_"
                "no_witness",
                "failingWitnessIndex_second_edge",
                "failingWitnessIndex_near_miss",
                "failingWitness_existsUnique_"
                "decidable",
                "serEntry_bridge_distance_"
                "witness_unique"):
            self.assertIn(name, gent.AXIOM_THEOREMS)
        for name in (
                "failingWithoutWitnessOk_eq_true_iff",
                "failingWithoutWitness_decidable",
                "witness_trichotomy",
                "failingWithoutWitness_iff_firstZero",
                "boundary_iff_not_"
                "failingWithoutWitness",
                "failingWithoutWitness_examples",
                "serEntry_spanStartFailing_iff_"
                "existsUnique_of_boundary_of_span",
                "serEntry_bridge_distance_"
                "witness_residual"):
            self.assertIn(name, gent.AXIOM_THEOREMS)
        for name in (
                "haltConditionOk_eq_true_iff",
                "haltCondition_iff_halted_or_fault",
                "succeeding_iff_noEdge_and_not_"
                "residual",
                "succeedingNoEdgeHaltOk_eq_true_"
                "iff_of_not_residual",
                "succeedingNoEdgeHalt_decidable_"
                "of_not_residual",
                "succeedingNoEdgeHalt_examples",
                "succeeding_halt_stable",
                "serEntry_spanStartSucceeding_and_"
                "halt_iff_checker_of_boundary_of_"
                "span",
                "serEntry_spanStartSucceeding_and_"
                "halt_decidable_of_boundary_of_"
                "span",
                "serEntry_bridge_distance_"
                "succeeding_no_edge_halt"):
            self.assertIn(name, gent.AXIOM_THEOREMS)
        for name in (
                "trichotomyClassOk_eq_zero_iff",
                "trichotomyClassOk_eq_one_iff",
                "trichotomyClassOk_eq_two_iff",
                "trichotomyClassOk_lt_three",
                "trichotomyClassHaltOk_eq_zero_iff",
                "trichotomyClassHaltOk_eq_one_iff",
                "trichotomyClassHaltOk_eq_two_iff",
                "trichotomyClassHaltOk_eq_three_iff",
                "trichotomyClassHaltOk_lt_four",
                "trichotomyClass_examples",
                "trichotomyClass_halt_stable",
                "serEntry_trichotomyClass_of_"
                "boundary_of_span",
                "serEntry_bridge_distance_"
                "trichotomy_class"):
            self.assertIn(name, gent.AXIOM_THEOREMS)
        for name in (
                "trichotomyClassOk_eq_iff_same_class",
                "trichotomyClass_decidable",
                "spanStartSucceeding_decidable_of_"
                "class",
                "failingWitnessExistsUnique_"
                "decidable_of_class",
                "failingWithoutWitness_decidable_"
                "of_class",
                "trichotomyClassHaltOk_eq_iff",
                "trichotomyClass_decide_examples",
                "serEntry_trichotomyClass_decide_"
                "of_boundary_of_span",
                "serEntry_bridge_distance_"
                "trichotomy_class_decide"):
            self.assertIn(name, gent.AXIOM_THEOREMS)
        self.assertIn(
            "whole-program equivalence is not proved",
            lean)
        self.assertIn("equivalence is not proved", lean)
        self.assertIn(
            "unvisited does not mean unreachable", lean)
        self.assertIn("def SerEntryComposed", lean)
        self.assertIn("def SerEntryInTextBound", lean)
        self.assertIn("def BridgeDistance", lean)
        self.assertIn(
            "def SerEntrySliceGuardCondition", lean)
        self.assertIn("def StaticRouteAntecedents",
                      lean)
        self.assertIn("def sliceGuardConditionOnPcs",
                      lean)
        self.assertIn("def SliceGuardShape", lean)
        self.assertIn("def sliceGuardShapeOk", lean)
        self.assertIn(
            "sbpf_slice_guard_entry.py",
            lean)
        self.assertIn(
            "sbpf_slice_guard_witness.py",
            lean)
        self.assertIn(
            "sbpf_slice_guard_classify.py",
            lean)
        self.assertIn(
            "sbpf_slice_guard_edge.py",
            lean)
        self.assertIn(
            "sbpf_slice_guard_failing_edge.py",
            lean)
        self.assertIn(
            "sbpf_slice_guard_witness_unique.py",
            lean)
        self.assertIn(
            "sbpf_slice_guard_witness_residual.py",
            lean)
        self.assertIn(
            "sbpf_slice_guard_classcode.py",
            lean)
        self.assertIn(
            "sbpf_slice_guard_classcheck.py",
            lean)
        self.assertIn("def trichotomyClassOk", lean)
        self.assertIn(
            "def trichotomyClassHaltOk", lean)
        self.assertIn("def HaltCondition", lean)
        self.assertIn(
            "def succeedingNoEdgeHaltOk", lean)
        self.assertIn(
            "def FailingWithoutWitness", lean)
        self.assertIn(
            "def failingWithoutWitnessOk", lean)
        self.assertIn("def FailingWitnessIndex", lean)
        self.assertIn(
            "def FailingWitnessExistsUnique", lean)
        self.assertIn(
            "def failingWitnessIndexOk", lean)
        self.assertIn("def SpanStartFailingFrom46", lean)
        self.assertIn("def firstEdge46To0", lean)
        self.assertIn(
            "def failingEdge46To0Witness", lean)
        self.assertIn("def failingEdge46To0Ok", lean)
        self.assertIn(
            "def SpanStartSucceedingBelowEntry", lean)
        self.assertIn(
            "def SpanStartSucceedingAtEntry", lean)
        self.assertIn("def edge46To0Ok", lean)
        self.assertIn("def firstZeroFrom46Ok", lean)
        self.assertIn("def SpanStartSucceeding", lean)
        self.assertIn("def SpanStartFailing", lean)
        self.assertIn("def spanStartSucceedingOk", lean)
        self.assertIn("def spanStartFailingOk", lean)
        self.assertIn("def spanStartProperOk", lean)
        self.assertIn("def spanStartFirstZero", lean)
        self.assertIn(
            "sbpf_slice_guard_compose.py",
            lean)
        self.assertIn(
            "def SerEntrySliceGuardSpanCondition",
            lean)
        self.assertIn("def SerEntryTraceSpan", lean)
        self.assertIn("def sliceGuardMinimalEnd", lean)
        self.assertIn("def sliceGuardIsMinimalOk", lean)
        self.assertIn("def sliceGuardHullBase", lean)
        self.assertIn("def sliceGuardHullEnd", lean)
        self.assertIn("def sliceGuardHullWidth", lean)
        self.assertIn(
            "def sliceGuardComputeMinimal", lean)

class LeanKernel(unittest.TestCase):
    @unittest.skipUnless(
        os.environ.get("MERIDIAN_KERNEL_TESTS") == "1",
        "heavy kernel check; receipt checked in")
    def test_census_and_bitmap_kernel_decide(self):
        if not proofseat.find_lean():
            self.skipTest("no Lean toolchain found")
        elf = gent.FIXTURE.read_bytes()
        cases = gent.outcome_cases(elf)
        data = gent.census_data(elf, cases)
        result = sc.census_kernel_check(
            elf, data, generator="sbpf_slice_guard_classcheck.py")
        self.assertTrue(result["checked"])
        self.assertTrue(result["ok"], result)
        self.assertTrue(all(
            d["ok"] for d in result["decides"]))
        self.assertTrue(all(
            m["rejected"] for m in result["mutants"]))

    @unittest.skipUnless(
        os.environ.get("MERIDIAN_KERNEL_TESTS") == "1",
        "heavy kernel check; receipt checked in")
    def test_case_chunks_kernel_decide(self):
        if not proofseat.find_lean():
            self.skipTest("no Lean toolchain found")
        elf = gent.FIXTURE.read_bytes()
        whole = wt.whole_text(elf)
        cases = gent.outcome_cases(elf)
        result = ss.kernel_check(elf, whole, cases)
        self.assertTrue(result["checked"])
        self.assertTrue(result["ok"], result)
        self.assertEqual(len(result["chunks"]), 9)
        self.assertEqual(len(result["mutants"]), 6)
        overlay = sm.overlay_kernel_check(cases)
        self.assertTrue(overlay["ok"], overlay)
        data = gent.census_data(elf, cases)
        rem = gent.remainder_facts(elf, data, cases)
        rem_result = gent.remainder_kernel_check(
            elf, whole, rem)
        self.assertTrue(rem_result["checked"])
        self.assertTrue(rem_result["ok"], rem_result)
        self.assertTrue(all(
            m["rejected"]
            for m in rem_result["mutants"]))
        self.assertEqual(len(overlay["boundaries"]), 6)
        self.assertEqual(len(overlay["mutants"]), 2)

    @unittest.skipUnless(
        os.environ.get("MERIDIAN_KERNEL_TESTS") == "1",
        "heavy kernel check; receipt checked in")
    def test_theorem_axioms_standard_only_no_escapes(
            self):
        audit = proofseat.audit_lean(
            [ROOT / "proof" / "Sbpf.lean"])
        self.assertEqual(audit["escapes"], [])
        if not proofseat.find_lean():
            self.skipTest("no Lean toolchain found")
        axioms = sbpf_slice.axiom_audit(
            ROOT / "proof" / "Sbpf.lean", "MeridianSbpf",
            gent.AXIOM_THEOREMS)
        self.assertTrue(axioms["checked"], axioms)
        self.assertTrue(axioms["standard_only"], axioms)
        self.assertNotIn("sorryAx", axioms["axioms_seen"])
        for name in NEW_THEOREMS:
            self.assertIn(name, axioms["theorems"])


if __name__ == "__main__":
    unittest.main()
