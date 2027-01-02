"""Slice hypothesis P attacked: trajectory agreement
instead of an abstract invariant, agreement discharged
for the exact first-N slice, three further Memo
executions kernel decided, census re-decided over 92
executions.

proof/Sbpf.lean shrinks P and discharges its agreement
half:

  ProgAgreeAt / AgreeUpTo
              agreement at one pc, and along the
              trajectory actually visited within a
              fuel bound (nothing at fuel zero, no
              condition on unvisited states).
  runFuel_congr_of_agreeUpTo /
  traceFuel_congr_of_agreeUpTo
              the restriction lemmas at trajectory
              strength.
  agreeUpTo_of_le
              agreement at a larger fuel bound implies
              it at every smaller bound.
  slice_invariant_iff_agreeUpTo_all
              the shrink is exact: an invariant package
              P for a state exists iff trajectory
              agreement holds at every fuel, so what
              remains assumed is trajectory agreement
              itself, stated as such.
  lookup_eq_fSyscallAt
              the slice program's List.lookup syscall
              table and the fast program's fSyscallAt
              scan are the same function.
  fpSliceSlots / fpSlice_agreeAt
              the exact slice cut from a fast program
              (consecutive paged slots from a base pc)
              agrees with the whole program, instruction
              and syscall, at every pc in the slice with
              one guard slot after it for an lddw second
              half. No hypothesis on the slot bytes.
  agreeUpTo_of_trace_mem
              agreement at every pc of a trace is
              trajectory agreement within that fuel.
  serEntry_slice_outcome_trace_of_agreeUpTo
              the composed slice statement at one fuel
              under trajectory agreement instead of P.
  serEntry_fpSlice_outcome_trace_of_trace_bound
              first-N exact slice composed: the only
              remaining hypothesis is that every pc of
              the whole-program trace at that fuel lies
              in [base, base + N) and inside the text.
  serEntry_wholeSlice_outcome_trace_of_trace_bound
              whole-text slice: the only remaining
              hypothesis is trace pcs below the slot
              count.

What remains assumed, plainly: that a given execution
stays in the stated slice range (equivalently its
trace pcs lie there). The entrypoint slice does not
contain a whole execution: the decided traces leave
[282, 794) at step 4 (pc 803), so the 512-slot slice
covers only that prefix, while the whole-text slice
covers a decided execution exactly when its trace pcs
are below the 7,233 slot count, recorded per case.
The kernel decide over the exact 512-slot entrypoint
slice bytes against the paged whole text cross-checks
the Python slicing/paging encoding of those bytes; the
agreement theorem itself needs no decide. Unvisited
does not mean unreachable: opcode 0xaf at 2985 / 2992
and 65 of 67 abort sites stay unvisited under every
swept shape. Whole-program equivalence is not proved.
Agreement with Agave is not claimed.

Differential search for this leg swept, against the
89-execution visited/edge union: three-byte memo
triples over an interesting-byte alphabet, sampled
codepoints across the Unicode range, memo lengths and
patterns, signer/unsigned account counts, random and
leading-zero signer keys, account field shapes,
compact overlapping account slots on a count grid,
and single-byte / u64 mutations at structural offsets
of zero-account, signer, unsigned-with-data and
two-account serializations. No swept shape reached a
new site, the unvisited 0xaf opcode sites 2985 /
2992, or a new abort site: every abort still ended at
pc 1832 (panic handler) or 1834 (allocation failure),
the two already visited of 67; unvisited does not
mean unreachable. What the search found is decided
here, each case flipping a distinct one-sided
conditional jump to both-successors with no new site:

  zero-accounts-language-tag-codepoint
              memo is U+E0001 (f3 a0 80 81), logged
              escaped as \\u{e0001}: 2,278 steps in
              1 chunk, flipping the one-sided jump at
              4408 (taken successor 4401, the escape
              loop back-edge), model agrees.
  zero-accounts-cjk-ext-b-codepoint
              memo is U+20000 (f0 a0 80 80): 1,579
              steps in 1 chunk, flipping the
              one-sided jump at 4440 (taken successor
              4442), model agrees.
  signer-data-length-field-one
              one signer (key 0x07 * 32) whose
              account-data-length field is rewritten
              from 0 to 1 in an otherwise well-formed
              serialization of memo "hi", so the
              deserializer advance and every later
              field shift: 14,172 steps in 6 chunks,
              flipping the one-sided jump at 3348
              (taken successor 3284), logging the
              signer then invalid UTF-8 from byte 4;
              model accepts "hi", agree false. A
              malformed serialization no validator
              transaction presents (a well-formed
              one-byte account data slot spends the
              realloc headroom and alignment pad this
              buffer does not).

Census over 92 executions (89 prior + 3 new):
3,358 of 7,024 instruction starts visited (47.8%,
unchanged -- no new site), conditional jumps
both-successors 154 (from 151), taken only 43
(unchanged), fallthrough only 100 (from 103),
unvisited 332; ja taken observed 85, unvisited
172; distinct edges 3,587, jump edges 536. Census
count list and visited bitmap kernel-decided again
over the new literals, same three census mutants
plus per-case packed/r0 mutants, chunk-boundary
overlay mutants for the six-chunk case, and the
slice-agreement opcode mutant rejected. Earlier
census receipts are snapshots over their 65 / 71 /
74 / 77 / 80 / 83 / 86 / 89 executions and are not
retroactively changed: this receipt is named in
their later-receipt exclusions, and this leg's prior
set is every bridge receipt except its own, each
trace tied to its decided chunks before counting.
The union is Python set arithmetic, re-derived in
tests, not one Lean theorem over 92 traces.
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
import sbpf_outcome_trace as ot  # noqa: E402
import sbpf_signed as ss  # noqa: E402
import sbpf_signer_matrix as sm  # noqa: E402
import sbpf_site_census as sc  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = "memo-slice-p-2026-12-28.json"

NEW_THEOREMS = [
    "runFuel_congr_of_agreeUpTo",
    "traceFuel_congr_of_agreeUpTo",
    "agreeUpTo_of_le",
    "slice_invariant_iff_agreeUpTo_all",
    "lookup_eq_fSyscallAt",
    "fpSlice_agreeAt",
    "agreeUpTo_of_trace_mem",
    "serEntry_slice_outcome_trace_of_agreeUpTo",
    "serEntry_fpSlice_outcome_trace_of_trace_bound",
    "serEntry_wholeSlice_outcome_trace_of_trace_bound",
]

AXIOM_THEOREMS = [*ot.AXIOM_THEOREMS, *NEW_THEOREMS]

# The exact entrypoint slice decided against the paged
# whole text: first 512 slots from the entry pc, plus
# the guard slot completing an lddw at pc 793.
SLICE_BASE = 282
SLICE_N = 512
SLICE_SEGMENTS = 4

# (label, shape, data, account description). Shape
# "zero" is a well-formed zero-account serialization
# of the memo data; "signer-datalen1" is a one-signer
# serialization (key 0x07 * 32, owner zero, lamports
# 1000000, writable) with the account-data-length
# field at offset 88 rewritten from 0 to 1.
CASES = [
    ("zero-accounts-language-tag-codepoint",
     "zero", "\U000e0001".encode(),
     "zero accounts; memo data is f3 a0 80 81, "
     "U+E0001 LANGUAGE TAG"),
    ("zero-accounts-cjk-ext-b-codepoint",
     "zero", "\U00020000".encode(),
     "zero accounts; memo data is f0 a0 80 80, "
     "U+20000 CJK UNIFIED IDEOGRAPH-20000"),
    ("signer-data-length-field-one",
     "signer-datalen1", b"hi",
     "one signer account, key 0x07 * 32, owner "
     "zero, lamports 1000000, writable, with the "
     "account-data-length field rewritten from 0 "
     "to 1; memo data \"hi\" in the base the "
     "malformed shape is read against"),
]

# Interpreter-only ring: the neighbouring codepoints
# (U+E0000 flips the same jump at 4408, U+20001 the
# same jump at 4440, U+E0020 and U+10000 flip
# nothing) and the data-length field at 2 (same flip
# at 3348).
DIFFERENTIALS = [
    ("zero-accounts-language-tag-base",
     "zero", "\U000e0000".encode(),
     "zero accounts; memo data is U+E0000"),
    ("zero-accounts-cjk-ext-b-next",
     "zero", "\U00020001".encode(),
     "zero accounts; memo data is U+20001"),
    ("zero-accounts-tag-space",
     "zero", "\U000e0020".encode(),
     "zero accounts; memo data is U+E0020"),
    ("zero-accounts-linear-b-codepoint",
     "zero", "\U00010000".encode(),
     "zero accounts; memo data is U+10000"),
    ("signer-data-length-field-two",
     "signer-datalen2", b"hi",
     "one signer account with the "
     "account-data-length field rewritten from 0 "
     "to 2; memo data \"hi\""),
]

AGREE_PATTERN = [True, True, False]

LIMITS = [
    "proved is the Lean attack on the slice "
    "hypothesis P (AgreeUpTo trajectory agreement "
    "replacing the abstract invariant in the "
    "restriction and composed serialized-entry "
    "statements, slice_invariant_iff_agreeUpTo_all "
    "showing the shrink exact in the all-fuel "
    "limit, fpSlice_agreeAt discharging agreement "
    "for the exact first-N slice cut from the fast "
    "program, agreeUpTo_of_trace_mem reducing the "
    "rest to trace pcs, and the composed "
    "serEntry_fpSlice / serEntry_wholeSlice "
    "statements) plus kernel-decided facts: "
    "ProgAgreeAt over the exact 512-slot "
    "entrypoint slice bytes against the paged "
    "whole text, the siteCensus count list over "
    "the packed whole text, visited bitmap and "
    "jump-edge list of the ninety-two decided "
    "executions, sitesBitmap of the visited list "
    "equalling that bitmap, and three further "
    "complete executions; whole-program "
    "model-to-ELF equivalence for the Memo "
    "acceptance rule is not proved -- ninety-two "
    "kernel-decided inputs agreeing or disagreeing "
    "exactly as recorded does not prove it for "
    "any other input",
    "what remains assumed is stated exactly: a "
    "given execution stays in the slice range, "
    "equivalently every pc of its whole-program "
    "trace at the stated fuel lies in [base, "
    "base + N) and inside the text (whole-text "
    "slice: below the 7233 slot count). Agreement "
    "at those pcs is discharged by "
    "fpSlice_agreeAt, but no theorem here shows "
    "any input's trace stays in a proper slice: "
    "the three decided traces leave the 512-slot "
    "entrypoint slice [282, 794) at step 4 (pc "
    "803), so that slice covers only the prefix, "
    "and the whole-text bound holds for these "
    "traces (pc_max 7232) as a recorded property "
    "of the decided traces, not for executions "
    "in general; an execution whose trace reaches "
    "the guard slot pc or beyond is not covered "
    "by the whole-text statement, and running at "
    "a fuel boundary means fuel exhausted, not "
    "success",
    "the slice-agreement kernel decide "
    "cross-checks the Python slicing/paging "
    "encoding of the exact 512-slot entrypoint "
    "slice literal against the paged whole-text "
    "literal (four 128-pc segments, opcode-flipped "
    "mutant rejected); fpSlice_agreeAt itself is "
    "proved for the fp-derived slice for every "
    "fast program and needs no decide, and "
    "neither statement shows the slice literal "
    "is the ELF's bytes by a Lean theorem -- that "
    "encoding is Python-side, re-derived from the "
    "pinned fixture in tests",
    "visited means visited by these ninety-two "
    "executions and unvisited does not mean "
    "unreachable: no swept shape (three-byte memo "
    "triples over an interesting-byte alphabet, "
    "sampled codepoints, memo lengths and "
    "patterns, signer/unsigned counts, random and "
    "leading-zero signer keys, account field "
    "shapes, compact overlapping account slots, "
    "single-byte and u64 mutations at structural "
    "offsets of four base serializations) reached "
    "a new site, the unvisited 0xaf opcode sites "
    "2985 / 2992 or a new abort site, and other "
    "account shapes, keys, memo contents and "
    "serializations may reach further sites, "
    "branch outcomes and syscall sites",
    "only two of the ELF's 67 abort call sites "
    "(1832 panic handler, 1834 allocation "
    "failure) and all five sol_log_ sites are "
    "visited by the ninety-two executions; the "
    "remaining abort sites are unvisited, not "
    "proved unreachable, and no theorem here "
    "states that every reachable abort or log "
    "site behaves as modelled; the three decided "
    "cases halt at the exit pc 322 (two logging "
    "the memo, one logging the signer and "
    "invalid UTF-8 from byte 4) and reach no "
    "abort site",
    "the signer-data-length case is a malformed "
    "serialization a real runtime never presents: "
    "the account-data-length field claims one "
    "data byte in a buffer laid out for zero, "
    "without the realloc headroom and alignment "
    "pad a well-formed one-byte slot spends, so "
    "later fields shift; the acceptance model "
    "(one signer, valid memo \"hi\") accepts "
    "while the ELF logs invalid UTF-8 from byte "
    "4, recorded per case (agree false), a "
    "statement about the model's stated input "
    "domain, not about well-formed inputs; the "
    "two codepoint cases are well-formed "
    "serializations and agree with the model",
    "the visited and edge unions are Python set "
    "arithmetic over the traces in the checked-in "
    "bridge receipts plus the three new cases, "
    "re-derived in tests, not one Lean theorem "
    "over ninety-two traces; each prior trace is "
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
    "eighty-six and eighty-nine executions and "
    "are not retroactively changed by this leg "
    "(this receipt is named in their "
    "later-receipt exclusions)",
    "the census decide is over literals: the "
    "packed whole text (Python-packed from the "
    "pinned fixture, hash-pinned, pages and "
    "packing re-derived in tests), the visited "
    "bitmap (kernel-decided to be sitesBitmap of "
    "the visited list, so its set bits are "
    "exactly that list by testBit_sitesBitmap) "
    "and the observed jump-edge list (536 "
    "distinct edges out of jump sites, of 3,587 "
    "distinct edges overall; the classification "
    "theorems tie an observed edge to trace "
    "adjacency when the edge list is a trace's "
    "traceEdges, but constructing the union edge "
    "list from ninety-two traces is Python-side)",
    "branch outcome classes are over the observed "
    "edges of these executions: both means both "
    "successors were observed at least once "
    "across the ninety-two traces, takenOnly / "
    "fallOnly mean only that successor was "
    "observed, noSuccessor would mean a visited "
    "jump site no trace continued from (none "
    "occurs); the movement from the "
    "eighty-nine-execution census (both 151, "
    "taken only 43, fallthrough only 103, "
    "unvisited 332) to ninety-two (both 154, "
    "taken only 43, fallthrough only 100, "
    "unvisited 332) is Python-derived from the "
    "two unions and re-derived in tests -- each "
    "new case flips exactly one fallthrough-only "
    "jump (4408, 4440 and 3348, via their taken "
    "successors 4401, 4442 and 3284) to "
    "both-successors and visits no new site, so "
    "the visited count is unchanged; the "
    "restriction theorems state the direction "
    "such movement can take in general, not "
    "these concrete counts",
    "the three new executions each pin one shape: "
    "the U+E0001 language-tag memo, the U+20000 "
    "CJK extension B memo and the signer "
    "data-length field rewritten to one; "
    "neighbouring shapes (U+E0000, U+20001, "
    "U+E0020, U+10000, the data-length field at "
    "two) are interpreter-exercised only, and no "
    "theorem here states escape formatting, "
    "codepoint classification or deserializer "
    "behaviour in general",
    "the opcode-level census is Python-derived "
    "from the decoded starts and re-derived in "
    "tests; the kernel-decided census is at "
    "instruction-kind level, not opcode level, "
    "and opcode 0xaf (sites 2985 / 2992) remains "
    "the one unvisited opcode",
    "each execution chunk, the census decide, the "
    "bitmap decide, the slice-agreement segments "
    "and the mutants run in their own Lean "
    "process in a bounded pool (two workers by "
    "default; the worker count this build used "
    "is recorded in kernel_check, and a "
    "one-worker build under the memory ceiling "
    "decides the same fragments) against a "
    "content-hash-keyed olean cache (a changed "
    "Sbpf.lean hash is never reused; no "
    "incremental chunk caching); the census "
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


def slice_p_cases(elf):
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
    decided trace stays below the slot count (the
    whole-text slice bound) and how long its prefix
    stays in the 512-slot entrypoint slice."""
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
            "entry_slice_base": SLICE_BASE,
            "entry_slice_n": SLICE_N,
            "entry_slice_prefix_steps": prefix,
            "entry_slice_exit_pc": exit_pc,
        })
    return rows


def render_slice_agreement_fragment(elf, whole,
                                    segment,
                                    tamper=False):
    """Lean fragment kernel-deciding ProgAgreeAt
    between the whole program over the paged text
    literal and progOfSlice over the exact slice slot
    literal, for one 128-pc segment of the 512-slot
    entrypoint slice. tamper flips the opcode byte of
    the segment's first slot; agreement must fail
    there and the decide must be rejected. This
    cross-checks the Python slicing/paging encoding;
    fpSlice_agreeAt proves agreement for the
    fp-derived slice without a decide."""
    loaded = whole["_loaded"]
    slots = [list(s) for s in slice_slots(elf)]
    seg_len = SLICE_N // SLICE_SEGMENTS
    if tamper:
        i = segment * seg_len
        slots[i][0] = (slots[i][0] + 1) % 256
    lines = [
        "-- Generated by proof/sbpf_slice_p.py from the",
        "-- pinned Memo ELF; do not edit by hand.",
        "import Sbpf",
        "",
        "namespace MeridianSbpf",
        "",
    ]
    lines += ss._page_list_literal("slicePTextPages",
                                   loaded["text"])
    lines += ["", "def slicePSyscalls : "
              "List (Nat × Syscall) := ["]  # noqa: RUF001
    for pc, name in whole["syscalls"].items():
        lines.append(
            f"  ({pc}, {sbpf_slice.lean_syscall(name)}),")
    lines += [
        "]",
        "",
        "def slicePFProg : FProg where",
        "  textPages := slicePTextPages",
        f"  slotsPerPage := {ss.PAGE_SIZE // 8}",
        f"  slotCount := {whole['slots']}",
        "  syscalls := slicePSyscalls",
        f"  textOffset := {whole['text_offset']}",
        f"  imageLen := {whole['image_len']}",
        f"  textLen := {whole['text_len']}",
        "",
        "def slicePSlots : List (List Nat) := [",
    ]
    for slot in slots:
        lines.append(f"  {slot},")
    lines += [
        "]",
        "",
        "def slicePProg : Prog :=",
        f"  progOfSlice {SLICE_BASE} slicePSlots "
        "slicePSyscalls",
        f"    {whole['text_offset']} "
        f"{whole['image_len']} {whole['text_len']}",
        "",
        "set_option maxRecDepth 100000 in",
        f"example : ((List.range {seg_len}).map "
        f"fun i => {SLICE_BASE + segment * seg_len} + i)"
        ".all (fun pc => decide (ProgAgreeAt "
        "(absProg slicePFProg) slicePProg pc)) = true",
        "    := by decide +kernel",
        "",
        "end MeridianSbpf",
        "",
    ]
    return "\n".join(lines)


def slice_agreement_kernel_check(elf, whole):
    """Kernel-decide the four 128-pc agreement segments
    plus the opcode-flipped mutant, each in its own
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
        ("slice-agree-mutant",
         render_slice_agreement_fragment(
             elf, whole, 0, tamper=True),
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
        "runFuel_congr_of_agreeUpTo and "
        "traceFuel_congr_of_agreeUpTo: agreement along "
        "the trajectory actually visited within fuel n "
        "(AgreeUpTo), with equal geometry, makes the "
        "fuel-n outcome and pc trace of two programs "
        "identical -- no invariant over unvisited "
        "states (semantics model)",
        "agreeUpTo_of_le: trajectory agreement at a "
        "larger fuel bound implies it at every smaller "
        "bound (semantics model)",
        "slice_invariant_iff_agreeUpTo_all: an abstract "
        "invariant package P for a state (entry in P, "
        "agreement at every P pc, preservation under "
        "running steps) exists iff trajectory agreement "
        "holds at every fuel, so shrinking P to "
        "AgreeUpTo loses nothing in the all-fuel limit "
        "and assumes strictly less at each fuel "
        "(semantics model)",
        "lookup_eq_fSyscallAt: the slice program's "
        "List.lookup syscall table equals the fast "
        "program's fSyscallAt scan for every table and "
        "pc (semantics model)",
        "fpSlice_agreeAt: for every fast program, base "
        "and length, the whole program and the "
        "progOfSlice over the exact slice cut from it "
        "(fpSliceSlots, consecutive paged slots, its "
        "own syscall table) present the identical "
        "instruction and syscall at every pc in the "
        "slice with one guard slot after it and inside "
        "the text -- agreement discharged, no "
        "hypothesis on the slot bytes (semantics model)",
        "agreeUpTo_of_trace_mem: agreement at every pc "
        "of a fuel-n trace is trajectory agreement "
        "within that fuel (semantics model)",
        "serEntry_slice_outcome_trace_of_agreeUpTo: "
        "for a well-formed serialized entry under the "
        "destination bound, trajectory agreement "
        "between whole program and slice within fuel n "
        "gives, at that fuel, one outcome class, "
        "identical pc traces and identical sol_log_ "
        "sequences across fast, slice and whole-program "
        "executions, and the buffer deserializes to "
        "exactly the serialized triple (semantics "
        "model)",
        "serEntry_fpSlice_outcome_trace_of_trace_bound: "
        "the first-N exact slice (fpSliceSlots fp base "
        "(N + 1) with fp's syscall table) composed, "
        "with the only remaining hypothesis that every "
        "pc of the whole-program trace at fuel n lies "
        "in [base, base + N) and inside the text "
        "(semantics model)",
        "serEntry_wholeSlice_outcome_trace_of_trace_"
        "bound: the whole-text exact slice composed, "
        "with the only remaining hypothesis that every "
        "pc of the whole-program trace at fuel n is "
        "below the slot count (semantics model)",
        "kernel decide (four 128-pc segments): "
        "ProgAgreeAt between the whole program over "
        "the paged text literal and progOfSlice over "
        "the exact 512-slot entrypoint slice literal "
        "(slots 282..793 plus guard slot 794, the "
        "pinned ELF's syscall table) at every pc in "
        "[282, 794), cross-checking the Python "
        "slicing/paging encoding of those bytes; the "
        "opcode-flipped mutant is rejected (these "
        "bytes, this slice)",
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
            f"trace bound for {row['label']}: pc_max "
            f"{row['pc_max']} below the "
            f"{row['slot_count']} slot count is "
            f"{row['whole_slice_trace_bound_holds']}, so "
            "the whole-text slice hypothesis holds for "
            "this decided trace; its prefix inside the "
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
    cases = slice_p_cases(elf)
    data = census_data(elf, cases)
    diffs = differentials(elf, data)
    bounds = trace_bounds(cases, whole)
    kernel = ss.kernel_check(elf, whole, cases)
    overlay = sm.overlay_kernel_check(cases)
    census_kernel = sc.census_kernel_check(
        elf, data, generator="sbpf_slice_p.py")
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
        "kind": "memo-slice-p",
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
        "proved_note": "proved is the Lean attack on "
                       "the slice hypothesis P "
                       "(trajectory agreement "
                       "AgreeUpTo replacing the "
                       "abstract invariant, exact in "
                       "the all-fuel limit by "
                       "slice_invariant_iff_agreeUpTo_"
                       "all; agreement discharged for "
                       "the exact first-N slice cut "
                       "from the fast program by "
                       "fpSlice_agreeAt; composed "
                       "serialized-entry statements "
                       "whose only remaining "
                       "hypothesis is the trace-pc "
                       "bound) plus kernel-decided "
                       "facts: ProgAgreeAt over the "
                       "exact 512-slot entrypoint "
                       "slice bytes against the paged "
                       "whole text, the siteCensus "
                       "count list over the packed "
                       "whole text, visited bitmap "
                       "and jump-edge list of the "
                       "ninety-two decided "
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
            + "; slice-agreement mutant (opcode byte "
            "of slot 282 flipped) is rejected: "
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
        "# Memo slice hypothesis P over the "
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
        description="Build the Memo slice-P receipt.")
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
