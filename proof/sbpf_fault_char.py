"""Fault characterization in both layers, three
further Memo executions kernel decided, census
re-decided over 104 executions.

proof/Sbpf.lean characterizes what a fault outcome
is, exactly, in both layers and across every
composition the earlier legs built:

  faultTag_cases
              fault kinds are exhaustive and mutually
              exclusive: every fault's tag is below
              12, and each tag value holds iff the
              fault has exactly that constructor form
              (pcOutOfText, unsupportedOpcode,
              unsupportedAlu, unsupportedJump,
              unknownSyscall, abort, callDepth,
              badJump, badCallx, unmappedRead,
              unmappedWrite, roWrite), so no fault is
              two kinds and none is a thirteenth.
  outcome_fault_boundary / fOutcome_fault_boundary
              the fault class, a carried fault value
              and the fault form are the same thing,
              with outcome pc and logs read off the
              fault state; non-fault is exactly
              running or halted, no fourth case.
  step_fault_state_eq / fStep_fault_state_eq
              a faulting step changes no state at
              all: the fault outcome carries the
              pre-step state exactly, pc, logs,
              registers, stack, memory and return
              data included, in every instruction,
              load, store, call and syscall case.
  runFuel_fault_last_step /
  runFastTraceFuel_fault_last_step
              every faulting execution decomposes at
              its last step: a running prefix of
              m < n steps reaches the state the fault
              carries, one step from there faults
              leaving it unchanged, trace length is
              m + 1 and the last trace pc is the
              fault pc. A fault is never fuel
              exhaustion.
  runFuel_fault_append_iff /
  runFastTraceFuel_fault_append_iff
              across a fuel split a fault is in
              exactly one segment: the first segment
              already faults, or it ends running and
              the continuation faults; no fault is
              created or lost at the split.
  runFuel_fault_stable /
  runFastTraceFuel_fault_stable
              once reached, a fault is stable under
              any extra fuel: same outcome, trace,
              fault pc and log sequence.
  runningCheckpoints_fault_iff
              across an arbitrary running checkpoint
              chain the whole run faults iff the
              continuation faults, with the same
              fault and state; the chain prefix ends
              running and its trace prefixes the
              whole trace.
  absOutcomeSim_fault_characterization /
  absSim_fault_trace_log
              abstraction preserves the fault value
              and the fault state up to absState,
              with pc, trace and logs identical, in
              both directions at every fuel.
  serEntry_wholeSlice_fault_characterization
              at the serialized entry the fast,
              whole-program and whole-text-slice
              executions fault together with the same
              fault value, trace and logs, with the
              guard pcOutOfText fault the exact and
              only exception: there the fast and
              whole-program executions fault at the
              guard pc, which is in the trace, and
              the slice provably does not produce
              that outcome.
  serEntry_wholeSlice_checkpoint_fault
              checkpoint form: an arbitrary fast
              checkpoint chain from the serialized
              entry whose continuation faults with a
              non-guard fault composes at total fuel;
              only the continuation fault has to be
              checked.

What remains assumed, plainly: for a proper first-N
slice, that a given execution's trace pcs lie in the
fpSlice_agreeAt_iff agreement set; no theorem here
shows a trace stays in a proper slice (the decided
traces leave the 512-slot entrypoint slice at step
4, pc 803, head pc 282, pc_max 7232, guard pc
7233 not in trace; two halt at last pc 322, the
truncated case faults at last pc 3247). For the whole-text
slice nothing remains except the guard-fault
outcome itself, where slice and whole program
provably diverge. This characterizes faults in the
model; it does not prove the model matches the ELF,
the interpreter or Agave on any input. Unvisited
does not mean unreachable: opcode 0xaf at 2985 /
2992 and 65 of 67 abort sites stay unvisited under
every swept shape. Whole-program equivalence is not
proved. Agreement with Agave is not claimed.

Differential search for this leg swept, against the
101-execution visited/edge union: every single
codepoint U+0000-U+10FFFF as a zero-account memo;
two-codepoint memos pairing every codepoint with
'a', a combining acute, a zero-width joiner, a
regional indicator, an Indic consonant, a Hangul
choseong, a prepend control or a keycap mark on
either side; every one-, two- and three-byte
memo; structured four-byte invalid-UTF-8 shapes;
grapheme triples and quadruples over a
combining/control alphabet; memo lengths and
patterns, invalid
UTF-8 at digit-boundary positions, grapheme
sequence shapes; account counts, signer positions
and counts, duplicate slots, flags, keys (random
and structured), owners, data lengths, lamports
and rent epochs; compact account slots over counts
and data lengths; truncations, extensions, u64
field values and single-byte mutations of five
base serializations; and coverage-guided mutation
fuzzing of nineteen seed serializations. No swept
shape reached a new site, the unvisited 0xaf
opcode sites 2985 / 2992, or a new abort site;
unvisited does not mean unreachable. What the
search found is decided here: two cases each
flipping a distinct one-sided conditional jump to
both-successors with no new site, and one
truncated serialization faulting with an unmapped
read, the first non-abort fault among the decided
executions, exercising the fault characterization
on a decided case:

  zero-accounts-cjk-codepoint-2b735
              memo is U+2B735 (f0 ab 9c b5), logged
              escaped as \\u{2b735}: 2,300 steps,
              flipping the one-sided jump at 4435
              (taken successor 4401), model agrees.
  zero-accounts-unassigned-codepoint-2b81e
              memo is U+2B81E (f0 ab a0 9e), logged
              escaped as \\u{2b81e}: 2,290 steps,
              flipping the one-sided jump at 4423
              (taken successor 4401), model agrees.
  zero-accounts-truncated-memo-unmapped-read
              zero-account serialization of memo
              'hi' truncated to its first 16 bytes
              (account count and data length 2
              present, no memo bytes): 230 steps,
              faulting fault:unmapped-read at pc
              3247 in the UTF-8 validator, no logs,
              model does not agree (the model sees
              the untruncated memo), no new site,
              edge or jump outcome.

Census over 104 executions (101 prior + 3 new):
3,358 of 7,024 instruction starts visited (47.8%,
unchanged -- no new site), conditional jumps
both-successors 165 (from 163), taken only
43, fallthrough only 89,
unvisited 332; ja taken observed 85, unvisited
172; distinct edges 3,598, jump edges
547. Census count list and visited
bitmap kernel-decided again over the new literals,
same three census mutants plus per-case packed/r0
mutants rejected. Earlier census receipts are
snapshots over their 65 / 71 / 74 / 77 / 80 / 83 /
86 / 89 / 92 / 95 / 98 / 101 executions and are not
retroactively changed: this receipt is named in
their later-receipt exclusions, and this leg's
prior set is every bridge receipt except its own,
each trace tied to its decided chunks before
counting. The union is Python set arithmetic,
re-derived in tests, not one Lean theorem over 104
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
import sbpf_guard_discharge as gd  # noqa: E402
import sbpf_signed as ss  # noqa: E402
import sbpf_signer_matrix as sm  # noqa: E402
import sbpf_site_census as sc  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = "memo-fault-char-2026-12-28.json"

NEW_THEOREMS = [
    "faultTag_cases",
    "outcome_fault_boundary",
    "fOutcome_fault_boundary",
    "step_fault_state_eq",
    "fStep_fault_state_eq",
    "runFuel_fault_last_step",
    "runFastTraceFuel_fault_last_step",
    "runFuel_fault_append_iff",
    "runFuel_fault_stable",
    "runFastTraceFuel_fault_append_iff",
    "runFastTraceFuel_fault_stable",
    "runningCheckpoints_fault_iff",
    "absOutcomeSim_fault_characterization",
    "absSim_fault_trace_log",
    "serEntry_wholeSlice_fault_characterization",
    "serEntry_wholeSlice_checkpoint_fault",
]

AXIOM_THEOREMS = [*gd.AXIOM_THEOREMS, *NEW_THEOREMS]


# (label, shape, data, account description). Shape
# "zero" is a well-formed zero-account serialization
# of the memo data; "trunc<N>" is that serialization
# truncated to its first N bytes.
CASES = [
    ("zero-accounts-cjk-codepoint-2b735",
     "zero", "\U0002b735".encode(),
     "zero accounts; memo data is f0 ab 9c b5, "
     "U+2B735"),
    ("zero-accounts-unassigned-codepoint-2b81e",
     "zero", "\U0002b81e".encode(),
     "zero accounts; memo data is f0 ab a0 9e, "
     "U+2B81E (unassigned)"),
    ("zero-accounts-truncated-memo-unmapped-read",
     "trunc16", b"hi",
     "zero accounts; serialization of memo 'hi' "
     "truncated to 16 bytes, data length 2 with "
     "no memo bytes present"),
]

# Interpreter-only ring: neighbouring codepoints
# (U+2B736 flips the same jump at 4435 and
# U+2B734 flips nothing new,
# U+2B81F flips the same jump at 4423, U+2B820 is
# logged unescaped and flips nothing new) plus
# neighbouring truncations of the same
# serialization (15 bytes faults earlier, 17
# faults one byte later, 18 and the full 50
# bytes halt with the memo log).
DIFFERENTIALS = [
    ("zero-accounts-cjk-2b734",
     "zero", "\U0002b734".encode(),
     "zero accounts; memo data is U+2B734"),
    ("zero-accounts-cjk-2b736",
     "zero", "\U0002b736".encode(),
     "zero accounts; memo data is U+2B736"),
    ("zero-accounts-unassigned-2b81f",
     "zero", "\U0002b81f".encode(),
     "zero accounts; memo data is U+2B81F"),
    ("zero-accounts-cjk-2b820",
     "zero", "\U0002b820".encode(),
     "zero accounts; memo data is U+2B820"),
    ("zero-accounts-truncated-15",
     "trunc15", b"hi",
     "zero accounts; serialization truncated to "
     "15 bytes"),
    ("zero-accounts-truncated-17",
     "trunc17", b"hi",
     "zero accounts; serialization truncated to "
     "17 bytes"),
    ("zero-accounts-truncated-18",
     "trunc18", b"hi",
     "zero accounts; serialization truncated to "
     "18 bytes, memo complete, program id absent"),
    ("zero-accounts-full-50",
     "trunc50", b"hi",
     "zero accounts; full 50-byte serialization"),
]

AGREE_PATTERN = [True, True, False]

LIMITS = [
    "proved is the Lean fault characterization "
    "(faultTag_cases: the twelve fault kinds are "
    "exhaustive and mutually exclusive by tag; "
    "outcome_fault_boundary and "
    "fOutcome_fault_boundary: fault class, carried "
    "fault value and fault form coincide, non-fault "
    "is exactly running or halted; "
    "step_fault_state_eq and fStep_fault_state_eq: a "
    "faulting step changes no state, the fault "
    "outcome carries the pre-step state exactly; "
    "runFuel_fault_last_step and "
    "runFastTraceFuel_fault_last_step: a faulting "
    "execution decomposes into a running prefix and "
    "one faulting step, trace length one past the "
    "prefix, last trace pc the fault pc; "
    "runFuel_fault_append_iff and "
    "runFastTraceFuel_fault_append_iff: across a "
    "fuel split a fault is in exactly one segment; "
    "runFuel_fault_stable and "
    "runFastTraceFuel_fault_stable: a fault is "
    "stable under any extra fuel, outcome, trace, "
    "pc and logs unchanged; "
    "runningCheckpoints_fault_iff: across an "
    "arbitrary running checkpoint chain the whole "
    "run faults iff the continuation faults, same "
    "fault and state, chain trace a prefix; "
    "absOutcomeSim_fault_characterization and "
    "absSim_fault_trace_log: abstraction preserves "
    "fault value and fault state up to absState "
    "with pc, trace and logs identical; "
    "serEntry_wholeSlice_fault_characterization: at "
    "the serialized entry fast, whole-program and "
    "whole-text-slice executions fault together "
    "with the same fault value, trace and logs, "
    "the guard pcOutOfText fault the exact and "
    "only exception, where the slice provably does "
    "not produce that outcome; "
    "serEntry_wholeSlice_checkpoint_fault: the "
    "checkpoint-chain form needing only the "
    "continuation fault checked) plus "
    "kernel-decided facts: the siteCensus count "
    "list over the packed whole text, visited "
    "bitmap and jump-edge list of the one hundred "
    "four decided executions, sitesBitmap of the "
    "visited list equalling that bitmap, and three "
    "further complete executions; whole-program "
    "model-to-ELF equivalence for the Memo "
    "acceptance rule is not proved -- one hundred "
    "four kernel-decided inputs agreeing exactly as "
    "recorded does not prove it for any other "
    "input, and characterizing faults in the model "
    "does not prove the model matches the ELF, the "
    "interpreter or Agave on any input",
    "what remains assumed is stated exactly: for a "
    "proper first-N slice, every pc of the "
    "whole-program trace at the stated fuel lies in "
    "the fpSlice_agreeAt_iff agreement set; fault "
    "characterization bounds a faulting trace "
    "against the whole text (below the slot count, "
    "or the final pcOutOfText fault pc) and the "
    "guard discharge bounds every non-guard-fault "
    "outcome, but neither shows any input's trace "
    "stays in a proper slice: the three decided "
    "traces start at head pc 282, leave the "
    "512-slot entrypoint slice [282, 794) at step "
    "4 (pc 803), two ending at last pc 322 and "
    "the truncated case faulting at last pc 3247, "
    "all with pc_max 7232 and avoiding the 7233 "
    "guard pc, so that "
    "slice covers only the prefix. For the "
    "whole-text slice, guard avoidance is necessary "
    "and sufficient for trajectory agreement and is "
    "discharged outright for every outcome except "
    "the guard pcOutOfText fault itself, where the "
    "slice provably diverges (it decodes its guard "
    "slot and can never produce that fault); there "
    "is no unconditional slot-count bound on trace "
    "pcs (a jump or call out of the text puts its "
    "target pc in the trace as the pcOutOfText "
    "fault pc), and running at a fuel boundary "
    "means fuel exhausted, not success",
    "visited means visited by these one hundred "
    "four executions and unvisited does not mean "
    "unreachable: no swept shape (every single "
    "codepoint U+0000-U+10FFFF as a zero-account "
    "memo, two-codepoint memos pairing every "
    "codepoint with 'a', a combining acute, a "
    "zero-width joiner, a regional indicator, an "
    "Indic consonant, a Hangul choseong, a "
    "prepend control or a keycap mark on either "
    "side, every one-, two- and three-byte memo, "
    "structured four-byte invalid-UTF-8 shapes, "
    "grapheme sequence triples and quadruples over "
    "a combining/control alphabet, memo lengths "
    "and patterns, invalid UTF-8 at digit-boundary "
    "positions, account counts, signer positions "
    "and counts, duplicate slots, flags, random "
    "and structured keys, owners, data lengths "
    "and alignment shifts, lamports and rent "
    "epochs, compact account slots over counts and "
    "data lengths, truncations, extensions, u64 "
    "field values and single-byte mutations of "
    "five base serializations, and coverage-guided "
    "mutation fuzzing of nineteen seed "
    "serializations) reached a new site, the "
    "unvisited 0xaf opcode sites 2985 / 2992 or a "
    "new abort site, and other account shapes, "
    "keys, memo contents and serializations may "
    "reach further sites, branch outcomes and "
    "syscall sites",
    "only two of the ELF's 67 abort call sites "
    "(1832 panic handler, 1834 allocation failure) "
    "and all five sol_log_ sites are visited by the "
    "one hundred four executions; the remaining "
    "abort sites are unvisited, not proved "
    "unreachable, and no theorem here states that "
    "every reachable abort or log site behaves as "
    "modelled; two decided cases halt at the exit "
    "pc 322 logging the escaped codepoints and "
    "reach no abort site, and the third faults "
    "with an unmapped read at pc 3247, the first "
    "non-abort fault among the one hundred four "
    "decided executions (the prior one hundred "
    "one are eighty-five exits and sixteen "
    "aborts), so the fault theorems are exercised "
    "by exactly one faulting decided case, of "
    "unmappedRead kind only; no decided case "
    "faults with any other fault kind, and the "
    "kernel chunk projection distinguishes only "
    "abort (faultTag 1) from every other fault "
    "(faultTag 2), not the twelve kinds "
    "individually",
    "the visited and edge unions are Python set "
    "arithmetic over the traces in the checked-in "
    "bridge receipts plus the three new cases, "
    "re-derived in tests, not one Lean theorem over "
    "one hundred four traces; each prior trace is "
    "tied to its kernel-decided chunks before "
    "counting (trace sha256 re-derives, chunk steps "
    "cover the trace, every packed trace segment "
    "re-derives from its trace segment, and "
    "packTrace is proved injective at base 8192 "
    "above every pc), and the new cases' traces are "
    "decided chunk by chunk in this leg, but the "
    "union step itself is exercised, not "
    "kernel-decided; the earlier census receipts "
    "remain snapshots over their sixty-five, "
    "seventy-one, seventy-four, seventy-seven, "
    "eighty, eighty-three, eighty-six, eighty-nine, "
    "ninety-two, ninety-five, ninety-eight and one "
    "hundred one executions and are not "
    "retroactively changed by this leg (this "
    "receipt is named in their later-receipt "
    "exclusions)",
    "the census decide is over literals: the packed "
    "whole text (Python-packed from the pinned "
    "fixture, hash-pinned, pages and packing "
    "re-derived in tests), the visited bitmap "
    "(kernel-decided to be sitesBitmap of the "
    "visited list, so its set bits are exactly that "
    "list by testBit_sitesBitmap) and the observed "
    "jump-edge list (547 distinct "
    "edges out of jump sites, of 3,598 "
    "distinct edges overall; the classification "
    "theorems tie an observed edge to trace "
    "adjacency when the edge list is a trace's "
    "traceEdges, but constructing the union edge "
    "list from one hundred four traces is "
    "Python-side); the per-case pc facts (head pc, "
    "last pc, pc_max, guard avoidance, all pcs "
    "below the slot count) are Python-derived from "
    "the decided traces and re-derived in tests, "
    "the fault theorems themselves are proved for "
    "every program and trace in the model and need "
    "no decide",
    "branch outcome classes are over the observed "
    "edges of these executions: both means both "
    "successors were observed at least once across "
    "the one hundred four traces, takenOnly / "
    "fallOnly mean only that successor was "
    "observed, noSuccessor would mean a visited "
    "jump site no trace continued from (none "
    "occurs); the movement from the one hundred "
    "one-execution census (both 163, taken only "
    "43, fallthrough only 91, unvisited 332) to "
    "one hundred four (both 165, taken "
    "only 43, fallthrough only "
    "89, unvisited 332) is Python-derived "
    "from the two unions and re-derived in tests "
    "-- the two codepoint cases each flip one "
    "fallthrough-only jump (4435 and 4423, taken "
    "successor 4401) and the truncated case moves "
    "nothing; the restriction theorems "
    "state the direction such movement can take in "
    "general, not these concrete counts",
    "the three new executions each pin one shape: "
    "the U+2B735 codepoint memo, the U+2B81E "
    "unassigned-codepoint memo and the truncated "
    "serialization faulting with an unmapped "
    "read; "
    "neighbouring shapes (U+2B734, U+2B736, "
    "U+2B81F, U+2B820 and the neighbouring "
    "truncations at 15, 17, 18 and 50 bytes) are "
    "interpreter-exercised only, and no theorem "
    "here states escape formatting or codepoint "
    "classification behaviour in general; the "
    "single-codepoint sweep that found the first "
    "two cases was exhaustive over U+0000-U+10FFFF "
    "for zero-account memos, so no other single "
    "codepoint flips a one-sided jump or reaches a "
    "new site in that shape, which is a swept "
    "fact about that shape, not a reachability "
    "proof for other shapes",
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
    if shape.startswith("trunc"):
        import validator as _validator
        cut = int(shape[len("trunc"):])
        buf = _validator.serialize_input(
            program_key, [], data)[:cut]
        return ss._run_case(
            loaded, program_key, (), (), data,
            chunked=chunked, accounts=[],
            buf_override=buf)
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


def fault_char_cases(elf):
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
    head pc (entry pc), last pc (outcome pc: the
    halting exit, or the fault pc), pc range, guard
    avoidance, every pc below the slot count,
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
        "faultTag_cases: fault kinds are exhaustive "
        "and mutually exclusive -- every fault's tag "
        "is below 12 and each tag value holds iff the "
        "fault has exactly that constructor form "
        "(pcOutOfText, unsupportedOpcode, "
        "unsupportedAlu, unsupportedJump, "
        "unknownSyscall, abort, callDepth, badJump, "
        "badCallx, unmappedRead, unmappedWrite, "
        "roWrite), so no fault is two kinds and none "
        "is a thirteenth (semantics model)",
        "outcome_fault_boundary and "
        "fOutcome_fault_boundary: the fault class, a "
        "carried fault value and the fault form are "
        "the same thing in both layers, with outcome "
        "pc and logs read off the fault state; "
        "non-fault is exactly running or halted, no "
        "fourth case (semantics model)",
        "step_fault_state_eq and "
        "fStep_fault_state_eq: a faulting step "
        "changes no state at all in either layer -- "
        "the fault outcome carries the pre-step state "
        "exactly, pc, logs, registers, stack, memory "
        "and return data included, in every "
        "instruction, load, store, call and syscall "
        "case (semantics model)",
        "runFuel_fault_last_step and "
        "runFastTraceFuel_fault_last_step: every "
        "faulting execution decomposes at its last "
        "step -- a running prefix of m < n steps "
        "reaches the state the fault carries, one "
        "step from there faults leaving it unchanged, "
        "trace length is m + 1 and the last trace pc "
        "is the fault pc, so a fault is always a "
        "single faulting step, never fuel exhaustion "
        "(semantics model)",
        "runFuel_fault_append_iff and "
        "runFastTraceFuel_fault_append_iff: across a "
        "fuel split a fault is in exactly one "
        "segment, the first segment already faults or "
        "it ends running and the continuation faults "
        "with the same fault and state; no fault is "
        "created or lost at the split (semantics "
        "model)",
        "runFuel_fault_stable and "
        "runFastTraceFuel_fault_stable: once reached, "
        "a fault is stable under any extra fuel -- "
        "same outcome, same trace, same fault pc and "
        "log sequence at every larger fuel bound "
        "(semantics model)",
        "runningCheckpoints_fault_iff: across an "
        "arbitrary running checkpoint chain the whole "
        "run faults iff the continuation faults, with "
        "the same fault and state; the chain prefix "
        "ends running (it contains no fault), its "
        "trace of length exactly the chain fuel "
        "prefixes the whole trace, and the whole "
        "fault pc and log sequence are the "
        "continuation's (semantics model)",
        "absOutcomeSim_fault_characterization and "
        "absSim_fault_trace_log: abstraction "
        "preserves the fault value and the fault "
        "state up to absState in both directions at "
        "every fuel under the destination bound, "
        "with pc, trace and logs identical and the "
        "fault class shared (semantics model)",
        "serEntry_wholeSlice_fault_characterization: "
        "at the serialized entry, a whole-program "
        "fault with any fault value other than the "
        "guard pcOutOfText fault is a fast fault and "
        "a whole-text-slice fault with the same "
        "value, slice outcome equal outright, traces "
        "and logs identical and the guard pc absent; "
        "the guard fault itself is the exact "
        "exception, where fast and whole-program "
        "fault at the guard pc, that pc is in the "
        "trace, and the slice outcome is not the "
        "whole-program outcome; equivalence for all "
        "inputs is not proved (semantics model)",
        "serEntry_wholeSlice_checkpoint_fault: an "
        "arbitrary fast checkpoint chain from the "
        "serialized entry whose continuation faults "
        "with a non-guard fault makes the whole "
        "fast, whole-program and whole-text-slice "
        "executions fault with the same fault value, "
        "traces and logs identical and the guard pc "
        "absent; only the continuation fault has to "
        "be checked (semantics model)",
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
                f"(faultTag "
                f"{1 if interp['fault'] == 'abort' else 2}) "
                f"at pc "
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
            "not being the guard fault, is "
            "discharged by the outcome alone; its "
            "prefix inside "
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
        "the two codepoint cases flipping the "
        "one-sided jumps at 4435 and 4423 to "
        "both-successors and the truncated case "
        "moving no census count; every visited pc is "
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
    cases = fault_char_cases(elf)
    data = census_data(elf, cases)
    diffs = differentials(elf, data)
    bounds = pc_bounds(cases, whole)
    kernel = ss.kernel_check(elf, whole, cases)
    overlay = sm.overlay_kernel_check(cases)
    census_kernel = sc.census_kernel_check(
        elf, data, generator="sbpf_fault_char.py")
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
        "kind": "memo-fault-char",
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
        "proved_note": "proved is the Lean fault "
                       "characterization (twelve fault "
                       "kinds exhaustive and exclusive "
                       "by tag, fault boundary in both "
                       "layers, a faulting step changes "
                       "no state, last-step "
                       "decomposition, fuel-split fault "
                       "in exactly one segment, fault "
                       "stability under extra fuel, "
                       "checkpoint-chain fault iff "
                       "continuation fault, abstraction "
                       "preserving fault value and "
                       "state, serialized-entry "
                       "whole-text fault "
                       "characterization with the guard "
                       "pcOutOfText fault the exact and "
                       "only exception, checkpoint "
                       "form) plus kernel-decided "
                       "facts: the siteCensus count "
                       "list over the packed whole "
                       "text, visited bitmap and "
                       "jump-edge list of the one "
                       "hundred four decided "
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
        "# Memo fault characterization over the "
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
        "two new executions flip one-sided jumps "
        "and the third faults with an unmapped "
        "read; "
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
        description="Build the Memo fault-char "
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
