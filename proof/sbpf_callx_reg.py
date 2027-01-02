"""Callx register condition bounded exactly as a
decidable check and split by site, discharged
over the decided execution set, three further
Memo executions kernel decided, census
re-decided over 125 executions.

Iteration 48 shrunk the bounded callx-target
hypothesis to a register-value condition over
the states a trace reaches
(hcallx_of_reg_mem_slice) and iteration 49
shrunk the guard hypothesis to an opcode
condition (guardDecodeOk, entrypoint guard
slot 794 discharged); neither discharged the
other. proof/Sbpf.lean now packages the
register condition as the decidable per-value
check callxRegInSlice, exact by
callxRegInSlice_iff, and bounds it exactly:
for a running callx step the successor pc lies
in [base, base + N) iff the check passes on
the register value taken or the value is in
the image before the text start and the slice
starts at 0, landing at pc 0 by truncated
subtraction (step_callx_pc_mem_slice_iff).
That pre-text corner is the only place the
register condition is stronger than successor
membership. The bounded hypothesis and the
composed statement follow from the check at
each reached callx step
(hcallx_of_callxRegInSlice,
serEntry_composed_of_pcClosed_callxRegInSlice),
and the check needs assuming only at listed
sites when no callx step outside the list is
reached (hcallx_of_callxRegInSlice_sites,
serEntry_composed_of_pcClosed_callxRegInSlice_sites).
callxEdgesInSlice packages an observed edge
list as a decidable check
(callxEdgesInSlice_iff), the canonical image
value of an in-slice target passes the
register check inside the image
(callxRegInSlice_canonical,
callxEdgesInSlice_canonical_reg), and the
callx sites split by any site list
(callxSites_visited_add_unvisited).

For the pinned Memo text the check is
discharged over the decided execution set
only, stated exactly: 37 callx sites split
into the 10 visited by the 125 decided
executions and the 27 unvisited
(kernel-decided site list and both filters),
17 distinct observed callx edges, every
target in [1, 7233) (kernel-decided edge
check at base 1, so no target is pc 0 and the
pre-text corner does not arise), hence by
step_callx_pc_mem_slice_iff the register
check held at every callx step those
executions took, for the whole-text slice.
That does not generalize: a site visited
before can hold a different register value on
another input, so for another input what
remains assumed is exactly static closure
(which still fails for every proper Memo
interval slice containing the entry pc), the
register check at the 10 visited sites on
that input, and that the 27 unvisited sites
are not reached; the guard opcode condition
of iteration 49 is already discharged at the
entrypoint guard slot 794 and is not the
remaining hypothesis on this route. The 27
unvisited sites are unvisited, not
unreachable. This is the model against
itself; it does not prove the model matches
the ELF, the interpreter or Agave on any
input. Whole-program equivalence is not
proved. Agreement with Agave is not claimed.

Differential search for this leg swept,
against the 122-execution visited union,
truncations and extensions of zero-, one- and
two-account and duplicate-account
serializations, single-byte mutations of the
header and tail regions, account-count,
account-data-length and instruction-length
field rewrites, account shapes up to 32
accounts with signer patterns, account data
lengths and lamport extremes, memo lengths
and invalid-byte patterns, a codepoint sweep
across the planes, and seeded random
multi-byte malformed serializations, each
interpreter-run; none reached a new site, an
unvisited callx site among the 27, the
unvisited 0xaf opcode sites 2985 / 2992, or
a new abort site. Unvisited does not mean
unreachable. The three cases decided here are
new malformed-serialization shapes, each
exercising visited callx sites only, none
visiting a new site:

  zero-accounts-insnlen-overrun
              instruction-data-length field
              rewritten 2 -> 100 over zero
              accounts, memo "hi" read into
              the program id: 1,082 steps,
              halts logging invalid UTF-8
              from byte 6, model disagrees.
  signer-flag-byte-two
              signer flag byte rewritten
              1 -> 2 over one signing
              account: 15,124 steps, halts
              logging the signer and memo,
              model agrees.
  second-account-duplicate-index-one
              second account's duplicate
              marker rewritten 0xff -> 1
              (duplicate of index 1 with one
              account deserialized): 4,099
              steps, aborts at the known
              panic site 1832, no new abort
              site, model disagrees.

Census over 125 executions (122 prior + 3
new): 3,358 of 7,024 instruction starts
visited (47.8%, unchanged -- no new site),
conditional jumps both-successors 165, taken
only 43, fallthrough only 89, unvisited 332
(all unchanged); distinct edges and jump
edges as recorded in the receipt. Census
count list and visited bitmap kernel-decided
again over the new literals, same three
census mutants plus per-case packed/r0
mutants rejected, plus the callx site list,
visited/unvisited filters, observed-edge
checks and canonical register check decides
and their mutants. Earlier census receipts
are snapshots over their 65 / 71 / 74 / 77 /
80 / 83 / 86 / 89 / 92 / 95 / 98 / 101 /
104 / 107 / 110 / 113 / 116 / 119 / 122
executions and are not retroactively
changed: this receipt is named in their
later-receipt exclusions, and this leg's
prior set is every bridge receipt except its
own, each trace tied to its decided chunks
before counting. The union is Python set
arithmetic, re-derived in tests, not one
Lean theorem over 125 traces.
"""
import hashlib
import itertools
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
import sbpf_whole_text as wt  # noqa: E402
import validator  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = "memo-callx-reg-2026-12-29.json"

NEW_THEOREMS = [
    "callxRegInSlice_iff",
    "step_callx_pc_mem_slice_iff",
    "hcallx_of_callxRegInSlice",
    "hcallx_of_callxRegInSlice_sites",
    "serEntry_composed_of_pcClosed_callxRegInSlice",
    "serEntry_composed_of_pcClosed_callxRegInSlice_sites",
    "callxEdgesInSlice_iff",
    "callxRegInSlice_canonical",
    "callxEdgesInSlice_canonical_reg",
    "callxSites_visited_add_unvisited",
]

AXIOM_THEOREMS = [*gd.AXIOM_THEOREMS, *NEW_THEOREMS]


# (label, shape, data, account description).
# Shapes are malformed serializations mutated
# from a well-formed base (see _run_shape):
# "insnlen<N>" rewrites the instruction-data
# length field of a zero-account serialization,
# "signerflag<V>" / "writableflag<V>" /
# "execflag<V>" rewrite one flag byte of a
# one-signing-account serialization,
# "seconddup<V>" rewrites the second account's
# duplicate marker, "pidmut" flips the last
# program-id byte of a zero-account
# serialization.
CASES = [
    ("zero-accounts-insnlen-overrun",
     "insnlen100", b"hi",
     "zero accounts; instruction-data-length "
     "field rewritten 2 -> 100, memo data "
     "\"hi\" read into the program id"),
    ("signer-flag-byte-two",
     "signerflag2", b"hi",
     "one signing account (key 0x07 * 32); "
     "signer flag byte rewritten 1 -> 2, memo "
     "data \"hi\""),
    ("second-account-duplicate-index-one",
     "seconddup1", b"hi",
     "two accounts (first signing); second "
     "account duplicate marker rewritten "
     "0xff -> 1, memo data \"hi\""),
]

# Interpreter-only ring: neighbouring malformed
# shapes (instruction length zero and three,
# writable and executable flag byte two, a
# larger second-account duplicate index, a
# mutated program id), none reaching a new
# site, an unvisited callx site, 0xaf or a new
# abort site.
DIFFERENTIALS = [
    ("zero-accounts-insnlen-zero",
     "insnlen0", b"hi",
     "zero accounts; instruction-data-length "
     "field rewritten 2 -> 0"),
    ("zero-accounts-insnlen-three",
     "insnlen3", b"hi",
     "zero accounts; instruction-data-length "
     "field rewritten 2 -> 3"),
    ("writable-flag-byte-two",
     "writableflag2", b"hi",
     "one signing account; writable flag byte "
     "rewritten 1 -> 2"),
    ("executable-flag-byte-two",
     "execflag2", b"hi",
     "one signing account; executable flag "
     "byte rewritten 0 -> 2"),
    ("second-account-duplicate-index-seven",
     "seconddup7", b"hi",
     "two accounts (first signing); second "
     "account duplicate marker rewritten "
     "0xff -> 7"),
    ("zero-accounts-pid-mutated",
     "pidmut", b"hi",
     "zero accounts; last program-id byte "
     "flipped"),
]

AGREE_PATTERN = [False, True, False]

LIMITS = [
    "proved is the Lean register-condition "
    "bound (callxRegInSlice_iff: the decidable "
    "check is exactly iteration 48's "
    "register-value condition; "
    "step_callx_pc_mem_slice_iff: for a running "
    "callx step the successor pc lies in "
    "[base, base + N) iff the check passes on "
    "the value taken or the value is in the "
    "image before the text start and the slice "
    "starts at 0, landing at pc 0, so the "
    "pre-text corner is the only place the "
    "register condition is stronger than "
    "successor membership; "
    "hcallx_of_callxRegInSlice and "
    "serEntry_composed_of_pcClosed_callxRegInSlice: "
    "the bounded hypothesis and composed "
    "statement from the check at each reached "
    "callx step; hcallx_of_callxRegInSlice_sites "
    "and serEntry_composed_of_pcClosed_"
    "callxRegInSlice_sites: the check assumed "
    "only at listed sites plus no callx step "
    "outside the list reached; "
    "callxEdgesInSlice_iff, "
    "callxRegInSlice_canonical and "
    "callxEdgesInSlice_canonical_reg: the "
    "observed-edge check exact and canonical "
    "image values of in-slice targets passing "
    "the register check inside the image; "
    "callxSites_visited_add_unvisited: the "
    "site list splits by any site list) plus "
    "kernel-decided facts: the callxSites list "
    "of the pinned text (37 sites with "
    "registers), its visited filter (the 10 "
    "sites the one hundred twenty-five decided "
    "executions visited) and unvisited filter "
    "(the other 27), the observed-edge checks "
    "over the 17 distinct observed callx edges "
    "(every target in [0, 7233) and in "
    "[1, 7233), so no target is pc 0 and the "
    "pre-text corner does not arise on those "
    "steps), the canonical register check over "
    "those edges, the siteCensus count list "
    "over the packed whole text, visited "
    "bitmap and jump-edge list of the one "
    "hundred twenty-five decided executions, "
    "sitesBitmap of the visited list equalling "
    "that bitmap, and three further complete "
    "executions; whole-program model-to-ELF "
    "equivalence for the Memo acceptance rule "
    "is not proved -- one hundred twenty-five "
    "kernel-decided inputs agreeing exactly as "
    "recorded does not prove it for any other "
    "input, and bounding the register "
    "condition in the model does not prove the "
    "model matches the ELF, the interpreter or "
    "Agave on any input",
    "what remains assumed is stated exactly: "
    "over the decided execution set the "
    "register check is discharged (every "
    "observed callx target in [1, 7233), "
    "kernel-decided over the literal edge "
    "list, the edge list itself Python-"
    "extracted from the kernel-decided traces "
    "and re-derived in tests), but that "
    "discharge is over those one hundred "
    "twenty-five executions only and does not "
    "generalize -- a visited site can hold a "
    "different register value on another "
    "input. For another input on the "
    "static-closure route what remains assumed "
    "is static closure of the slice predicate, "
    "the register check at the 10 visited "
    "sites on that input, and that the 27 "
    "unvisited sites are not reached "
    "(serEntry_composed_of_pcClosed_"
    "callxRegInSlice_sites with the visited "
    "list); on the in-text-bound route the "
    "bound plus the guard opcode condition "
    "only when the guard pc is traced and in "
    "the text (iteration 49, discharged at the "
    "entrypoint guard slot 794, opcode 0x95). "
    "For the pinned Memo ELF static closure "
    "fails for every proper interval slice "
    "containing the entry pc, computed from "
    "the decoded slots in this receipt "
    "(Python-derived, re-derived in tests, not "
    "kernel-decided): the static successor "
    "closure of entry pc 282 is 3,132 pcs "
    "spanning 0 to 7232 and reaching 7 callx "
    "pcs, so any closed interval slice "
    "containing the entry must span the whole "
    "text, and the 512-slot entrypoint slice "
    "[282, 794) has 37 closure violations, "
    "first the call at 285 to 803; the "
    "whole-text instance is unconditional in "
    "the model (iteration 47). Running at a "
    "fuel boundary means fuel exhausted, not "
    "success",
    "the register check is not a static check: "
    "it quantifies over the register values "
    "taken at reached callx steps, and no "
    "theorem here states which values the 10 "
    "visited or 27 unvisited callx sites hold "
    "on inputs not run. The image window is "
    "wider than the text (textOffset 232, "
    "imageLen 74800, textLen 57864, 7233 "
    "slots): a value in the image past the "
    "text end lands past the slot count and a "
    "value in the image before the text start "
    "lands at pc 0, which is exactly the "
    "pre-text corner of "
    "step_callx_pc_mem_slice_iff; the observed "
    "targets (59 to 7006) avoid both. The 27 "
    "unvisited callx sites are unvisited, not "
    "unreachable",
    "visited means visited by these one "
    "hundred twenty-five executions and "
    "unvisited does not mean unreachable: no "
    "shape swept this leg (truncations and "
    "extensions of zero-, one- and two-account "
    "and duplicate-account serializations, "
    "single-byte header and tail mutations, "
    "account-count, account-data-length and "
    "instruction-length field rewrites, "
    "account shapes up to 32 accounts, memo "
    "length and invalid-byte patterns, a "
    "codepoint sweep across the planes, and "
    "seeded random multi-byte malformed "
    "serializations, swept against the "
    "122-execution union) reached a new site, "
    "an unvisited callx site among the 27, "
    "the unvisited 0xaf opcode sites 2985 / "
    "2992 or a new abort site, and earlier "
    "legs' sweeps against the 104-, 107-, "
    "110-, 113-, 116- and 119-execution unions "
    "(recorded in the guard-fault, "
    "halted-char, intext, composed, callx and "
    "guard-decode receipts) found none either; "
    "other account shapes, keys, memo contents "
    "and serializations may reach further "
    "sites, branch outcomes and syscall sites",
    "only two of the ELF's 67 abort call sites "
    "(1832 panic handler, 1834 allocation "
    "failure) and all five sol_log_ sites are "
    "visited by the one hundred twenty-five "
    "executions; the remaining abort sites "
    "are unvisited, not proved unreachable, "
    "and no theorem here states that every "
    "reachable abort or log site behaves as "
    "modelled; of the three decided cases one "
    "aborts at the known panic site 1832 "
    "(second-account duplicate index, a "
    "malformed shape distinct from the prior "
    "first-account duplicate and count-overrun "
    "families, but no new abort site) and two "
    "halt at the exit pc 322",
    "the visited and edge unions are Python "
    "set arithmetic over the traces in the "
    "checked-in bridge receipts plus the "
    "three new cases, re-derived in tests, "
    "not one Lean theorem over one hundred "
    "twenty-five traces; each prior trace is "
    "tied to its kernel-decided chunks before "
    "counting (trace sha256 re-derives, chunk "
    "steps cover the trace, every packed "
    "trace segment re-derives from its trace "
    "segment, and packTrace is proved "
    "injective at base 8192 above every pc), "
    "and the new cases' traces are decided "
    "chunk by chunk in this leg, but the "
    "union step itself is exercised, not "
    "kernel-decided; the earlier census "
    "receipts remain snapshots over their "
    "sixty-five, seventy-one, seventy-four, "
    "seventy-seven, eighty, eighty-three, "
    "eighty-six, eighty-nine, ninety-two, "
    "ninety-five, ninety-eight, one hundred "
    "one, one hundred four, one hundred "
    "seven, one hundred ten, one hundred "
    "thirteen, one hundred sixteen, one "
    "hundred nineteen and one hundred "
    "twenty-two executions and are not "
    "retroactively changed by this leg (this "
    "receipt is named in their later-receipt "
    "exclusions)",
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
    "122-execution census; the classification "
    "theorems tie an observed edge to trace "
    "adjacency when the edge list is a "
    "trace's traceEdges, but constructing the "
    "union edge list from one hundred "
    "twenty-five traces is Python-side); the "
    "per-case pc facts (head pc, last pc, "
    "pc_max, guard avoidance, all pcs below "
    "the slot count), the static-closure "
    "computation (entry closure size, span, "
    "callx pcs reached, entrypoint-slice "
    "violations) and the observed callx edges "
    "are Python-derived from the decided "
    "traces and decoded slots and re-derived "
    "in tests, the callx site list, its "
    "visited and unvisited filters, the "
    "observed-edge checks and the canonical "
    "register check are kernel-decided over "
    "literals, and the register theorems "
    "themselves are proved for every program, "
    "slice, site list and value in the model "
    "and need no decide",
    "branch outcome classes are over the "
    "observed edges of these executions: both "
    "means both successors were observed at "
    "least once across the one hundred "
    "twenty-five traces, takenOnly / fallOnly "
    "mean only that successor was observed, "
    "noSuccessor would mean a visited jump "
    "site no trace continued from (none "
    "occurs); the movement from the one "
    "hundred twenty-two-execution census "
    "(both 165, taken only 43, fallthrough "
    "only 89, unvisited 332) to one hundred "
    "twenty-five is none: the three new "
    "malformed-serialization cases move no "
    "census count, Python-derived from the "
    "two unions and re-derived in tests; the "
    "restriction theorems state the direction "
    "such movement can take in general, not "
    "these concrete counts",
    "the three new executions each pin one "
    "shape: the instruction-length overrun, "
    "the signer flag byte two and the "
    "second-account duplicate index one; "
    "neighbouring shapes (instruction length "
    "zero and three, writable and executable "
    "flag byte two, second-account duplicate "
    "index seven, mutated program id) and the "
    "swept truncation, mutation, account, "
    "memo, codepoint and random malformed "
    "shapes are interpreter-exercised only, "
    "and no theorem here states flag-byte, "
    "length-field or duplicate-marker "
    "behaviour in general; the acceptance "
    "model disagrees on the instruction-length "
    "and duplicate-index cases (it assumes a "
    "well-formed serialization) and agrees on "
    "the signer-flag case, recorded per case; "
    "the sweeps above are swept facts about "
    "those shapes, not reachability proofs "
    "for other shapes",
    "the opcode-level census is Python-derived "
    "from the decoded starts and re-derived "
    "in tests; the kernel-decided census is "
    "at instruction-kind level, not opcode "
    "level, and opcode 0xaf (sites 2985 / "
    "2992) remains the one unvisited opcode",
    "each execution chunk, the census decide, "
    "the bitmap decide, the callx-register "
    "decide and the mutants run in their own "
    "Lean process in a bounded pool (two "
    "workers by default; the worker count "
    "this build used is recorded in "
    "kernel_check, and a one-worker build "
    "under the memory ceiling decides the "
    "same fragments) against a "
    "content-hash-keyed olean cache (a "
    "changed Sbpf.lean hash is never reused; "
    "no incremental chunk caching); the "
    "census decide runs as eight segment "
    "decides in one process joined by "
    "siteCensus_segments (the whole-list "
    "decide peaks above the memory ceiling "
    "and is OOM-killed); a fragment process "
    "killed silently (nonzero exit, no output "
    "-- an OOM kill, never a decide verdict, "
    "which always prints) is retried up to "
    "three attempts with the count recorded "
    "per chunk, boundary and mutant in the "
    "receipt; recorded seconds are wall time "
    "on the build machine, not a bound",
    "the serialized inputs are the bridge "
    "fixture, not validator transactions; "
    "the malformed shapes are serializations "
    "a real runtime never presents (it writes "
    "the length fields, flag bytes and "
    "duplicate markers itself), "
    "LiteSVM/Agave agreement for these shapes "
    "is not re-run here, and how a real "
    "transaction's account metas merge into "
    "this serialization is outside the "
    "decided facts",
    "agreement with Agave is not claimed; "
    "compute-unit and heap limits, CPI and "
    "every input not run are unchecked",
]


def _acct(key, signer):
    return {"key": bytes([key]) * 32,
            "owner": bytes(32),
            "lamports": 1000000, "data": b"",
            "is_signer": signer,
            "is_writable": True,
            "executable": False, "rent_epoch": 0}


def _run_shape(loaded, program_key, shape, data,
               chunked=False):
    if shape.startswith("insnlen"):
        value = int(shape[len("insnlen"):])
        buf = bytearray(validator.serialize_input(
            program_key, [], data))
        # Instruction-data-length field: account
        # count (8) = offset 8.
        buf[8:16] = struct.pack("<Q", value)
        return ss._run_case(
            loaded, program_key, (), (), data,
            chunked=chunked, accounts=[],
            buf_override=bytes(buf))
    if shape == "pidmut":
        buf = bytearray(validator.serialize_input(
            program_key, [], data))
        buf[-1] ^= 1
        return ss._run_case(
            loaded, program_key, (), (), data,
            chunked=chunked, accounts=[],
            buf_override=bytes(buf))
    if shape.startswith("seconddup"):
        value = int(shape[len("seconddup"):])
        accounts = [_acct(7, True), _acct(8, False)]
        buf = bytearray(validator.serialize_input(
            program_key, accounts, data))
        # Second account slot: count (8) + first
        # slot (10336) = offset 10344, its
        # duplicate marker byte.
        buf[10344] = value
        return ss._run_case(
            loaded, program_key, (), (True, False),
            data, chunked=chunked,
            accounts=accounts,
            buf_override=bytes(buf))
    for prefix, offset in (("signerflag", 9),
                           ("writableflag", 10),
                           ("execflag", 11)):
        if shape.startswith(prefix):
            value = int(shape[len(prefix):])
            accounts = [_acct(7, True)]
            buf = bytearray(
                validator.serialize_input(
                    program_key, accounts, data))
            # Flag bytes follow the duplicate
            # marker at offset 8.
            buf[offset] = value
            return ss._run_case(
                loaded, program_key, (), (True,),
                data, chunked=chunked,
                accounts=accounts,
                buf_override=bytes(buf))
    raise ValueError(f"unknown shape {shape!r}")


def reg_cases(elf):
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


def callx_facts(elf, cases):
    """Concrete callx facts for the pinned text:
    every callx site with its register (decoded
    imm, the register decode presents), the
    sites visited and the distinct callx edges
    observed over the prior decided traces plus
    the three new cases, and the geometry the
    register condition uses. Python-derived
    from the pinned fixture and the decided
    traces, re-derived in tests; the site list,
    its visited/unvisited filters, the
    observed-edge checks and the canonical
    register check are kernel-decided in
    reg_kernel_check."""
    loaded = _sbpf.load_program(elf)
    text = loaded["text"]
    slots = [text[i * 8:i * 8 + 8]
             for i in range(len(text) // 8)]
    sites = []
    for pc, slot in enumerate(slots):
        if slot[0] == 0x8D:
            imm = struct.unpack("<i", slot[4:8])[0]
            src = slot[1] >> 4
            reg = imm if 0 <= imm <= 10 else src
            sites.append({"pc": pc, "reg": reg,
                          "imm": imm, "src": src})
    site_pcs = {row["pc"] for row in sites}
    traces = [row["_trace"] for row in prior_cases()]
    traces += [case["interpreter"]["trace"]
               for case in cases]
    visited = set()
    edges = set()
    for trace in traces:
        visited.update(trace)
        for a, b in itertools.pairwise(trace):
            if a in site_pcs:
                edges.add((a, b))
    new_edges = set()
    for case in cases:
        trace = case["interpreter"]["trace"]
        for a, b in itertools.pairwise(trace):
            if a in site_pcs:
                new_edges.add((a, b))
    return {
        "program_base": 0x100000000,
        "text_offset": loaded["text_offset"],
        "image_len": len(loaded["image"]),
        "text_len": len(text),
        "slot_count": len(slots),
        "sites": sites,
        "site_count": len(sites),
        "visited_sites": sorted(visited & site_pcs),
        "unvisited_sites": sorted(site_pcs - visited),
        "observed_edges": [list(e)
                           for e in sorted(edges)],
        "observed_targets": sorted({b for _, b
                                    in edges}),
        "all_targets_below_slot_count": all(
            b < len(slots) for _, b in edges),
        "all_targets_nonzero": all(
            b > 0 for _, b in edges),
        "new_case_edges": [list(e)
                           for e in sorted(new_edges)],
        "image_window_past_text_pc_max": (
            (len(loaded["image"])
             - loaded["text_offset"] - 1) // 8),
    }


def render_reg_fragment(elf, whole, callx):
    """Lean fragment deciding callxSites of the
    paged pinned text against the Python-derived
    site/register list, its visited and
    unvisited filters, the observed-edge checks
    (targets in [0, 7233) and [1, 7233)) and
    the canonical register check over the
    literal edge list, plus mutants that must
    not decide. Generated; tests re-render from
    the pinned fixture."""
    loaded = whole["_loaded"]
    sites = [(row["pc"], row["reg"])
             for row in callx["sites"]]
    visited = callx["visited_sites"]
    unvisited = callx["unvisited_sites"]
    visited_pairs = [(pc, reg) for pc, reg in sites
                     if pc in set(visited)]
    unvisited_pairs = [(pc, reg) for pc, reg in sites
                       if pc in set(unvisited)]
    mutant = list(sites)
    pc0, reg0 = mutant[0]
    mutant[0] = (pc0, reg0 + 1)
    edges = [tuple(e) for e in callx["observed_edges"]]
    edge_mutant = list(edges)
    edge_mutant[0] = (edges[0][0],
                      callx["slot_count"])
    lines = [
        "-- Generated by proof/sbpf_callx_reg.py",
        "-- from the pinned Memo ELF; do not edit",
        "-- by hand.",
        "import Sbpf",
        "",
        "namespace MeridianSbpf",
        "",
    ]
    lines += ss._page_list_literal("regTextPages",
                                   loaded["text"])
    lines += ["", "def regSyscalls : "
              "List (Nat \u00d7 Syscall) := ["]
    for pc, name in whole["syscalls"].items():
        lines.append(
            f"  ({pc}, {sbpf_slice.lean_syscall(name)}),")
    lines += [
        "]",
        "",
        "def regFProg : FProg where",
        "  textPages := regTextPages",
        f"  slotsPerPage := {ss.PAGE_SIZE // 8}",
        f"  slotCount := {whole['slots']}",
        "  syscalls := regSyscalls",
        f"  textOffset := {whole['text_offset']}",
        f"  imageLen := {whole['image_len']}",
        f"  textLen := {whole['text_len']}",
        "",
        "-- The exact callx site/register list of",
        "-- the pinned text (mem_callxSites_iff).",
        "set_option maxRecDepth 100000 in",
        f"example : callxSites regFProg = {sites}",
        "    := by decide +kernel",
        "",
        "-- The visited filter: the sites the",
        "-- decided executions visited.",
        "set_option maxRecDepth 100000 in",
        "example : (callxSites regFProg).filter",
        f"    (fun e => e.1 \u2208 {visited})",
        f"    = {visited_pairs}",
        "    := by decide +kernel",
        "",
        "-- The unvisited filter: the other sites",
        "-- (callxSites_visited_add_unvisited).",
        "set_option maxRecDepth 100000 in",
        "example : (callxSites regFProg).filter",
        f"    (fun e => !(e.1 \u2208 {visited}))",
        f"    = {unvisited_pairs}",
        "    := by decide +kernel",
        "",
        "-- Every observed callx target of the",
        "-- decided executions is in the text",
        "-- (callxEdgesInSlice_iff).",
        f"example : callxEdgesInSlice {edges} 0",
        f"    {callx['slot_count']} = true",
        "    := by decide +kernel",
        "",
        "-- No observed target is pc 0, so the",
        "-- pre-text corner of",
        "-- step_callx_pc_mem_slice_iff does not",
        "-- arise on those steps.",
        f"example : callxEdgesInSlice {edges} 1",
        f"    {callx['slot_count'] - 1} = true",
        "    := by decide +kernel",
        "",
        "-- The canonical image value of every",
        "-- observed target passes the register",
        "-- check (callxEdgesInSlice_canonical_reg).",
        f"example : ({edges} : List (Nat \u00d7 Nat)).all",
        "    (fun e => callxRegInSlice regFProg 0",
        f"      {callx['slot_count']}",
        "      (programBase + regFProg.textOffset",
        "        + 8 * e.2)) = true",
        "    := by decide +kernel",
        "",
        "-- Register mutant: first site's register",
        "-- bumped; must not decide.",
        "set_option maxRecDepth 100000 in",
        f"example : callxSites regFProg \u2260 {mutant}",
        "    := by decide +kernel",
        "",
        "-- Edge mutant: first target bumped to",
        "-- the slot count; the edge check must",
        "-- not pass.",
        f"example : callxEdgesInSlice {edge_mutant} 0",
        f"    {callx['slot_count']} = false",
        "    := by decide +kernel",
        "",
        "end MeridianSbpf",
        "",
    ]
    return "\n".join(lines)


def reg_kernel_check(elf, whole, callx):
    """Kernel-decide the callx-register fragment
    in its own Lean process against the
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
        path = tmp / "callx-reg-sites.lean"
        path.write_text(
            render_reg_fragment(elf, whole, callx))
        run = subprocess.run(
            [lean, str(path)], capture_output=True,
            text=True, timeout=900,
            env={**os.environ,
                 "LEAN_PATH": str(olean_dir)},
            cwd=tmp)
    return {
        "checked": True,
        "ok": run.returncode == 0,
        "sites": callx["site_count"],
        "visited_sites": len(callx["visited_sites"]),
        "unvisited_sites":
            len(callx["unvisited_sites"]),
        "observed_edges": len(callx["observed_edges"]),
        "mutants": [
            {"name": "callx-register-mutant",
             "rejected": run.returncode == 0},
            {"name": "callx-edge-target-mutant",
             "rejected": run.returncode == 0},
        ],
        "seconds": round(time.time() - started, 1),
        "olean_cache": cache,
        "output_tail": (run.stdout + run.stderr)[-500:],
    }


def _proved(cases, data, kernel, bounds, callx):
    c = data
    cond = c["conditional_jump_outcomes"]
    ja = c["ja_outcomes"]
    call = c["call_rows"]
    before = c["prior_census"]
    bcond = before["conditional_jump_outcomes"]
    proved = [
        "callxRegInSlice_iff: the decidable "
        "register check passes iff the value lies "
        "in the slice's image interval inside the "
        "image window or its small interval below "
        "textLen outside it, exactly iteration "
        "48's register-value condition "
        "(semantics model)",
        "step_callx_pc_mem_slice_iff: for a "
        "running callx step the successor pc lies "
        "in [base, base + N) iff the register "
        "check passes on the value taken or the "
        "value is in the image before the text "
        "start and the slice starts at 0 with "
        "0 < N, landing at pc 0 by truncated "
        "subtraction; the pre-text corner is the "
        "only place the register condition is "
        "stronger than successor membership, so "
        "it cannot shrink past that in general "
        "(semantics model)",
        "hcallx_of_callxRegInSlice / "
        "serEntry_composed_of_pcClosed_"
        "callxRegInSlice: the bounded "
        "callx-target hypothesis and the composed "
        "serialized-entry statement from entry, "
        "static closure and the register check "
        "at each callx step below the trace fuel "
        "(semantics model)",
        "hcallx_of_callxRegInSlice_sites / "
        "serEntry_composed_of_pcClosed_"
        "callxRegInSlice_sites: the same with the "
        "register check assumed only at listed "
        "sites plus no callx step outside the "
        "list reached; with the visited list "
        "below, what remains assumed for another "
        "input is static closure, the check at "
        "the 10 visited sites on that input, and "
        "that the 27 unvisited sites are not "
        "reached (semantics model)",
        "callxEdgesInSlice_iff / "
        "callxRegInSlice_canonical / "
        "callxEdgesInSlice_canonical_reg / "
        "callxSites_visited_add_unvisited: the "
        "observed-edge check passes iff every "
        "listed target lies in the slice, the "
        "canonical image value of an in-slice "
        "target passes the register check inside "
        "the image, and the callx sites split "
        "into listed plus unlisted (fast model)",
        f"kernel decide: callxSites of the paged "
        f"pinned Memo text equals the "
        f"{callx['site_count']}-site list with "
        f"registers, its filter by the visited "
        f"list {callx['visited_sites']} is the "
        f"{len(callx['visited_sites'])} visited "
        f"sites and the complementary filter is "
        f"the {len(callx['unvisited_sites'])} "
        f"unvisited sites "
        f"{callx['unvisited_sites']}; "
        f"callxEdgesInSlice over the "
        f"{len(callx['observed_edges'])} distinct "
        f"observed callx edges "
        f"{callx['observed_edges']} passes at "
        f"base 0 and at base 1, so every observed "
        f"target lies in [1, "
        f"{callx['slot_count']}), no target is "
        f"pc 0 and the pre-text corner does not "
        f"arise on those steps, hence by "
        f"step_callx_pc_mem_slice_iff the "
        f"register check held at every callx step "
        f"the {c['total_cases']} decided "
        f"executions took, for the whole-text "
        f"slice; the canonical image value of "
        f"every observed target passes the "
        f"register check (edge list Python-"
        f"extracted from the decided traces, "
        f"site list, filters, edge checks and "
        f"canonical check kernel-decided) "
        f"(this text, these executions)",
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
        "the three new malformed-serialization "
        "cases moving no census count; every "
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
    cases = reg_cases(elf)
    data = census_data(elf, cases)
    diffs = differentials(elf, data)
    bounds = gd.pc_bounds(cases, whole)
    closure = gd.static_closure(elf)
    guard = gd.guard_facts(elf)
    callx = callx_facts(elf, cases)
    kernel = ss.kernel_check(elf, whole, cases)
    overlay = sm.overlay_kernel_check(cases)
    census_kernel = sc.census_kernel_check(
        elf, data, generator="sbpf_callx_reg.py")
    reg_kernel = reg_kernel_check(elf, whole, callx)
    kernel = {**kernel, "overlay": overlay,
              "census": census_kernel,
              "callx_reg": reg_kernel,
              "ok": bool(kernel.get("ok"))
              and bool(overlay.get("ok"))
              and bool(census_kernel.get("ok"))
              and bool(reg_kernel.get("ok"))}
    axioms = sbpf_slice.axiom_audit(
        HERE / "Sbpf.lean", "MeridianSbpf",
        AXIOM_THEOREMS)
    escapes = proofseat.audit_lean([HERE / "Sbpf.lean"])
    cond = data["conditional_jump_outcomes"]
    agree_pattern = [case["agree"] for case in cases] \
        == AGREE_PATTERN
    proved = _proved(cases, data, kernel, bounds,
                     callx) if (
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
        "kind": "memo-callx-reg",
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
        "callx": callx,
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
                       "register-condition bound "
                       "(decidable check exact, "
                       "successor membership iff "
                       "the check or the pre-text "
                       "corner, bounded and "
                       "composed statements from "
                       "the check at reached sites "
                       "or listed sites plus no "
                       "outside callx, observed-"
                       "edge check and canonical "
                       "register check), plus "
                       "kernel-decided facts: the "
                       "callxSites list and its "
                       "visited (10) and unvisited "
                       "(27) filters, the observed-"
                       "edge checks over the 17 "
                       "distinct observed callx "
                       "edges (targets in [1, "
                       "7233), so the register "
                       "check held at every callx "
                       "step of the one hundred "
                       "twenty-five decided "
                       "executions), the canonical "
                       "register check, the "
                       "siteCensus count list over "
                       "the packed whole text, "
                       "visited bitmap and "
                       "jump-edge list of those "
                       "executions, the bitmap "
                       "equality, and three further "
                       "complete executions; the "
                       "static-closure computation, "
                       "guard facts and observed "
                       "edges over the decoded Memo "
                       "slots and decided traces "
                       "are Python-derived and "
                       "re-derived in tests, not "
                       "kernel-decided; visited is "
                       "not reachable in general, "
                       "unvisited does not mean "
                       "unreachable, and "
                       "equivalence for all "
                       "inputs is not proved",
        "exercised": [
            "callx sites of the pinned text: "
            f"{callx['site_count']} sites, "
            f"{len(callx['visited_sites'])} visited "
            f"{callx['visited_sites']}, "
            f"{len(callx['unvisited_sites'])} "
            f"unvisited {callx['unvisited_sites']}, "
            f"{len(callx['observed_edges'])} "
            f"distinct observed edges "
            f"{callx['observed_edges']}, targets "
            f"{callx['observed_targets']}, new-case "
            f"edges {callx['new_case_edges']} "
            "(Python-derived, re-derived in tests; "
            "site list, filters, edge checks and "
            "canonical register check "
            "kernel-decided)",
            "guard facts of the pinned text: "
            f"{guard['fail_count']} failing sites, "
            f"{guard['ok_count']} passing of "
            f"{guard['slot_count']} slots, "
            "entrypoint guard slot "
            f"{guard['entry_guard_pc']} opcode "
            f"{guard['entry_guard_opcode']} "
            f"guard-ok {guard['entry_guard_ok']} "
            "(Python-derived, re-derived in tests; "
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
            "not kernel-decided)",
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
            + "; callx mutants (first site register "
            "bumped, first observed target bumped "
            "to the slot count) are rejected: "
            + ", ".join(
                f"{m['name']} rejected={m['rejected']}"
                for m in reg_kernel.get(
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
        "# Memo callx register condition bounded "
        "exactly over the kernel-decided "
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
        f"{c['unvisited_count']} unvisited, unchanged "
        f"from {before['visited_count']} over "
        f"{before['total_cases']} executions (the "
        "three new malformed-serialization "
        "executions visit no new site and move no "
        "census count). "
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
    callx = receipt["callx"]
    lines.append(
        f"- callx: {callx['site_count']} sites, "
        f"{len(callx['visited_sites'])} visited "
        f"{callx['visited_sites']}, "
        f"{len(callx['unvisited_sites'])} "
        f"unvisited {callx['unvisited_sites']}, "
        f"{len(callx['observed_edges'])} distinct "
        f"observed edges {callx['observed_edges']}, "
        f"targets {callx['observed_targets']} "
        "(site list, visited/unvisited filters, "
        "edge checks and canonical register check "
        "kernel-decided; register check held at "
        "every callx step of the decided "
        "executions, not generalized).")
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
        description="Build the Memo callx-register "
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
