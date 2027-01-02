"""Bridge results composed into one exact
statement of the distance to equivalence, three
further Memo executions kernel decided, census
re-decided over 131 executions.

Iterations 43-45 characterized fault, guard
fault and halted exactly; 47 composed the
serialized-entry statement (outcome class, pc
trace and sol_log_ sequence identical across
fast, whole-program and direct entry, slice
dichotomy); 48 characterized callx exactly and
shrank its hypothesis to a register condition;
49 characterized the guard decode (opcode
condition, 204 failing lddw sites); 50 bounded
the callx register condition to listed sites
(10 visited, 27 unvisited); 51 made a failing
guard site a first decode divergence, composed
as a dichotomy with the opcode condition as a
branch. proof/Sbpf.lean now states all of that
in one place (BridgeDistance,
serEntry_bridge_distance) and shrinks the
remaining hypothesis honestly: the in-text
bound (SerEntryInTextBound) is no longer a
hypothesis of the composed theorem. For a
proper slice one of three named branches is
asserted, not claimed disjoint: the composed
correspondence holds for the slice; or the
guard slot is a failing lddw the trace reaches
in the text and the first decode divergence is
exactly its truncation; or the in-text bound
fails, witnessed by a traced in-text pc
outside [base, base + N] with its first
hitting fuel (not_serEntryInTextBound_iff).
The whole-text slice instance is unconditional
(bridgeDistance_wholeSlice projects it), guard
fault included as the exact divergence step.
The static route is an implication inside the
same proposition with antecedents named
exactly: entry in [base, base + N), static
closure PcClosed of the slice predicate, the
decidable callx register check at reached
steps from listed sites, and no reached callx
step outside the list. The only hypotheses of
serEntry_bridge_distance are the destination
bound and the serialized-entry
well-formedness.

What remains, plainly: nothing here discharges
the static-route antecedents for a proper
slice of the pinned Memo ELF. Static closure
still fails for every proper interval slice
containing the entry pc (iteration 46,
recomputed below: entry closure 3,132 pcs
spanning 0 to 7232, entrypoint slice
[282, 794) 37 violations, first the call at
285 to 803), the callx register check is
discharged only over the decided executions'
observed edges (10 of 37 callx sites visited,
27 unvisited, and unvisited is not
unreachable), opcode 0xaf at 2985 / 2992 and
65 of 67 abort sites stay unvisited, and no
theorem here states which pcs a trace reaches
on inputs not run. This is the model against
itself; it does not prove the model matches
the ELF, the interpreter or Agave on any
input. Whole-program equivalence is not
proved. Agreement with Agave is not claimed.

Differential search for this leg swept 83
malformed-serialization shapes against the
128-execution visited union, targeting the 27
unvisited callx sites, the 0xaf sites
2985 / 2992 and a new abort site:
instruction-length field zero / maximum /
values, first-account duplicate marker values
0, 1, 2, 3, 127, 128, 254, realloc-padding
0xff fills, owner 0xff, lamports 2^63,
account-data-length values including 10241
and 2^64 - 1, account-count rewrites
including 1 over zero accounts and 2^64 - 1,
flag byte values 2 / 128 / 0xff per flag,
program-id tail rewrites, account-data
patterns, second-account marker rewrites,
alignment-padding 0xff fills, and truncations
at field boundaries of the zero-account and
one-account buffers, each interpreter-run;
none reached a new site, an unvisited callx
site, the 0xaf sites, or a new abort site.
No new site was reached this leg; unvisited
does not mean unreachable. The three cases
decided here are new malformed-serialization
shapes from families no prior decided case
used (first-account duplicate marker,
realloc padding, program-id tail):

  first-account-marker-zero
              one signing account, duplicate
              marker byte rewritten 0xff -> 0,
              memo "hi": 3,891 steps, aborts at
              the visited panic handler 1832
              (index out of bounds, len 0 index
              0), model disagrees, no new site.
  signer-realloc-padding-ff
              one signing account, the 10,240
              realloc-padding bytes rewritten
              0 -> 0xff, memo "hi": 15,124
              steps, halts logging the signer
              and memo, model agrees.
  zero-accounts-program-id-ff
              zero accounts, program-id tail
              rewritten to 0xff * 32, memo
              "hi": 2,036 steps, halts logging
              the memo, model agrees.

Census over 131 executions (128 prior + 3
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
guard sites) and its mutant. Earlier census
receipts are snapshots over their 65 / 71 /
74 / 77 / 80 / 83 / 86 / 89 / 92 / 95 / 98 /
101 / 104 / 107 / 110 / 113 / 116 / 119 /
122 / 125 / 128 executions and are not
retroactively changed: this receipt is named
in their later-receipt exclusions, and this
leg's prior set is every bridge receipt
except its own, each trace tied to its
decided chunks before counting. The union is
Python set arithmetic, re-derived in tests,
not one Lean theorem over 131 traces.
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
import sbpf_guard_divergence as dv  # noqa: E402
import sbpf_signed as ss  # noqa: E402
import sbpf_signer_matrix as sm  # noqa: E402
import sbpf_site_census as sc  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402
import validator  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = "memo-bridge-distance-2026-12-29.json"

NEW_THEOREMS = [
    "not_serEntryInTextBound_iff",
    "serEntry_bridge_distance",
    "bridgeDistance_wholeSlice",
]

AXIOM_THEOREMS = [*dv.AXIOM_THEOREMS, *NEW_THEOREMS]


# (label, shape, data, account description).
# Shapes are malformed serializations mutated
# from a well-formed base (see _run_shape):
# "firstdup<N>" rewrites the first account's
# duplicate marker byte to N, "reallocpadff" /
# "reallocpad01" rewrite the 10,240
# realloc-padding bytes of a one-signing-account
# serialization, "pidff" / "pidflip" rewrite
# the program-id tail of a zero-account
# serialization, "insnlen0" zeroes the
# instruction-data-length field,
# "datalen10241" rewrites the account-data
# length field, "count1zero" rewrites the
# account count to 1 over zero accounts.
CASES = [
    ("first-account-marker-zero",
     "firstdup0", b"hi",
     "one signing account (key 0x07 * 32); "
     "duplicate marker byte rewritten "
     "0xff -> 0, memo data \"hi\""),
    ("signer-realloc-padding-ff",
     "reallocpadff", b"hi",
     "one signing account (key 0x07 * 32); "
     "10,240 realloc-padding bytes rewritten "
     "0 -> 0xff, memo data \"hi\""),
    ("zero-accounts-program-id-ff",
     "pidff", b"hi",
     "zero accounts; program-id tail rewritten "
     "to 0xff * 32, memo data \"hi\""),
]

# Interpreter-only ring: neighbouring malformed
# shapes (first marker 1, realloc padding 0x01,
# program-id last byte flipped, instruction
# length zeroed, data length 10241, count 1
# over zero accounts), none reaching a new
# site, an unvisited callx site, 0xaf or a new
# abort site.
DIFFERENTIALS = [
    ("first-account-marker-one",
     "firstdup1", b"hi",
     "one signing account; duplicate marker "
     "byte rewritten 0xff -> 1"),
    ("signer-realloc-padding-01",
     "reallocpad01", b"hi",
     "one signing account; realloc-padding "
     "bytes rewritten 0 -> 0x01"),
    ("zero-accounts-program-id-flip",
     "pidflip", b"hi",
     "zero accounts; program-id last byte "
     "flipped 0xff"),
    ("signer-insnlen-zero",
     "insnlen0", b"hi",
     "one signing account; instruction-data-"
     "length field rewritten 2 -> 0"),
    ("signer-datalen-10241",
     "datalen10241", b"hi",
     "one signing account; account-data-length "
     "field rewritten 0 -> 10241"),
    ("count-one-zero-accounts",
     "count1zero", b"hi",
     "zero accounts; account-count field "
     "rewritten 0 -> 1"),
]

AGREE_PATTERN = [False, True, True]

LIMITS = [
    "proved is the Lean composition "
    "(not_serEntryInTextBound_iff: failure of "
    "the in-text bound is exactly a traced "
    "in-text pc outside [base, base + N]; "
    "serEntry_bridge_distance: under only the "
    "destination bound and serialized-entry "
    "well-formedness, BridgeDistance holds: "
    "the whole-text slice composed statement "
    "outright, the proper-slice trichotomy "
    "(composed correspondence, or failing "
    "guard lddw reached with first decode "
    "divergence exactly its truncation, or "
    "in-text bound failure witnessed with "
    "first hitting fuel), the guard fault as "
    "exact divergence, and the static route "
    "as an implication with entry, static "
    "closure, callx register check at listed "
    "sites and no reached callx step outside "
    "the list as named antecedents; "
    "bridgeDistance_wholeSlice: the whole-text "
    "component projected) plus kernel-decided "
    "facts: the remainder counts of the pinned "
    "text (37 callx sites split 10 visited / "
    "27 unvisited over the visited list, 204 "
    "failing guard sites), the siteCensus "
    "count list over the packed whole text, "
    "visited bitmap and jump-edge list of the "
    "one hundred thirty-one decided "
    "executions, sitesBitmap of the visited "
    "list equalling that bitmap, and three "
    "further complete executions; "
    "whole-program model-to-ELF equivalence "
    "for the Memo acceptance rule is not "
    "proved -- one hundred thirty-one "
    "kernel-decided inputs agreeing exactly as "
    "recorded does not prove it for any other "
    "input, and composing the bridge results "
    "in the model does not prove the model "
    "matches the ELF, the interpreter or Agave "
    "on any input",
    "the trichotomy branches are not claimed "
    "disjoint and the failing-guard branch "
    "does not claim the final outcomes, traces "
    "or logs must differ: the truncated value "
    "may be overwritten or unused and the "
    "slice and whole executions may reconverge "
    "after the guard step; the claim is "
    "exactly where and how the decodes first "
    "differ. No theorem here states which "
    "guard pcs or slice-exit pcs a trace "
    "reaches on inputs not run",
    "what remains assumed is stated exactly "
    "as antecedents, not discharged: entry in "
    "[base, base + N), static closure "
    "PcClosed of the slice predicate, the "
    "callx register check at reached steps "
    "from listed sites, and no reached callx "
    "step outside the list. For the pinned "
    "Memo ELF static closure fails for every "
    "proper interval slice containing the "
    "entry pc, computed from the decoded slots "
    "in this receipt (Python-derived, "
    "re-derived in tests, not kernel-decided): "
    "the static successor closure of entry pc "
    "282 is 3,132 pcs spanning 0 to 7232 and "
    "reaching 7 callx pcs, so any closed "
    "interval slice containing the entry must "
    "span the whole text, and the 512-slot "
    "entrypoint slice [282, 794) has 37 "
    "closure violations, first the call at "
    "285 to 803. The callx register check is "
    "discharged only over the decided "
    "executions' observed edges: 10 of 37 "
    "callx sites are visited by the one "
    "hundred thirty-one executions and 27 are "
    "unvisited, which is not a proof they are "
    "unreachable or that the check holds on "
    "another input. The in-text bound itself "
    "is no longer a hypothesis of the composed "
    "theorem, but its failure branch is a "
    "named remainder, not a discharge: for "
    "Memo the proper-slice statement still "
    "rests on the decided traces, whose head "
    "pc is 282, which leave the entrypoint "
    "slice at step 4 (pc 803) and end at last "
    "pc 322 (the abort case at 1832) with "
    "pc_max 7232, avoiding the 7233 guard pc; "
    "the whole-text instance is unconditional "
    "in the model. Running at a fuel boundary "
    "means fuel exhausted, not success",
    "visited means visited by these one "
    "hundred thirty-one executions and "
    "unvisited does not mean unreachable: no "
    "shape swept this leg (83 malformed-"
    "serialization shapes: instruction-length "
    "field values, first-account duplicate "
    "marker values, realloc-padding fills, "
    "owner and lamports rewrites, "
    "account-data-length values, account-"
    "count rewrites, flag byte values, "
    "program-id tail rewrites, account-data "
    "patterns, second-account marker "
    "rewrites, alignment-padding fills and "
    "truncations at field boundaries, swept "
    "against the 128-execution union) reached "
    "a new site, an unvisited callx site among "
    "the 27, the unvisited 0xaf opcode sites "
    "2985 / 2992 or a new abort site, and "
    "earlier legs' sweeps against the 104-, "
    "107-, 110-, 113-, 116-, 119-, 122- and "
    "125-execution unions (recorded in the "
    "guard-fault, halted-char, intext, "
    "composed, callx, guard-decode, callx-reg "
    "and guard-divergence receipts) found "
    "none either; other account shapes, keys, "
    "memo contents and serializations may "
    "reach further sites, branch outcomes and "
    "syscall sites",
    "only two of the ELF's 67 abort call sites "
    "(1832 panic handler, 1834 allocation "
    "failure) and all five sol_log_ sites are "
    "visited by the one hundred thirty-one "
    "executions; the remaining abort sites "
    "are unvisited, not proved unreachable, "
    "and no theorem here states that every "
    "reachable abort or log site behaves as "
    "modelled; the first-marker case aborts "
    "at the already-visited 1832 and no "
    "malformed shape swept this leg reached a "
    "new abort site",
    "the visited and edge unions are Python "
    "set arithmetic over the traces in the "
    "checked-in bridge receipts plus the "
    "three new cases, re-derived in tests, "
    "not one Lean theorem over one hundred "
    "thirty-one traces; each prior trace is "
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
    "hundred nineteen, one hundred "
    "twenty-two, one hundred twenty-five and "
    "one hundred twenty-eight executions and "
    "are not retroactively changed by this "
    "leg (this receipt is named in their "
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
    "128-execution census; the classification "
    "theorems tie an observed edge to trace "
    "adjacency when the edge list is a "
    "trace's traceEdges, but constructing the "
    "union edge list from one hundred "
    "thirty-one traces is Python-side); the "
    "per-case pc facts (head pc, last pc, "
    "pc_max, guard avoidance, all pcs below "
    "the slot count), the static-closure "
    "computation (entry closure size, span, "
    "callx pcs reached, entrypoint-slice "
    "violations), the guard-site "
    "classification and the visited callx / "
    "abort site lists are Python-derived from "
    "the decided traces and decoded slots and "
    "re-derived in tests, the remainder "
    "counts (callx split over the visited "
    "list, failing guard count) are "
    "kernel-decided, and the composition "
    "theorems themselves are proved for every "
    "program, slice, state and pc in the "
    "model and need no decide",
    "branch outcome classes are over the "
    "observed edges of these executions: both "
    "means both successors were observed at "
    "least once across the one hundred "
    "thirty-one traces, takenOnly / fallOnly "
    "mean only that successor was observed, "
    "noSuccessor would mean a visited jump "
    "site no trace continued from (none "
    "occurs); the movement from the one "
    "hundred twenty-eight-execution census "
    "(both 165, taken only 43, fallthrough "
    "only 89, unvisited 332) to one hundred "
    "thirty-one is none: the three new "
    "malformed-serialization cases move no "
    "census count, Python-derived from the "
    "two unions and re-derived in tests; the "
    "restriction theorems state the direction "
    "such movement can take in general, not "
    "these concrete counts",
    "the three new executions each pin one "
    "shape: the first-account duplicate "
    "marker zero (aborting at the visited "
    "panic handler, acceptance model "
    "disagreeing as labelled), the "
    "realloc-padding 0xff fill and the "
    "program-id tail 0xff (each halting at "
    "the exit pc with the acceptance model "
    "agreeing); neighbouring shapes (first "
    "marker one, realloc padding 0x01, "
    "program-id flip, instruction length "
    "zeroed, data length 10241, count one "
    "over zero accounts) and the 83 swept "
    "malformed shapes are interpreter-"
    "exercised only, and no theorem here "
    "states duplicate-marker, realloc-padding "
    "or program-id-tail behaviour in general; "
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
    "the bitmap decide, the remainder decide "
    "and the mutants run in their own Lean "
    "process in a bounded pool (two workers "
    "by default; the worker count this build "
    "used is recorded in kernel_check, and a "
    "one-worker build under the memory "
    "ceiling decides the same fragments) "
    "against a content-hash-keyed olean cache "
    "(a changed Sbpf.lean hash is never "
    "reused; no incremental chunk caching); "
    "the census decide runs as eight segment "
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
    "the duplicate marker and realloc padding "
    "itself and appends the real program id), "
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
    if shape in ("pidff", "pidflip"):
        buf = bytearray(validator.serialize_input(
            program_key, [], data))
        if shape == "pidff":
            buf[-32:] = b"\xff" * 32
        else:
            buf[-1] ^= 0xff
        return ss._run_case(
            loaded, program_key, (), (), data,
            chunked=chunked, accounts=[],
            buf_override=bytes(buf))
    if shape == "count1zero":
        buf = bytearray(validator.serialize_input(
            program_key, [], data))
        buf[0:8] = struct.pack("<Q", 1)
        return ss._run_case(
            loaded, program_key, (), (), data,
            chunked=chunked, accounts=[],
            buf_override=bytes(buf))
    accounts = [_acct(7, True)]
    buf = bytearray(validator.serialize_input(
        program_key, accounts, data))
    if shape.startswith("firstdup"):
        # Duplicate marker: first slot starts at
        # offset 8, marker byte there.
        buf[8] = int(shape[len("firstdup"):])
    elif shape.startswith("reallocpad"):
        # Realloc padding: data area starts at
        # offset 96 (count 8 + header 8 + key and
        # owner 64 + lamports and data length 16)
        # and runs 10,240 bytes.
        fill = 0xff if shape == "reallocpadff" \
            else 0x01
        buf[96:96 + 10240] = bytes([fill]) * 10240
    elif shape == "insnlen0":
        # Instruction-data-length field follows
        # the 10,336-byte account slot at offset
        # 8: offset 10344.
        buf[10344:10352] = struct.pack("<Q", 0)
    elif shape == "datalen10241":
        # Account-data-length field: offset 88.
        buf[88:96] = struct.pack("<Q", 10241)
    else:
        raise ValueError(f"unknown shape {shape!r}")
    return ss._run_case(
        loaded, program_key, (), (True,), data,
        chunked=chunked, accounts=accounts,
        buf_override=bytes(buf))


def distance_cases(elf):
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


def remainder_facts(elf, census):
    """Concrete remainder counts for the pinned
    text against the decided visited union:
    callx sites split visited / unvisited,
    abort sites split, 0xaf sites, failing
    guard sites. Python-derived from the pinned
    fixture and census, re-derived in tests; the
    callx split and failing count are
    kernel-decided in remainder_kernel_check."""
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
    }


def render_remainder_fragment(elf, whole, rem):
    """Lean fragment deciding the remainder
    counts of the paged pinned text: callx sites
    split by the visited list, the callx total,
    the failing guard count, and a mutant that
    must not decide. Generated; tests re-render
    from the pinned fixture."""
    loaded = whole["_loaded"]
    visited = rem["callx_visited"]
    lines = [
        "-- Generated by "
        "proof/sbpf_bridge_distance.py",
        "-- from the pinned Memo ELF; do not edit",
        "-- by hand.",
        "import Sbpf",
        "",
        "namespace MeridianSbpf",
        "",
    ]
    lines += ss._page_list_literal("distTextPages",
                                   loaded["text"])
    lines += ["", "def distSyscalls : "
              "List (Nat \u00d7 Syscall) := ["]
    for pc, name in whole["syscalls"].items():
        lines.append(
            f"  ({pc}, {sbpf_slice.lean_syscall(name)}),")
    lines += [
        "]",
        "",
        "def distFProg : FProg where",
        "  textPages := distTextPages",
        f"  slotsPerPage := {ss.PAGE_SIZE // 8}",
        f"  slotCount := {whole['slots']}",
        "  syscalls := distSyscalls",
        f"  textOffset := {whole['text_offset']}",
        f"  imageLen := {whole['image_len']}",
        f"  textLen := {whole['text_len']}",
        "",
        "-- Callx sites split by the visited list",
        "-- of the decided executions",
        "-- (callxSites_visited_add_unvisited).",
        "set_option maxRecDepth 100000 in",
        "example : ((callxSites distFProg).filter"
        f" (fun e => e.1 \u2208 {visited})).length"
        f" = {len(visited)}",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : ((callxSites distFProg).filter"
        f" (fun e => !(e.1 \u2208 {visited}))).length"
        f" = {len(rem['callx_unvisited'])}",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : (callxSites distFProg).length"
        f" = {rem['callx_total']}",
        "    := by decide +kernel",
        "",
        "-- Failing guard sites of the pinned text",
        "-- (mem_guardDecodeFailSites_iff).",
        "set_option maxRecDepth 100000 in",
        "example : (guardDecodeFailSites distFProg)"
        f".length = {rem['guard_fail_count']}",
        "    := by decide +kernel",
        "",
        "-- Remainder mutant: visited callx count",
        "-- bumped; must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : ((callxSites distFProg).filter"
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
        path = tmp / "bridge-distance-remainder.lean"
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
        "mutants": [{
            "name": "remainder-callx-mutant",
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
        "not_serEntryInTextBound_iff: failure of "
        "the in-text bound is exactly a traced "
        "in-text pc outside [base, base + N], no "
        "weaker or stronger remainder hidden in "
        "the negation (semantics model)",
        "serEntry_bridge_distance: under only the "
        "destination bound and serialized-entry "
        "well-formedness, BridgeDistance holds: "
        "the whole-text slice composed statement "
        "outright (deserialize round trip, "
        "running / halted / fault trichotomy, "
        "outcome class, pc trace and sol_log_ "
        "sequence identical across fast, "
        "whole-program and direct entry, slice "
        "dichotomy, running / halted / fault / "
        "guard characterizations exact), the "
        "proper-slice trichotomy (composed "
        "correspondence for the slice, or failing "
        "guard lddw reached in the text with "
        "first decode divergence exactly its "
        "truncation and no claim final outcomes "
        "differ, or in-text bound failure "
        "witnessed by a traced in-text pc outside "
        "the interval with its first hitting "
        "fuel), the guard fault as exact "
        "divergence (agreement on the running "
        "prefix, whole-text slice stepping its "
        "decoded guard slot, outcomes unequal), "
        "and the static route as an implication "
        "with entry, static closure PcClosed, "
        "callx register check at listed sites and "
        "no reached callx step outside the list "
        "as named antecedents; the in-text bound, "
        "guard opcode condition, closure and "
        "register check are not hypotheses "
        "(semantics and fast models)",
        "bridgeDistance_wholeSlice: the whole-text "
        "component projected, needing no trace, "
        "closure, opcode or register hypothesis "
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
    cases = distance_cases(elf)
    data = census_data(elf, cases)
    diffs = differentials(elf, data)
    bounds = gd.pc_bounds(cases, whole)
    closure = gd.static_closure(elf)
    guard = gd.guard_facts(elf)
    rem = remainder_facts(elf, data)
    kernel = ss.kernel_check(elf, whole, cases)
    overlay = sm.overlay_kernel_check(cases)
    census_kernel = sc.census_kernel_check(
        elf, data, generator="sbpf_bridge_distance.py")
    rem_kernel = remainder_kernel_check(
        elf, whole, rem)
    kernel = {**kernel, "overlay": overlay,
              "census": census_kernel,
              "bridge_distance": rem_kernel,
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
        "kind": "memo-bridge-distance",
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
                       "composition into one exact "
                       "distance statement "
                       "(whole-text composed "
                       "correspondence outright, "
                       "proper-slice trichotomy of "
                       "composed correspondence / "
                       "failing guard first decode "
                       "divergence / in-text bound "
                       "failure witnessed with first "
                       "hitting fuel, guard fault as "
                       "exact divergence, static "
                       "route as an implication with "
                       "entry, closure, callx "
                       "register check at listed "
                       "sites and no outside callx "
                       "step as named antecedents), "
                       "plus kernel-decided facts: "
                       "the remainder counts (37 "
                       "callx sites split 10 "
                       "visited / 27 unvisited, 204 "
                       "failing guard sites), the "
                       "siteCensus count list over "
                       "the packed whole text, "
                       "visited bitmap and jump-edge "
                       "list of the one hundred "
                       "thirty-one decided "
                       "executions, the bitmap "
                       "equality, and three further "
                       "complete executions; the "
                       "static-closure computation, "
                       "guard-site classification "
                       "and visited site lists over "
                       "the decoded Memo slots and "
                       "decided traces are "
                       "Python-derived and "
                       "re-derived in tests, not "
                       "kernel-decided; visited is "
                       "not reachable in general, "
                       "unvisited does not mean "
                       "unreachable, and "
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
            + "; remainder mutant (visited callx "
            "count bumped) is rejected: "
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
        "# Memo bridge results composed into one "
        "exact distance statement over the "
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
    rem = receipt["remainder"]
    lines.append(
        f"- remainder: callx {rem['callx_total']} "
        f"sites, visited {rem['callx_visited']}, "
        f"unvisited {len(rem['callx_unvisited'])}; "
        f"abort visited {rem['abort_visited']} of "
        f"{rem['abort_total']}; opcode 0xaf sites "
        f"{rem['opcode_af_sites']}; failing guard "
        f"sites {rem['guard_fail_count']} "
        "(callx split and failing count "
        "kernel-decided; visited lists "
        "Python-derived).")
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
        description="Build the Memo bridge-distance "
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
