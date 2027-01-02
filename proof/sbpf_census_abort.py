"""Census / abort push: three further Memo executions
kernel decided (two one-sided conditional-jump
successors in the four-byte UTF-8 validator, one
wrapped account-data-length malformed serialization
reaching allocation-failure cleanup sites), census
re-decided over 77 executions, and a second census
restriction step in Lean.

Differential search for this leg swept, against the
74-execution visited/edge union: all single memo
bytes, sampled two-byte memos, UTF-8 lead /
continuation / tail variants, valid codepoints
including escapes and U+FFFD, long memos, signer
counts to 500, key shapes (leading-zero and random
keys), account data lengths, lamports, rent epochs,
flag combinations, duplicate patterns, and malformed
buffers (account-count and duplicate-marker lies,
instruction-data and account-data length lies
including wrap values, truncations at many offsets,
flag bytes above 1, nonzero realloc pad, trailing
bytes, second-slot mutations, compact overlapping
account slots). No swept shape reached the unvisited
0xaf opcode sites 2985 / 2992 -- statically, no
visited pc is a static ancestor of 2985 and the entry
pc is not one either, so those sites are reachable,
if at all, only through an indirect call; unvisited
does not mean unreachable. No swept shape reached a
new abort site either: every abort ended at pc 1832
(panic handler) or 1834 (allocation failure), the
two already visited of 67. What the search did find
is decided here:

  zero-accounts-single-four-byte-lead
              memo f0: 1,005 steps, new site 3300
              via the taken successor of the
              one-sided jump at 3299.
  zero-accounts-truncated-four-byte
              memo f0 99: 1,017 steps, new site
              3367 via the taken successor of the
              one-sided jump at 3366.
  wrapped-datalen-compact-accounts-alloc-abort
              680 compact unsigned account slots,
              each 96 bytes with the account-data
              length field set to 2^64 - 10240 so
              the deserializer's data-plus-realloc
              advance wraps to zero and the slots
              overlap the space a well-formed
              serialization would spend on realloc
              headroom; memo "hi". A malformed shape
              distinct from the decided count /
              duplicate / allocation-count /
              invalid-UTF-8 shapes: the count is
              honest, every slot is present, and
              the lie is in each data-length field.
              The account-vector allocation fails
              during deserialization: 432 steps,
              one sol_log_ line ("Error: memory
              allocation failed, out of memory"),
              abort at pc 1834, new sites
              991 / 992 / 1075 / 1076 (the
              allocation-failure cleanup path),
              flipping the one-sided jump at 990.
              The acceptance model (no signers,
              valid memo) accepts, so agree is
              false by design and recorded.

proof/Sbpf.lean gains the second census restriction
step: mem_trace_of_mem_traceEdges (both endpoints
of an observed trace edge are visited sites of that
trace -- successor closure), branchOutcome_both /
takenOnly / fallOnly_append_visited_edges (under
appending executions on both axes, both never
regresses and a one-sided outcome can only stay
one-sided or become both), filter_length_mono_of_imp
and visited_count_append_mono_bounded (the visited
count is monotone as the visited list appends and
bounded by the instruction-start count, 7024 for
the pinned text). These restrict how the census
moves; they do not bound the reachable set.

Census over 77 executions (74 prior + 3 new, 949,202
steps): 3,350 of 7,024 instruction starts visited
(47.7%), conditional jumps both-successors 135
(from 132), taken only 45 (from 48), fallthrough
only 116, unvisited 333; ja taken observed 84
(from 81), unvisited 173; distinct edges 3,560,
jump edges 515. Census count list and visited
bitmap kernel-decided again over the new literals,
same three census mutants plus per-case packed/r0
mutants rejected. Earlier census receipts are
snapshots over their 65 / 71 / 74 executions and
are not retroactively changed: this receipt is
named in their later-receipt exclusions, and this
leg's prior set is every bridge receipt except its
own, each trace tied to its decided chunks before
counting. The union is Python set arithmetic,
re-derived in tests, not one Lean theorem over 77
traces.

Labels, plainly: visited means visited by these 77
executions; unvisited does not mean unreachable
(the differential ring's 670-slot compact shape
reaches pcs 973 / 974, which no decided execution
visits; 0xaf at 2985 / 2992 and 65 of 67 abort
sites stay unvisited under every swept shape). The
wrapped-data-length input is a malformed
serialization no validator transaction presents.
Whole-program model-to-ELF equivalence is not
proved. Agreement with Agave is not claimed.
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
import sbpf_serialized_entry as se  # noqa: E402
import sbpf_signed as ss  # noqa: E402
import sbpf_signer_matrix as sm  # noqa: E402
import sbpf_site_census as sc  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = "memo-census-abort-2026-12-28.json"

NEW_THEOREMS = [
    "mem_trace_of_mem_traceEdges",
    "branchOutcome_both_append_visited_edges",
    "branchOutcome_takenOnly_append_visited_edges",
    "branchOutcome_fallOnly_append_visited_edges",
    "filter_length_mono_of_imp",
    "visited_count_append_mono_bounded",
]

AXIOM_THEOREMS = [*se.AXIOM_THEOREMS, *NEW_THEOREMS]

# The wrapped data-length value: the deserializer
# advances data_len + 10240 (realloc headroom) past
# the account data, so 2^64 - 10240 wraps the advance
# to zero and the next slot starts right after the
# rent-epoch word.
WRAPPED_DATA_LEN = 2 ** 64 - 10240
COMPACT_ACCOUNTS = 680


def compact_buf(program_key, count):
    """Malformed compact serialization: `count`
    unsigned account slots of 96 bytes each (marker,
    flags, key, owner, lamports, wrapped data-length
    field, rent epoch), then instruction data "hi"
    and the program id. A well-formed serialization
    of this many accounts would be count * 10336
    bytes of slots; the wrapped length field makes
    each slot overlap the realloc headroom the
    deserializer skips."""
    out = bytearray(struct.pack("<Q", count))
    for i in range(count):
        out.append(0xFF)
        out.append(0)  # signer false
        out.append(1)  # writable
        out.append(0)  # executable false
        out += bytes(4)
        out += struct.pack("<I", i + 1) + bytes(28)
        out += bytes(32)  # owner
        out += struct.pack("<QQ", 1000000,
                           WRAPPED_DATA_LEN)
        out += struct.pack("<Q", 0)  # rent epoch
    out += struct.pack("<Q", 2) + b"hi" + program_key
    return bytes(out)


# (label, shape, data, account description). Shape
# "zero" is a well-formed zero-account serialization
# of the memo data; "compact" is compact_buf with
# COMPACT_ACCOUNTS slots and memo data "hi".
CASES = [
    ("zero-accounts-single-four-byte-lead",
     "zero", b"\xf0",
     "zero accounts; memo data is f0, a single "
     "four-byte UTF-8 lead byte"),
    ("zero-accounts-truncated-four-byte",
     "zero", b"\xf0\x99",
     "zero accounts; memo data is f0 99, a "
     "truncated four-byte UTF-8 sequence"),
    ("wrapped-datalen-compact-accounts-alloc-abort",
     "compact", b"hi",
     "680 compact unsigned account slots, each "
     "with account-data length field 2^64 - 10240 "
     "so the deserializer advance wraps to zero; "
     "memo data \"hi\""),
]

# Interpreter-only ring: the neighbouring compact
# counts on both sides of the decided shape (670
# reaches the other allocation-failure cleanup
# sites 973 / 974, which no decided execution
# visits; 690 is past the capacity cliff and fails
# the vector allocation up front with no new sites)
# and the replacement-character memo, which flips
# four one-sided conditional jumps (4295, 4334,
# 4456, 6895) without reaching a new site.
DIFFERENTIALS = [
    ("wrapped-datalen-compact-accounts-670",
     "compact", 670),
    ("wrapped-datalen-compact-accounts-690",
     "compact", 690),
    ("zero-accounts-replacement-char",
     "zero", "�".encode()),
]

LIMITS = [
    "proved is the Lean census restriction step "
    "(successor closure over trace edges, outcome "
    "classes under appending visited and edge lists, "
    "visited count monotone and bounded by the "
    "instruction-start count) plus kernel-decided "
    "facts: the siteCensus count list over the "
    "packed whole text, visited bitmap and jump-edge "
    "list of the seventy-seven decided executions, "
    "sitesBitmap of the visited list equalling that "
    "bitmap, and three further complete executions "
    "(two reaching previously unvisited "
    "conditional-jump successors, one malformed "
    "wrapped-data-length serialization aborting in "
    "the deserializer); whole-program model-to-ELF "
    "equivalence for the Memo acceptance rule is "
    "not proved -- seventy-seven kernel-decided "
    "inputs agreeing exactly does not prove it for "
    "any other input",
    "visited means visited by these seventy-seven "
    "executions and unvisited does not mean "
    "unreachable: the differential ring's 670-slot "
    "compact shape reaches pcs 973 / 974, which no "
    "decided execution visits, and no swept shape (all single memo "
    "bytes, sampled two-byte, UTF-8 lead / "
    "continuation / tail variants, valid codepoints "
    "and escapes, long memos, signer counts to 500, "
    "key shapes, account data lengths, lamports, "
    "rent epochs, flags, duplicate patterns, "
    "count / duplicate / instruction-length / "
    "account-data-length lies including wrap "
    "values, truncations, nonzero realloc pad, "
    "trailing bytes, second-slot mutations, compact "
    "overlapping slots) reached the unvisited 0xaf "
    "opcode sites 2985 / 2992 or a new abort site, "
    "and other account shapes, keys, memo contents "
    "and serializations may reach further sites, "
    "branch outcomes and syscall sites; statically "
    "no visited pc is an ancestor of 2985 and the "
    "entry pc is not one either, which is a "
    "statement about the static graph (indirect "
    "calls aside), not a reachability proof",
    "only two of the ELF's 67 abort call sites "
    "(1832 panic handler, 1834 allocation failure) "
    "and all five sol_log_ sites are visited by the "
    "seventy-seven executions; the remaining abort "
    "sites are unvisited, not proved unreachable, "
    "and no theorem here states that every "
    "reachable abort or log site behaves as "
    "modelled; the decided compact shape reaches "
    "new allocation-failure cleanup sites "
    "(991 / 992 / 1075 / 1076) but aborts at the "
    "already-visited 1834",
    "the wrapped-data-length case is a malformed "
    "serialization a real runtime never presents: "
    "the runtime writes each account-data length "
    "itself, so no validator transaction carries "
    "2^64 - 10240 there or 680 overlapping slots, "
    "and nothing here claims Agave agreement for "
    "these bytes; the acceptance model (no signers, "
    "valid memo \"hi\") accepts while the ELF "
    "aborts in the deserializer, recorded per case "
    "(agree false), a statement about the model's "
    "stated input domain, not about well-formed "
    "inputs",
    "the visited and edge unions are Python set "
    "arithmetic over the traces in the checked-in "
    "bridge receipts plus the three new cases, "
    "re-derived in tests, not one Lean theorem over "
    "seventy-seven traces; each prior trace is tied "
    "to its kernel-decided chunks before counting "
    "(trace sha256 re-derives, chunk steps cover "
    "the trace, every packed trace segment "
    "re-derives from its trace segment, and "
    "packTrace is proved injective at base 8192 "
    "above every pc), and the new cases' traces are "
    "decided chunk by chunk in this leg, but the "
    "union step itself is exercised, not "
    "kernel-decided; the earlier census receipts "
    "remain snapshots over their sixty-five, "
    "seventy-one and seventy-four executions and "
    "are not retroactively changed by this leg "
    "(this receipt is named in their later-receipt "
    "exclusions)",
    "the census decide is over literals: the packed "
    "whole text (Python-packed from the pinned "
    "fixture, hash-pinned, pages and packing "
    "re-derived in tests), the visited bitmap "
    "(kernel-decided to be sitesBitmap of the "
    "visited list, so its set bits are exactly that "
    "list by testBit_sitesBitmap) and the observed "
    "jump-edge list (515 distinct edges out of jump "
    "sites, of 3,560 distinct edges overall; the "
    "classification theorems tie an observed edge "
    "to trace adjacency when the edge list is a "
    "trace's traceEdges, but constructing the union "
    "edge list from seventy-seven traces is "
    "Python-side)",
    "branch outcome classes are over the observed "
    "edges of these executions: both means both "
    "successors were observed at least once across "
    "the seventy-seven traces, takenOnly / fallOnly "
    "mean only that successor was observed, "
    "noSuccessor would mean a visited jump site no "
    "trace continued from (none occurs); the "
    "movement from the seventy-four-execution "
    "census (both 132, taken only 48, fallthrough "
    "only 116, unvisited 333) to seventy-seven "
    "(both 135, taken only 45, fallthrough only "
    "116, unvisited 333) is Python-derived from "
    "the two unions and re-derived in tests; the "
    "restriction theorems state the direction such "
    "movement can take in general (one-sided can "
    "only stay or become both, both never "
    "regresses, visited count monotone and bounded "
    "by 7024), not these concrete counts",
    "the three new executions each pin one shape: "
    "a single four-byte lead (f0), a truncated "
    "four-byte sequence (f0 99) and 680 compact "
    "wrapped-data-length slots; neighbouring "
    "shapes (670 and 690 compact slots, the "
    "replacement-character memo flipping four "
    "one-sided jumps with no new site) are "
    "interpreter-exercised only, and no theorem "
    "here states UTF-8 validation, deserializer "
    "allocation behaviour or heap limits in "
    "general",
    "the opcode-level census is Python-derived "
    "from the decoded starts and re-derived in "
    "tests; the kernel-decided census is at "
    "instruction-kind level, not opcode level, and "
    "opcode 0xaf (sites 2985 / 2992) remains the "
    "one unvisited opcode",
    "each execution chunk, the census decide, the "
    "bitmap decide and the mutants run in their own "
    "Lean process in a bounded pool of two against "
    "a content-hash-keyed olean cache (a changed "
    "Sbpf.lean hash is never reused; no incremental "
    "chunk caching); the census decide runs as "
    "eight segment decides in one process joined "
    "by siteCensus_segments (the whole-list decide "
    "peaks above the memory ceiling and is "
    "OOM-killed); a fragment process killed "
    "silently (nonzero exit, no output -- an OOM "
    "kill, never a decide verdict, which always "
    "prints) is retried up to three attempts with "
    "the count recorded per chunk, boundary and "
    "mutant in the receipt; recorded seconds are "
    "wall time on the build machine, not a bound",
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


def _run_shape(loaded, program_key, shape, data,
               chunked=False):
    if shape == "zero":
        return ss._run_case(loaded, program_key,
                            (), (), data,
                            chunked=chunked,
                            accounts=[])
    if shape == "compact":
        return ss._run_case(
            loaded, program_key, (), (), data,
            chunked=chunked,
            buf_override=compact_buf(
                program_key, COMPACT_ACCOUNTS))
    raise ValueError(f"unknown shape {shape!r}")


def push_cases(elf):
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


def abort_cases(elf):
    return push_cases(elf)


def prior_cases(receipts_dir=sc.RECEIPTS):
    """Every previously kernel-decided case: all
    bridge receipts except this leg's own (the site
    census, deserialization, census-push and
    serialized-entry receipts included), each trace
    tied to its decided chunks."""
    return sc.prior_cases(
        receipts_dir,
        exclude={OWN_RECEIPT,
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


def differentials(elf, census):
    loaded = wt.whole_text(elf)["_loaded"]
    program_key = chain.b58decode(mb.MEMO_PROGRAM_ID)
    visited = set(census["visited_sites"])
    rows = []
    for label, shape, arg in DIFFERENTIALS:
        if shape == "compact":
            row = ss._run_case(
                loaded, program_key, (), (), b"hi",
                buf_override=compact_buf(program_key,
                                         arg))
            shape_desc = (
                f"{arg} compact unsigned account "
                "slots with wrapped data-length "
                "fields; memo data \"hi\"")
        else:
            row = ss._run_case(loaded, program_key,
                               (), (), arg,
                               accounts=[])
            shape_desc = (
                "zero accounts; memo data is the "
                "replacement character U+FFFD "
                "(ef bf bd)")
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


def _proved(cases, data, kernel):
    c = data
    cond = c["conditional_jump_outcomes"]
    ja = c["ja_outcomes"]
    call = c["call_rows"]
    before = c["prior_census"]
    bcond = before["conditional_jump_outcomes"]
    proved = [
        "mem_trace_of_mem_traceEdges: both endpoints "
        "of an observed trace edge are visited sites "
        "of that trace, so an observed successor of a "
        "visited jump is itself visited (successor "
        "closure, semantics model)",
        "branchOutcome_both_append_visited_edges / "
        "branchOutcome_takenOnly_append_visited_edges "
        "/ branchOutcome_fallOnly_append_visited_"
        "edges: appending executions on both axes "
        "(visited list and edge list grow together) "
        "never regresses a both-successors outcome, "
        "and a one-sided outcome can only stay "
        "one-sided or become both, never flip to the "
        "other side, noSuccessor or unvisited "
        "(semantics model)",
        "visited_count_append_mono_bounded (via "
        "filter_length_mono_of_imp): the visited "
        "count over the decoded instruction starts "
        "is monotone as the visited list appends and "
        "bounded by the instruction-start count "
        "(7024 for the pinned text) (semantics "
        "model)",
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
    diffs = differentials(elf, data)
    kernel = ss.kernel_check(elf, whole, cases)
    overlay = sm.overlay_kernel_check(cases)
    census_kernel = sc.census_kernel_check(
        elf, data, generator="sbpf_census_abort.py")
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
    # The two well-formed UTF-8 cases agree with the
    # acceptance model; the malformed compact case
    # disagrees by design (model accepts, ELF aborts
    # in the deserializer).
    agree_pattern = [case["agree"] for case in cases] \
        == [True, True, False]
    proved = _proved(cases, data, kernel) if (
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
        "kind": "memo-census-abort",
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
                       "restriction step (successor "
                       "closure, outcome classes "
                       "under appending executions, "
                       "visited count monotone and "
                       "bounded) plus kernel-decided "
                       "facts: the siteCensus count "
                       "list over the packed whole "
                       "text, visited bitmap and "
                       "jump-edge list of the "
                       "seventy-seven decided "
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
            + "; chunk-boundary overlay mutants "
            "(none: each new case is a single chunk, "
            "so there is no boundary to compact): "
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
        "# Memo census / abort push over the "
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
        description="Build the Memo census / abort "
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
