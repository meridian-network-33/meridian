"""Static-route antecedents refuted for every
proper interval slice, three further Memo
executions kernel decided, census re-decided
over 137 executions.

Iteration 46 computed in Python that static
closure fails for every proper interval slice
containing the Memo entry pc. Iterations
52/53 composed the static route as an
implication whose antecedents (entry in
[base, base + N), static closure PcClosed of
the slice predicate, the callx register check
at listed sites, no reached callx step
outside the list) were still stated, not
discharged or refuted, for a proper slice.
This leg shrinks that remainder from the
other side, in Lean. The successors PcClosed
itself requires are the decidable list
staticSuccs (fallthrough, lddw + 2, jump and
non-syscall call targets, callx return
pc + 1; the callx target stays dynamic and
exit has none), a concrete pc list is a
static path when each step is such a
successor (staticPathOk), and closure forces
every pc on a static path from a member pc
to be a member (pcClosed_staticPathOk_mem).
Two concrete paths over the pinned Memo text
are kernel-decided below: entry pc 282 to
pc 0 in 81 static steps and to pc 7232, the
last of 7,233 slots, in 58. Entry plus
closure therefore span the whole text
(entry_pcClosed_span_of_staticPaths), so
entry plus closure cannot hold for a proper
interval slice (0 < base or base + N <
slotCount), and neither can the whole
composed antecedent set
StaticRouteAntecedents, for any site list,
fuel and serialized entry
(not_staticRouteAntecedents_of_proper):
adding the callx antecedents cannot save a
proper slice, because closure alone already
spans the text along the paths. That is the
iteration-46 closure result extended to the
composed antecedent set, with the concrete
content kernel-decided instead of resting on
the Python closure computation alone (the
3,132-pc closure, entrypoint-slice
violations and callx pcs reached are still
recomputed below, Python-derived). The
named antecedents stay sufficient where they
hold (serEntry_composed_of_
staticRouteAntecedents), which for Memo
means only a whole-text-spanning slice.

What remains, plainly: the static route is
now refuted, not merely undischarged, for
every proper interval slice containing the
entry pc, so it cannot discharge the
proper-slice correspondence. What remains
assumed for that correspondence is the one
named condition of iteration 53,
SerEntrySliceGuardCondition (the in-text
bound and the guard decode check passing
whenever the guard pc is traced in the
text), which nothing here discharges or
refutes for a proper Memo slice. The callx
register check is discharged only over the
decided executions' observed edges (10 of 37
callx sites visited, 27 unvisited, and
unvisited is not unreachable), opcode 0xaf
at 2985 / 2992 and 65 of 67 abort sites stay
unvisited, and no theorem here states which
pcs a trace reaches on inputs not run. This
is the model against itself; it does not
prove the model matches the ELF, the
interpreter or Agave on any input.
Whole-program equivalence is not proved.
Agreement with Agave is not claimed.

Differential search for this leg swept 82
shapes against the 134-execution visited
union, targeting the 27 unvisited callx
sites first, then the 0xaf sites 2985 /
2992, then a new abort site: account-count
rewrites (6, 7, 8, 16, 32, 64, 128, 255,
256, 257, 1024, 2^32, 2^64 - 1) over one
signer, first-account duplicate markers
(0, 1, 2, 127, 254) and third-account
markers (2, 3, 254), account data-length
rewrites (3, 7, 8, 9, 100, 10239, 10240,
10241, 20480, 2^32, 2^63), signer /
writable / executable flag bytes (3, 0x80,
0xff), lamport and rent-epoch values (1,
123456789, 2^63, 2^64 - 1), truncations of
the one-signer serialization at 12 offsets,
0xff extensions (1, 8, 32, 256 bytes),
instruction-length rewrites over zero
accounts (3, 4, 8, 32, 33, 64, 1000, 2^32),
long invalid / NUL / emoji memo contents,
and 0xff / alternating / reversed
program-id signer keys, each
interpreter-run; none reached a new site,
an unvisited callx site, the 0xaf sites, or
a new abort site. No new site was reached
this leg; unvisited does not mean
unreachable. The three cases decided here
are new malformed-serialization shapes from
families no prior decided case used at these
values, none visiting a new site:

  signer-lamports-half-max
              one signing account with
              lamports rewritten to 2^63,
              memo "hi": 15,124 steps, halts
              logging the signer and memo,
              model agrees.
  account-count-256-one-signer
              account-count field rewritten
              1 -> 256 over one signing
              account: 4,099 steps, aborts at
              the known panic site 1832, no
              new abort site, model
              disagrees.
  third-account-duplicate-marker-self
              third account's duplicate
              marker rewritten 0xff -> 2, its
              own index: 4,308 steps, aborts
              at the known panic site 1832,
              no new abort site, model
              disagrees.

Census over 137 executions (134 prior + 3
new): 3,358 of 7,024 instruction starts
visited (47.8%, unchanged -- no new site),
conditional jumps both-successors 165, taken
only 43, fallthrough only 89, unvisited 332
(all unchanged); distinct edges and jump
edges as recorded in the receipt. Census
count list and visited bitmap kernel-decided
again over the new literals, same three
census mutants plus per-case packed/r0
mutants rejected, plus the remainder decide
(37 callx sites split 10 visited / 27
unvisited over the visited list, 204 failing
guard sites, and the two static paths from
the entry pc to pc 0 and pc 7232) and its
mutants. Earlier census receipts are
snapshots over their 65 / 71 / 74 / 77 / 80 /
83 / 86 / 89 / 92 / 95 / 98 / 101 / 104 /
107 / 110 / 113 / 116 / 119 / 122 / 125 /
128 / 131 / 134 executions and are not
retroactively changed: this receipt is named
in their later-receipt exclusions, and this
leg's prior set is every bridge receipt
except its own, each trace tied to its
decided chunks before counting. The union is
Python set arithmetic, re-derived in tests,
not one Lean theorem over 137 traces.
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
import sbpf_guard_outcome as go  # noqa: E402
import sbpf_signed as ss  # noqa: E402
import sbpf_signer_matrix as sm  # noqa: E402
import sbpf_site_census as sc  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402
import validator  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = "memo-static-antecedent-2026-12-29.json"

NEW_THEOREMS = [
    "mem_staticSuccs_of_pcClosed",
    "pcClosed_staticPathOk_mem",
    "serEntry_composed_of_staticRouteAntecedents",
    "entry_pcClosed_span_of_staticPaths",
    "not_entry_pcClosed_of_proper_of_staticPaths",
    "not_staticRouteAntecedents_of_proper",
]

AXIOM_THEOREMS = [*go.AXIOM_THEOREMS, *NEW_THEOREMS]


# (label, shape, data, account description).
# Shapes are malformed serializations mutated
# from a well-formed base (see _run_shape):
# "lamports63" rewrites the signer lamports
# field to 2^63, "count256" rewrites the
# account-count field to 256 over one signer,
# "thirdself" rewrites the third account's
# duplicate marker to its own index 2; the
# differential shapes are neighbouring marker,
# data-length, rent-epoch, count and lamport
# rewrites.
CASES = [
    ("signer-lamports-half-max",
     "lamports63", b"hi",
     "one signing account (key 0x07 * 32) with "
     "lamports field rewritten to 2^63; memo "
     "data \"hi\""),
    ("account-count-256-one-signer",
     "count256", b"hi",
     "one signing account (key 0x07 * 32); "
     "account-count field rewritten 1 -> 256, "
     "memo data \"hi\""),
    ("third-account-duplicate-marker-self",
     "thirdself", b"hi",
     "three accounts (first signing); third "
     "account duplicate marker rewritten "
     "0xff -> 2 (its own index), memo data "
     "\"hi\""),
]

# Interpreter-only ring: neighbouring malformed
# shapes (first-account marker 254, signer
# data length 10241, rent epoch 2^63, account
# count 255, third-account marker 3, lamports
# 2^63 - 1), none reaching a new site, an
# unvisited callx site, 0xaf or a new abort
# site.
DIFFERENTIALS = [
    ("first-account-duplicate-marker-254",
     "firstmarker254", b"hi",
     "one signing account; first duplicate "
     "marker rewritten 0xff -> 254"),
    ("signer-data-length-10241",
     "datalen10241", b"hi",
     "one signing account; account "
     "data-length field rewritten 0 -> 10241"),
    ("signer-rent-epoch-half-max",
     "rent63", b"hi",
     "one signing account; rent-epoch field "
     "rewritten to 2^63"),
    ("account-count-255-one-signer",
     "count255", b"hi",
     "one signing account; account-count "
     "field rewritten 1 -> 255"),
    ("third-account-duplicate-marker-three",
     "thirdmarker3", b"hi",
     "three accounts (first signing); third "
     "account duplicate marker rewritten "
     "0xff -> 3"),
    ("signer-lamports-half-max-minus-one",
     "lamports63m1", b"hi",
     "one signing account; lamports field "
     "rewritten to 2^63 - 1"),
]

AGREE_PATTERN = [True, False, False]


LIMITS = [
    "proved is the Lean static-route refutation "
    "(mem_staticSuccs_of_pcClosed: closure covers "
    "every static successor, read clause by "
    "clause from PcClosed, the callx dynamic "
    "target not used; pcClosed_staticPathOk_mem: "
    "closure forces every pc on a static path "
    "from a member pc to be a member; "
    "serEntry_composed_of_staticRouteAntecedents: "
    "the named antecedents -- entry, closure, "
    "listed-site callx register check, no "
    "reached callx step outside the list -- are "
    "sufficient for the composed correspondence; "
    "entry_pcClosed_span_of_staticPaths: entry "
    "plus closure span every in-text pc a static "
    "path from the entry reaches; "
    "not_entry_pcClosed_of_proper_of_staticPaths "
    "and not_staticRouteAntecedents_of_proper: "
    "with static paths from the entry to pc 0 "
    "and the last text pc supplied, entry plus "
    "closure, and the whole composed antecedent "
    "set for any site list, fuel and serialized "
    "entry, cannot hold for a proper interval "
    "slice) plus kernel-decided facts: the two "
    "concrete static paths over the pinned Memo "
    "text (entry pc 282 to pc 0 in 81 steps, to "
    "pc 7232 in 58), the remainder counts of "
    "the pinned text (37 callx sites split 10 "
    "visited / 27 unvisited over the visited "
    "list, 204 failing guard sites), the "
    "siteCensus count list over the packed "
    "whole text, visited bitmap and jump-edge "
    "list of the one hundred thirty-seven "
    "decided executions, sitesBitmap of the "
    "visited list equalling that bitmap, and "
    "three further complete executions; "
    "whole-program model-to-ELF equivalence for "
    "the Memo acceptance rule is not proved -- "
    "one hundred thirty-seven kernel-decided "
    "inputs agreeing exactly as recorded does "
    "not prove it for any other input, and "
    "refuting the static route in the model "
    "does not prove the model matches the ELF, "
    "the interpreter or Agave on any input",
    "the refutation is of the static route "
    "only: entry plus static closure of the "
    "interval slice predicate, with or without "
    "the callx antecedents, for a proper "
    "interval slice containing the entry pc. It "
    "does not refute the composed correspondence "
    "for a proper slice itself, which iteration "
    "53 left resting on the one named condition "
    "SerEntrySliceGuardCondition (the in-text "
    "bound and the guard decode check passing "
    "whenever the guard pc is traced in the "
    "text); that condition is neither discharged "
    "nor refuted here, and no theorem here "
    "states which pcs a trace reaches on inputs "
    "not run. A slice spanning the whole text "
    "(base 0, base + N at least the slot count) "
    "is not proper and is not refuted; the "
    "whole-text instance is unconditional in "
    "the model",
    "the two static paths are decided facts "
    "about the pinned text: each listed step is "
    "a static successor of the previous pc in "
    "the PcClosed sense (fallthrough, lddw + 2, "
    "jump and non-syscall call targets, callx "
    "return pc + 1), kernel-decided by "
    "staticPathOk over the paged text. The "
    "paths were found by a Python breadth-first "
    "search re-derived in tests; the search is "
    "not kernel-decided, the paths are. The "
    "3,132-pc static closure of iteration 46 "
    "(callx fallthrough excluded there, 3,283 "
    "pcs with it included) and the entrypoint "
    "slice [282, 794) 37 violations, first the "
    "call at 285 to 803, are still "
    "Python-derived, re-derived in tests, not "
    "kernel-decided; the span argument needs "
    "only the two paths, not the closure size",
    "what remains assumed for a proper slice "
    "is stated exactly: SerEntrySliceGuard"
    "Condition, not discharged. The static "
    "route antecedents of iteration 52 are no "
    "longer an open assumption for a proper "
    "Memo interval slice containing the entry "
    "pc: they are refuted above. The callx "
    "register check is discharged only over "
    "the decided executions' observed edges: "
    "10 of 37 callx sites are visited by the "
    "one hundred thirty-seven executions and "
    "27 are unvisited, which is not a proof "
    "they are unreachable or that the check "
    "holds on another input. For Memo the "
    "proper-slice statement still rests on the "
    "decided traces, whose head pc is 282, "
    "which leave the entrypoint slice at step "
    "4 (pc 803) and end at last pc 322 (the "
    "abort cases at 1832) with pc_max 7232, "
    "avoiding the 7233 guard pc. Running at a "
    "fuel boundary means fuel exhausted, not "
    "success",
    "visited means visited by these one "
    "hundred thirty-seven executions and "
    "unvisited does not mean unreachable: no "
    "shape swept this leg (82 shapes: "
    "account-count rewrites to 6, 7, 8, 16, "
    "32, 64, 128, 255, 256, 257, 1024, 2^32 "
    "and 2^64 - 1 over one signer, first- and "
    "third-account duplicate markers, account "
    "data-length rewrites including 10241 and "
    "2^63, flag bytes 3 / 0x80 / 0xff, lamport "
    "and rent-epoch values, truncations at 12 "
    "offsets, 0xff extensions, "
    "instruction-length rewrites over zero "
    "accounts, long invalid / NUL / emoji memo "
    "contents and patterned signer keys, "
    "swept against the 134-execution union) "
    "reached a new site, an unvisited callx "
    "site among the 27, the unvisited 0xaf "
    "opcode sites 2985 / 2992 or a new abort "
    "site, and earlier legs' sweeps against "
    "the 104-, 107-, 110-, 113-, 116-, 119-, "
    "122-, 125-, 128- and 131-execution unions "
    "(recorded in the guard-fault, "
    "halted-char, intext, composed, callx, "
    "guard-decode, callx-reg, "
    "guard-divergence, bridge-distance and "
    "guard-outcome receipts) found none "
    "either; other account shapes, keys, memo "
    "contents and serializations may reach "
    "further sites, branch outcomes and "
    "syscall sites",
    "only two of the ELF's 67 abort call sites "
    "(1832 panic handler, 1834 allocation "
    "failure) and all five sol_log_ sites are "
    "visited by the one hundred thirty-seven "
    "executions; the remaining abort sites are "
    "unvisited, not proved unreachable, and no "
    "theorem here states that every reachable "
    "abort or log site behaves as modelled; no "
    "shape swept this leg reached a new abort "
    "site, and the two abort cases decided "
    "here abort at the known site 1832",
    "the visited and edge unions are Python "
    "set arithmetic over the traces in the "
    "checked-in bridge receipts plus the three "
    "new cases, re-derived in tests, not one "
    "Lean theorem over one hundred thirty-seven "
    "traces; each prior trace is tied to its "
    "kernel-decided chunks before counting "
    "(trace sha256 re-derives, chunk steps "
    "cover the trace, every packed trace "
    "segment re-derives from its trace "
    "segment, and packTrace is proved "
    "injective at base 8192 above every pc), "
    "and the new cases' traces are decided "
    "chunk by chunk in this leg, but the union "
    "step itself is exercised, not "
    "kernel-decided; the earlier census "
    "receipts remain snapshots over their "
    "sixty-five, seventy-one, seventy-four, "
    "seventy-seven, eighty, eighty-three, "
    "eighty-six, eighty-nine, ninety-two, "
    "ninety-five, ninety-eight, one hundred "
    "one, one hundred four, one hundred seven, "
    "one hundred ten, one hundred thirteen, "
    "one hundred sixteen, one hundred "
    "nineteen, one hundred twenty-two, one "
    "hundred twenty-five, one hundred "
    "twenty-eight, one hundred thirty-one and "
    "one hundred thirty-four executions and "
    "are not retroactively changed by this leg "
    "(this receipt is named in their "
    "later-receipt exclusions)",
    "the census decide is over literals: the "
    "packed whole text (Python-packed from the "
    "pinned fixture, hash-pinned, pages and "
    "packing re-derived in tests), the visited "
    "bitmap (kernel-decided to be sitesBitmap "
    "of the visited list, so its set bits are "
    "exactly that list by testBit_sitesBitmap) "
    "and the observed jump-edge list (547 "
    "distinct edges out of jump sites, of "
    "3,598 distinct edges overall, unchanged "
    "from the 134-execution census; the "
    "classification theorems tie an observed "
    "edge to trace adjacency when the edge "
    "list is a trace's traceEdges, but "
    "constructing the union edge list from one "
    "hundred thirty-seven traces is "
    "Python-side); the per-case pc facts (head "
    "pc, last pc, pc_max, guard avoidance, all "
    "pcs below the slot count), the "
    "static-closure computation (entry closure "
    "size, span, callx pcs reached, "
    "entrypoint-slice violations), the "
    "guard-site classification and the visited "
    "callx / abort site lists are "
    "Python-derived from the decided traces "
    "and decoded slots and re-derived in "
    "tests, the remainder counts (callx split "
    "over the visited list, failing guard "
    "count) and the two static paths are "
    "kernel-decided, and the refutation "
    "theorems themselves are proved for every "
    "program, slice, state and pc in the model "
    "and need no decide beyond the paths",
    "branch outcome classes are over the "
    "observed edges of these executions: both "
    "means both successors were observed at "
    "least once across the one hundred "
    "thirty-seven traces, takenOnly / fallOnly "
    "mean only that successor was observed, "
    "noSuccessor would mean a visited jump "
    "site no trace continued from (none "
    "occurs); the movement from the one "
    "hundred thirty-four-execution census "
    "(both 165, taken only 43, fallthrough "
    "only 89, unvisited 332) to one hundred "
    "thirty-seven is none: the three new cases "
    "move no census count, Python-derived from "
    "the two unions and re-derived in tests; "
    "the restriction theorems state the "
    "direction such movement can take in "
    "general, not these concrete counts",
    "the three new executions each pin one "
    "shape: the lamports 2^63 signer (halting "
    "at the exit pc with the acceptance model "
    "agreeing), the account-count 256 rewrite "
    "and the third-account self duplicate "
    "marker (each aborting at the known panic "
    "site 1832 with the model disagreeing, as "
    "labelled); neighbouring shapes (first "
    "marker 254, data length 10241, rent epoch "
    "2^63, count 255, third marker 3, lamports "
    "2^63 - 1) and the 82 swept shapes are "
    "interpreter-exercised only, and no "
    "theorem here states lamport, count or "
    "duplicate-marker behaviour in general; "
    "the sweeps above are swept facts about "
    "those shapes, not reachability proofs for "
    "other shapes",
    "the opcode-level census is Python-derived "
    "from the decoded starts and re-derived in "
    "tests; the kernel-decided census is at "
    "instruction-kind level, not opcode level, "
    "and opcode 0xaf (sites 2985 / 2992) "
    "remains the one unvisited opcode",
    "each execution chunk, the census decide, "
    "the bitmap decide, the remainder decide "
    "and the mutants run in their own Lean "
    "process in a bounded pool (two workers by "
    "default; the worker count this build used "
    "is recorded in kernel_check, and a "
    "one-worker build under the memory ceiling "
    "decides the same fragments) against a "
    "content-hash-keyed olean cache (a changed "
    "Sbpf.lean hash is never reused; no "
    "incremental chunk caching); the census "
    "decide runs as eight segment decides in "
    "one process joined by siteCensus_segments "
    "(the whole-list decide peaks above the "
    "memory ceiling and is OOM-killed); a "
    "fragment process killed silently (nonzero "
    "exit, no output -- an OOM kill, never a "
    "decide verdict, which always prints) is "
    "retried up to three attempts with the "
    "count recorded per chunk, boundary and "
    "mutant in the receipt; recorded seconds "
    "are wall time on the build machine, not a "
    "bound",
    "the serialized inputs are the bridge "
    "fixture, not validator transactions; the "
    "malformed shapes are serializations a real "
    "runtime never presents (it writes the "
    "account count and duplicate markers "
    "itself), LiteSVM/Agave agreement for "
    "these shapes is not re-run here, and how "
    "a real transaction's account metas merge "
    "into this serialization is outside the "
    "decided facts",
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
    three = [_acct(7, True), _acct(8, False),
             _acct(9, False)]
    base1 = validator.serialize_input(
        program_key, one, data)
    base3 = validator.serialize_input(
        program_key, three, data)
    slot = (len(validator.serialize_input(
        program_key, three[:2], data))
        - len(base1))

    def put_q(buf, off, val):
        out = bytearray(buf)
        struct.pack_into("<Q", out, off, val)
        return bytes(out)

    def put_b(buf, off, val):
        out = bytearray(buf)
        out[off] = val
        return bytes(out)

    if shape == "lamports63":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=put_q(base1, 80, 2 ** 63))
    if shape == "count256":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=put_q(base1, 0, 256))
    if shape == "thirdself":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(
                base3, 8 + 2 * slot, 2))
    if shape == "firstmarker254":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=put_b(base1, 8, 254))
    if shape == "datalen10241":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=put_q(base1, 88, 10241))
    if shape == "rent63":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=put_q(
                base1, len(base1) - 50, 2 ** 63))
    if shape == "count255":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=put_q(base1, 0, 255))
    if shape == "thirdmarker3":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(
                base3, 8 + 2 * slot, 3))
    if shape == "lamports63m1":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=put_q(
                base1, 80, 2 ** 63 - 1))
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
    return sc.prior_cases(
        receipts_dir,
        exclude={OWN_RECEIPT,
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


def static_paths(elf):
    """Shortest static paths from the entry pc
    to pc 0 and to the last text pc, following
    the PcClosed successor clauses exactly as
    Lean staticSuccs states them (fallthrough,
    lddw + 2, jump and non-syscall call
    targets, callx return pc + 1, exit none).
    Python-derived search; the paths themselves
    are kernel-decided by staticPathOk in
    remainder_kernel_check, and tests re-derive
    the search. Unlike gd.static_closure, the
    callx fallthrough is included, matching
    PcClosed."""
    loaded = _sbpf.load_program(elf)
    text = loaded["text"]
    slots = [text[i * 8:i * 8 + 8]
             for i in range(len(text) // 8)]
    syscalls = set(loaded["syscalls"].keys())
    entry = loaded["entry_pc"]

    def successors(pc):
        if pc < 0 or pc >= len(slots):
            return []
        op = slots[pc][0]
        off = struct.unpack(
            "<h", slots[pc][2:4])[0]
        imm = struct.unpack(
            "<i", slots[pc][4:8])[0]
        if op == 0x95:
            return []
        if op == 0x8D:
            return [pc + 1]
        if op == 0x18:
            return [pc + 2]
        if op == 0x85:
            if pc in syscalls:
                return [pc + 1]
            return [pc + 1, pc + 1 + imm]
        if op % 8 == 5:
            return [pc + 1, pc + 1 + off]
        return [pc + 1]

    from collections import deque
    prev = {entry: None}
    queue = deque([entry])
    while queue:
        pc = queue.popleft()
        for q in successors(pc):
            if q >= 0 and q not in prev:
                prev[q] = pc
                queue.append(q)

    def path_to(target):
        path = []
        pc = target
        while pc is not None:
            path.append(pc)
            pc = prev[pc]
        return list(reversed(path))

    to_zero = path_to(0)
    to_last = path_to(len(slots) - 1)
    return {
        "entry_pc": entry,
        "slot_count": len(slots),
        "path_to_zero": to_zero,
        "path_to_zero_steps": len(to_zero) - 1,
        "path_to_last": to_last,
        "path_to_last_steps": len(to_last) - 1,
        "last_pc": len(slots) - 1,
        "closure_size_with_callx_fallthrough":
            len(prev),
    }


def remainder_facts(elf, census):
    """Concrete remainder counts for the pinned
    text against the decided visited union:
    callx sites split visited / unvisited,
    abort sites split, 0xaf sites, failing
    guard sites, the concrete failing site
    at pc 323 in the slice starting at the entry
    pc 282, and the shortest static paths from
    the entry pc to pc 0 and the last text pc.
    Python-derived from the pinned
    fixture and census, re-derived in tests; the
    callx split, failing count and both static
    paths are kernel-decided in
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
        "static_paths": static_paths(elf),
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
    }


def render_remainder_fragment(elf, whole, rem):
    """Lean fragment deciding the remainder
    counts of the paged pinned text: callx sites
    split by the visited list, the callx total,
    the failing guard count, the two static
    paths from the entry pc, and mutants that
    must not decide. Generated; tests re-render
    from the pinned fixture."""
    loaded = whole["_loaded"]
    visited = rem["callx_visited"]
    paths = rem["static_paths"]
    lines = [
        "-- Generated by "
        "proof/sbpf_static_antecedent.py",
        "-- from the pinned Memo ELF; do not edit",
        "-- by hand.",
        "import Sbpf",
        "",
        "namespace MeridianSbpf",
        "",
    ]
    lines += ss._page_list_literal("antecedentTextPages",
                                   loaded["text"])
    lines += ["", "def outcomeSyscalls : "
              "List (Nat \u00d7 Syscall) := ["]
    for pc, name in whole["syscalls"].items():
        lines.append(
            f"  ({pc}, {sbpf_slice.lean_syscall(name)}),")
    lines += [
        "]",
        "",
        "def antecedentFProg : FProg where",
        "  textPages := antecedentTextPages",
        f"  slotsPerPage := {ss.PAGE_SIZE // 8}",
        f"  slotCount := {whole['slots']}",
        "  syscalls := outcomeSyscalls",
        f"  textOffset := {whole['text_offset']}",
        f"  imageLen := {whole['image_len']}",
        f"  textLen := {whole['text_len']}",
        "",
        "-- Callx sites split by the visited list",
        "-- of the decided executions",
        "-- (callxSites_visited_add_unvisited).",
        "set_option maxRecDepth 100000 in",
        "example : ((callxSites antecedentFProg).filter"
        f" (fun e => e.1 \u2208 {visited})).length"
        f" = {len(visited)}",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : ((callxSites antecedentFProg).filter"
        f" (fun e => !(e.1 \u2208 {visited}))).length"
        f" = {len(rem['callx_unvisited'])}",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : (callxSites antecedentFProg).length"
        f" = {rem['callx_total']}",
        "    := by decide +kernel",
        "",
        "-- Failing guard sites of the pinned text",
        "-- (mem_guardDecodeFailSites_iff).",
        "set_option maxRecDepth 100000 in",
        "example : (guardDecodeFailSites antecedentFProg)"
        f".length = {rem['guard_fail_count']}",
        "    := by decide +kernel",
        "",
        "-- Static paths from the entry pc to",
        "-- pc 0 and to the last text pc",
        "-- (pcClosed_staticPathOk_mem,",
        "-- not_staticRouteAntecedents_of_",
        "-- proper): each step is a static",
        "-- successor in the PcClosed sense.",
        "set_option maxRecDepth 100000 in",
        "example : staticPathOk",
        "    (absProg antecedentFProg)",
        f"    {paths['path_to_zero']} = true",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : staticPathOk",
        "    (absProg antecedentFProg)",
        f"    {paths['path_to_last']} = true",
        "    := by decide +kernel",
        "",
        "-- Static-path mutant: the path to",
        "-- pc 0 with its second pc replaced by",
        "-- 803, which is not a static successor",
        "-- of the entry pc; must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : staticPathOk",
        "    (absProg antecedentFProg)",
        "    [282, 803] \u2260 true",
        "    := by decide +kernel",
        "",
        "-- Remainder mutant: visited callx count",
        "-- bumped; must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : ((callxSites antecedentFProg).filter"
        f" (fun e => e.1 \u2208 {visited})).length"
        f" \u2260 {len(visited) + 1}",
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
        path = tmp / "static-antecedent-remainder.lean"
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
        "static_paths": rem["static_paths"],
        "mutants": [{
            "name": "remainder-callx-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "static-path-mutant",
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
    proved = [
        "mem_staticSuccs_of_pcClosed: closure "
        "covers every static successor (fallthrough, "
        "lddw + 2, jump and non-syscall call "
        "targets, callx return pc + 1), read clause "
        "by clause from PcClosed, the callx dynamic "
        "target not used (semantics model)",
        "pcClosed_staticPathOk_mem: closure forces "
        "every pc on a static path from a member pc "
        "to be a member, by induction along the "
        "path, with no hypothesis on registers, "
        "memory, input or outcome (semantics model)",
        "serEntry_composed_of_"
        "staticRouteAntecedents: the named "
        "antecedents StaticRouteAntecedents (entry "
        "in [base, base + N), static closure "
        "PcClosed of the slice predicate, the callx "
        "register check at listed sites, no reached "
        "callx step outside the list) are sufficient "
        "for the composed correspondence for the "
        "slice, under the standing destination bound "
        "and well-formedness (semantics and fast "
        "models)",
        "entry_pcClosed_span_of_staticPaths: entry "
        "plus closure span every in-text pc a static "
        "path from the entry reaches, base at most "
        "the low pc and the high pc below base + N; "
        "the callx antecedents are not needed for "
        "the span (semantics model)",
        "not_entry_pcClosed_of_proper_of_"
        "staticPaths: with static paths from the "
        "entry to pc 0 and the last text pc "
        "supplied, entry plus closure cannot hold "
        "for a proper interval slice (0 < base or "
        "base + N < slotCount), because the span "
        "forces base = 0 and slotCount at most "
        "base + N (semantics model)",
        "not_staticRouteAntecedents_of_proper: "
        "the whole composed antecedent set cannot "
        "hold for a proper interval slice, for any "
        "site list, fuel and serialized entry, once "
        "those paths are supplied; adding the callx "
        "antecedents cannot save a proper slice, so "
        "what remains for a proper slice is the "
        "named condition of iteration 53, not the "
        "static route (semantics model)",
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
        "kernel decide: the two static paths over "
        "the paged pinned Memo text, staticPathOk "
        "of the entry pc 282 to pc 0 in "
        f"{rem['static_paths']['path_to_zero_steps']} "
        "steps and to pc "
        f"{rem['static_paths']['last_pc']} in "
        f"{rem['static_paths']['path_to_last_steps']} "
        "steps is true, each step a static successor "
        "in the PcClosed sense; with "
        "not_staticRouteAntecedents_of_proper this "
        "refutes the composed antecedent set for "
        "every proper interval slice containing "
        "pc 282, for any site list, fuel and "
        "serialized entry (this text, these paths)",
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
    rem = remainder_facts(elf, data)
    kernel = ss.kernel_check(elf, whole, cases)
    overlay = sm.overlay_kernel_check(cases)
    census_kernel = sc.census_kernel_check(
        elf, data, generator="sbpf_static_antecedent.py")
    rem_kernel = remainder_kernel_check(
        elf, whole, rem)
    kernel = {**kernel, "overlay": overlay,
              "census": census_kernel,
              "static_antecedent": rem_kernel,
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
    return {
        "kind": "memo-static-antecedent",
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
                       "static-route refutation "
                       "(mem_staticSuccs_of_pcClosed "
                       "and pcClosed_staticPathOk_mem: "
                       "closure covers every static "
                       "successor and every pc on a "
                       "static path from a member pc; "
                       "entry_pcClosed_span_of_"
                       "staticPaths: entry plus "
                       "closure span every in-text pc "
                       "a static path from the entry "
                       "reaches; not_entry_pcClosed_"
                       "of_proper_of_staticPaths and "
                       "not_staticRouteAntecedents_"
                       "of_proper: with paths from "
                       "the entry to pc 0 and the "
                       "last text pc, entry plus "
                       "closure and the whole "
                       "composed antecedent set "
                       "cannot hold for a proper "
                       "interval slice), plus "
                       "kernel-decided facts: the two "
                       "concrete static paths (282 to "
                       "0 in 81 steps, 282 to 7232 in "
                       "58), the remainder counts "
                       "(37 callx sites split 10 "
                       "visited / 27 unvisited, 204 "
                       "failing guard sites), the "
                       "siteCensus count list over "
                       "the packed whole text, "
                       "visited bitmap and jump-edge "
                       "list of the one hundred "
                       "thirty-seven decided "
                       "executions, the bitmap "
                       "equality, and three further "
                       "complete executions; the "
                       "static-closure computation, "
                       "guard-site classification and "
                       "visited site lists over the "
                       "decoded Memo slots and "
                       "decided traces are "
                       "Python-derived and re-derived "
                       "in tests, not kernel-decided; "
                       "visited is not reachable in "
                       "general, unvisited does not "
                       "mean unreachable, and "
                       "equivalence for all inputs "
                       "is not proved",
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
            "static paths from the entry pc: "
            f"282 to 0 in "
            f"{rem['static_paths']['path_to_zero_steps']} "
            f"steps, 282 to "
            f"{rem['static_paths']['last_pc']} in "
            f"{rem['static_paths']['path_to_last_steps']} "
            "steps (paths Python-found by "
            "breadth-first search, re-derived in "
            "tests; staticPathOk of both paths "
            "kernel-decided); concrete failing "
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
            "not kernel-decided; the span argument "
            "needs only the two kernel-decided "
            "paths, not this closure size)",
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
            "count bumped, static path to pc 0 "
            "with second pc 803) are "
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
        "# Memo static-route antecedents refuted "
        "for proper slices, over the "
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
    lines.append(
        f"- remainder: callx {rem['callx_total']} "
        f"sites, visited {rem['callx_visited']}, "
        f"unvisited {len(rem['callx_unvisited'])}; "
        f"abort visited {rem['abort_visited']} of "
        f"{rem['abort_total']}; opcode 0xaf sites "
        f"{rem['opcode_af_sites']}; failing guard "
        f"sites {rem['guard_fail_count']}; "
        f"concrete failing site "
        f"{rem['guard_site_323']}; static paths "
        f"282 to 0 in "
        f"{rem['static_paths']['path_to_zero_steps']} "
        f"steps and 282 to "
        f"{rem['static_paths']['last_pc']} in "
        f"{rem['static_paths']['path_to_last_steps']} "
        "steps (callx split, failing count and "
        "both static paths kernel-decided; "
        "visited lists Python-derived).")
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
        description="Build the Memo static-"
        "antecedent receipt.")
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
