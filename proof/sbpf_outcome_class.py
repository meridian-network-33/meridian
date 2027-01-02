"""Outcome classification: every execution outcome is
exactly one of running-at-fuel / halted / fault in
Lean, preserved across fuel splits, checkpoint
chains, the abstract/fast simulation and the
serialized-entry / entrypoint-slice correspondence,
three further Memo executions kernel decided (a
16-byte ASCII memo, a U+D7FF memo and a count-zeroed
one-account serialization, each flipping a distinct
one-sided conditional jump), census re-decided over
83 executions.

proof/Sbpf.lean gains OutcomeClass with outcomeClass
/ fOutcomeClass and composes them with the existing
composition and correspondence theorems:

  outcome_classification / fOutcome_classification
              trichotomy in both layers: the class is
              running iff the outcome is a running
              state, halted iff it is a halt with
              some value, fault iff it is a fault, so
              every outcome has exactly one of the
              three forms. Running at a fuel boundary
              means fuel exhausted, not success.
  outcomeClass_exclusive
              pairwise exclusivity stated directly:
              no outcome is both running and halted,
              both running and fault, or both halted
              and fault.
  runFuel_append_classification
              across a fuel split (runFuel_append):
              a running first segment hands the class
              to its continuation; a terminal first
              segment's outcome, class included, is
              final for any following fuel.
  runFastTraceFuel_append_classification
              fast-layer form, composing
              runFastTraceFuel_append_cases.
  runningCheckpoints_classification
              across an arbitrary fast checkpoint
              chain: the chain-fuel run ends in the
              running class and every continuation's
              class is the whole run's class.
  absOutcome_class / absOutcomeSim_class /
  absSim_outcome_class
              abstraction and the simulation relation
              preserve the class, at every fuel under
              the destination bound.
  serEntry_slice_outcome_class
              under the slice-agreement invariant P
              of serEntry_slice_execution (a
              hypothesis, not proved for a concrete
              slice), fast, slice and whole-program
              executions from the serialized entry
              states have the same class at every
              fuel.

Classification is a statement about the model: it
does not show any concrete input halts, faults or
runs, and it does not discharge P.

Differential search for this leg swept, against the
80-execution visited/edge union: compact
overlapping account slots on a count / data-length
grid (counts 50-900, data-length fields including
small, realloc-boundary and wrapped values, flag /
key / owner / lamport / rent / marker variants,
fine counts 630-710), well-formed account shapes
(signer and unsigned counts to 128, account data
lengths to 50,000, executable / owner / key /
lamport / rent variants, duplicates), memo data
(lengths to 1,000 at several widths, control and
escape characters, invalid UTF-8 patterns short and
repeated, sampled codepoints across all planes),
signer key patterns, and single-byte mutations plus
truncations of zero-account, one-signer,
one-account-with-data, two-account and duplicate
serializations. No swept shape reached a new site,
the unvisited 0xaf opcode sites 2985 / 2992, or a
new abort site: every abort still ended at pc 1832
(panic handler) or 1834 (allocation failure), the
two already visited of 67; unvisited does not mean
unreachable. What the search found is decided here,
each case flipping the taken successor of a distinct
one-sided conditional jump with no new site:

  zero-accounts-ascii-memo-16
              memo data is sixteen ASCII bytes,
              well-formed: 7,100 steps in 3 chunks,
              flipping the one-sided jump at 3267
              (taken successor 3240; the 15-byte
              memo does not flip it); model agrees.
  zero-accounts-d7ff-memo
              memo data is ed 9f bf (U+D7FF, the
              last codepoint below the surrogate
              range), well-formed: 15,470 steps in
              7 chunks, flipping the one-sided jump
              at 3320 (taken successor 3394); model
              agrees.
  count-zeroed-one-account
              a one-account serialization (unsigned
              account, data "abcd", memo "hi") with
              the account-count field zeroed, so the
              deserializer reads the instruction
              length and data out of the account
              slot bytes: 7,030 steps in 6 chunks of
              at most 1,250 (the 2,500-step first
              chunk decide OOM-kills under the memory
              ceiling),
              flipping the one-sided jump at 3264
              (taken successor 3267), logging
              invalid UTF-8 from byte 10350; model
              accepts "hi", agree false.

Census over 83 executions (80 prior + 3 new,
998,573 steps): 3,358 of 7,024 instruction starts
visited (47.8%, unchanged -- no new site),
conditional jumps both-successors 145 (from 142),
taken only 44, fallthrough only 108 (from 111),
unvisited 332; ja taken observed 85, unvisited
172; distinct edges 3,578 (from 3,575), jump edges
527. Census count list and visited bitmap
kernel-decided again over the new literals, same
three census mutants plus per-case packed/r0
mutants and chunk-boundary overlay mutants
rejected. Earlier census receipts are snapshots
over their 65 / 71 / 74 / 77 / 80 executions and
are not retroactively changed: this receipt is
named in their later-receipt exclusions, and this
leg's prior set is every bridge receipt except its
own, each trace tied to its decided chunks before
counting. The union is Python set arithmetic,
re-derived in tests, not one Lean theorem over 83
traces.

Labels, plainly: visited means visited by these 83
executions; unvisited does not mean unreachable
(the differential ring's U+FFFE memo flips the
one-sided jump at 4288 with no new site, and 0xaf
at 2985 / 2992 and 65 of 67 abort sites stay
unvisited under every swept shape). The
count-zeroed input is a malformed serialization no
validator transaction presents. Whole-program
model-to-ELF equivalence is not proved. Agreement
with Agave is not claimed.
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
import sbpf_whole_text as wt  # noqa: E402
import validator  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = "memo-outcome-class-2026-12-28.json"

NEW_THEOREMS = [
    "outcome_classification",
    "fOutcome_classification",
    "outcomeClass_exclusive",
    "runFuel_append_classification",
    "runFastTraceFuel_append_classification",
    "runningCheckpoints_classification",
    "absOutcome_class",
    "absOutcomeSim_class",
    "absSim_outcome_class",
    "serEntry_slice_outcome_class",
]

AXIOM_THEOREMS = [*es.AXIOM_THEOREMS, *NEW_THEOREMS]


def count_zeroed_buf(program_key, signer=False,
                     data=b"abcd"):
    """Malformed serialization: a well-formed
    one-account input (key 0x01 * 32, owner zero,
    lamports 1000000, writable, account data
    `data`, memo "hi") with the account-count field
    zeroed. The deserializer then reads the
    instruction-data length and bytes out of what
    was the account slot, so the memo the ELF
    validates is a long slice of the serialization
    itself, not "hi"."""
    account = {"key": bytes([1]) * 32,
               "owner": bytes(32),
               "lamports": 1000000, "data": data,
               "is_signer": signer,
               "is_writable": True,
               "executable": False, "rent_epoch": 0}
    buf = bytearray(validator.serialize_input(
        program_key, [account], b"hi"))
    assert buf[0] == 1
    buf[0] = 0
    return bytes(buf)


# (label, shape, data, account description). Shape
# "zero" is a well-formed zero-account serialization
# of the memo data; "count-zeroed" is
# count_zeroed_buf with memo data "hi" in the
# well-formed base it was mutated from.
CASES = [
    ("zero-accounts-ascii-memo-16",
     "zero", b"a" * 16,
     "zero accounts; memo data is sixteen ASCII "
     "\"a\" bytes"),
    ("zero-accounts-d7ff-memo",
     "zero", "퟿".encode(),
     "zero accounts; memo data is ed 9f bf, "
     "U+D7FF, the last codepoint below the "
     "surrogate range"),
    ("count-zeroed-one-account",
     "count-zeroed", b"hi",
     "one unsigned account slot (key 0x01 * 32, "
     "data \"abcd\") with the account-count field "
     "zeroed, so the instruction length and data "
     "are read out of the account slot bytes; "
     "memo data \"hi\" in the base serialization"),
]

# Interpreter-only ring: the neighbouring ASCII
# lengths (15 does not flip the jump at 3267, 17
# flips it like 16), the neighbouring codepoints
# U+D7FE / U+E000 around the surrogate range, the
# U+FFFE noncharacter memo (flips the one-sided
# jump at 4288, still not kernel decided), and the
# count-zeroed signer variant.
DIFFERENTIALS = [
    ("zero-accounts-ascii-memo-15",
     "zero", b"a" * 15,
     "zero accounts; memo data is fifteen ASCII "
     "\"a\" bytes"),
    ("zero-accounts-ascii-memo-17",
     "zero", b"a" * 17,
     "zero accounts; memo data is seventeen ASCII "
     "\"a\" bytes"),
    ("zero-accounts-d7fe-memo",
     "zero", "퟾".encode(),
     "zero accounts; memo data is U+D7FE"),
    ("zero-accounts-e000-memo",
     "zero", "".encode(),
     "zero accounts; memo data is U+E000, the "
     "first codepoint above the surrogate range"),
    ("zero-accounts-noncharacter-fffe",
     "zero", "￾".encode(),
     "zero accounts; memo data is the "
     "noncharacter U+FFFE (ef bf be)"),
    ("count-zeroed-one-signer",
     "count-zeroed-signer", b"hi",
     "one signer account slot with no account "
     "data and the account-count field zeroed; "
     "memo data \"hi\" in the base serialization"),
]

LIMITS = [
    "proved is the Lean outcome-classification step "
    "(outcome_classification and "
    "fOutcome_classification, trichotomy in both "
    "layers; outcomeClass_exclusive, pairwise "
    "exclusivity; runFuel_append_classification and "
    "runFastTraceFuel_append_classification, class "
    "across a fuel split in both layers; "
    "runningCheckpoints_classification, class "
    "across an arbitrary fast checkpoint chain; "
    "absOutcome_class, absOutcomeSim_class and "
    "absSim_outcome_class, class preserved by "
    "abstraction and the simulation at every fuel "
    "under the destination bound; "
    "serEntry_slice_outcome_class, fast, slice and "
    "whole-program executions from the serialized "
    "entry states sharing one class at every fuel "
    "under the slice-agreement invariant) plus "
    "kernel-decided facts: the siteCensus count "
    "list over the packed whole text, visited "
    "bitmap and jump-edge list of the eighty-three "
    "decided executions, sitesBitmap of the "
    "visited list equalling that bitmap, and three "
    "further complete executions; whole-program "
    "model-to-ELF equivalence for the Memo "
    "acceptance rule is not proved -- eighty-three "
    "kernel-decided inputs agreeing or disagreeing "
    "exactly as recorded does not prove it for any "
    "other input",
    "classification is about the model, not about "
    "any concrete input: the trichotomy says an "
    "outcome is exactly one of running at the fuel "
    "boundary (fuel exhausted, not success), halted "
    "or fault, and the preservation theorems say "
    "the class survives fuel splits, checkpoint "
    "chains, simulation and the serialized-entry / "
    "slice correspondence; none of them shows a "
    "given input halts, faults or keeps running, "
    "bounds the fuel a halt needs, or discharges "
    "the slice-agreement invariant P, which stays "
    "a hypothesis not proved for the concrete "
    "512-slot entrypoint slice or any other slice",
    "visited means visited by these eighty-three "
    "executions and unvisited does not mean "
    "unreachable: no swept shape (compact "
    "overlapping account slots on a count / "
    "data-length grid including wrapped and "
    "realloc-boundary values and flag variants, "
    "well-formed account counts and data lengths, "
    "memo lengths and widths, control / escape / "
    "invalid UTF-8 patterns, sampled codepoints "
    "across all planes, signer key patterns, "
    "single-byte mutations and truncations of five "
    "base serializations) reached a new site, the "
    "unvisited 0xaf opcode sites 2985 / 2992 or a "
    "new abort site, and other account shapes, "
    "keys, memo contents and serializations may "
    "reach further sites, branch outcomes and "
    "syscall sites; the differential ring's U+FFFE "
    "memo flips the one-sided jump at 4288 with "
    "no new site and stays interpreter-exercised "
    "only",
    "only two of the ELF's 67 abort call sites "
    "(1832 panic handler, 1834 allocation failure) "
    "and all five sol_log_ sites are visited by "
    "the eighty-three executions; the remaining "
    "abort sites are unvisited, not proved "
    "unreachable, and no theorem here states that "
    "every reachable abort or log site behaves as "
    "modelled; none of the three decided cases "
    "aborts -- all three halt at the exit pc 322, "
    "the count-zeroed case after logging invalid "
    "UTF-8",
    "the count-zeroed case is a malformed "
    "serialization a real runtime never presents: "
    "no validator transaction carries an "
    "account-count field that lies about the "
    "accounts present, and nothing here claims "
    "Agave agreement for these bytes; the "
    "acceptance model (no signers, valid memo "
    "\"hi\") accepts while the ELF logs invalid "
    "UTF-8 from byte 10350 of the serialization "
    "it re-reads as instruction data, recorded "
    "per case (agree false), a statement about "
    "the model's stated input domain, not about "
    "well-formed inputs",
    "the visited and edge unions are Python set "
    "arithmetic over the traces in the checked-in "
    "bridge receipts plus the three new cases, "
    "re-derived in tests, not one Lean theorem "
    "over eighty-three traces; each prior trace "
    "is tied to its kernel-decided chunks before "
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
    "seventy-seven and eighty executions and are "
    "not retroactively changed by this leg (this "
    "receipt is named in their later-receipt "
    "exclusions)",
    "the census decide is over literals: the "
    "packed whole text (Python-packed from the "
    "pinned fixture, hash-pinned, pages and "
    "packing re-derived in tests), the visited "
    "bitmap (kernel-decided to be sitesBitmap of "
    "the visited list, so its set bits are "
    "exactly that list by testBit_sitesBitmap) "
    "and the observed jump-edge list (527 "
    "distinct edges out of jump sites, of 3,578 "
    "distinct edges overall; the classification "
    "theorems tie an observed edge to trace "
    "adjacency when the edge list is a trace's "
    "traceEdges, but constructing the union edge "
    "list from eighty-three traces is Python-side)",
    "branch outcome classes are over the observed "
    "edges of these executions: both means both "
    "successors were observed at least once "
    "across the eighty-three traces, takenOnly / "
    "fallOnly mean only that successor was "
    "observed, noSuccessor would mean a visited "
    "jump site no trace continued from (none "
    "occurs); the movement from the "
    "eighty-execution census (both 142, taken "
    "only 44, fallthrough only 111, unvisited "
    "332) to eighty-three (both 145, taken only "
    "44, fallthrough only 108, unvisited 332) is "
    "Python-derived from the two unions and "
    "re-derived in tests -- each new case flips "
    "exactly one fallthrough-only jump (3267, "
    "3320, 3264) to both-successors and visits "
    "no new site, so the visited count is "
    "unchanged; the restriction theorems state "
    "the direction such movement can take in "
    "general, not these concrete counts",
    "the three new executions each pin one shape: "
    "the sixteen-byte ASCII memo, the U+D7FF "
    "memo and the count-zeroed one-account "
    "serialization; neighbouring shapes (fifteen- "
    "and seventeen-byte ASCII memos, U+D7FE, "
    "U+E000 and U+FFFE memos, the count-zeroed "
    "signer variant) are interpreter-exercised "
    "only, and no theorem here states UTF-8 "
    "validation, escape formatting or deserializer "
    "behaviour in general",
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
    "this build used is recorded in kernel_check, "
    "and a one-worker build under the memory "
    "ceiling decides the same fragments) against "
    "a content-hash-keyed olean cache "
    "(a changed Sbpf.lean hash is never reused; "
    "no incremental chunk caching); the census "
    "decide runs as eight segment decides in one "
    "process joined by siteCensus_segments (the "
    "whole-list decide peaks above the memory "
    "ceiling and is OOM-killed); a fragment "
    "process killed silently (nonzero exit, no "
    "output -- an OOM kill, never a decide "
    "verdict, which always prints) is retried up "
    "to three attempts with the count recorded "
    "per chunk, boundary and mutant in the "
    "receipt; recorded seconds are wall time on "
    "the build machine, not a bound",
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
    if shape == "count-zeroed":
        # Smaller chunks: the 2,500-step first-chunk
        # decide OOM-kills under the memory ceiling
        # (silent kill on every retry); 1,250-step
        # chunks decide cleanly, recorded on the row.
        return ss._run_case(
            loaded, program_key, (), (), data,
            chunked=chunked, chunk_steps=1250,
            buf_override=count_zeroed_buf(program_key))
    if shape == "count-zeroed-signer":
        return ss._run_case(
            loaded, program_key, (), (), data,
            chunked=chunked,
            buf_override=count_zeroed_buf(
                program_key, signer=True, data=b""))
    raise ValueError(f"unknown shape {shape!r}")


def class_cases(elf):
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
    """Every previously kernel-decided case: all
    bridge receipts except this leg's own (the site
    census, deserialization, census-push,
    serialized-entry, census-abort and
    entrypoint-slice receipts included), each trace
    tied to its decided chunks."""
    return sc.prior_cases(receipts_dir,
                          exclude={OWN_RECEIPT,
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


def _proved(cases, data, kernel):
    c = data
    cond = c["conditional_jump_outcomes"]
    ja = c["ja_outcomes"]
    call = c["call_rows"]
    before = c["prior_census"]
    bcond = before["conditional_jump_outcomes"]
    proved = [
        "outcome_classification, "
        "fOutcome_classification and "
        "outcomeClass_exclusive: every semantics "
        "and fast outcome is exactly one of running "
        "(fuel exhausted at the boundary, not "
        "success), halted with some value, or fault "
        "-- the class iff statements give "
        "exhaustiveness and the pairwise negations "
        "give exclusivity (semantics model)",
        "runFuel_append_classification and "
        "runFastTraceFuel_append_classification: "
        "across a fuel split in either layer, a "
        "running first segment hands the whole "
        "run's class to its continuation and a "
        "terminal first segment's outcome is final "
        "for any following fuel (semantics model)",
        "runningCheckpoints_classification: across "
        "an arbitrary fast checkpoint chain the "
        "chain-fuel run ends in the running class "
        "and every continuation's class is the "
        "whole run's class (semantics model)",
        "absOutcome_class, absOutcomeSim_class and "
        "absSim_outcome_class: abstraction and the "
        "simulation relation preserve the class, "
        "so under the destination bound related "
        "entry states give fast and semantics "
        "executions of the same class at every "
        "fuel (semantics model)",
        "serEntry_slice_outcome_class: under the "
        "slice-agreement invariant P (a hypothesis, "
        "not proved for a concrete slice), at "
        "every fuel the fast execution from the "
        "fast serialized entry state, the slice "
        "execution and the whole-program semantics "
        "execution from the serialized entry state "
        "all have the same outcome class "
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
        "each flipping one fallthrough-only "
        "conditional jump to both-successors and "
        "visiting no new site; every visited pc is "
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
    cases = class_cases(elf)
    data = census_data(elf, cases)
    diffs = differentials(elf, data)
    kernel = ss.kernel_check(elf, whole, cases)
    overlay = sm.overlay_kernel_check(cases)
    census_kernel = sc.census_kernel_check(
        elf, data, generator="sbpf_outcome_class.py")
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
    # The two well-formed memo cases agree with the
    # acceptance model; the malformed count-zeroed
    # case disagrees by design (model accepts "hi",
    # ELF logs invalid UTF-8).
    agree_pattern = [case["agree"] for case in cases] \
        == [True, True, False]
    proved = _proved(cases, data, kernel) if (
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
        "kind": "memo-outcome-class",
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
        "proved_note": "proved is the Lean outcome "
                       "classification (trichotomy and "
                       "exclusivity in both layers, "
                       "class preserved across fuel "
                       "splits, arbitrary checkpoint "
                       "chains, the abstract/fast "
                       "simulation and the "
                       "serialized-entry / "
                       "entrypoint-slice "
                       "correspondence under its "
                       "slice-agreement invariant) "
                       "plus kernel-decided facts: "
                       "the siteCensus count list "
                       "over the packed whole text, "
                       "visited bitmap and jump-edge "
                       "list of the eighty-three "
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
            + "; chunk-boundary overlay mutants "
            "(each case's last chunk boundary): "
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
        "# Memo outcome classification over the "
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
        description="Build the Memo outcome-class "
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
