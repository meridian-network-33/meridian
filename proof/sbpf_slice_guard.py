"""Slice hypothesis P shrunk further: the trace bound
discharged to guard avoidance, three further Memo
executions kernel decided, census re-decided over 95
executions.

proof/Sbpf.lean attacks what the previous leg left
assumed. That leg composed the first-N exact slice
under "every trace pc lies in [base, base + N) and
inside the text" and the whole-text slice under
"every trace pc is below the slot count". Both bounds
are stronger than agreement needs:

  fpSlice_agreeAt_out_of_text
              out of the text and outside the slice
              slots, whole program and exact slice
              both have no instruction and share the
              syscall table, so they agree: an
              execution may jump clean out of the
              text and fault pcOutOfText identically
              in both programs.
  fpSlice_agreeAt_guard
              the guard pc of a proper slice, inside
              the text, agrees exactly when its
              decode does not read the following
              slot's immediate.
  fpSlice_agreeAt_iff
              the exact agreement set of a first-N
              exact slice: in-slice in-text pcs,
              out-of-text pcs outside the slice
              slots, and possibly the guard pc.
              Every other pc disagrees in
              instruction presence alone, so the
              trace hypothesis cannot shrink past
              this characterization.
  wholeSlice_agreeAt_of_ne /
  wholeSlice_not_agreeAt_guard /
  wholeSlice_agreeAt_iff
              whole-text agreement holds at every pc
              except the guard slot pc fp.slotCount,
              where it fails for every fast program.
  agreeUpTo_iff_trace_mem
              trajectory agreement is exactly
              agreement at every pc of the trace.
  wholeSlice_agreeUpTo_iff_guard_not_mem
              trajectory agreement for the whole-text
              slice is exactly "the guard pc is not
              in the trace": the remaining hypothesis
              is one pc, and it is necessary.
  guard_mem_trace_fault /
  wholeSlice_guard_not_mem_of_class_ne_fault
              a trace reaching the guard pc ends in
              the guard pcOutOfText fault, so a
              non-fault outcome class (running at
              the fuel boundary, or halted) discharges
              guard avoidance with no trace
              hypothesis at all.
  serEntry_fpSlice_outcome_trace_of_trace_mem_or_out
              first-N exact slice composed at the
              shrunk trace hypothesis (in range and
              in text, or out of text and outside
              the slice slots).
  serEntry_wholeSlice_outcome_trace_of_guard_not_mem
              whole-text slice composed at guard
              avoidance alone.
  serEntry_wholeSlice_outcome_trace_of_class_ne_fault
              whole-text slice composed with no
              trace hypothesis for non-faulting
              outcomes.

What remains assumed, plainly: for a proper slice,
that a given execution's trace pcs lie in the exact
agreement set of fpSlice_agreeAt_iff (the composed
statement uses the in-range and out-of-text parts;
the guard-decode part is kernel-decided for the
entrypoint slice guard slot 794, an exit, but not
composed). The decided traces leave [282, 794) at
step 4 (pc 803), so the 512-slot slice covers only
that prefix. For the whole-text slice nothing
remains for non-faulting outcomes, and guard
avoidance -- necessary and sufficient -- for
faulting ones; the decided traces avoid the 7,233
guard pc (pc_max 7,232), recorded per case.
Unvisited does not mean unreachable: opcode 0xaf at
2985 / 2992 and 65 of 67 abort sites stay unvisited
under every swept shape. Whole-program equivalence
is not proved. Agreement with Agave is not claimed.

Differential search for this leg swept, against the
92-execution visited/edge union: sampled codepoints
across the planes and newer Unicode blocks, escape /
control / grapheme-combination memo strings, memo
lengths and patterns, invalid-UTF-8 positions and a
lead/second/third-byte matrix over every lead byte
0xC0-0xFF, signer keys at base58 boundaries and
prefix/suffix patterns, account counts, duplicate
keys, signer positions, account field shapes and
data-length alignment, truncations and extensions
of four base serializations, u64 field values at
structural offsets, exhaustive byte values at the
marker/flag/pad and duplicate-marker offsets, and
single-byte mutations at structural offsets of
duplicate, signer-with-data, three-account and
zero-account serializations. No swept shape reached
a new site, the unvisited 0xaf opcode sites 2985 /
2992, or a new abort site; unvisited does not mean
unreachable. What the search found is decided here,
each case flipping a distinct one-sided conditional
jump to both-successors with no new site:

  zero-accounts-legacy-computing-codepoint
              memo is U+1FB00 (f0 9f ac 80), logged
              escaped as \\u{1fb00}: 21,021 steps,
              flipping the one-sided jump at 4261
              (taken successor 4297), model agrees.
  zero-accounts-surrogate-lead-invalid-continuation
              memo data is ed 00 61 62: a surrogate
              lead byte whose second byte is not a
              continuation, invalid UTF-8 from byte
              0, 1,014 steps, flipping the one-sided
              jump at 3318 (taken successor 3284),
              model agrees.
  zero-accounts-four-byte-lead-invalid-third
              memo data is f0 90 61 62: a four-byte
              lead with a valid second byte and a
              non-continuation third byte, invalid
              UTF-8 from byte 0, 1,021 steps,
              flipping the one-sided jump at 3372
              (taken successor 3405), model agrees.

Census over 95 executions (92 prior + 3 new):
3,358 of 7,024 instruction starts visited (47.8%,
unchanged -- no new site), conditional jumps
both-successors 157 (from 154), taken only 43
(unchanged), fallthrough only 97 (from 100),
unvisited 332; ja taken observed 85, unvisited
172; distinct edges 3,590, jump edges 539. Census
count list and visited bitmap kernel-decided again
over the new literals, same three census mutants
plus per-case packed/r0 mutants, chunk-boundary
overlay mutants for the multi-chunk case, and the
slice-agreement segment and guard-pc opcode mutants
rejected. Earlier census receipts are snapshots
over their 65 / 71 / 74 / 77 / 80 / 83 / 86 / 89 /
92 executions and are not retroactively changed:
this receipt is named in their later-receipt
exclusions, and this leg's prior set is every bridge
receipt except its own, each trace tied to its
decided chunks before counting. The union is Python
set arithmetic, re-derived in tests, not one Lean
theorem over 95 traces.
"""
import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import chain  # noqa: E402
import memo_bridge as mb  # noqa: E402
import proofseat  # noqa: E402
import sbpf  # noqa: E402
import sbpf_entrypoint_slice as es  # noqa: E402
import sbpf_signed as ss  # noqa: E402
import sbpf_signer_matrix as sm  # noqa: E402
import sbpf_site_census as sc  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_slice_p as sp  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = "memo-slice-guard-2026-12-28.json"

NEW_THEOREMS = [
    "fpSliceSlots_length",
    "fpSliceSlots_get",
    "progOfSlice_insnAt_none",
    "fpSlice_agreeAt_out_of_text",
    "fpSlice_agreeAt_guard",
    "fpSlice_agreeAt_iff",
    "wholeSlice_agreeAt_of_ne",
    "wholeSlice_not_agreeAt_guard",
    "wholeSlice_agreeAt_iff",
    "agreeUpTo_iff_trace_mem",
    "wholeSlice_agreeUpTo_iff_guard_not_mem",
    "guard_mem_trace_fault",
    "wholeSlice_guard_not_mem_of_class_ne_fault",
    "serEntry_fpSlice_outcome_trace_of_trace_mem_or_out",
    "serEntry_wholeSlice_outcome_trace_of_guard_not_mem",
    "serEntry_wholeSlice_outcome_trace_of_class_ne_fault",
]

AXIOM_THEOREMS = [*sp.AXIOM_THEOREMS, *NEW_THEOREMS]

# The exact entrypoint slice decided against the paged
# whole text: first 512 slots from the entry pc, plus
# the guard slot completing an lddw at pc 793.
SLICE_BASE = 282
SLICE_N = 512
SLICE_SEGMENTS = 4

# (label, shape, data, account description). Shape
# "zero" is a well-formed zero-account serialization
# of the memo data.
CASES = [
    ("zero-accounts-legacy-computing-codepoint",
     "zero", "\U0001fb00".encode(),
     "zero accounts; memo data is f0 9f ac 80, "
     "U+1FB00 BLOCK SEXTANT-1"),
    ("zero-accounts-surrogate-lead-"
     "invalid-continuation",
     "zero", bytes([0xED, 0x00]) + b"ab",
     "zero accounts; memo data is ed 00 61 62, a "
     "surrogate lead byte with a non-continuation "
     "second byte"),
    ("zero-accounts-four-byte-lead-invalid-third",
     "zero", bytes([0xF0, 0x90]) + b"ab",
     "zero accounts; memo data is f0 90 61 62, a "
     "four-byte lead with a valid second byte and a "
     "non-continuation third byte"),
]

# Interpreter-only ring: the neighbouring legacy
# computing codepoint (U+1FB01 flips the same jump
# at 4261), the codepoint before the block (U+1FAFF
# flips nothing), and neighbouring invalid-UTF-8
# shapes (ed 7f flips the same jump at 3318, ee 00
# flips 3393, f1 80 flips the same jump at 3372,
# f4 00 flips 3332).
DIFFERENTIALS = [
    ("zero-accounts-legacy-computing-next",
     "zero", "\U0001fb01".encode(),
     "zero accounts; memo data is U+1FB01"),
    ("zero-accounts-before-legacy-computing",
     "zero", "\U0001faff".encode(),
     "zero accounts; memo data is U+1FAFF"),
    ("zero-accounts-surrogate-lead-7f",
     "zero", bytes([0xED, 0x7F]) + b"ab",
     "zero accounts; memo data is ed 7f 61 62"),
    ("zero-accounts-private-use-lead-"
     "invalid-continuation",
     "zero", bytes([0xEE, 0x00]) + b"ab",
     "zero accounts; memo data is ee 00 61 62"),
    ("zero-accounts-four-byte-lead-f1-invalid-third",
     "zero", bytes([0xF1, 0x80]) + b"ab",
     "zero accounts; memo data is f1 80 61 62"),
    ("zero-accounts-four-byte-lead-f4-"
     "invalid-continuation",
     "zero", bytes([0xF4, 0x00]) + b"ab",
     "zero accounts; memo data is f4 00 61 62"),
]

AGREE_PATTERN = [True, True, True]

LIMITS = [
    "proved is the Lean shrink of the remaining "
    "slice trace bound (fpSlice_agreeAt_out_of_text "
    "and fpSlice_agreeAt_guard completing "
    "fpSlice_agreeAt_iff, the exact agreement set of "
    "a first-N exact slice; wholeSlice_agreeAt_iff "
    "characterizing whole-text agreement as every "
    "pc except the guard slot pc, where "
    "wholeSlice_not_agreeAt_guard shows agreement "
    "fails for every fast program; "
    "agreeUpTo_iff_trace_mem and "
    "wholeSlice_agreeUpTo_iff_guard_not_mem making "
    "guard avoidance the exact remaining hypothesis "
    "for the whole-text slice; "
    "guard_mem_trace_fault and "
    "wholeSlice_guard_not_mem_of_class_ne_fault "
    "discharging it for non-fault outcomes; and the "
    "composed serEntry_fpSlice trace_mem_or_out, "
    "serEntry_wholeSlice guard_not_mem and "
    "serEntry_wholeSlice class_ne_fault statements) "
    "plus kernel-decided facts: ProgAgreeAt over "
    "the exact 512-slot entrypoint slice bytes and "
    "its guard pc 794 against the paged whole text, "
    "the siteCensus count list over the packed "
    "whole text, visited bitmap and jump-edge list "
    "of the ninety-five decided executions, "
    "sitesBitmap of the visited list equalling that "
    "bitmap, and three further complete executions; "
    "whole-program model-to-ELF equivalence for the "
    "Memo acceptance rule is not proved -- "
    "ninety-five kernel-decided inputs agreeing "
    "exactly as recorded does not prove it for any "
    "other input",
    "what remains assumed is stated exactly: for a "
    "proper first-N slice, every pc of the "
    "whole-program trace at the stated fuel lies "
    "in the fpSlice_agreeAt_iff agreement set; the "
    "composed statement uses the in-range in-text "
    "and out-of-text outside-the-slots parts, and "
    "the guard-decode part (guard pc base + N "
    "inside the text with a decode that does not "
    "read the following slot) is proved as "
    "fpSlice_agreeAt_guard and kernel-decided for "
    "the entrypoint guard slot 794 (an exit) but "
    "not composed into the serialized-entry "
    "statement. No theorem here shows any input's "
    "trace stays in a proper slice: the three "
    "decided traces leave the 512-slot entrypoint "
    "slice [282, 794) at step 4 (pc 803), so that "
    "slice covers only the prefix. For the "
    "whole-text slice, guard avoidance (the 7233 "
    "guard pc not in the trace) is necessary and "
    "sufficient for trajectory agreement, and it "
    "is discharged outright when the outcome class "
    "is not fault; a faulting execution whose "
    "trace reaches the guard pc is not covered by "
    "the whole-text statement, and running at a "
    "fuel boundary means fuel exhausted, not "
    "success",
    "the slice-agreement kernel decides cross-check "
    "the Python slicing/paging encoding of the "
    "exact 512-slot entrypoint slice literal "
    "against the paged whole-text literal (four "
    "128-pc segments plus the guard pc 794, "
    "opcode-flipped mutants rejected); "
    "fpSlice_agreeAt, fpSlice_agreeAt_guard and "
    "fpSlice_agreeAt_iff themselves are proved for "
    "the fp-derived slice for every fast program "
    "and need no decide, and no statement here "
    "shows the slice literal is the ELF's bytes by "
    "a Lean theorem -- that encoding is "
    "Python-side, re-derived from the pinned "
    "fixture in tests",
    "visited means visited by these ninety-five "
    "executions and unvisited does not mean "
    "unreachable: no swept shape (sampled "
    "codepoints and newer Unicode blocks, escape / "
    "control / grapheme-combination strings, memo "
    "lengths and patterns, invalid-UTF-8 positions "
    "and the lead/second/third-byte matrix, signer "
    "keys at base58 boundaries, account counts, "
    "duplicate keys, signer positions, account "
    "field shapes, truncations and extensions, "
    "u64 field values, exhaustive marker/flag/pad "
    "and duplicate-marker byte values, single-byte "
    "mutations at structural offsets of four base "
    "serializations) reached a new site, the "
    "unvisited 0xaf opcode sites 2985 / 2992 or a "
    "new abort site, and other account shapes, "
    "keys, memo contents and serializations may "
    "reach further sites, branch outcomes and "
    "syscall sites",
    "only two of the ELF's 67 abort call sites "
    "(1832 panic handler, 1834 allocation failure) "
    "and all five sol_log_ sites are visited by "
    "the ninety-five executions; the remaining "
    "abort sites are unvisited, not proved "
    "unreachable, and no theorem here states that "
    "every reachable abort or log site behaves as "
    "modelled; the three decided cases halt at the "
    "exit pc 322 (one logging the escaped legacy "
    "computing codepoint, two logging invalid "
    "UTF-8 from byte 0) and reach no abort site",
    "the two invalid-UTF-8 cases are well-formed "
    "serializations whose memo data is not valid "
    "UTF-8 (ed 00 61 62 and f0 90 61 62); the "
    "acceptance model rejects both and the ELF "
    "logs invalid UTF-8 from byte 0, recorded per "
    "case (agree true), and the legacy computing "
    "codepoint case is a well-formed serialization "
    "of valid UTF-8 that the model accepts and the "
    "ELF logs escaped; no theorem here states "
    "UTF-8 validation, escape formatting or "
    "codepoint classification in general",
    "the visited and edge unions are Python set "
    "arithmetic over the traces in the checked-in "
    "bridge receipts plus the three new cases, "
    "re-derived in tests, not one Lean theorem "
    "over ninety-five traces; each prior trace is "
    "tied to its kernel-decided chunks before "
    "counting (trace sha256 re-derives, chunk "
    "steps cover the trace, every packed trace "
    "segment re-derives from its trace segment, "
    "and packTrace is proved injective at base "
    "8192 above every pc), and the new cases' "
    "traces are decided chunk by chunk in this "
    "leg, but the union step itself is exercised, "
    "not kernel-decided; the earlier census "
    "receipts remain snapshots over their "
    "sixty-five, seventy-one, seventy-four, "
    "seventy-seven, eighty, eighty-three, "
    "eighty-six, eighty-nine and ninety-two "
    "executions and are not retroactively changed "
    "by this leg (this receipt is named in their "
    "later-receipt exclusions)",
    "the census decide is over literals: the "
    "packed whole text (Python-packed from the "
    "pinned fixture, hash-pinned, pages and "
    "packing re-derived in tests), the visited "
    "bitmap (kernel-decided to be sitesBitmap of "
    "the visited list, so its set bits are exactly "
    "that list by testBit_sitesBitmap) and the "
    "observed jump-edge list (539 distinct edges "
    "out of jump sites, of 3,590 distinct edges "
    "overall; the classification theorems tie an "
    "observed edge to trace adjacency when the "
    "edge list is a trace's traceEdges, but "
    "constructing the union edge list from "
    "ninety-five traces is Python-side)",
    "branch outcome classes are over the observed "
    "edges of these executions: both means both "
    "successors were observed at least once across "
    "the ninety-five traces, takenOnly / fallOnly "
    "mean only that successor was observed, "
    "noSuccessor would mean a visited jump site no "
    "trace continued from (none occurs); the "
    "movement from the ninety-two-execution census "
    "(both 154, taken only 43, fallthrough only "
    "100, unvisited 332) to ninety-five (both 157, "
    "taken only 43, fallthrough only 97, unvisited "
    "332) is Python-derived from the two unions "
    "and re-derived in tests -- each new case "
    "flips exactly one fallthrough-only jump (4261, "
    "3318 and 3372, via their taken successors "
    "4297, 3284 and 3405) to both-successors and "
    "visits no new site, so the visited count is "
    "unchanged; the restriction theorems state the "
    "direction such movement can take in general, "
    "not these concrete counts",
    "the three new executions each pin one shape: "
    "the U+1FB00 legacy computing memo, the "
    "ed 00 surrogate-lead invalid-continuation "
    "memo and the f0 90 four-byte-lead "
    "invalid-third memo; neighbouring shapes "
    "(U+1FB01, U+1FAFF, ed 7f, ee 00, f1 80, "
    "f4 00) are interpreter-exercised only, and "
    "no theorem here states escape formatting, "
    "codepoint classification or UTF-8 validation "
    "behaviour in general",
    "the opcode-level census is Python-derived "
    "from the decoded starts and re-derived in "
    "tests; the kernel-decided census is at "
    "instruction-kind level, not opcode level, "
    "and opcode 0xaf (sites 2985 / 2992) remains "
    "the one unvisited opcode",
    "each execution chunk, the census decide, the "
    "bitmap decide, the slice-agreement segments "
    "and guard decide and the mutants run in "
    "their own Lean process in a bounded pool (two "
    "workers by default; the worker count this "
    "build used is recorded in kernel_check, and "
    "a one-worker build under the memory ceiling "
    "decides the same fragments) against a "
    "content-hash-keyed olean cache (a changed "
    "Sbpf.lean hash is never reused; no "
    "incremental chunk caching); the census decide "
    "runs as eight segment decides in one process "
    "joined by siteCensus_segments (the whole-list "
    "decide peaks above the memory ceiling and is "
    "OOM-killed); a fragment process killed "
    "silently (nonzero exit, no output -- an OOM "
    "kill, never a decide verdict, which always "
    "prints) is retried up to three attempts with "
    "the count recorded per chunk, boundary and "
    "mutant in the receipt; recorded seconds are "
    "wall time on the build machine, not a bound",
    "the serialized inputs are the bridge "
    "fixture, not validator transactions; "
    "LiteSVM/Agave agreement for these shapes is "
    "not re-run here, and how a real "
    "transaction's account metas merge into this "
    "serialization is outside the decided facts",
    "agreement with Agave is not claimed; "
    "compute-unit and heap limits, CPI and every "
    "input not run are unchecked",
]


def _run_shape(loaded, program_key, shape, data,
               chunked=False):
    if shape == "zero":
        return ss._run_case(loaded, program_key,
                            (), (), data,
                            chunked=chunked,
                            accounts=[])
    if shape.startswith("signer-datalen"):
        import struct as _struct

        import validator as _validator
        value = int(shape[len("signer-datalen"):])
        acct = {"key": bytes([7]) * 32,
                "owner": bytes(32),
                "lamports": 1000000, "data": b"",
                "is_signer": True,
                "is_writable": True,
                "executable": False, "rent_epoch": 0}
        buf = bytearray(_validator.serialize_input(
            program_key, [acct], data))
        # Account-data-length field: count (8) +
        # marker/flags (8) + key (32) + owner (32) +
        # lamports (8) = offset 88.
        buf[88:96] = _struct.pack("<Q", value)
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=[acct],
            buf_override=bytes(buf))
    if shape.startswith("compact"):
        # compact<count>-<datalen>
        count_s, datalen_s = shape[len("compact"):].split("-")
        return ss._run_case(
            loaded, program_key, (), (), data,
            chunked=chunked,
            buf_override=es.compact_buf(
                program_key, int(count_s),
                int(datalen_s)))
    raise ValueError(f"unknown shape {shape!r}")


def slice_guard_cases(elf):
    loaded = wt.whole_text(elf)["_loaded"]
    program_key = chain.b58decode(mb.MEMO_PROGRAM_ID)
    cases = []
    for label, shape, data, account in CASES:
        row = _run_shape(loaded, program_key, shape,
                         data, chunked=True)
        cases.append({"label": label,
                      "account": account,
                      "shape": shape, **row})
    return cases


def prior_cases(receipts_dir=sc.RECEIPTS):
    """Every previously kernel-decided case: all bridge
    receipts except this leg's own, each trace tied to
    its decided chunks."""
    return sc.prior_cases(receipts_dir,
                          exclude={OWN_RECEIPT,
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
                 "memo-slice-guard-span-condition-2026-12-29.json",
                 "memo-slice-guard-fuel-2026-12-29.json",
                 "memo-slice-guard-widen-2026-12-29.json",
                  "memo-slice-guard-extremal-2026-12-29.json",
                  "memo-slice-guard-minimal-2026-12-29.json",
                  "memo-slice-guard-hull-2026-12-30.json",
                  "memo-slice-guard-compute-2026-12-30.json",
                  "memo-slice-guard-compose-2026-12-30.json",
                  "memo-slice-guard-entry-2026-12-30.json",
                  "memo-slice-guard-witness-2026-12-30.json",
                  "memo-slice-guard-classify-2026-12-30.json",
                  "memo-slice-guard-edge-2026-12-30.json",
                  "memo-slice-guard-failing-edge-2026-12-30.json",
                  "memo-slice-guard-witness-"
                  "unique-2026-12-30.json",
                  "memo-slice-guard-witness-"
                  "residual-2026-12-30.json",
                  "memo-slice-guard-"
                  "succeeding-2026-12-30.json",
                  "memo-slice-guard-"
                  "classcode-2026-12-30.json",
                  "memo-slice-guard-"
                  "classdecide-2026-12-30.json",
                  "memo-slice-guard-"
                  "classcheck-2026-12-31.json",
                  "memo-slice-guard-"
                  "classexec-2026-12-31.json",
                  "memo-slice-guard-"
                  "classmodel-2026-12-31.json",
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
        "distinct_edges": before["distinct_edges"],
        "jump_edge_count": before["jump_edge_count"],
        "conditional_jump_outcomes":
            before["conditional_jump_outcomes"],
        "ja_outcomes": before["ja_outcomes"],
        "counts": before["counts"],
    }
    return data


def differentials(elf, census):
    loaded = wt.whole_text(elf)["_loaded"]
    program_key = chain.b58decode(mb.MEMO_PROGRAM_ID)
    visited = set(census["visited_sites"])
    rows = []
    for label, shape, data, shape_desc in DIFFERENTIALS:
        row = _run_shape(loaded, program_key, shape,
                         data)
        interp = row.pop("interpreter")
        row.pop("_buf")
        rows.append({
            "label": label,
            "shape": shape_desc,
            **row,
            "interpreter": {
                k: interp[k] for k in (
                    "ok", "error_kind", "halt", "fault",
                    "r0", "logs", "syscalls", "steps",
                    "trace_sha256", "trace_distinct_pcs",
                    "final_pc")},
            "new_sites_vs_decided_census": sorted(
                set(interp["trace"]) - visited),
        })
    return rows


def slice_slots(elf):
    """The exact entrypoint slice bytes: slots
    [SLICE_BASE, SLICE_BASE + SLICE_N] inclusive, the
    last being the lddw guard slot."""
    loaded = sbpf.load_program(elf)
    text = loaded["text"]
    slots = [text[i * 8:i * 8 + 8]
             for i in range(len(text) // 8)]
    return slots[SLICE_BASE:SLICE_BASE + SLICE_N + 1]


def trace_bounds(cases, whole):
    """Per-case remaining-hypothesis facts: whether the
    decided trace avoids the whole-text guard pc
    (the slot count), whether it stays below the
    slot count, and how long its prefix stays in
    the 512-slot entrypoint slice."""
    rows = []
    for case in cases:
        trace = case["interpreter"]["trace"]
        prefix = 0
        exit_pc = None
        for pc in trace:
            if SLICE_BASE <= pc < SLICE_BASE + SLICE_N:
                prefix += 1
            else:
                exit_pc = pc
                break
        rows.append({
            "label": case["label"],
            "steps": len(trace),
            "pc_max": max(trace),
            "slot_count": whole["slots"],
            "whole_slice_trace_bound_holds":
                max(trace) < whole["slots"],
            "guard_pc": whole["slots"],
            "guard_not_in_trace":
                whole["slots"] not in trace,
            "entry_slice_base": SLICE_BASE,
            "entry_slice_n": SLICE_N,
            "entry_slice_prefix_steps": prefix,
            "entry_slice_exit_pc": exit_pc,
        })
    return rows


def render_slice_agreement_fragment(elf, whole,
                                    segment,
                                    tamper=False,
                                    guard=False):
    """Lean fragment kernel-deciding ProgAgreeAt
    between the whole program over the paged text
    literal and progOfSlice over the exact slice slot
    literal, for one 128-pc segment of the 512-slot
    entrypoint slice, or (guard=True) for the guard
    pc 794 alone, where agreement is the
    fpSlice_agreeAt_guard decode-equality case (the
    guard slot is an exit). tamper flips the opcode
    byte of the segment's first slot (the guard slot
    when guard=True); agreement must fail there and
    the decide must be rejected. This cross-checks
    the Python slicing/paging encoding;
    fpSlice_agreeAt / fpSlice_agreeAt_guard prove
    agreement for the fp-derived slice without a
    decide."""
    loaded = whole["_loaded"]
    slots = [list(s) for s in slice_slots(elf)]
    seg_len = SLICE_N // SLICE_SEGMENTS
    if tamper:
        i = SLICE_N if guard else segment * seg_len
        slots[i][0] = (slots[i][0] + 1) % 256
    lines = [
        "-- Generated by proof/sbpf_slice_guard.py",
        "-- from the",
        "-- pinned Memo ELF; do not edit by hand.",
        "import Sbpf",
        "",
        "namespace MeridianSbpf",
        "",
    ]
    lines += ss._page_list_literal("sliceGuardTextPages",
                                   loaded["text"])
    lines += ["", "def sliceGuardSyscalls : "
              "List (Nat × Syscall) := ["]  # noqa: RUF001
    for pc, name in whole["syscalls"].items():
        lines.append(
            f"  ({pc}, {sbpf_slice.lean_syscall(name)}),")
    lines += [
        "]",
        "",
        "def sliceGuardFProg : FProg where",
        "  textPages := sliceGuardTextPages",
        f"  slotsPerPage := {ss.PAGE_SIZE // 8}",
        f"  slotCount := {whole['slots']}",
        "  syscalls := sliceGuardSyscalls",
        f"  textOffset := {whole['text_offset']}",
        f"  imageLen := {whole['image_len']}",
        f"  textLen := {whole['text_len']}",
        "",
        "def sliceGuardSlots : List (List Nat) := [",
    ]
    for slot in slots:
        lines.append(f"  {slot},")
    lines += [
        "]",
        "",
        "def sliceGuardProg : Prog :=",
        f"  progOfSlice {SLICE_BASE} sliceGuardSlots "
        "sliceGuardSyscalls",
        f"    {whole['text_offset']} "
        f"{whole['image_len']} {whole['text_len']}",
    ]
    if guard:
        example = [
            "set_option maxRecDepth 100000 in",
            "example : decide (ProgAgreeAt "
            "(absProg sliceGuardFProg) sliceGuardProg "
            f"{SLICE_BASE + SLICE_N}) = true",
            "    := by decide +kernel",
        ]
    else:
        example = [
            "set_option maxRecDepth 100000 in",
            f"example : ((List.range {seg_len}).map "
            f"fun i => {SLICE_BASE + segment * seg_len} + i)"
            ".all (fun pc => decide (ProgAgreeAt "
            "(absProg sliceGuardFProg) sliceGuardProg "
            "pc)) = true",
            "    := by decide +kernel",
        ]
    lines += ["", *example, "", "end MeridianSbpf", ""]
    return "\n".join(lines)


def slice_agreement_kernel_check(elf, whole):
    """Kernel-decide the four 128-pc agreement segments
    and the guard pc, plus the opcode-flipped
    segment and guard mutants, each in its own
    Lean process in the bounded pool of two against
    the content-hash olean cache (no incremental chunk
    caching)."""
    lean = proofseat.find_lean()
    if not lean:
        return {"checked": False, "ok": None,
                "reason": "no Lean toolchain found"}
    jobs_spec = [
        (f"slice-agree-seg{seg}",
         render_slice_agreement_fragment(elf, whole, seg),
         False)
        for seg in range(SLICE_SEGMENTS)
    ] + [
        ("slice-agree-guard",
         render_slice_agreement_fragment(
             elf, whole, 0, guard=True),
         False),
        ("slice-agree-mutant",
         render_slice_agreement_fragment(
             elf, whole, 0, tamper=True),
         True),
        ("slice-agree-guard-mutant",
         render_slice_agreement_fragment(
             elf, whole, 0, tamper=True, guard=True),
         True),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        olean_dir, cache = ss.ensure_sbpf_olean(lean,
                                                tmp)
        if olean_dir is None:
            return {"checked": True, "ok": False,
                    "stage": "Sbpf.lean olean build",
                    "stderr_tail": cache["stderr_tail"],
                    "olean_cache": cache}
        env = {**os.environ,
               "LEAN_PATH": str(olean_dir)}

        def make_job(name, text, mutant):
            def run_job():
                path = tmp / f"{name}.lean"
                path.write_text(text)
                start = time.monotonic()
                run, attempts = ss.run_lean_retry(
                    lean, path, env, tmp)
                seconds = round(
                    time.monotonic() - start, 1)
                output = (run.stdout + run.stderr).strip()
                if mutant:
                    return {
                        "name": name,
                        "attempts": attempts,
                        "seconds": seconds,
                        "rejected":
                            run.returncode != 0
                            and bool(output),
                        "output_tail": output[-500:],
                    }
                return {
                    "name": name,
                    "attempts": attempts,
                    "seconds": seconds,
                    "ok": run.returncode == 0,
                    "output_tail": output[-500:],
                }
            return run_job

        results = ss.run_kernel_pool([
            make_job(name, text, mutant)
            for name, text, mutant in jobs_spec])
    rows = [r for r in results
            if "mutant" not in r["name"]]
    mutants = [r for r in results
               if "mutant" in r["name"]]
    return {"checked": True,
            "ok": all(r["ok"] for r in rows) and all(
                m["rejected"] for m in mutants),
            "workers": ss.KERNEL_WORKERS,
            "olean_cache": cache,
            "decides": rows,
            "mutants": mutants}


def _proved(cases, data, kernel, bounds):
    c = data
    cond = c["conditional_jump_outcomes"]
    ja = c["ja_outcomes"]
    call = c["call_rows"]
    before = c["prior_census"]
    bcond = before["conditional_jump_outcomes"]
    proved = [
        "fpSlice_agreeAt_out_of_text: at a pc at or "
        "past the slot count that is also outside the "
        "slice slots, the whole program and the exact "
        "slice both have no instruction and share the "
        "syscall table, so they agree -- out-of-text "
        "excursions faulting pcOutOfText identically "
        "in both programs need no hypothesis "
        "(semantics model)",
        "fpSlice_agreeAt_guard: the guard pc of a "
        "proper slice, inside the text, agrees when "
        "its decode with an empty following slot "
        "equals its decode with the real following "
        "slot (semantics model)",
        "fpSlice_agreeAt_iff: the exact agreement set "
        "of a first-N exact slice -- in-slice in-text "
        "pcs with a guard slot after them, "
        "out-of-text pcs outside the slice slots, or "
        "the guard pc inside the text with a decode "
        "that does not read the following slot; "
        "every other pc disagrees in instruction "
        "presence alone, so the trace hypothesis "
        "cannot shrink past this characterization "
        "(semantics model)",
        "wholeSlice_agreeAt_of_ne and "
        "wholeSlice_not_agreeAt_guard and "
        "wholeSlice_agreeAt_iff: whole-text agreement "
        "holds at every pc except the guard slot pc "
        "fp.slotCount, where it fails for every fast "
        "program whatever the guard slot bytes are "
        "(semantics model)",
        "agreeUpTo_iff_trace_mem: trajectory "
        "agreement within fuel n is exactly "
        "agreement at every pc of the fuel-n trace "
        "(semantics model)",
        "wholeSlice_agreeUpTo_iff_guard_not_mem: "
        "trajectory agreement for the whole-text "
        "slice is exactly the guard pc not occurring "
        "in the trace -- the remaining hypothesis is "
        "one pc, and it is necessary (semantics "
        "model)",
        "guard_mem_trace_fault and "
        "wholeSlice_guard_not_mem_of_class_ne_fault: "
        "a trace reaching the guard pc ends in the "
        "guard pcOutOfText fault, so a non-fault "
        "outcome class discharges guard avoidance "
        "with no trace hypothesis (semantics model)",
        "serEntry_fpSlice_outcome_trace_of_trace_"
        "mem_or_out: the first-N exact slice "
        "composed at the shrunk trace hypothesis "
        "(every trace pc in [base, base + N) inside "
        "the text, or out of the text and outside "
        "the slice slots), giving one outcome class, "
        "identical pc traces and identical sol_log_ "
        "sequences across fast, slice and "
        "whole-program executions (semantics model)",
        "serEntry_wholeSlice_outcome_trace_of_guard_"
        "not_mem: the whole-text exact slice composed "
        "at guard avoidance alone, pcs past the "
        "guard slot included (semantics model)",
        "serEntry_wholeSlice_outcome_trace_of_class_"
        "ne_fault: the whole-text exact slice "
        "composed with no trace hypothesis at all "
        "for a well-formed serialized entry whose "
        "whole-program outcome at fuel n is not a "
        "fault (semantics model)",
        "kernel decide (four 128-pc segments plus "
        "the guard pc): ProgAgreeAt between the "
        "whole program over the paged text literal "
        "and progOfSlice over the exact 512-slot "
        "entrypoint slice literal (slots 282..793 "
        "plus guard slot 794, the pinned ELF's "
        "syscall table) at every pc in [282, 794] "
        "including the guard pc 794, whose slot is "
        "an exit so the fpSlice_agreeAt_guard "
        "decode-equality case applies, "
        "cross-checking the Python slicing/paging "
        "encoding of those bytes; the opcode-flipped "
        "segment and guard mutants are rejected "
        "(these bytes, this slice)",
        f"kernel decide (eight segment decides in "
        "one process, joined by "
        "siteCensus_segments): siteCensus of the "
        "packed "
        f"whole text ({c['slots']} slots) under the "
        f"visited bitmap and the "
        f"{c['jump_edge_count']} observed jump "
        f"edges of the {c['total_cases']} "
        f"kernel-decided executions equals "
        f"{c['counts']}: {c['visited_count']} of "
        f"{c['instruction_starts']} instruction "
        f"starts visited "
        f"({sc._pct(c['visited_count'], c['instruction_starts'])}), "
        f"conditional jumps "
        f"{c['conditional_jump_total']} with both "
        f"successors observed {cond['both']}, taken "
        f"only {cond['takenOnly']}, fallthrough "
        f"only {cond['fallOnly']}, no successor "
        f"{cond['noSuccessor']}, unvisited "
        f"{cond['unvisited']}; ja {c['ja_total']} "
        f"with taken observed "
        f"{ja['takenOnly'] + ja['both']} and "
        f"unvisited {ja['unvisited']}; internal "
        f"call sites visited "
        f"{call['internal_call_visited']} of "
        f"{call['internal_call_total']}, syscall "
        f"sites visited {call['syscall_visited']} "
        f"of {call['syscall_total']} (abort "
        f"{call['abort_visited']} of "
        f"{call['abort_total']}, sol_log_ "
        f"{call['sol_log_visited']} of "
        f"{call['sol_log_total']}) (these "
        "executions, this bitmap and edge list)",
        "kernel decide: sitesBitmap of the "
        f"{c['visited_count']}-site visited list "
        "equals the bitmap literal the census "
        "decide uses, so by testBit_sitesBitmap "
        "its set bits are exactly the visited "
        "sites (this list)",
    ]
    contributions = {
        row["label"]: row
        for row in c["new_case_contributions"]}
    for case in cases:
        interp = case["interpreter"]
        row = contributions[case["label"]]
        if interp["fault"] is not None:
            ending = (
                f"faulting {interp['fault']} "
                f"(faultTag 1) at pc "
                f"{interp['final_pc']} with logs "
                f"{interp['logs']}")
        else:
            ending = (
                f"halting with r0 {interp['r0']} at "
                f"pc {interp['final_pc']} with logs "
                f"{interp['logs']}")
        proved.append(
            f"kernel decide over the {case['label']} "
            f"execution in {len(case['chunks'])} "
            f"chunk(s) of at most "
            f"{case['chunk_steps']:,} steps: "
            "runFastTraceFuel of the paged whole "
            f"text on the paged serialized input "
            f"({case['account']}) ends each chunk in "
            "exactly the interpreter checkpoint "
            "state (registers, pc, call stack, write "
            "overlay, logs, return data) with the "
            "exact interpreter pc-trace segment, "
            f"{ending}; {interp['steps']:,} "
            f"steps, {interp['trace_distinct_pcs']} "
            "distinct pcs, of which "
            f"{len(row['new_sites_vs_prior_and_earlier_new'])} "
            "were visited by none of the prior "
            "decided executions "
            f"{row['new_sites_vs_prior_and_earlier_new']}, "
            f"syscalls {interp['syscalls']}, model "
            f"agrees {case['agree']} (this input, "
            "this execution)")
        boundaries = [
            b for b in kernel.get("overlay", {})
            .get("boundaries", [])
            if b["case"] == case["label"]]
        if boundaries:
            proved.append(
                f"kernel decide at each of the "
                f"{len(boundaries)} chunk boundaries "
                f"of {case['label']}: fOverlayEqBool "
                "of the history-form end overlay "
                "against the compacted checkpoint "
                "overlay is true (history "
                f"{min(b['history_entries'] for b in boundaries)}"
                "-"
                f"{max(b['history_entries'] for b in boundaries)} "
                "entries compacting to "
                f"{min(b['compact_entries'] for b in boundaries)}"
                "-"
                f"{max(b['compact_entries'] for b in boundaries)} "
                "coalesced runs), so continuing from "
                "the compacted form has the same "
                "abstracted outcome and concatenated "
                "trace as the unsegmented run (these "
                "boundaries, this execution)")
    for row in bounds:
        proved.append(
            f"guard avoidance for {row['label']}: "
            f"guard pc {row['guard_pc']} not in trace "
            f"is {row['guard_not_in_trace']} (pc_max "
            f"{row['pc_max']}), so the whole-text "
            "slice hypothesis holds for this decided "
            "trace and, the outcome being non-fault, "
            "is discharged by outcome class alone; "
            "its prefix inside the "
            f"512-slot entrypoint slice is "
            f"{row['entry_slice_prefix_steps']} steps, "
            f"leaving at pc {row['entry_slice_exit_pc']} "
            "(this trace, Python-derived from the "
            "decided trace and re-derived in tests)")
    proved.append(
        f"the visited union is unchanged at "
        f"{c['visited_count']} sites from the "
        f"{before['total_cases']} prior decided "
        f"executions ({before['total_steps']:,} "
        f"steps, conditional both-successors "
        f"{bcond['both']}, taken only "
        f"{bcond['takenOnly']}, fallthrough only "
        f"{bcond['fallOnly']}, unvisited "
        f"{bcond['unvisited']}) to "
        f"{c['total_cases']} ({c['total_steps']:,} "
        "steps) with the three new executions, "
        "each flipping one one-sided conditional "
        "jump to both-successors and visiting no "
        "new site; every visited pc is "
        "an instruction start (asserted in the "
        "census derivation and re-derived in tests) "
        "(these executions)")
    return proved


def build_receipt(elf=None):
    elf = elf if elf is not None else FIXTURE.read_bytes()
    elf_sha = hashlib.sha256(elf).hexdigest()
    whole = wt.whole_text(elf)
    bound = ss.dst_bound(elf)
    all_slots = sc.sim.al.sb.ds.all_slot_dst_bound(elf)
    cases = slice_guard_cases(elf)
    data = census_data(elf, cases)
    diffs = differentials(elf, data)
    bounds = trace_bounds(cases, whole)
    kernel = ss.kernel_check(elf, whole, cases)
    overlay = sm.overlay_kernel_check(cases)
    census_kernel = sc.census_kernel_check(
        elf, data, generator="sbpf_slice_guard.py")
    slice_kernel = slice_agreement_kernel_check(
        elf, whole)
    kernel = {**kernel, "overlay": overlay,
              "census": census_kernel,
              "slice_agreement": slice_kernel,
              "ok": bool(kernel.get("ok"))
              and bool(overlay.get("ok"))
              and bool(census_kernel.get("ok"))
              and bool(slice_kernel.get("ok"))}
    axioms = sbpf_slice.axiom_audit(
        HERE / "Sbpf.lean", "MeridianSbpf",
        AXIOM_THEOREMS)
    escapes = proofseat.audit_lean([HERE / "Sbpf.lean"])
    cond = data["conditional_jump_outcomes"]
    agree_pattern = [case["agree"] for case in cases] \
        == AGREE_PATTERN
    proved = _proved(cases, data, kernel, bounds) if (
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
        and len(data["counts"]) == 44) else []
    slots = slice_slots(elf)
    return {
        "kind": "memo-slice-guard",
        "program_id": mb.MEMO_PROGRAM_ID,
        "elf_sha256": elf_sha,
        "elf_pin_matches": elf_sha == mb.MEMO_ELF_SHA256,
        "lean_files": ["proof/Sbpf.lean"],
        "whole_text": {
            k: whole[k] for k in (
                "entry_pc", "slots",
                "instruction_starts",
                "unsupported_starts", "text_sha256",
                "decoded_sha256", "syscall_counts")},
        "slice_agreement": {
            "base": SLICE_BASE,
            "n": SLICE_N,
            "guard_slot_pc": SLICE_BASE + SLICE_N,
            "slots_sha256": hashlib.sha256(
                b"".join(slots)).hexdigest(),
            "segments": SLICE_SEGMENTS,
            "guard_pc_decided": SLICE_BASE + SLICE_N,
            "guard_slot_opcode": slots[SLICE_N][0],
        },
        "trace_bounds": bounds,
        "dst_bound": bound,
        "all_slot_dst_bound": all_slots,
        "trace_base": ss.TRACE_BASE,
        "page_size": ss.PAGE_SIZE,
        "chunk_steps": ss.CHUNK_STEPS,
        "cases": [ss._public_case(c) for c in cases],
        "census": data,
        "differentials": diffs,
        "kernel_check": kernel,
        "axiom_audit": axioms,
        "escape_audit": {"escapes": escapes["escapes"]},
        "proved": proved,
        "proved_note": "proved is the Lean shrink "
                       "of the remaining slice trace "
                       "bound (fpSlice_agreeAt_iff, "
                       "the exact agreement set of a "
                       "first-N exact slice; "
                       "wholeSlice_agreeAt_iff, "
                       "whole-text agreement at every "
                       "pc except the guard slot pc; "
                       "wholeSlice_agreeUpTo_iff_"
                       "guard_not_mem, guard avoidance "
                       "as the exact remaining "
                       "hypothesis; discharged for "
                       "non-fault outcomes by "
                       "wholeSlice_guard_not_mem_of_"
                       "class_ne_fault; composed "
                       "serialized-entry statements "
                       "at the shrunk hypotheses) "
                       "plus kernel-decided facts: "
                       "ProgAgreeAt over the exact "
                       "512-slot entrypoint slice "
                       "bytes and its guard pc 794 "
                       "against the paged whole text, "
                       "the siteCensus count list "
                       "over the packed whole text, "
                       "visited bitmap and jump-edge "
                       "list of the ninety-five "
                       "decided executions, the "
                       "bitmap equality, and three "
                       "further complete executions; "
                       "visited is not reachable in "
                       "general, unvisited does not "
                       "mean unreachable, and "
                       "equivalence for all inputs "
                       "is not proved",
        "exercised": [
            "interpreter differentials around the "
            "decided cases: "
            + "; ".join(
                f"{d['label']} "
                f"{d['interpreter']['steps']} steps "
                f"halt={d['interpreter']['halt']} "
                f"fault={d['interpreter']['fault']} "
                f"syscalls={d['interpreter']['syscalls']} "
                f"final_pc={d['interpreter']['final_pc']} "
                f"model-agrees={d['agree']} "
                "new-sites-vs-census="
                f"{d['new_sites_vs_decided_census']}"
                for d in diffs),
            "tamper mutants on each decided case's "
            "final chunk (packed trace segment + 1, "
            "flipped halt r0) are rejected by the "
            "kernel decide: "
            + ", ".join(
                f"{m['case']}/{m['tamper']} "
                f"rejected={m['rejected']}"
                for m in kernel.get("mutants", []))
            + "; chunk-boundary overlay mutants: "
            + ", ".join(
                f"{m['case']}/boundary"
                f"{m['boundary']} "
                f"rejected={m['rejected']}"
                for m in overlay.get("mutants", []))
            + "; census mutants (visited bit of pc 5 "
            "cleared, jump edge (5, 6) rewritten to "
            "(5, 7)) and the bitmap mutant (pc 5 bit "
            "cleared in the expected bitmap) are "
            "rejected: "
            + ", ".join(
                f"{m['name']} rejected={m['rejected']}"
                for m in census_kernel.get(
                    "mutants", []))
            + "; slice-agreement mutants (opcode byte "
            "of slot 282 flipped, opcode byte of guard "
            "slot 794 flipped) are rejected: "
            + ", ".join(
                f"{m['name']} rejected={m['rejected']}"
                for m in slice_kernel.get(
                    "mutants", [])),
            "opcode-level census is Python-derived: "
            f"{data['opcode_census_python_only']}",
        ],
        "unchecked": LIMITS,
        "not_an_audit": True,
    }


def render_summary(receipt):
    c = receipt["census"]
    cond = c["conditional_jump_outcomes"]
    ja = c["ja_outcomes"]
    call = c["call_rows"]
    before = c["prior_census"]
    bcond = before["conditional_jump_outcomes"]
    lines = [
        "# Memo slice guard avoidance over the "
        "kernel-decided executions",
        "",
        f"Program: `{receipt['program_id']}` (Memo), "
        f"pinned ELF sha256 `{receipt['elf_sha256']}`, "
        f"pin match {receipt['elf_pin_matches']}.",
        "",
        f"Visited by the {c['total_cases']} "
        f"kernel-decided executions "
        f"({c['prior_case_count']} prior + 3 new, "
        f"{c['total_steps']:,} steps): "
        f"{c['visited_count']} of "
        f"{c['instruction_starts']} instruction "
        f"starts "
        f"({sc._pct(c['visited_count'], c['instruction_starts'])}), "
        f"{c['unvisited_count']} unvisited, unchanged "
        f"from {before['visited_count']} over "
        f"{before['total_cases']} executions (the "
        "three new executions flip one-sided jumps, "
        "they visit no new site). Visited is not "
        "reachable in general and unvisited does not "
        "mean unreachable.",
        "",
        "| kind | visited | total | share |",
        "| --- | ---: | ---: | ---: |",
    ]
    for row in c["kind_rows"]:
        share = (sc._pct(row["visited"], row["total"])
                 if row["total"] else "-")
        lines.append(
            f"| {row['kind']} | {row['visited']} | "
            f"{row['total']} | {share} |")
    lines += [
        "",
        f"Conditional jumps: "
        f"{c['conditional_jump_total']} sites, both "
        f"successors observed {cond['both']} (was "
        f"{bcond['both']}), taken only "
        f"{cond['takenOnly']} (was "
        f"{bcond['takenOnly']}), fallthrough only "
        f"{cond['fallOnly']} (was "
        f"{bcond['fallOnly']}), no successor "
        f"{cond['noSuccessor']}, unvisited "
        f"{cond['unvisited']} (was "
        f"{bcond['unvisited']}) ("
        + sc._pct(
            c['conditional_jump_total']
            - cond['unvisited'],
            c['conditional_jump_total'])
        + " visited).",
        f"ja (unconditional): {c['ja_total']} sites, "
        f"taken observed {ja['takenOnly'] + ja['both']}, "
        f"unvisited {ja['unvisited']}.",
        f"Internal call sites visited "
        f"{call['internal_call_visited']} of "
        f"{call['internal_call_total']}; callImm "
        f"visited {call['callImm_visited']} of "
        f"{call['callImm_total']}; syscall sites "
        f"visited {call['syscall_visited']} of "
        f"{call['syscall_total']} (abort "
        f"{call['abort_visited']} of "
        f"{call['abort_total']}, sol_log_ "
        f"{call['sol_log_visited']} of "
        f"{call['sol_log_total']}).",
        f"Distinct observed edges "
        f"{c['distinct_edges']}, of which "
        f"{c['jump_edge_count']} out of jump sites "
        "(the edge list the census decide uses).",
        "",
    ]
    contributions = {
        row["label"]: row
        for row in c["new_case_contributions"]}
    for case in receipt["cases"]:
        interp = case["interpreter"]
        row = contributions[case["label"]]
        data_hex = case["data_hex"]
        data_desc = (
            data_hex if len(data_hex) <= 64 else
            f"{len(data_hex) // 2} bytes "
            f"({data_hex[:16]}...{data_hex[-8:]})")
        lines.append(
            f"- {case['label']}: data {data_desc}, "
            f"{interp['steps']} steps in "
            f"{len(case['chunks'])} chunks, "
            f"{interp['trace_distinct_pcs']} "
            "distinct pcs, new sites "
            f"{row['new_sites_vs_prior_and_earlier_new']}, "
            f"halt {interp['halt']}, fault "
            f"{interp['fault']}, final pc "
            f"{interp['final_pc']}, logs "
            f"{interp['logs']}, syscalls "
            f"{interp['syscalls']}.")
    census_kernel = receipt["kernel_check"]["census"]
    lines.append(
        "- census decides: "
        + ", ".join(
            f"{d['name']} ok {d['ok']} "
            f"({d['seconds']}s)"
            for d in census_kernel.get("decides", []))
        + "; mutants rejected: "
        + ", ".join(
            f"{m['name']} {m['rejected']} "
            f"({m['seconds']}s)"
            for m in census_kernel.get("mutants", []))
        + ".")
    slice_kernel = receipt["kernel_check"][
        "slice_agreement"]
    lines.append(
        "- slice-agreement decides: "
        + ", ".join(
            f"{d['name']} ok {d['ok']} "
            f"({d['seconds']}s)"
            for d in slice_kernel.get("decides", []))
        + "; mutants rejected: "
        + ", ".join(
            f"{m['name']} {m['rejected']} "
            f"({m['seconds']}s)"
            for m in slice_kernel.get("mutants", []))
        + ".")
    lines += [
        "",
        "## Proved (Lean model + kernel-decided facts)",
        "",
    ]
    lines += [f"- {item}" for item in receipt["proved"]] or [
        "- nothing: kernel or axiom audit did not pass"]
    lines += ["", "## Exercised", ""]
    lines += [f"- {item}" for item in receipt["exercised"]]
    lines += ["", "## Unchecked / limits", ""]
    lines += [f"- {item}" for item in receipt["unchecked"]]
    lines += ["", "Not an audit. Whole-program "
              "model-to-ELF equivalence is not proved.",
              ""]
    return "\n".join(lines)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(
        description="Build the Memo slice-guard "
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
        print(f"{case['label']}: {interp['steps']} "
              f"steps, {len(case['chunks'])} chunks, "
              f"halt {interp['halt']}, fault "
              f"{interp['fault']}, agree "
              f"{case['agree']}")
    print(f"census: {c['visited_count']}/"
          f"{c['instruction_starts']} starts visited "
          f"over {c['total_cases']} decided "
          f"executions, counts {c['counts']}")
    print(f"proved {len(receipt['proved'])} theorem "
          f"groups, kernel ok "
          f"{receipt['kernel_check'].get('ok')}, "
          "census ok "
          f"{receipt['kernel_check']['census'].get('ok')}, "
          "slice agreement ok "
          f"{receipt['kernel_check']['slice_agreement'].get('ok')}")
    ok = (receipt["elf_pin_matches"]
          and receipt["proved"])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
