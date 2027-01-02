"""Reachable-site census over the kernel-decided Memo
executions, plus three executions reaching new sites.

Sixty-two Memo inputs had been kernel-decided chunk by
chunk across the bridge legs, but nobody had counted
what fraction of the pinned ELF they actually touch:
which instruction starts they visit, which branch
sites they exercise in one or both directions, which
call and syscall sites they reach. This leg counts
exactly that, and decides the count in Lean.

Census inputs, stated plainly. The visited set and the
observed-edge set are the union over the traces in the
checked-in bridge receipts (62 cases) plus the three
new cases below (65 total). Each prior receipt trace
is tied to its kernel-decided chunks before it is
counted: the trace sha256 re-derives, the chunk steps
cover the trace, and every chunk's packed trace
segment re-derives from the trace segment it claims
(packTrace is proved injective at base 8192, above
every pc, so a packed segment pins its segment). The
union itself is Python set arithmetic over those
traces, re-derived in tests; it is not one Lean
theorem over 65 traces. What Lean decides is the
census arithmetic over the resulting literals:
siteCensus of the packed whole text under the visited
bitmap and the observed jump-edge list equals the
44-count list in the receipt, and sitesBitmap of the
visited list equals the bitmap literal, so by
testBit_sitesBitmap the bitmap's set bits are exactly
the visited list. Two census mutants (one visited bit
cleared, one jump edge's successor changed) and one
bitmap mutant must be rejected.

proof/Sbpf.lean gains the census layer the decide is
stated against:

  distinctSites / mem_distinctSites /
  nodup_distinctSites / distinctSites_length_le
              distinct sites of a trace: membership is
              trace membership, no duplicates, never
              longer than the trace.
  traceEdges / traceEdges_length /
  mem_traceEdges_iff
              adjacent pc pairs of a trace: an edge is
              in the list exactly when the trace
              splits around that adjacent pair.
  sitesBitmap / testBit_sitesBitmap
              bit p of the bitmap is set exactly when
              p is in the visited list.
  decodePackedSites / decodePackedSites_map_snd /
  decodePackedSites_fst_lt /
  decodePackedSites_nodup_fst
              the pc-paired whole-text decode: its
              instruction projection is the existing
              whole-text decode, every start pc is
              below the slot count, start pcs are
              distinct (an lddw second slot is never
              a start).
  branchOutcome / branchOutcome_unvisited /
  branchOutcome_ne_unvisited_of_visited /
  visited_of_branchOutcome_ne_unvisited /
  branchOutcome_both_iff /
  branchOutcome_takenOnly_iff /
  branchOutcome_fallOnly_iff /
  branchOutcome_noSuccessor_iff
              a jump site's outcome class under a
              visited bitmap and an edge list, each
              class characterized by exactly which of
              the taken / fallthrough edges are
              observed.
  takenObserved_traceEdges /
  fallthrough_mem_traceEdges
              an observed taken or fallthrough edge in
              a trace's edge list is an adjacent pair
              of that trace, the taken one landing on
              pc + 1 + off.
  condJumpSites / jaSites /
  condJumpSites_length_add_jaSites_length
              conditional jumps (code != 0) and ja
              (code 0) partition the jump sites.
  bumpCount_length / bumpCount_sum /
  branchOutcomeCounts_length /
  branchOutcomeCounts_sum
              outcome counts are five counters, one
              bump per jump site, summing to the jump
              site count: every conditional jump is in
              exactly one outcome class.
  siteCensus / siteCensus_length /
  visitedSites_length_le / siteCensus_kind_totals
              the flat 44-count census list (starts,
              visited, kind totals, kind visited,
              conditional and ja outcome counts, call
              and syscall rows), its length, visited
              never exceeding total, and its kind
              totals being the packedCensus kinds.

The three new kernel-decided executions are chosen
because each reaches sites none of the 62 reached,
not as neighbouring variants of an old shape:

  zero-accounts-supplementary-private-use
              zero accounts, memo is the single
              supplementary private-use codepoint
              U+F0000 (f3 b0 80 80), logged escaped
              as \\u{f0000}: 2,311 steps, one chunk,
              8 previously unvisited sites in the
              escape-formatting range.
  zero-accounts-quote-backslash
              zero accounts, memo is the two bytes
              quote backslash, both escaped in the
              log line: 1,944 steps, one chunk, 2
              previously unvisited sites.
  zero-key-signer
              one signing account whose key is all
              zero bytes (owner zero, lamports
              1000000, writable), memo "hi", logged
              Signed by 111...111 (32 ones):
              6,778 steps, three chunks, 11
              previously unvisited sites in the
              base58 leading-zero path.

All three are well-formed serializations and the
acceptance model agrees on each. Distinct
kernel-decided inputs across the bridge legs go from
sixty-two to sixty-five.

Labels, plainly: "visited" means visited by these 65
executions. Unvisited does not mean unreachable: the
differential ring's truncated-three-byte shape
reaches pc 3397, which no decided execution visits,
and other inputs may reach more. The census is a
coverage count over decided executions, not a
reachability proof, not a refinement proof, and not
model-to-ELF equivalence for any other input.
Agreement with Agave is not claimed; the inputs are
bridge-fixture serializations, not validator
transactions.
"""
import collections
import hashlib
import itertools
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
import sbpf_signed as ss  # noqa: E402
import sbpf_signer_matrix as sm  # noqa: E402
import sbpf_simulation as sim  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402

FIXTURE = ss.FIXTURE
RECEIPTS = HERE / "bridge-receipts"
OWN_RECEIPT = "memo-site-census-2026-12-27.json"
# Census is a snapshot over the 62 prior cases named in its receipt;
# later bridge legs do not retroactively change that count.
LATER_RECEIPTS = {"memo-deserialize-2026-12-27.json",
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
                 "2027-01-02.json"}

NEW_THEOREMS = [
    "mem_distinctSites",
    "nodup_distinctSites",
    "distinctSites_length_le",
    "traceEdges_length",
    "mem_traceEdges_iff",
    "testBit_sitesBitmap",
    "decodePackedSites_map_snd",
    "decodePackedSites_fst_lt",
    "decodePackedSites_nodup_fst",
    "branchOutcome_unvisited",
    "branchOutcome_ne_unvisited_of_visited",
    "visited_of_branchOutcome_ne_unvisited",
    "branchOutcome_both_iff",
    "branchOutcome_takenOnly_iff",
    "branchOutcome_fallOnly_iff",
    "branchOutcome_noSuccessor_iff",
    "takenObserved_traceEdges",
    "fallthrough_mem_traceEdges",
    "condJumpSites_length_add_jaSites_length",
    "bumpCount_length",
    "bumpCount_sum",
    "branchOutcomeCounts_length",
    "branchOutcomeCounts_sum",
    "siteCensus_length",
    "visitedSites_length_le",
    "siteCensus_kind_totals",
]

AXIOM_THEOREMS = [*sim.AXIOM_THEOREMS, *NEW_THEOREMS]

KIND_ORDER = wt.KIND_ORDER
OUTCOME_ORDER = ["unvisited", "both", "takenOnly",
                 "fallOnly", "noSuccessor"]


def _account(key):
    return {"key": key, "owner": bytes(32),
            "lamports": 1_000_000, "data": b"",
            "is_signer": True, "is_writable": True,
            "executable": False, "rent_epoch": 0}


# (label, layout, signers, data, accounts override,
# account description)
CASES = [
    ("zero-accounts-supplementary-private-use",
     (), (), "\U000f0000".encode(), [],
     "zero accounts; memo data is U+F0000 "
     "(f3 b0 80 80), a supplementary private-use "
     "codepoint"),
    ("zero-accounts-quote-backslash",
     (), (), b'"\\', [],
     "zero accounts; memo data is quote backslash "
     "(22 5c), both escaped in the log line"),
    ("zero-key-signer",
     ("payer",), (True,), b"hi", [_account(bytes(32))],
     "one account, key all zero bytes, owner zero, "
     "lamports 1000000, writable, signer true; "
     "memo data \"hi\""),
]

# Interpreter-only ring: neighbouring shapes that
# reach the same new sites (supplementary unassigned,
# single quote, leading-zero key) and one that reaches
# a site no decided execution visits (truncated
# three-byte memo, pc 3397), which is the standing
# counterexample to reading unvisited as unreachable.
DIFFERENTIALS = [
    ("zero-accounts-supplementary-unassigned",
     (), (), "\U00040000".encode(), []),
    ("zero-accounts-single-quote",
     (), (), b"'", []),
    ("leading-zero-key-signer",
     ("payer",), (True,), b"hi",
     [_account(bytes(31) + b"\x01")]),
    ("zero-accounts-truncated-three-byte",
     (), (), b"\xe2\x82", []),
]

LIMITS = [
    "proved is the Lean census layer (distinct sites, "
    "trace edges, visited bitmap, pc-paired decode, "
    "branch-outcome classes, outcome-count sums, the "
    "siteCensus count list) plus kernel-decided facts: "
    "the siteCensus count list over the packed whole "
    "text, visited bitmap and jump-edge list of the "
    "sixty-five decided executions, sitesBitmap of "
    "the visited list equalling that bitmap, and "
    "three further complete executions reaching "
    "previously unvisited sites; whole-program "
    "model-to-ELF equivalence for the Memo acceptance "
    "rule is not proved -- a census of what sixty-five "
    "executions visited says nothing about what the "
    "ELF does on any other input, and sixty-five "
    "kernel-decided inputs agreeing exactly does not "
    "prove it for any other input",
    "visited means visited by these sixty-five "
    "executions and unvisited does not mean "
    "unreachable: the differential ring's "
    "zero-accounts-truncated-three-byte shape reaches "
    "pc 3397, which no decided execution visits, and "
    "other account shapes, keys, memo contents and "
    "serializations may reach further sites, branch "
    "outcomes and syscall sites; no theorem here "
    "bounds the reachable set from above",
    "the visited and edge unions are Python set "
    "arithmetic over the traces in the checked-in "
    "bridge receipts plus the three new cases, "
    "re-derived in tests, not one Lean theorem over "
    "sixty-five traces; each prior trace is tied to "
    "its kernel-decided chunks before counting (trace "
    "sha256 re-derives, chunk steps cover the trace, "
    "every packed trace segment re-derives from its "
    "trace segment, and packTrace is proved injective "
    "at base 8192 above every pc), and the new cases' "
    "traces are decided chunk by chunk in this leg, "
    "but the union step itself is exercised, not "
    "kernel-decided",
    "the census decide is over literals: the packed "
    "whole text (Python-packed from the pinned "
    "fixture, hash-pinned, pages and packing "
    "re-derived in tests), the visited bitmap "
    "(kernel-decided to be sitesBitmap of the "
    "visited list, so its set bits are exactly that "
    "list by testBit_sitesBitmap) and the observed "
    "jump-edge list (497 distinct edges out of jump "
    "sites, of 3,504 distinct edges overall; the "
    "classification theorems tie an observed edge to "
    "trace adjacency when the edge list is a trace's "
    "traceEdges, but constructing the union edge "
    "list from sixty-five traces is Python-side)",
    "branch outcome classes are over the observed "
    "edges of these executions: both means both "
    "successors were observed at least once across "
    "the sixty-five traces, takenOnly / fallOnly mean "
    "only that successor was observed, noSuccessor "
    "would mean a visited jump site no trace "
    "continued from (none occurs: every visited jump "
    "site has an observed successor); the pinned text "
    "has no offset-0 jump sites, so taken and "
    "fallthrough successors never coincide here",
    "the three new executions each pin one shape: one "
    "supplementary private-use codepoint, one "
    "quote-backslash memo, one all-zero signer key; "
    "neighbouring shapes (supplementary unassigned, "
    "single quote, leading-zero key) are "
    "interpreter-exercised only in the differential "
    "ring, and no theorem here states escape "
    "formatting or base58 leading-zero handling in "
    "general",
    "only two of the ELF's 67 abort call sites and "
    "all five sol_log_ sites are visited by the "
    "sixty-five executions; the remaining abort sites "
    "are unvisited, not proved unreachable, and no "
    "theorem here states that every reachable abort "
    "or log site behaves as modelled",
    "the opcode-level census (43 distinct opcode "
    "bytes at instruction starts, 42 visited, the "
    "unvisited opcode 0xaf at pcs 2985 and 2992) is "
    "Python-derived from the decoded starts and "
    "re-derived in tests; the kernel-decided census "
    "is at instruction-kind level, not opcode level",
    "each execution chunk, the census decide, the "
    "bitmap decide and the mutants run in their own "
    "Lean process in a bounded pool of two against a "
    "content-hash-keyed olean cache (a changed "
    "Sbpf.lean hash is never reused); a fragment "
    "process killed silently (nonzero exit, no output "
    "-- an OOM kill, never a decide verdict, which "
    "always prints) is retried up to three attempts "
    "with the count recorded per chunk, boundary and "
    "mutant in the receipt; recorded seconds are "
    "wall time on the build machine, not a bound",
    "the serialized inputs are the bridge fixture, "
    "not validator transactions; LiteSVM/Agave "
    "agreement for these shapes is not re-run here, "
    "and how a real transaction's account metas merge "
    "into this serialization is outside the decided "
    "facts",
    "agreement with Agave is not claimed; "
    "compute-unit and heap limits, CPI and every "
    "input not run are unchecked",
]


def census_cases(elf):
    loaded = wt.whole_text(elf)["_loaded"]
    program_key = chain.b58decode(mb.MEMO_PROGRAM_ID)
    cases = []
    for (label, layout, signers, data, accounts,
         account) in CASES:
        row = ss._run_case(loaded, program_key, layout,
                           signers, data, chunked=True,
                           accounts=accounts)
        cases.append({"label": label,
                      "account": account, **row})
    return cases


def prior_cases(receipts_dir=RECEIPTS, exclude=None):
    """The previously kernel-decided cases from the
    checked-in bridge receipts, each trace tied to its
    decided chunks before it is counted. This leg's
    own receipt (and later legs' receipts, which do
    not retroactively change this snapshot) are
    excluded by name, so regenerating it never counts
    its own cases twice. A later census leg passes
    its own exclude set to count every receipt before
    it, this one included."""
    if exclude is None:
        exclude = {OWN_RECEIPT, *LATER_RECEIPTS}
    rows = []
    for path in sorted(Path(receipts_dir).glob("*.json")):
        if path.name in exclude:
            continue
        receipt = json.loads(path.read_text())
        for case in receipt.get("cases") or []:
            interp = case["interpreter"]
            trace = interp["trace"]
            sha = hashlib.sha256(
                json.dumps(trace).encode()).hexdigest()
            if sha != interp["trace_sha256"]:
                raise ValueError(
                    f"{path.name}:{case['label']} trace "
                    "sha256 does not re-derive")
            if sum(c["steps"] for c in case["chunks"]) \
                    != len(trace) != interp["steps"]:
                raise ValueError(
                    f"{path.name}:{case['label']} chunks "
                    "do not cover the trace")
            for chunk in case["chunks"]:
                segment = trace[
                    chunk["start_step"]:
                    chunk["start_step"] + chunk["steps"]]
                if hex(ss.pack_trace(segment)) != \
                        chunk["packed_segment_hex"]:
                    raise ValueError(
                        f"{path.name}:{case['label']} "
                        "packed segment does not "
                        "re-derive from the trace")
            rows.append({
                "receipt": path.name,
                "label": case["label"],
                "steps": interp["steps"],
                "chunks": len(case["chunks"]),
                "trace_sha256": sha,
                "trace_distinct_pcs":
                    interp["trace_distinct_pcs"],
                "_trace": trace,
            })
    return rows


def _decoded_sites(elf):
    loaded = sbpf.load_program(elf)
    text = loaded["text"]
    slots = [text[i * 8:i * 8 + 8]
             for i in range(len(text) // 8)]
    starts = sbpf_slice.instruction_starts(slots)
    decoded = {}
    for pc in starts:
        nxt = (slots[pc + 1] if pc + 1 < len(slots)
               else b"\0" * 8)
        decoded[pc] = sbpf_slice.decode_slot(slots[pc],
                                             nxt)
    return loaded, slots, starts, decoded


def _outcome_counts(jumps, visited, successors):
    counts = [0] * 5
    for pc, off in jumps:
        if pc not in visited:
            counts[0] += 1
            continue
        seen = successors.get(pc, set())
        taken = pc + 1 + off in seen
        fall = pc + 1 in seen
        if taken and fall:
            counts[1] += 1
        elif taken:
            counts[2] += 1
        elif fall:
            counts[3] += 1
        else:
            counts[4] += 1
    return counts


def census(elf, cases, prior=None):
    """Visited/edge union over prior + new decided
    executions and the 44-count census list in the
    Lean siteCensus order, with the structured rows
    the summary renders."""
    if prior is None:
        prior = prior_cases()
    visited, edges = set(), set()
    prior_steps = 0
    for row in prior:
        trace = row["_trace"]
        prior_steps += len(trace)
        visited |= set(trace)
        edges |= set(itertools.pairwise(trace))
    prior_visited = set(visited)
    contributions = []
    for case in cases:
        trace = case["interpreter"]["trace"]
        new_sites = sorted(set(trace) - visited)
        new_edges = (set(itertools.pairwise(trace))
                     - edges)
        contributions.append({
            "label": case["label"],
            "steps": len(trace),
            "distinct_pcs": len(set(trace)),
            "new_sites_vs_prior_and_earlier_new":
                new_sites,
            "new_edges_vs_prior_and_earlier_new":
                len(new_edges),
            "cumulative_visited":
                len(visited | set(trace)),
        })
        visited |= set(trace)
        edges |= set(itertools.pairwise(trace))

    loaded, slots, starts, decoded = _decoded_sites(elf)
    if not visited <= set(starts):
        raise ValueError("visited pc is not an "
                         "instruction start")
    successors = collections.defaultdict(set)
    for a, b in edges:
        successors[a].add(b)
    kind_total = [sum(1 for pc in starts
                      if decoded[pc]["kind"] == kind)
                  for kind in KIND_ORDER]
    kind_visited = [sum(1 for pc in starts
                        if pc in visited
                        and decoded[pc]["kind"] == kind)
                    for kind in KIND_ORDER]
    cond = [(pc, decoded[pc]["off"]) for pc in starts
            if decoded[pc]["kind"] == "jump"
            and decoded[pc]["code"] != 0]
    ja = [(pc, decoded[pc]["off"]) for pc in starts
          if decoded[pc]["kind"] == "jump"
          and decoded[pc]["code"] == 0]
    cond_counts = _outcome_counts(cond, visited,
                                  successors)
    ja_counts = _outcome_counts(ja, visited, successors)
    syscalls = loaded["syscalls"]
    call_sites = [pc for pc in starts
                  if decoded[pc]["kind"] == "callImm"]
    internal = [pc for pc in call_sites
                if pc not in syscalls]
    call_rows = {
        "callImm_total": len(call_sites),
        "callImm_visited":
            sum(pc in visited for pc in call_sites),
        "internal_call_total": len(internal),
        "internal_call_visited":
            sum(pc in visited for pc in internal),
        "syscall_total": len(syscalls),
        "syscall_visited":
            sum(pc in visited for pc in syscalls),
        "abort_total":
            sum(1 for v in syscalls.values()
                if v == "abort"),
        "abort_visited":
            sum(1 for pc, v in syscalls.items()
                if v == "abort" and pc in visited),
        "sol_log_total":
            sum(1 for v in syscalls.values()
                if v == "sol_log_"),
        "sol_log_visited":
            sum(1 for pc, v in syscalls.items()
                if v == "sol_log_" and pc in visited),
        "visited_syscall_sites": [
            {"pc": pc, "name": syscalls[pc]}
            for pc in sorted(syscalls) if pc in visited],
    }
    counts = ([len(starts), len(visited)]
              + kind_total + kind_visited
              + [len(cond)] + cond_counts
              + [len(ja)] + ja_counts
              + [call_rows[k] for k in (
                  "callImm_total", "callImm_visited",
                  "internal_call_total",
                  "internal_call_visited",
                  "syscall_total", "syscall_visited",
                  "abort_total", "abort_visited",
                  "sol_log_total", "sol_log_visited")])
    jump_edges = sorted(
        (a, b) for a, b in edges
        if decoded[a]["kind"] == "jump")
    opcode_total = collections.Counter(
        slots[pc][0] for pc in starts)
    opcode_visited = collections.Counter(
        slots[pc][0] for pc in visited)
    return {
        "prior_cases": [
            {k: v for k, v in row.items()
             if not k.startswith("_")}
            for row in prior],
        "prior_case_count": len(prior),
        "prior_steps": prior_steps,
        "prior_visited_sites": len(prior_visited),
        "new_case_contributions": contributions,
        "total_cases": len(prior) + len(cases),
        "total_steps": prior_steps + sum(
            c["interpreter"]["steps"] for c in cases),
        "slots": len(slots),
        "instruction_starts": len(starts),
        "visited_sites": sorted(visited),
        "visited_count": len(visited),
        "unvisited_count": len(starts) - len(visited),
        "visited_pc_min": min(visited),
        "visited_pc_max": max(visited),
        "distinct_edges": len(edges),
        "jump_edges": [list(e) for e in jump_edges],
        "jump_edge_count": len(jump_edges),
        "kind_rows": [
            {"kind": kind, "total": total,
             "visited": seen,
             "unvisited": total - seen}
            for kind, total, seen in zip(
                KIND_ORDER, kind_total, kind_visited,
                strict=True)],
        "conditional_jump_total": len(cond),
        "conditional_jump_outcomes": dict(zip(
            OUTCOME_ORDER, cond_counts, strict=True)),
        "ja_total": len(ja),
        "ja_outcomes": dict(zip(
            OUTCOME_ORDER, ja_counts, strict=True)),
        "jump_offset_zero_sites": [
            pc for pc, off in cond + ja if off == 0],
        "call_rows": call_rows,
        "opcode_census_python_only": {
            "distinct_opcodes_total": len(opcode_total),
            "distinct_opcodes_visited":
                len(opcode_visited),
            "unvisited_opcodes": [
                {"opcode": hex(op),
                 "sites": [pc for pc in starts
                           if slots[pc][0] == op]}
                for op in sorted(
                    set(opcode_total)
                    - set(opcode_visited))],
        },
        "counts": counts,
        "visited_bitmap_hex": hex(
            sum(1 << pc for pc in visited)),
        "visited_sha256": hashlib.sha256(json.dumps(
            sorted(visited)).encode()).hexdigest(),
        "jump_edges_sha256": hashlib.sha256(json.dumps(
            jump_edges).encode()).hexdigest(),
    }


def differentials(elf, census_data,
                  differential_cases=None):
    loaded = wt.whole_text(elf)["_loaded"]
    program_key = chain.b58decode(mb.MEMO_PROGRAM_ID)
    visited = set(census_data["visited_sites"])
    rows = []
    for label, layout, signers, data, accounts in \
            (DIFFERENTIALS if differential_cases is None
             else differential_cases):
        row = ss._run_case(loaded, program_key, layout,
                           signers, data,
                           accounts=accounts)
        interp = row.pop("interpreter")
        row.pop("_buf")
        rows.append({
            "label": label,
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


def _chunked_list_literal(name, items, render=str,
                          chunk=128):
    """List literal in 128-element append chunks: one
    3,303-element literal exhausts elaborator
    recursion, chunks do not."""
    lines = [f"def {name} : List Nat :="
             if render is str else
             f"def {name} : List (Nat \u00d7 Nat) :="]
    chunks = [items[i:i + chunk]
              for i in range(0, len(items), chunk)]
    for i, part in enumerate(chunks):
        body = ", ".join(render(x) for x in part)
        prefix = "  [" if i == 0 else "  ++ ["
        lines.append(f"{prefix}{body}]")
    return lines


def _syscall_literal(elf):
    loaded = sbpf.load_program(elf)
    lines = ["def censusSyscalls : "
             "List (Nat \u00d7 Syscall) := ["]
    for pc, name in sorted(loaded["syscalls"].items()):
        lines.append(
            f"  ({pc}, {sbpf_slice.lean_syscall(name)}),")
    lines.append("]")
    return lines


def render_census_fragment(elf, census_data,
                           tamper=None,
                           generator="sbpf_site_census.py"):
    """Lean fragment deciding siteCensus over the
    packed whole text, visited bitmap and jump-edge
    list, segment by segment (siteCensus_segments):
    eight segment decides in one process, joined by
    rewriting with the decomposition theorem, so no
    single decide re-evaluates the whole count list
    and the decode under it at once (the whole-list
    decide peaks above the memory ceiling and is
    OOM-killed; each segment fits). tamper="bitmap"
    clears the visited bit of pc 5 (a visited
    conditional jump site, so the visited and
    outcome counts must change); tamper="edge"
    rewrites the observed fallthrough edge (5, 6)
    to (5, 7), so pc 5's outcome class must change
    from both to takenOnly. Both mutants must be
    rejected, at the segment whose counts change."""
    loaded = sbpf.load_program(elf)
    bitmap = int(census_data["visited_bitmap_hex"], 16)
    edges = [tuple(e) for e in census_data["jump_edges"]]
    if tamper == "bitmap":
        if not bitmap >> 5 & 1:
            raise ValueError("pc 5 is not visited")
        bitmap &= ~(1 << 5)
    elif tamper == "edge":
        if (5, 6) not in edges or (5, 7) in edges:
            raise ValueError("edge mutant shape changed")
        edges = [(5, 7) if e == (5, 6) else e
                 for e in edges]
    elif tamper is not None:
        raise ValueError(f"unknown tamper {tamper}")
    lines = [
        f"-- Generated by proof/{generator} "
        "from the",
        "-- pinned Memo ELF; do not edit by hand.",
        "import Sbpf",
        "",
        "namespace MeridianSbpf",
        "",
        "def censusPackedText : Nat := "
        + wt.packed_literal(loaded["text"]),
        "",
        f"def censusBitmap : Nat := {hex(bitmap)}",
        "",
    ]
    lines += _chunked_list_literal(
        "censusJumpEdges", edges,
        render=lambda e: f"({e[0]}, {e[1]})")
    lines.append("")
    lines += _syscall_literal(elf)
    counts = census_data["counts"]
    slots = census_data["slots"]
    sites = f"(decodePackedSites censusPackedText {slots})"
    visited = (f"({sites}.filter "
               "fun s => censusBitmap.testBit s.1)")
    call_sites = f"({sites}.filter fun s => isCallImm s.2)"
    internal = (f"({call_sites}.filter fun s => "
                "!(censusSyscalls.map Prod.fst).contains "
                "s.1)")
    segments = [
        ("censusSegStarts",
         f"[{sites}.length, {visited}.length]",
         counts[0:2]),
        ("censusSegKindTotals",
         f"kindCounts ({sites}.map Prod.snd)",
         counts[2:12]),
        ("censusSegKindVisited",
         f"kindCounts ({visited}.map Prod.snd)",
         counts[12:22]),
        ("censusSegCondTotal",
         f"[(condJumpSites {sites}).length]",
         counts[22:23]),
        ("censusSegCondCounts",
         f"branchOutcomeCounts (condJumpSites "
         f"{sites}) censusBitmap censusJumpEdges",
         counts[23:28]),
        ("censusSegJaTotal",
         f"[(jaSites {sites}).length]",
         counts[28:29]),
        ("censusSegJaCounts",
         f"branchOutcomeCounts (jaSites {sites}) "
         "censusBitmap censusJumpEdges",
         counts[29:34]),
        ("censusSegCall",
         f"[{call_sites}.length, "
         f"({call_sites}.filter fun s => "
         "censusBitmap.testBit s.1).length, "
         f"{internal}.length, "
         f"({internal}.filter fun s => "
         "censusBitmap.testBit s.1).length, "
         "censusSyscalls.length, "
         "(censusSyscalls.filter fun s => "
         "censusBitmap.testBit s.1).length, "
         "(censusSyscalls.filter fun s => "
         "s.2 = .abort).length, "
         "(censusSyscalls.filter fun s => "
         "s.2 = .abort && censusBitmap.testBit "
         "s.1).length, "
         "(censusSyscalls.filter fun s => "
         "s.2 = .log).length, "
         "(censusSyscalls.filter fun s => "
         "s.2 = .log && censusBitmap.testBit "
         "s.1).length]",
         counts[34:44]),
    ]
    for name, expr, segment_counts in segments:
        lines += [
            "",
            "set_option maxRecDepth 100000 in",
            f"theorem {name} : {expr}",
            f"    = {segment_counts}",
            "    := by decide +kernel",
        ]
    lines += [
        "",
        "set_option maxRecDepth 100000 in",
        "example : siteCensus censusPackedText "
        f"{slots} censusBitmap "
        "censusJumpEdges censusSyscalls",
        f"    = {counts}",
        "    := by",
        "  rw [siteCensus_segments, "
        + ", ".join(name for name, _, _ in segments)
        + "]",
        "  rfl",
        "",
        "end MeridianSbpf",
        "",
    ]
    return "\n".join(lines)


def render_bitmap_fragment(census_data, tamper=False,
                           generator="sbpf_site_census.py"):
    """Lean fragment deciding sitesBitmap of the
    visited list equals the bitmap literal the census
    decide uses. tamper clears pc 5's bit in the
    expected bitmap; it must be rejected."""
    bitmap = int(census_data["visited_bitmap_hex"], 16)
    if tamper:
        bitmap &= ~(1 << 5)
    lines = [
        f"-- Generated by proof/{generator}; "
        "do not edit by hand.",
        "import Sbpf",
        "",
        "namespace MeridianSbpf",
        "",
        f"def censusBitmap : Nat := {hex(bitmap)}",
        "",
        "set_option maxRecDepth 100000 in",
    ]
    lines += _chunked_list_literal(
        "censusVisited", census_data["visited_sites"])
    lines += [
        "",
        "set_option maxRecDepth 100000 in",
        "example : sitesBitmap censusVisited "
        "= censusBitmap",
        "    := by decide +kernel",
        "",
        "end MeridianSbpf",
        "",
    ]
    return "\n".join(lines)


def census_kernel_check(elf, census_data,
                        generator="sbpf_site_census.py"):
    """Kernel-decide the census count list and the
    bitmap-of-visited-list equality, plus the three
    mutants, each in its own Lean process in the
    bounded pool of two against the content-hash
    olean cache."""
    lean = proofseat.find_lean()
    if not lean:
        return {"checked": False, "ok": None,
                "reason": "no Lean toolchain found"}
    jobs_spec = [
        ("census", render_census_fragment(
            elf, census_data, generator=generator),
         False),
        ("bitmap", render_bitmap_fragment(
            census_data, generator=generator), False),
        ("census-mutant-bitmap",
         render_census_fragment(elf, census_data,
                                tamper="bitmap",
                                generator=generator), True),
        ("census-mutant-edge",
         render_census_fragment(elf, census_data,
                                tamper="edge",
                                generator=generator), True),
        ("bitmap-mutant",
         render_bitmap_fragment(census_data,
                                tamper=True,
                                generator=generator), True),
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
                path = tmp / f"census-{name}.lean"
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
            if not r["name"].endswith("mutant")
            and "mutant" not in r["name"]]
    mutants = [r for r in results
               if "mutant" in r["name"]]
    return {"checked": True,
            "ok": all(r["ok"] for r in rows) and all(
                m["rejected"] for m in mutants),
            "workers": ss.KERNEL_WORKERS,
            "olean_cache": cache,
            "decides": rows,
            "mutants": mutants}


def _pct(visited, total):
    return f"{100.0 * visited / total:.1f}%"


def _proved(cases, census_data, kernel):
    c = census_data
    cond = c["conditional_jump_outcomes"]
    ja = c["ja_outcomes"]
    call = c["call_rows"]
    proved = [
        "distinctSites with mem_distinctSites / "
        "nodup_distinctSites / "
        "distinctSites_length_le and traceEdges with "
        "traceEdges_length / mem_traceEdges_iff: the "
        "distinct sites of a trace are exactly its "
        "member pcs with no duplicates, and an edge "
        "is in a trace's edge list exactly when the "
        "trace splits around that adjacent pair "
        "(semantics model)",
        "sitesBitmap with testBit_sitesBitmap: bit p "
        "of the visited bitmap is set exactly when p "
        "is in the visited list, so the bitmap the "
        "census decides over records exactly the "
        "visited sites and no others (semantics "
        "model)",
        "decodePackedSites with "
        "decodePackedSites_map_snd / "
        "decodePackedSites_fst_lt / "
        "decodePackedSites_nodup_fst and "
        "siteCensus_kind_totals: the pc-paired decode "
        "projects to the whole-text decode (its kind "
        "totals are the packedCensus kinds), every "
        "instruction start is below the slot count, "
        "and start pcs are distinct, so the census "
        "denominator counts each instruction start "
        "once and never an lddw second slot "
        "(semantics model)",
        "branchOutcome with branchOutcome_unvisited / "
        "branchOutcome_ne_unvisited_of_visited / "
        "visited_of_branchOutcome_ne_unvisited / "
        "branchOutcome_both_iff / "
        "branchOutcome_takenOnly_iff / "
        "branchOutcome_fallOnly_iff / "
        "branchOutcome_noSuccessor_iff, "
        "takenObserved_traceEdges and "
        "fallthrough_mem_traceEdges: each outcome "
        "class is exactly the stated combination of "
        "visited bit and observed taken / fallthrough "
        "edges, and an observed edge in a trace is "
        "an adjacent pair of that trace, the taken "
        "one landing on pc + 1 + off (semantics "
        "model)",
        "condJumpSites / jaSites with "
        "condJumpSites_length_add_jaSites_length and "
        "branchOutcomeCounts with "
        "branchOutcomeCounts_length / "
        "branchOutcomeCounts_sum (via bumpCount_length "
        "/ bumpCount_sum): conditional jumps and ja "
        "partition the jump sites, and the five "
        "outcome counts sum to the jump-site count, "
        "so every conditional jump site is in "
        "exactly one outcome class (semantics model)",
        "siteCensus with siteCensus_length and "
        "visitedSites_length_le: the census is the "
        "flat 44-count list in the documented order "
        "and visited starts never exceed total starts "
        "(semantics model)",
        f"kernel decide: siteCensus of the packed "
        f"whole text ({c['slots']} slots) under the "
        f"visited bitmap and the "
        f"{c['jump_edge_count']} observed jump edges "
        f"of the {c['total_cases']} kernel-decided "
        f"executions equals {c['counts']}: "
        f"{c['visited_count']} of "
        f"{c['instruction_starts']} instruction "
        f"starts visited "
        f"({_pct(c['visited_count'], c['instruction_starts'])}), "
        f"conditional jumps "
        f"{c['conditional_jump_total']} with both "
        f"successors observed {cond['both']}, taken "
        f"only {cond['takenOnly']}, fallthrough only "
        f"{cond['fallOnly']}, no successor "
        f"{cond['noSuccessor']}, unvisited "
        f"{cond['unvisited']}; ja {c['ja_total']} "
        f"with taken observed "
        f"{ja['takenOnly'] + ja['both']} and "
        f"unvisited {ja['unvisited']}; internal call "
        f"sites visited {call['internal_call_visited']}"
        f" of {call['internal_call_total']}, syscall "
        f"sites visited {call['syscall_visited']} of "
        f"{call['syscall_total']} (abort "
        f"{call['abort_visited']} of "
        f"{call['abort_total']}, sol_log_ "
        f"{call['sol_log_visited']} of "
        f"{call['sol_log_total']}) (these executions, "
        "this bitmap and edge list)",
        "kernel decide: sitesBitmap of the "
        f"{c['visited_count']}-site visited list "
        "equals the bitmap literal the census decide "
        "uses, so by testBit_sitesBitmap its set bits "
        "are exactly the visited sites (this list)",
    ]
    contributions = {
        row["label"]: row
        for row in c["new_case_contributions"]}
    for case in cases:
        interp = case["interpreter"]
        row = contributions[case["label"]]
        proved.append(
            f"kernel decide over the {case['label']} "
            f"execution in {len(case['chunks'])} "
            f"chunk(s) of at most "
            f"{ss.CHUNK_STEPS:,} steps: "
            "runFastTraceFuel of the paged whole text "
            f"on the paged serialized input "
            f"({case['account']}) ends each chunk in "
            "exactly the interpreter checkpoint state "
            "(registers, pc, call stack, write overlay, "
            "logs, return data) with the exact "
            "interpreter pc-trace segment, halting "
            f"with r0 {interp['r0']} at pc "
            f"{interp['final_pc']} with logs "
            f"{interp['logs']}; {interp['steps']:,} "
            f"steps, {interp['trace_distinct_pcs']} "
            "distinct pcs, of which "
            f"{len(row['new_sites_vs_prior_and_earlier_new'])} "
            "were visited by none of the prior "
            "decided executions "
            f"{row['new_sites_vs_prior_and_earlier_new']}, "
            f"syscalls {interp['syscalls']}, model "
            f"agrees {case['agree']} (this input, this "
            "execution)")
        boundaries = [
            b for b in kernel.get("overlay", {})
            .get("boundaries", [])
            if b["case"] == case["label"]]
        if boundaries:
            proved.append(
                f"kernel decide at each of the "
                f"{len(boundaries)} chunk boundaries of "
                f"{case['label']}: fOverlayEqBool of "
                "the history-form end overlay against "
                "the compacted checkpoint overlay is "
                "true (history "
                f"{min(b['history_entries'] for b in boundaries)}"
                "-"
                f"{max(b['history_entries'] for b in boundaries)} "
                "entries compacting to "
                f"{min(b['compact_entries'] for b in boundaries)}"
                "-"
                f"{max(b['compact_entries'] for b in boundaries)} "
                "coalesced runs), so continuing from the "
                "compacted form has the same abstracted "
                "outcome and concatenated trace as the "
                "unsegmented run (these boundaries, "
                "this execution)")
    proved.append(
        f"the visited union grows from "
        f"{c['prior_visited_sites']} sites over the "
        f"{c['prior_case_count']} prior decided "
        f"executions ({c['prior_steps']:,} steps) to "
        f"{c['visited_count']} over "
        f"{c['total_cases']} ({c['total_steps']:,} "
        "steps) with the three new executions, each "
        "contributing the new sites listed above; "
        "every visited pc is an instruction start "
        "(asserted in the census derivation and "
        "re-derived in tests) (these executions)")
    return proved


def build_receipt(elf=None):
    elf = elf if elf is not None else FIXTURE.read_bytes()
    elf_sha = hashlib.sha256(elf).hexdigest()
    whole = wt.whole_text(elf)
    bound = ss.dst_bound(elf)
    all_slots = sim.al.sb.ds.all_slot_dst_bound(elf)
    cases = census_cases(elf)
    census_data = census(elf, cases)
    diffs = differentials(elf, census_data)
    kernel = ss.kernel_check(elf, whole, cases)
    overlay = sm.overlay_kernel_check(cases)
    census_kernel = census_kernel_check(elf,
                                        census_data)
    kernel = {**kernel, "overlay": overlay,
              "census": census_kernel,
              "ok": bool(kernel.get("ok"))
              and bool(overlay.get("ok"))
              and bool(census_kernel.get("ok"))}
    axioms = sbpf_slice.axiom_audit(
        HERE / "Sbpf.lean", "MeridianSbpf",
        AXIOM_THEOREMS)
    escapes = proofseat.audit_lean([HERE / "Sbpf.lean"])
    cond = census_data["conditional_jump_outcomes"]
    proved = _proved(cases, census_data, kernel) if (
        kernel.get("ok")
        and axioms.get("standard_only")
        and escapes["escapes"] == []
        and bound["bound_holds"]
        and all_slots["bound_holds"]
        and all(case["agree"] for case in cases)
        and whole["unsupported_starts"] == 0
        and sum(cond.values())
        == census_data["conditional_jump_total"]
        and census_data["jump_offset_zero_sites"] == []
        and len(census_data["counts"]) == 44) else []
    return {
        "kind": "memo-site-census",
        "program_id": mb.MEMO_PROGRAM_ID,
        "elf_sha256": elf_sha,
        "elf_len": len(elf),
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
        "census": census_data,
        "differentials": diffs,
        "kernel_check": kernel,
        "axiom_audit": axioms,
        "escape_audit": {"escapes": escapes["escapes"]},
        "proved": proved,
        "proved_note": "proved is the Lean census "
                       "layer plus kernel-decided facts: "
                       "the siteCensus count list over "
                       "the visited bitmap and jump-edge "
                       "list of the sixty-five decided "
                       "executions, the bitmap equality, "
                       "and three further complete "
                       "executions reaching previously "
                       "unvisited sites; visited is not "
                       "reachable in general and "
                       "equivalence for all inputs is "
                       "not proved",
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
            + "; the flipped-compact-byte mutant at "
            "the last boundary of each multi-chunk "
            "case decides fOverlayEqBool = false: "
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
            f"{census_data['opcode_census_python_only']}",
        ],
        "unchecked": LIMITS,
        "not_an_audit": True,
    }


def render_summary(receipt):
    c = receipt["census"]
    cond = c["conditional_jump_outcomes"]
    ja = c["ja_outcomes"]
    call = c["call_rows"]
    lines = [
        "# Memo reachable-site census over the "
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
        f"{c['instruction_starts']} instruction starts "
        f"({_pct(c['visited_count'], c['instruction_starts'])}), "
        f"{c['unvisited_count']} unvisited. Visited is "
        "not reachable in general and unvisited does "
        "not mean unreachable.",
        "",
        "| kind | visited | total | share |",
        "| --- | ---: | ---: | ---: |",
    ]
    for row in c["kind_rows"]:
        share = (_pct(row["visited"], row["total"])
                 if row["total"] else "-")
        lines.append(
            f"| {row['kind']} | {row['visited']} | "
            f"{row['total']} | {share} |")
    lines += [
        "",
        f"Conditional jumps: {c['conditional_jump_total']} "
        f"sites, both successors observed "
        f"{cond['both']}, taken only "
        f"{cond['takenOnly']}, fallthrough only "
        f"{cond['fallOnly']}, no successor "
        f"{cond['noSuccessor']}, unvisited "
        f"{cond['unvisited']} "
        "(" + _pct(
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
        f"Distinct observed edges {c['distinct_edges']}, "
        f"of which {c['jump_edge_count']} out of jump "
        "sites (the edge list the census decide uses).",
        "",
    ]
    contributions = {
        row["label"]: row
        for row in c["new_case_contributions"]}
    for case in receipt["cases"]:
        interp = case["interpreter"]
        row = contributions[case["label"]]
        lines.append(
            f"- {case['label']}: data "
            f"{case['data_hex']}, {interp['steps']} "
            f"steps in {len(case['chunks'])} chunks, "
            f"{interp['trace_distinct_pcs']} distinct "
            "pcs, new sites "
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
        description="Build the Memo reachable-site "
                    "census receipt.")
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
          and receipt["proved"]
          and all(case["agree"]
                  for case in receipt["cases"]))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
