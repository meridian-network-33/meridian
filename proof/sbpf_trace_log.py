"""Trace/log correspondence under serialized entry:
the pc trace and the sol_log_ sequence of a
well-formed serialized entry are identical in the
fast layer, the whole-program semantics layer, the
entrypoint slice (under its slice-agreement
invariant) and the direct entry state over the
serialized buffer, three further Memo executions
kernel decided (a U+0800 memo, a U+FFFE memo and a
signed single-quote memo, each flipping a distinct
one-sided conditional jump), census re-decided over
86 executions.

proof/Sbpf.lean gains outcomeLogs / fOutcomeLogs and
composes the serialized-entry correspondences with
the sol_log_ characterization:

  outcomeLogs_absOutcome / absOutcomeSim_logs
              abstraction and the simulation relation
              preserve the exact log sequence, in any
              outcome class.
  traceFuel_log_call_cases
              at a sol_log_ call site, either the
              r1/r2 range is readable: exactly the
              snapshot is appended (length r2), pc
              advances by one, and every continuation
              run/trace is the post-log run/trace with
              the log pc prepended; or it is
              unreadable: every positive-fuel run
              faults unmappedRead in place, trace
              exactly the log pc, log sequence
              unchanged. No third shape.
  serEntry_trace_log_correspondence
              well-formed serialized entries (WF,
              counts below 2^64, 32-byte program id)
              under the destination bound: buffer
              deserializes to the triple and at every
              fuel fast, whole-program and direct
              entry executions have identical traces
              and identical sol_log_ sequences.
  serEntry_slice_trace_log_correspondence
              the same across the entrypoint slice
              under the slice-agreement invariant P
              of serEntry_slice_execution (a
              hypothesis, not proved for a concrete
              slice).
  serEntry_of_buffer_trace_log
              buffer form under the stronger
              hypothesis stated exactly: the buffer
              deserializes to the triple AND is
              byte-for-byte serializeInput of it.
              Deserialization alone does not suffice
              (pad/realloc bytes unchecked, flags
              nonzero-is-true), so a merely
              deserializing buffer's trace/log
              sequence is not claimed.
  serEntry_slice_checkpoint_trace_log
              checkpoint form: a fast checkpoint
              chain from the fast serialized entry
              ends with the slice execution's log
              sequence over the chain fuel, longer
              slice traces take to the chain trace,
              and continuations share the fast log
              sequence, under P.

Trace/log correspondence between Lean layers is not
model-to-ELF equivalence and does not discharge P.

Differential search for this leg swept, against the
83-execution visited/edge union: memo data (ASCII
lengths 0-64, every single byte and doubled byte,
sampled codepoints across planes with neighbours,
invalid UTF-8 patterns) under zero accounts and one
signer, account counts and signer/unsigned mixes,
account data lengths, flag/key/owner/lamport/rent
variants, and single-byte mutations at
sampled offsets plus truncations and count-field
rewrites of zero-account,
signer and unsigned-with-data serializations. No
swept shape reached a new site, the unvisited 0xaf
opcode sites 2985 / 2992, or a new abort site: every
abort still ended at pc 1832 (panic handler) or
1834 (allocation failure), the two already visited
of 67; unvisited does not mean unreachable. What
the search found is decided here, each case flipping
a distinct one-sided conditional jump to
both-successors with no new site:

  zero-accounts-u0800-memo
              memo data is e0 a0 80 (U+0800, the
              first three-byte codepoint),
              well-formed: 2,543 steps in 2 chunks,
              flipping the one-sided jump at 3338
              (taken successor 3394), one sol_log_
              line; model agrees.
  zero-accounts-noncharacter-fffe
              memo data is ef bf be (U+FFFE
              noncharacter), well-formed: 2,696
              steps in 2 chunks, flipping the
              one-sided jump at 4288 (fallthrough
              successor 4289; taken 4282 was already
              observed), one sol_log_ line;
              model agrees. This was the previous
              leg's interpreter-only differential.
  signed-single-quote-memo
              one signer, memo data is a single
              quote byte, well-formed: 14,538 steps
              in 6 chunks, flipping the one-sided
              jump at 6329 (taken successor 6332),
              two sol_log_ lines ("Signed by ..."
              then the escaped-quote memo line);
              model agrees.

Census over 86 executions (83 prior + 3 new):
3,358 of 7,024 instruction starts visited (47.8%,
unchanged -- no new site), conditional jumps
both-successors 148 (from 145), taken only 43
(from 44), fallthrough only 106 (from 108),
unvisited 332;
ja taken observed 85, unvisited 172; distinct
edges 3,581 (from 3,578), jump edges 530. Census
count list and visited bitmap kernel-decided again
over the new literals, same three census mutants
plus per-case packed/r0 mutants and chunk-boundary
overlay mutants rejected. Earlier census receipts
are snapshots over their 65 / 71 / 74 / 77 / 80 / 83
executions and are not retroactively changed: this
receipt is named in their later-receipt exclusions,
and this leg's prior set is every bridge receipt
except its own, each trace tied to its decided
chunks before counting. The union is Python set
arithmetic, re-derived in tests, not one Lean
theorem over 86 traces.

Labels, plainly: visited means visited by these 86
executions; unvisited does not mean unreachable
(0xaf at 2985 / 2992 and 65 of 67 abort sites stay
unvisited under every swept shape). Whole-program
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
import sbpf_outcome_class as oc  # noqa: E402
import sbpf_signed as ss  # noqa: E402
import sbpf_signer_matrix as sm  # noqa: E402
import sbpf_site_census as sc  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = "memo-trace-log-2026-12-28.json"

NEW_THEOREMS = [
    "outcomeLogs_absOutcome",
    "absOutcomeSim_logs",
    "traceFuel_log_call_cases",
    "serEntry_trace_log_correspondence",
    "serEntry_slice_trace_log_correspondence",
    "serEntry_of_buffer_trace_log",
    "serEntry_slice_checkpoint_trace_log",
]

AXIOM_THEOREMS = [*oc.AXIOM_THEOREMS, *NEW_THEOREMS]



# (label, shape, data, account description). Shape
# "zero" is a well-formed zero-account serialization
# of the memo data; "signer" is one signer account
# (key 0x01 * 32, owner zero, lamports 1000000,
# writable) with the memo data.
CASES = [
    ("zero-accounts-u0800-memo",
     "zero", "\u0800".encode(),
     "zero accounts; memo data is e0 a0 80, "
     "U+0800, the first three-byte codepoint"),
    ("zero-accounts-noncharacter-fffe",
     "zero", "\ufffe".encode(),
     "zero accounts; memo data is ef bf be, "
     "the U+FFFE noncharacter"),
    ("signed-single-quote-memo",
     "signer", b"'",
     "one signer account (key 0x01 * 32, owner "
     "zero, lamports 1000000, writable); memo "
     "data is a single quote byte"),
]

# Interpreter-only ring: the neighbouring
# codepoints U+07FF / U+0801 around the three-byte
# boundary, U+FFFD / U+FFFF around the noncharacter,
# the zero-account single quote and the signed
# double quote.
DIFFERENTIALS = [
    ("zero-accounts-u07ff-memo",
     "zero", "\u07ff".encode(),
     "zero accounts; memo data is df bf, U+07FF, "
     "the last two-byte codepoint"),
    ("zero-accounts-u0801-memo",
     "zero", "\u0801".encode(),
     "zero accounts; memo data is e0 a0 81, "
     "U+0801"),
    ("zero-accounts-fffd-memo",
     "zero", "\ufffd".encode(),
     "zero accounts; memo data is ef bf bd, "
     "U+FFFD replacement character"),
    ("zero-accounts-ffff-memo",
     "zero", "\uffff".encode(),
     "zero accounts; memo data is ef bf bf, "
     "the U+FFFF noncharacter"),
    ("zero-accounts-single-quote-memo",
     "zero", b"'",
     "zero accounts; memo data is a single "
     "quote byte"),
    ("signed-double-quote-memo",
     "signer", b'"',
     "one signer account; memo data is a "
     "double quote byte"),
]

LIMITS = [
    "proved is the Lean trace/log correspondence "
    "step (outcomeLogs_absOutcome and "
    "absOutcomeSim_logs, abstraction and simulation "
    "preserving the exact sol_log_ sequence; "
    "traceFuel_log_call_cases, the readable-append / "
    "unreadable-fault dichotomy at a sol_log_ call "
    "site with trace continuation exactly in the "
    "readable case; "
    "serEntry_trace_log_correspondence, fast / "
    "whole-program / direct-entry traces and log "
    "sequences identical at every fuel for "
    "well-formed serialized entries under the "
    "destination bound; "
    "serEntry_slice_trace_log_correspondence, the "
    "same across the entrypoint slice under its "
    "slice-agreement invariant P; "
    "serEntry_of_buffer_trace_log, the buffer form "
    "under the stronger byte-identity hypothesis; "
    "serEntry_slice_checkpoint_trace_log, the "
    "checkpoint-chain form under P) plus "
    "kernel-decided facts: the siteCensus count "
    "list over the packed whole text, visited "
    "bitmap and jump-edge list of the eighty-six "
    "decided executions, sitesBitmap of the "
    "visited list equalling that bitmap, and three "
    "further complete executions; whole-program "
    "model-to-ELF equivalence for the Memo "
    "acceptance rule is not proved -- eighty-six "
    "kernel-decided inputs agreeing exactly as "
    "recorded does not prove it for any other input",
    "trace/log correspondence is between the Lean "
    "layers (fast, whole-program semantics, "
    "entrypoint slice, direct entry over the "
    "serialized buffer): it does not show any "
    "concrete input logs any particular line, "
    "bounds the fuel a halt needs, or discharges "
    "the slice-agreement invariant P, which stays "
    "a hypothesis not proved for the concrete "
    "512-slot entrypoint slice or any other slice; "
    "the buffer form needs byte identity with "
    "serializeInput, not mere deserialization to "
    "the same triple, because pad / realloc bytes "
    "are unchecked and flag bytes read "
    "nonzero-is-true",
    "visited means visited by these eighty-six "
    "executions and unvisited does not mean "
    "unreachable: no swept shape (memo lengths, "
    "every single and doubled byte, sampled "
    "codepoints, invalid UTF-8 patterns, account "
    "counts / data lengths / flag variants, "
    "single-byte mutations at sampled offsets, "
    "truncations and "
    "count-field rewrites of three base "
    "serializations) reached a new site, the "
    "unvisited 0xaf opcode sites 2985 / 2992 or a "
    "new abort site, and other account shapes, "
    "keys, memo contents and serializations may "
    "reach further sites, branch outcomes and "
    "syscall sites",
    "only two of the ELF's 67 abort call sites "
    "(1832 panic handler, 1834 allocation failure) "
    "and all five sol_log_ sites are visited by "
    "the eighty-six executions; the remaining "
    "abort sites are unvisited, not proved "
    "unreachable, and no theorem here states that "
    "every reachable abort or log site behaves as "
    "modelled; none of the three decided cases "
    "aborts -- all three halt at the exit pc 322, "
    "the signed case logging two sol_log_ lines "
    "and the zero-account cases one each",
    "the visited and edge unions are Python set "
    "arithmetic over the traces in the checked-in "
    "bridge receipts plus the three new cases, "
    "re-derived in tests, not one Lean theorem "
    "over eighty-six traces; each prior trace is "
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
    "seventy-seven, eighty and eighty-three "
    "executions and are not retroactively changed "
    "by this leg (this receipt is named in their "
    "later-receipt exclusions)",
    "the census decide is over literals: the "
    "packed whole text (Python-packed from the "
    "pinned fixture, hash-pinned, pages and "
    "packing re-derived in tests), the visited "
    "bitmap (kernel-decided to be sitesBitmap of "
    "the visited list, so its set bits are "
    "exactly that list by testBit_sitesBitmap) "
    "and the observed jump-edge list (530 "
    "distinct edges out of jump sites, of 3,581 "
    "distinct edges overall; the classification "
    "theorems tie an observed edge to trace "
    "adjacency when the edge list is a trace's "
    "traceEdges, but constructing the union edge "
    "list from eighty-six traces is Python-side)",
    "branch outcome classes are over the observed "
    "edges of these executions: both means both "
    "successors were observed at least once "
    "across the eighty-six traces, takenOnly / "
    "fallOnly mean only that successor was "
    "observed, noSuccessor would mean a visited "
    "jump site no trace continued from (none "
    "occurs); the movement from the "
    "eighty-three-execution census (both 145, "
    "taken only 44, fallthrough only 108, "
    "unvisited 332) to eighty-six (both 148, "
    "taken only 43, fallthrough only 106, "
    "unvisited 332) is Python-derived from the "
    "two unions and re-derived in tests -- each "
    "new case flips exactly one one-sided jump "
    "(3338 and 6329 fallthrough-only via their "
    "taken successors, 4288 taken-only via its "
    "fallthrough successor) to both-successors "
    "and visits no new site, so the visited "
    "count is unchanged; the restriction "
    "theorems state the direction such movement "
    "can take in general, not these concrete "
    "counts",
    "the three new executions each pin one shape: "
    "the U+0800 memo, the U+FFFE noncharacter "
    "memo and the signed single-quote memo; "
    "neighbouring shapes (U+07FF, U+0801, U+FFFD, "
    "U+FFFF, the zero-account single quote, the "
    "signed double quote) are "
    "interpreter-exercised only, and no theorem "
    "here states UTF-8 validation, escape "
    "formatting or deserializer behaviour in "
    "general",
    "the opcode-level census is Python-derived "
    "from the decoded starts and re-derived in "
    "tests; the kernel-decided census is at "
    "instruction-kind level, not opcode level, "
    "and opcode 0xaf (sites 2985 / 2992) remains "
    "the one unvisited opcode",
    "each execution chunk, the census decide, the "
    "bitmap decide and the mutants run in their "
    "own Lean process in a bounded pool "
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
    if shape == "signer":
        return ss._run_case(loaded, program_key,
                            ("payer",), (True,), data,
                            chunked=chunked)
    raise ValueError(f"unknown shape {shape!r}")


def trace_log_cases(elf):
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
    serialized-entry, census-abort,
    entrypoint-slice and outcome-class receipts
    included), each trace tied to its decided
    chunks."""
    return sc.prior_cases(receipts_dir,
                          exclude={OWN_RECEIPT,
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
        "outcomeLogs_absOutcome and "
        "absOutcomeSim_logs: abstraction and the "
        "simulation relation preserve the exact "
        "sol_log_ sequence in any outcome class "
        "(semantics model)",
        "traceFuel_log_call_cases: at a sol_log_ "
        "call site, either the r1/r2 range is "
        "readable and exactly its snapshot (length "
        "r2) is appended after the existing logs "
        "with pc advancing by one and every "
        "continuation run/trace the post-log "
        "run/trace with the log pc prepended, or it "
        "is unreadable and every positive-fuel run "
        "faults unmappedRead in place with trace "
        "exactly the log pc and the log sequence "
        "unchanged (semantics model)",
        "serEntry_trace_log_correspondence: for "
        "well-formed serialized entries (WF, counts "
        "below 2^64, 32-byte program id) under the "
        "destination bound, the buffer deserializes "
        "to exactly the serialized triple and at "
        "every fuel the fast, whole-program and "
        "direct-entry executions over the "
        "serialized buffer have identical pc traces "
        "and identical sol_log_ sequences "
        "(semantics model)",
        "serEntry_slice_trace_log_correspondence: "
        "under the slice-agreement invariant P (a "
        "hypothesis, not proved for a concrete "
        "slice), at every fuel the fast, slice and "
        "whole-program executions from the "
        "serialized entry states have identical "
        "traces and identical sol_log_ sequences "
        "(semantics model)",
        "serEntry_of_buffer_trace_log: a buffer "
        "that deserializes to the triple AND is "
        "byte-for-byte serializeInput of it (the "
        "stronger hypothesis, stated exactly; "
        "deserialization alone does not suffice "
        "because pad/realloc bytes are unchecked) "
        "executed from its direct entry state has "
        "the fast serialized execution's trace and "
        "log sequence at every fuel (semantics "
        "model)",
        "serEntry_slice_checkpoint_trace_log: an "
        "arbitrary fast checkpoint chain from the "
        "fast serialized entry state ends with the "
        "slice execution's log sequence over the "
        "chain fuel, longer slice traces take to "
        "the chain trace, and continuations share "
        "the fast log sequence, under P (semantics "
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
    cases = trace_log_cases(elf)
    data = census_data(elf, cases)
    diffs = differentials(elf, data)
    kernel = ss.kernel_check(elf, whole, cases)
    overlay = sm.overlay_kernel_check(cases)
    census_kernel = sc.census_kernel_check(
        elf, data, generator="sbpf_trace_log.py")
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
    # All three well-formed cases agree with the
    # acceptance model.
    agree_pattern = [case["agree"] for case in cases] \
        == [True, True, True]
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
        "kind": "memo-trace-log",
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
        "proved_note": "proved is the Lean trace/log "
                       "correspondence under serialized "
                       "entry (log sequence preserved by "
                       "abstraction/simulation, the "
                       "sol_log_ call-site trace/log "
                       "dichotomy, fast / whole-program / "
                       "direct-entry and slice traces and "
                       "log sequences identical at every "
                       "fuel for well-formed entries, the "
                       "buffer form under byte identity, "
                       "the checkpoint form) plus "
                       "kernel-decided facts: the "
                       "siteCensus count list over the "
                       "packed whole text, visited "
                       "bitmap and jump-edge list of the "
                       "eighty-six decided executions, "
                       "the bitmap equality, and three "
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
        "# Memo trace/log correspondence over the "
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
        description="Build the Memo trace-log "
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
