"""Callx step characterized exactly in both layers,
the bounded callx-target hypothesis shrunk to a
register condition, three further Memo executions
kernel decided, census re-decided over 119
executions.

Iteration 47's composed serialized-entry statement
still assumed, for a proper slice, that every
callx step at a fuel below the trace fuel lands
in the allowed target set. proof/Sbpf.lean now
states the callx step exactly: running iff depth
below maxCallDepth and the register value in the
image window [programBase, programBase+imageLen)
or (outside it) below textLen, successor pc
(v - programBase - textOffset) / 8 resp. v / 8,
frame push exact (return pc + 1, r6-r9/r10 saved,
r10 advanced one gapped frame, nothing else
changed); fault iff the value is in neither
window (badCallx v, checked before depth) or in
a window at full depth (callDepth), in place;
never halts; and a badCallx v fault occurs iff
the instruction is a callx holding v outside
both windows, in both layers
(step_callx_running_iff / step_callx_fault_iff /
step_callx_ne_halted / step_fault_badCallx_iff
and the fStep forms, over callTo/fCallTo exact
forms). The successor pc lies in [base, base+N)
iff the register value lies in the slice address
interval (callx_image_pc_mem_slice_iff, given the
value at or past the text start;
callx_small_pc_mem_slice_iff), so the bounded
hypothesis for the slice predicate follows from
a register-value condition at each callx step
below the trace fuel (hcallx_of_reg_mem_slice),
and the composed statement from entry plus
static closure plus that condition
(serEntry_composed_of_pcClosed_reg).

What remains assumed, plainly: static closure of
the slice predicate, and that each callx
register value taken below the trace fuel lies
in one of the slice's two address intervals.
Neither is discharged for a proper slice of the
pinned Memo ELF: closure fails for every proper
interval slice containing the entry pc
(iteration 46, recomputed below), and the
register condition is a property of the
execution. For the decided executions it is
checked concretely below: the pinned text has
37 callx sites (kernel-decided callxSites list
with registers, mem_callxSites_iff exact), 10
visited by the 119 executions with 17 distinct
observed callx edges, every target in the text
(Python-extracted from the kernel-decided
traces, target bound kernel-decided over the
literal edge list). The image window is wider
than the text (imageLen 74800, textOffset 232,
textLen 57864 = 8 * 7233 slots): a value in the
image past the text end lands past the slot
count and a value before the text start lands
at pc 0, so in-image alone is not in-text. This
is the model against itself; it does not prove
the model matches the ELF, the interpreter or
Agave on any input, unvisited does not mean
unreachable: opcode 0xaf at 2985 / 2992 and 65
of 67 abort sites stay unvisited under every
swept shape. Whole-program equivalence is not
proved. Agreement with Agave is not claimed.

Differential search for this leg swept, against
the 116-execution visited union, script shapes
(Georgian, Cherokee, Canadian Aboriginal, Runic,
Ogham, Mongolian, Ethiopic, Sinhala, Malayalam,
Telugu, Kannada, Gujarati, Gurmukhi, Bengali,
Tamil, Lao, Myanmar, Khmer, Braille, math-bold,
enclosed, halfwidth, fullwidth, musical), C1
controls, line/paragraph separators, variation
selectors, tag characters, zero-width and
soft-hyphen/NBSP/ideographic-space shapes,
object-replacement and interlinear annotation,
long ASCII/UTF-8 memos at the 99/100/101 and
999/1000/1001 length boundaries, escape-,
control- and newline-heavy memos, ZWJ
profession, subdivision flag and skin-tone
sequences, enclosing combining marks, long
Devanagari/Arabic/CJK memos and long invalid,
overlong and surrogate byte strings, each also
with a trailing ASCII letter, each
interpreter-run with the model agreeing where
it halted; none reached a new site, a new edge,
the unvisited 0xaf sites 2985 / 2992, or a new
abort site. Unvisited does not mean unreachable.
The three cases decided here are new
escape-formatting memos, each halting, each with
no new site:

  zero-accounts-soft-hyphen
              memo a U+00AD b (4 bytes), logged
              escaped: 2,831 steps, model
              agrees.
  zero-accounts-nbsp
              memo a U+00A0 b (4 bytes), logged
              escaped: 3,053 steps, model
              agrees.
  zero-accounts-c1-controls
              memo U+0080 U+0085 U+009F
              (6 bytes), logged escaped:
              4,503 steps, model agrees.

Census over 119 executions (116 prior + 3 new):
3,358 of 7,024 instruction starts visited
(47.8%, unchanged -- no new site), conditional
jumps both-successors 165, taken only 43,
fallthrough only 89, unvisited 332 (all
unchanged); distinct edges and jump edges as
recorded in the receipt. Census count list and
visited bitmap kernel-decided again over the
new literals, same three census mutants plus
per-case packed/r0 mutants rejected, plus the
callxSites decide and its register mutant.
Earlier census receipts are snapshots over their
65 / 71 / 74 / 77 / 80 / 83 / 86 / 89 / 92 / 95
/ 98 / 101 / 104 / 107 / 110 / 113 / 116
executions and are not retroactively changed:
this receipt is named in their later-receipt
exclusions, and this leg's prior set is every
bridge receipt except its own, each trace tied
to its decided chunks before counting. The
union is Python set arithmetic, re-derived in
tests, not one Lean theorem over 119 traces.
"""
import hashlib
import itertools
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import chain  # noqa: E402
import memo_bridge as mb  # noqa: E402
import proofseat  # noqa: E402
import sbpf as _sbpf  # noqa: E402
import sbpf_composed as cm  # noqa: E402
import sbpf_entrypoint_slice as es  # noqa: E402
import sbpf_signed as ss  # noqa: E402
import sbpf_signer_matrix as sm  # noqa: E402
import sbpf_site_census as sc  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = "memo-callx-2026-12-28.json"

NEW_THEOREMS = [
    "callTo_running_iff",
    "callTo_fault_iff",
    "callTo_ne_halted",
    "step_callx_running_iff",
    "step_callx_fault_iff",
    "step_callx_ne_halted",
    "step_fault_badCallx_iff",
    "fCallTo_running_iff",
    "fCallTo_fault_iff",
    "fStep_callx_running_iff",
    "fStep_callx_fault_iff",
    "fStep_fault_badCallx_iff",
    "callx_image_pc_mem_slice_iff",
    "callx_small_pc_mem_slice_iff",
    "step_callx_pc_mem_slice_of_reg_mem",
    "hcallx_of_reg_mem_slice",
    "serEntry_composed_of_pcClosed_reg",
    "mem_callxSites_iff",
]

AXIOM_THEOREMS = [*cm.AXIOM_THEOREMS, *NEW_THEOREMS]


# (label, shape, data, account description). Shape
# "zero" is a well-formed zero-account serialization
# of the memo data; "trunc<N>" is that serialization
# truncated to its first N bytes.
CASES = [
    ("zero-accounts-soft-hyphen",
     "zero",
     "a\u00adb".encode(),
     "zero accounts; memo data is a U+00AD b"),
    ("zero-accounts-nbsp",
     "zero",
     "a\u00a0b".encode(),
     "zero accounts; memo data is a U+00A0 b"),
    ("zero-accounts-c1-controls",
     "zero",
     "\u0080\u0085\u009f".encode(),
     "zero accounts; memo data is U+0080 U+0085 "
     "U+009F"),
]

# Interpreter-only ring: neighbouring shapes
# (single soft hyphen / NBSP / C1 control, soft
# hyphen and NBSP inside words, C1 controls
# around ASCII), none reaching a new site.
DIFFERENTIALS = [
    ("zero-accounts-soft-hyphen-one",
     "zero", "\u00ad".encode(),
     "zero accounts; memo data is U+00AD"),
    ("zero-accounts-nbsp-one",
     "zero", "\u00a0".encode(),
     "zero accounts; memo data is U+00A0"),
    ("zero-accounts-c1-one",
     "zero", "\u0085".encode(),
     "zero accounts; memo data is U+0085"),
    ("zero-accounts-soft-hyphen-word",
     "zero", "hy\u00adphen".encode(),
     "zero accounts; memo data is hy U+00AD phen"),
    ("zero-accounts-nbsp-word",
     "zero", "a\u00a0b\u00a0c".encode(),
     "zero accounts; memo data is a U+00A0 b "
     "U+00A0 c"),
    ("zero-accounts-c1-word",
     "zero", "a\u0080b\u009fc".encode(),
     "zero accounts; memo data is a U+0080 b "
     "U+009F c"),
]

AGREE_PATTERN = [True, True, True]

LIMITS = [
    "proved is the Lean callx characterization "
    "(callTo_running_iff / callTo_fault_iff / "
    "callTo_ne_halted and the fCallTo forms: a "
    "call push is running iff depth below "
    "maxCallDepth, successor pc, pushed frame "
    "(return pc + 1, r6-r9/r10 saved), r10 "
    "advance and unchanged fields exact, fault "
    "iff full depth with callDepth in place; "
    "step_callx_running_iff / "
    "step_callx_fault_iff / step_callx_ne_halted "
    "and the fStep forms: a callx step is "
    "running iff depth below maxCallDepth and "
    "the register value in the image window or "
    "(outside it) below textLen, successor pc "
    "the corresponding address formula, frame "
    "push exact; fault iff the value in neither "
    "window (badCallx of the value, checked "
    "before depth) or in a window at full depth "
    "(callDepth), in place; never halts; "
    "step_fault_badCallx_iff / "
    "fStep_fault_badCallx_iff: a badCallx fault "
    "occurs iff the instruction is a callx "
    "holding that value outside both windows; "
    "callx_image_pc_mem_slice_iff / "
    "callx_small_pc_mem_slice_iff: successor pc "
    "in [base, base + N) iff the register value "
    "in the slice address interval (image form "
    "given the value at or past the text start); "
    "step_callx_pc_mem_slice_of_reg_mem and "
    "hcallx_of_reg_mem_slice derive the bounded "
    "callx-target hypothesis for the slice "
    "predicate from a register-value condition; "
    "serEntry_composed_of_pcClosed_reg composes "
    "the serialized-entry statement from entry, "
    "static closure and that condition; "
    "mem_callxSites_iff: the concrete callx "
    "site list is exact) plus kernel-decided "
    "facts: the callxSites list of the pinned "
    "text, the siteCensus count list over the "
    "packed whole text, visited bitmap and "
    "jump-edge list of the one hundred nineteen "
    "decided executions, sitesBitmap of the "
    "visited list equalling that bitmap, and "
    "three further complete executions; "
    "whole-program model-to-ELF equivalence for "
    "the Memo acceptance rule is not proved -- "
    "one hundred nineteen kernel-decided inputs "
    "agreeing exactly as recorded does not prove "
    "it for any other input, and characterizing "
    "the callx step in the model does not prove "
    "the model matches the ELF, the interpreter "
    "or Agave on any input",
    "what remains assumed for a proper slice is "
    "stated exactly: entry in the slice, static "
    "closure of the slice predicate, and that "
    "each callx register value taken at a fuel "
    "below the trace fuel lies in one of the "
    "slice's two address intervals (image "
    "interval inside the image window, or small "
    "interval below textLen outside it). The "
    "successor-pc membership of iteration 47 is "
    "derived, no longer assumed, but the "
    "register condition still quantifies over "
    "the states the trace reaches and is not a "
    "static check. For the pinned Memo ELF "
    "closure fails for every proper interval "
    "slice containing the entry pc, computed "
    "from the decoded slots in this receipt "
    "(Python-derived, re-derived in tests, not "
    "kernel-decided): the static successor "
    "closure of entry pc 282 is 3,132 pcs "
    "spanning 0 to 7232 and reaching 7 callx "
    "pcs, so any closed interval slice "
    "containing the entry must span the whole "
    "text, and the 512-slot entrypoint slice "
    "[282, 794) has 37 closure violations, "
    "first the call at 285 to 803. The three "
    "decided traces start at head pc 282, leave "
    "that slice at step 4 (pc 803), end at last "
    "pc 322 with pc_max 7232 and avoid the "
    "7233 guard pc, so for Memo the proper-"
    "slice statement still rests on the decided "
    "traces and this leg does not discharge it "
    "for a proper slice; the whole-text "
    "instance is unconditional in the model "
    "(iteration 47). Running at a fuel boundary "
    "means fuel exhausted, not success",
    "the image window is wider than the text: "
    "for the pinned Memo geometry (textOffset "
    "232, imageLen 74800, textLen 57864, 7233 "
    "slots) a register value in the image past "
    "the text end lands at a pc past the slot "
    "count (up to 9320) and a value in the image "
    "before the text start lands at pc 0 by "
    "truncated subtraction, so in-image alone "
    "does not give an in-text successor; the "
    "interval condition is the exact form. The "
    "decided executions' observed callx edges "
    "(17 distinct, from 10 of the 37 callx "
    "sites, targets in the text) are "
    "Python-extracted from the kernel-decided "
    "traces and re-derived in tests; the "
    "kernel decide over the literal edge list "
    "checks the target bound, and the "
    "callxSites decide checks the site/register "
    "list against the paged pinned text, but "
    "no theorem here states which register "
    "values a callx site holds on inputs not "
    "run, and the 27 unvisited callx sites are "
    "unvisited, not unreachable",
    "visited means visited by these one hundred "
    "nineteen executions and unvisited does not "
    "mean unreachable: no shape swept this leg "
    "(Georgian, Cherokee, Canadian Aboriginal, "
    "Runic, Ogham, Mongolian, Ethiopic, "
    "Sinhala, Malayalam, Telugu, Kannada, "
    "Gujarati, Gurmukhi, Bengali, Tamil, Lao, "
    "Myanmar, Khmer, Braille, math-bold, "
    "enclosed, halfwidth, fullwidth and musical "
    "shapes, C1 controls, line/paragraph "
    "separators, variation selectors, tag "
    "characters, zero-width, soft-hyphen, NBSP "
    "and ideographic-space shapes, object-"
    "replacement and interlinear annotation, "
    "long memos at the 99/100/101 and "
    "999/1000/1001 length boundaries, escape-, "
    "control- and newline-heavy memos, ZWJ "
    "profession, subdivision flag and skin-tone "
    "sequences, enclosing combining marks, long "
    "Devanagari/Arabic/CJK memos and long "
    "invalid, overlong and surrogate byte "
    "strings, each also with a trailing ASCII "
    "letter, swept against the 116-execution "
    "union) reached a new site, a new edge, "
    "the unvisited 0xaf opcode sites 2985 / "
    "2992 or a new abort site, and earlier "
    "legs' sweeps against the 104-, 107-, 110- "
    "and 113-execution unions (recorded in the "
    "guard-fault, halted-char, intext and "
    "composed receipts) found none either; "
    "other account shapes, keys, memo contents "
    "and serializations may reach further "
    "sites, branch outcomes and syscall sites",
    "only two of the ELF's 67 abort call sites "
    "(1832 panic handler, 1834 allocation "
    "failure) and all five sol_log_ sites are "
    "visited by the one hundred nineteen "
    "executions; the remaining abort sites are "
    "unvisited, not proved unreachable, and no "
    "theorem here states that every reachable "
    "abort or log site behaves as modelled; the "
    "three decided cases halt at the exit pc "
    "322 logging the escaped memos and reach no "
    "abort site",
    "the visited and edge unions are Python set "
    "arithmetic over the traces in the "
    "checked-in bridge receipts plus the three "
    "new cases, re-derived in tests, not one "
    "Lean theorem over one hundred nineteen "
    "traces; each prior trace is tied to its "
    "kernel-decided chunks before counting "
    "(trace sha256 re-derives, chunk steps "
    "cover the trace, every packed trace "
    "segment re-derives from its trace segment, "
    "and packTrace is proved injective at base "
    "8192 above every pc), and the new cases' "
    "traces are decided chunk by chunk in this "
    "leg, but the union step itself is "
    "exercised, not kernel-decided; the earlier "
    "census receipts remain snapshots over their "
    "sixty-five, seventy-one, seventy-four, "
    "seventy-seven, eighty, eighty-three, "
    "eighty-six, eighty-nine, ninety-two, "
    "ninety-five, ninety-eight, one hundred "
    "one, one hundred four, one hundred seven, "
    "one hundred ten, one hundred thirteen and "
    "one hundred sixteen executions and are not "
    "retroactively changed by this leg (this "
    "receipt is named in their later-receipt "
    "exclusions)",
    "the census decide is over literals: the "
    "packed whole text (Python-packed from the "
    "pinned fixture, hash-pinned, pages and "
    "packing re-derived in tests), the visited "
    "bitmap (kernel-decided to be sitesBitmap "
    "of the visited list, so its set bits are "
    "exactly that list by testBit_sitesBitmap) "
    "and the observed jump-edge list (547 "
    "distinct edges out of jump sites, of 3,598 "
    "distinct edges overall, unchanged from the "
    "116-execution census; the classification "
    "theorems tie an observed edge to trace "
    "adjacency when the edge list is a trace's "
    "traceEdges, but constructing the union "
    "edge list from one hundred nineteen traces "
    "is Python-side); the per-case pc facts "
    "(head pc, last pc, pc_max, guard "
    "avoidance, all pcs below the slot count), "
    "the static-closure computation (entry "
    "closure size, span, callx pcs reached, "
    "entrypoint-slice violations) and the "
    "observed callx edges are Python-derived "
    "from the decided traces and decoded slots "
    "and re-derived in tests, the callx "
    "theorems themselves are proved for every "
    "program, state and register in the model "
    "and need no decide",
    "branch outcome classes are over the "
    "observed edges of these executions: both "
    "means both successors were observed at "
    "least once across the one hundred nineteen "
    "traces, takenOnly / fallOnly mean only "
    "that successor was observed, noSuccessor "
    "would mean a visited jump site no trace "
    "continued from (none occurs); the movement "
    "from the one hundred sixteen-execution "
    "census (both 165, taken only 43, "
    "fallthrough only 89, unvisited 332) to one "
    "hundred nineteen is none: the three new "
    "escape-formatting cases move no census "
    "count, Python-derived from the two unions "
    "and re-derived in tests; the restriction "
    "theorems state the direction such movement "
    "can take in general, not these concrete "
    "counts",
    "the three new executions each pin one "
    "shape: the soft-hyphen memo, the NBSP memo "
    "and the C1-controls memo, each halting at "
    "the exit pc; neighbouring shapes (single "
    "soft hyphen, NBSP and C1 control, soft "
    "hyphen and NBSP inside words, C1 controls "
    "around ASCII) and the swept script, length "
    "and escape shapes are interpreter-"
    "exercised only, and no theorem here states "
    "script, grapheme or escape formatting "
    "behaviour in general; the sweeps above are "
    "swept facts about those shapes, not "
    "reachability proofs for other shapes",
    "the opcode-level census is Python-derived "
    "from the decoded starts and re-derived in "
    "tests; the kernel-decided census is at "
    "instruction-kind level, not opcode level, "
    "and opcode 0xaf (sites 2985 / 2992) remains "
    "the one unvisited opcode",
    "each execution chunk, the census decide, "
    "the bitmap decide, the callxSites decide "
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
    "fixture, not validator transactions; "
    "LiteSVM/Agave agreement for these shapes "
    "is not re-run here, and how a real "
    "transaction's account metas merge into "
    "this serialization is outside the decided "
    "facts",
    "agreement with Agave is not claimed; "
    "compute-unit and heap limits, CPI and "
    "every input not run are unchecked",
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
    if shape.startswith("trunc"):
        import validator as _validator
        cut = int(shape[len("trunc"):])
        buf = _validator.serialize_input(
            program_key, [], data)[:cut]
        return ss._run_case(
            loaded, program_key, (), (), data,
            chunked=chunked, accounts=[],
            buf_override=buf)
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


def callx_cases(elf):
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



def static_closure(elf):
    """Static successor closure of the entry pc
    over the decoded slots, following the
    PcClosed clauses: fallthrough, lddw + 2,
    jump and call targets (syscall sites only
    fall through), exit has no successor, callx
    is recorded. Python-derived from the pinned
    fixture, re-derived in tests; not a kernel
    decide. Also the closure violations of the
    512-slot entrypoint slice [282, 794): member
    pcs whose static successor is in-text but
    outside the slice."""
    import struct as _struct

    loaded = _sbpf.load_program(elf)
    text = loaded["text"]
    slots = [text[i * 8:i * 8 + 8]
             for i in range(len(text) // 8)]
    syscalls = set(loaded["syscalls"].keys())
    entry = loaded["entry_pc"]

    def successors(pc):
        if pc < 0 or pc >= len(slots):
            return [], False
        op = slots[pc][0]
        off = _struct.unpack("<h", slots[pc][2:4])[0]
        imm = _struct.unpack("<i", slots[pc][4:8])[0]
        if op == 0x95:
            return [], False
        if op == 0x8D:
            return [], True
        if op == 0x18:
            return [pc + 2], False
        if op == 0x85:
            if pc in syscalls:
                return [pc + 1], False
            return [pc + 1, pc + 1 + imm], False
        if op % 8 == 5:
            return [pc + 1, pc + 1 + off], False
        return [pc + 1], False

    seen = set()
    stack = [entry]
    callx_reached = []
    while stack:
        pc = stack.pop()
        if pc in seen or pc < 0:
            continue
        seen.add(pc)
        succ, is_callx = successors(pc)
        if is_callx:
            callx_reached.append(pc)
        stack.extend(q for q in succ if q not in seen)
    violations = []
    for pc in range(282, 794):
        succ, is_callx = successors(pc)
        for q in succ:
            if q < len(slots) and not 282 <= q < 794:
                violations.append([pc, q])
        if is_callx:
            violations.append([pc, "callx"])
    in_text = sorted(p for p in seen
                     if p < len(slots))
    return {
        "entry_pc": entry,
        "slots": len(slots),
        "closure_size": len(seen),
        "closure_in_text_size": len(in_text),
        "closure_min_pc": min(seen),
        "closure_max_pc": max(seen),
        "closure_out_of_text_pcs": sorted(
            p for p in seen if p >= len(slots)),
        "callx_pcs_reached": sorted(callx_reached),
        "entry_slice": [282, 794],
        "entry_slice_violation_count":
            len(violations),
        "entry_slice_first_violation":
            violations[0] if violations else None,
        "entry_slice_violations": violations,
        "guard_slot_794_opcode": slots[794][0],
    }


def pc_bounds(cases, whole):
    """Per-case pc facts from the decided trace:
    head pc (entry pc), last pc (outcome pc: the
    halting exit, or the fault pc), pc range, guard
    avoidance, every pc below the slot count,
    trace length equals steps, and the prefix inside
    the 512-slot entrypoint slice [282, 794)."""
    rows = []
    for case in cases:
        trace = case["interpreter"]["trace"]
        prefix = 0
        exit_pc = None
        for pc in trace:
            if 282 <= pc < 794:
                prefix += 1
            else:
                exit_pc = pc
                break
        rows.append({
            "label": case["label"],
            "steps": len(trace),
            "trace_length": len(trace),
            "head_pc": trace[0],
            "entry_pc": whole["entry_pc"],
            "head_is_entry_pc":
                trace[0] == whole["entry_pc"],
            "last_pc": trace[-1],
            "final_pc": case["interpreter"]["final_pc"],
            "last_is_final_pc":
                trace[-1]
                == case["interpreter"]["final_pc"],
            "pc_min": min(trace),
            "pc_max": max(trace),
            "slot_count": whole["slots"],
            "all_pcs_below_slot_count":
                max(trace) < whole["slots"],
            "guard_pc": whole["slots"],
            "guard_not_in_trace":
                whole["slots"] not in trace,
            "entry_slice_prefix_steps": prefix,
            "entry_slice_exit_pc": exit_pc,
        })
    return rows


def _proved(cases, data, kernel, bounds, callx):
    c = data
    cond = c["conditional_jump_outcomes"]
    ja = c["ja_outcomes"]
    call = c["call_rows"]
    before = c["prior_census"]
    bcond = before["conditional_jump_outcomes"]
    proved = [
        "callTo_running_iff / callTo_fault_iff / "
        "callTo_ne_halted and fCallTo_running_iff "
        "/ fCallTo_fault_iff: a call push is "
        "running iff the depth is below "
        "maxCallDepth, with successor pc, pushed "
        "frame (return pc + 1, r6-r9 and r10 "
        "saved), r10 advanced one gapped frame "
        "and every other field unchanged, exact "
        "in both layers; it faults iff the depth "
        "is full, callDepth in place, and never "
        "halts (semantics and fast models)",
        "step_callx_running_iff / "
        "step_callx_fault_iff / "
        "step_callx_ne_halted: at a callx "
        "instruction the step is running iff the "
        "depth is below maxCallDepth and the "
        "register value is in the image window "
        "[programBase, programBase + imageLen) "
        "or outside it below textLen, the "
        "successor pc is (v - programBase - "
        "textOffset) / 8 resp. v / 8 and the "
        "frame push is exact; it faults iff the "
        "value is in neither window (badCallx of "
        "the value, checked before the depth) or "
        "in a window at full depth (callDepth), "
        "in place; it never halts (semantics "
        "model)",
        "fStep_callx_running_iff / "
        "fStep_callx_fault_iff: the same "
        "characterization for the fast layer, "
        "with r10 written by list update and the "
        "write overlay and base memory unchanged "
        "(fast model)",
        "step_fault_badCallx_iff / "
        "fStep_fault_badCallx_iff: a badCallx v "
        "fault occurs iff the instruction at the "
        "pc is a callx whose register holds v "
        "outside both windows, faulting in place; "
        "no other instruction faults badCallx, "
        "in either layer (semantics and fast "
        "models)",
        "callx_image_pc_mem_slice_iff / "
        "callx_small_pc_mem_slice_iff / "
        "step_callx_pc_mem_slice_of_reg_mem: the "
        "successor pc of a running callx step "
        "lies in [base, base + N) iff the "
        "register value lies in the slice "
        "address interval (image form given the "
        "value at or past the text start, small "
        "form unconditionally), so target-in-"
        "slice follows from a register-value "
        "condition with no hypothesis on the "
        "successor pc (semantics model)",
        "hcallx_of_reg_mem_slice: iteration "
        "47's bounded callx-target hypothesis "
        "for the slice predicate, derived from "
        "the register-value condition at each "
        "callx step below the trace fuel; the "
        "successor-pc membership is no longer "
        "assumed, the condition still quantifies "
        "over reached states (semantics model)",
        "serEntry_composed_of_pcClosed_reg: the "
        "composed serialized-entry statement "
        "from entry in the slice plus static "
        "closure plus the register condition, "
        "replacing the successor-pc hypothesis; "
        "neither closure nor the register "
        "condition is discharged for a proper "
        "slice of a particular program "
        "(semantics model)",
        "mem_callxSites_iff: a (pc, reg) pair "
        "is in callxSites fp iff the pc is in "
        "the text and the instruction there is "
        "callx reg, so the kernel-decided "
        "concrete list below is the exact callx "
        "site/register list of the pinned text "
        "(fast model)",
        f"kernel decide: callxSites of the "
        f"paged pinned Memo text equals the "
        f"{len(callx['sites'])}-site list "
        f"{[(row['pc'], row['reg']) for row in callx['sites']]}, "
        f"of which {len(callx['visited_sites'])} "
        f"sites {callx['visited_sites']} are "
        f"visited by the {c['total_cases']} "
        f"decided executions with "
        f"{len(callx['observed_edges'])} distinct "
        f"observed callx edges "
        f"{callx['observed_edges']}, every "
        f"target below the slot count "
        f"{callx['slot_count']} (kernel-decided "
        f"over the literal edge list; edges "
        f"Python-extracted from the decided "
        f"traces) (this text, these executions)",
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
        "the three new escape-formatting cases "
        "moving no "
        "census count; every visited pc is "
        "an instruction start (asserted in the "
        "census derivation and re-derived in tests) "
        "(these executions)")
    return proved


def callx_facts(elf, cases):
    """Concrete callx facts for the pinned text:
    every callx site with its register (decoded
    imm, the register decode presents), the
    sites visited and the distinct callx edges
    observed over the prior decided traces plus
    the three new cases, and the geometry the
    register condition uses. Python-derived
    from the pinned fixture and the decided
    traces, re-derived in tests; the site list
    and the edge target bound are kernel-decided
    in callx_kernel_check."""
    import struct as _struct

    loaded = _sbpf.load_program(elf)
    text = loaded["text"]
    slots = [text[i * 8:i * 8 + 8]
             for i in range(len(text) // 8)]
    sites = []
    for pc, slot in enumerate(slots):
        if slot[0] == 0x8D:
            imm = _struct.unpack("<i", slot[4:8])[0]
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
        "new_case_edges": [list(e)
                           for e in sorted(new_edges)],
        "image_window_past_text_pc_max": (
            (len(loaded["image"])
             - loaded["text_offset"] - 1) // 8),
    }


def render_callx_fragment(elf, whole, callx):
    """Lean fragment deciding callxSites of the
    paged pinned text against the Python-derived
    site/register list, the observed-edge target
    bound over the literal edge list, and a
    register mutant that must not decide.
    Generated; tests re-render from the pinned
    fixture."""
    loaded = whole["_loaded"]
    sites = [(row["pc"], row["reg"])
             for row in callx["sites"]]
    mutant = list(sites)
    pc0, reg0 = mutant[0]
    mutant[0] = (pc0, reg0 + 1)
    edges = [tuple(e) for e in callx["observed_edges"]]
    lines = [
        "-- Generated by proof/sbpf_callx.py from",
        "-- the pinned Memo ELF; do not edit by hand.",
        "import Sbpf",
        "",
        "namespace MeridianSbpf",
        "",
    ]
    lines += ss._page_list_literal("callxTextPages",
                                   loaded["text"])
    lines += ["", "def callxSyscalls : "
              "List (Nat \u00d7 Syscall) := ["]
    for pc, name in whole["syscalls"].items():
        lines.append(
            f"  ({pc}, {sbpf_slice.lean_syscall(name)}),")
    lines += [
        "]",
        "",
        "def callxFProg : FProg where",
        "  textPages := callxTextPages",
        f"  slotsPerPage := {ss.PAGE_SIZE // 8}",
        f"  slotCount := {whole['slots']}",
        "  syscalls := callxSyscalls",
        f"  textOffset := {whole['text_offset']}",
        f"  imageLen := {whole['image_len']}",
        f"  textLen := {whole['text_len']}",
        "",
        "-- The exact callx site/register list of",
        "-- the pinned text (mem_callxSites_iff).",
        "set_option maxRecDepth 100000 in",
        f"example : callxSites callxFProg = {sites}",
        "    := by decide +kernel",
        "",
        "-- Every observed callx target of the",
        "-- decided executions is in the text.",
        f"example : ({edges} : List (Nat \u00d7 Nat))"
        ".all (fun e => e.2 < "
        f"{callx['slot_count']}) = true",
        "    := by decide +kernel",
        "",
        "-- Register mutant: first site's register",
        "-- bumped; must not decide.",
        "set_option maxRecDepth 100000 in",
        f"example : callxSites callxFProg \u2260 {mutant}",
        "    := by decide +kernel",
        "",
        "end MeridianSbpf",
        "",
    ]
    return "\n".join(lines)


def callx_kernel_check(elf, whole, callx):
    """Kernel-decide the callxSites fragment in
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
        path = tmp / "callx-sites.lean"
        path.write_text(
            render_callx_fragment(elf, whole, callx))
        run = subprocess.run(
            [lean, str(path)], capture_output=True,
            text=True, timeout=600,
            env={**os.environ,
                 "LEAN_PATH": str(olean_dir)},
            cwd=tmp)
    return {
        "checked": True,
        "ok": run.returncode == 0,
        "sites": callx["site_count"],
        "observed_edges": len(callx["observed_edges"]),
        "mutants": [{
            "name": "callx-register-mutant",
            "rejected": run.returncode == 0,
        }],
        "seconds": round(time.time() - started, 1),
        "olean_cache": cache,
        "output_tail": (run.stdout + run.stderr)[-500:],
    }


def build_receipt(elf=None):
    elf = elf if elf is not None else FIXTURE.read_bytes()
    elf_sha = hashlib.sha256(elf).hexdigest()
    whole = wt.whole_text(elf)
    bound = ss.dst_bound(elf)
    all_slots = sc.sim.al.sb.ds.all_slot_dst_bound(elf)
    cases = callx_cases(elf)
    data = census_data(elf, cases)
    diffs = differentials(elf, data)
    bounds = pc_bounds(cases, whole)
    closure = static_closure(elf)
    callx = callx_facts(elf, cases)
    kernel = ss.kernel_check(elf, whole, cases)
    overlay = sm.overlay_kernel_check(cases)
    census_kernel = sc.census_kernel_check(
        elf, data, generator="sbpf_callx.py")
    callx_kernel = callx_kernel_check(
        elf, whole, callx)
    kernel = {**kernel, "overlay": overlay,
              "census": census_kernel,
              "callx": callx_kernel,
              "ok": bool(kernel.get("ok"))
              and bool(overlay.get("ok"))
              and bool(census_kernel.get("ok"))
              and bool(callx_kernel.get("ok"))}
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
        "kind": "memo-callx",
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
                       "callx characterization "
                       "(running/fault exact in "
                       "both layers, badCallx "
                       "names the callx step, "
                       "successor-in-slice iff "
                       "register value in the "
                       "slice address interval), "
                       "the bounded callx-target "
                       "hypothesis derived from "
                       "the register condition, "
                       "and the composed "
                       "serialized-entry statement "
                       "from entry, static closure "
                       "and that condition, plus "
                       "kernel-decided facts: the "
                       "callxSites list of the "
                       "pinned text, the "
                       "siteCensus count list over "
                       "the packed whole text, "
                       "visited bitmap and "
                       "jump-edge list of the one "
                       "hundred nineteen decided "
                       "executions, the bitmap "
                       "equality, and three "
                       "further complete "
                       "executions; the static-"
                       "closure computation and "
                       "observed callx edges over "
                       "the decoded Memo slots "
                       "and decided traces are "
                       "Python-derived and "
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
            f"{len(callx['observed_edges'])} "
            "distinct observed callx edges "
            f"{callx['observed_edges']}, targets "
            f"{callx['observed_targets']}, all "
            "below slot count "
            f"{callx['slot_count']}: "
            f"{callx['all_targets_below_slot_count']}; "
            "geometry textOffset "
            f"{callx['text_offset']}, imageLen "
            f"{callx['image_len']}, textLen "
            f"{callx['text_len']} (Python-derived, "
            "re-derived in tests; site list and "
            "target bound kernel-decided)",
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
        "# Memo callx step characterization over the "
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
        "three new escape-formatting executions "
        "visit no new site and move no census "
        "count). "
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
        f"{len(callx['observed_edges'])} distinct "
        f"observed edges {callx['observed_edges']}, "
        "all targets below slot count "
        f"{callx['slot_count']}: "
        f"{callx['all_targets_below_slot_count']} "
        "(site list kernel-decided, edges "
        "Python-extracted from decided traces).")
    closure = receipt["static_closure"]
    lines.append(
        f"- static closure of entry pc "
        f"{closure['entry_pc']}: "
        f"{closure['closure_size']} pcs spanning "
        f"{closure['closure_min_pc']} to "
        f"{closure['closure_max_pc']}, callx pcs "
        f"reached {closure['callx_pcs_reached']}, "
        f"entrypoint slice [282, 794) violations "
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
        description="Build the Memo callx "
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
