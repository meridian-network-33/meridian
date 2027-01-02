"""Halted outcome characterized exactly, outcome
trichotomy composed with the guard dichotomy,
three further Memo executions kernel decided,
census re-decided over 110 executions.

proof/Sbpf.lean characterizes the halted class
(the terminal class iterations 36/43/44 left
uncharacterized: outcome classification, fault
characterization, guard fault exact) exactly,
and composes the trichotomy with the guard
dichotomy at the serialized entry:

  outcome_halted_boundary /
  fOutcome_halted_boundary
              halted class iff halted form carrying
              its value, no fault, outcome pc and
              logs of the halt state; non-halted is
              exactly running or fault, both layers.
  step_halted_iff / fStep_halted_iff
              a step halts iff it steps an exit
              instruction with an empty call stack,
              halting with r0 in the unchanged
              state, in both layers. No other
              instruction, load, store, call or
              syscall halts; exit with a frame
              returns instead.
  runFuel_halted_last_step /
  runFastTraceFuel_halted_last_step
              last-step decomposition: a running
              prefix of m < n steps reaches the
              halt state, one exit step halts
              there, that state is stack-empty with
              the halt value in r0 and exit at its
              pc, trace is prefix trace plus the
              exit pc, length m + 1, last pc the
              exit pc.
  runFuel_halted_append_iff / runFuel_halted_stable
  runFastTraceFuel_halted_append_iff /
  runFastTraceFuel_halted_stable
              a halt across a fuel split is in
              exactly one segment, and once reached
              is stable under any extra fuel:
              outcome, trace, halt value, exit pc
              and logs unchanged, both layers.
  runningCheckpoints_halted_iff
              across an arbitrary running checkpoint
              chain the whole run halts iff the
              continuation halts, same value and
              state, chain trace (length ms.sum) a
              prefix, halt value / logs / pc the
              continuation's.
  absOutcomeSim_halted_characterization
              related outcomes: fast halt iff
              semantics halt with the same value in
              the abstracted state; halt value,
              fault absence, pc and logs agree.
  absSim_halted_trace_log
              at every fuel under the destination
              bound, fast halts with r iff semantics
              halts with r in the abstracted state,
              traces identical, halt value / exit pc
              / logs agree in the halt case, halted
              class shared.
  serEntry_wholeSlice_halted_characterization
              at the serialized entry a whole-program
              halt is unconditionally in the non-guard
              branch: fast and whole-text-slice halt
              with the same value (slice outcome
              equals whole outcome outright), traces
              and logs identical, guard pc absent,
              halt state stack-empty with r in r0 and
              exit at its pc, no fault carried. No
              trace hypothesis beyond the halt.
  serEntry_wholeSlice_checkpoint_halted
              checkpoint form: only the continuation
              halt is checked; whole fast, whole-
              program and slice halt together at
              total fuel, guard pc absent.
  serEntry_outcome_trichotomy_guard
              trichotomy composed with the guard
              dichotomy: whole-program outcome is
              running, halted, a non-guard fault, or
              the guard fault; the first three
              correspond across fast / slice / whole
              outright with guard pc absent, the
              guard fault is the exact and only
              divergence (slice outcome differs,
              guard pc in trace). No trace or
              outcome hypothesis remains.

What remains assumed, plainly: for a proper
slice, that every in-text pc of the trace lies
in [base, base + N); no theorem here shows a
trace stays in a proper slice (the decided
traces leave the 512-slot entrypoint slice at
step 4, pc 803, head pc 282, pc_max 7232, guard
pc 7233 not in trace). The whole-text statement
is unconditional only as the trichotomy/guard
composition above; the guard fault remains the
exact divergence. This characterizes halts in
the model; it does not prove the model matches
the ELF, the interpreter or Agave on any input,
unvisited does not mean unreachable: opcode 0xaf
at 2985 / 2992 and 65 of 67 abort sites stay
unvisited under every swept shape. Whole-program
equivalence is not proved. Agreement with Agave
is not claimed.

Differential search for this leg swept, against
the 107-execution visited/edge union, emoji
sequence shapes (ZWJ family and pair, rainbow
flag, person-technologist, regional-indicator
flag pair and single, skin-tone modifier, heart
plus variation selector, keycap hash, tag flag)
and script shapes (Arabic, Hebrew and Thai
combining words and their neighbours below),
each interpreter-run with the model agreeing;
none flipped a one-sided conditional jump,
reached a new site, the unvisited 0xaf opcode
sites 2985 / 2992, or a new abort site, and
every one halted at the exit pc 322. Earlier
legs' exhaustive sweeps against the 104-execution
union are recorded in the guard-fault receipt.
Unvisited does not mean unreachable. The three
cases decided here are new script-shape memos,
each halting, each with no new site:

  zero-accounts-arabic-word
              memo U+0645 U+0631 U+062D U+0628
              U+0627 (10 bytes), logged as-is:
              6,569 steps, model agrees.
  zero-accounts-hebrew-word
              memo U+05E9 U+05DC U+05D5 U+05DD
              (8 bytes), logged as-is: 4,476
              steps, model agrees.
  zero-accounts-thai-combining
              memo U+0E01 U+0E34 U+0E49 (9 bytes),
              logged with both marks escaped:
              8,087 steps, model agrees.

Census over 110 executions (107 prior + 3 new):
3,358 of 7,024 instruction starts visited
(47.8%, unchanged -- no new site), conditional
jumps both-successors 165, taken only 43,
fallthrough only 89, unvisited 332 (all
unchanged); distinct edges and jump edges as
recorded in the receipt. Census count list and
visited bitmap kernel-decided again over the
new literals, same three census mutants plus
per-case packed/r0 mutants rejected. Earlier
census receipts are snapshots over their 65 /
71 / 74 / 77 / 80 / 83 / 86 / 89 / 92 / 95 / 98
/ 101 / 104 / 107 executions and are not
retroactively changed: this receipt is named in
their later-receipt exclusions, and this leg's
prior set is every bridge receipt except its
own, each trace tied to its decided chunks
before counting. The union is Python set
arithmetic, re-derived in tests, not one Lean
theorem over 110 traces.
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
import sbpf_guard_fault as gf  # noqa: E402
import sbpf_signed as ss  # noqa: E402
import sbpf_signer_matrix as sm  # noqa: E402
import sbpf_site_census as sc  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = "memo-halted-char-2026-12-28.json"

NEW_THEOREMS = [
    "outcome_halted_boundary",
    "fOutcome_halted_boundary",
    "step_halted_iff",
    "fStep_halted_iff",
    "runFuel_halted_last_step",
    "runFastTraceFuel_halted_last_step",
    "runFuel_halted_append_iff",
    "runFuel_halted_stable",
    "runFastTraceFuel_halted_append_iff",
    "runFastTraceFuel_halted_stable",
    "runningCheckpoints_halted_iff",
    "absOutcomeSim_halted_characterization",
    "absSim_halted_trace_log",
    "serEntry_wholeSlice_halted_characterization",
    "serEntry_wholeSlice_checkpoint_halted",
    "serEntry_outcome_trichotomy_guard",
]

AXIOM_THEOREMS = [*gf.AXIOM_THEOREMS, *NEW_THEOREMS]


# (label, shape, data, account description). Shape
# "zero" is a well-formed zero-account serialization
# of the memo data; "trunc<N>" is that serialization
# truncated to its first N bytes.
CASES = [
    ("zero-accounts-arabic-word",
     "zero",
     "\u0645\u0631\u062d\u0628\u0627".encode(),
     "zero accounts; memo data is the Arabic word "
     "U+0645 U+0631 U+062D U+0628 U+0627"),
    ("zero-accounts-hebrew-word",
     "zero",
     "\u05e9\u05dc\u05d5\u05dd".encode(),
     "zero accounts; memo data is the Hebrew word "
     "U+05E9 U+05DC U+05D5 U+05DD"),
    ("zero-accounts-thai-combining",
     "zero", "\u0e01\u0e34\u0e49".encode(),
     "zero accounts; memo data is U+0E01 plus "
     "combining marks U+0E34 U+0E49"),
]

# Interpreter-only ring: neighbouring shapes
# (single Arabic / Hebrew letters, Arabic letter
# plus Arabic-Indic digit, Hebrew word plus
# punctuation, Thai base alone and with one
# mark), none reaching a new site.
DIFFERENTIALS = [
    ("zero-accounts-arabic-one",
     "zero", "\u0645".encode(),
     "zero accounts; memo data is U+0645"),
    ("zero-accounts-hebrew-one",
     "zero", "\u05e9".encode(),
     "zero accounts; memo data is U+05E9"),
    ("zero-accounts-arabic-digit",
     "zero", "\u0645\u0661".encode(),
     "zero accounts; memo data is U+0645 U+0661"),
    ("zero-accounts-hebrew-punct",
     "zero",
     "\u05e9\u05dc\u05d5\u05dd!".encode(),
     "zero accounts; memo data is the Hebrew word "
     "plus '!'"),
    ("zero-accounts-thai-base",
     "zero", "\u0e01".encode(),
     "zero accounts; memo data is U+0E01"),
    ("zero-accounts-thai-one-mark",
     "zero", "\u0e01\u0e34".encode(),
     "zero accounts; memo data is U+0E01 U+0E34"),
]

AGREE_PATTERN = [True, True, True]

LIMITS = [
    "proved is the Lean halted characterization "
    "(outcome_halted_boundary and "
    "fOutcome_halted_boundary: halted class iff "
    "halted form carrying its value, no fault, "
    "outcome pc and logs of the halt state, "
    "non-halted exactly running or fault; "
    "step_halted_iff and fStep_halted_iff: a step "
    "halts iff exit instruction with empty call "
    "stack, halt value r0, state unchanged, both "
    "layers; runFuel_halted_last_step and "
    "runFastTraceFuel_halted_last_step: running "
    "prefix then one exit step, halt state "
    "stack-empty with r in r0, trace prefix plus "
    "exit pc; runFuel_halted_append_iff, "
    "runFuel_halted_stable and fast forms: halt "
    "in exactly one fuel segment and stable "
    "under extra fuel; runningCheckpoints_"
    "halted_iff: chain halt iff continuation "
    "halt; absOutcomeSim_halted_characterization "
    "and absSim_halted_trace_log: abstraction "
    "preserves halt value and state; "
    "serEntry_wholeSlice_halted_"
    "characterization and serEntry_wholeSlice_"
    "checkpoint_halted: serialized-entry halt "
    "corresponds across fast, whole program and "
    "whole-text slice outright with guard pc "
    "absent, no trace hypothesis beyond the "
    "halt; serEntry_outcome_trichotomy_guard: "
    "running / halted / non-guard fault "
    "correspond outright, guard fault the exact "
    "and only divergence) plus kernel-decided "
    "facts: the siteCensus count list over the "
    "packed whole text, visited bitmap and "
    "jump-edge list of the one hundred ten "
    "decided executions, sitesBitmap of the "
    "visited list equalling that bitmap, and "
    "three further complete executions; "
    "whole-program model-to-ELF equivalence for "
    "the Memo acceptance rule is not proved -- "
    "one hundred ten kernel-decided inputs "
    "agreeing exactly as recorded does not prove "
    "it for any other input, and characterizing "
    "halts in the model does not prove the model "
    "matches the ELF, the interpreter or Agave "
    "on any input",
    "what remains assumed is stated exactly: for "
    "a proper slice, every in-text pc of the "
    "whole-program trace at the stated fuel lies "
    "in [base, base + N); the halt "
    "characterization needs no such bound for "
    "the whole-text slice (a halt is never the "
    "guard fault, so it takes the non-guard "
    "branch outright), but no theorem here shows "
    "any input's trace stays in a proper slice: "
    "the three decided traces start at head pc "
    "282, leave the 512-slot entrypoint slice "
    "[282, 794) at step 4 (pc 803), end at last "
    "pc 322 with pc_max 7232 and avoid the 7233 "
    "guard pc, so that slice covers only the "
    "prefix. For the whole-text slice the "
    "statement is unconditional only as the "
    "trichotomy/guard composition: running, "
    "halted and non-guard-fault outcomes "
    "correspond outright, the guard fault itself "
    "is the exact divergence (the slice decodes "
    "its guard slot and can never produce that "
    "fault); no decided case guard-faults, so "
    "the divergence branch is proved in the "
    "model but not exercised by a decided "
    "execution, and running at a fuel boundary "
    "means fuel exhausted, not success",
    "visited means visited by these one hundred "
    "ten executions and unvisited does not mean "
    "unreachable: no shape swept this leg "
    "(emoji sequences: ZWJ family and pair, "
    "rainbow flag, person-technologist, "
    "regional-indicator flag pair and single, "
    "skin-tone modifier, heart plus variation "
    "selector, keycap hash, tag flag; script "
    "shapes: Arabic, Hebrew and Thai combining "
    "words and neighbours, all swept against "
    "the 107-execution union, each halting at "
    "exit pc 322 with the model agreeing) "
    "flipped a one-sided conditional jump, "
    "reached a new site, the unvisited 0xaf "
    "opcode sites 2985 / 2992 or a new abort "
    "site, and earlier legs' exhaustive sweeps "
    "against the 104-execution union (recorded "
    "in the guard-fault receipt) found none "
    "either; other account shapes, keys, memo "
    "contents and serializations may reach "
    "further sites, branch outcomes and syscall "
    "sites",
    "only two of the ELF's 67 abort call sites "
    "(1832 panic handler, 1834 allocation "
    "failure) and all five sol_log_ sites are "
    "visited by the one hundred ten executions; "
    "the remaining abort sites are unvisited, "
    "not proved unreachable, and no theorem "
    "here states that every reachable abort or "
    "log site behaves as modelled; the three "
    "decided cases halt at the exit pc 322 "
    "logging the script memos and reach no abort "
    "site",
    "the visited and edge unions are Python set "
    "arithmetic over the traces in the "
    "checked-in bridge receipts plus the three "
    "new cases, re-derived in tests, not one "
    "Lean theorem over one hundred ten traces; "
    "each prior trace is tied to its "
    "kernel-decided chunks before counting "
    "(trace sha256 re-derives, chunk steps "
    "cover the trace, every packed trace "
    "segment re-derives from its trace segment, "
    "and packTrace is proved injective at base "
    "8192 above every pc), and the new cases' "
    "traces are decided chunk by chunk in this "
    "leg, but the union step itself is "
    "exercised, not kernel-decided; the earlier "
    "census receipts remain snapshots over their "
    "sixty-five, seventy-one, seventy-four, "
    "seventy-seven, eighty, eighty-three, "
    "eighty-six, eighty-nine, ninety-two, "
    "ninety-five, ninety-eight, one hundred "
    "one, one hundred four and one hundred "
    "seven executions and are not retroactively "
    "changed by this leg (this receipt is named "
    "in their later-receipt exclusions)",
    "the census decide is over literals: the "
    "packed whole text (Python-packed from the "
    "pinned fixture, hash-pinned, pages and "
    "packing re-derived in tests), the visited "
    "bitmap (kernel-decided to be sitesBitmap "
    "of the visited list, so its set bits are "
    "exactly that list by testBit_sitesBitmap) "
    "and the observed jump-edge list (547 "
    "distinct edges out of jump sites, of 3,598 "
    "distinct edges overall, unchanged from the "
    "107-execution census; the classification "
    "theorems tie an observed edge to trace "
    "adjacency when the edge list is a trace's "
    "traceEdges, but constructing the union "
    "edge list from one hundred ten traces is "
    "Python-side); the per-case pc facts (head "
    "pc, last pc, pc_max, guard avoidance, all "
    "pcs below the slot count) are "
    "Python-derived from the decided traces and "
    "re-derived in tests, the halted theorems "
    "themselves are proved for every program "
    "and trace in the model and need no decide",
    "branch outcome classes are over the "
    "observed edges of these executions: both "
    "means both successors were observed at "
    "least once across the one hundred ten "
    "traces, takenOnly / fallOnly mean only "
    "that successor was observed, noSuccessor "
    "would mean a visited jump site no trace "
    "continued from (none occurs); the movement "
    "from the one hundred seven-execution "
    "census (both 165, taken only 43, "
    "fallthrough only 89, unvisited 332) to one "
    "hundred ten is none: the three script "
    "cases move no census count, Python-derived "
    "from the two unions and re-derived in "
    "tests; the restriction theorems state the "
    "direction such movement can take in "
    "general, not these concrete counts",
    "the three new executions each pin one "
    "shape: the Arabic-word memo, the "
    "Hebrew-word memo and the Thai-combining "
    "memo, each halting at the exit pc; "
    "neighbouring shapes (single Arabic / "
    "Hebrew letters, Arabic letter plus "
    "Arabic-Indic digit, Hebrew word plus "
    "punctuation, Thai base alone and with one "
    "mark) and the swept emoji sequences are "
    "interpreter-exercised only, and no theorem "
    "here states script, grapheme or escape "
    "formatting behaviour in general; the "
    "sweeps above are swept facts about those "
    "shapes, not reachability proofs for other "
    "shapes",
    "the opcode-level census is Python-derived "
    "from the decoded starts and re-derived in "
    "tests; the kernel-decided census is at "
    "instruction-kind level, not opcode level, "
    "and opcode 0xaf (sites 2985 / 2992) remains "
    "the one unvisited opcode",
    "each execution chunk, the census decide, "
    "the bitmap decide and the mutants run in "
    "their own Lean process in a bounded pool "
    "(two workers by default; the worker count "
    "this build used is recorded in "
    "kernel_check, and a one-worker build under "
    "the memory ceiling decides the same "
    "fragments) against a content-hash-keyed "
    "olean cache (a changed Sbpf.lean hash is "
    "never reused; no incremental chunk "
    "caching); the census decide runs as eight "
    "segment decides in one process joined by "
    "siteCensus_segments (the whole-list decide "
    "peaks above the memory ceiling and is "
    "OOM-killed); a fragment process killed "
    "silently (nonzero exit, no output -- an "
    "OOM kill, never a decide verdict, which "
    "always prints) is retried up to three "
    "attempts with the count recorded per "
    "chunk, boundary and mutant in the receipt; "
    "recorded seconds are wall time on the "
    "build machine, not a bound",
    "the serialized inputs are the bridge "
    "fixture, not validator transactions; "
    "LiteSVM/Agave agreement for these shapes "
    "is not re-run here, and how a real "
    "transaction's account metas merge into "
    "this serialization is outside the decided "
    "facts",
    "agreement with Agave is not claimed; "
    "compute-unit and heap limits, CPI and "
    "every input not run are unchecked",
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


def halted_char_cases(elf):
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
        "outcome_halted_boundary and "
        "fOutcome_halted_boundary: the halted "
        "class iff the halted form carrying its "
        "value, no fault carried, outcome pc and "
        "logs of the halt state; non-halted is "
        "exactly running or fault, in both layers "
        "(semantics model)",
        "step_halted_iff and fStep_halted_iff: a "
        "step halts iff it steps an exit "
        "instruction with an empty call stack, "
        "halting with r0 in the unchanged state, "
        "in both layers; no other instruction, "
        "load, store, call or syscall halts, and "
        "exit with a frame returns instead "
        "(semantics model)",
        "runFuel_halted_last_step and "
        "runFastTraceFuel_halted_last_step: every "
        "halting execution decomposes at its last "
        "step -- running prefix of m < n steps, "
        "one exit step from the halt state, that "
        "state stack-empty with the halt value "
        "in r0 and exit at its pc, trace the "
        "prefix trace plus the exit pc of length "
        "m + 1 with last pc the exit pc "
        "(semantics model)",
        "runFuel_halted_append_iff, "
        "runFuel_halted_stable, "
        "runFastTraceFuel_halted_append_iff and "
        "runFastTraceFuel_halted_stable: a halt "
        "across a fuel split is in exactly one "
        "segment, and once reached is stable "
        "under any extra fuel, outcome, trace, "
        "halt value, exit pc and logs unchanged, "
        "in both layers (semantics model)",
        "runningCheckpoints_halted_iff: across "
        "an arbitrary running checkpoint chain "
        "the whole run halts iff the continuation "
        "halts, same value and state, chain trace "
        "of length ms.sum a prefix, halt value, "
        "logs and pc the continuation's "
        "(semantics model)",
        "absOutcomeSim_halted_characterization "
        "and absSim_halted_trace_log: abstraction "
        "preserves the halt value and halt state "
        "up to absState at every fuel under the "
        "destination bound, traces identical, "
        "halt value, exit pc and logs agreeing "
        "in the halt case, halted class shared "
        "(semantics model)",
        "serEntry_wholeSlice_halted_"
        "characterization: at the serialized "
        "entry a whole-program halt is "
        "unconditionally in the non-guard branch "
        "-- fast and whole-text-slice halt with "
        "the same value, slice outcome equal to "
        "the whole outcome outright, traces and "
        "logs identical, guard pc absent, halt "
        "state stack-empty with r in r0 and exit "
        "at its pc, no fault carried; no trace "
        "hypothesis beyond the halt (semantics "
        "model)",
        "serEntry_wholeSlice_checkpoint_halted: "
        "across an arbitrary running checkpoint "
        "chain from the serialized entry only the "
        "continuation halt is checked; whole "
        "fast, whole-program and whole-text-slice "
        "executions halt together at total fuel "
        "with the guard pc absent (semantics "
        "model)",
        "serEntry_outcome_trichotomy_guard: the "
        "outcome trichotomy composed with the "
        "guard dichotomy at the serialized entry "
        "-- running, halted and non-guard-fault "
        "outcomes correspond across fast, slice "
        "and whole outright with the guard pc "
        "absent, and the guard fault is the "
        "exact and only divergence; equivalence "
        "for all inputs is not proved (semantics "
        "model)",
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
            "whole-text slice statement takes its "
            "non-guard branch for this decided "
            "trace, the outcome not being the "
            "guard fault; its "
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
        "the three script cases moving no "
        "census count; every visited pc is "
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
    cases = halted_char_cases(elf)
    data = census_data(elf, cases)
    diffs = differentials(elf, data)
    bounds = pc_bounds(cases, whole)
    kernel = ss.kernel_check(elf, whole, cases)
    overlay = sm.overlay_kernel_check(cases)
    census_kernel = sc.census_kernel_check(
        elf, data, generator="sbpf_guard_fault.py")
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
        "kind": "memo-halted-char",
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
        "proved_note": "proved is the Lean halted "
                       "characterization (halted "
                       "boundary in both layers, step "
                       "halts iff top-level exit, "
                       "last-step decomposition, "
                       "fuel-split halt in exactly "
                       "one segment, halt stability "
                       "under extra fuel, checkpoint-"
                       "chain halt iff continuation "
                       "halt, abstraction preserving "
                       "halt value and state, "
                       "serialized-entry whole-text "
                       "halt characterization with no "
                       "trace hypothesis beyond the "
                       "halt, checkpoint form, outcome "
                       "trichotomy composed with the "
                       "guard dichotomy) plus kernel-"
                       "decided facts: the siteCensus "
                       "count list over the packed "
                       "whole text, visited bitmap "
                       "and jump-edge list of the one "
                       "hundred ten decided "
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
        "# Memo halted characterization over the "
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
        "three new script executions visit no "
        "new site and move no census count). "
        "Visited is not "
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
        description="Build the Memo halted-char "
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
