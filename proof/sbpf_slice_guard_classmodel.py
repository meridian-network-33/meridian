"""The Memo model verdict against the checker
class code, composed into BridgeDistance,
three further Memo executions kernel decided
across the correspondence cells, census
re-decided over 209 executions.

Iteration 77 proved the execution code sound
and complete against the execution outcome
(32 succeeding code 0, 174 unique-witness
code 1 and 0 residual over 206 decided
traces). This leg puts the Lean Memo
acceptance model beside that code. In
proof/Sbpf.lean, memoValidUtf8 and
memoAcceptsOk are transcribed from validUtf8
and memoAccepts in proof/Memo.lean (every
account a signer and the instruction data
well-formed strict UTF-8; the two files
compile separately with no import between
them, so equality of the transcription is
by identical definition bodies and
kernel-decided values, not a proved import
lemma). memoModelCode is 0 exactly when the
model accepts and 1 exactly when it rejects
(memoModelCode_eq_zero_iff,
memoModelCode_eq_one_iff,
memoModelCode_sound_complete), unsigned
accounts and invalid data coding 1
(memoModelCode_unsigned,
memoModelCode_invalid_data,
memoModelCode_examples).
memoExecCorresponds is the correspondence
predicate, execution code 0 exactly when
the model accepts, characterized and not
asserted: it holds exactly on code 0 with
acceptance or a nonzero code with rejection
(memoExecCorresponds_iff,
memoExecCorresponds_iff_modelCode) and
fails exactly on code 0 with rejection or a
nonzero code with acceptance
(memoExecCorresponds_not_iff). Composed
into BridgeDistance as the exactly stated
remainder
(serEntry_bridge_distance_trichotomy_model):
the iteration 77 execution characterization,
the model code readings and the
correspondence characterization side by
side, for a supplied signer list and data
list.

Over the decided set the correspondence
does not hold in general, and that is the
finding of this leg: of the 209 decided
executions, 33 code 0 succeeding (24 with
model acceptance, 9 with model rejection)
and 176 code 1 unique-witness (112 with
model acceptance, 64 with model rejection),
0 code 2 residual and 0 code 3 still
running, so the correspondence holds on
88 and fails on 121, in both mismatch
directions. The succeeding class is a
slice-guard trace class (no pc 46 to pc 0
edge, not residual), not program
acceptance: accepting executions that take
the edge code 1, and malformed executions
that fault or abort before the edge code
0 whatever the nominal model verdict on
their signer list and data is. No
unconditional code-0-iff-accepts claim
over the decided set and no forall-input
claim is made; which signer list and data
a serialized input presents, whether the
correspondence holds on an unrun input,
and whether the model matches the ELF, the
interpreter or Agave on any input, are not
claimed. The cross-tabulation is
Python-derived from the decided receipts
(each prior trace tied to its decided
chunks, each model verdict recomputed with
the memo_bridge mirror from the recorded
signer list and data) and re-derived in
tests, not one Lean theorem over 209
traces. The callx register check is still
discharged only over the decided
executions observed edges (10 of 37 callx
sites visited, 27 unvisited, unvisited is
not unreachable), opcode 0xaf at 2985 /
2992 and 65 of 67 abort sites stay
unvisited by decided executions, and
callx, syscall and memory behaviour
outside the decided set is not modelled
here. Whole-program equivalence is not
proved. Agreement with Agave is not
claimed.

The three cases decided here were
interpreter-only differentials in
iteration 77 and span the correspondence
cells, none residual, none still running
and none visiting a new site:

  signer-truncated-9100
              one signing account;
              serialized input truncated
              to 9,100 bytes: faults before
              the pc 46 to pc 0 edge, class
              code 0, model accepts,
              correspondence holds.
  second-account-duplicate-marker-117
              two accounts (first
              signing); second account
              duplicate marker rewritten
              0xff -> 117: takes the edge
              and aborts, class code 1,
              model rejects (unsigned
              second account),
              correspondence holds.
  signer-truncated-10361
              one signing account;
              serialized input truncated
              to 10,361 bytes: takes the
              edge twice and halts by
              exit, class code 1, model
              accepts, correspondence
              fails.

Census over 209 executions (206 prior + 3
new): 3,358 of 7,024 instruction starts
visited (47.8%, unchanged, no new site in
a decided execution), conditional jumps
both successors 165 of 629, taken only 43,
fallthrough only 89, unvisited 332 (all
unchanged). Census count list and visited
bitmap kernel-decided again over the new
literals, the three new case chunk traces
kernel-decided, the model code values
kernel-decided on concrete signer and data
lists with flipped-code mutants actually
run and rejected, and axioms audited over
the iteration 77 theorem list plus the new
theorems. The prior set is every bridge
receipt except this leg own, each trace
tied to its decided chunks before
counting. The union is Python set
arithmetic, re-derived in tests.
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
import sbpf_whole_text as wt  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = ("memo-slice-guard-"
               "classmodel-2026-12-31.json")

NEW_THEOREMS = [
    "memoAcceptsOk_iff",
    "memoModelCode_eq_zero_iff",
    "memoModelCode_eq_one_iff",
    "memoModelCode_sound_complete",
    "memoModelCode_unsigned",
    "memoModelCode_invalid_data",
    "memoModelCode_examples",
    "memoExecCorresponds_iff",
    "memoExecCorresponds_not_iff",
    "memoExecCorresponds_iff_modelCode",
    "serEntry_bridge_distance_"
    "trichotomy_model",
]

AXIOM_THEOREMS = [*cx.AXIOM_THEOREMS,
                  *NEW_THEOREMS]

# (label, shape, data, account description).
# Shapes are the iteration 77 differential
# shapes, reused through classexec
# _run_shape; see the module docstring for
# what each decides.
CASES = [
    ("signer-truncated-9100",
     "trunc9100", b"hi",
     "one signing account; serialized "
     "input truncated to 9100 bytes, memo "
     "data \"hi\""),
    ("second-account-duplicate-marker-117",
     "dupmarker117", b"hi",
     "two accounts (first signing); second "
     "account duplicate marker rewritten "
     "0xff -> 117, memo data \"hi\""),
    ("signer-truncated-10361",
     "trunc10361", b"hi",
     "one signing account; serialized "
     "input truncated to 10361 bytes, memo "
     "data \"hi\""),
]

# Interpreter-only ring: neighbouring shapes
# spanning both mismatch cells (code 0 with
# model rejection twice, code 1 with model
# rejection, code 0 with model acceptance),
# none reaching a new site, an unvisited
# callx site, 0xaf or a new abort site.
DIFFERENTIALS = [
    ("two-accounts-truncated-20683",
     "twotrunc20683", b"hi",
     "two accounts (first signing); "
     "serialized input truncated to 20683 "
     "bytes; faults before the pc 46 to "
     "pc 0 edge, model rejects"),
    ("third-account-duplicate-marker-116",
     "dupmarkerthird116", b"hi",
     "three accounts (first signing); third "
     "account duplicate marker rewritten "
     "0xff -> 116, model rejects"),
    ("three-accounts-truncated-31020",
     "threetrunc31020", b"hi",
     "three accounts (first signing); "
     "serialized input truncated to 31020 "
     "bytes; faults before the pc 46 to "
     "pc 0 edge, model rejects"),
    ("signer-truncated-9300",
     "trunc9300", b"hi",
     "one signing account; serialized "
     "input truncated to 9300 bytes; faults "
     "before the pc 46 to pc 0 edge, model "
     "accepts"),
]

AGREE_PATTERN = [False, False, True]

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
    "proved is the Lean Memo model verdict "
    "against the checker class code in "
    "BridgeDistance (memoModelCode_eq_zero_"
    "iff: model code 0 exactly model "
    "acceptance; memoModelCode_eq_one_iff: "
    "model code 1 exactly model rejection; "
    "memoModelCode_sound_complete and "
    "memoModelCode_examples; "
    "memoModelCode_unsigned and "
    "memoModelCode_invalid_data: unsigned "
    "accounts and invalid UTF-8 code 1; "
    "memoExecCorresponds_iff: execution "
    "code 0 exactly when the model accepts "
    "holds exactly on code 0 with "
    "acceptance or a nonzero code with "
    "rejection; memoExecCorresponds_not_"
    "iff: it fails exactly on code 0 with "
    "rejection or a nonzero code with "
    "acceptance; serEntry_bridge_distance_"
    "trichotomy_model: BridgeDistance at "
    "entry 282 with the iteration 77 "
    "execution characterization, the model "
    "code readings and the correspondence "
    "characterization as the exactly "
    "stated remainder; memoValidUtf8 and "
    "memoAcceptsOk are transcribed from "
    "validUtf8 and memoAccepts in "
    "proof/Memo.lean, the files compiling "
    "separately with no import, so the "
    "transcription equality is by "
    "identical definition bodies and "
    "kernel-decided values, not a proved "
    "import lemma)",
    "the correspondence does not hold over "
    "the decided set: of the 209 decided "
    "executions 33 code 0 succeeding (24 "
    "model acceptance, 9 model rejection) "
    "and 176 code 1 unique-witness (112 "
    "model acceptance, 64 model "
    "rejection), 0 code 2 residual and 0 "
    "code 3 still running, so execution "
    "code 0 exactly when the model "
    "accepts holds on 88 and fails on "
    "121, in both mismatch directions, "
    "Python-derived from the decided "
    "receipts and re-derived in tests; no "
    "unconditional code-0-iff-accepts "
    "claim over the decided set and no "
    "forall-input claim is made",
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
        receipts_dir, exclude={OWN_RECEIPT,
               "memo-slice-guard-"
               "correspond-2026-12-31.json",
               "memo-slice-guard-"
               "joint-2026-12-31.json",
               "memo-slice-guard-"
               "cause-2026-12-31.json",
               "memo-slice-guard-"
               "residual-2026-12-31.json",
               "memo-slice-guard-"
               "full-iff-2026-12-31.json",
               "memo-slice-guard-"
               "failure-2026-12-31.json",
               "memo-slice-guard-"
               "flip-2026-12-31.json",
               "memo-slice-guard-"
               "parity-2026-12-31.json",
                 "memo-slice-guard-"
                 "threshold-2026-12-31.json",
                 "memo-slice-guard-"
                 "composition-2026-12-31.json",
                 "memo-slice-guard-"
                 "count-equation-2026-12-31.json",
                 "memo-slice-guard-"
                 "code-by-count-2026-12-31.json",
                 "memo-slice-guard-"
                 "fibers-2027-01-01.json",
                 "memo-slice-guard-"
                 "mismatch-2027-01-01.json",
                 "memo-slice-guard-"
                 "joint-image-2027-01-01.json",
                 "memo-slice-guard-"
                 "decision-table-2027-01-01.json",
                 "memo-slice-guard-"
                 "surjectivity-2027-01-01.json",
                 "memo-slice-guard-"
                 "partition-2027-01-01.json",
                 "memo-slice-guard-"
"monotonicity-2027-01-01.json",
                 "memo-slice-guard-"
                 "functional-dependency-"
                 "2027-01-01.json",
                 "memo-slice-guard-"
                 "complement-duality-"
                 "2027-01-01.json",
                 "memo-slice-guard-"
                 "absorption-"
                 "2027-01-01.json",
                 "memo-slice-guard-"
                 "hamming-metric-"
                 "2027-01-01.json",
                 "memo-slice-guard-"
                 "polynomial-"
                 "2027-01-01.json",
                 "memo-slice-guard-"
                 "orbit-klein-"
                 "2027-01-01.json",
                 "memo-slice-guard-"
                 "entropy-dyadic-"
                 "2027-01-01.json",
                 "memo-slice-guard-"
                 "swap-symmetry-"
                 "2027-01-01.json",
                 "memo-slice-guard-"
                 "de-morgan-"
                 "2027-01-01.json",
                 "memo-slice-guard-"
                 "gray-code-"
                 "2027-01-01.json",
                 "memo-slice-guard-"
                 "walsh-"
                 "2027-01-02.json"})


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
    206 prior receipt cases (trace tied to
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
        "mismatch_code0_reject":
            cross.get((0, False), 0),
        "mismatch_nonzero_accept": sum(
            cross.get((code, True), 0)
            for code in (1, 2, 3)),
        "exec_halt_cross_tab": {
            f"{code}:{halt}":
                halt_cross.get((code, halt), 0)
            for code in (0, 1)
            for halt in ("exit", "abort",
                         "fault")},
        "agree_count": sum(
            1 for r in rows if r["agree"]),
        "interpreter_ok_count": sum(
            1 for r in rows
            if r["interpreter_ok"]),
        "interpreter_ok_exec_codes": sorted({
            r["exec_code"] for r in rows
            if r["interpreter_ok"]}),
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
        "slice_guard_classmodel":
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
    model code values and the two mismatch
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
    # Correspondence cells on concrete pc
    # lists: succeeding trace with accepting
    # model (holds), succeeding trace with
    # rejecting model (mismatch), unique-
    # witness trace with accepting model
    # (mismatch), unique-witness trace with
    # rejecting model (holds), stated
    # through the outcome code values.
    cells = [
        ("[282, 803, 7232]", ".fault",
         [True], [0x68, 0x69], 0, 0),
        ("[282, 803, 7232]", ".fault",
         [False], [0x68, 0x69], 0, 1),
        ("[282, 46, 0]", ".halted",
         [True], [0x68, 0x69], 1, 0),
        ("[282, 46, 0]", ".halted",
         [True], [0xC0, 0x80], 1, 1),
    ]
    for pcs, oc, signers, data, ecode, mcode in cells:
        expected = mcode
        if mutant == "correspondence-cell":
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
                ("correspondence-cell-mutant",
                 "correspondence-cell")):
            path = tmp / f"classmodel-{name}.lean"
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
                   "correspondence-cell-mutant")]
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
                  "classmodel.py")
    model_kernel = model_kernel_check()
    kernel = {**kernel,
              "census": census_kernel,
              "slice_guard_classmodel":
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
    cls = rem["slice_guard_classmodel"]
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
        and cls["total_cases"] == 209
        and cls["correspondence_holds"] == 88
        and cls["correspondence_fails"] == 121
    ) else []
    return {
        "kind": "memo-slice-guard-classmodel",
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
            "proved is the Lean Memo model "
            "verdict against the checker class "
            "code in BridgeDistance "
            "(memoModelCode 0 exactly model "
            "acceptance, 1 exactly rejection; "
            "the correspondence predicate "
            "characterized on its matching and "
            "mismatch cells, not asserted; "
            "serEntry_bridge_distance_"
            "trichotomy_model composing it "
            "with the iteration 77 execution "
            "characterization as the exactly "
            "stated remainder), on top of the "
            "iteration 77 checker verdict "
            "against the execution outcome; "
            "over the 209 decided executions "
            "the correspondence holds on 88 "
            "and fails on 121 in both "
            "mismatch directions, "
            "Python-derived, so no "
            "unconditional code-0-iff-accepts "
            "claim is made",
        "exercised": [
            "three new executions kernel "
            "decided across the correspondence "
            "cells (signer-truncated-9100 code "
            "0 model accepts, second-account-"
            "duplicate-marker-117 code 1 model "
            "rejects, signer-truncated-10361 "
            "code 1 model accepts), census "
            "re-decided over 209 executions "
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
    cls = rem["slice_guard_classmodel"]
    cross = cls["cross_tab"]
    lines = [
        "# Memo slice guard condition: "
        "the Memo model verdict against the "
        "checker class code in "
        "BridgeDistance, model code 0 "
        "exactly acceptance and 1 exactly "
        "rejection, the correspondence "
        "characterized and not holding over "
        "the decided executions",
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
        "unchanged from the 206-execution "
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
                    "guard-classmodel receipt.")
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
