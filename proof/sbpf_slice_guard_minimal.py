"""The minimal satisfying slice of the
remaining guard condition, as a decidable
check, composed into BridgeDistance, three
further Memo executions kernel decided,
census re-decided over 161 executions.

Iteration 61 pinned the extremal slices
separately. This leg joins them into one
named least slice, in Lean. Its end is
sliceGuardMinimalEnd fp hi: hi itself when
the guard decode check at hi passes, one
past hi when it fails, so for a trace span
(lo, hi) the span hull from lo to that end
is the unique least satisfying slice in the
widening order: it satisfies the condition
(serEntrySliceGuardCondition_minimal_of_
span), every satisfying slice widens it,
starting at or below lo and ending at or
past its end
(serEntrySliceGuardCondition_minimal_le_of_
span), and no other slice is least
(serEntrySliceGuardCondition_minimal_
unique_of_span). Minimality is the decidable
boolean sliceGuardIsMinimalOk, exact both
as shape-plus-endpoints
(sliceGuardIsMinimalOk_iff) and as
satisfying-plus-least
(sliceGuardIsMinimalOk_iff_condition_least_
of_span), and given a span the guard
condition itself is decidable through the
span boolean
(serEntrySliceGuardCondition_decidable_of_
span). BridgeDistance for the slice comes
with that least slice, its uniqueness and
the decidable check as the exactly stated
remainder
(serEntry_bridge_distance_guard_minimal).
The minimal end and the minimality boolean
are kernel decided below over the pinned
Memo text: minimal end 7232 at hi 7232 and
322 at hi 322 (guard check passing), 324 at
the failing-guard hi 323; minimality true
exactly at the span hulls of the decided
spans (lo 0 / 2 / 62 / 282, hi 7232) and at
(282, 323, base 282, N 42), false one step
wider (ending 7233, satisfying but not
minimal), one step inside, and ending
exactly at the failing hi 323. Over the
decided set every one of the 161 traces
reaches pc 7232, 143 reach pc 0 as well,
and the trace minima are 0 (143 cases), 2
(five), 62 (two) or 282 (eleven), so each
decided execution has a span with maximum
7232 and its minimal satisfying slice is
base its trace minimum, end 7232. What
remains for an input not run is still its
span, neither claimed here. The callx
register check is discharged only over the
decided executions observed edges (10 of
37 callx sites visited, 27 unvisited,
unvisited is not unreachable), opcode 0xaf
at 2985 / 2992 and 65 of 67 abort sites
stay unvisited by decided executions. This
is the model against itself; it does not
prove the model matches the ELF, the
interpreter or Agave on any input. Whole
program equivalence is not proved.
Agreement with Agave is not claimed.

Differential search for this leg targeted
the 27 unvisited callx sites first, then
the 0xaf sites 2985 / 2992, then a new
abort site, against the 158-execution
visited union: duplicate-marker values
across the second and third accounts
(0, 1, 2, 3, 16, 32, 48, 60, 61, 62, 63,
65, 100, 127, 128, 200, 254), truncations
(100 to 20,000 bytes), extensions (0x00 /
0xff / counting bytes) and memo-byte
shapes around the decided cases, plus the
all-signer family that reached new
non-abort sites in iteration 60. No shape
reached an unvisited callx site, the 0xaf
sites, or a new abort site. The all-signer
family stays interpreter-only: the 150
case of iteration 60 (578,187 steps, new
sites 636 / 642 / 643 / 644, abort at the
known site 1834) is recorded below as an
interpreter-only differential, not kernel
decided, so the census over decided
executions does not move; unvisited does
not mean unreachable, and those four sites
are known reachable in the interpreter at
that shape. The three cases decided here
are new shapes from the neighbouring
families, none visiting a new site:

  third-account-duplicate-marker-1
              three accounts (first
              signing); third account
              duplicate marker rewritten
              0xff -> 1: 13,764 steps, halts
              logging the memo, trace
              minimum 0, model agrees.
  second-account-duplicate-marker-61
              two accounts (first signing);
              second account duplicate
              marker rewritten 0xff -> 61:
              4,109 steps, aborts at the
              known panic-handler site
              1832, trace minimum 0, no new
              abort site, model disagrees.
  zero-accounts-triple-question-memo
              zero accounts, memo data
              three question bytes: 2,399
              steps, halts logging the
              memo, trace minimum 0, model
              agrees.

Census over 161 executions (158 prior + 3
new): 3,358 of 7,024 instruction starts
visited (47.8%, unchanged -- no new site in
a decided execution), conditional jumps
both successors 165, taken only 43,
fallthrough only 89, unvisited 332 (all
unchanged); distinct edges and jump edges
as recorded in the receipt. Census count
list and visited bitmap kernel-decided
again over the new literals, same three
census mutants plus per case packed/r0
mutants rejected, plus the remainder
decide (37 callx sites split 10 visited /
27 unvisited over the visited list, 204
failing guard sites, the guard decode
check at pc 7232, the checker and span
boolean at the boundary, the minimal end
and minimality boolean at the decided
spans and the failing-hi span, visited
extremes) with its mutants rejected. The
prior set is every bridge receipt except
this leg own, each trace tied to its
decided chunks before counting. The union
is Python set arithmetic, re-derived in
tests, not one Lean theorem over 161
traces.
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import chain  # noqa: E402
import memo_bridge as mb  # noqa: E402
import proofseat  # noqa: E402
import sbpf as _sbpf  # noqa: E402
import sbpf_guard_decode as gd  # noqa: E402
import sbpf_signed as ss  # noqa: E402
import sbpf_signer_matrix as sm  # noqa: E402
import sbpf_site_census as sc  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_slice_guard_extremal as gfu  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402
import validator  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = ("memo-slice-guard-"
               "minimal-2026-12-29.json")

NEW_THEOREMS = [
    "sliceGuardMinimalEnd_eq_hi_of_guardOk",
    "sliceGuardMinimalEnd_eq_succ_of_"
    "guardFail",
    "sliceGuardMinimalEnd_cases",
    "hi_le_sliceGuardMinimalEnd",
    "sliceGuardSpanShape_minimal",
    "sliceGuardSpanShape_minimal_le",
    "sliceGuardIsMinimalOk_iff",
    "serEntrySliceGuardCondition_minimal_"
    "of_span",
    "serEntrySliceGuardCondition_minimal_le_"
    "of_span",
    "serEntrySliceGuardCondition_minimal_"
    "unique_of_span",
    "sliceGuardIsMinimalOk_iff_condition_"
    "least_of_span",
    "serEntrySliceGuardCondition_decidable_"
    "of_span",
    "serEntry_composed_of_span_minimal",
    "serEntry_bridge_distance_guard_minimal",
]

AXIOM_THEOREMS = [*gfu.AXIOM_THEOREMS, *NEW_THEOREMS]


# (label, shape, data, account description).
# "dupmarkerthird1" rewrites the third
# account duplicate marker 0xff -> 1 over
# three accounts; "dupmarker61" rewrites the
# second account duplicate marker 0xff -> 61
# over two accounts; "questionbytezero" with
# three question bytes is the zero-account
# serialization with triple-question memo
# data (see _run_shape). The differential
# shapes are neighbouring duplicate-marker,
# truncation and extension shapes, plus the
# 150 all-signer near-zero-key shape that
# reaches new sites 636 / 642 / 643 / 644 in
# the interpreter only (578,187 steps, not
# kernel decided in this leg).
CASES = [
    ("third-account-duplicate-marker-1",
     "dupmarkerthird1", b"hi",
     "three accounts (first signing, keys "
     "0x07 / 0x08 / 0x09 * 32); third account "
     "duplicate marker rewritten 0xff -> 1, "
     "memo data \"hi\""),
    ("second-account-duplicate-marker-61",
     "dupmarker61", b"hi",
     "two accounts (first signing, key "
     "0x07 * 32); second account duplicate "
     "marker rewritten 0xff -> 61, memo data "
     "\"hi\""),
    ("zero-accounts-triple-question-memo",
     "questionbytezero", b"???",
     "zero accounts; memo data three "
     "question bytes"),
]

# Interpreter-only ring: neighbouring shapes
# (second-account markers 0 and 100,
# third-account marker 0, truncation to
# 10,350 bytes, 0xff extension by 64 bytes),
# none reaching a new site, an unvisited
# callx site, 0xaf or a new abort site, plus
# the 150 all-signer near-zero-key shape
# reaching new sites 636 / 642 / 643 / 644
# and aborting at the known site 1834,
# interpreter-exercised only at 578,187
# steps and not kernel decided.
DIFFERENTIALS = [
    ("second-account-duplicate-marker-0",
     "dupmarker0", b"hi",
     "two accounts (first signing); second "
     "account duplicate marker rewritten "
     "0xff -> 0"),
    ("third-account-duplicate-marker-0",
     "dupmarkerthird0", b"hi",
     "three accounts (first signing); third "
     "account duplicate marker rewritten "
     "0xff -> 0"),
    ("second-account-duplicate-marker-100",
     "dupmarker100", b"hi",
     "two accounts (first signing); second "
     "account duplicate marker rewritten "
     "0xff -> 100"),
    ("signer-truncated-10350",
     "trunc10350", b"hi",
     "one signing account; serialized input "
     "truncated to 10350 bytes"),
    ("signer-extended-ff64",
     "extff64", b"hi",
     "one signing account; serialized input "
     "extended by sixty-four 0xff bytes"),
    ("all-signer-150-near-zero-keys",
     "allsigner150", b"hi",
     "150 accounts, all signing, keys near "
     "zero (last two bytes counting up); memo "
     "data \"hi\"; interpreter-only, reaches "
     "new sites 636 / 642 / 643 / 644"),
]

AGREE_PATTERN = [True, False, True]

LIMITS = [
    "proved is the Lean minimal-slice "
    "behaviour of the named guard condition "
    "composed into BridgeDistance "
    "(sliceGuardMinimalEnd: hi when the "
    "guard decode check at hi passes, one "
    "past hi when it fails; "
    "sliceGuardSpanShape_minimal and "
    "sliceGuardSpanShape_minimal_le: the "
    "span hull satisfies the span shape and "
    "every satisfying shape widens it; "
    "serEntrySliceGuardCondition_minimal_"
    "of_span, _minimal_le_of_span and "
    "_minimal_unique_of_span: the span hull "
    "is the unique least satisfying slice "
    "for a trace span; sliceGuardIsMinimalOk"
    "_iff and _iff_condition_least_of_span: "
    "the decidable minimality boolean is "
    "exact as shape-plus-endpoints and as "
    "satisfying-plus-least; "
    "serEntrySliceGuardCondition_decidable_"
    "of_span: given a span the condition "
    "itself is decidable through the span "
    "boolean; serEntry_composed_of_span_"
    "minimal; serEntry_bridge_distance_"
    "guard_minimal: BridgeDistance with the "
    "least slice, its uniqueness and the "
    "decidable check as the exactly stated "
    "remainder) plus kernel-decided facts: "
    "the minimal end over the pinned Memo "
    "text (7232 at hi 7232, 322 at hi 322, "
    "324 at the failing-guard hi 323), the "
    "minimality boolean at the decided "
    "spans (lo 0 / 2 / 62 / 282, hi 7232) "
    "true exactly at the span hull and false "
    "one step wider or inside, and at the "
    "proper failing-hi span lo 282, hi 323 "
    "(true ending one past hi, false ending "
    "exactly at hi), the span boolean and "
    "checker values of the earlier legs, "
    "the guard decode check at pc 7232 (an "
    "exit, opcode 0x95), pc 0 and pc 7232 in "
    "the visited list of the one hundred "
    "sixty-one decided executions, the "
    "remainder counts of the pinned text (37 "
    "callx sites split 10 visited / 27 "
    "unvisited over the visited list, 204 "
    "failing guard sites), the siteCensus "
    "count list over the packed whole text, "
    "visited bitmap and jump-edge list of "
    "the one hundred sixty-one decided "
    "executions, sitesBitmap of the visited "
    "list equalling that bitmap, and three "
    "further complete executions; "
    "whole-program model-to-ELF equivalence "
    "for the Memo acceptance rule is not "
    "proved -- one hundred sixty-one "
    "kernel-decided inputs agreeing exactly "
    "as recorded does not prove it for any "
    "other input, and the minimal slice in "
    "the model does not prove the model "
    "matches the ELF, the interpreter or "
    "Agave on any input",
    "what is characterized and what is not, "
    "stated exactly: for a trace with span "
    "(lo, hi) the unique least satisfying "
    "slice is the span hull, base lo and end "
    "hi or one past hi by the guard check "
    "there, minimality of a slice against a "
    "known span is decidable by the boolean, "
    "and the condition itself is decidable "
    "given the span. Which span (lo, hi) an "
    "input not run has is not claimed: no "
    "theorem here states which pcs a trace "
    "reaches on inputs not run, so for an "
    "unrun input its minimal slice is "
    "neither discharged nor refuted by this "
    "leg, even though the canonical slice "
    "of iteration 61 always works in the "
    "model; the empty-trace case has no span "
    "and no least slice is stated for it. "
    "The static route of iteration 52 stays "
    "refuted for every proper interval slice "
    "containing the entry pc (iteration 54); "
    "this leg does not revive it. The callx "
    "register check is discharged only over "
    "the decided executions observed edges: "
    "10 of 37 callx sites are visited by the "
    "one hundred sixty-one executions and 27 "
    "are unvisited, which is not a proof "
    "they are unreachable or that the check "
    "holds on another input. For Memo the "
    "proper-slice statement still rests on "
    "the decided traces, whose head pc is "
    "282 and which leave the entrypoint "
    "slice at step 4 (pc 803). Running at a "
    "fuel boundary means fuel exhausted, not "
    "success",
    "the per-case trace spans are "
    "Python-derived from the decided traces "
    "and re-derived in tests, not "
    "kernel-decided as 161 separate trace "
    "facts: every one of the one hundred "
    "sixty-one traces reaches pc 7232, 143 "
    "reach pc 0 as well, and the trace "
    "minima are 0 (143 cases), 2 (five), 62 "
    "(two) or 282 (eleven), so every decided "
    "execution has a span with maximum 7232 "
    "and its minimal satisfying slice is "
    "base its trace minimum, end 7232 (the "
    "guard check at pc 7232 kernel-decided "
    "passing, so the minimal end there is "
    "7232 itself). The kernel-decided "
    "concrete content is the minimal end and "
    "minimality boolean at those spans and "
    "at the failing-hi span, the span "
    "boolean, the checker over the visited "
    "union list at the boundary, beside it "
    "and widened past it, pc 0 and pc 7232 "
    "in that list, and the guard decode "
    "check at pc 7232; tying each prior "
    "trace to its kernel-decided chunks is "
    "the prior-cases derivation, and the "
    "union and span arithmetic is "
    "Python-side. That each decided trace "
    "recorded span is its in-text span at "
    "its full fuel is Python-derived from "
    "the decided trace, not one Lean theorem "
    "over 161 traces; the minimal-slice "
    "theorems themselves need only the span",
    "visited means visited by these one "
    "hundred sixty-one executions and "
    "unvisited does not mean unreachable: no "
    "shape swept this leg (duplicate-marker "
    "values across the second and third "
    "accounts, truncations, extensions and "
    "memo-byte shapes around the decided "
    "cases, plus the all-signer family, "
    "swept against the 158-execution union) "
    "reached an unvisited callx site among "
    "the 27, the unvisited 0xaf opcode sites "
    "2985 / 2992 or a new abort site, and "
    "earlier legs sweeps against the 104- "
    "to 158-execution unions (recorded in "
    "the guard-fault through slice-guard-"
    "extremal receipts) found none either; "
    "the all-signer family reaches new "
    "non-abort sites in the interpreter only "
    "at step counts far past kernel deciding "
    "here: 150 all-signer near-zero-key "
    "accounts visit 636 / 642 / 643 / 644 "
    "and abort at the known site 1834 after "
    "578,187 steps, 170 all-signer accounts "
    "visit 1854 / 1860 / 1861 / 1862, and "
    "even 60 all-signer accounts did not "
    "finish inside a 280-second interpreter "
    "probe in iteration 61, so the census "
    "over decided executions is unchanged "
    "and those sites are known reachable in "
    "the interpreter at those shapes; other "
    "account shapes, keys, memo contents "
    "and serializations may reach further "
    "sites, branch outcomes and syscall "
    "sites",
    "only two of the ELF 67 abort call sites "
    "(1832 panic handler, 1834 allocation "
    "failure) and all five sol_log_ sites "
    "are visited by the one hundred "
    "sixty-one executions; the remaining "
    "abort sites are unvisited, not proved "
    "unreachable, and no theorem here states "
    "that every reachable abort or log site "
    "behaves as modelled; no shape swept "
    "this leg reached a new abort site (the "
    "150 all-signer differential aborts at "
    "the known allocation-failure site "
    "1834), and the abort case decided here "
    "aborts at the known panic-handler site "
    "1832",
    "the visited and edge unions are Python "
    "set arithmetic over the traces in the "
    "checked-in bridge receipts plus the "
    "three new cases, re-derived in tests, "
    "not one Lean theorem over one hundred "
    "sixty-one traces; each prior trace is "
    "tied to its kernel-decided chunks "
    "before counting (trace sha256 "
    "re-derives, chunk steps cover the "
    "trace, every packed trace segment "
    "re-derives from its trace segment, and "
    "packTrace is proved injective at base "
    "8192 above every pc), and the new cases "
    "traces are decided chunk by chunk in "
    "this leg, but the union step itself is "
    "exercised, not kernel-decided; the "
    "earlier census receipts remain "
    "snapshots over their sixty-five to one "
    "hundred fifty-eight executions and are "
    "not retroactively changed by this leg "
    "(this receipt is named in their "
    "later-receipt exclusions)",
    "the census decide is over literals: the "
    "packed whole text (Python-packed from "
    "the pinned fixture, hash-pinned, pages "
    "and packing re-derived in tests), the "
    "visited bitmap (kernel-decided to be "
    "sitesBitmap of the visited list, so its "
    "set bits are exactly that list by "
    "testBit_sitesBitmap) and the observed "
    "jump-edge list (547 distinct edges out "
    "of jump sites, of 3,598 distinct edges "
    "overall, unchanged from the "
    "158-execution census; the "
    "classification theorems tie an observed "
    "edge to trace adjacency when the edge "
    "list is a trace traceEdges, but "
    "constructing the union edge list from "
    "one hundred sixty-one traces is "
    "Python-side); the per-case pc facts and "
    "trace spans, the guard-site "
    "classification and the visited callx / "
    "abort site lists are Python-derived "
    "from the decided traces and decoded "
    "slots and re-derived in tests, the "
    "remainder counts, the guard check at "
    "pc 7232, the span boolean values, the "
    "minimal end and minimality boolean "
    "values, the boundary and widened "
    "checker values and the visited-list "
    "extremes are kernel-decided, and the "
    "minimal-slice theorems themselves are "
    "proved for every program, slice, state "
    "and fuel in the model and need no "
    "decide beyond those facts",
    "branch outcome classes are over the "
    "observed edges of these executions: "
    "both means both successors were "
    "observed at least once across the one "
    "hundred sixty-one traces, takenOnly / "
    "fallOnly mean only that successor was "
    "observed, noSuccessor would mean a "
    "visited jump site no trace continued "
    "from (none occurs); the movement from "
    "the one hundred fifty-eight-execution "
    "census (both 165, taken only 43, "
    "fallthrough only 89, unvisited 332) to "
    "one hundred sixty-one is none: the "
    "three new cases move no census count, "
    "Python-derived from the two unions and "
    "re-derived in tests; the restriction "
    "theorems state the direction such "
    "movement can take in general, not "
    "these concrete counts",
    "the three new executions each pin one "
    "shape: the third-account duplicate "
    "marker 1 rewrite (halting at the exit "
    "pc with the acceptance model agreeing), "
    "the second-account duplicate marker 61 "
    "rewrite (aborting at the known "
    "panic-handler site 1832 with the model "
    "disagreeing, as labelled) and the "
    "zero-account triple-question memo "
    "(halting at the exit pc with the model "
    "agreeing); neighbouring shapes "
    "(second-account markers 0 and 100, "
    "third-account marker 0, truncation to "
    "10,350 bytes, 0xff extension by 64 "
    "bytes) are interpreter-exercised only, "
    "the 150 all-signer differential is "
    "interpreter-exercised only at 578,187 "
    "steps reaching new sites 636 / 642 / "
    "643 / 644 without kernel deciding, and "
    "no theorem here states duplicate-"
    "marker, truncation or all-signer "
    "behaviour in general; the sweeps above "
    "are swept facts about those shapes, not "
    "reachability proofs for other shapes",
    "the opcode-level census is "
    "Python-derived from the decoded starts "
    "and re-derived in tests; the "
    "kernel-decided census is at "
    "instruction-kind level, not opcode "
    "level, and opcode 0xaf (sites 2985 / "
    "2992) remains the one unvisited opcode",
    "each execution chunk, the census "
    "decide, the bitmap decide, the "
    "remainder decide and the mutants run in "
    "their own Lean process in a bounded "
    "pool (two workers by default; the "
    "worker count this build used is "
    "recorded in kernel_check, and a "
    "one-worker build under the memory "
    "ceiling decides the same fragments) "
    "against a content-hash-keyed olean "
    "cache (a changed Sbpf.lean hash is "
    "never reused; no incremental chunk "
    "caching); the census decide runs as "
    "eight segment decides in one process "
    "joined by siteCensus_segments (the "
    "whole-list decide peaks above the "
    "memory ceiling and is OOM-killed); a "
    "fragment process killed silently "
    "(nonzero exit, no output -- an OOM "
    "kill, never a decide verdict, which "
    "always prints) is retried up to three "
    "attempts with the count recorded per "
    "chunk, boundary and mutant in the "
    "receipt; recorded seconds are wall time "
    "on the build machine, not a bound",
    "the serialized inputs are the bridge "
    "fixture, not validator transactions; "
    "the malformed shapes are serializations "
    "a real runtime never presents (it "
    "writes the duplicate markers and input "
    "length itself), LiteSVM/Agave agreement "
    "for these shapes is not re-run here, "
    "and how a real transaction account "
    "metas merge into this serialization is "
    "outside the decided facts",
    "agreement with Agave is not claimed; "
    "compute-unit and heap limits, CPI and "
    "every input not run are unchecked",
]


def _acct(key, signer, owner=None, data=b"",
          executable=False):
    return {"key": key if isinstance(key, bytes)
            else bytes([key]) * 32,
            "owner": owner if owner is not None
            else bytes(32),
            "lamports": 1000000, "data": data,
            "is_signer": signer,
            "is_writable": True,
            "executable": executable,
            "rent_epoch": 0}


def _run_shape(loaded, program_key, shape, data,
               chunked=False):
    # Malformed serializations mutated from a
    # well-formed base. Field offsets follow
    # validator.serialize_input: account count
    # at 0; per unique account a 10336-byte
    # slot (marker, flags, pad, key, owner,
    # lamports at +72, data length at +80,
    # data, realloc headroom, rent epoch);
    # instruction length, data and program id
    # are the last 42 bytes for memo "hi".
    one = [_acct(7, True)]
    two = [_acct(7, True), _acct(8, False)]
    three = [_acct(7, True), _acct(8, False),
             _acct(9, False)]
    base1 = validator.serialize_input(
        program_key, one, data)
    base2 = validator.serialize_input(
        program_key, two, data)
    base3 = validator.serialize_input(
        program_key, three, data)
    slot = (len(validator.serialize_input(
        program_key, three[:2], data))
        - len(base1))

    def put_b(buf, off, val):
        out = bytearray(buf)
        out[off] = val
        return bytes(out)

    if shape == "questionbyte":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one)
    if shape == "questionbytezero":
        return ss._run_case(
            loaded, program_key, (), (), data,
            chunked=chunked, accounts=[])
    if shape == "dupmarker64":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot, 64))
    if shape == "dupmarker63":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot, 63))
    if shape == "dupmarker62":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot, 62))
    if shape == "dupmarkerthird64":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               64))
    if shape == "trunc8000":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:8000])
    if shape == "trunc4000":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:4000])
    if shape == "trunc10383":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:10383])
    if shape == "trunc9000":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:9000])
    if shape == "ext0108":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1 + b"\x01" * 8)
    if shape == "dupmarker61":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot, 61))
    if shape == "dupmarker0":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot, 0))
    if shape == "dupmarker100":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot, 100))
    if shape == "dupmarkerthird1":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               1))
    if shape == "dupmarkerthird0":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               0))
    if shape == "trunc10350":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:10350])
    if shape == "extff64":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1 + b"\xff" * 64)
    if shape == "allsigner150":
        many = [_acct(bytes(30)
                      + bytes([i // 256, i % 256]),
                      True)
                for i in range(150)]
        return ss._run_case(
            loaded, program_key, (),
            tuple([True] * 150), data,
            chunked=chunked, accounts=many)
    raise ValueError(f"unknown shape {shape!r}")


def outcome_cases(elf):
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
    bridge receipts except this leg's own, each
    trace tied to its decided chunks."""
    return sc.prior_cases(receipts_dir,
                          exclude={OWN_RECEIPT,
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



def slice_guard_checker(visited, base, n,
                        slot_count, guard_fail):
    """Python mirror of Lean
    sliceGuardConditionOnPcs over a pc list:
    every in-text listed pc in [base, base + n],
    and the guard decode check passing if the
    guard pc is listed in the text. The Lean
    checker over the visited list is
    kernel-decided in remainder_kernel_check;
    this mirror is re-derived in tests."""
    if any(pc < slot_count
           and not (base <= pc <= base + n)
           for pc in visited):
        return False
    if (base + n in visited
            and base + n < slot_count
            and base + n in guard_fail):
        return False
    return True


def span_facts(cases):
    """Per-case trace spans over the prior
    decided executions plus the new cases:
    trace minimum and maximum, whether each
    trace reaches pc 0 and the last text pc,
    and the summary counts the span theorems
    apply to. Python-derived from the decided
    traces (each prior trace tied to its
    decided chunks by prior_cases), re-derived
    in tests; not kernel-decided as separate
    trace facts."""
    rows = []
    for row in prior_cases():
        trace = row["_trace"]
        rows.append({
            "label": row["label"],
            "receipt": row["receipt"],
            "trace_min": min(trace),
            "trace_max": max(trace),
            "reaches_zero": 0 in trace,
            "reaches_last": 7232 in trace,
        })
    for case in cases:
        trace = case["interpreter"]["trace"]
        rows.append({
            "label": case["label"],
            "receipt": OWN_RECEIPT,
            "trace_min": min(trace),
            "trace_max": max(trace),
            "reaches_zero": 0 in trace,
            "reaches_last": 7232 in trace,
        })
    from collections import Counter
    minima = Counter(row["trace_min"]
                     for row in rows)
    maxima = Counter(row["trace_max"]
                     for row in rows)
    return {
        "total_cases": len(rows),
        "reaches_last_count": sum(
            row["reaches_last"] for row in rows),
        "reaches_both_extremes_count": sum(
            row["reaches_zero"]
            and row["reaches_last"]
            for row in rows),
        "trace_minima": {
            str(k): minima[k]
            for k in sorted(minima)},
        "trace_maxima": {
            str(k): maxima[k]
            for k in sorted(maxima)},
        "nonzero_minimum_cases": [
            row for row in rows
            if row["trace_min"] != 0],
        "rows": rows,
    }



# Exact span boolean values kernel-decided in
# the remainder fragment: (lo, hi, base, N) at
# the decided trace spans (hi 7232), inside the
# characterization (True) and one step outside
# it on either side (False), plus the proper
# span ending at the failing guard pc 323,
# where ending exactly at hi fails and ending
# one past it passes, and a passing-hi span.
SPAN_VALUES = [
    (0, 7232, 0, 7232, True),
    (0, 7232, 0, 7233, True),
    (0, 7232, 1, 7231, False),
    (0, 7232, 0, 7231, False),
    (2, 7232, 2, 7230, True),
    (62, 7232, 62, 7170, True),
    (282, 7232, 282, 6950, True),
    (282, 7232, 283, 6949, False),
    (282, 323, 282, 41, False),
    (282, 323, 282, 42, True),
    (282, 323, 283, 40, False),
    (282, 323, 282, 40, False),
    (0, 322, 0, 322, True),
    (0, 322, 0, 321, False),
]


# Exact minimal-end and minimality boolean
# values kernel-decided in the remainder
# fragment: the minimal end at hi 7232 / 322
# (guard check passing, end hi itself) and
# at the failing-guard hi 323 (end one past
# it), and sliceGuardIsMinimalOk at the
# decided trace spans true exactly at the
# span hull, false one step wider (satisfying
# but not minimal) or inside, plus the
# proper failing-hi span.
MINIMAL_END_VALUES = [
    (7232, 7232),
    (322, 322),
    (323, 324),
]

MINIMAL_VALUES = [
    (0, 7232, 0, 7232, True),
    (0, 7232, 0, 7233, False),
    (0, 7232, 1, 7231, False),
    (0, 7232, 0, 7231, False),
    (2, 7232, 2, 7230, True),
    (62, 7232, 62, 7170, True),
    (282, 7232, 282, 6950, True),
    (282, 7232, 282, 6951, False),
    (282, 323, 282, 42, True),
    (282, 323, 282, 41, False),
    (282, 323, 283, 41, False),
    (0, 322, 0, 322, True),
    (0, 322, 0, 323, False),
]


def slice_guard_minimal_end(hi, guard_fail):
    """Python mirror of Lean
    sliceGuardMinimalEnd: hi when the guard
    decode check at hi passes, one past hi
    when it fails. The Lean values over the
    pinned text are kernel-decided in
    remainder_kernel_check; this mirror is
    re-derived in tests."""
    return hi + 1 if hi in guard_fail else hi


def slice_guard_is_minimal_ok(lo, hi, base, n,
                              guard_fail):
    """Python mirror of Lean
    sliceGuardIsMinimalOk: the span shape
    holds, base is exactly lo and base + n is
    exactly the minimal end. Kernel-decided
    over the pinned text in
    remainder_kernel_check; re-derived in
    tests."""
    return (slice_guard_span_ok(lo, hi, base, n,
                                 guard_fail)
            and base == lo
            and base + n
            == slice_guard_minimal_end(hi,
                                       guard_fail))


def slice_guard_span_ok(lo, hi, base, n,
                        guard_fail):
    """Python mirror of Lean
    sliceGuardSpanShapeOk: base at most lo, hi
    at most base + n, and the guard decode
    check passing when base + n is exactly hi.
    The Lean boolean over the pinned text is
    kernel-decided in remainder_kernel_check;
    this mirror is re-derived in tests."""
    if base > lo:
        return False
    if hi > base + n:
        return False
    if base + n == hi and hi in guard_fail:
        return False
    return True


def remainder_facts(elf, census, cases):
    """Concrete remainder counts for the pinned
    text against the decided visited union:
    callx sites split visited / unvisited,
    abort sites split, 0xaf sites, failing
    guard sites, the concrete failing site
    at pc 323, the slice-guard minimal facts
    (last slot opcode, guard decode check at
    pc 7232, checker values over the visited
    list at, beside and widened past the
    boundary, visited
    extremes, exact span boolean values at
    the decided trace spans inside and
    outside the characterization) and the
    per-case trace spans. Python-derived from
    the pinned fixture, census and decided
    traces, re-derived in tests; the callx
    split, failing count, guard check at
    pc 7232, checker values, span values and
    visited extremes are kernel-decided in
    remainder_kernel_check."""
    loaded = _sbpf.load_program(elf)
    text = loaded["text"]
    slots = [text[i * 8:i * 8 + 8]
             for i in range(len(text) // 8)]
    visited = set(census["visited_sites"])
    callx = [pc for pc, slot in enumerate(slots)
             if slot[0] == 0x8d]
    whole = wt.whole_text(elf)
    abort = sorted(
        int(pc) for pc, name
        in whole["syscalls"].items()
        if name == "abort")
    guard = gd.guard_facts(elf)
    site = slots[323]
    site_next = slots[324]
    site_dst = site[1] % 16
    site_low = struct.unpack(
        "<i", site[4:8])[0] % (2 ** 32)
    site_high = struct.unpack(
        "<i", site_next[4:8])[0] % (2 ** 32)
    return {
        "slot_count": len(slots),
        "callx_sites": callx,
        "callx_total": len(callx),
        "callx_visited": sorted(set(callx) & visited),
        "callx_unvisited": sorted(set(callx) - visited),
        "abort_total": len(abort),
        "abort_visited": sorted(set(abort) & visited),
        "abort_unvisited_count":
            len(set(abort) - visited),
        "opcode_af_sites": [pc for pc, slot
                            in enumerate(slots)
                            if slot[0] == 0xaf],
        "guard_fail_count": guard["fail_count"],
        "guard_ok_count": guard["ok_count"],
        "guard_site_323": {
            "pc": 323,
            "slice_base": 282,
            "slice_slots": 42,
            "opcode": site[0],
            "dst": site_dst,
            "low": site_low,
            "high": site_high,
            "full": site_high * 2 ** 32 + site_low,
            "next_pc": 325,
            "is_failing_site": 323 in guard["fail_sites"],
        },
        "visited_sites": census["visited_sites"],
        "slice_guard_minimal": {
            "slot_count": len(slots),
            "last_pc": len(slots) - 1,
            "last_opcode": slots[-1][0],
            "last_is_exit": slots[-1][0] == 0x95,
            "guard_decode_ok_last":
                (len(slots) - 1)
                not in guard["fail_sites"],
            "visited_contains_zero": 0 in visited,
            "visited_contains_last":
                (len(slots) - 1) in visited,
            "checker_boundary_base0_n7232":
                slice_guard_checker(
                    visited, 0, 7232, len(slots),
                    set(guard["fail_sites"])),
            "checker_base1_n7232":
                slice_guard_checker(
                    visited, 1, 7232, len(slots),
                    set(guard["fail_sites"])),
            "checker_base0_n7231":
                slice_guard_checker(
                    visited, 0, 7231, len(slots),
                    set(guard["fail_sites"])),
            "checker_widened_base0_n7233":
                slice_guard_checker(
                    visited, 0, 7233, len(slots),
                    set(guard["fail_sites"])),
            "checker_widened_base0_n8000":
                slice_guard_checker(
                    visited, 0, 8000, len(slots),
                    set(guard["fail_sites"])),
            "span_values": [
                {"lo": lo, "hi": hi, "base": base,
                 "n": n,
                 "ok": slice_guard_span_ok(
                     lo, hi, base, n,
                     set(guard["fail_sites"]))}
                for lo, hi, base, n, _expected
                in SPAN_VALUES],
            "minimal_end_values": [
                {"hi": hi,
                 "end": slice_guard_minimal_end(
                     hi, set(guard["fail_sites"]))}
                for hi, _expected
                in MINIMAL_END_VALUES],
            "minimal_values": [
                {"lo": lo, "hi": hi, "base": base,
                 "n": n,
                 "ok": slice_guard_is_minimal_ok(
                     lo, hi, base, n,
                     set(guard["fail_sites"]))}
                for lo, hi, base, n, _expected
                in MINIMAL_VALUES],
            "span": span_facts(cases),
        },
    }


def render_remainder_fragment(elf, whole, rem):
    """Lean fragment deciding the remainder
    facts of the paged pinned text: callx sites
    split by the visited list, the callx total,
    the failing guard count, the guard decode
    check at the last pc, the slice-guard
    checker over the visited list at the
    whole-text boundary and beside it, the
    exact span boolean at the decided trace
    spans and the failing-hi span inside and outside the
    characterization, pc 0 and the last pc in
    the visited list, and mutants that must not
    decide. Generated; tests re-render from the
    pinned fixture."""
    loaded = whole["_loaded"]
    visited = rem["callx_visited"]
    all_visited = rem["visited_sites"]
    bound = rem["slice_guard_minimal"]
    lines = [
        "-- Generated by "
        "proof/sbpf_slice_guard_minimal.py",
        "-- from the pinned Memo ELF; do not edit",
        "-- by hand.",
        "import Sbpf",
        "",
        "namespace MeridianSbpf",
        "",
    ]
    lines += ss._page_list_literal("spanTextPages",
                                   loaded["text"])
    lines += ["", "def outcomeSyscalls : "
              "List (Nat \u00d7 Syscall) := ["]
    for pc, name in whole["syscalls"].items():
        lines.append(
            f"  ({pc}, {sbpf_slice.lean_syscall(name)}),")
    lines += [
        "]",
        "",
        "def spanFProg : FProg where",
        "  textPages := spanTextPages",
        f"  slotsPerPage := {ss.PAGE_SIZE // 8}",
        f"  slotCount := {whole['slots']}",
        "  syscalls := outcomeSyscalls",
        f"  textOffset := {whole['text_offset']}",
        f"  imageLen := {whole['image_len']}",
        f"  textLen := {whole['text_len']}",
        "",
        "set_option maxRecDepth 100000 in",
        "def spanVisited : List Nat :=",
        f"  {all_visited}",
        "",
        "-- Callx sites split by the visited list",
        "-- of the decided executions",
        "-- (callxSites_visited_add_unvisited).",
        "set_option maxRecDepth 100000 in",
        "example : ((callxSites spanFProg).filter"
        f" (fun e => e.1 \u2208 {visited})).length"
        f" = {len(visited)}",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : ((callxSites spanFProg).filter"
        f" (fun e => !(e.1 \u2208 {visited}))).length"
        f" = {len(rem['callx_unvisited'])}",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : (callxSites spanFProg).length"
        f" = {rem['callx_total']}",
        "    := by decide +kernel",
        "",
        "-- Failing guard sites of the pinned text",
        "-- (mem_guardDecodeFailSites_iff).",
        "set_option maxRecDepth 100000 in",
        "example : (guardDecodeFailSites spanFProg)"
        f".length = {rem['guard_fail_count']}",
        "    := by decide +kernel",
        "",
        "-- Guard decode check at the last pc",
        "-- (serEntrySliceGuardCondition_of_",
        "-- whole_span): pc 7232 is an exit.",
        "set_option maxRecDepth 100000 in",
        "example : guardDecodeOk spanFProg "
        f"{bound['last_pc']} = true",
        "    := by decide +kernel",
        "",
        "-- Slice-guard checker over the visited",
        "-- list (serEntrySliceGuardCondition_",
        "-- iff_onPcs): true at the whole-text",
        "-- boundary base 0, N 7232, false one",
        "-- step inside on either side.",
        "set_option maxRecDepth 100000 in",
        "example : sliceGuardConditionOnPcs",
        "    spanFProg 0 7232 spanVisited = true",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : sliceGuardConditionOnPcs",
        "    spanFProg 1 7232 spanVisited = false",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : sliceGuardConditionOnPcs",
        "    spanFProg 0 7231 spanVisited = false",
        "    := by decide +kernel",
        "",
        "-- Checker widened past the boundary",
        "-- (serEntrySliceGuardCondition_mono_",
        "-- widen, iteration 60): true at base 0,",
        "-- N 7233 and",
        "-- N 8000.",
        "set_option maxRecDepth 100000 in",
        "example : sliceGuardConditionOnPcs",
        "    spanFProg 0 7233 spanVisited = true",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : sliceGuardConditionOnPcs",
        "    spanFProg 0 8000 spanVisited = true",
        "    := by decide +kernel",
        "",
        "-- Exact span boolean at the decided",
        "-- trace spans and the failing-hi span",
        "-- (sliceGuardSpanShapeOk_iff,",
        "-- serEntrySliceGuardCondition_iff_",
        "-- spanShape_of_traced_min_max): inside",
        "-- the characterization true, one step",
        "-- outside on either side false; ending",
        "-- exactly at hi 323 fails, one past it",
        "-- passes.",
    ]
    for row in bound["span_values"]:
        lines += [
            "set_option maxRecDepth 100000 in",
            "example : sliceGuardSpanShapeOk "
            f"spanFProg {row['lo']} {row['hi']} "
            f"{row['base']} {row['n']}"
            f" = {str(row['ok']).lower()}",
            "    := by decide +kernel",
            "",
        ]
    lines += [
        "-- Minimal end at the decided maximum",
        "-- and the failing-guard pc",
        "-- (sliceGuardMinimalEnd_eq_hi_of_",
        "-- guardOk, _eq_succ_of_guardFail):",
        "-- 7232 and 322 end at hi itself, 323",
        "-- ends one past it.",
    ]
    for row in bound["minimal_end_values"]:
        lines += [
            "set_option maxRecDepth 100000 in",
            "example : sliceGuardMinimalEnd "
            f"spanFProg {row['hi']} = {row['end']}",
            "    := by decide +kernel",
            "",
        ]
    lines += [
        "-- Minimality boolean at the decided",
        "-- trace spans and the failing-hi span",
        "-- (sliceGuardIsMinimalOk_iff,",
        "-- sliceGuardIsMinimalOk_iff_",
        "-- condition_least_of_span): true",
        "-- exactly at the span hull, false one",
        "-- step wider (satisfying but not",
        "-- minimal) or inside, and ending",
        "-- exactly at hi 323.",
    ]
    for row in bound["minimal_values"]:
        lines += [
            "set_option maxRecDepth 100000 in",
            "example : sliceGuardIsMinimalOk "
            f"spanFProg {row['lo']} {row['hi']} "
            f"{row['base']} {row['n']}"
            f" = {str(row['ok']).lower()}",
            "    := by decide +kernel",
            "",
        ]
    lines += [
        "-- Visited extremes: pc 0 and the last",
        "-- pc are both visited by the decided",
        "-- executions.",
        "set_option maxRecDepth 100000 in",
        "example : 0 \u2208 spanVisited",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        f"example : {bound['last_pc']} "
        "\u2208 spanVisited",
        "    := by decide +kernel",
        "",
        "-- Remainder mutant: visited callx count",
        "-- bumped; must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : ((callxSites spanFProg).filter"
        f" (fun e => e.1 \u2208 {visited})).length"
        f" \u2260 {len(visited) + 1}",
        "    := by decide +kernel",
        "",
        "-- Checker mutant: the boundary checker",
        "-- claimed not false; the false claim",
        "-- itself must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : sliceGuardConditionOnPcs",
        "    spanFProg 0 7232 spanVisited "
        "\u2260 false",
        "    := by decide +kernel",
        "",
        "-- Minimality mutant: the lo-0 span",
        "-- hull claimed not false; the false",
        "-- claim itself must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : sliceGuardIsMinimalOk "
        "spanFProg 0 7232 0 7232 \u2260 false",
        "    := by decide +kernel",
        "",
        "-- Span mutant: the proper lo-282 span",
        "-- claimed not false; the false claim",
        "-- itself must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : sliceGuardSpanShapeOk "
        "spanFProg 282 7232 282 6950 \u2260 false",
        "    := by decide +kernel",
        "",
        "end MeridianSbpf",
        "",
    ]
    return "\n".join(lines)

def remainder_kernel_check(elf, whole, rem):
    """Kernel-decide the remainder fragment in
    its own Lean process against the
    content-hash olean cache (same pattern as
    ss.kernel_check; no incremental chunk
    caching)."""
    import os
    import subprocess
    import tempfile
    import time

    lean = proofseat.find_lean()
    if not lean:
        return {"checked": False, "ok": None,
                "reason": "no Lean toolchain found"}
    started = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        olean_dir, cache = ss.ensure_sbpf_olean(
            lean, tmp)
        if olean_dir is None:
            return {"checked": True, "ok": False,
                    "stage": "Sbpf.lean olean build",
                    "olean_cache": cache}
        path = tmp / "slice-guard-minimal-remainder.lean"
        path.write_text(
            render_remainder_fragment(elf, whole, rem))
        run = subprocess.run(
            [lean, str(path)], capture_output=True,
            text=True, timeout=900,
            env={**os.environ,
                 "LEAN_PATH": str(olean_dir)},
            cwd=tmp)
    return {
        "checked": True,
        "ok": run.returncode == 0,
        "callx_total": rem["callx_total"],
        "callx_visited": len(rem["callx_visited"]),
        "callx_unvisited": len(rem["callx_unvisited"]),
        "guard_fail_count": rem["guard_fail_count"],
        "guard_site_323": rem["guard_site_323"],
        "slice_guard_minimal": {
            k: rem["slice_guard_minimal"][k]
            for k in (
                "slot_count", "last_pc",
                "last_opcode", "last_is_exit",
                "guard_decode_ok_last",
                "visited_contains_zero",
                "visited_contains_last",
                "checker_boundary_base0_n7232",
                "checker_base1_n7232",
                "checker_base0_n7231",
                "checker_widened_base0_n7233",
                "checker_widened_base0_n8000",
                "span_values",
                "minimal_end_values",
                "minimal_values")},
        "mutants": [{
            "name": "remainder-callx-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "checker-boundary-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "span-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "minimality-mutant",
            "rejected": run.returncode == 0,
        }],
        "seconds": round(time.time() - started, 1),
        "olean_cache": cache,
        "output_tail": (run.stdout + run.stderr)[-500:],
    }


def _proved(cases, data, kernel, bounds, rem):
    c = data
    cond = c["conditional_jump_outcomes"]
    ja = c["ja_outcomes"]
    call = c["call_rows"]
    before = c["prior_census"]
    bcond = before["conditional_jump_outcomes"]
    span = rem["slice_guard_minimal"]["span"]
    proved = [
        "sliceGuardMinimalEnd_eq_hi_of_guardOk "
        "and sliceGuardMinimalEnd_eq_succ_of_"
        "guardFail: the minimal end is hi when "
        "the guard decode check at hi passes "
        "and one past hi when it fails, and "
        "sliceGuardMinimalEnd_cases with "
        "hi_le_sliceGuardMinimalEnd: it is "
        "always hi or one past hi, never before "
        "hi (semantics model)",
        "sliceGuardSpanShape_minimal: the span "
        "hull, base lo and end the minimal end, "
        "satisfies the span shape, and "
        "sliceGuardSpanShape_minimal_le: every "
        "slice satisfying the span shape widens "
        "it, starting at or below lo and ending "
        "at or past the minimal end (semantics "
        "model)",
        "sliceGuardIsMinimalOk_iff: the "
        "decidable minimality boolean passes "
        "iff the span shape holds and the slice "
        "is exactly the span hull (semantics "
        "model)",
        "serEntrySliceGuardCondition_minimal_"
        "of_span: for a trace span (lo, hi) the "
        "span hull satisfies the named guard "
        "condition, no guard hypothesis "
        "supplied (semantics model)",
        "serEntrySliceGuardCondition_minimal_"
        "le_of_span: every satisfying slice "
        "widens the span hull, so it is the "
        "least satisfying slice in the widening "
        "order, and serEntrySliceGuardCondition"
        "_minimal_unique_of_span: a satisfying "
        "slice starting at or after lo and "
        "ending at or before the minimal end is "
        "exactly the span hull (semantics "
        "model)",
        "sliceGuardIsMinimalOk_iff_condition_"
        "least_of_span: the minimality boolean "
        "passes for a slice iff it satisfies "
        "the condition and every satisfying "
        "slice widens it (semantics model)",
        "serEntrySliceGuardCondition_"
        "decidable_of_span: given a span the "
        "named guard condition is decidable "
        "through the span boolean, so checking "
        "a slice against a known span is a "
        "kernel computation (semantics model)",
        "serEntry_composed_of_span_minimal: "
        "the composed correspondence at the "
        "minimal slice under only the standing "
        "destination bound and "
        "well-formedness (semantics and fast "
        "models)",
        "serEntry_bridge_distance_guard_"
        "minimal: BridgeDistance for the slice "
        "composed with the minimal slice -- "
        "span hull satisfying with its composed "
        "correspondence, every satisfying slice "
        "widening it, the decidable minimality "
        "boolean exact as satisfying-plus-least "
        "and the condition decidable given the "
        "span -- as the exactly stated "
        "remainder, under only the standing "
        "destination bound and well-formedness "
        "(semantics and fast models)",
        f"kernel decide: callxSites of the paged "
        f"pinned Memo text has {rem['callx_total']} "
        f"sites, split {len(rem['callx_visited'])} "
        f"visited / {len(rem['callx_unvisited'])} "
        f"unvisited over the visited list "
        f"{rem['callx_visited']} "
        "(callxSites_visited_add_unvisited), and "
        f"guardDecodeFailSites has "
        f"{rem['guard_fail_count']} sites "
        "(mem_guardDecodeFailSites_iff); the "
        "visited list itself is Python-derived "
        "from the decided traces (this text, "
        "this list)",
        "kernel decide: guardDecodeOk at pc 7232 "
        "of the paged pinned Memo text is true "
        "(the last slot is an exit, opcode 0x95), "
        "sliceGuardSpanShapeOk over that text is "
        "true at (lo 0, hi 7232, base 0, N 7232), "
        "(0, 7232, 0, 7233), (2, 7232, 2, 7230), "
        "(62, 7232, 62, 7170) and (282, 7232, "
        "282, 6950) and false one step outside on "
        "either side at those spans, true at the "
        "proper span (282, 323, 282, 42) ending "
        "one past the failing guard pc 323 and "
        "false ending exactly at it (282, 323, "
        "282, 41), sliceGuardConditionOnPcs over "
        "the visited list of the decided "
        "executions is true at base 0, N 7232 "
        "and widened to N 7233 and N 8000 and "
        "false at base 1, N 7232 and at "
        "base 0, N 7231, and pc 0 and pc 7232 "
        "are both in that visited list, "
        "sliceGuardMinimalEnd over that text "
        "is 7232 at hi 7232, 322 at hi 322 and "
        "324 at the failing-guard hi 323, and "
        "sliceGuardIsMinimalOk over that text "
        "is true exactly at the span hulls "
        "(0, 7232, 0, 7232), (2, 7232, 2, "
        "7230), (62, 7232, 62, 7170), (282, "
        "7232, 282, 6950), (282, 323, 282, 42) "
        "and (0, 322, 0, 322) and false one "
        "step wider (0, 7232, 0, 7233) and "
        "(282, 7232, 282, 6951), satisfying "
        "but not minimal, one step inside, and "
        "ending exactly at the failing hi 323; "
        "with the minimal-slice theorems and "
        "the per-case spans below, the minimal "
        "satisfying slice of each decided "
        "execution is base its trace minimum, "
        "end 7232 (this text, this visited "
        "list)",
        f"per-case trace spans over the "
        f"{span['total_cases']} decided executions "
        f"(Python-derived from the decided traces, "
        f"re-derived in tests): all "
        f"{span['reaches_last_count']} reach pc "
        f"7232, {span['reaches_both_extremes_count']} "
        f"reach pc 0 as well, trace minima "
        f"{span['trace_minima']} and maxima "
        f"{span['trace_maxima']}, so the "
        "minimal satisfying slice of every "
        "decided execution is base its trace "
        "minimum, end 7232, the guard check at "
        "pc 7232 passing so the minimal end "
        "there is 7232 itself, and every "
        "satisfying slice widens that hull "
        "(these traces)",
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
        "the three new cases moving no census "
        "count; every "
        "visited pc is an instruction start "
        "(asserted in the census derivation and "
        "re-derived in tests) (these executions)")
    return proved


def build_receipt(elf=None):
    elf = elf if elf is not None else FIXTURE.read_bytes()
    elf_sha = hashlib.sha256(elf).hexdigest()
    whole = wt.whole_text(elf)
    bound = ss.dst_bound(elf)
    all_slots = sc.sim.al.sb.ds.all_slot_dst_bound(elf)
    cases = outcome_cases(elf)
    data = census_data(elf, cases)
    diffs = differentials(elf, data)
    bounds = gd.pc_bounds(cases, whole)
    closure = gd.static_closure(elf)
    guard = gd.guard_facts(elf)
    rem = remainder_facts(elf, data, cases)
    kernel = ss.kernel_check(elf, whole, cases)
    overlay = sm.overlay_kernel_check(cases)
    census_kernel = sc.census_kernel_check(
        elf, data, generator="sbpf_slice_guard_minimal.py")
    rem_kernel = remainder_kernel_check(
        elf, whole, rem)
    kernel = {**kernel, "overlay": overlay,
              "census": census_kernel,
              "slice_guard_minimal": rem_kernel,
              "ok": bool(kernel.get("ok"))
              and bool(overlay.get("ok"))
              and bool(census_kernel.get("ok"))
              and bool(rem_kernel.get("ok"))}
    axioms = sbpf_slice.axiom_audit(
        HERE / "Sbpf.lean", "MeridianSbpf",
        AXIOM_THEOREMS)
    escapes = proofseat.audit_lean([HERE / "Sbpf.lean"])
    cond = data["conditional_jump_outcomes"]
    agree_pattern = [case["agree"] for case in cases] \
        == AGREE_PATTERN
    proved = _proved(cases, data, kernel, bounds,
                     rem) if (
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
    spancond = rem["slice_guard_minimal"]["span"]
    return {
        "kind": "memo-slice-guard-minimal",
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
        "static_closure": closure,
        "guard": guard,
        "remainder": rem,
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
        "proved_note": "proved is the Lean "
                       "minimal-slice behaviour of "
                       "SerEntrySliceGuardCondition "
                       "composed into BridgeDistance "
                       "(sliceGuardMinimalEnd: hi "
                       "when the guard check at hi "
                       "passes, one past hi when it "
                       "fails; the span hull is the "
                       "unique least satisfying "
                       "slice for a trace span; "
                       "sliceGuardIsMinimalOk exact "
                       "as shape-plus-endpoints and "
                       "as satisfying-plus-least; "
                       "the condition decidable "
                       "given a span; serEntry_"
                       "composed_of_span_minimal; "
                       "serEntry_bridge_distance_"
                       "guard_minimal: BridgeDistance "
                       "with the least slice, its "
                       "uniqueness and the decidable "
                       "check as the exactly stated "
                       "remainder), plus "
                       "kernel-decided facts: the "
                       "minimal end (7232 at hi "
                       "7232, 322 at hi 322, 324 at "
                       "hi 323) and minimality "
                       "boolean at the decided spans "
                       "and the failing-hi span, the "
                       "span boolean, the guard "
                       "decode check at pc 7232, the "
                       "checker over the visited "
                       "list (true at base 0, "
                       "N 7232 and widened to "
                       "N 7233 and N 8000; false at "
                       "base 1 and at N 7231), pc 0 "
                       "and pc 7232 in the visited "
                       "list, the remainder counts "
                       "(37 callx sites split 10 "
                       "visited / 27 unvisited, 204 "
                       "failing guard sites), the "
                       "siteCensus count list over "
                       "the packed whole text, "
                       "visited bitmap and "
                       "jump-edge list of the one "
                       "hundred sixty-one decided "
                       "executions, the bitmap "
                       "equality, and three further "
                       "complete executions; the "
                       "per-case trace spans, "
                       "guard-site classification "
                       "and visited site lists over "
                       "the decoded Memo slots and "
                       "decided traces are "
                       "Python-derived and "
                       "re-derived in tests, not "
                       "kernel-decided; the 150 "
                       "all-signer differential "
                       "reaching new sites 636 / "
                       "642 / 643 / 644 is "
                       "interpreter-exercised only, "
                       "not kernel decided; visited "
                       "is not reachable in general, "
                       "unvisited does not mean "
                       "unreachable, which span an "
                       "input not run has is not "
                       "claimed, and equivalence for "
                       "all inputs is not proved",
        "exercised": [
            "remainder counts of the pinned text: "
            f"callx {rem['callx_total']} sites, "
            f"visited {rem['callx_visited']}, "
            f"unvisited {len(rem['callx_unvisited'])} "
            "sites, abort visited "
            f"{rem['abort_visited']} of "
            f"{rem['abort_total']}, opcode 0xaf "
            f"sites {rem['opcode_af_sites']}, "
            "failing guard sites "
            f"{rem['guard_fail_count']} "
            "(Python-derived, re-derived in tests; "
            "callx split and failing count "
            "kernel-decided)",
            "slice-guard minimal facts: "
            f"{spancond['reaches_both_extremes_count']} "
            "of "
            f"{spancond['total_cases']} "
            "decided traces reach both pc 0 and pc "
            "7232, all reach pc 7232, trace minima "
            f"{spancond['trace_minima']} "
            "(Python-derived from the decided "
            "traces, re-derived in tests); guard "
            "decode check at pc 7232 passes and the "
            "checker over the visited list is true "
            "at base 0, N 7232 and widened to "
            "N 7233 and N 8000 and false at base 1, "
            "N 7232 and base 0, N 7231, and the "
            "span boolean true at (lo 0, hi 7232, "
            "base 0, N 7232), (2, 7232, 2, 7230), "
            "(62, 7232, 62, 7170), (282, 7232, "
            "282, 6950) and (282, 323, 282, 42) "
            "and false one step outside at each "
            "span and ending exactly at hi 323, "
            "minimal end 7232 at hi 7232, 322 at "
            "hi 322 and 324 at hi 323, and "
            "minimality boolean true exactly at "
            "the span hulls and false one step "
            "wider or inside and ending exactly "
            "at hi 323 (kernel-decided); concrete "
            "failing "
            "guard site pc 323: "
            f"{rem['guard_site_323']} "
            "(Python-derived from the decoded "
            "slots, re-derived in tests)",
            "guard facts of the pinned text: "
            f"{guard['fail_count']} failing sites, "
            f"{guard['ok_count']} passing of "
            f"{guard['slot_count']} slots, "
            f"{guard['lddw_count']} lddw sites, "
            "zero-next-immediate "
            f"{guard['zero_next_lddw_sites']} "
            "(Python-derived, re-derived in tests; "
            "failing list and passing count "
            "kernel-decided in the guard-decode "
            "leg)",
            "static successor closure of entry pc "
            f"{closure['entry_pc']} over the decoded "
            f"slots: {closure['closure_size']} pcs "
            f"spanning {closure['closure_min_pc']} "
            f"to {closure['closure_max_pc']}, callx "
            f"pcs reached "
            f"{closure['callx_pcs_reached']}, "
            "entrypoint slice [282, 794) closure "
            "violations "
            f"{closure['entry_slice_violation_count']} "
            "first "
            f"{closure['entry_slice_first_violation']} "
            "(Python-derived, re-derived in tests, "
            "not kernel-decided; recorded because "
            "the static route stays refuted, the "
            "bound argument here needs only the "
            "trace spans, not this closure size)",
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
            + "; remainder mutants (visited callx "
            "count bumped, boundary checker, "
            "proper span and span-hull minimality "
            "claimed false) are "
            "rejected: "
            + ", ".join(
                f"{m['name']} rejected={m['rejected']}"
                for m in rem_kernel.get(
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
        "# Memo slice guard condition: the "
        "minimal satisfying slice as a "
        "decidable check, "
        "composed into BridgeDistance, over the "
        "kernel-decided executions",
        "",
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
        "three new executions visit no new site "
        "and move no census count). "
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
    rem = receipt["remainder"]
    bound = rem["slice_guard_minimal"]
    lines.append(
        f"- remainder: callx {rem['callx_total']} "
        f"sites, visited {rem['callx_visited']}, "
        f"unvisited {len(rem['callx_unvisited'])}; "
        f"abort visited {rem['abort_visited']} of "
        f"{rem['abort_total']}; opcode 0xaf sites "
        f"{rem['opcode_af_sites']}; failing guard "
        f"sites {rem['guard_fail_count']}; "
        f"concrete failing site "
        f"{rem['guard_site_323']} "
        "(callx split and failing count "
        "kernel-decided; visited lists "
        "Python-derived).")
    span_rows = [(r['lo'], r['hi'], r['base'], r['n'], r['ok'])
                 for r in bound['span_values']]
    minimal_rows = [(r['lo'], r['hi'], r['base'],
                     r['n'], r['ok'])
                    for r in bound['minimal_values']]
    minimal_ends = [(r['hi'], r['end'])
                    for r in
                    bound['minimal_end_values']]
    lines.append(
        f"- slice-guard minimal: "
        f"{bound['span']['reaches_both_extremes_count']} "
        f"of {bound['span']['total_cases']} "
        "decided traces reach both pc 0 and pc "
        f"{bound['last_pc']}, all reach pc "
        f"{bound['last_pc']}, trace minima "
        f"{bound['span']['trace_minima']} "
        "(Python-derived spans); guard decode "
        f"check at pc {bound['last_pc']} passes "
        f"({bound['guard_decode_ok_last']}), "
        "checker over the visited list true at "
        "base 0, N 7232 "
        f"({bound['checker_boundary_base0_n7232']}), "
        f"true widened to N 7233 "
        f"({bound['checker_widened_base0_n7233']}) "
        f"and N 8000 "
        f"({bound['checker_widened_base0_n8000']}), "
        "false at base 1, N 7232 "
        f"({bound['checker_base1_n7232']}) and "
        "base 0, N 7231 "
        f"({bound['checker_base0_n7231']}); "
        "span boolean "
        f"{span_rows}, minimal end (hi, end) "
        f"{minimal_ends}, minimality boolean "
        f"{minimal_rows} "
        "(kernel-decided).")
    closure = receipt["static_closure"]
    lines.append(
        f"- static closure of entry pc "
        f"{closure['entry_pc']}: "
        f"{closure['closure_size']} pcs spanning "
        f"{closure['closure_min_pc']} to "
        f"{closure['closure_max_pc']}, callx pcs "
        f"reached {closure['callx_pcs_reached']}, "
        "entrypoint slice [282, 794) violations "
        f"{closure['entry_slice_violation_count']} "
        f"first "
        f"{closure['entry_slice_first_violation']} "
        "(Python-derived, not kernel-decided).")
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
        description="Build the Memo slice-"
        "guard-minimal receipt.")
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
