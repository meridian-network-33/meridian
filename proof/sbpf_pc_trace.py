"""Pc characterization of traces, three further Memo
executions kernel decided, census re-decided over 98
executions.

proof/Sbpf.lean characterizes which pcs a trace can
contain and where the halt/fault pc sits in it, in
both layers:

  outcomeStatePc / fOutcomeStatePc
              pc of the state an outcome carries.
  step_pc_of_ne_running / fStep_pc_of_ne_running
              a halted or faulted step's outcome pc
              is the pc of the instruction that
              halted or faulted (terminal steps fault
              or halt in place, every instruction
              case; load/store/call/syscall substeps
              included).
  traceFuel_head? / runFastTraceFuel_head?
              at positive fuel the first trace pc is
              the entry pc.
  runFuel_running_trace_length /
  runFastTraceFuel_running_length
              a still-running outcome took all its
              fuel: trace length equals fuel (the
              converse is false: a halt or fault on
              the last fuel step also has trace
              length equal to fuel).
  traceFuel_getLast?_of_ne_running /
  runFastTraceFuel_getLast?_of_ne_running
              a halted or faulted execution's last
              trace pc is its outcome pc.
  mem_traceFuel_insn_or_pcOutOfText /
  mem_runFastTraceFuel_lt_or_pcOutOfText
              every trace pc has an instruction (fast:
              is below the slot count) or is the
              final pcOutOfText fault pc. There is no
              unconditional slot-count bound: a jump
              or call out of the text puts its target
              pc in the trace as the fault pc.
  mem_traceFuel_none_fault /
  mem_runFastTraceFuel_none_fault
              a trace pc with no instruction (fast: at
              or past the slot count) ends the
              execution in the pcOutOfText fault at
              that pc, generalizing guard_mem_trace_fault.
  step_pcOutOfText / runFuel_pcOutOfText_spec /
  runFuel_pcOutOfText_iff
              pcOutOfText fault at a pc iff that pc
              occurs in the trace with no instruction
              there; for the whole-text guard pc the
              second condition is automatic, so guard
              membership in the trace is exactly the
              guard fault.
  traceFuel_append_terminal /
  traceFuel_prefix_of_le
              terminal traces are stable under extra
              fuel; smaller-fuel traces are prefixes
              of larger-fuel traces.
  absOutcomeSim_outcomePc
              related fast/semantics outcomes carry
              states at the same pc.
  serEntry_pc_trace_correspondence
              serialized entry, every fuel: fast and
              whole-program traces identical, outcome
              pc identical, head pc is the entry pc,
              trace pcs below the slot count or the
              final pcOutOfText fault pc, guard
              membership iff guard fault, non-fault
              outcome bounds every trace pc below the
              slot count.
  serEntry_wholeSlice_pc_of_class_ne_fault
              whole-text slice with guard avoidance
              discharged by a non-fault outcome: fast,
              slice and whole-program share trace and
              outcome pc, every trace pc below the
              slot count, head pc is the entry pc.

What remains assumed, plainly: for a proper first-N
slice, that a given execution's trace pcs lie in the
fpSlice_agreeAt_iff agreement set; pc characterization
bounds trace pcs against the whole text, it does not
show a trace stays in a proper slice (the decided
traces leave the 512-slot entrypoint slice at step
4, pc 803, head pc 282, last pc 322, pc_max 7232,
guard pc 7233 not in trace). A faulting whole-text
execution still needs guard avoidance. Unvisited
does not mean unreachable: opcode 0xaf at 2985 /
2992 and 65 of 67 abort sites stay unvisited under
every swept shape. Whole-program equivalence is not
proved. Agreement with Agave is not claimed.

Differential search for this leg swept, against the
95-execution visited/edge union: invalid-UTF-8
lead/second/third-byte shapes over every lead byte
0xC0-0xFF, sampled codepoints across the planes,
memo lengths and patterns. No swept shape reached
a new site, the unvisited 0xaf opcode sites 2985 /
2992, or a new abort site; unvisited does not mean
unreachable. What the search found is decided here,
each case flipping a distinct one-sided conditional
jump to both-successors with no new site:

  zero-accounts-private-use-lead-invalid-continuation
              memo data is ee 00 61 62: a private-use
              lead byte whose second byte is not a
              continuation, invalid UTF-8 from byte
              0, 1,021 steps, flipping the one-sided
              jump at 3393 (taken successor 3284),
              model agrees.
  zero-accounts-four-byte-lead-f4-invalid-continuation
              memo data is f4 00 61 62: a four-byte
              lead byte whose second byte is not a
              continuation, invalid UTF-8 from byte
              0, 1,014 steps, flipping the one-sided
              jump at 3332 (taken successor 3284),
              model agrees.
  zero-accounts-unassigned-codepoint
              memo is U+2EFA5 (f0 ae be a5), logged
              escaped as \\u{2efa5}: 2,283 steps,
              flipping the one-sided jump at 4414
              (taken successor 4401), model agrees.

Census over 98 executions (95 prior + 3 new):
3,358 of 7,024 instruction starts visited (47.8%,
unchanged -- no new site), conditional jumps
both-successors 160 (from 157), taken only 43
(unchanged), fallthrough only 94 (from 97),
unvisited 332; ja taken observed 85, unvisited
172; distinct edges 3,593, jump edges 542. Census
count list and visited bitmap kernel-decided again
over the new literals, same three census mutants
plus per-case packed/r0 mutants rejected. Earlier
census receipts are snapshots over their 65 / 71 /
74 / 77 / 80 / 83 / 86 / 89 / 92 / 95 executions
and are not retroactively changed: this receipt is
named in their later-receipt exclusions, and this
leg's prior set is every bridge receipt except its
own, each trace tied to its decided chunks before
counting. The union is Python set arithmetic,
re-derived in tests, not one Lean theorem over 98
traces.
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import chain  # noqa: E402
import memo_bridge as mb  # noqa: E402
import proofseat  # noqa: E402
import sbpf_entrypoint_slice as es  # noqa: E402
import sbpf_signed as ss  # noqa: E402
import sbpf_signer_matrix as sm  # noqa: E402
import sbpf_site_census as sc  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_slice_guard as sg  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = "memo-pc-trace-2026-12-28.json"

NEW_THEOREMS = [
    "loadStep_pc_of_ne_running",
    "storeStep_pc_of_ne_running",
    "callTo_pc_of_ne_running",
    "syscallStep_pc_of_ne_running",
    "step_pc_of_ne_running",
    "fLoadStep_pc_of_ne_running",
    "fStoreStep_pc_of_ne_running",
    "fCallTo_pc_of_ne_running",
    "fSyscallStep_pc_of_ne_running",
    "fStep_pc_of_ne_running",
    "traceFuel_head?",
    "runFuel_running_trace_length",
    "traceFuel_getLast?_of_ne_running",
    "mem_traceFuel_none_fault",
    "mem_traceFuel_insn_or_pcOutOfText",
    "step_pcOutOfText",
    "runFuel_pcOutOfText_spec",
    "runFuel_pcOutOfText_iff",
    "traceFuel_append_terminal",
    "traceFuel_prefix_of_le",
    "runFastTraceFuel_head?",
    "runFastTraceFuel_running_length",
    "runFastTraceFuel_getLast?_of_ne_running",
    "mem_runFastTraceFuel_none_fault",
    "mem_runFastTraceFuel_lt_or_pcOutOfText",
    "absOutcomeSim_outcomePc",
    "serEntry_pc_trace_correspondence",
    "serEntry_wholeSlice_pc_of_class_ne_fault",
]

AXIOM_THEOREMS = [*sg.AXIOM_THEOREMS, *NEW_THEOREMS]


# (label, shape, data, account description). Shape
# "zero" is a well-formed zero-account serialization
# of the memo data.
CASES = [
    ("zero-accounts-private-use-lead-"
     "invalid-continuation",
     "zero", bytes([0xEE, 0x00]) + b"ab",
     "zero accounts; memo data is ee 00 61 62, a "
     "private-use lead byte with a non-continuation "
     "second byte"),
    ("zero-accounts-four-byte-lead-f4-"
     "invalid-continuation",
     "zero", bytes([0xF4, 0x00]) + b"ab",
     "zero accounts; memo data is f4 00 61 62, a "
     "four-byte lead byte with a non-continuation "
     "second byte"),
    ("zero-accounts-unassigned-codepoint",
     "zero", "\U0002efa5".encode(),
     "zero accounts; memo data is f0 ae be a5, "
     "U+2EFA5 (unassigned)"),
]

# Interpreter-only ring: neighbouring invalid-UTF-8
# shapes (ee 7f and ef 00 flip the same jump at
# 3393, f4 7f flips the same jump at 3332, f5 00
# flips nothing) and neighbouring unassigned
# codepoints (U+2EFA4 and U+2EFA6 flip the same
# jump at 4414).
DIFFERENTIALS = [
    ("zero-accounts-private-use-lead-7f",
     "zero", bytes([0xEE, 0x7F]) + b"ab",
     "zero accounts; memo data is ee 7f 61 62"),
    ("zero-accounts-ef-lead-invalid-continuation",
     "zero", bytes([0xEF, 0x00]) + b"ab",
     "zero accounts; memo data is ef 00 61 62"),
    ("zero-accounts-four-byte-lead-f4-7f",
     "zero", bytes([0xF4, 0x7F]) + b"ab",
     "zero accounts; memo data is f4 7f 61 62"),
    ("zero-accounts-f5-lead-invalid-continuation",
     "zero", bytes([0xF5, 0x00]) + b"ab",
     "zero accounts; memo data is f5 00 61 62"),
    ("zero-accounts-unassigned-prev",
     "zero", "\U0002efa4".encode(),
     "zero accounts; memo data is U+2EFA4"),
    ("zero-accounts-unassigned-next",
     "zero", "\U0002efa6".encode(),
     "zero accounts; memo data is U+2EFA6"),
]

AGREE_PATTERN = [True, True, True]

LIMITS = [
    "proved is the Lean pc characterization of "
    "traces (step_pc_of_ne_running and "
    "fStep_pc_of_ne_running: terminal steps "
    "halt/fault in place; trace head is the entry "
    "pc and still-running trace length equals fuel "
    "in both layers; halted/faulted last trace pc "
    "is the outcome pc; every trace pc has an "
    "instruction or is the final pcOutOfText fault "
    "pc, fast form below the slot count or that "
    "fault pc; mem_traceFuel_none_fault and its "
    "fast form; step_pcOutOfText, "
    "runFuel_pcOutOfText_spec and "
    "runFuel_pcOutOfText_iff, guard membership iff "
    "guard fault; terminal trace stability and "
    "prefix monotonicity; absOutcomeSim_outcomePc; "
    "serEntry_pc_trace_correspondence and "
    "serEntry_wholeSlice_pc_of_class_ne_fault "
    "composed at the serialized entry) plus "
    "kernel-decided facts: the siteCensus count "
    "list over the packed whole text, visited "
    "bitmap and jump-edge list of the ninety-eight "
    "decided executions, sitesBitmap of the visited "
    "list equalling that bitmap, and three further "
    "complete executions; whole-program "
    "model-to-ELF equivalence for the Memo "
    "acceptance rule is not proved -- ninety-eight "
    "kernel-decided inputs agreeing exactly as "
    "recorded does not prove it for any other input",
    "what remains assumed is stated exactly: for a "
    "proper first-N slice, every pc of the "
    "whole-program trace at the stated fuel lies in "
    "the fpSlice_agreeAt_iff agreement set; pc "
    "characterization bounds trace pcs against the "
    "whole text (below the slot count, or the final "
    "pcOutOfText fault pc), it does not show any "
    "input's trace stays in a proper slice: the "
    "three decided traces start at head pc 282, "
    "leave the 512-slot entrypoint slice [282, 794) "
    "at step 4 (pc 803), end at last pc 322 with "
    "pc_max 7232, and avoid the 7233 guard pc, so "
    "that slice covers only the prefix. For the "
    "whole-text slice, guard avoidance is necessary "
    "and sufficient for trajectory agreement and is "
    "discharged outright when the outcome class is "
    "not fault; a faulting execution whose trace "
    "reaches the guard pc is not covered by the "
    "whole-text statement, there is no "
    "unconditional slot-count bound on trace pcs (a "
    "jump or call out of the text puts its target "
    "pc in the trace as the pcOutOfText fault pc), "
    "a still-running trace length equalling fuel "
    "does not converse (halt or fault on the last "
    "fuel step also has trace length equal to "
    "fuel), and running at a fuel boundary means "
    "fuel exhausted, not success",
    "visited means visited by these ninety-eight "
    "executions and unvisited does not mean "
    "unreachable: no swept shape (invalid-UTF-8 "
    "lead/second/third-byte shapes over every lead "
    "byte 0xC0-0xFF, sampled codepoints across the "
    "planes, memo lengths and patterns) reached a "
    "new site, the unvisited 0xaf opcode sites 2985 "
    "/ 2992 or a new abort site, and other account "
    "shapes, keys, memo contents and serializations "
    "may reach further sites, branch outcomes and "
    "syscall sites",
    "only two of the ELF's 67 abort call sites "
    "(1832 panic handler, 1834 allocation failure) "
    "and all five sol_log_ sites are visited by the "
    "ninety-eight executions; the remaining abort "
    "sites are unvisited, not proved unreachable, "
    "and no theorem here states that every "
    "reachable abort or log site behaves as "
    "modelled; the three decided cases halt at the "
    "exit pc 322 (one logging the escaped "
    "unassigned codepoint, two logging invalid "
    "UTF-8 from byte 0) and reach no abort site",
    "the two invalid-UTF-8 cases are well-formed "
    "serializations whose memo data is not valid "
    "UTF-8 (ee 00 61 62 and f4 00 61 62); the "
    "acceptance model rejects both and the ELF logs "
    "invalid UTF-8 from byte 0, recorded per case "
    "(agree true), and the unassigned-codepoint "
    "case is a well-formed serialization of valid "
    "UTF-8 that the model accepts and the ELF logs "
    "escaped; no theorem here states UTF-8 "
    "validation, escape formatting or codepoint "
    "classification in general",
    "the visited and edge unions are Python set "
    "arithmetic over the traces in the checked-in "
    "bridge receipts plus the three new cases, "
    "re-derived in tests, not one Lean theorem over "
    "ninety-eight traces; each prior trace is tied "
    "to its kernel-decided chunks before counting "
    "(trace sha256 re-derives, chunk steps cover "
    "the trace, every packed trace segment "
    "re-derives from its trace segment, and "
    "packTrace is proved injective at base 8192 "
    "above every pc), and the new cases' traces are "
    "decided chunk by chunk in this leg, but the "
    "union step itself is exercised, not "
    "kernel-decided; the earlier census receipts "
    "remain snapshots over their sixty-five, "
    "seventy-one, seventy-four, seventy-seven, "
    "eighty, eighty-three, eighty-six, eighty-nine, "
    "ninety-two and ninety-five executions and are "
    "not retroactively changed by this leg (this "
    "receipt is named in their later-receipt "
    "exclusions)",
    "the census decide is over literals: the packed "
    "whole text (Python-packed from the pinned "
    "fixture, hash-pinned, pages and packing "
    "re-derived in tests), the visited bitmap "
    "(kernel-decided to be sitesBitmap of the "
    "visited list, so its set bits are exactly that "
    "list by testBit_sitesBitmap) and the observed "
    "jump-edge list (542 distinct edges out of jump "
    "sites, of 3,593 distinct edges overall; the "
    "classification theorems tie an observed edge "
    "to trace adjacency when the edge list is a "
    "trace's traceEdges, but constructing the union "
    "edge list from ninety-eight traces is "
    "Python-side); the per-case pc facts (head pc, "
    "last pc, pc_max, guard avoidance, all pcs "
    "below the slot count) are Python-derived from "
    "the decided traces and re-derived in tests, "
    "the pc theorems themselves are proved for "
    "every program and trace in the model and need "
    "no decide",
    "branch outcome classes are over the observed "
    "edges of these executions: both means both "
    "successors were observed at least once across "
    "the ninety-eight traces, takenOnly / fallOnly "
    "mean only that successor was observed, "
    "noSuccessor would mean a visited jump site no "
    "trace continued from (none occurs); the "
    "movement from the ninety-five-execution census "
    "(both 157, taken only 43, fallthrough only 97, "
    "unvisited 332) to ninety-eight (both 160, "
    "taken only 43, fallthrough only 94, unvisited "
    "332) is Python-derived from the two unions and "
    "re-derived in tests -- each new case flips "
    "exactly one fallthrough-only jump (3393, 3332 "
    "and 4414, via their taken successors 3284, "
    "3284 and 4401) to both-successors and visits "
    "no new site, so the visited count is "
    "unchanged; the restriction theorems state the "
    "direction such movement can take in general, "
    "not these concrete counts",
    "the three new executions each pin one shape: "
    "the ee 00 private-use-lead "
    "invalid-continuation memo, the f4 00 "
    "four-byte-lead invalid-continuation memo and "
    "the U+2EFA5 unassigned-codepoint memo; "
    "neighbouring shapes (ee 7f, ef 00, f4 7f, f5 "
    "00, U+2EFA4, U+2EFA6) are "
    "interpreter-exercised only, and no theorem "
    "here states escape formatting, codepoint "
    "classification or UTF-8 validation behaviour "
    "in general",
    "the opcode-level census is Python-derived from "
    "the decoded starts and re-derived in tests; "
    "the kernel-decided census is at "
    "instruction-kind level, not opcode level, and "
    "opcode 0xaf (sites 2985 / 2992) remains the "
    "one unvisited opcode",
    "each execution chunk, the census decide, the "
    "bitmap decide and the mutants run in their own "
    "Lean process in a bounded pool (two workers by "
    "default; the worker count this build used is "
    "recorded in kernel_check, and a one-worker "
    "build under the memory ceiling decides the "
    "same fragments) against a content-hash-keyed "
    "olean cache (a changed Sbpf.lean hash is never "
    "reused; no incremental chunk caching); the "
    "census decide runs as eight segment decides in "
    "one process joined by siteCensus_segments (the "
    "whole-list decide peaks above the memory "
    "ceiling and is OOM-killed); a fragment process "
    "killed silently (nonzero exit, no output -- an "
    "OOM kill, never a decide verdict, which always "
    "prints) is retried up to three attempts with "
    "the count recorded per chunk, boundary and "
    "mutant in the receipt; recorded seconds are "
    "wall time on the build machine, not a bound",
    "the serialized inputs are the bridge fixture, "
    "not validator transactions; LiteSVM/Agave "
    "agreement for these shapes is not re-run here, "
    "and how a real transaction's account metas "
    "merge into this serialization is outside the "
    "decided facts",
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


def pc_trace_cases(elf):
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
    return sc.prior_cases(
        receipts_dir,
        exclude={OWN_RECEIPT,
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


def pc_bounds(cases, whole):
    """Per-case pc facts from the decided trace:
    head pc (entry pc), last pc (outcome pc of the
    halting exit), pc range, guard avoidance, every
    pc below the slot count (non-fault outcome, so
    serEntry_pc_trace_correspondence bounds them),
    trace length equals steps, and the prefix inside
    the 512-slot entrypoint slice [282, 794)."""
    rows = []
    for case in cases:
        trace = case["interpreter"]["trace"]
        prefix = 0
        exit_pc = None
        for pc in trace:
            if 282 <= pc < 794:
                prefix += 1
            else:
                exit_pc = pc
                break
        rows.append({
            "label": case["label"],
            "steps": len(trace),
            "trace_length": len(trace),
            "head_pc": trace[0],
            "entry_pc": whole["entry_pc"],
            "head_is_entry_pc":
                trace[0] == whole["entry_pc"],
            "last_pc": trace[-1],
            "final_pc": case["interpreter"]["final_pc"],
            "last_is_final_pc":
                trace[-1]
                == case["interpreter"]["final_pc"],
            "pc_min": min(trace),
            "pc_max": max(trace),
            "slot_count": whole["slots"],
            "all_pcs_below_slot_count":
                max(trace) < whole["slots"],
            "guard_pc": whole["slots"],
            "guard_not_in_trace":
                whole["slots"] not in trace,
            "entry_slice_prefix_steps": prefix,
            "entry_slice_exit_pc": exit_pc,
        })
    return rows


def _proved(cases, data, kernel, bounds):
    c = data
    cond = c["conditional_jump_outcomes"]
    ja = c["ja_outcomes"]
    call = c["call_rows"]
    before = c["prior_census"]
    bcond = before["conditional_jump_outcomes"]
    proved = [
        "step_pc_of_ne_running and "
        "fStep_pc_of_ne_running: a halted or faulted "
        "step's outcome pc is the pc of the instruction "
        "that halted or faulted, in both layers and "
        "every instruction case "
        "(load/store/call/syscall substeps fault in "
        "place); no running-step pc claim beyond the "
        "case analysis (semantics model)",
        "traceFuel_head? and runFastTraceFuel_head?: at "
        "positive fuel the first trace pc is the entry "
        "pc; runFuel_running_trace_length and "
        "runFastTraceFuel_running_length: a "
        "still-running outcome took all its fuel, trace "
        "length equals fuel, with the converse false as "
        "stated (halt or fault on the last fuel step "
        "also has trace length equal to fuel) "
        "(semantics model)",
        "traceFuel_getLast?_of_ne_running and "
        "runFastTraceFuel_getLast?_of_ne_running: a "
        "halted or faulted execution's last trace pc is "
        "its outcome pc (semantics model)",
        "mem_traceFuel_insn_or_pcOutOfText and "
        "mem_runFastTraceFuel_lt_or_pcOutOfText: every "
        "trace pc has an instruction (fast: is below "
        "the slot count) or is the final pcOutOfText "
        "fault pc; there is no unconditional slot-count "
        "bound, a jump or call out of the text puts its "
        "target pc in the trace as the fault pc "
        "(semantics model)",
        "mem_traceFuel_none_fault and "
        "mem_runFastTraceFuel_none_fault: a trace pc "
        "with no instruction (fast: at or past the slot "
        "count) ends the execution in the pcOutOfText "
        "fault at that pc, generalizing "
        "guard_mem_trace_fault to any program and pc "
        "(semantics model)",
        "step_pcOutOfText, runFuel_pcOutOfText_spec and "
        "runFuel_pcOutOfText_iff: pcOutOfText fault at "
        "a pc iff that pc occurs in the trace with no "
        "instruction there, fault state at that pc; for "
        "the whole-text guard pc the second condition "
        "is automatic, so guard membership in the trace "
        "is exactly the guard fault (semantics model)",
        "traceFuel_append_terminal and "
        "traceFuel_prefix_of_le: terminal traces are "
        "stable under extra fuel and smaller-fuel "
        "traces are prefixes of larger-fuel traces "
        "(semantics model)",
        "absOutcomeSim_outcomePc: related "
        "fast/semantics outcomes carry states at the "
        "same pc in all three classes (semantics model)",
        "serEntry_pc_trace_correspondence: serialized "
        "entry at every fuel, fast and whole-program pc "
        "traces identical, outcome pc identical, head "
        "pc is the entry pc at positive fuel, every "
        "trace pc below the slot count or the final "
        "pcOutOfText fault pc, guard membership iff "
        "guard fault, and a non-fault outcome bounds "
        "every trace pc below the slot count (semantics "
        "model)",
        "serEntry_wholeSlice_pc_of_class_ne_fault: "
        "whole-text slice with guard avoidance "
        "discharged by a non-fault outcome, "
        "fast/slice/whole-program share pc trace and "
        "outcome pc, every trace pc below the slot "
        "count, head pc is the entry pc; faulting "
        "executions still need guard avoidance and "
        "equivalence for all inputs is not proved "
        "(semantics model)",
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
            f"pc facts for {row['label']}: head pc "
            f"{row['head_pc']} is the entry pc "
            f"{row['entry_pc']} "
            f"({row['head_is_entry_pc']}), last pc "
            f"{row['last_pc']} is the final pc "
            f"{row['final_pc']} "
            f"({row['last_is_final_pc']}), trace "
            f"length {row['trace_length']} equals "
            f"steps {row['steps']}, pc_max "
            f"{row['pc_max']}, every pc below the "
            f"slot count {row['slot_count']} is "
            f"{row['all_pcs_below_slot_count']}, guard "
            f"pc {row['guard_pc']} not in trace is "
            f"{row['guard_not_in_trace']}, so the "
            "whole-text slice hypothesis holds for "
            "this decided trace and, the outcome "
            "being non-fault, is discharged by "
            "outcome class alone; its prefix inside "
            "the 512-slot entrypoint slice is "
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
    cases = pc_trace_cases(elf)
    data = census_data(elf, cases)
    diffs = differentials(elf, data)
    bounds = pc_bounds(cases, whole)
    kernel = ss.kernel_check(elf, whole, cases)
    overlay = sm.overlay_kernel_check(cases)
    census_kernel = sc.census_kernel_check(
        elf, data, generator="sbpf_pc_trace.py")
    kernel = {**kernel, "overlay": overlay,
              "census": census_kernel,
              "ok": bool(kernel.get("ok"))
              and bool(overlay.get("ok"))
              and bool(census_kernel.get("ok"))}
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
    return {
        "kind": "memo-pc-trace",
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
        "pc_bounds": bounds,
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
        "proved_note": "proved is the Lean pc "
                       "characterization of traces "
                       "(terminal step pc in both "
                       "layers, trace head/length/"
                       "last pc, trace pcs below the "
                       "slot count or the final "
                       "pcOutOfText fault pc, guard "
                       "membership iff guard fault, "
                       "terminal stability and prefix "
                       "monotonicity, serialized-entry "
                       "fast/whole/slice pc and trace "
                       "correspondence) plus "
                       "kernel-decided facts: the "
                       "siteCensus count list over the "
                       "packed whole text, visited "
                       "bitmap and jump-edge list of "
                       "the ninety-eight decided "
                       "executions, the bitmap "
                       "equality, and three further "
                       "complete executions; visited "
                       "is not reachable in general, "
                       "unvisited does not mean "
                       "unreachable, and equivalence "
                       "for all inputs is not proved",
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
            + ".",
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
        "# Memo pc characterization of traces over the "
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
    for row in receipt["pc_bounds"]:
        lines.append(
            f"- pc facts {row['label']}: head pc "
            f"{row['head_pc']} (entry "
            f"{row['entry_pc']}), last pc "
            f"{row['last_pc']}, pc_max "
            f"{row['pc_max']}, all pcs below slot "
            f"count {row['slot_count']}: "
            f"{row['all_pcs_below_slot_count']}, "
            f"guard pc {row['guard_pc']} not in "
            f"trace: {row['guard_not_in_trace']}.")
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
        description="Build the Memo pc-trace "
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
          f"{receipt['kernel_check']['census'].get('ok')}")
    ok = (receipt["elf_pin_matches"]
          and receipt["proved"])
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
