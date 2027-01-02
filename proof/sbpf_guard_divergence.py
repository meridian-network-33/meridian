"""Guard-decode failing sites characterized
exactly as a first decode divergence, composed
into a dichotomy with the serialized-entry
statement, three further Memo executions
kernel decided, census re-decided over 128
executions.

Iteration 49 characterized when the guard
decode equality holds (the opcode condition,
guardDecodeOk, 204 failing Memo sites, all
lddw with a nonzero following immediate) and
iteration 50 bounded the callx register
condition; neither said what happens at a
failing guard site when a trace reaches it.
proof/Sbpf.lean now does. At a failing guard
slot the slice decodes an lddw with the
truncated immediate (empty successor, high
half lost) and the whole program and the fast
layer decode the full immediate, exactly
(decodeSlot_lddw / decodeSlot_lddw_empty /
guardDecodeOk_eq_false_iff /
fpSlice_guard_insnAt /
fpSlice_guard_failing_decode); the two
successor states differ in exactly the
destination register, both landing at guard
pc + 2, every other register and the stack,
memory, regions, logs and return data
identical (step_fpSlice_guard_failing).
Under the in-text bound a trace reaching a
failing guard pc agrees with the slice at
every earlier traced pc and first diverges
at that pc: trajectory agreement holds up to
the first hitting fuel and fails one step
later, traces agree up to and including the
guard pc, logs agree up to that fuel
(traceFuel_first_mem /
fpSlice_first_divergence_of_guard_failing).
Composed with iteration 47's statement this
is a dichotomy (serEntry_guard_dichotomy):
either the guard opcode condition holds
whenever the guard pc is traced and in the
text and the composed outcome / trace / log
correspondence holds, or the guard slot is a
failing lddw the trace reaches and the first
decode divergence is exactly that truncation.
The right branch does not claim the final
outcomes, traces or logs must differ: the
truncated value may be overwritten or unused
and the executions may reconverge; the claim
is where and how the decodes first differ.
guardFailTruncations packages every failing
site with its destination, low and high
halves (mem_guardFailTruncations_iff),
kernel-decided below for the pinned text
(204 entries).

What remains assumed, plainly: the in-text
bound in its guard-weakened form. The opcode
condition is no longer an assumption to
discharge separately: it is one branch of
the dichotomy, and the other branch is
characterized exactly instead of excluded.
For the pinned Memo ELF static closure still
fails for every proper interval slice
containing the entry pc (iteration 46,
recomputed below), so the bound still rests
on the decided traces, and no theorem here
states which guard pcs a trace reaches on
inputs not run; the entrypoint slice
[282, 794) guard slot 794 has opcode 0x95
(exit), so a slice ending there is in the
left branch whenever the bound holds. This
is the model against itself; it does not
prove the model matches the ELF, the
interpreter or Agave on any input, unvisited
does not mean unreachable: opcode 0xaf at
2985 / 2992, 27 of 37 callx sites and 65 of
67 abort sites stay unvisited under every
swept shape. Whole-program equivalence is
not proved. Agreement with Agave is not
claimed.

Differential search for this leg swept 384
malformed-serialization shapes against the
125-execution visited union, targeting the
27 unvisited callx sites, the 0xaf sites
2985 / 2992 and a new abort site: header pad
byte patterns, duplicate-slot pad patterns,
trailing bytes after the program id (lengths
1 to 1000, zero and 0xff), rent-epoch field
rewrites, signer / writable / executable
flag byte values, first- and second-account
duplicate markers, account-count,
instruction-length, account-data-length and
lamports field rewrites (including 2^63 and
2^64 - 1), realloc-padding patterns, owner /
key program-id variants, single-byte 0xff
mutations across the zero-account buffer and
the one-account header and tail, truncations,
long and invalid memo contents, and up to 32
signers, each interpreter-run; none reached
a new site, an unvisited callx site, the
0xaf sites, or a new abort site. Unvisited
does not mean unreachable. The three cases
decided here are new malformed-serialization
shapes from families no prior decided case
used (header pad bytes, trailing bytes,
rent-epoch field), each halting,
each with no new site:

  signer-header-pad-ff
              one signing account, the four
              header pad bytes after the flag
              bytes rewritten 0 -> 0xff, memo
              "hi": 15,124 steps, halts logging
              the signer and memo, model
              agrees.
  zero-accounts-trailing-bytes-64
              zero accounts, memo "hi", 64
              trailing 0xff bytes appended
              after the program id: 2,036
              steps, halts logging the memo,
              model agrees.
  signer-rent-epoch-max
              one signing account, rent-epoch
              field rewritten 0 -> 2^64 - 1,
              memo "hi": 15,124 steps, halts
              logging the signer and memo, model
              agrees.

Census over 128 executions (125 prior + 3
new): 3,358 of 7,024 instruction starts
visited (47.8%, unchanged -- no new site),
conditional jumps both-successors 165, taken
only 43, fallthrough only 89, unvisited 332
(all unchanged); distinct edges and jump
edges as recorded in the receipt. Census
count list and visited bitmap kernel-decided
again over the new literals, same three
census mutants plus per-case packed/r0
mutants rejected, plus the
guardFailTruncations decide, the entrypoint
guard check passing, a failing
site check failing, and a truncation mutant.
Earlier census receipts are snapshots over
their 65 / 71 / 74 / 77 / 80 / 83 / 86 / 89 /
92 / 95 / 98 / 101 / 104 / 107 / 110 / 113 /
116 / 119 / 122 / 125 executions and are not
retroactively changed: this receipt is named
in their later-receipt exclusions, and this
leg's prior set is every bridge receipt
except its own, each trace tied to its
decided chunks before counting. The union is
Python set arithmetic, re-derived in tests,
not one Lean theorem over 128 traces.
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
import sbpf_callx_reg as cxr  # noqa: E402
import sbpf_guard_decode as gd  # noqa: E402
import sbpf_signed as ss  # noqa: E402
import sbpf_signer_matrix as sm  # noqa: E402
import sbpf_site_census as sc  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402
import validator  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = "memo-guard-divergence-2026-12-29.json"

NEW_THEOREMS = [
    "decodeSlot_lddw",
    "decodeSlot_lddw_empty",
    "guardDecodeOk_eq_false_iff",
    "fpSlice_guard_insnAt",
    "fpSlice_guard_failing_decode",
    "step_fpSlice_guard_failing",
    "traceFuel_first_mem",
    "fpSlice_first_divergence_of_guard_failing",
    "serEntry_guard_dichotomy",
    "mem_guardFailTruncations_iff",
]

AXIOM_THEOREMS = [*cxr.AXIOM_THEOREMS, *NEW_THEOREMS]


# (label, shape, data, account description).
# Shapes are malformed serializations mutated
# from a well-formed base (see _run_shape):
# "headerpadff" / "headerpadseq" rewrite the
# four header pad bytes of a one-signing-account
# serialization, "trailing<N>ff" / "trailing<N>zero"
# append N trailing bytes after the program id
# of a zero-account serialization, "duppadff" /
# "duppad01" rewrite the seven duplicate-slot
# pad bytes, "rentmax" rewrites the rent-epoch
# field, "flagsff" rewrites all three flag
# bytes to 0xff.
CASES = [
    ("signer-header-pad-ff",
     "headerpadff", b"hi",
     "one signing account (key 0x07 * 32); "
     "four header pad bytes rewritten "
     "0 -> 0xff, memo data \"hi\""),
    ("zero-accounts-trailing-bytes-64",
     "trailing64ff", b"hi",
     "zero accounts; 64 trailing 0xff bytes "
     "appended after the program id, memo "
     "data \"hi\""),
    ("signer-rent-epoch-max",
     "rentmax", b"hi",
     "one signing account (key 0x07 * 32); "
     "rent-epoch field rewritten "
     "0 -> 2^64 - 1, memo data \"hi\""),
]

# Interpreter-only ring: neighbouring malformed
# shapes (header pad sequence, shorter and zero
# trailing bytes, duplicate pad 0xff and 0x01,
# all flag bytes 0xff), none reaching
# a new site, an unvisited callx site, 0xaf or
# a new abort site.
DIFFERENTIALS = [
    ("signer-header-pad-seq",
     "headerpadseq", b"hi",
     "one signing account; header pad bytes "
     "rewritten 0 -> 01 02 03 04"),
    ("zero-accounts-trailing-bytes-32",
     "trailing32ff", b"hi",
     "zero accounts; 32 trailing 0xff bytes "
     "after the program id"),
    ("zero-accounts-trailing-zero-64",
     "trailing64zero", b"hi",
     "zero accounts; 64 trailing zero bytes "
     "after the program id"),
    ("duplicate-slot-pad-01",
     "duppad01", b"hi",
     "duplicate of the signing first account; "
     "duplicate-slot pad bytes rewritten "
     "0 -> 0x01"),
    ("duplicate-slot-pad-ff",
     "duppadff", b"hi",
     "duplicate of the signing first account; "
     "duplicate-slot pad bytes rewritten "
     "0 -> 0xff"),
    ("signer-flags-ff",
     "flagsff", b"hi",
     "one signing account; signer, writable "
     "and executable flag bytes rewritten "
     "to 0xff"),
]

AGREE_PATTERN = [True, True, True]

LIMITS = [
    "proved is the Lean failing-site "
    "characterization (decodeSlot_lddw and "
    "decodeSlot_lddw_empty: an lddw slot "
    "decodes with the full immediate "
    "high * 2^32 + low with its real "
    "successor and with the truncated "
    "immediate low with an empty successor, "
    "the high half lost; "
    "guardDecodeOk_eq_false_iff: the guard "
    "check fails iff opcode 0x18 with a "
    "nonzero following-immediate high half; "
    "fpSlice_guard_insnAt: at an in-text guard "
    "pc the whole program and the fast layer "
    "decode the guard slot with its real "
    "successor, the slice with an empty "
    "successor, syscall lookup identical; "
    "fpSlice_guard_failing_decode: at a "
    "failing guard slot those are the full "
    "and truncated lddw immediates, unequal, "
    "so the programs do not agree at that pc "
    "and the divergence is the decode alone; "
    "step_fpSlice_guard_failing: both steps "
    "run to guard pc + 2 differing in exactly "
    "the destination register, full against "
    "truncated, every other register and the "
    "stack, memory, regions, logs and return "
    "data identical; traceFuel_first_mem: a "
    "traced pc has a first hitting fuel below "
    "the trace fuel ending running at that pc "
    "with the pc absent from the earlier "
    "trace; "
    "fpSlice_first_divergence_of_guard_"
    "failing: under the in-text bound a trace "
    "reaching a failing guard pc agrees with "
    "the slice at every earlier traced pc, "
    "trajectory agreement holds up to the "
    "first hitting fuel and fails one step "
    "later, both executions are in the "
    "identical state at the guard pc, traces "
    "agree up to and including the guard pc "
    "and logs agree up to that fuel, and the "
    "decodes and successor states are exactly "
    "the truncation above; "
    "serEntry_guard_dichotomy: composed with "
    "iteration 47, either the guard opcode "
    "condition holds whenever the guard pc is "
    "traced and in the text and the composed "
    "outcome / trace / log correspondence "
    "holds, or the guard slot is a failing "
    "lddw the trace reaches, the buffer "
    "deserializes to the serialized triple, "
    "and the first decode divergence is "
    "exactly that truncation; "
    "mem_guardFailTruncations_iff: the "
    "failing-site truncation list is exact) "
    "plus kernel-decided facts: the "
    "guardFailTruncations list of the pinned "
    "text (204 entries with destination, low "
    "and high halves), the entrypoint guard "
    "slot 794 check passing "
    "and a failing site (86) check failing, "
    "the siteCensus count list over the "
    "packed whole text, visited bitmap and "
    "jump-edge list of the one hundred "
    "twenty-eight decided executions, "
    "sitesBitmap of the visited list equalling "
    "that bitmap, and three further complete "
    "executions; whole-program model-to-ELF "
    "equivalence for the Memo acceptance rule "
    "is not proved -- one hundred twenty-eight "
    "kernel-decided inputs agreeing exactly as "
    "recorded does not prove it for any other "
    "input, and characterizing the failing "
    "guard decode in the model does not prove "
    "the model matches the ELF, the "
    "interpreter or Agave on any input",
    "the right branch of the dichotomy does "
    "not claim the final outcomes, traces or "
    "logs must differ: the truncated value "
    "may be overwritten or unused and the "
    "slice and whole executions may "
    "reconverge after the guard step, and "
    "SerEntryComposed may still hold on a "
    "particular input whose guard slot fails; "
    "the claim is exactly where and how the "
    "decodes first differ (the guard pc, the "
    "lost high half, one destination register "
    "in the successor state). No theorem here "
    "states which guard pcs a trace reaches "
    "on inputs not run, or whether a reached "
    "failing site's truncated value is later "
    "read",
    "what remains assumed is stated exactly: "
    "the in-text bound in its guard-weakened "
    "form (in-text trace pcs in "
    "[base, base + N]). The guard opcode "
    "condition is not assumed in the "
    "dichotomy; it is the left branch, and "
    "the failing case is characterized "
    "instead of excluded. The bound still "
    "quantifies over the trace and is not a "
    "static check: for the pinned Memo ELF "
    "static closure fails for every proper "
    "interval slice containing the entry pc, "
    "computed from the decoded slots in this "
    "receipt (Python-derived, re-derived in "
    "tests, not kernel-decided): the static "
    "successor closure of entry pc 282 is "
    "3,132 pcs spanning 0 to 7232 and reaching "
    "7 callx pcs, so any closed interval "
    "slice containing the entry must span the "
    "whole text, and the 512-slot entrypoint "
    "slice [282, 794) has 37 closure "
    "violations, first the call at 285 to "
    "803. Its guard slot 794 is an exit "
    "(opcode 0x95, guard check passing, "
    "kernel-decided), so a slice ending there "
    "takes the left branch whenever the bound "
    "holds; the three decided traces start at "
    "head pc 282, leave that slice at step 4 "
    "(pc 803), end at last pc 322 with pc_max "
    "7232 and avoid the 7233 guard pc, so for "
    "Memo the proper-slice statement still "
    "rests on the decided traces and this leg "
    "does not discharge the bound for a "
    "proper slice; the whole-text instance is "
    "unconditional in the model (iteration "
    "47). Running at a fuel boundary means "
    "fuel exhausted, not success",
    "the failing sites are exactly where a "
    "slice genuinely decodes differently from "
    "the whole program: for the pinned Memo "
    "text 204 of the 209 lddw sites have a "
    "nonzero following immediate and fail, 5 "
    "lddw sites (4157, 4172, 4178, 6394, 6666) "
    "pass on a zero following immediate, and "
    "every non-lddw slot passes, 7,029 of "
    "7,233 slots in all (truncation list and "
    "its length kernel-decided; the "
    "classification of the 5 zero-immediate "
    "lddw sites is Python-derived from the "
    "decoded slots and re-derived in tests, "
    "the failing list and passing count were "
    "kernel-decided in the guard-decode leg). "
    "A slice ending at a failing site is now "
    "characterized rather than excluded, but "
    "including the following slot is still "
    "the way to make its decode agree",
    "visited means visited by these one "
    "hundred twenty-eight executions and "
    "unvisited does not mean unreachable: no "
    "shape swept this leg (384 "
    "malformed-serialization shapes: header "
    "pad patterns, duplicate-slot pad "
    "patterns, trailing bytes after the "
    "program id, rent-epoch rewrites, flag "
    "byte values, first- and second-account "
    "duplicate markers, account-count, "
    "instruction-length, account-data-length "
    "and lamports field rewrites including "
    "2^63 and 2^64 - 1, realloc-padding "
    "patterns, owner / key program-id "
    "variants, single-byte 0xff mutations of "
    "the zero-account buffer and the "
    "one-account header and tail, truncations, "
    "long and invalid memo contents, and up "
    "to 32 signers, swept against the "
    "125-execution union) reached a new site, "
    "an unvisited callx site among the 27, "
    "the unvisited 0xaf opcode sites 2985 / "
    "2992 or a new abort site, and earlier "
    "legs' sweeps against the 104-, 107-, "
    "110-, 113-, 116-, 119- and "
    "122-execution unions (recorded in the "
    "guard-fault, halted-char, intext, "
    "composed, callx, guard-decode and "
    "callx-reg receipts) found none either; "
    "other account shapes, keys, memo "
    "contents and serializations may reach "
    "further sites, branch outcomes and "
    "syscall sites",
    "only two of the ELF's 67 abort call sites "
    "(1832 panic handler, 1834 allocation "
    "failure) and all five sol_log_ sites are "
    "visited by the one hundred twenty-eight "
    "executions; the remaining abort sites "
    "are unvisited, not proved unreachable, "
    "and no theorem here states that every "
    "reachable abort or log site behaves as "
    "modelled; the three decided cases halt "
    "at the exit pc 322 and reach no abort "
    "site, and no malformed shape swept this "
    "leg reached a new abort site",
    "the visited and edge unions are Python "
    "set arithmetic over the traces in the "
    "checked-in bridge receipts plus the "
    "three new cases, re-derived in tests, "
    "not one Lean theorem over one hundred "
    "twenty-eight traces; each prior trace is "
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
    "hundred nineteen, one hundred twenty-two "
    "and one hundred twenty-five executions "
    "and are not retroactively changed by "
    "this leg (this receipt is named in their "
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
    "125-execution census; the classification "
    "theorems tie an observed edge to trace "
    "adjacency when the edge list is a "
    "trace's traceEdges, but constructing the "
    "union edge list from one hundred "
    "twenty-eight traces is Python-side); the "
    "per-case pc facts (head pc, last pc, "
    "pc_max, guard avoidance, all pcs below "
    "the slot count), the static-closure "
    "computation (entry closure size, span, "
    "callx pcs reached, entrypoint-slice "
    "violations) and the guard-site "
    "classification are Python-derived from "
    "the decided traces and decoded slots and "
    "re-derived in tests, the truncation "
    "list and the two guard checks are "
    "kernel-decided, and the divergence "
    "theorems themselves are proved for every "
    "program, slice, state and pc in the "
    "model and need no decide",
    "branch outcome classes are over the "
    "observed edges of these executions: both "
    "means both successors were observed at "
    "least once across the one hundred "
    "twenty-eight traces, takenOnly / fallOnly "
    "mean only that successor was observed, "
    "noSuccessor would mean a visited jump "
    "site no trace continued from (none "
    "occurs); the movement from the one "
    "hundred twenty-five-execution census "
    "(both 165, taken only 43, fallthrough "
    "only 89, unvisited 332) to one hundred "
    "twenty-eight is none: the three new "
    "malformed-serialization cases move no "
    "census count, Python-derived from the "
    "two unions and re-derived in tests; the "
    "restriction theorems state the direction "
    "such movement can take in general, not "
    "these concrete counts",
    "the three new executions each pin one "
    "shape: the header pad bytes, the "
    "trailing bytes after the program id and "
    "the rent-epoch maximum, each "
    "halting at the exit pc with the "
    "acceptance model agreeing; neighbouring "
    "shapes (header pad sequence, shorter and "
    "zero trailing bytes, duplicate pad 0xff "
    "and 0x01, all flag bytes 0xff) "
    "and the 384 swept malformed shapes are "
    "interpreter-exercised only, and no "
    "theorem here states pad-byte, trailing-"
    "byte or rent-epoch behaviour in general; "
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
    "the bitmap decide, the guard-divergence "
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
    "the pad and rent-epoch fields itself and "
    "appends nothing after the program id), "
    "LiteSVM/Agave "
    "agreement for these shapes is not re-run "
    "here, and how a real transaction's "
    "account metas merge into this "
    "serialization is outside the decided "
    "facts",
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
    if shape.startswith("trailing"):
        rest = shape[len("trailing"):]
        if rest.endswith("ff"):
            count = int(rest[:-2])
            tail = b"\xff" * count
        else:
            count = int(rest[:-4])
            tail = b"\x00" * count
        buf = validator.serialize_input(
            program_key, [], data) + tail
        return ss._run_case(
            loaded, program_key, (), (), data,
            chunked=chunked, accounts=[],
            buf_override=buf)
    if shape.startswith("duppad"):
        accounts = [_acct(7, True), _acct(7, False)]
        buf = bytearray(validator.serialize_input(
            program_key, accounts, data))
        # Duplicate slot: count (8) + first slot
        # (10336) = offset 10344 marker, then its
        # seven pad bytes.
        fill = 0xff if shape == "duppadff" else 0x01
        buf[10345:10352] = bytes([fill]) * 7
        return ss._run_case(
            loaded, program_key, (), (True, True),
            data, chunked=chunked,
            accounts=accounts,
            buf_override=bytes(buf))
    accounts = [_acct(7, True)]
    buf = bytearray(validator.serialize_input(
        program_key, accounts, data))
    if shape == "headerpadff":
        # Header pad bytes follow the flag bytes:
        # marker (8), signer / writable /
        # executable (9-11), pad (12-15).
        buf[12:16] = b"\xff" * 4
    elif shape == "headerpadseq":
        buf[12:16] = b"\x01\x02\x03\x04"
    elif shape == "rentmax":
        # Rent-epoch field: last eight bytes of
        # the 10336-byte account slot starting
        # at offset 8.
        buf[10336:10344] = struct.pack(
            "<Q", 2 ** 64 - 1)
    elif shape == "flagsff":
        buf[9:12] = b"\xff" * 3
    else:
        raise ValueError(f"unknown shape {shape!r}")
    return ss._run_case(
        loaded, program_key, (), (True,), data,
        chunked=chunked, accounts=accounts,
        buf_override=bytes(buf))


def divergence_cases(elf):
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


def truncation_facts(elf):
    """Concrete failing-site truncation data for
    the pinned text: every lddw site whose
    following immediate is nonzero, with its
    destination register, low half, high half
    and full immediate, plus the entrypoint
    guard slot. Python-derived from the pinned
    fixture, re-derived in tests; the entry
    list and the two guard checks are
    kernel-decided in
    divergence_kernel_check."""
    loaded = _sbpf.load_program(elf)
    text = loaded["text"]
    slots = [text[i * 8:i * 8 + 8]
             for i in range(len(text) // 8)]

    def imm(slot):
        return struct.unpack("<i", slot[4:8])[0] \
            & 0xFFFFFFFF

    entries = []
    for pc, slot in enumerate(slots):
        if slot[0] != 0x18 or pc + 1 >= len(slots):
            continue
        high = imm(slots[pc + 1])
        if high == 0:
            continue
        low = imm(slot)
        entries.append({
            "pc": pc,
            "dst": slot[1] % 16,
            "low": low,
            "high": high,
            "full": high * 2 ** 32 + low,
        })
    return {
        "slot_count": len(slots),
        "entries": entries,
        "entry_count": len(entries),
        "first_entry": entries[0] if entries else None,
        "entry_guard_pc": 794,
        "entry_guard_opcode": slots[794][0],
        "entry_guard_ok": all(
            e["pc"] != 794 for e in entries),
    }


def render_truncation_fragment(elf, whole, trunc):
    """Lean fragment deciding
    guardFailTruncations of the paged pinned
    text against the Python-derived entry list,
    the entrypoint guard check
    passing, the first failing site's check
    failing, and a truncation mutant that must
    not decide. Generated; tests re-render from
    the pinned fixture."""
    loaded = whole["_loaded"]
    entries = [(e["pc"], e["dst"], e["low"],
                e["high"])
               for e in trunc["entries"]]
    mutant = list(entries)
    pc0, dst0, low0, high0 = mutant[0]
    mutant[0] = (pc0, dst0, low0, high0 + 1)
    lines = [
        "-- Generated by "
        "proof/sbpf_guard_divergence.py",
        "-- from the pinned Memo ELF; do not edit",
        "-- by hand.",
        "import Sbpf",
        "",
        "namespace MeridianSbpf",
        "",
    ]
    lines += ss._page_list_literal("divTextPages",
                                   loaded["text"])
    lines += ["", "def divSyscalls : "
              "List (Nat \u00d7 Syscall) := ["]
    for pc, name in whole["syscalls"].items():
        lines.append(
            f"  ({pc}, {sbpf_slice.lean_syscall(name)}),")
    lines += [
        "]",
        "",
        "def divFProg : FProg where",
        "  textPages := divTextPages",
        f"  slotsPerPage := {ss.PAGE_SIZE // 8}",
        f"  slotCount := {whole['slots']}",
        "  syscalls := divSyscalls",
        f"  textOffset := {whole['text_offset']}",
        f"  imageLen := {whole['image_len']}",
        f"  textLen := {whole['text_len']}",
        "",
        "-- The exact failing-site truncation list",
        "-- of the pinned text",
        "-- (mem_guardFailTruncations_iff).",
        "set_option maxRecDepth 100000 in",
        f"example : guardFailTruncations divFProg"
        f" = {entries}",
        "    := by decide +kernel",
        "",
        "-- The entrypoint guard slot 794 passes",
        "-- the guard check outright.",
        "example : guardDecodeOk divFProg 794"
        " = true",
        "    := by decide +kernel",
        "",
        "-- The first failing site fails it",
        "-- (guardDecodeOk_eq_false_iff).",
        f"example : guardDecodeOk divFProg {pc0}"
        " = false",
        "    := by decide +kernel",
        "",
        "-- Truncation mutant: first entry's high",
        "-- half bumped; must not decide.",
        "set_option maxRecDepth 100000 in",
        f"example : guardFailTruncations divFProg"
        f" \u2260 {mutant}",
        "    := by decide +kernel",
        "",
        "end MeridianSbpf",
        "",
    ]
    return "\n".join(lines)


def divergence_kernel_check(elf, whole, trunc):
    """Kernel-decide the guard-divergence
    fragment in its own Lean process against
    the content-hash olean cache (same pattern
    as ss.kernel_check; no incremental chunk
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
        path = tmp / "guard-divergence-sites.lean"
        path.write_text(
            render_truncation_fragment(
                elf, whole, trunc))
        run = subprocess.run(
            [lean, str(path)], capture_output=True,
            text=True, timeout=900,
            env={**os.environ,
                 "LEAN_PATH": str(olean_dir)},
            cwd=tmp)
    return {
        "checked": True,
        "ok": run.returncode == 0,
        "entries": trunc["entry_count"],
        "mutants": [{
            "name": "guard-truncation-mutant",
            "rejected": run.returncode == 0,
        }],
        "seconds": round(time.time() - started, 1),
        "olean_cache": cache,
        "output_tail": (run.stdout + run.stderr)[-500:],
    }


def _proved(cases, data, kernel, bounds, trunc):
    c = data
    cond = c["conditional_jump_outcomes"]
    ja = c["ja_outcomes"]
    call = c["call_rows"]
    before = c["prior_census"]
    bcond = before["conditional_jump_outcomes"]
    proved = [
        "decodeSlot_lddw / decodeSlot_lddw_empty: "
        "an lddw slot decodes with the full "
        "immediate high * 2^32 + low with its "
        "real successor and with the truncated "
        "immediate low with an empty successor, "
        "the high half lost; "
        "guardDecodeOk_eq_false_iff: the guard "
        "check fails iff opcode 0x18 with a "
        "nonzero following-immediate high half "
        "(semantics model)",
        "fpSlice_guard_insnAt / "
        "fpSlice_guard_failing_decode: at an "
        "in-text guard pc the whole program and "
        "the fast layer decode the guard slot "
        "with its real successor and the slice "
        "with an empty successor, syscall lookup "
        "identical; at a failing guard slot those "
        "are the full and truncated lddw "
        "immediates, unequal, so the programs do "
        "not agree at that pc and the divergence "
        "is the decode alone (semantics and fast "
        "models)",
        "step_fpSlice_guard_failing: the step at "
        "a failing guard slot runs in both "
        "programs to guard pc + 2, writing the "
        "full immediate into the destination "
        "register in the whole program and the "
        "truncated immediate in the slice, every "
        "other register and the stack, memory, "
        "regions, logs and return data identical; "
        "the successor states differ in exactly "
        "that one register, and what later steps "
        "do with the two values is not claimed "
        "(semantics model)",
        "traceFuel_first_mem / "
        "fpSlice_first_divergence_of_guard_"
        "failing: a traced pc has a first hitting "
        "fuel below the trace fuel ending running "
        "at that pc with the pc absent from the "
        "earlier trace; under the in-text bound a "
        "trace reaching a failing guard pc agrees "
        "with the slice at every earlier traced "
        "pc, trajectory agreement holds up to the "
        "first hitting fuel and fails one step "
        "later, both executions are in the "
        "identical state at the guard pc, traces "
        "agree up to and including the guard pc, "
        "logs agree up to that fuel, and the "
        "decodes and successor states are exactly "
        "the truncation (semantics model)",
        "serEntry_guard_dichotomy: composed with "
        "iteration 47's serialized-entry "
        "statement under the in-text bound, "
        "either the guard opcode condition holds "
        "whenever the guard pc is traced and in "
        "the text and the composed outcome / "
        "trace / log correspondence "
        "(SerEntryComposed) holds, or the guard "
        "slot is a failing lddw the trace reaches "
        "in the text, the buffer deserializes to "
        "the serialized triple, and the first "
        "decode divergence is exactly that "
        "truncation; the right branch does not "
        "claim the final outcomes, traces or "
        "logs must differ (semantics model)",
        "mem_guardFailTruncations_iff: the "
        "failing-site truncation list is exact, "
        "an entry listed iff the pc is a failing "
        "lddw site in the text with the "
        "destination, low and high halves the "
        "slot's own (fast model)",
        f"kernel decide: guardFailTruncations of "
        f"the paged pinned Memo text equals the "
        f"{trunc['entry_count']}-entry list of "
        f"(pc, dst, low, high) truncation data, "
        f"the entrypoint guard slot "
        f"{trunc['entry_guard_pc']} guard check "
        f"passes and the first failing site "
        f"{trunc['first_entry']['pc']} guard "
        f"check fails, so every listed site is a "
        f"failing lddw whose slice decode "
        f"truncates exactly as listed "
        f"(mem_guardFailTruncations_iff) "
        f"(this text)",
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
    cases = divergence_cases(elf)
    data = census_data(elf, cases)
    diffs = differentials(elf, data)
    bounds = gd.pc_bounds(cases, whole)
    closure = gd.static_closure(elf)
    guard = gd.guard_facts(elf)
    trunc = truncation_facts(elf)
    kernel = ss.kernel_check(elf, whole, cases)
    overlay = sm.overlay_kernel_check(cases)
    census_kernel = sc.census_kernel_check(
        elf, data, generator="sbpf_guard_divergence.py")
    div_kernel = divergence_kernel_check(
        elf, whole, trunc)
    kernel = {**kernel, "overlay": overlay,
              "census": census_kernel,
              "guard_divergence": div_kernel,
              "ok": bool(kernel.get("ok"))
              and bool(overlay.get("ok"))
              and bool(census_kernel.get("ok"))
              and bool(div_kernel.get("ok"))}
    axioms = sbpf_slice.axiom_audit(
        HERE / "Sbpf.lean", "MeridianSbpf",
        AXIOM_THEOREMS)
    escapes = proofseat.audit_lean([HERE / "Sbpf.lean"])
    cond = data["conditional_jump_outcomes"]
    agree_pattern = [case["agree"] for case in cases] \
        == AGREE_PATTERN
    proved = _proved(cases, data, kernel, bounds,
                     trunc) if (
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
        "kind": "memo-guard-divergence",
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
        "truncation": trunc,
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
                       "failing-site characterization "
                       "(full against truncated lddw "
                       "decode in both layers, guard "
                       "check failing exactly at "
                       "failing lddw sites, successor "
                       "states differing in exactly "
                       "the destination register, "
                       "first hitting fuel, agreement "
                       "at every earlier traced pc "
                       "and first divergence at the "
                       "guard pc), the dichotomy "
                       "composed with iteration 47 "
                       "(opcode condition and "
                       "composed correspondence, or "
                       "failing lddw reached and "
                       "first divergence exactly the "
                       "truncation, with no claim "
                       "that final outcomes, traces "
                       "or logs must differ), and the "
                       "exact truncation list, plus "
                       "kernel-decided facts: the "
                       "guardFailTruncations list "
                       "(204 entries), the "
                       "entrypoint guard check "
                       "passing and a failing site "
                       "check failing, the siteCensus "
                       "count list over the packed "
                       "whole text, visited bitmap "
                       "and jump-edge list of the one "
                       "hundred twenty-eight decided "
                       "executions, the bitmap "
                       "equality, and three further "
                       "complete executions; the "
                       "static-closure computation "
                       "and guard-site classification "
                       "over the decoded Memo slots "
                       "and decided traces are "
                       "Python-derived and re-derived "
                       "in tests, not kernel-decided; "
                       "visited is not reachable in "
                       "general, unvisited does not "
                       "mean unreachable, and "
                       "equivalence for all inputs "
                       "is not proved",
        "exercised": [
            "failing-site truncation data of the "
            f"pinned text: {trunc['entry_count']} "
            "entries (pc, dst, low, high), first "
            f"{trunc['first_entry']}, entrypoint "
            f"guard slot {trunc['entry_guard_pc']} "
            f"opcode {trunc['entry_guard_opcode']} "
            f"guard-ok {trunc['entry_guard_ok']} "
            "(Python-derived, re-derived in tests; "
            "entry list and guard checks "
            "kernel-decided)",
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
            + "; guard-divergence mutant (first "
            "truncation entry's high half bumped) "
            "is rejected: "
            + ", ".join(
                f"{m['name']} rejected={m['rejected']}"
                for m in div_kernel.get(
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
        "# Memo guard-decode failing sites as a "
        "first decode divergence over the "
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
    trunc = receipt["truncation"]
    lines.append(
        f"- guard divergence: "
        f"{trunc['entry_count']} failing sites "
        f"with truncation data, first "
        f"{trunc['first_entry']}, entrypoint "
        f"guard slot {trunc['entry_guard_pc']} "
        f"opcode {trunc['entry_guard_opcode']} "
        f"guard-ok {trunc['entry_guard_ok']} "
        "(entry list and guard checks "
        "kernel-decided; a slice ending at a "
        "failing site first diverges by exactly "
        "the lost high half, with no claim that "
        "final outcomes must differ).")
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
        description="Build the Memo guard-divergence "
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
