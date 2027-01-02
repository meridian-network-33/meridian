"""Walsh characters in BridgeDistance,
three further Memo executions kernel
decided at the nearest unvisited
boundary, census re-decided over 299
executions.

The four Walsh characters of the cause
cells: a mask picks coordinates, the
character is minus one to the number
of picked causes present, so every
value is plus or minus one, products
of characters are characters of the
xor mask, distinct characters are
orthogonal over the four cells, and
the four characters sum to four on
accept and zero elsewhere, the accept
indicator expansion. Flipping a cause
coordinate multiplies each character
by minus one exactly when the mask
picks that coordinate.
Over the decided set: code 0
succeeding 107 (94 accept, 12
unsigned-only, 0 invalid-only, 1
both), code 1 unique-witness 192
(121 accept, 44 unsigned-only, 27
invalid-only, 0 both), code 2
residual 0, code 3 running 0;
correspondence holds 165, fails 134
(13 code-0 rejection, 121 nonzero
acceptance); even counts 216, odd
counts 83; partition cells accept
215, unsigned-only 56, invalid-only
27, both 1, summing to 299; Walsh
sums over the decided rows: empty
mask 299, signer mask 185, data mask
243, both mask 133; character sum
four on 215 rows, zero on 84.
Python-derived census, not a Lean
theorem over 299 traces; no
unconditional code-0-iff-accepts or
forall-input claim. Census
3358/7024 = 47.8% unchanged.
Equivalence not proved. Agave
agreement not claimed.

Three cases decided here were
iteration 107 interpreter
differentials: signer-truncated-4150,
-4050 and -3950 (all code 0,
accepting model). None residual or
running, none visits a new site.
"""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import chain  # noqa: E402
import memo_bridge as mb  # noqa: E402
import proofseat  # noqa: E402
import sbpf_guard_decode as gd  # noqa: E402
import sbpf_signed as ss  # noqa: E402
import sbpf_site_census as sc  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_slice_guard_classexec as cx  # noqa: E402
import sbpf_slice_guard_gray_code as th  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = ("memo-slice-guard-"
               "walsh-"
               "2027-01-02.json")

NEW_THEOREMS = [
    "memoWalshChar_values_product",
    "memoWalshChar_orthogonal",
    "memoWalshChar_accept_indicator",
    "memoWalshChar_flip",
    "memoWalshChar_examples",
    "serEntry_bridge_distance_"
    "trichotomy_walsh",
]

AXIOM_THEOREMS = [*th.AXIOM_THEOREMS,
                  *NEW_THEOREMS]

# (label, shape, data, account description).
# Shapes are the iteration 107 differential
# shapes, reused through classexec
# _run_shape; see the module docstring for
# what each decides.
CASES = [
    ("signer-truncated-4150",
     "trunc4150", b"hi",
     "one signing account; serialized "
     "input truncated to 4150 bytes, "
     "memo data \"hi\""),
    ("signer-truncated-4050",
     "trunc4050", b"hi",
     "one signing account; serialized "
     "input truncated to 4050 bytes, "
     "memo data \"hi\""),
    ("signer-truncated-3950",
     "trunc3950", b"hi",
     "one signing account; serialized "
     "input truncated to 3950 bytes, "
     "memo data \"hi\""),
]

# Interpreter-only ring: neighbouring
# truncated shapes, none reaching a new
# site, an unvisited callx site, 0xaf or
# a new abort site.
DIFFERENTIALS = [
    ("signer-truncated-3850",
     "trunc3850", b"hi",
     "one signing account; serialized "
     "input truncated to 3850 bytes, "
     "memo data \"hi\""),
    ("signer-truncated-3750",
     "trunc3750", b"hi",
     "one signing account; serialized "
     "input truncated to 3750 bytes, "
     "memo data \"hi\""),
    ("signer-truncated-3650",
     "trunc3650", b"hi",
     "one signing account; serialized "
     "input truncated to 3650 bytes, "
     "memo data \"hi\""),
]

AGREE_PATTERN = [False, False, False]

# Concrete model code values kernel-decided
# in model_kernel_check: (signers, data,
# model code).
MODEL_VALUES = [
    ([True], [0x68, 0x69], 0),
    ([], [0x68, 0x69], 0),
    ([True, False], [0x68, 0x69], 1),
    ([False], [0x68, 0x69], 1),
    ([True], [0xC0, 0x80], 1),
    ([True], [0xED, 0xA0, 0x80], 1),
    ([True], [0xF4, 0x8F, 0xBF, 0xBF], 0),
    ([True], [0xF4, 0x90, 0x80, 0x80], 1),
    ([], [0xFF], 1),
    ([True, True], [0xC2, 0x80], 0),
]

LIMITS = [
    "proved is Walsh characters in "
    "BridgeDistance "
    "(memoWalshChar_values_product, "
    "memoWalshChar_orthogonal, "
    "memoWalshChar_accept_indicator, "
    "memoWalshChar_flip, "
    "memoWalshChar_examples, "
    "serEntry_bridge_distance_"
    "trichotomy_walsh; "
    "Walsh characters do not show "
    "correspondence holds on any "
    "particular or unrun execution; "
    "memoValidUtf8 and memoAcceptsOk "
    "are transcribed from "
    "proof/Memo.lean with no import, "
    "equality by identical bodies and "
    "kernel values)",
    "the correspondence does not hold over "
    "the decided set: of the 299 decided "
    "executions 107 code 0 succeeding (94 "
    "model acceptance, 12 unsigned-only "
    "rejection, 0 invalid-only rejection, "
    "1 both-cause rejection) and 192 code "
    "1 unique-witness (121 model "
    "acceptance, 44 unsigned-only "
    "rejection, 27 invalid-only rejection, "
    "0 both-cause rejection), 0 code 2 "
    "residual and 0 code 3 still running, "
    "even cause counts 216 and odd "
    "counts 83, joint rows accept 215, "
    "unsigned-only 56, invalid-only 27 "
    "and both 1, joint image (0, 0) 215, "
    "(1, 1) 83 and (2, 1) 1, so execution "
    "code 0 exactly when the model accepts "
    "holds on 165 and fails on 134, in both "
    "mismatch directions; the cause cell "
    "census is Python-derived from the "
    "decided receipts and re-derived in "
    "tests; no unconditional code-0-iff-"
    "accepts claim over the decided set and "
    "no forall-input claim is made",
    "which signer list and data list a "
    "serialized input presents, whether "
    "the correspondence holds on an "
    "unrun input, which class or outcome "
    "an unrun input falls in, and whether "
    "an unrun execution is terminal "
    "within a given fuel, are not claimed",
    "callx, syscall and memory behaviour "
    "outside the decided set is not "
    "modelled here; the callx register "
    "check is discharged only over the "
    "decided executions observed edges "
    "(10 of 37 callx sites visited, 27 "
    "unvisited, unvisited is not "
    "unreachable), opcode 0xaf at 2985 / "
    "2992 and 65 of 67 abort sites stay "
    "unvisited by decided executions",
    "whole-program equivalence is not "
    "proved; agreement with Agave is not "
    "claimed; this is the model against "
    "the checker class, it does not prove "
    "the model matches the ELF, the "
    "interpreter or Agave on any input",
]


def memo_model_code(signers, data):
    """Python mirror of Lean memoModelCode:
    0 exactly when the Memo model accepts
    (memo_bridge mirror of Memo.lean
    memoAccepts), 1 exactly when it
    rejects."""
    return 0 if mb.memo_accepts(
        list(signers), bytes(data)) else 1


def correspondence_ok(exec_code, signers, data):
    """Python mirror of the Lean
    memoExecCorresponds predicate on a
    decided execution code: code 0 exactly
    when the model accepts."""
    return (exec_code == 0) == (
        memo_model_code(signers, data) == 0)


def rejection_cause(signers, data):
    """Python mirror of the Lean cause
    cells: accept exactly all signers and
    valid UTF-8; otherwise unsigned-only,
    invalid-only, or both."""
    unsigned = not all(signers)
    invalid = not mb.valid_utf8(bytes(data))
    if unsigned and invalid:
        return "both"
    if unsigned:
        return "unsigned-only"
    if invalid:
        return "invalid-only"
    return "accept"


def cause_count(signers, data):
    """Python mirror of Lean
    memoCauseCount: one for an unsigned
    account, one for invalid UTF-8."""
    return ((0 if all(signers) else 1)
            + (0 if mb.valid_utf8(bytes(data))
               else 1))


def cause_pair(cause):
    """Python mirror of the Lean cause
    pair for a cause cell name."""
    return (cause in ("unsigned-only", "both"),
            cause in ("invalid-only", "both"))


def hamming_distance(left, right):
    """Python mirror of Lean
    memoCauseHamming: differing cause
    coordinates between two cells."""
    return sum(1 for a, b in zip(left, right, strict=True)
               if a != b)


def code_polynomial(count):
    """Python mirror of Lean
    memoCodePolynomial: count times
    three minus count over two."""
    return count * (3 - count) // 2


def cause_flip(mask, pair):
    """Python mirror of Lean
    memoCauseFlip: flip each cause
    coordinate the mask marks."""
    return (pair[0] != mask[0],
            pair[1] != mask[1])


def dyadic_weight(count):
    """Python mirror of Lean
    memoDyadicWeight: count weights in
    quarters, 1, 2, 1 for counts
    0, 1, 2, else 0."""
    return {0: 1, 1: 2, 2: 1}.get(count, 0)


def dyadic_length(cause):
    """Python mirror of Lean
    memoDyadicLength: two bits name
    the two causes on every cell."""
    return 2


def cause_swap(pair):
    """Python mirror of Lean
    memoCauseSwap: exchange the signer
    cause and the data cause."""
    return (pair[1], pair[0])


def cause_or(pair):
    """Python mirror of Lean
    memoCauseOr: either cause holds."""
    return pair[0] or pair[1]


def cause_and(pair):
    """Python mirror of Lean
    memoCauseAnd: both causes hold."""
    return pair[0] and pair[1]


def cause_gray(pair):
    """Python mirror of Lean
    memoCauseGray: keep the signer
    cause, xor it into the data
    cause."""
    return (pair[0], pair[0] != pair[1])


def cause_char(mask, pair):
    """Python mirror of Lean
    memoCauseChar: the Walsh character
    of a cause cell at a mask, minus
    one to the number of picked causes
    present, so plus or minus one."""
    picked = sum(1 for m, p in zip(mask, pair, strict=True)
                 if m and p)
    return -1 if picked % 2 else 1


def mismatch_direction(exec_code, signers, data):
    """Python mirror of the Lean mismatch
    directions: code0-reject exactly
    execution code 0 with positive
    count, nonzero-accept exactly
    nonzero code with count 0, else
    None when correspondence holds."""
    count = cause_count(signers, data)
    if exec_code == 0 and count > 0:
        return "code0-reject"
    if exec_code != 0 and count == 0:
        return "nonzero-accept"
    return None


def outcome_cases(elf):
    loaded = wt.whole_text(elf)["_loaded"]
    program_key = chain.b58decode(
        mb.MEMO_PROGRAM_ID)
    cases = []
    for label, shape, data, account in CASES:
        row = cx._run_shape(
            loaded, program_key, shape, data,
            chunked=True)
        cases.append({"label": label,
                      "account": account,
                      "shape": shape, **row})
    return cases


def prior_cases(receipts_dir=sc.RECEIPTS):
    """Every previously kernel-decided case:
    all bridge receipts except this leg
    own, each trace tied to its decided
    chunks."""
    return sc.prior_cases(
        receipts_dir, exclude={OWN_RECEIPT})


def census_data(elf, cases):
    prior = prior_cases()
    data = sc.census(elf, cases, prior=prior)
    before = sc.census(elf, [], prior=prior)
    data["prior_census"] = {
        "total_cases": before["total_cases"],
        "total_steps": before["total_steps"],
        "visited_count": before["visited_count"],
        "distinct_edges":
            before["distinct_edges"],
        "jump_edge_count":
            before["jump_edge_count"],
        "conditional_jump_outcomes":
            before["conditional_jump_outcomes"],
        "ja_outcomes": before["ja_outcomes"],
        "counts": before["counts"],
    }
    return data


def differentials(elf, census):
    loaded = wt.whole_text(elf)["_loaded"]
    program_key = chain.b58decode(
        mb.MEMO_PROGRAM_ID)
    visited = set(census["visited_sites"])
    rows = []
    for label, shape, data, desc in DIFFERENTIALS:
        row = cx._run_shape(
            loaded, program_key, shape, data)
        interp = row.pop("interpreter")
        row.pop("_buf", None)
        code = cx.trichotomy_class_ok(
            interp["trace"])
        rows.append({
            "label": label,
            "shape": desc,
            **row,
            "interpreter": {
                k: interp[k] for k in (
                    "ok", "error_kind", "halt",
                    "fault", "r0", "logs",
                    "syscalls", "steps",
                    "trace_sha256",
                    "trace_distinct_pcs",
                    "final_pc")},
            "exec_code": code,
            "model_code": memo_model_code(
                row["signers"],
                bytes.fromhex(row["data_hex"])),
            "correspondence_ok":
                correspondence_ok(
                    code, row["signers"],
                    bytes.fromhex(
                        row["data_hex"])),
            "new_sites_vs_decided_census":
                sorted(set(interp["trace"])
                       - visited),
        })
    return rows


def decided_rows(cases, receipts_dir=sc.RECEIPTS):
    """One row per decided execution: the
    296 prior receipt cases (trace tied to
    decided chunks by prior_cases, model
    verdict recomputed from the recorded
    signer list and data) plus the new
    cases. Python-derived, re-derived in
    tests."""
    prior = prior_cases(receipts_dir)
    recorded = {}
    for path in sorted(
            Path(receipts_dir).glob("*.json")):
        if path.name == OWN_RECEIPT:
            continue
        receipt = json.loads(path.read_text())
        for case in receipt.get("cases") or []:
            recorded[(path.name,
                      case["label"])] = case
    rows = []
    for entry in prior:
        case = recorded[(entry["receipt"],
                         entry["label"])]
        rows.append(_row(
            entry["label"], entry["receipt"],
            entry["_trace"], case))
    for case in cases:
        rows.append(_row(
            case["label"], OWN_RECEIPT,
            case["interpreter"]["trace"], case))
    return rows


def _row(label, receipt, trace, case):
    signers = case["signers"]
    data = bytes.fromhex(case["data_hex"])
    code = cx.trichotomy_class_ok(trace)
    model_ok = mb.memo_accepts(signers, data)
    if model_ok != case["model"]["ok"]:
        raise ValueError(
            f"{receipt}:{label} recorded model "
            "verdict does not re-derive")
    return {
        "label": label,
        "receipt": receipt,
        "signers": signers,
        "data_hex": case["data_hex"],
        "exec_code": code,
        "model_ok": model_ok,
        "model_code": 0 if model_ok else 1,
        "correspondence_ok":
            correspondence_ok(code, signers, data),
        "cause": rejection_cause(signers, data),
        "cause_count": cause_count(signers, data),
        "halt": case["interpreter"]["halt"],
        "interpreter_ok":
            case["interpreter"]["ok"],
        "agree": case["agree"],
    }


def model_classification(cases):
    rows = decided_rows(cases)
    cross = Counter(
        (r["exec_code"], r["model_ok"])
        for r in rows)
    halt_cross = Counter(
        (r["exec_code"], r["halt"]) for r in rows)
    return {
        "total_cases": len(rows),
        "exec_code_counts": {
            str(code): sum(
                1 for r in rows
                if r["exec_code"] == code)
            for code in (0, 1, 2, 3)},
        "model_code_counts": {
            str(code): sum(
                1 for r in rows
                if r["model_code"] == code)
            for code in (0, 1)},
        "cross_tab": {
            f"{code}:{'accept' if ok else 'reject'}":
                cross.get((code, ok), 0)
            for code in (0, 1, 2, 3)
            for ok in (True, False)},
        "correspondence_holds": sum(
            1 for r in rows
            if r["correspondence_ok"]),
        "correspondence_fails": sum(
            1 for r in rows
            if not r["correspondence_ok"]),
        "code_equal": sum(
            1 for r in rows
            if r["exec_code"] == r["model_code"]),
        "code_equal_and_corresponds": sum(
            1 for r in rows
            if r["exec_code"] == r["model_code"]
            and r["correspondence_ok"]),
        "corresponds_without_code_equal": sum(
            1 for r in rows
            if r["correspondence_ok"]
            and r["exec_code"] != r["model_code"]),
        "mismatch_code0_reject":
            cross.get((0, False), 0),
        "mismatch_nonzero_accept": sum(
            cross.get((code, True), 0)
            for code in (1, 2, 3)),
        "mismatch_by_direction": {
            direction: sum(
                1 for r in rows
                if mismatch_direction(
                    r["exec_code"], r["signers"],
                    bytes.fromhex(
                        r["data_hex"])) == direction)
            for direction in (
                "code0-reject",
                "nonzero-accept")},
        "mismatch_code0_by_cause": {
            cause: sum(
                1 for r in rows
                if r["exec_code"] == 0
                and not r["model_ok"]
                and r["cause"] == cause)
            for cause in (
                "unsigned-only",
                "invalid-only", "both")},
        "mismatch_nonzero_by_count": {
            str(count): sum(
                1 for r in rows
                if r["exec_code"] != 0
                and r["model_ok"]
                and r["cause_count"] == count)
            for count in (0, 1, 2)},
        "joint_cross_tab": {
            f"{code}:{'accept' if ok else 'reject'}"
            f":{halt}":
                sum(1 for r in rows
                    if r["exec_code"] == code
                    and r["model_ok"] == ok
                    and r["halt"] == halt)
            for code in (0, 1, 2, 3)
            for ok in (True, False)
            for halt in ("exit", "abort",
                         "fault")},
        "joint_cells": {
            f"{code}:{'accept' if ok else 'reject'}":
                cross.get((code, ok), 0)
            for code in (0, 1, 2, 3)
            for ok in (True, False)},
        "cause_counts": {
            cause: sum(
                1 for r in rows
                if r["cause"] == cause)
            for cause in ("accept",
                          "unsigned-only",
                          "invalid-only", "both")},
        "cause_cross_tab": {
            f"{code}:{cause}": sum(
                1 for r in rows
                if r["exec_code"] == code
                and r["cause"] == cause)
            for code in (0, 1, 2, 3)
            for cause in ("accept",
                          "unsigned-only",
                          "invalid-only", "both")},
        "exec_halt_cross_tab": {
            f"{code}:{halt}":
                halt_cross.get((code, halt), 0)
            for code in (0, 1)
            for halt in ("exit", "abort",
                         "fault")},
        "cause_count_counts": {
            str(count): sum(
                1 for r in rows
                if r["cause_count"] == count)
            for count in (0, 1, 2)},
        "cause_count_cross_tab": {
            f"{code}:count{count}": sum(
                1 for r in rows
                if r["exec_code"] == code
                and r["cause_count"] == count)
            for code in (0, 1, 2, 3)
            for count in (0, 1, 2)},
        "cause_parity_counts": {
            parity: sum(
                1 for r in rows
                if r["cause_count"] % 2
                == (0 if parity == "even"
                    else 1))
            for parity in ("even", "odd")},
        "cause_parity_cross_tab": {
            f"{code}:{parity}": sum(
                1 for r in rows
                if r["exec_code"] == code
                and r["cause_count"] % 2
                == (0 if parity == "even"
                    else 1))
            for code in (0, 1, 2, 3)
            for parity in ("even", "odd")},
        "agree_count": sum(
            1 for r in rows if r["agree"]),
        "interpreter_ok_count": sum(
            1 for r in rows
            if r["interpreter_ok"]),
        "interpreter_ok_exec_codes": sorted({
            r["exec_code"] for r in rows
            if r["interpreter_ok"]}),
        "count_fiber_counts": {
            "0:accept": sum(
                1 for r in rows
                if r["cause_count"] == 0),
            "1:unsigned-only": sum(
                1 for r in rows
                if r["cause_count"] == 1
                and r["cause"] == "unsigned-only"),
            "1:invalid-only": sum(
                1 for r in rows
                if r["cause_count"] == 1
                and r["cause"] == "invalid-only"),
            "2:both": sum(
                1 for r in rows
                if r["cause_count"] == 2)},
        "code_fiber_counts": {
            "0:count0": sum(
                1 for r in rows
                if r["model_code"] == 0
                and r["cause_count"] == 0),
            "1:count1": sum(
                1 for r in rows
                if r["model_code"] == 1
                and r["cause_count"] == 1),
            "1:count2": sum(
                1 for r in rows
                if r["model_code"] == 1
                and r["cause_count"] == 2)},
        "joint_image_counts": {
            f"{count}:{code}": sum(
                1 for r in rows
                if r["cause_count"] == count
                and r["model_code"] == code)
            for count in (0, 1, 2)
            for code in (0, 1)},
        "joint_image_excluded": {
            f"{count}:{code}": sum(
                1 for r in rows
                if r["cause_count"] == count
                and r["model_code"] == code)
            for count, code in
            ((0, 1), (1, 0), (2, 0))},
        "joint_realization": {
            "realized_pairs": sorted(
                f"{count}:{code}"
                for count, code in {
                    (r["cause_count"],
                     r["model_code"])
                    for r in rows}),
            "count_values": sorted({
                r["cause_count"] for r in rows}),
            "code_values": sorted({
                r["model_code"] for r in rows}),
            "excluded_pairs": ["0:1", "1:0",
                               "2:0"]},
        "partition_counts": {
            "accept": sum(
                1 for r in rows
                if r["cause"] == "accept"),
            "unsigned-only": sum(
                1 for r in rows
                if r["cause"] == "unsigned-only"),
            "invalid-only": sum(
                1 for r in rows
                if r["cause"] == "invalid-only"),
            "both": sum(
                1 for r in rows
                if r["cause"] == "both")},
        "diamond_counts": {
            "bottom:accept:rank0": sum(
                1 for r in rows
                if r["cause_count"] == 0),
            "atom:unsigned-only:rank1": sum(
                1 for r in rows
                if r["cause"] == "unsigned-only"),
            "atom:invalid-only:rank1": sum(
                1 for r in rows
                if r["cause"] == "invalid-only"),
            "top:both:rank2": sum(
                1 for r in rows
                if r["cause_count"] == 2)},
        "monotonicity_counts": {
            "count0:code0": sum(
                1 for r in rows
                if r["cause_count"] == 0
                and r["model_code"] == 0),
            "count1:code1": sum(
                1 for r in rows
                if r["cause_count"] == 1
                and r["model_code"] == 1),
            "count2:code1": sum(
                1 for r in rows
                if r["cause_count"] == 2
                and r["model_code"] == 1),
            "code_is_capped_count": sum(
                1 for r in rows
                if r["model_code"]
                == min(1, r["cause_count"]))},
        "functional_dependency_counts": {
            "count0:code0": sum(
                1 for r in rows
                if r["cause_count"] == 0
                and r["model_code"] == 0),
            "count1:code1": sum(
                1 for r in rows
                if r["cause_count"] == 1
                and r["model_code"] == 1),
            "count2:code1": sum(
                1 for r in rows
                if r["cause_count"] == 2
                and r["model_code"] == 1),
            "code_determined_by_count": sum(
                1 for r in rows
                if r["model_code"]
                == min(1, r["cause_count"])),
            "code1_fiber": sum(
                1 for r in rows
                if r["model_code"] == 1),
            "distinct_counts_for_code1": len({
                r["cause_count"] for r in rows
                if r["model_code"] == 1}),
            "distinct_codes_for_count1": len({
                r["model_code"] for r in rows
                if r["cause_count"] == 1})},
        "complement_counts": {
            "count0_complements_to_2": sum(
                1 for r in rows
                if r["cause_count"] == 0),
            "count1_self_complementary": sum(
                1 for r in rows
                if r["cause_count"] == 1),
            "count2_complements_to_0": sum(
                1 for r in rows
                if r["cause_count"] == 2),
            "accept_pairs_with_both": sum(
                1 for r in rows
                if r["cause"] in ("accept", "both")),
            "single_cause_pairs": sum(
                1 for r in rows
                if r["cause"] in ("unsigned-only",
                                  "invalid-only")),
            "complement_sum_is_2": sum(
                1 for r in rows
                if r["cause_count"]
                + (2 - r["cause_count"]) == 2)},
        "absorption_counts": {
            "join_absorbs_meet": sum(
                1 for r in rows
                if all(
                    (u or (u and v)) == u
                    for u, v in (
                        (r["cause"] in
                         ("unsigned-only", "both"),
                         r["cause"] in
                         ("invalid-only", "both")),
                        (r["cause"] in
                         ("invalid-only", "both"),
                         r["cause"] in
                         ("unsigned-only",
                          "both"))))),
            "meet_absorbs_join": sum(
                1 for r in rows
                if all(
                    (u and (u or v)) == u
                    for u, v in (
                        (r["cause"] in
                         ("unsigned-only", "both"),
                         r["cause"] in
                         ("invalid-only", "both")),
                        (r["cause"] in
                         ("invalid-only", "both"),
                         r["cause"] in
                         ("unsigned-only",
                          "both"))))),
            "count_absorbs_code": sum(
                1 for r in rows
                if max(r["cause_count"],
                       r["model_code"])
                == r["cause_count"]),
            "code_absorbed_by_count": sum(
                1 for r in rows
                if min(r["cause_count"],
                       r["model_code"])
                == r["model_code"]),
            "bottom_absorbed": sum(
                1 for r in rows
                if max(0, r["cause_count"])
                == r["cause_count"]),
            "top_absorbed": sum(
                1 for r in rows
                if min(2, r["cause_count"])
                == r["cause_count"])},
        "hamming_counts": {
            "distance0_from_accept": sum(
                1 for r in rows
                if hamming_distance(
                    cause_pair(r["cause"]),
                    (False, False)) == 0),
            "distance1_from_accept": sum(
                1 for r in rows
                if hamming_distance(
                    cause_pair(r["cause"]),
                    (False, False)) == 1),
            "distance2_from_accept": sum(
                1 for r in rows
                if hamming_distance(
                    cause_pair(r["cause"]),
                    (False, False)) == 2),
            "self_distance_zero": sum(
                1 for r in rows
                if hamming_distance(
                    cause_pair(r["cause"]),
                    cause_pair(r["cause"])) == 0),
            "complement_distance_two": sum(
                1 for r in rows
                if hamming_distance(
                    cause_pair(r["cause"]),
                    tuple(not u for u in
                          cause_pair(
                              r["cause"]))) == 2),
            "triangle_via_both": sum(
                1 for r in rows
                if hamming_distance(
                    cause_pair(r["cause"]),
                    (False, False))
                <= hamming_distance(
                    cause_pair(r["cause"]),
                    (True, True))
                + hamming_distance(
                    (True, True),
                    (False, False)))},
        "polynomial_counts": {
            "code_is_polynomial": sum(
                1 for r in rows
                if r["model_code"]
                == code_polynomial(
                    r["cause_count"])),
            "twice_code": sum(
                1 for r in rows
                if 2 * r["model_code"]
                == r["cause_count"]
                * (3 - r["cause_count"])),
            "symmetry": sum(
                1 for r in rows
                if code_polynomial(
                    r["cause_count"])
                == code_polynomial(
                    3 - r["cause_count"])),
            "count0_code0": sum(
                1 for r in rows
                if r["cause_count"] == 0
                and r["model_code"] == 0),
            "count1_code1": sum(
                1 for r in rows
                if r["cause_count"] == 1
                and r["model_code"] == 1),
            "count2_code1": sum(
                1 for r in rows
                if r["cause_count"] == 2
                and r["model_code"] == 1)},
        "orbit_klein_counts": {
            "orbit_size_four": sum(
                1 for r in rows
                if len({cause_flip(
                    mask,
                    cause_pair(r["cause"]))
                    for mask in (
                        (False, False),
                        (True, False),
                        (False, True),
                        (True, True))}) == 4),
            "identity": sum(
                1 for r in rows
                if cause_flip(
                    (False, False),
                    cause_pair(r["cause"]))
                == cause_pair(r["cause"])),
            "involution": sum(
                1 for r in rows
                if all(
                    cause_flip(
                        mask,
                        cause_flip(
                            mask,
                            cause_pair(
                                r["cause"])))
                    == cause_pair(r["cause"])
                    for mask in (
                        (False, False),
                        (True, False),
                        (False, True),
                        (True, True)))),
            "composition": sum(
                1 for r in rows
                if all(
                    cause_flip(
                        mask2,
                        cause_flip(
                            mask1,
                            cause_pair(
                                r["cause"])))
                    == cause_flip(
                        (mask1[0] != mask2[0],
                         mask1[1] != mask2[1]),
                        cause_pair(r["cause"]))
                    for mask1 in (
                        (False, False),
                        (True, False),
                        (False, True),
                        (True, True))
                    for mask2 in (
                        (False, False),
                        (True, False),
                        (False, True),
                        (True, True)))),
            "free": sum(
                1 for r in rows
                if all(
                    cause_flip(
                        mask,
                        cause_pair(r["cause"]))
                    != cause_pair(r["cause"])
                    for mask in (
                        (True, False),
                        (False, True),
                        (True, True)))),
            "transitive": sum(
                1 for r in rows
                if {cause_flip(
                    mask,
                    cause_pair(r["cause"]))
                    for mask in (
                        (False, False),
                        (True, False),
                        (False, True),
                        (True, True))}
                == {(False, False),
                    (True, False),
                    (False, True),
                    (True, True)}),
            "accept_orbit": sum(
                1 for r in rows
                if r["cause"] == "accept"),
            "both_in_orbit": sum(
                1 for r in rows
                if cause_flip(
                    (True, True),
                    cause_pair(r["cause"]))
                == (not cause_pair(
                    r["cause"])[0],
                    not cause_pair(
                        r["cause"])[1]))},
        "entropy_dyadic_counts": {
            "weight_one_quarter": sum(
                1 for r in rows
                if dyadic_weight(
                    r["cause_count"]) == 1),
            "weight_two_quarters": sum(
                1 for r in rows
                if dyadic_weight(
                    r["cause_count"]) == 2),
            "code_length_two": sum(
                1 for r in rows
                if dyadic_length(
                    r["cause"]) == 2),
            "kraft_scaled": sum(
                1 for r in rows
                if 2 ** (2 - dyadic_length(
                    r["cause"])) == 1),
            "complement_weight_equal": sum(
                1 for r in rows
                if dyadic_weight(
                    r["cause_count"])
                == dyadic_weight(
                    2 - r["cause_count"])),
            "entropy_bound": sum(
                1 for r in rows
                if r["model_code"]
                <= dyadic_length(r["cause"])),
            "accept_weight": sum(
                1 for r in rows
                if r["cause"] == "accept"
                and dyadic_weight(
                    r["cause_count"]) == 1),
            "both_weight": sum(
                1 for r in rows
                if r["cause"] == "both"
                and dyadic_weight(
                    r["cause_count"]) == 1)},
        "swap_symmetry_counts": {
            "involution": sum(
                1 for r in rows
                if cause_swap(cause_swap(
                    cause_pair(r["cause"])))
                == cause_pair(r["cause"])),
            "fixed": sum(
                1 for r in rows
                if cause_swap(
                    cause_pair(r["cause"]))
                == cause_pair(r["cause"])),
            "exchanged": sum(
                1 for r in rows
                if cause_swap(
                    cause_pair(r["cause"]))
                != cause_pair(r["cause"])),
            "count_invariant": sum(
                1 for r in rows
                if sum(cause_swap(
                    cause_pair(r["cause"])))
                == r["cause_count"]),
            "code_invariant": sum(
                1 for r in rows
                if min(sum(cause_swap(
                    cause_pair(r["cause"]))), 1)
                == r["model_code"]),
            "hamming_isometry": sum(
                1 for r in rows
                if hamming_distance(
                    cause_swap(
                        cause_pair(r["cause"])),
                    cause_swap((False, False)))
                == hamming_distance(
                    cause_pair(r["cause"]),
                    (False, False))),
            "complement_commute": sum(
                1 for r in rows
                if cause_swap(cause_flip(
                    (True, True),
                    cause_pair(r["cause"])))
                == cause_flip(
                    (True, True),
                    cause_swap(
                        cause_pair(r["cause"])))),
            "accept_fixed": sum(
                1 for r in rows
                if r["cause"] == "accept"
                and cause_swap(
                    cause_pair(r["cause"]))
                == (False, False))},
        "de_morgan_counts": {
            "not_or_is_and_not": sum(
                1 for r in rows
                if (not cause_or(
                    cause_pair(r["cause"])))
                == ((not cause_pair(
                    r["cause"])[0])
                    and (not cause_pair(
                        r["cause"])[1]))),
            "not_and_is_or_not": sum(
                1 for r in rows
                if (not cause_and(
                    cause_pair(r["cause"])))
                == ((not cause_pair(
                    r["cause"])[0])
                    or (not cause_pair(
                        r["cause"])[1]))),
            "accept_not_or": sum(
                1 for r in rows
                if r["cause"] == "accept"
                and not cause_or(
                    cause_pair(r["cause"]))),
            "reject_or": sum(
                1 for r in rows
                if r["cause"] != "accept"
                and cause_or(
                    cause_pair(r["cause"]))),
            "both_and": sum(
                1 for r in rows
                if cause_and(
                    cause_pair(r["cause"]))),
            "single_or_not_and": sum(
                1 for r in rows
                if cause_or(cause_pair(r["cause"]))
                and not cause_and(
                    cause_pair(r["cause"]))),
            "complement": sum(
                1 for r in rows
                if cause_or(cause_flip(
                    (True, True),
                    cause_pair(r["cause"])))
                == (not cause_and(
                    cause_pair(r["cause"])))
                and cause_and(cause_flip(
                    (True, True),
                    cause_pair(r["cause"])))
                == (not cause_or(
                    cause_pair(r["cause"])))),
            "swap_invariant": sum(
                1 for r in rows
                if cause_or(cause_swap(
                    cause_pair(r["cause"])))
                == cause_or(
                    cause_pair(r["cause"]))
                and cause_and(cause_swap(
                    cause_pair(r["cause"])))
                == cause_and(
                    cause_pair(r["cause"])))},
        "gray_code_counts": {
            "involution": sum(
                1 for r in rows
                if cause_gray(cause_gray(
                    cause_pair(r["cause"])))
                == cause_pair(r["cause"])),
            "fixed": sum(
                1 for r in rows
                if cause_gray(
                    cause_pair(r["cause"]))
                == cause_pair(r["cause"])),
            "exchanged": sum(
                1 for r in rows
                if cause_gray(
                    cause_pair(r["cause"]))
                != cause_pair(r["cause"])),
            "code_invariant": sum(
                1 for r in rows
                if cause_or(cause_gray(
                    cause_pair(r["cause"])))
                == cause_or(
                    cause_pair(r["cause"]))),
            "distance_zero": sum(
                1 for r in rows
                if hamming_distance(
                    cause_pair(r["cause"]),
                    cause_gray(
                        cause_pair(r["cause"])))
                == 0),
            "distance_one": sum(
                1 for r in rows
                if hamming_distance(
                    cause_pair(r["cause"]),
                    cause_gray(
                        cause_pair(r["cause"])))
                == 1),
            "accept_fixed": sum(
                1 for r in rows
                if r["cause"] == "accept"
                and cause_gray(
                    cause_pair(r["cause"]))
                == (False, False)),
            "both_exchanged": sum(
                1 for r in rows
                if r["cause"] == "both"
                and cause_gray(
                    cause_pair(r["cause"]))
                == (True, False)),
            "cycle_adjacent": sum(
                1 for r in rows
                if all(
                    hamming_distance(a, b) == 1
                    for a, b in (
                        ((False, False),
                         (False, True)),
                        ((False, True),
                         (True, True)),
                        ((True, True),
                         (True, False)),
                        ((True, False),
                         (False, False)))))},
        "walsh_counts": {
            "empty_mask_sum": sum(
                cause_char((False, False),
                           cause_pair(r["cause"]))
                for r in rows),
            "signer_mask_sum": sum(
                cause_char((True, False),
                           cause_pair(r["cause"]))
                for r in rows),
            "data_mask_sum": sum(
                cause_char((False, True),
                           cause_pair(r["cause"]))
                for r in rows),
            "both_mask_sum": sum(
                cause_char((True, True),
                           cause_pair(r["cause"]))
                for r in rows),
            "signer_mask_negative": sum(
                1 for r in rows
                if cause_char(
                    (True, False),
                    cause_pair(r["cause"])) == -1),
            "data_mask_negative": sum(
                1 for r in rows
                if cause_char(
                    (False, True),
                    cause_pair(r["cause"])) == -1),
            "both_mask_negative": sum(
                1 for r in rows
                if cause_char(
                    (True, True),
                    cause_pair(r["cause"])) == -1),
            "values_pm_one": sum(
                1 for r in rows
                if all(
                    cause_char(mask, cause_pair(
                        r["cause"])) in (1, -1)
                    for mask in (
                        (False, False),
                        (True, False),
                        (False, True),
                        (True, True)))),
            "product_rule": sum(
                1 for r in rows
                if all(
                    cause_char(mask1, cause_pair(
                        r["cause"]))
                    * cause_char(mask2, cause_pair(
                        r["cause"]))
                    == cause_char(
                        (mask1[0] != mask2[0],
                         mask1[1] != mask2[1]),
                        cause_pair(r["cause"]))
                    for mask1 in (
                        (False, False),
                        (True, False),
                        (False, True),
                        (True, True))
                    for mask2 in (
                        (False, False),
                        (True, False),
                        (False, True),
                        (True, True)))),
            "char_sum_four": sum(
                1 for r in rows
                if sum(
                    cause_char(mask, cause_pair(
                        r["cause"]))
                    for mask in (
                        (False, False),
                        (True, False),
                        (False, True),
                        (True, True))) == 4),
            "char_sum_zero": sum(
                1 for r in rows
                if sum(
                    cause_char(mask, cause_pair(
                        r["cause"]))
                    for mask in (
                        (False, False),
                        (True, False),
                        (False, True),
                        (True, True))) == 0),
            "parseval": sum(
                1 for r in rows
                if sum(
                    cause_char(mask, cause_pair(
                        r["cause"])) ** 2
                    for mask in (
                        (False, False),
                        (True, False),
                        (False, True),
                        (True, True))) == 4)},
        "model_values": [
            {"signers": signers, "data": data,
             "model_code": code}
            for signers, data, code
            in MODEL_VALUES],
    }


def remainder_facts(elf, census, cases):
    """Concrete remainder counts against the
    decided visited union, plus the model
    classification. Python-derived from the
    pinned fixture, census and decided
    traces, re-derived in tests; the model
    code values are kernel-decided in
    model_kernel_check and the census
    counts in the census kernel check. The
    full slice-guard remainder of iteration
    77 is recorded in its receipt and is
    not re-decided here."""
    whole = wt.whole_text(elf)
    visited = set(census["visited_sites"])
    loaded = whole["_loaded"]
    text = loaded["text"]
    slots = [text[i * 8:i * 8 + 8]
             for i in range(len(text) // 8)]
    callx = [pc for pc, slot in enumerate(slots)
             if slot[0] == 0x8D]
    abort = sorted(
        int(pc) for pc, name
        in whole["syscalls"].items()
        if name == "abort")
    return {
        "slot_count": len(slots),
        "callx_sites": callx,
        "callx_total": len(callx),
        "callx_visited":
            sorted(set(callx) & visited),
        "callx_unvisited":
            sorted(set(callx) - visited),
        "abort_total": len(abort),
        "abort_visited":
            sorted(set(abort) & visited),
        "abort_unvisited_count":
            len(set(abort) - visited),
        "opcode_af_sites": [
            pc for pc, slot in enumerate(slots)
            if slot[0] == 0xAF],
        "visited_sites": census["visited_sites"],
        "slice_guard_walsh":
            model_classification(cases),
    }


def _lean_list(values, kind):
    if kind == "bool":
        body = ", ".join(
            "true" if v else "false"
            for v in values)
    else:
        body = ", ".join(str(v) for v in values)
    return f"[{body}]"


def render_model_fragment(mutant=None):
    """Lean fragment kernel-deciding the
    model code values and the cause
    cells on concrete pc lists against the
    outcome code. With mutant set, one
    expected value is flipped and the
    fragment must be rejected."""
    lines = ["import Sbpf", "",
             "open MeridianSbpf", ""]
    for signers, data, code in MODEL_VALUES:
        expected = code
        if mutant == "model-code" and code == 0:
            expected = 1
            mutant = None
        lines.append(
            "example : memoModelCode "
            f"{_lean_list(signers, 'bool')} "
            f"{_lean_list(data, 'nat')} "
            f"= {expected} := by decide")
    # Residual and running cells on concrete pc
    # lists: succeeding trace with accepting
    # model (holds), succeeding trace with
    # rejecting model (mismatch), unique-
    # witness trace with accepting model
    # (mismatch), unique-witness trace with
    # rejecting model (holds), stated
    # through the outcome code values.
    for signers, data, parity in (
            ([True], [0x68, 0x69], 0),
            ([False], [0x68, 0x69], 1),
            ([True], [0xFF], 1),
            ([False], [0xFF], 1)):
        expected = parity
        if mutant == "capped-count":
            expected = 1 - parity
            mutant = None
        lines.append(
            "example : min 1 "
            "(memoCauseCount "
            f"{_lean_list(signers, 'bool')} "
            f"{_lean_list(data, 'nat')}) "
            f"= {expected} := by decide")
    cells = [
        ("[282, 7, 0]", ".halted",
         [True], [0x68, 0x69], 2, 0),
        ("[282, 7, 0]", ".halted",
         [False], [0x68, 0x69], 2, 1),
        ("[282]", ".running",
         [True], [0xC0, 0x80], 3, 1),
        ("[282]", ".running",
         [True, True], [0x68, 0x69], 3, 0),
    ]
    for pcs, oc, signers, data, ecode, mcode in cells:
        expected = mcode
        if mutant == "cause-cell":
            expected = 1 - mcode
            mutant = None
        lines.append(
            f"example : trichotomyOutcomeOk {pcs} "
            f"{oc} = {ecode} ∧ memoModelCode "
            f"{_lean_list(signers, 'bool')} "
            f"{_lean_list(data, 'nat')} "
            f"= {expected} := by decide")
    return "\n".join(lines) + "\n"


def model_kernel_check():
    """Kernel-decide the model fragment in
    its own Lean process against the
    content-hash olean cache, with two
    flipped-value mutants actually run and
    required to be rejected."""
    lean = proofseat.find_lean()
    if not lean:
        return {"checked": False, "ok": None,
                "reason":
                    "no Lean toolchain found"}
    started = time.time()
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        olean_dir, cache = ss.ensure_sbpf_olean(
            lean, tmp)
        if olean_dir is None:
            return {"checked": True, "ok": False,
                    "stage": "Sbpf.lean olean build",
                    "olean_cache": cache}
        env = {**os.environ,
               "LEAN_PATH": str(olean_dir)}
        for name, mutant in (
                ("values", None),
                ("model-code-mutant", "model-code"),
                ("walsh-cell-mutant",
                 "cause-cell"),
                ("capped-count-mutant",
                 "capped-count")):
            path = tmp / f"walsh-{name}.lean"
            path.write_text(
                render_model_fragment(mutant))
            run = subprocess.run(
                [lean, str(path)],
                capture_output=True, text=True,
                timeout=900, env=env, cwd=tmp)
            results[name] = run
    mutants = [{
        "name": name,
        "rejected": results[name].returncode != 0,
    } for name in ("model-code-mutant",
                   "walsh-cell-mutant",
                   "capped-count-mutant")]
    return {
        "checked": True,
        "ok": results["values"].returncode == 0
        and all(m["rejected"] for m in mutants),
        "model_values": [
            {"signers": signers, "data": data,
             "model_code": code}
            for signers, data, code
            in MODEL_VALUES],
        "mutants": mutants,
        "seconds": round(time.time() - started, 1),
        "olean_cache": cache,
        "output_tail": (
            results["values"].stdout
            + results["values"].stderr)[-500:],
    }


def build_receipt(elf=None):
    # One Lean kernel process at a time: a
    # 2500-step chunk decide peaks above
    # 3 GB, and two overlapping decides were
    # OOM-killed and retried under parallel
    # load in this leg first build attempt.
    ss.KERNEL_WORKERS = 1
    elf = elf if elf is not None else \
        FIXTURE.read_bytes()
    elf_sha = hashlib.sha256(elf).hexdigest()
    whole = wt.whole_text(elf)
    bound = ss.dst_bound(elf)
    all_slots = sc.sim.al.sb.ds.all_slot_dst_bound(
        elf)
    cases = outcome_cases(elf)
    data = census_data(elf, cases)
    diffs = differentials(elf, data)
    bounds = gd.pc_bounds(cases, whole)
    closure = gd.static_closure(elf)
    guard = gd.guard_facts(elf)
    rem = remainder_facts(elf, data, cases)
    kernel = ss.kernel_check(elf, whole, cases)
    census_kernel = sc.census_kernel_check(
        elf, data,
        generator="sbpf_slice_guard_"
                  "compose.py")
    model_kernel = model_kernel_check()
    kernel = {**kernel,
              "census": census_kernel,
              "slice_guard_walsh":
                  model_kernel,
              "ok": bool(kernel.get("ok"))
              and bool(census_kernel.get("ok"))
              and bool(model_kernel.get("ok"))}
    axioms = sbpf_slice.axiom_audit(
        HERE / "Sbpf.lean", "MeridianSbpf",
        AXIOM_THEOREMS)
    escapes = proofseat.audit_lean(
        [HERE / "Sbpf.lean"])
    cond = data["conditional_jump_outcomes"]
    agree_pattern = [case["agree"]
                     for case in cases] \
        == AGREE_PATTERN
    cls = rem["slice_guard_walsh"]
    proved = list(NEW_THEOREMS) if (
        kernel.get("ok")
        and axioms.get("standard_only")
        and escapes["escapes"] == []
        and bound["bound_holds"]
        and all_slots["bound_holds"]
        and agree_pattern
        and whole["unsupported_starts"] == 0
        and sum(cond.values())
        == data["conditional_jump_total"]
        and data["jump_offset_zero_sites"] == []
        and len(data["counts"]) == 44
        and cls["total_cases"] == 299
        and cls["correspondence_holds"] == 165
        and cls["correspondence_fails"] == 134
        and cls["cause_parity_counts"][
            "even"] == 216
        and cls["cause_parity_counts"][
            "odd"] == 83
        and cls["cause_cross_tab"][
            "0:unsigned-only"] == 12
        and cls["cause_cross_tab"][
            "1:unsigned-only"] == 44
        and cls["cause_cross_tab"][
            "1:invalid-only"] == 27
        and cls["cause_cross_tab"][
            "0:both"] == 1
        and cls["count_fiber_counts"] == {
            "0:accept": 215,
            "1:unsigned-only": 56,
            "1:invalid-only": 27,
            "2:both": 1}
        and cls["code_fiber_counts"] == {
            "0:count0": 215,
            "1:count1": 83,
            "1:count2": 1}
        and cls["mismatch_by_direction"] == {
            "code0-reject": 13,
            "nonzero-accept": 121}
        and cls["mismatch_code0_by_cause"] == {
            "unsigned-only": 12,
            "invalid-only": 0, "both": 1}
        and cls["joint_image_counts"] == {
            "0:0": 215, "0:1": 0,
            "1:0": 0, "1:1": 83,
            "2:0": 0, "2:1": 1}
        and cls["joint_image_excluded"] == {
            "0:1": 0, "1:0": 0, "2:0": 0}
        and cls["partition_counts"] == {
            "accept": 215,
            "unsigned-only": 56,
            "invalid-only": 27,
            "both": 1}
        and sum(cls["partition_counts"]
                .values()) == 299
        and cls["diamond_counts"] == {
            "bottom:accept:rank0": 215,
            "atom:unsigned-only:rank1": 56,
            "atom:invalid-only:rank1": 27,
            "top:both:rank2": 1}
        and cls["monotonicity_counts"] == {
            "count0:code0": 215,
            "count1:code1": 83,
            "count2:code1": 1,
            "code_is_capped_count": 299}
        and cls["functional_dependency_counts"] == {
            "count0:code0": 215,
            "count1:code1": 83,
            "count2:code1": 1,
            "code_determined_by_count": 299,
            "code1_fiber": 84,
            "distinct_counts_for_code1": 2,
            "distinct_codes_for_count1": 1}
        and cls["complement_counts"] == {
            "count0_complements_to_2": 215,
            "count1_self_complementary": 83,
            "count2_complements_to_0": 1,
            "accept_pairs_with_both": 216,
            "single_cause_pairs": 83,
            "complement_sum_is_2": 299}
        and cls["absorption_counts"] == {
            "join_absorbs_meet": 299,
            "meet_absorbs_join": 299,
            "count_absorbs_code": 299,
            "code_absorbed_by_count": 299,
            "bottom_absorbed": 299,
            "top_absorbed": 299}
        and cls["hamming_counts"] == {
            "distance0_from_accept": 215,
            "distance1_from_accept": 83,
            "distance2_from_accept": 1,
            "self_distance_zero": 299,
            "complement_distance_two": 299,
            "triangle_via_both": 299}
        and cls["polynomial_counts"] == {
            "code_is_polynomial": 299,
            "twice_code": 299,
            "symmetry": 299,
            "count0_code0": 215,
            "count1_code1": 83,
            "count2_code1": 1}
        and cls["orbit_klein_counts"] == {
            "orbit_size_four": 299,
            "identity": 299,
            "involution": 299,
            "composition": 299,
            "free": 299,
            "transitive": 299,
            "accept_orbit": 215,
            "both_in_orbit": 299}
        and cls["entropy_dyadic_counts"] == {
            "weight_one_quarter": 216,
            "weight_two_quarters": 83,
            "code_length_two": 299,
            "kraft_scaled": 299,
            "complement_weight_equal": 299,
            "entropy_bound": 299,
            "accept_weight": 215,
            "both_weight": 1}
        and cls["swap_symmetry_counts"] == {
            "involution": 299,
            "fixed": 216,
            "exchanged": 83,
            "count_invariant": 299,
            "code_invariant": 299,
            "hamming_isometry": 299,
            "complement_commute": 299,
            "accept_fixed": 215}
        and cls["de_morgan_counts"] == {
            "not_or_is_and_not": 299,
            "not_and_is_or_not": 299,
            "accept_not_or": 215,
            "reject_or": 84,
            "both_and": 1,
            "single_or_not_and": 83,
            "complement": 299,
            "swap_invariant": 299}
        and cls["gray_code_counts"] == {
            "involution": 299,
            "fixed": 242,
            "exchanged": 57,
            "code_invariant": 299,
            "distance_zero": 242,
            "distance_one": 57,
            "accept_fixed": 215,
            "both_exchanged": 1,
            "cycle_adjacent": 299}
        and cls["walsh_counts"] == {
            "empty_mask_sum": 299,
            "signer_mask_sum": 185,
            "data_mask_sum": 243,
            "both_mask_sum": 133,
            "signer_mask_negative": 57,
            "data_mask_negative": 28,
            "both_mask_negative": 83,
            "values_pm_one": 299,
            "product_rule": 299,
            "char_sum_four": 215,
            "char_sum_zero": 84,
            "parseval": 299}
        and cls["joint_realization"] == {
            "realized_pairs": ["0:0", "1:1",
                               "2:1"],
            "count_values": [0, 1, 2],
            "code_values": [0, 1],
            "excluded_pairs": ["0:1", "1:0",
                               "2:0"]}
    ) else []
    return {
        "kind": "memo-slice-guard-walsh",
        "program_id": mb.MEMO_PROGRAM_ID,
        "elf_sha256": elf_sha,
        "elf_pin_matches":
            elf_sha == mb.MEMO_ELF_SHA256,
        "lean_files": ["proof/Sbpf.lean",
                       "proof/Memo.lean"],
        "whole_text": {
            k: whole[k] for k in (
                "entry_pc", "slots",
                "instruction_starts",
                "unsupported_starts", "text_sha256",
                "decoded_sha256",
                "syscall_counts")},
        "pc_bounds": bounds,
        "static_closure": closure,
        "guard": guard,
        "remainder": rem,
        "dst_bound": bound,
        "all_slot_dst_bound": all_slots,
        "trace_base": ss.TRACE_BASE,
        "page_size": ss.PAGE_SIZE,
        "chunk_steps": ss.CHUNK_STEPS,
        "cases": [ss._public_case(c)
                  for c in cases],
        "census": data,
        "differentials": diffs,
        "kernel_check": kernel,
        "axiom_audit": axioms,
        "escape_audit":
            {"escapes": escapes["escapes"]},
        "proved": proved,
        "proved_note":
            "proved is Walsh characters "
            "in BridgeDistance "
            "(values plus or minus one, "
            "product rule, orthogonality "
            "over the four cells, and the "
            "accept indicator expansion; "
            "serEntry_bridge_distance_"
            "trichotomy_walsh), "
            "on top of iterations 78 to 107; "
            "over the 299 decided "
            "executions the correspondence "
            "holds on 165 and fails on 134 "
            "in both mismatch directions, "
            "Python-derived, so no "
            "unconditional code-0-iff-"
            "accepts or forall-input "
            "claim is made",
        "exercised": [
            "three new executions kernel "
            "decided at the nearest unvisited "
            "boundary "
            "(signer-truncated-4150 code 0 "
            "accepting model, signer-"
            "truncated-4050 code 0 accepting "
            "model, signer-truncated-3950 "
            "code 0 accepting model), census "
            "re-decided over 299 executions "
            "at 3358/7024 visited",
            "neighbouring differential shapes "
            "in the interpreter only, none "
            "reaching a new site",
        ],
        "unchecked": LIMITS,
        "not_an_audit": True,
    }


def render_summary(receipt):
    c = receipt["census"]
    cond = c["conditional_jump_outcomes"]
    rem = receipt["remainder"]
    cls = rem["slice_guard_walsh"]
    cross = cls["cross_tab"]
    lines = [
        "# Memo slice guard condition: "
        "Walsh characters "
        "in "
        "BridgeDistance, correspondence "
        "not holding over the decided "
        "executions",
        "",
        "",
        f"Program: `{receipt['program_id']}` "
        f"(Memo), pinned ELF sha256 "
        f"`{receipt['elf_sha256']}`, pin match "
        f"{receipt['elf_pin_matches']}.",
        "",
        f"Visited by the {c['total_cases']} "
        f"kernel-decided executions "
        f"({c['prior_case_count']} prior + 3 "
        f"new, {c['total_steps']:,} steps): "
        f"{c['visited_count']} of "
        f"{c['instruction_starts']} "
        f"instruction starts "
        f"({sc._pct(c['visited_count'], c['instruction_starts'])}), "
        f"{c['unvisited_count']} unvisited, "
        "unchanged from the 296-execution "
        "census (the three new executions "
        "visit no new site and move no "
        "census count). Visited is not "
        "reachable in general and unvisited "
        "does not mean unreachable.",
        "",
        f"Conditional jumps: "
        f"{c['conditional_jump_total']} sites, "
        f"both successors observed "
        f"{cond['both']}, taken only "
        f"{cond['takenOnly']}, fallthrough "
        f"only {cond['fallOnly']}, unvisited "
        f"{cond['unvisited']}.",
        "",
        "Model against class code over the "
        f"{cls['total_cases']} decided "
        "executions (Python-derived from "
        "the decided receipts, re-derived "
        "in tests):",
        "",
        f"- code 0 succeeding: "
        f"{cls['exec_code_counts']['0']} "
        f"({cross['0:accept']} model "
        f"acceptance, {cross['0:reject']} "
        "model rejection)",
        f"- code 1 unique-witness: "
        f"{cls['exec_code_counts']['1']} "
        f"({cross['1:accept']} model "
        f"acceptance, {cross['1:reject']} "
        "model rejection)",
        f"- cause cells: code 0 "
        f"{cls['cause_cross_tab']['0:accept']} "
        f"accept, "
        f"{cls['cause_cross_tab']['0:unsigned-only']} "
        f"unsigned-only, "
        f"{cls['cause_cross_tab']['0:invalid-only']} "
        f"invalid-only, "
        f"{cls['cause_cross_tab']['0:both']} "
        f"both; code 1 "
        f"{cls['cause_cross_tab']['1:accept']} "
        f"accept, "
        f"{cls['cause_cross_tab']['1:unsigned-only']} "
        f"unsigned-only, "
        f"{cls['cause_cross_tab']['1:invalid-only']} "
        f"invalid-only, "
        f"{cls['cause_cross_tab']['1:both']} "
        "both",
        f"- code 2 residual: "
        f"{cls['exec_code_counts']['2']}, "
        f"code 3 still running: "
        f"{cls['exec_code_counts']['3']}",
        f"- correspondence (code 0 exactly "
        f"when the model accepts) holds on "
        f"{cls['correspondence_holds']} and "
        f"fails on "
        f"{cls['correspondence_fails']}, in "
        "both mismatch directions, so no "
        "unconditional code-0-iff-accepts "
        "claim over the decided set and no "
        "forall-input claim is made.",
        f"- mismatch directions: code 0 "
        f"rejection {cls['mismatch_by_direction']['code0-reject']}, "
        f"nonzero acceptance {cls['mismatch_by_direction']['nonzero-accept']}; "
        f"cause parity: even "
        f"{cls['cause_parity_counts']['even']}, "
        f"odd {cls['cause_parity_counts']['odd']}; "
        "Walsh sums empty mask 299, "
        "signer mask 185, data mask 243, "
        "both mask 133; character sum "
        "four 215, zero 84; "
        "cells accept 215, unsigned-only 56, "
        "invalid-only 27, both 1.",
        "",
    ]
    contributions = {
        row["label"]: row
        for row in c["new_case_contributions"]}
    for case in receipt["cases"]:
        interp = case["interpreter"]
        row = contributions[case["label"]]
        lines.append(
            f"- {case['label']}: "
            f"{interp['steps']} steps in "
            f"{len(case['chunks'])} chunks, "
            f"{interp['trace_distinct_pcs']} "
            f"distinct pcs, new sites "
            f"{row['new_sites_vs_prior_and_earlier_new']}, "
            f"halt {interp['halt']}, fault "
            f"{interp['fault']}, final pc "
            f"{interp['final_pc']}, model ok "
            f"{case['model']['ok']}, agree "
            f"{case['agree']}.")
    lines += [
        "",
        f"- remainder: callx "
        f"{rem['callx_total']} sites, visited "
        f"{rem['callx_visited']}, unvisited "
        f"{len(rem['callx_unvisited'])}; "
        f"abort visited "
        f"{rem['abort_visited']} of "
        f"{rem['abort_total']}; opcode 0xaf "
        f"sites {rem['opcode_af_sites']} "
        "unvisited.",
        "",
        "## Proved",
        "",
    ]
    lines += [f"- {name}"
              for name in receipt["proved"]]
    lines += [
        "",
        receipt["proved_note"] + ".",
        "",
        "## Unchecked",
        "",
    ]
    lines += [f"- {item}"
              for item in receipt["unchecked"]]
    lines += [
        "",
        "Whole-program equivalence is not "
        "proved. Agreement with Agave is "
        "not claimed. This receipt is not "
        "an audit.",
        "",
    ]
    return "\n".join(lines)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(
        description="Build the Memo slice-"
                    "guard-walsh "
                    "receipt.")
    ap.add_argument("--out", required=True)
    ap.add_argument("--summary", required=True)
    args = ap.parse_args(argv)
    receipt = build_receipt()
    Path(args.out).write_text(
        json.dumps(receipt, indent=2) + "\n")
    Path(args.summary).write_text(
        render_summary(receipt))
    c = receipt["census"]
    for case in receipt["cases"]:
        interp = case["interpreter"]
        print(f"{case['label']}: "
              f"{interp['steps']} steps, "
              f"{len(case['chunks'])} chunks, "
              f"halt {interp['halt']}, fault "
              f"{interp['fault']}, agree "
              f"{case['agree']}")
    print(f"census: {c['visited_count']}/"
          f"{c['instruction_starts']} starts "
          f"visited over {c['total_cases']} "
          f"decided executions, counts "
          f"{c['counts']}")
    print(f"proved {len(receipt['proved'])} "
          f"theorem groups, kernel ok "
          f"{receipt['kernel_check'].get('ok')}, "
          "census ok "
          f"{receipt['kernel_check']['census'].get('ok')}")
    ok = (receipt["elf_pin_matches"]
          and receipt["proved"])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
