"""In-text bound reduced to entry plus static
successor closure, weakened at the guard slot,
three further Memo executions kernel decided,
census re-decided over 113 executions.

proof/Sbpf.lean attacks the one hypothesis
iterations 44/45 left for a proper slice
[base, base + N): every in-text pc of the trace
lies in the slice. That dynamic, per-input,
per-fuel property is replaced by a static
property of the program and slice, plus the one
genuinely dynamic successor:

  loadStep_running_pc_stack /
  storeStep_running_pc_stack /
  syscallStep_running_pc_stack /
  callTo_running_pc_stack
              running load/store/syscall steps
              advance to pc + 1 with the stack
              unchanged; a running call push lands
              at the target with one frame pushed
              whose return pc is pc + 1.
  step_running_pc_cases
              successor-pc classification, exact:
              a running step's successor pc is
              pc + 1, pc + 2 (lddw), a jump
              target, a call-immediate target (no
              syscall at the pc), a callx target
              computed from the named register by
              one of the two address formulas, or
              the return pc of the top frame at an
              exit; the stack is unchanged, pushed
              with return pc pc + 1, or popped.
              Every successor except callx and the
              frame return is determined by the
              instruction at the pc alone, so a
              trace is a connected successor chain.
  PcClosed / InTextSlice (definitions)
              static successor closure of a pc set
              P with allowed callx targets T:
              fallthrough, lddw + 2, jump and call
              targets and call/callx return pc + 1
              of a member are members, and every
              allowed callx target is a member.
              InTextSlice is the slice predicate:
              in-text pcs lie in [base, base + N).
  step_running_invariant
              the closure invariant (pc and every
              frame return pc in P) is preserved by
              a running step whose callx target, if
              any, lands in T: a push stores
              pc + 1, covered by closure; a pop
              returns to the top frame, covered by
              the stack invariant.
  traceFuel_mem_of_pcClosed /
  runFuel_running_invariant
              every pc of every trace from a member
              entry at every fuel is a member,
              provided callx steps from running
              states land in T; and a running fuel
              boundary state is again a member with
              member return pcs.
  inText_bound_of_pcClosed
              entry pc in [base, base + N) plus
              static closure of the slice predicate
              plus callx steps landing in T give
              the in-text bound at every fuel: the
              dynamic trace hypothesis is replaced
              by a finite static check over the
              slice pcs plus the callx-target
              condition.
  serEntry_fpSlice_dichotomy_of_pcClosed
              the proper-slice dichotomy from entry
              plus static closure plus the
              callx-target condition, no other
              trace hypothesis.
  serEntry_fpSlice_dichotomy_of_inText_bound_guard
              the in-text bound weakened at the
              guard slot: in-text trace pcs may lie
              in [base, base + N], guard pc
              base + N included, provided the guard
              slot decodes the same with and
              without the following slot's
              immediate. Weakest form the agreement
              characterization allows.

What remains assumed, plainly: the static
closure itself and the callx-target condition.
For the pinned Memo ELF the closure check
fails for every proper interval slice
containing the entry pc, computed below from
the decoded slots (Python-derived, re-derived
in tests, not kernel-decided): the static
successor closure of entry pc 282 is 3,132 pcs
spanning 0 to 7232 and reaching 7 callx pcs
(4931, 4959, 5303, 5330, 5392, 5571, 6155), so
any closed interval slice containing the entry
must span the whole text; the 512-slot
entrypoint slice [282, 794) alone has 37
closure violations, first the call at 285 to
803, matching the decided traces leaving it at
step 4. So for Memo the in-text bound still
rests on the decided traces; this leg reduces
it to a static check, identifies the exact
obstruction, and weakens it at the guard slot,
but does not discharge it for a proper Memo
slice. This is the model against itself; it
does not prove the model matches the ELF, the
interpreter or Agave on any input, unvisited
does not mean unreachable: opcode 0xaf at
2985 / 2992 and 65 of 67 abort sites stay
unvisited under every swept shape. Whole-program
equivalence is not proved. Agreement with Agave
is not claimed.

Differential search for this leg swept, against
the 110-execution visited union, script shapes
(Cyrillic, Greek, Armenian, Georgian, Hangul,
Hiragana, Katakana, Bengali, Tamil, Ethiopic,
Cherokee, Mongolian, Tibetan, Myanmar, Khmer,
Lao, Sinhala, Malayalam, Telugu, Kannada,
Gujarati, Gurmukhi, Oriya, Runic, Ogham,
Coptic, Glagolitic, Gothic, Deseret, Shavian,
Osmanya, Cypriot, Linear B, Old Italic,
Ugaritic, Old Persian, Phoenician, Kharoshthi,
Cuneiform, Egyptian hieroglyphs, Mayan, Tangut,
Nushu, Kana Extended, Znamenny words, each also
with a trailing ASCII letter), each
interpreter-run with the model agreeing; none
reached a new site, the unvisited 0xaf opcode
sites 2985 / 2992, or a new abort site, and
every one halted at the exit pc 322. Earlier
legs' exhaustive sweeps against the 104- and
107-execution unions are recorded in the
guard-fault and halted-char receipts. Unvisited
does not mean unreachable. The three cases
decided here are new script-shape memos, each
halting, each with no new site:

  zero-accounts-greek-word
              memo U+03B3 U+03B5 U+03B9 U+03B1
              (8 bytes), logged as-is:
              4,040 steps, model agrees.
  zero-accounts-cyrillic-word
              memo U+041F U+0440 U+0438 U+0432
              U+0435 U+0442 (12 bytes), logged
              as-is: 5,311 steps, model agrees.
  zero-accounts-armenian-word
              memo U+0562 U+0561 U+0580 U+0565
              U+0582 (10 bytes), logged as-is:
              5,059 steps, model agrees.

Census over 113 executions (110 prior + 3 new):
3,358 of 7,024 instruction starts visited
(47.8%, unchanged -- no new site), conditional
jumps both-successors 165, taken only 43,
fallthrough only 89, unvisited 332 (all
unchanged); distinct edges and jump edges as
recorded in the receipt. Census count list and
visited bitmap kernel-decided again over the
new literals, same three census mutants plus
per-case packed/r0 mutants rejected. Earlier
census receipts are snapshots over their 65 /
71 / 74 / 77 / 80 / 83 / 86 / 89 / 92 / 95 / 98
/ 101 / 104 / 107 / 110 executions and are not
retroactively changed: this receipt is named in
their later-receipt exclusions, and this leg's
prior set is every bridge receipt except its
own, each trace tied to its decided chunks
before counting. The union is Python set
arithmetic, re-derived in tests, not one Lean
theorem over 113 traces.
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
import sbpf as _sbpf  # noqa: E402
import sbpf_entrypoint_slice as es  # noqa: E402
import sbpf_halted_char as hc  # noqa: E402
import sbpf_signed as ss  # noqa: E402
import sbpf_signer_matrix as sm  # noqa: E402
import sbpf_site_census as sc  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = "memo-intext-2026-12-28.json"

NEW_THEOREMS = [
    "loadStep_running_pc_stack",
    "storeStep_running_pc_stack",
    "syscallStep_running_pc_stack",
    "callTo_running_pc_stack",
    "step_running_pc_cases",
    "step_running_invariant",
    "traceFuel_mem_of_pcClosed",
    "runFuel_running_invariant",
    "inText_bound_of_pcClosed",
    "serEntry_fpSlice_dichotomy_of_pcClosed",
    "serEntry_fpSlice_dichotomy_of_inText_bound_guard",
]

AXIOM_THEOREMS = [*hc.AXIOM_THEOREMS, *NEW_THEOREMS]


# (label, shape, data, account description). Shape
# "zero" is a well-formed zero-account serialization
# of the memo data; "trunc<N>" is that serialization
# truncated to its first N bytes.
CASES = [
    ("zero-accounts-greek-word",
     "zero",
     "\u03b3\u03b5\u03b9\u03b1".encode(),
     "zero accounts; memo data is the Greek word "
     "U+03B3 U+03B5 U+03B9 U+03B1"),
    ("zero-accounts-cyrillic-word",
     "zero",
     "\u041f\u0440\u0438\u0432\u0435\u0442".encode(),
     "zero accounts; memo data is the Cyrillic "
     "word U+041F U+0440 U+0438 U+0432 U+0435 "
     "U+0442"),
    ("zero-accounts-armenian-word",
     "zero",
     "\u0562\u0561\u0580\u0565\u0582".encode(),
     "zero accounts; memo data is the Armenian "
     "word U+0562 U+0561 U+0580 U+0565 U+0582"),
]

# Interpreter-only ring: neighbouring shapes
# (single Greek / Cyrillic / Armenian letters,
# Greek word plus punctuation, Cyrillic word
# plus digit, Armenian word plus U+0589), none
# reaching a new site.
DIFFERENTIALS = [
    ("zero-accounts-greek-one",
     "zero", "\u03b3".encode(),
     "zero accounts; memo data is U+03B3"),
    ("zero-accounts-cyrillic-one",
     "zero", "\u041f".encode(),
     "zero accounts; memo data is U+041F"),
    ("zero-accounts-armenian-one",
     "zero", "\u0562".encode(),
     "zero accounts; memo data is U+0562"),
    ("zero-accounts-greek-punct",
     "zero", "\u03b3\u03b5\u03b9\u03b1!".encode(),
     "zero accounts; memo data is the Greek word "
     "plus '!'"),
    ("zero-accounts-cyrillic-digit",
     "zero",
     "\u041f\u0440\u0438\u0432\u0435\u04421".encode(),
     "zero accounts; memo data is the Cyrillic "
     "word plus '1'"),
    ("zero-accounts-armenian-punct",
     "zero",
     "\u0562\u0561\u0580\u0565\u0582\u0589".encode(),
     "zero accounts; memo data is the Armenian "
     "word plus U+0589"),
]

AGREE_PATTERN = [True, True, True]

LIMITS = [
    "proved is the Lean in-text-bound reduction "
    "(loadStep_running_pc_stack, "
    "storeStep_running_pc_stack, "
    "syscallStep_running_pc_stack and "
    "callTo_running_pc_stack: running "
    "load/store/syscall steps advance to pc + 1 "
    "with the stack unchanged, a running call "
    "push lands at the target with return pc "
    "pc + 1; step_running_pc_cases: a running "
    "step's successor pc is exactly pc + 1, "
    "pc + 2, a jump target, a call-immediate "
    "target, a register-computed callx target "
    "or a frame return pc, with the stack "
    "unchanged, pushed or popped; PcClosed and "
    "InTextSlice: static successor closure with "
    "allowed callx targets T, and the slice "
    "predicate; step_running_invariant: the "
    "closure invariant is preserved by a running "
    "step landing in T at callx; "
    "traceFuel_mem_of_pcClosed and "
    "runFuel_running_invariant: every trace pc "
    "from a member entry is a member at every "
    "fuel, and a running boundary state is again "
    "a member; inText_bound_of_pcClosed: entry "
    "in the slice plus static closure plus callx "
    "steps landing in T give the in-text bound; "
    "serEntry_fpSlice_dichotomy_of_pcClosed: the "
    "proper-slice dichotomy from entry plus "
    "closure plus the callx-target condition; "
    "serEntry_fpSlice_dichotomy_of_inText_bound_"
    "guard: the bound weakened to [base, base + N] "
    "at the guard slot under its decode "
    "condition) plus kernel-decided facts: the "
    "siteCensus count list over the packed whole "
    "text, visited bitmap and jump-edge list of "
    "the one hundred thirteen decided "
    "executions, sitesBitmap of the visited list "
    "equalling that bitmap, and three further "
    "complete executions; whole-program "
    "model-to-ELF equivalence for the Memo "
    "acceptance rule is not proved -- one "
    "hundred thirteen kernel-decided inputs "
    "agreeing exactly as recorded does not prove "
    "it for any other input, and reducing the "
    "in-text bound in the model does not prove "
    "the model matches the ELF, the interpreter "
    "or Agave on any input",
    "what remains assumed is stated exactly: "
    "the static closure of the slice predicate "
    "and that callx steps from running states "
    "land in the allowed target set T (with T "
    "the slice predicate itself, that callx "
    "successors satisfy the bound). For the "
    "pinned Memo ELF the closure check fails "
    "for every proper interval slice containing "
    "the entry pc, computed from the decoded "
    "slots in this receipt (Python-derived, "
    "re-derived in tests, not kernel-decided): "
    "the static successor closure of entry pc "
    "282 is 3,132 pcs spanning 0 to 7232 and "
    "reaching 7 callx pcs, so any closed "
    "interval slice containing the entry must "
    "span the whole text, and the 512-slot "
    "entrypoint slice [282, 794) has 37 closure "
    "violations, first the call at 285 to 803. "
    "The three decided traces start at head pc "
    "282, leave that slice at step 4 (pc 803), "
    "end at last pc 322 with pc_max 7232 and "
    "avoid the 7233 guard pc, so for Memo the "
    "in-text bound still rests on the decided "
    "traces and this leg does not discharge it "
    "for a proper slice; the guard-slot "
    "weakening is unconditional in the model "
    "but its decode condition is a per-slice "
    "fact (it holds at the entrypoint guard "
    "slot 794, an exit, as the slice-guard leg "
    "decided). Running at a fuel boundary means "
    "fuel exhausted, not success",
    "visited means visited by these one hundred "
    "thirteen executions and unvisited does not "
    "mean unreachable: no shape swept this leg "
    "(Cyrillic, Greek, Armenian, Georgian, "
    "Hangul, Hiragana, Katakana, Bengali, Tamil, "
    "Ethiopic, Cherokee, Mongolian, Tibetan, "
    "Myanmar, Khmer, Lao, Sinhala, Malayalam, "
    "Telugu, Kannada, Gujarati, Gurmukhi, Oriya, "
    "Runic, Ogham, Coptic, Glagolitic, Gothic, "
    "Deseret, Shavian, Osmanya, Cypriot, Linear "
    "B, Old Italic, Ugaritic, Old Persian, "
    "Phoenician, Kharoshthi, Cuneiform, Egyptian "
    "hieroglyphs, Mayan, Tangut, Nushu, Kana "
    "Extended and Znamenny words, each also with "
    "a trailing ASCII letter, all swept against "
    "the 110-execution union, each halting at "
    "exit pc 322 with the model agreeing) "
    "reached a new site, the unvisited 0xaf "
    "opcode sites 2985 / 2992 or a new abort "
    "site, and earlier legs' exhaustive sweeps "
    "against the 104- and 107-execution unions "
    "(recorded in the guard-fault and "
    "halted-char receipts) found none either; "
    "other account shapes, keys, memo contents "
    "and serializations may reach further sites, "
    "branch outcomes and syscall sites",
    "only two of the ELF's 67 abort call sites "
    "(1832 panic handler, 1834 allocation "
    "failure) and all five sol_log_ sites are "
    "visited by the one hundred thirteen "
    "executions; the remaining abort sites are "
    "unvisited, not proved unreachable, and no "
    "theorem here states that every reachable "
    "abort or log site behaves as modelled; the "
    "three decided cases halt at the exit pc "
    "322 logging the script memos and reach no "
    "abort site",
    "the visited and edge unions are Python set "
    "arithmetic over the traces in the "
    "checked-in bridge receipts plus the three "
    "new cases, re-derived in tests, not one "
    "Lean theorem over one hundred thirteen "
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
    "one, one hundred four, one hundred seven "
    "and one hundred ten executions and are not "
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
    "110-execution census; the classification "
    "theorems tie an observed edge to trace "
    "adjacency when the edge list is a trace's "
    "traceEdges, but constructing the union "
    "edge list from one hundred thirteen traces "
    "is Python-side); the per-case pc facts "
    "(head pc, last pc, pc_max, guard "
    "avoidance, all pcs below the slot count) "
    "and the static-closure computation (entry "
    "closure size, span, callx pcs reached, "
    "entrypoint-slice violations) are "
    "Python-derived from the decided traces and "
    "decoded slots and re-derived in tests, the "
    "closure theorems themselves are proved for "
    "every program and trace in the model and "
    "need no decide",
    "branch outcome classes are over the "
    "observed edges of these executions: both "
    "means both successors were observed at "
    "least once across the one hundred thirteen "
    "traces, takenOnly / fallOnly mean only "
    "that successor was observed, noSuccessor "
    "would mean a visited jump site no trace "
    "continued from (none occurs); the movement "
    "from the one hundred ten-execution census "
    "(both 165, taken only 43, fallthrough only "
    "89, unvisited 332) to one hundred thirteen "
    "is none: the three script cases move no "
    "census count, Python-derived from the two "
    "unions and re-derived in tests; the "
    "restriction theorems state the direction "
    "such movement can take in general, not "
    "these concrete counts",
    "the three new executions each pin one "
    "shape: the Greek-word memo, the "
    "Cyrillic-word memo and the Armenian-word "
    "memo, each halting at the exit pc; "
    "neighbouring shapes (single Greek, "
    "Cyrillic and Armenian letters, Greek word "
    "plus punctuation, Cyrillic word plus digit, "
    "Armenian word plus U+0589) and the swept "
    "script words are interpreter-exercised "
    "only, and no theorem here states script, "
    "grapheme or escape formatting behaviour in "
    "general; the sweeps above are swept facts "
    "about those shapes, not reachability "
    "proofs for other shapes",
    "the opcode-level census is Python-derived "
    "from the decoded starts and re-derived in "
    "tests; the kernel-decided census is at "
    "instruction-kind level, not opcode level, "
    "and opcode 0xaf (sites 2985 / 2992) remains "
    "the one unvisited opcode",
    "each execution chunk, the census decide, "
    "the bitmap decide and the mutants run in "
    "their own Lean process in a bounded pool "
    "(two workers by default; the worker count "
    "this build used is recorded in "
    "kernel_check, and a one-worker build under "
    "the memory ceiling decides the same "
    "fragments) against a content-hash-keyed "
    "olean cache (a changed Sbpf.lean hash is "
    "never reused; no incremental chunk "
    "caching); the census decide runs as eight "
    "segment decides in one process joined by "
    "siteCensus_segments (the whole-list decide "
    "peaks above the memory ceiling and is "
    "OOM-killed); a fragment process killed "
    "silently (nonzero exit, no output -- an "
    "OOM kill, never a decide verdict, which "
    "always prints) is retried up to three "
    "attempts with the count recorded per "
    "chunk, boundary and mutant in the receipt; "
    "recorded seconds are wall time on the "
    "build machine, not a bound",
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


def intext_cases(elf):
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


def _proved(cases, data, kernel, bounds):
    c = data
    cond = c["conditional_jump_outcomes"]
    ja = c["ja_outcomes"]
    call = c["call_rows"]
    before = c["prior_census"]
    bcond = before["conditional_jump_outcomes"]
    proved = [
        "loadStep_running_pc_stack, "
        "storeStep_running_pc_stack, "
        "syscallStep_running_pc_stack and "
        "callTo_running_pc_stack: a running load, "
        "store or syscall step advances to pc + 1 "
        "with the stack unchanged, and a running "
        "call push lands at the target with one "
        "frame pushed whose return pc is pc + 1 "
        "(semantics model)",
        "step_running_pc_cases: a running step's "
        "successor pc is exactly pc + 1, pc + 2 "
        "(lddw), a jump target, a call-immediate "
        "target with no syscall at the pc, a "
        "callx target computed from the named "
        "register by one of the two address "
        "formulas, or the return pc of the top "
        "frame at an exit; the stack is unchanged, "
        "pushed with return pc pc + 1, or popped. "
        "Every successor except callx and the "
        "frame return is determined by the "
        "instruction at the pc alone "
        "(semantics model)",
        "PcClosed and InTextSlice (definitions): "
        "static successor closure of a pc set P "
        "with allowed callx targets T -- "
        "fallthrough, lddw + 2, jump and call "
        "targets and call/callx return pc + 1 of "
        "a member are members, every allowed "
        "callx target is a member; InTextSlice is "
        "the slice predicate, in-text pcs in "
        "[base, base + N) (semantics model)",
        "step_running_invariant: the closure "
        "invariant (pc and every frame return pc "
        "in P) is preserved by a running step "
        "whose callx target, if any, lands in T; "
        "a push stores pc + 1, covered by "
        "closure, a pop returns to the top frame, "
        "covered by the stack invariant "
        "(semantics model)",
        "traceFuel_mem_of_pcClosed and "
        "runFuel_running_invariant: every pc of "
        "every trace from a member entry at every "
        "fuel is a member, provided callx steps "
        "from running states land in T, and a "
        "running fuel-boundary state is again a "
        "member with member return pcs, so "
        "closure composes across fuel splits "
        "(semantics model)",
        "inText_bound_of_pcClosed: entry pc in "
        "[base, base + N) plus static closure of "
        "the slice predicate plus callx steps "
        "landing in T give the in-text bound at "
        "every fuel -- the dynamic trace "
        "hypothesis of the in-text-bound theorem "
        "is replaced by a finite static check "
        "over the slice pcs plus the "
        "callx-target condition (semantics model)",
        "serEntry_fpSlice_dichotomy_of_pcClosed: "
        "the proper-slice dichotomy from entry in "
        "the slice plus static closure plus the "
        "callx-target condition, no other trace "
        "hypothesis; what remains assumed is "
        "exactly that closure and condition, and "
        "for the pinned Memo ELF closure fails "
        "for every proper interval slice "
        "containing the entry pc (semantics model)",
        "serEntry_fpSlice_dichotomy_of_inText_"
        "bound_guard: the in-text bound weakened "
        "at the guard slot -- in-text trace pcs "
        "may lie in [base, base + N], guard pc "
        "base + N included, provided the guard "
        "slot decodes the same with and without "
        "the following slot's immediate; the "
        "dichotomy is otherwise unchanged, and "
        "equivalence for all inputs is not "
        "proved (semantics model)",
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
        "the three script cases moving no "
        "census count; every visited pc is "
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
    cases = intext_cases(elf)
    data = census_data(elf, cases)
    diffs = differentials(elf, data)
    bounds = pc_bounds(cases, whole)
    closure = static_closure(elf)
    kernel = ss.kernel_check(elf, whole, cases)
    overlay = sm.overlay_kernel_check(cases)
    census_kernel = sc.census_kernel_check(
        elf, data, generator="sbpf_intext.py")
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
    return {
        "kind": "memo-intext",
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
                       "in-text-bound reduction "
                       "(running-step pc/stack "
                       "facts, successor-pc "
                       "classification, static "
                       "successor closure PcClosed "
                       "with allowed callx targets, "
                       "invariant preservation, "
                       "trace membership and "
                       "running-boundary invariant, "
                       "in-text bound from entry "
                       "plus closure, proper-slice "
                       "dichotomy from closure, "
                       "bound weakened at the guard "
                       "slot) plus kernel-decided "
                       "facts: the siteCensus count "
                       "list over the packed whole "
                       "text, visited bitmap and "
                       "jump-edge list of the one "
                       "hundred thirteen decided "
                       "executions, the bitmap "
                       "equality, and three further "
                       "complete executions; the "
                       "static-closure computation "
                       "over the decoded Memo slots "
                       "is Python-derived and "
                       "re-derived in tests, not "
                       "kernel-decided; visited is "
                       "not reachable in general, "
                       "unvisited does not mean "
                       "unreachable, and equivalence "
                       "for all inputs is not proved",
        "exercised": [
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
        "# Memo in-text bound reduction over the "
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
        "three new script executions visit no "
        "new site and move no census count). "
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
        description="Build the Memo intext "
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
