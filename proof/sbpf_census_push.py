"""Census push: three invalid-UTF-8 Memo executions
reaching previously unvisited conditional-jump
successors, census re-decided over 71 executions,
census monotonicity / reachable-site restriction
theorems in Lean.

The site census (proof/sbpf_site_census.py) counted
3,303 of 7,024 instruction starts visited (47.0%) by
65 kernel-decided executions, conditional jumps 126
both-successors of 629. The deserialization leg's
three executions added no new sites, so at 68 inputs
the census stood unchanged: 3,303 visited, 497 jump
edges, both-successors 126, taken only 54,
fallthrough only 115, unvisited conditional jumps
334. This leg targets the unvisited successors
directly. A sweep of neighbouring shapes (every
single memo byte, account counts/keys/data lengths,
malformed serializations) found the reachable
frontier in the UTF-8 validator and the error-line
decimal formatting, and the three cheapest distinct
shapes are kernel-decided here, all zero accounts,
all well-formed serializations, acceptance model
agreeing (InvalidInstructionData) on each:

  zero-accounts-invalid-after-10000
              memo is 10,000 'a' bytes then 0xff:
              "Invalid UTF-8, from byte 10000",
              6,708 steps, six 1,250-step chunks
              (the 2,500-step chunk decide peaks
              above the memory ceiling and is
              OOM-killed; smaller chunks fit), 34 previously
              unvisited sites (6908-6941, the
              five-digit decimal formatting range;
              from-byte 9999 reaches none of them,
              exercised in the differential ring), new
              conditional-jump successors (6907, 6908)
              and (6938, 6939).
  zero-accounts-truncated-three-byte
              memo e2 82 (truncated three-byte
              sequence): 1,025 steps, one chunk, new
              site 3397 via conditional successor
              (3396, 3397). This shape was the census
              leg's differential counterexample to
              reading unvisited as unreachable; it is
              now decided, and the ring carries fresh
              counterexamples (single three-/four-byte
              leads reaching 3296 / 3300, truncated
              four-byte reaching 3367).
  zero-accounts-invalid-continuation
              memo e2 cc (three-byte lead, invalid
              continuation): 1,022 steps, one chunk,
              new site 3351 via conditional successor
              (3350, 3351).

Census over 71 executions (68 prior + 3 new,
943,680 steps): 3,339 of 7,024 instruction starts
visited (47.5%), conditional jumps both-successors
129 (from 126), taken only 51 (from 54), fallthrough
only 116 (from 115), unvisited 333 (from 334); ja
taken observed 78 (from 76), unvisited 179; distinct
edges 3,543, jump edges 503. The census count list
and the visited bitmap are kernel-decided again over
the new literals, with the same three mutants
(visited bit of pc 5 cleared, jump edge (5, 6)
rewritten to (5, 7), bitmap bit cleared) rejected.
The prior census receipt is a snapshot over its 65
and is not retroactively changed: this receipt is
named in its LATER_RECEIPTS exclusion, and this
leg's prior set is every bridge receipt except its
own, each trace tied to its decided chunks before
counting (same checks as the census leg). The union
is Python set arithmetic, re-derived in tests, not
one Lean theorem over 71 traces.

proof/Sbpf.lean gains census monotonicity /
reachable-site restriction theorems after the census
layer:

  takenObserved_append / fallObserved_append
              an observed taken / fallthrough edge
              stays observed when more edges append.
  testBit_sitesBitmap_append_left / _right
              a visited site stays visited when more
              visited sites append on either side.
  branchOutcome_both_append_edges
              a both-successors outcome survives
              appending edges.
  branchOutcome_unvisited_append_edges
              an unvisited outcome is unchanged by
              appending edges (edges alone cannot
              visit a site).
  branchOutcome_ne_unvisited_append_visited
              a visited outcome stays visited when
              the visited list grows by append.
  distinctSites_subset_visited
              restriction: a trace whose pcs all lie
              in a visited list contributes only
              distinct sites from that list.
  branchOutcome_fall_successor /
  branchOutcome_taken_successor
              a visited jump with an observed
              fallthrough (resp. taken) successor is
              both or fallOnly (resp. takenOnly):
              never unvisited, noSuccessor, or the
              opposite single-successor class.
  trace_fallthrough_outcome
              a trace splitting around pc, pc + 1
              classifies pc both or fallOnly under
              its own bitmap and edge list.

Labels, plainly: visited means visited by these 71
executions; unvisited does not mean unreachable (the
differential ring reaches 3296, 3300 and 3367, which
no decided execution visits), and no theorem here
bounds the reachable set from above -- the
monotonicity theorems restrict how the census can
move as executions append, not which sites an
unrun input can reach. Distinct kernel-decided
inputs go from sixty-eight to seventy-one.
Whole-program model-to-ELF equivalence is not
proved. Agreement with Agave is not claimed; the
inputs are bridge-fixture serializations, not
validator transactions.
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
import sbpf_deserialize as de  # noqa: E402
import sbpf_signed as ss  # noqa: E402
import sbpf_signer_matrix as sm  # noqa: E402
import sbpf_site_census as sc  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = "memo-census-push-2026-12-27.json"

NEW_THEOREMS = [
    "siteCensus_segments",
    "takenObserved_append",
    "fallObserved_append",
    "testBit_sitesBitmap_append_left",
    "testBit_sitesBitmap_append_right",
    "branchOutcome_both_append_edges",
    "branchOutcome_unvisited_append_edges",
    "branchOutcome_ne_unvisited_append_visited",
    "distinctSites_subset_visited",
    "branchOutcome_fall_successor",
    "branchOutcome_taken_successor",
    "trace_fallthrough_outcome",
]

AXIOM_THEOREMS = [*de.AXIOM_THEOREMS, *NEW_THEOREMS]

# (label, layout, signers, data, accounts override,
# account description, chunk steps). The 10,000-byte
# case is chunked at 1,250 steps: its 2,500-step
# chunk decide peaks above the memory ceiling and is
# OOM-killed, the smaller chunks fit; chunk size is
# recorded per case in the receipt.
CASES = [
    ("zero-accounts-invalid-after-10000",
     (), (), b"a" * 10000 + b"\xff", [],
     "zero accounts; memo data is 10000 'a' bytes "
     "then 0xff, invalid UTF-8 from byte 10000",
     1250),
    ("zero-accounts-truncated-three-byte",
     (), (), b"\xe2\x82", [],
     "zero accounts; memo data is e2 82, a truncated "
     "three-byte UTF-8 sequence", 2500),
    ("zero-accounts-invalid-continuation",
     (), (), b"\xe2\xcc", [],
     "zero accounts; memo data is e2 cc, a "
     "three-byte lead with an invalid continuation "
     "byte", 2500),
]

# Interpreter-only ring: the boundary below the
# five-digit formatting range (from byte 9999, no new
# sites) and three shapes reaching sites no decided
# execution visits (3296, 3300, 3367), the standing
# counterexamples to reading unvisited as
# unreachable.
DIFFERENTIALS = [
    ("zero-accounts-invalid-after-9999",
     (), (), b"a" * 9999 + b"\xff", []),
    ("zero-accounts-single-three-byte-lead",
     (), (), b"\xe0", []),
    ("zero-accounts-single-four-byte-lead",
     (), (), b"\xf0", []),
    ("zero-accounts-truncated-four-byte",
     (), (), b"\xf0\x99", []),
]

LIMITS = [
    "proved is the Lean census monotonicity / "
    "reachable-site restriction layer (appending "
    "edges or visited sites never un-visits a site "
    "or loses a both-successors outcome, an "
    "unvisited outcome is unchanged by appending "
    "edges alone, a trace inside a visited list "
    "contributes only sites from that list, a "
    "visited jump with an observed successor is "
    "both or the matching single-successor class) "
    "plus kernel-decided facts: the siteCensus "
    "count list over the packed whole text, visited "
    "bitmap and jump-edge list of the seventy-one "
    "decided executions, sitesBitmap of the visited "
    "list equalling that bitmap, and three further "
    "complete executions reaching previously "
    "unvisited conditional-jump successors; "
    "whole-program model-to-ELF equivalence for "
    "the Memo acceptance rule is not proved -- a "
    "census of what seventy-one executions visited "
    "says nothing about what the ELF does on any "
    "other input, and seventy-one kernel-decided "
    "inputs agreeing exactly does not prove it for "
    "any other input",
    "visited means visited by these seventy-one "
    "executions and unvisited does not mean "
    "unreachable: the differential ring's "
    "single-three-byte-lead, single-four-byte-lead "
    "and truncated-four-byte shapes reach pcs 3296, "
    "3300 and 3367, which no decided execution "
    "visits, and other account shapes, keys, memo "
    "contents and serializations may reach further "
    "sites, branch outcomes and syscall sites; the "
    "monotonicity theorems restrict how the census "
    "moves as executions append and do not bound "
    "the reachable set from above",
    "the visited and edge unions are Python set "
    "arithmetic over the traces in the checked-in "
    "bridge receipts plus the three new cases, "
    "re-derived in tests, not one Lean theorem "
    "over seventy-one traces; each prior trace is "
    "tied to its kernel-decided chunks before "
    "counting (trace sha256 re-derives, chunk steps "
    "cover the trace, every packed trace segment "
    "re-derives from its trace segment, and "
    "packTrace is proved injective at base 8192 "
    "above every pc), and the new cases' traces "
    "are decided chunk by chunk in this leg, but "
    "the union step itself is exercised, not "
    "kernel-decided; the earlier census receipt "
    "remains a snapshot over its sixty-five "
    "executions and is not retroactively changed "
    "by this leg",
    "the census decide is over literals: the packed "
    "whole text (Python-packed from the pinned "
    "fixture, hash-pinned, pages and packing "
    "re-derived in tests), the visited bitmap "
    "(kernel-decided to be sitesBitmap of the "
    "visited list, so its set bits are exactly "
    "that list by testBit_sitesBitmap) and the "
    "observed jump-edge list (503 distinct edges "
    "out of jump sites, of 3,543 distinct edges "
    "overall; the classification theorems tie an "
    "observed edge to trace adjacency when the "
    "edge list is a trace's traceEdges, but "
    "constructing the union edge list from "
    "seventy-one traces is Python-side)",
    "branch outcome classes are over the observed "
    "edges of these executions: both means both "
    "successors were observed at least once across "
    "the seventy-one traces, takenOnly / fallOnly "
    "mean only that successor was observed, "
    "noSuccessor would mean a visited jump site no "
    "trace continued from (none occurs); the "
    "movement from the sixty-eight-execution "
    "census (both 126, taken only 54, fallthrough "
    "only 115, unvisited 334) to seventy-one (both "
    "129, taken only 51, fallthrough only 116, "
    "unvisited 333) is Python-derived from the two "
    "unions and re-derived in tests; the "
    "monotonicity theorems state the direction "
    "such movement can take in general, not these "
    "concrete counts",
    "the three new executions each pin one shape: "
    "invalid UTF-8 from byte 10000 (the five-digit "
    "error-line formatting range, with from-byte "
    "9999 exercised only in the differential ring "
    "reaching none of the new sites), a truncated "
    "three-byte sequence and a three-byte lead "
    "with an invalid continuation; neighbouring "
    "shapes (single three-/four-byte leads, "
    "truncated four-byte) are interpreter-exercised "
    "only, and no theorem here states UTF-8 "
    "validation or decimal formatting in general",
    "only two of the ELF's 67 abort call sites and "
    "all five sol_log_ sites are visited by the "
    "seventy-one executions; the remaining abort "
    "sites are unvisited, not proved unreachable, "
    "and no theorem here states that every "
    "reachable abort or log site behaves as "
    "modelled",
    "the opcode-level census is Python-derived "
    "from the decoded starts and re-derived in "
    "tests; the kernel-decided census is at "
    "instruction-kind level, not opcode level",
    "each execution chunk, the census decide, the "
    "bitmap decide and the mutants run in their "
    "own Lean process in a bounded pool of two "
    "against a content-hash-keyed olean cache (a "
    "changed Sbpf.lean hash is never reused; no "
    "incremental chunk caching); the census "
    "decide runs as eight segment decides in one "
    "process joined by siteCensus_segments (the "
    "whole-list decide peaks above the memory "
    "ceiling, about 5.8 GB RSS alone, and is "
    "OOM-killed; the segmented form peaks about "
    "4.1 GB) and the 10,000-byte case is chunked "
    "at 1,250 steps for the same reason (its "
    "2,500-step chunk decide peaks about 5.7 GB "
    "alone and is OOM-killed); a fragment "
    "process killed silently (nonzero exit, no "
    "output -- an OOM kill, never a decide "
    "verdict, which always prints) is retried up "
    "to three attempts with the count recorded "
    "per chunk, boundary and mutant in the "
    "receipt; recorded seconds are wall time on "
    "the build machine, not a bound",
    "the serialized inputs are the bridge fixture, "
    "not validator transactions; LiteSVM/Agave "
    "agreement for these shapes is not re-run "
    "here, and how a real transaction's account "
    "metas merge into this serialization is "
    "outside the decided facts",
    "agreement with Agave is not claimed; "
    "compute-unit and heap limits, CPI and every "
    "input not run are unchecked",
]


def push_cases(elf):
    loaded = wt.whole_text(elf)["_loaded"]
    program_key = chain.b58decode(mb.MEMO_PROGRAM_ID)
    cases = []
    for (label, layout, signers, data, accounts,
         account, chunk_steps) in CASES:
        row = ss._run_case(loaded, program_key, layout,
                           signers, data, chunked=True,
                           accounts=accounts,
                           chunk_steps=chunk_steps)
        cases.append({"label": label,
                      "account": account, **row})
    return cases


def prior_cases(receipts_dir=sc.RECEIPTS):
    """Every previously kernel-decided case: all
    bridge receipts except this leg's own and later
    legs' receipts (the site census and
    deserialization receipts included), each trace
    tied to its decided chunks. This census is a
    snapshot over its 68 prior / 71 total executions;
    the serialized-entry and census-abort legs do not
    retroactively change that count."""
    return sc.prior_cases(
        receipts_dir,
        exclude={OWN_RECEIPT,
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


def _proved(cases, data, kernel):
    c = data
    cond = c["conditional_jump_outcomes"]
    ja = c["ja_outcomes"]
    call = c["call_rows"]
    before = c["prior_census"]
    bcond = before["conditional_jump_outcomes"]
    proved = [
        "siteCensus_segments: the census count list "
        "is its eight segments (starts, kind totals, "
        "kind visited, conditional total, conditional "
        "outcome counts, ja total, ja outcome counts, "
        "call/syscall rows) over the decoded sites, "
        "the decomposition the segmented census "
        "decide rewrites with (semantics model)",
        "takenObserved_append / fallObserved_append "
        "and testBit_sitesBitmap_append_left / "
        "testBit_sitesBitmap_append_right: an "
        "observed taken or fallthrough edge stays "
        "observed when more edges append, and a "
        "visited site's bitmap bit stays set when "
        "more visited sites append on either side "
        "(semantics model)",
        "branchOutcome_both_append_edges, "
        "branchOutcome_unvisited_append_edges and "
        "branchOutcome_ne_unvisited_append_visited: "
        "a both-successors outcome survives "
        "appending edges, an unvisited outcome is "
        "unchanged by appending edges alone, and a "
        "visited outcome stays visited when the "
        "visited list grows by append, so appending "
        "executions can only move conditional jumps "
        "out of unvisited / single-successor classes "
        "toward both, never back (semantics model)",
        "distinctSites_subset_visited: a trace whose "
        "pcs all lie in a visited list contributes "
        "only distinct sites from that list, the "
        "reachable-site restriction the census union "
        "relies on when it counts a new trace "
        "against the prior visited set (semantics "
        "model)",
        "branchOutcome_fall_successor / "
        "branchOutcome_taken_successor and "
        "trace_fallthrough_outcome: a visited jump "
        "with an observed fallthrough (resp. taken) "
        "successor is both or fallOnly (resp. "
        "takenOnly), and a trace splitting around "
        "pc, pc + 1 classifies pc both or fallOnly "
        "under its own bitmap and edge list "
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
            f"halting with r0 {interp['r0']} at pc "
            f"{interp['final_pc']} with logs "
            f"{interp['logs']}; {interp['steps']:,} "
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
        f"the visited union grows from "
        f"{before['visited_count']} sites over the "
        f"{before['total_cases']} prior decided "
        f"executions ({before['total_steps']:,} "
        f"steps, conditional both-successors "
        f"{bcond['both']}, taken only "
        f"{bcond['takenOnly']}, fallthrough only "
        f"{bcond['fallOnly']}, unvisited "
        f"{bcond['unvisited']}) to "
        f"{c['visited_count']} over "
        f"{c['total_cases']} ({c['total_steps']:,} "
        "steps) with the three new executions, "
        "each contributing the new sites listed "
        "above; every visited pc is an instruction "
        "start (asserted in the census derivation "
        "and re-derived in tests) (these "
        "executions)")
    return proved


def build_receipt(elf=None):
    elf = elf if elf is not None else FIXTURE.read_bytes()
    elf_sha = hashlib.sha256(elf).hexdigest()
    whole = wt.whole_text(elf)
    bound = ss.dst_bound(elf)
    all_slots = sc.sim.al.sb.ds.all_slot_dst_bound(elf)
    cases = push_cases(elf)
    data = census_data(elf, cases)
    diffs = sc.differentials(elf, data, DIFFERENTIALS)
    kernel = ss.kernel_check(elf, whole, cases)
    overlay = sm.overlay_kernel_check(cases)
    census_kernel = sc.census_kernel_check(
        elf, data, generator="sbpf_census_push.py")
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
    proved = _proved(cases, data, kernel) if (
        kernel.get("ok")
        and axioms.get("standard_only")
        and escapes["escapes"] == []
        and bound["bound_holds"]
        and all_slots["bound_holds"]
        and all(case["agree"] for case in cases)
        and whole["unsupported_starts"] == 0
        and sum(cond.values())
        == data["conditional_jump_total"]
        and data["jump_offset_zero_sites"] == []
        and len(data["counts"]) == 44) else []
    return {
        "kind": "memo-census-push",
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
        "census": data,
        "differentials": diffs,
        "kernel_check": kernel,
        "axiom_audit": axioms,
        "escape_audit": {"escapes": escapes["escapes"]},
        "proved": proved,
        "proved_note": "proved is the Lean census "
                       "monotonicity / reachable-site "
                       "restriction layer plus "
                       "kernel-decided facts: the "
                       "siteCensus count list over the "
                       "visited bitmap and jump-edge "
                       "list of the seventy-one "
                       "decided executions, the bitmap "
                       "equality, and three further "
                       "complete executions reaching "
                       "previously unvisited "
                       "conditional-jump successors; "
                       "visited is not reachable in "
                       "general, unvisited does not "
                       "mean unreachable, and "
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
        "# Memo census push over the kernel-decided "
        "executions",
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
        f"{c['unvisited_count']} unvisited, up from "
        f"{before['visited_count']} over "
        f"{before['total_cases']} executions. "
        "Visited is not reachable in general and "
        "unvisited does not mean unreachable.",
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
        description="Build the Memo census-push "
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
          and receipt["proved"]
          and all(case["agree"]
                  for case in receipt["cases"]))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
