"""The checker verdict against the actual
execution outcome, composed into
BridgeDistance, three further Memo executions
kernel decided across the execution code
values, census re-decided over 206
executions.

Iteration 76 proved the class-code checker
sound and complete against semantic
conditions on a pc list and an abstract halt
value (31 succeeding, 172 unique-witness and
0 residual over 203 decided traces). This leg
replaces that abstract value with the outcome
of the execution itself: the execution code
is the checker run on the trace the
fuel-bounded execution generates and the halt
checker value of that same execution, and it
equals the outcome code of the trace against
the outcome class of the fuel-bounded run
(trichotomyExecCode_eq_outcome). Code 0 is
exactly succeeding (no pc 46 to pc 0 edge,
not residual) and terminal, code 1 exactly
failing with a unique witness first entering
pc 0 from pc 46 and terminal, code 2 exactly
residual and terminal, and code 3 exactly
still running within the fuel, whatever the
class (trichotomyOutcomeOk_eq_zero_iff,
trichotomyOutcomeOk_eq_one_iff,
trichotomyOutcomeOk_eq_two_iff,
trichotomyOutcomeOk_eq_three_iff, all four in
trichotomyOutcomeOk_sound_complete and on
the execution in
trichotomyExecCode_sound_complete).
Terminal is halted or faulted together: the
code does not distinguish a halt by exit
from a fault, abort included
(trichotomyOutcomeOk_halted_eq_fault,
trichotomyOutcomeOk_examples), and over the
decided executions both observed codes occur
with every halt kind, so no finer outcome
claim is made. Under a span containing 282
with no boundary hypothesis the execution
code reads 0 / 1 / 2 / 3 exactly as
succeeding-and-terminal, failing
unique-witness-and-terminal, residual
failing-and-terminal, and still running
(serEntry_trichotomyExecCode_of_span),
composed into BridgeDistance as the exactly
stated remainder
(serEntry_bridge_distance_trichotomy_class_
exec), the code stable under every larger
fuel once terminal.

Over the decided set every one of the 206
traces reaches pc 7232, 174 reach pc 0 as
well, and the trace minima are 0 (174
cases), 2 (five), 62 (two) or 282
(twenty-five). So 32 decided traces code 0
in the succeeding class, first-zero none,
no pc 46 visit, no edge and no witness
candidate, the computed slice proper for
all 32 and starting exactly at the entry pc
for the twenty-five; 174 code 1 in the
unique-witness class, each with exactly one
witness candidate, first entry into pc 0
from pc 46 (248 pc 46 visits and 248 edge
occurrences, the edge occurring more than
once in 69 traces without a second witness
candidate); and 0 code 2 residual and 0
code 3 still running, so codes 2 and 3 are
proved as classes, not observed on a decided
Memo trace. Every decided execution is
terminal within its fuel (137 halt by exit,
47 abort, 22 fault, Python-derived from the
decided receipts), so the outcome class is
halted on 137, fault on 69 (abort and fault
together) and running on 0, and the
execution code equals the class code on all
206. The cross-tabulation is code 0 with
exit 4, abort 8 and fault 20, and code 1
with exit 133, abort 39 and fault 2:
neither observed code determines the
terminal kind, exactly as
trichotomyOutcomeOk_halted_eq_fault states
in the model. The semantic conditions
recount the same 32 / 174 / 0 / 0,
Python-derived from the decided traces and
re-derived in tests, not kernel-decided as
206 separate trace facts. Which class or
outcome an unrun input falls in, whether an
unrun execution is terminal within a given
fuel, and which terminal kind a code came
from, are not claimed. The callx register
check is discharged only over the decided
executions observed edges (10 of 37 callx
sites visited, 27 unvisited, unvisited is
not unreachable), opcode 0xaf at 2985 /
2992 and 65 of 67 abort sites stay unvisited
by decided executions. This is the model
against itself; it does not prove the model
matches the ELF, the interpreter or Agave on
any input. Whole program equivalence is not
proved. Agreement with Agave is not claimed.

Differential search for this leg targeted
the execution code values on both sides,
then the 27 unvisited callx sites, the 0xaf
sites 2985 / 2992 and a new abort site,
against the 203-execution visited union: the
one-account truncations (9,100 and 9,200
bytes faulting at code 0, 10,360 and 10,361
halting by exit at code 1 after taking the
edge twice), the third-account duplicate
marker neighbours (116 and 117 aborting at
code 1), the two-account truncation to
20,683 bytes faulting code 0, the duplicate
marker 117 aborting code 1, the
three-account truncation to 31,020 bytes
faulting code 0, plus the all-signer family
recorded below. No shape swept reached an
unvisited callx site, the 0xaf sites, or a
new abort site. The all-signer family stays
interpreter-only: the 150 case of iteration
60 (578,187 steps, new sites 636 / 642 / 643
/ 644, abort at the known site 1834) is
recorded below as an interpreter-only
differential, not kernel decided, so the
census over decided executions does not
move; unvisited does not mean unreachable,
and those four sites are known reachable in
the interpreter at that shape. The three
cases decided here span the execution code
values, one faulting at code 0, one aborting
at code 1 and one halting by exit at code 1
after taking the edge twice, none residual,
none still running and none visiting a new
site:

  signer-truncated-9200
              one signing account;
              serialized input truncated
              to 9,200 bytes: faults on an
              unmapped read at pc 1034,
              trace minimum 282, class
              code 0, execution code 0 by
              fault, no pc 46 visit and
              no edge, model disagrees.
  third-account-duplicate-marker-117
              three accounts (first
              signing); third account
              duplicate marker rewritten
              0xff -> 117: takes the pc 46
              to pc 0 edge once (first
              hitting index 4310, witness
              4309) and aborts, trace
              minimum 0, class code 1,
              execution code 1 by abort,
              exactly one witness
              candidate, not residual,
              model disagrees.
  signer-truncated-10360
              one signing account;
              serialized input truncated
              to 10,360 bytes: takes the
              pc 46 to pc 0 edge twice
              (first hitting index 13144,
              witness 13143) and halts by
              exit, trace minimum 0,
              class code 1, execution
              code 1 by exit, exactly one
              witness candidate, not
              residual, model agrees.

Census over 206 executions (203 prior + 3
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
check at pc 7232 and at the entry pc 282,
the checker and span boolean at the
boundary and at the proper computed slice,
the minimal end and minimality boolean at
the decided spans and the failing-hi span,
the hull base / end / width and the span
and minimality booleans at the hull, the
computed pair and the minimality and span
booleans at the computed pair at the
decided spans and the failing-hi span, the
composed width-equals-span-width,
base-equals-entry and end-in-failing-sites
values at those spans, the entry values at
the decided minima 0, 2, 62 and 282, the
span-start checker, first-zero, succeeding
/ failing class, pc 46 edge, failing-edge
checker / witness / first-edge,
witness-index candidate, residual checker,
succeeding no-edge halt checker, trichotomy
class code / halt code values, class code /
halt code equality values, class-code
checker values and outcome code values
(execution code against halted, fault and
running outcome classes on concrete pc
lists) including the [282, 7, 0]
counterexample, the [282, 0, 46, 0] near
miss, the second-edge list, the [0]
head-entry list and the not-halted [282]
list, and over the visited list, the pc 46
callImm opcode and immediate, pc 323 in the
failing sites, the failing sites inside the
computed entry slice counted, visited
extremes) with its mutants rejected. The
prior set is every bridge receipt except
this leg own, each trace tied to its
decided chunks before counting. The union
is Python set arithmetic, re-derived in
tests, not one Lean theorem over 206
traces.
"""



import hashlib
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import itertools  # noqa: E402

import chain  # noqa: E402
import memo_bridge as mb  # noqa: E402
import proofseat  # noqa: E402
import sbpf as _sbpf  # noqa: E402
import sbpf_guard_decode as gd  # noqa: E402
import sbpf_signed as ss  # noqa: E402
import sbpf_signer_matrix as sm  # noqa: E402
import sbpf_site_census as sc  # noqa: E402
import sbpf_slice  # noqa: E402
import sbpf_slice_guard_classcheck as gclasscheck  # noqa: E402
import sbpf_whole_text as wt  # noqa: E402
import validator  # noqa: E402

FIXTURE = ss.FIXTURE
OWN_RECEIPT = ("memo-slice-guard-"
               "classexec-2026-12-31.json")

NEW_THEOREMS = [
    "trichotomyOutcomeOk_eq_zero_iff",
    "trichotomyOutcomeOk_eq_one_iff",
    "trichotomyOutcomeOk_eq_two_iff",
    "trichotomyOutcomeOk_eq_three_iff",
    "trichotomyOutcomeOk_halted_eq_fault",
    "trichotomyOutcomeOk_sound_complete",
    "trichotomyOutcomeOk_examples",
    "trichotomyExecCode_eq_outcome",
    "trichotomyExecCode_sound_complete",
    "serEntry_trichotomyExecCode_of_span",
    "serEntry_bridge_distance_"
    "trichotomy_class_exec",
]

AXIOM_THEOREMS = [*gclasscheck.AXIOM_THEOREMS,
                  *NEW_THEOREMS]


# (label, shape, data, account description).
# "trunc9200" truncates the one-account
# serialization to 9,200 bytes (class code
# 0, fault terminal, no edge);
# "dupmarkerthird117" rewrites the third
# account duplicate marker 0xff -> 117
# (class code 1, abort terminal, edge taken
# once); "trunc10360" truncates the
# one-account serialization to 10,360 bytes
# (class code 1, exit terminal, edge taken
# twice) (see _run_shape). The differential
# shapes are the neighbouring truncations
# (one-account 9,100 and 10,361), third-
# account duplicate marker 116, the
# two-account truncation to 20,683 bytes,
# duplicate marker 117 and the three-account
# truncation to 31,020 bytes, plus the 150
# all-signer near-zero-key shape that
# reaches new sites 636 / 642 / 643 / 644
# in the interpreter only (578,187 steps,
# not kernel decided in this leg).
CASES = [
    ("signer-truncated-9200",
     "trunc9200", b"hi",
     "one signing account; serialized "
     "input truncated to 9200 bytes, memo "
     "data \"hi\""),
    ("third-account-duplicate-marker-117",
     "dupmarkerthird117", b"hi",
     "three accounts (first signing); third "
     "account duplicate marker rewritten "
     "0xff -> 117, memo data \"hi\""),
    ("signer-truncated-10360",
     "trunc10360", b"hi",
     "one signing account; serialized "
     "input truncated to 10360 bytes, memo "
     "data \"hi\""),
]

# Interpreter-only ring: neighbouring shapes
# (one-account truncations to 9,100 and
# 10,361 bytes, third-account duplicate
# marker 116, two-account truncation to
# 20,683 bytes, duplicate marker 117,
# three-account truncation to 31,020
# bytes), none reaching a new site, an
# unvisited callx site, 0xaf or a new abort
# site, plus the 150 all-signer near-zero-
# key shape reaching new sites 636 / 642 /
# 643 / 644 and aborting at the known site
# 1834, interpreter-exercised only at
# 578,187 steps and not kernel decided.
DIFFERENTIALS = [
    ("signer-truncated-9100",
     "trunc9100", b"hi",
     "one signing account; serialized "
     "input truncated to 9100 bytes; faults "
     "before the pc 46 to pc 0 edge"),
    ("third-account-duplicate-marker-116",
     "dupmarkerthird116", b"hi",
     "three accounts (first signing); third "
     "account duplicate marker rewritten "
     "0xff -> 116"),
    ("signer-truncated-10361",
     "trunc10361", b"hi",
     "one signing account; serialized "
     "input truncated to 10361 bytes; halts "
     "by exit after taking the pc 46 to "
     "pc 0 edge twice"),
    ("two-accounts-truncated-20683",
     "twotrunc20683", b"hi",
     "two accounts (first signing); "
     "serialized input truncated to 20683 "
     "bytes; faults before the pc 46 to "
     "pc 0 edge"),
    ("second-account-duplicate-marker-117",
     "dupmarker117", b"hi",
     "two accounts (first signing); second "
     "account duplicate marker rewritten "
     "0xff -> 117"),
    ("three-accounts-truncated-31020",
     "threetrunc31020", b"hi",
     "three accounts (first signing); "
     "serialized input truncated to 31020 "
     "bytes; faults before the pc 46 to "
     "pc 0 edge"),
    ("all-signer-150-near-zero-keys",
     "allsigner150", b"hi",
     "150 accounts, all signing, keys near "
     "zero (last two bytes counting up); memo "
     "data \"hi\"; interpreter-only, reaches "
     "new sites 636 / 642 / 643 / 644"),
]

AGREE_PATTERN = [False, False, True]

LIMITS = [
    "proved is the Lean checker verdict "
    "against the actual execution outcome "
    "in BridgeDistance "
    "(trichotomyOutcomeOk_eq_zero_iff: "
    "outcome code 0 exactly no pc 46 to "
    "pc 0 edge, not residual and terminal; "
    "trichotomyOutcomeOk_eq_one_iff: code "
    "1 exactly failing unique-witness "
    "first entry into pc 0 from pc 46 and "
    "terminal; trichotomyOutcomeOk_eq_two_"
    "iff: code 2 exactly residual and "
    "terminal; trichotomyOutcomeOk_eq_"
    "three_iff: code 3 exactly still "
    "running; trichotomyOutcomeOk_halted_"
    "eq_fault: halted and fault give the "
    "same code on every pc list, so the "
    "terminal kind is not determined; "
    "trichotomyOutcomeOk_sound_complete "
    "and trichotomyOutcomeOk_examples; "
    "trichotomyExecCode_eq_outcome: the "
    "execution code, the checker on the "
    "generated trace against the halt "
    "checker value of the same execution, "
    "equals the outcome code of the trace "
    "against the outcome class of the "
    "fuel-bounded run; "
    "trichotomyExecCode_sound_complete: "
    "codes 0 / 1 / 2 / 3 exactly "
    "succeeding-and-terminal, failing "
    "unique-witness-and-terminal, "
    "residual-and-terminal and still "
    "running on the execution itself; "
    "serEntry_trichotomyExecCode_of_span: "
    "under a span containing 282 with no "
    "boundary hypothesis those readings "
    "against the span classes; "
    "serEntry_bridge_distance_"
    "trichotomy_class_exec: "
    "BridgeDistance at entry 282 with "
    "that execution characterization and "
    "the code stable under every larger "
    "fuel once terminal, as the exactly "
    "stated remainder; which class or "
    "outcome an input not run falls in, "
    "whether an unrun execution is "
    "terminal within a given fuel, and "
    "which terminal kind a code came "
    "from, are not claimed), on top of "
    "the iteration 76 class-code checker "
    "soundness and completeness",
    "the decided traces recounted by the "
    "execution code over the two hundred "
    "six decided executions, Python-"
    "derived from the decided traces and "
    "receipts and re-derived in tests, "
    "not kernel-decided as 206 separate "
    "trace facts: execution code 0 and "
    "succeeding and terminal on 32 "
    "(five at minimum 2 and two at 62 "
    "below the entry pc, twenty-five at "
    "minimum 282 at the entry pc, "
    "first-zero none, no pc 46 visit, no "
    "edge, no witness candidate; exit 4, "
    "abort 8, fault 20), execution code "
    "1 and failing unique-witness "
    "first-entry-from-46 and terminal on "
    "174 (minimum 0, pc 0 traced, each "
    "with exactly one witness candidate "
    "index, pc 46 visited only by failing "
    "traces with every visit stepping to "
    "pc 0 (248 visits and 248 edge "
    "occurrences, the edge occurring more "
    "than once in 69 traces without a "
    "second witness candidate); exit "
    "133, abort 39, fault 2), execution "
    "code 2 and residual and terminal on "
    "0, execution code 3 and still "
    "running on 0; every decided "
    "execution is terminal within its "
    "fuel (137 halt by exit, 47 abort, "
    "22 fault), so the outcome class is "
    "halted on 137, fault on 69 and "
    "running on 0 and the execution code "
    "equals the class code on all 206; "
    "neither observed code determines "
    "the terminal kind, both occurring "
    "with exit, abort and fault; pc 46 "
    "is a callImm slot with immediate "
    "-47, kernel-decided in the "
    "remainder fragment, so the observed "
    "first entry into pc 0 is the call "
    "at 46 + 1 - 47 = 0; the predecessor "
    "pc is named per trace in the "
    "theorems and fixed at 46 only over "
    "the decided set",
    "proved is the Lean class-code checker "
    "soundness and completeness in "
    "BridgeDistance "
    "(trichotomyClassOk_eq_zero_iff_noEdge_"
    "not_residual: code 0 exactly no pc 46 "
    "to pc 0 edge and not residual, no edge "
    "alone not sufficing on [282, 7, 0]; "
    "trichotomyClassOk_eq_one_iff_failing_"
    "unique_firstZero: code 1 exactly "
    "failing with a unique witness and "
    "first entry into pc 0 from pc 46, the "
    "edge alone not sufficing on "
    "[282, 0, 46, 0]; trichotomyClassOk_eq_"
    "two_iff_otherwise: code 2 exactly "
    "neither succeeding nor unique-witness, "
    "the otherwise residual case; "
    "trichotomyClassHaltOk_eq_zero_iff_"
    "noEdge_halt_not_residual, "
    "trichotomyClassHaltOk_eq_one_iff_"
    "failing_unique_firstZero_halt and "
    "trichotomyClassHaltOk_eq_two_iff_"
    "residual_halt: halt codes 0 / 1 / 2 "
    "exactly those semantic conditions and "
    "halted; trichotomyClassHaltOk_sound_"
    "complete: all four halt code values "
    "exactly their semantic conditions, "
    "both directions, no fourth value; "
    "trichotomyClassCheck_examples; "
    "serEntry_trichotomyClassCheck_of_span: "
    "under a span containing 282 with no "
    "boundary hypothesis code 0 exactly "
    "succeeding, code 1 exactly failing "
    "with a unique witness, code 2 exactly "
    "failing residual, and the halt code "
    "against the halt checker value exactly "
    "succeeding-and-halted with no edge and "
    "not residual, failing unique-witness "
    "first-entry-from-46 and halted, "
    "residual failing and halted, and not "
    "halted; serEntry_bridge_distance_"
    "trichotomy_class_check: BridgeDistance "
    "at entry 282 with that checker "
    "characterization and the code stable "
    "under every larger fuel once halted, "
    "as the exactly stated remainder; "
    "which class an input not run falls in, "
    "and whether an unrun execution reaches "
    "the halt condition within a given "
    "fuel, are not claimed), on top of the "
    "iteration 75 class-code classifier "
    "characterization",
    "the decided traces recounted by the "
    "checker semantic conditions over the "
    "two hundred three decided executions, "
    "Python-derived from the decided traces "
    "and receipts and re-derived in tests, "
    "not kernel-decided as 203 separate "
    "trace facts: code 0 and no edge and "
    "not residual and halted on 31 "
    "succeeding (five at minimum 2 and two "
    "at 62 below the entry pc, twenty-four "
    "at minimum 282 at the entry pc, "
    "first-zero none, no pc 46 visit, no "
    "edge, no witness candidate), code 1 "
    "and failing unique-witness "
    "first-entry-from-46 and halted on 172 "
    "(minimum 0, pc 0 traced, each with "
    "exactly one witness candidate index, "
    "pc 46 visited only by failing traces "
    "with every visit stepping to pc 0 "
    "(245 visits and 245 edge occurrences, "
    "the edge occurring more than once in "
    "68 traces without a second witness "
    "candidate)), code 2 and residual and "
    "halted on 0, halt code 3 and not "
    "halted on 0; every decided execution "
    "is terminal within its fuel (136 halt "
    "by exit, 46 abort, 21 fault), so the "
    "halt code equals the class code on "
    "all 203; pc 46 is a callImm slot with "
    "immediate -47, kernel-decided in the "
    "remainder fragment, so the observed "
    "first entry into pc 0 is the call at "
    "46 + 1 - 47 = 0; the predecessor pc "
    "is named per trace in the theorems "
    "and fixed at 46 only over the decided "
    "set",
    "proved is the Lean trichotomy class-code "
    "classifier characterization in "
    "BridgeDistance "
    "(trichotomyClassOk_eq_iff_same_class: two "
    "pc lists have the same class code exactly "
    "when they agree on the succeeding value, "
    "unique-witness existence and the residual "
    "class, so the code is injective on "
    "classes, distinct classes never share a "
    "code and comparing two codes decides "
    "same class with no hypothesis; "
    "trichotomyClass_decidable: code equality "
    "decidable by evaluating both codes; "
    "spanStartSucceeding_decidable_of_class, "
    "failingWitnessExistsUnique_decidable_of_"
    "class and failingWithoutWitness_"
    "decidable_of_class: each class predicate "
    "decidable by evaluating the code against "
    "0, 1 and 2, with no search over witness "
    "indices; trichotomyClassHaltOk_eq_iff: "
    "two halt codes equal exactly when both "
    "sides are halted with equal class codes "
    "or both are not halted, so below 3 the "
    "halt code recovers class and halt value "
    "together while at 3 only not halted is "
    "recorded and the class is lost; "
    "trichotomyClass_decide_examples: "
    "succeeding lists share code 0, "
    "unique-witness lists share code 1 however "
    "often the edge occurs later, residual "
    "lists share code 2 with no edge and with "
    "a late edge, no code shared across "
    "classes, unhalted lists share halt code "
    "3 across classes; serEntry_"
    "trichotomyClass_decide_of_boundary_of_"
    "span: under a span containing 282 and "
    "the exact boundary hypothesis the trace "
    "code never 2, code 0 exactly succeeding, "
    "code 1 exactly failing with a unique "
    "witness, the trace code equal to the "
    "code of any pc list exactly when that "
    "list agrees with the trace on all three "
    "class predicates, and the halt code "
    "equality characterized the same way; "
    "serEntry_bridge_distance_trichotomy_"
    "class_decide: BridgeDistance at entry "
    "282 with that classifier characterization "
    "and a residual trace coding 2, sharing "
    "its code exactly with the residual "
    "lists, not succeeding, failing and "
    "violating the hypothesis, as the exactly "
    "stated remainder; which class an input "
    "not run falls in, and whether an unrun "
    "execution reaches the halt condition "
    "within a given fuel, are not claimed), on "
    "top of the iteration 74 trichotomy "
    "class-code characterization",
    "the decided traces recounted by class code "
    "equality over the two hundred decided "
    "executions, Python-derived from the "
    "decided traces and receipts and "
    "re-derived in tests, not kernel-decided "
    "as 200 separate trace facts or 40,000 "
    "pair facts: code 0 on 30 succeeding "
    "(five at minimum 2 and two at 62 below "
    "the entry pc, twenty-three at minimum "
    "282 at the entry pc, first-zero none, no "
    "pc 46 visit, no edge, no witness "
    "candidate), code 1 on 170 unique-witness "
    "failing (minimum 0, pc 0 traced, each "
    "with exactly one witness candidate "
    "index, first entry into pc 0 from pc 46, "
    "pc 46 visited only by failing traces "
    "with every visit stepping to pc 0 (242 "
    "visits and 242 edge occurrences, the "
    "edge occurring more than once in 67 "
    "traces without a second witness "
    "candidate)), and code 2 on 0 residual; "
    "ordered pairs of decided traces sharing "
    "a class code number 29,800 of 40,000 "
    "and differing on 10,200, code equality "
    "matching same-class on all 40,000 "
    "ordered pairs; every decided execution "
    "is terminal within its fuel (135 halt by "
    "exit, 45 abort, 20 fault), so the halt "
    "code equals the class code on all 200, "
    "halt code 3 occurs on none and halt "
    "code equality over decided pairs is "
    "exactly class code equality, and the "
    "boundary hypothesis (succeeding, or "
    "first entry from pc 46) holds for all "
    "200 decided traces, so over the decided "
    "set the code is never 2; pc 46 is a "
    "callImm slot with immediate -47, "
    "kernel-decided in the remainder "
    "fragment, so the observed first entry "
    "into pc 0 is the call at 46 + 1 - 47 "
    "= 0; the predecessor pc is named per "
    "trace in the theorems and fixed at 46 "
    "only over the decided set",
    "proved is the Lean trichotomy class-code "
    "characterization in BridgeDistance "
    "(trichotomyClassOk computing 0 succeeding, "
    "1 unique-witness, 2 residual, each value "
    "exact by trichotomyClassOk_eq_zero_iff, "
    "trichotomyClassOk_eq_one_iff and "
    "trichotomyClassOk_eq_two_iff, no fourth "
    "value by trichotomyClassOk_lt_three, so "
    "evaluating one Nat decides the class with "
    "no hypothesis, the residual [282, 7, 0] "
    "coding 2 with no edge and [282, 0, 46, 0] "
    "coding 2 with a late edge; "
    "trichotomyClassHaltOk folding the halt "
    "value in, 0 / 1 / 2 exactly that class and "
    "halted together and 3 exactly not halted "
    "by trichotomyClassHaltOk_eq_zero_iff, "
    "trichotomyClassHaltOk_eq_one_iff, "
    "trichotomyClassHaltOk_eq_two_iff and "
    "trichotomyClassHaltOk_eq_three_iff, no "
    "fifth value by trichotomyClassHaltOk_lt_"
    "four; trichotomyClass_examples; "
    "trichotomyClass_halt_stable: the code "
    "stable under every larger fuel once "
    "terminal; serEntry_trichotomyClass_of_"
    "boundary_of_span: under a span containing "
    "282 and the exact boundary hypothesis the "
    "code never 2, code 0 exactly succeeding "
    "and code 1 exactly failing with a unique "
    "witness; serEntry_bridge_distance_"
    "trichotomy_class: BridgeDistance at entry "
    "282 with that code characterization and a "
    "residual trace coding 2, not succeeding, "
    "failing and violating the hypothesis, as "
    "the exactly stated remainder; which class "
    "an input not run falls in, and whether an "
    "unrun execution reaches the halt condition "
    "within a given fuel, are not claimed), on "
    "top of the iteration 73 succeeding-class "
    "characterization",
    "the decided traces recounted by class code "
    "over the one hundred ninety-seven decided "
    "executions, Python-derived from the decided "
    "traces and receipts and re-derived in "
    "tests, not kernel-decided as 197 separate "
    "trace facts: code 0 on 29 succeeding "
    "(five at minimum 2 and two at 62 below the "
    "entry pc, twenty-two at minimum 282 at the "
    "entry pc, first-zero none, no pc 46 visit, "
    "no edge, no witness candidate), code 1 on "
    "168 unique-witness failing (minimum 0, pc "
    "0 traced, each with exactly one witness "
    "candidate index, first entry into pc 0 "
    "from pc 46, pc 46 visited only by failing "
    "traces with every visit stepping to pc 0 "
    "(239 visits and 239 edge occurrences, the "
    "edge occurring more than once in 66 traces "
    "without a second witness candidate)), and "
    "code 2 on 0 residual; every decided "
    "execution is terminal within its fuel (134 "
    "halt by exit, 44 abort, 19 fault), so the "
    "halt code equals the class code on all 197 "
    "and halt code 3 occurs on none, and the "
    "boundary hypothesis (succeeding, or first "
    "entry from pc 46) holds for all 197 decided "
    "traces, so over the decided set the code "
    "is never 2; pc 46 is a callImm slot with "
    "immediate -47, kernel-decided in the "
    "remainder fragment, so the observed first "
    "entry into pc 0 is the call at 46 + 1 - 47 "
    "= 0; the predecessor pc is named per trace "
    "in the theorems and fixed at 46 only over "
    "the decided set",
    "proved is the Lean succeeding-class "
    "characterization in BridgeDistance "
    "(succeeding_iff_noEdge_and_not_residual: "
    "succeeding exactly when there is no pc 46 "
    "to pc 0 edge and the list is not residual, "
    "no edge alone not sufficing on the "
    "residual [282, 7, 0]; HaltCondition and "
    "haltConditionOk_eq_true_iff and "
    "haltCondition_iff_halted_or_fault: the "
    "halt condition is the outcome terminal "
    "within the fuel, halted or faulted, "
    "decided by evaluating the outcome class; "
    "succeedingNoEdgeHaltOk_eq_true_iff_of_"
    "not_residual and succeedingNoEdgeHalt_"
    "decidable_of_not_residual: under not "
    "residual the checker, no edge and the "
    "halt value, is true exactly when "
    "succeeding and halted together, "
    "decidable by evaluating it; "
    "succeedingNoEdgeHalt_examples: each "
    "hypothesis needed, [282, 46, 0] halted "
    "failing on the edge, [282] not halted "
    "failing on the halt condition though "
    "succeeding, residual [282, 7, 0] halted "
    "passing the checker while failing; "
    "succeeding_halt_stable: once terminal "
    "within the fuel the succeeding and edge "
    "values are stable under every larger "
    "fuel; serEntry_spanStartSucceeding_and_"
    "halt_iff_checker_of_boundary_of_span and "
    "serEntry_spanStartSucceeding_and_halt_"
    "decidable_of_boundary_of_span: under a "
    "span containing 282 and the exact "
    "boundary hypothesis succeeding and the "
    "halt condition together exactly the "
    "checker value, decidable by evaluating "
    "it; serEntry_bridge_distance_succeeding_"
    "no_edge_halt: BridgeDistance at entry "
    "282 with that characterization, not "
    "residual and fuel stability under the "
    "boundary hypothesis, and a residual "
    "trace not succeeding, failing and "
    "violating the hypothesis, as the exactly "
    "stated remainder; that an unrun trace is "
    "not residual, which class an input not "
    "run falls in, and whether an unrun "
    "execution reaches the halt condition "
    "within a given fuel, are not claimed), "
    "on top of the iteration 72 residual "
    "characterization",
    "the decided traces recounted by the "
    "succeeding checker over the one hundred "
    "ninety-four decided executions, "
    "Python-derived from the decided traces "
    "and receipts and re-derived in tests, "
    "not kernel-decided as 194 separate trace "
    "facts: 28 succeeding (five at minimum 2 "
    "and two at 62 below the entry pc, "
    "twenty-one at minimum 282 at the entry "
    "pc, first-zero none, no pc 46 visit, no "
    "edge, no witness candidate, the computed "
    "slice proper for all 28 and starting "
    "exactly at the entry pc for the "
    "twenty-one), 166 unique-witness failing "
    "(minimum 0, pc 0 traced, each with "
    "exactly one witness candidate index, "
    "first entry into pc 0 from pc 46, pc 46 "
    "visited only by failing traces with "
    "every visit stepping to pc 0 (237 visits "
    "and 237 edge occurrences, the edge "
    "occurring more than once in 66 traces "
    "without a second witness candidate)), "
    "and 0 residual; every decided execution "
    "is terminal within its fuel (133 halt by "
    "exit, 43 abort, 18 fault), so the halt "
    "value is true for all 194, the succeeding "
    "checker true on exactly the 28 "
    "succeeding and false on the 166 failing, "
    "and the boundary hypothesis (succeeding, "
    "or first entry from pc 46) holds for all "
    "194 decided traces, so over the decided "
    "set succeeding and halted together hold "
    "exactly when there is no edge and the "
    "halt condition holds; pc 46 is a callImm "
    "slot with immediate -47, kernel-decided "
    "in the remainder fragment, so the "
    "observed first entry into pc 0 is the "
    "call at 46 + 1 - 47 = 0; the predecessor "
    "pc is named per trace in the theorems "
    "and fixed at 46 only over the decided "
    "set",
    "proved is the Lean residual-class "
    "characterization in BridgeDistance "
    "(FailingWithoutWitness naming pc 0 present "
    "with no witness index; "
    "failingWithoutWitnessOk_eq_true_iff and "
    "failingWithoutWitness_decidable: the "
    "boolean residual checker decides the "
    "residual class; witness_trichotomy: every "
    "pc list is exactly one of succeeding, "
    "unique-witness or residual; "
    "failingWithoutWitness_iff_firstZero: "
    "residual exactly when the first hitting "
    "index is index 0 or has a predecessor "
    "entry other than pc 46 and pc 0; "
    "boundary_iff_not_failingWithoutWitness: "
    "the boundary hypothesis (succeeding, or "
    "first entry into pc 0 from pc 46) is "
    "exactly not residual at the pc-list level; "
    "failingWithoutWitness_examples: [282, 7, "
    "0], [282, 0, 46, 0] and [0] residual, "
    "[282, 46, 0] and [282] not; "
    "serEntry_spanStartFailing_iff_"
                       "existsUnique_of_boundary_of_span: "
    "under a span containing 282 and the exact "
    "boundary hypothesis failing is exactly "
    "unique-witness existence; "
    "serEntry_bridge_distance_witness_residual: "
    "BridgeDistance at entry 282 with the "
    "trichotomy on every trace span, failing "
    "exactly unique-witness and not residual "
    "under that hypothesis, and a residual "
    "trace failing, violating the hypothesis "
    "and first entering pc 0 from a named "
    "predecessor other than 46 and 0, as the "
    "exactly stated remainder; that an unrun "
    "failing trace is not residual is not "
    "claimed, and which of the three classes an "
    "input not run falls in is not claimed), on "
    "top of the iteration 71 witness-uniqueness "
    "characterization",
    "the decided traces recounted by the "
    "trichotomy over the one hundred ninety-one "
    "decided executions, Python-derived from "
    "the decided traces and re-derived in "
    "tests, not kernel-decided as 191 separate "
    "trace facts: 26 succeeding (five at "
    "minimum 2 and two at 62 below the entry "
    "pc, nineteen at minimum 282 at the entry "
    "pc, first-zero none, checker false, "
    "witness none, first-edge none, no witness "
    "candidate index, the computed slice proper "
    "for all 26 and starting exactly at the "
    "entry pc for the nineteen, no pc 46 visit "
    "and no edge in any of the 26), 165 "
    "unique-witness failing (minimum 0, pc 0 "
    "traced, no proper satisfying slice "
    "containing 282, each with exactly one "
    "witness candidate index, the computed "
    "witness one before the first hitting "
    "index, first entry into pc 0 from pc 46 "
    "and first edge occurrence at that index, "
    "pc 46 visited only by failing traces with "
    "every visit stepping to pc 0 (236 visits "
    "and 236 edge occurrences, the edge "
    "occurring more than once in 66 traces "
    "without a second witness candidate)), and "
    "0 residual; the boundary hypothesis "
    "(succeeding, or first entry from pc 46) "
    "holds for all 191 decided traces, so over "
    "the decided set failing holds exactly when "
    "a unique witness index exists; pc 46 is a "
    "callImm slot with immediate -47, "
    "kernel-decided in the remainder fragment, "
    "so the observed first entry into pc 0 is "
    "the call at 46 + 1 - 47 = 0; the "
    "predecessor pc is named per trace in the "
    "theorems and fixed at 46 only over the "
    "decided set",
    "proved is the Lean witness-uniqueness "
    "characterization in BridgeDistance "
    "(FailingWitnessIndex naming the first "
    "index entering pc 0 via the pc 46 to "
    "pc 0 edge; failingWitnessIndex_unique: "
    "two such indices are equal, however "
    "often the edge occurs later; "
    "failingWitnessIndex_no_earlier_edge: no "
    "edge occurrence before the witness "
    "index; failingWitnessIndexOk_eq_true_"
    "iff and failingWitnessIndex_decidable: "
    "the boolean candidate checker decides "
    "the predicate at a named index; "
    "failingEdge46To0Witness_eq_some_iff: "
    "the computed witness is some k exactly "
    "at the witness indices; "
    "failingEdge46To0Ok_eq_true_iff_"
    "existsUnique and failingWitness_"
    "existsUnique_decidable: the checker "
    "true exactly when a unique witness "
    "index exists, decidable by evaluating "
    "the checker; failingEdge46To0Witness_"
    "eq_none_iff and failingEdge46To0Ok_eq_"
    "false_iff_no_witness: witness none and "
    "checker false exactly when no witness "
    "index exists; failingWitnessIndex_of_"
    "firstZero and failingEdge46To0Witness_"
    "eq_some_of_firstZero: any first-entry "
    "candidate is the witness index and the "
    "computed witness, no first-edge "
    "hypothesis needed; "
    "spanStartSucceedingOk_true_imp_"
    "no_witness: a succeeding list has "
    "witness none, checker false, "
    "first-zero none and no witness index; "
    "failingWitnessIndex_second_edge: on "
    "[282, 46, 0, 46, 0] index 1 is the "
    "witness index and the second edge "
    "occurrence at index 3 is not; "
    "failingWitnessIndex_near_miss: [282, "
    "0, 46, 0] carries the edge but no "
    "witness index; serEntry_spanStart"
    "Failing_iff_checker_of_boundary_of_"
    "span and serEntry_spanStartFailing_"
    "decidable_of_boundary_of_span: under "
    "a span containing 282 and the exact "
    "boundary hypothesis failing is exactly "
    "the checker value, decidable by "
    "evaluating it; serEntry_bridge_"
    "distance_witness_unique: "
    "BridgeDistance at entry 282 with every "
    "failing trace under that hypothesis "
    "having a unique first index entering "
    "pc 0 via 46 to 0 with a running step "
    "there strictly before the terminal "
    "step, and a succeeding trace having "
    "no witness, as the exactly stated "
    "remainder; that an unrun failing trace "
    "enters pc 0 from pc 46 is not claimed, "
    "and which class an input not run falls "
    "in is not claimed), on top of the "
    "iteration 70 failing-edge "
    "characterization ",
    "the decided traces recounted by "
    "witness uniqueness over the one "
    "hundred eighty-eight decided "
    "executions, Python-derived from the "
    "decided traces and re-derived in "
    "tests, not kernel-decided as 188 "
    "separate trace facts: 163 of the 188 "
    "traces are in the failing class "
    "(minimum 0, pc 0 traced, no proper "
    "satisfying slice containing 282), "
    "each with exactly one witness "
    "candidate index, the computed witness "
    "one before the first hitting index, "
    "first entry into pc 0 from pc 46 and "
    "first edge occurrence at that index, "
    "pc 46 visited only by failing traces "
    "with every visit stepping to pc 0 "
    "(233 visits and 233 edge occurrences, "
    "the edge occurring more than once in "
    "some traces without a second witness "
    "candidate), and 25 are in the "
    "succeeding class (five at minimum 2 "
    "and two at 62 below the entry pc, "
    "eighteen at minimum 282 at the entry "
    "pc, first-zero none, checker false, "
    "witness none, first-edge none, no "
    "witness candidate index, the computed "
    "slice proper for all 25 and starting "
    "exactly at the entry pc for the "
    "eighteen, no pc 46 visit and no edge "
    "in any of the 25); the boundary "
    "hypothesis (succeeding, or first "
    "entry from pc 46) holds for all 188 "
    "decided traces, so over the decided "
    "set failing holds exactly when the "
    "checker is true and exactly when a "
    "unique witness index exists; pc 46 is "
    "a callImm slot with immediate -47, "
    "kernel-decided in the remainder "
    "fragment, so the observed first entry "
    "into pc 0 is the call at 46 + 1 - 47 "
    "= 0; the predecessor pc is named per "
    "trace in the theorems and fixed at 46 "
    "only over the decided set ",
    "proved is the Lean failing-edge "
    "characterization in BridgeDistance "
    "(firstEdge46To0_eq_some_iff: the "
    "computed first edge occurrence is some k "
    "exactly when entry pc 46 at k, entry "
    "pc 0 at k + 1 and no earlier adjacent "
    "46, 0 pair; firstEdge46To0_unique: that "
    "index is unique; firstEdge46To0_eq_none_"
    "iff: none exactly when no adjacent pair "
    "occurs, equivalently the edge boolean "
    "false; failingEdge46To0Ok_eq_true_iff: "
    "the boolean checker true exactly with "
    "the exact witness unpacked, first "
    "hitting index k + 1, first edge at k, "
    "every earlier entry nonzero, no earlier "
    "edge occurrence and the edge in the "
    "trace edges; failingEdge46To0Witness_"
    "unique: the witness index is unique; "
    "firstZeroFrom46Ok_iff_failingEdge46To0Ok: "
    "the checker true exactly when the first "
    "entry into pc 0 is from pc 46; "
    "failingEdge46To0Ok_true_imp and "
    "spanStartSucceedingOk_true_imp_"
    "failingEdge_false: checker true implies "
    "the failing class, edge and first-entry "
    "values, and a succeeding list has "
    "checker false and first-edge none; "
    "failing_without_edge_counterexample: "
    "[282, 7, 0] is failing with no edge, so "
    "the boundary hypothesis cannot be "
    "dropped at the pc-list level; "
    "traceFuel_succ_entry_running: adjacent "
    "trace entries are a running step, never "
    "the halting or faulting step; "
    "failingEdge46To0Ok_traceFuel_before_"
    "terminal: the checker on a trace gives "
    "the unique witness with a running step "
    "from pc 46 to pc 0 strictly before the "
    "terminal step when the execution halts "
    "or faults within the fuel; "
    "serEntry_spanStartFailingFrom46_iff_"
    "failingEdge and serEntry_spanStart"
    "FailingFrom46_iff_checker_of_span and "
    "serEntry_spanStartFailingFrom46_"
    "decidable_of_span: under a span "
    "containing 282 the failing-from-46 "
    "class is exactly the checker value, "
    "decidable by evaluating the checker; "
    "serEntry_bridge_distance_failing_edge: "
    "BridgeDistance at entry 282 with, under "
    "the exact boundary hypothesis that the "
    "trace is succeeding or first enters "
    "pc 0 from pc 46, failing exactly when "
    "the checker is true, that is exactly "
    "when the edge is taken before the halt "
    "or fault, as the exactly stated "
    "remainder; that an unrun failing trace "
    "enters pc 0 from pc 46 is not claimed, "
    "and which class an input not run falls "
    "in is not claimed), on top of the "
    "iteration 69 edge characterization ",
    "the decided traces recounted by the "
    "checker over the one hundred "
    "eighty-five decided executions, "
    "Python-derived from the "
    "decided traces and re-derived in tests, "
    "not kernel-decided as 185 separate "
    "trace facts: 161 of the 185 traces are "
    "in the failing class (minimum 0, pc 0 "
    "traced, no proper satisfying slice "
    "containing 282), each with checker "
    "true, first entry into pc 0 from pc 46 "
    "and first edge occurrence at the "
    "witness index one before the first "
    "hitting index, pc 46 visited only by "
    "failing traces with every visit "
    "stepping to pc 0 (230 visits and 230 "
    "edge occurrences), and 24 are in the "
    "succeeding class (five at minimum 2 "
    "and two at 62 below the entry pc, "
    "seventeen at minimum 282 at the entry "
    "pc, first-zero none, checker false, "
    "first-edge none, the computed slice "
    "proper for all 24 and starting exactly "
    "at the entry pc for the seventeen, no "
    "pc 46 visit and no edge in any of the "
    "24); the boundary hypothesis "
    "(succeeding, or first entry from "
    "pc 46) holds for all 185 decided "
    "traces, so over the decided set failing "
    "holds exactly when the checker is "
    "true; pc 46 is a callImm slot with "
    "immediate -47, kernel-decided in the "
    "remainder fragment, so the observed "
    "first entry into pc 0 is the call at "
    "46 + 1 - 47 = 0; the predecessor pc is "
    "named per trace in the theorems and "
    "fixed at 46 only over the decided set ",
    "proved is the Lean pc 46 to pc 0 edge "
    "characterization in BridgeDistance "
    "(relPc_46_neg47: the relative target of the "
    "call at pc 46 with immediate -47 is pc 0; "
    "step_callImm_46_to_0_of_depth_lt: a "
    "non-syscall callImm step at pc 46 below "
    "maxCallDepth runs to pc 0 with a fresh "
    "return-47 frame on the old stack; "
    "step_callImm_46_callDepth_of_depth_ge: at or "
    "past the depth boundary it faults callDepth "
    "in place and the edge is not taken; "
    "step_callImm_46_cases: those are the only "
    "two cases and the depth decides; "
    "traceFuel_edge46To0_of_depth_lt: with two "
    "fuel units the trace carries the edge; "
    "edge46To0Ok_eq_true_iff: the edge boolean "
    "true exactly when the pc list splits around "
    "an adjacent 46, 0 pair; "
    "firstZeroFrom46Ok_eq_true_iff: the "
    "first-entry boolean true exactly when the "
    "first hitting index of pc 0 is a successor "
    "index with predecessor entry pc 46, every "
    "earlier entry nonzero and the edge in the "
    "trace edges; firstZeroFrom46Ok_true_imp: "
    "that implies the failing class value and the "
    "edge value; "
    "spanStartSucceedingOk_true_imp_edge_false: a "
    "succeeding list has both edge values false; "
    "serEntry_spanStartFailingFrom46_iff: the "
    "failing-from-46 class exactly the failing "
    "class plus the boolean; "
    "serEntry_spanStartSucceeding_split_of_span: "
    "a succeeding trace splits exactly "
    "below-entry or at-entry, computed base below "
    "or exactly 282, neither side carrying the "
    "edge; serEntry_bridge_distance_guard_edge: "
    "BridgeDistance at entry 282 with the "
    "classification, the failing-from-46 "
    "characterization, the succeeding split and "
    "the step dichotomy as the exactly stated "
    "remainder; that an unrun failing trace "
    "enters pc 0 from pc 46 is not claimed, and "
    "which class an input not run falls in is not "
    "claimed), on top of the iteration 68 "
    "classification ",
    "the decided traces recounted by the edge, "
    "Python-derived from the decided traces and "
    "re-derived in tests, not kernel-decided as "
    "182 separate trace facts: 159 of the 182 "
    "traces are in the failing class (minimum 0, "
    "pc 0 traced, no proper satisfying slice "
    "containing 282), each first entering pc 0 "
    "from pc 46, pc 46 visited only by failing "
    "traces with every visit stepping to pc 0 "
    "(228 visits and 228 edge occurrences), and "
    "23 are in the succeeding class (five at "
    "minimum 2 and two at 62 below the entry pc, "
    "sixteen at minimum 282 at the entry pc, "
    "first-zero none, the computed slice proper "
    "for all 23 and starting exactly at the entry "
    "pc for the sixteen, no pc 46 visit and no "
    "edge in any of the 23); pc 46 is a callImm "
    "slot with immediate -47, kernel-decided in "
    "the remainder fragment, so the observed "
    "first entry into pc 0 is the call at 46 + 1 "
    "- 47 = 0; the predecessor pc is named per "
    "trace in the theorems and fixed at 46 only "
    "over the decided set ",
    "proved is the Lean succeeding and "
    "failing trace characterization in "
    "BridgeDistance (SpanStartSucceeding and "
    "SpanStartFailing naming the two classes "
    "in full; spanStartSucceedingOk_eq_true_"
    "iff and spanStartFailingOk_eq_true_iff "
    "and spanStart_classify_ok_dichotomy: "
    "the boolean class values on a pc list "
    "are true exactly when pc 0 is absent / "
    "present and are exact opposites; "
    "mem_traceEdges_of_getElem?_succ: "
    "adjacent entries are a trace edge; "
    "spanStartFirstZero_succ_predecessor_"
    "edge_of_head_ne_zero: a first hitting "
    "index in a list whose head is not pc 0 "
    "is a successor index with a named "
    "nonzero predecessor entry and the "
    "predecessor edge into pc 0; "
    "serEntry_trace_getElem?_zero_282_of_"
    "span: the trace at entry pc 282 starts "
    "at pc 282 whenever it has a span, so "
    "the failing predecessor is always "
    "there with no index-0 case; "
    "serEntry_spanStartSucceeding_iff_"
    "checker_true_of_span and "
    "serEntry_spanStartFailing_iff_checker_"
    "false_of_span and "
    "serEntry_spanStartSucceeding_iff_lo_"
    "pos_of_span and "
    "serEntry_spanStartFailing_iff_lo_eq_"
    "zero_of_span: for a span containing "
    "282 the succeeding class holds exactly "
    "when the checker is true and exactly "
    "when the minimum is above 0, the "
    "failing class exactly when the checker "
    "is false and exactly when the minimum "
    "is 0; serEntry_spanStart_classify_of_"
    "span: every such trace is in exactly "
    "one class, never both and never "
    "neither; serEntry_spanStartSucceeding_"
    "decidable_of_span and "
    "serEntry_spanStartFailing_decidable_"
    "of_span: both classes decidable under "
    "the span hypotheses by evaluating the "
    "checker; serEntry_composed_of_"
    "spanStartSucceeding: a succeeding "
    "trace gives the composed correspondence "
    "at the computed proper slice; "
    "serEntry_spanStartFailing_predecessor_"
    "edge: a failing trace unpacked to "
    "minimum 0, no proper satisfying slice "
    "containing 282 and the exact "
    "predecessor edge witness; "
    "serEntry_bridge_distance_guard_"
    "classify: BridgeDistance at entry 282 "
    "with the two characterizations, the "
    "exact dichotomy, the checker as the "
    "decision of 0 < lo and the composed "
    "correspondence on the succeeding side "
    "as the exactly stated remainder; which "
    "class an input not run falls in is not "
    "claimed, and the predecessor pc is "
    "named per trace, not fixed for unrun "
    "inputs), on top of the iteration 67 "
    "witness criterion ",
    "the decided traces classified into the "
    "two classes, Python-derived from the "
    "decided traces and re-derived in tests, "
    "not kernel-decided as 179 separate "
    "trace facts: 157 of the 179 traces are "
    "in the failing class (minimum 0, pc 0 "
    "traced, no proper satisfying slice "
    "containing 282), each with a computed "
    "first hitting index for pc 0, a "
    "successor index in every case, whose "
    "predecessor entry is pc 46 in every "
    "one of the 157, and 22 are in the "
    "succeeding class (five at minimum 2, "
    "two at 62, fifteen at 282, first-zero "
    "none, the computed slice proper for "
    "all 22 and starting exactly at the "
    "entry pc for the fifteen); pc 46 is a "
    "callImm slot with immediate -47, "
    "kernel-decided in the remainder "
    "fragment, so the observed first entry "
    "into pc 0 in these traces is the call "
    "at 46 + 1 - 47 = 0, a Python-derived "
    "fact about these traces, not a theorem "
    "that every failing trace enters pc 0 "
    "from pc 46; the kernel-decided "
    "concrete content is the checker, "
    "first-zero and succeeding / failing "
    "class boolean values on concrete pc "
    "lists and over the visited list, the "
    "pc 46 opcode and immediate, and the "
    "entry values at the decided minima "
    "plus the earlier legs values below",
    "proved is the Lean span-start criterion "
    "as a decision procedure with exact "
    "failure witnesses in BridgeDistance "
    "(spanStartProperOk_eq_true_iff and "
    "_eq_false_iff: the boolean checker on a "
    "pc list is true exactly when pc 0 is "
    "absent and false exactly when it is "
    "present; spanStartFirstZero_eq_none_iff "
    "and _eq_some_iff: the computed first "
    "index is none exactly when pc 0 is "
    "absent and some i exactly when i is in "
    "bounds, the entry at i is pc 0 and no "
    "earlier entry is; spanStartFirstZero_"
    "unique and _predecessor: the first "
    "hitting index is unique and past index "
    "0 its predecessor entry exists, is not "
    "pc 0 and is named exactly; "
    "sliceGuardSpanShape_proper_containing_"
    "282_decidable and "
    "serEntrySliceGuardCondition_proper_"
    "containing_282_decidable_of_span: the "
    "existential proper-slice propositions "
    "are decidable under the span hypotheses "
    "at both layers, by transport along the "
    "iteration 66 criteria, not by search "
    "over slices; serEntry_spanStartProperOk_"
    "eq_true_iff_of_span and _eq_false_iff_"
    "of_span: for a span containing 282 the "
    "checker on the trace is true exactly on "
    "the succeeding side at both layers with "
    "first-zero none and the computed proper "
    "slice, and false exactly on the failing "
    "side at both layers with the computed "
    "first hitting index, every earlier "
    "entry nonzero and a named nonzero "
    "predecessor past index 0; "
    "serEntry_spanStartProperOk_eq_decide_"
    "lo_pos_of_span: the checker value is "
    "the decision of 0 < lo itself; "
    "serEntry_composed_of_spanStartProperOk_"
    "true: a true checker value gives the "
    "composed correspondence at the computed "
    "proper slice; serEntry_bridge_distance_"
    "guard_witness: BridgeDistance at entry "
    "282 with the checker criteria, the "
    "exact failure witness and that composed "
    "correspondence as the exactly stated "
    "remainder; which checker value an input "
    "not run gets is not claimed, and the "
    "predecessor pc is named per trace, not "
    "fixed for unrun inputs), on top of the "
    "iteration 66 entry criterion ",
    "the decided traces classified by the "
    "checker, Python-derived from the "
    "decided traces and re-derived in tests, "
    "not kernel-decided as 179 separate "
    "trace facts: the checker is false on "
    "157 of the 179 traces (minimum 0, pc 0 "
    "traced, no proper satisfying slice "
    "containing 282), each with a computed "
    "first hitting index for pc 0 whose "
    "predecessor entry is pc 46 in every "
    "one of the 157, and true on 22 (five "
    "at minimum 2, two at 62, fifteen at "
    "282, first-zero none, the computed "
    "slice proper for all 22 and starting "
    "exactly at the entry pc for the "
    "fifteen); pc 46 is a callImm slot "
    "with immediate -47, kernel-decided in "
    "the remainder fragment, so the "
    "observed first entry into pc 0 in "
    "these traces is the call at "
    "46 + 1 - 47 = 0, a Python-derived "
    "fact about these traces, not a theorem "
    "that every failing trace enters pc 0 "
    "from pc 46; the kernel-decided "
    "concrete content is the checker and "
    "first-zero values on concrete pc lists "
    "and over the visited list, the pc 46 "
    "opcode and immediate, and the entry "
    "values at the decided minima plus the "
    "earlier legs values below",
    "proved is the Lean proper-slice "
    "criterion instantiated at the concrete "
    "Memo entry pc 282 in BridgeDistance "
    "(serEntryTraceSpan_lo_eq_zero_iff_zero_mem "
    "and _lo_pos_iff_zero_not_mem: the span "
    "minimum is 0 exactly when pc 0 is traced "
    "and above 0 exactly when it is not; "
    "sliceGuardSpanShape_base_eq_zero_of_lo_zero "
    "and sliceGuardSpanShape_proper_containing_"
    "282_exists_iff: at the span-shape layer a "
    "minimum-0 shape slice has base 0 and a "
    "proper shape slice containing 282 exists "
    "exactly when the minimum is above 0; "
    "serEntrySliceGuardCondition_no_proper_"
    "containing_282_of_zero_mem and _proper_"
    "containing_282_exists_iff_zero_not_mem: "
    "at the named-condition layer reaching pc "
    "0 admits no proper satisfying slice "
    "containing 282 and one exists exactly "
    "when pc 0 is not traced; "
    "serEntrySliceGuardCondition_entry282_"
    "dichotomy_of_span: the two cases with "
    "nothing between them, reaching pc 0 "
    "forcing every satisfying base to 0 and "
    "not reaching it making the computed pair "
    "proper, containing 282 and satisfying; "
    "serEntry_composed_proper_containing_282_"
    "of_zero_not_mem: the composed "
    "correspondence at that computed proper "
    "slice; sliceGuardComputeMinimal_entry282_"
    "concrete: at the decided minima 0, 2, 62 "
    "and 282 at maximum 7232 the computed "
    "pair is base the minimum, width 7232 "
    "minus it, end 7232, proper exactly for "
    "the nonzero minima and starting exactly "
    "at the entry pc exactly for minimum 282; "
    "serEntry_bridge_distance_guard_entry282: "
    "BridgeDistance at entry 282 with the "
    "criterion, dichotomy, composed "
    "correspondence and concrete values as "
    "the exactly stated remainder; which side "
    "of the dichotomy an input not run falls "
    "on is not claimed, and no theorem here "
    "states whether an unrun trace reaches "
    "pc 0), on top of the iteration 65 "
    "computed bound ",
    "the decided traces classified by the "
    "criterion, Python-derived from the "
    "decided traces and re-derived in tests, "
    "not kernel-decided as 182 separate trace "
    "facts: 159 of the 182 traces reach pc 0 "
    "(minimum 0, the failing side, no proper "
    "satisfying slice containing 282) and 21 "
    "start past pc 0 (five at minimum 2, two "
    "at 62, fifteen at 282, the succeeding "
    "side, the computed slice proper for all "
    "21 and starting exactly at the entry pc "
    "for the fifteen); the kernel-decided "
    "concrete content is the entry values at "
    "those minima (computed base, width, end, "
    "proper, base-equals-entry, containing "
    "282, span and minimality booleans) plus "
    "the earlier legs values below",
    "proved is the Lean computed bound "
    "composed directly into the proper-slice "
    "statement of the named guard condition "
    "in BridgeDistance "
    "(sliceGuardComputeMinimal_width_eq_of_guardOk "
    "and _width_eq_succ_of_guardFail and "
    "_width_bounds: the computed width is "
    "exactly hi - lo when the guard decode "
    "check at hi passes and exactly one more "
    "when it fails, trapped between those "
    "values; "
    "sliceGuardComputeMinimal_base_eq_entry_iff "
    "and _base_le_entry_iff: the computed "
    "base is the entry pc exactly when the "
    "span minimum is, at or before it exactly "
    "when the minimum is; "
    "serEntrySliceGuardCondition_width_ge_computeMinimal_of_span: "
    "every satisfying slice is at least as "
    "wide as the computed slice; "
    "serEntrySliceGuardCondition_proper_bounds_of_span: "
    "a proper satisfying slice containing "
    "the entry pc carries the computed bound "
    "on base, end and width with the minimum "
    "above 0; "
    "serEntrySliceGuardCondition_eq_computeMinimal_iff_of_span: "
    "a slice is the computed pair exactly "
    "when it satisfies, starts at or after "
    "the minimum and ends at or before the "
    "minimal end; "
    "sliceGuardComputeMinimal_failSite_in_span: "
    "a failing lddw site inside the span lies "
    "inside the computed interval without "
    "blocking it; "
    "sliceGuardComputeMinimal_end_mem_failSites "
    "and _end_not_mem_failSites_of_guardOk: "
    "the computed end is a failing site only "
    "one past a failing hi, never when the "
    "guard check there passes; "
    "serEntry_bridge_distance_guard_compose: "
    "BridgeDistance with the composed bound "
    "as the exactly stated remainder; on top "
    "of the iteration 64 computation "
    "behaviour "
    "(sliceGuardComputeMinimal: the pair "
    "(base, width) computed from the span "
    "alone, base lo and width to the minimal "
    "end, the guard decode check at hi the "
    "only program input; "
    "sliceGuardSpanShape_computeMinimal and "
    "sliceGuardSpanShape_computeMinimal_le: "
    "at the span-shape layer the computed "
    "pair satisfies the shape and every shape "
    "slice widens it; "
    "sliceGuardSpanShape_eq_computeMinimal_of_least: "
    "a least shape slice is exactly the "
    "computed pair; "
    "sliceGuardIsMinimalOk_computeMinimal and "
    "sliceGuardIsMinimalOk_iff_eq_computeMinimal: "
    "the decidable minimality boolean passes "
    "at the computed pair and for a slice "
    "exactly when that slice is the computed "
    "pair; "
    "serEntrySliceGuardCondition_computeMinimal_of_span "
    "and _computeMinimal_le_of_span: at the "
    "named-condition layer the computed pair "
    "satisfies the condition and every "
    "satisfying slice widens it, so the "
    "proper-slice statement carries the "
    "computed bound on both ends; "
    "serEntrySliceGuardCondition_eq_computeMinimal_of_least_of_span: "
    "a satisfying least slice is exactly the "
    "computed pair, with no bounds assumed "
    "first; serEntry_composed_of_span_computeMinimal; "
    "sliceGuardComputeMinimal_contains_span "
    "and _proper_iff: the computed interval "
    "contains the whole span, entry pc "
    "included whenever it lies in the span, "
    "and is proper exactly when lo is above "
    "0; sliceGuardComputeMinimal_end_eq_hi_iff "
    "and _end_eq_succ_iff: the computed end "
    "is hi exactly when the guard check there "
    "passes and one past hi exactly when it "
    "fails; "
    "serEntrySliceGuardCondition_proper_containing_exists_iff_of_span: "
    "a proper satisfying slice containing the "
    "entry pc exists, for a span containing "
    "the entry, exactly when lo is above 0, "
    "the computed pair itself the witness; "
    "serEntrySliceGuardCondition_base_eq_zero_of_span_lo_zero: "
    "at lo 0 every satisfying slice has base "
    "0, so no proper satisfying slice exists; "
    "serEntrySliceGuardCondition_end_gt_hi_of_end_mem_failSites: "
    "a satisfying slice ending exactly at a "
    "failing lddw site ends strictly past hi; "
    "serEntry_bridge_distance_guard_compute: "
    "BridgeDistance with the computed pair "
    "satisfying and least, the boolean exact "
    "against it, the proper-containing-entry "
    "existence criterion and the failing-site "
    "end bound as the exactly stated "
    "remainder) plus kernel-decided facts: "
    "the computed pair at the decided spans "
    "(lo 282, hi 7232 returns base 282, width "
    "6950, end 7232, a proper slice starting "
    "exactly at the entry pc 282, opcode "
    "0xbf, guard check passing, ending at "
    "the exit pc 7232, containing 197 "
    "failing lddw sites in its interior, the "
    "first at pc 323; lo 0, hi 7232 returns "
    "base 0, width 7232; lo 2 returns width "
    "7230 and lo 62 width 7170; the "
    "failing-guard span lo 282, hi 323 "
    "returns width 42, end 324, one past the "
    "failing site 323; lo 0, hi 322 returns "
    "width 322), the span and minimality "
    "booleans at the computed pair, the "
    "width-equals-span-width (true except at "
    "the failing-hi span), base-equals-entry "
    "(true exactly at lo 282) and "
    "end-in-failing-sites (false at every "
    "decided span) values, the "
    "checker over the visited union false at "
    "the proper computed slice base 282, "
    "N 6950 and true at base 0, N 7232, the "
    "minimal end and minimality boolean, "
    "the span boolean and checker values of "
    "the earlier legs, the hull values of "
    "iteration 63, the guard decode check "
    "at pc 7232 (an exit, opcode 0x95) and "
    "at the entry pc 282, pc 0 and pc 7232 "
    "in the visited list of the one hundred "
    "eighty-two decided executions, the "
    "remainder counts of the pinned text (37 "
    "callx sites split 10 visited / 27 "
    "unvisited over the visited list, 204 "
    "failing guard sites), the siteCensus "
    "count list over the packed whole text, "
    "visited bitmap and jump-edge list of "
    "the one hundred eighty-two decided "
    "executions, sitesBitmap of the visited "
    "list equalling that bitmap, and three "
    "further complete executions; "
    "whole-program model-to-ELF equivalence "
    "for the Memo acceptance rule is not "
    "proved -- one hundred eighty-two "
    "kernel-decided inputs agreeing exactly "
    "as recorded does not prove it for any "
    "other input, and the computed minimal "
    "slice in the model does not prove the "
    "model matches the ELF, the interpreter "
    "or Agave on any input",
    "what is characterized and what is not, "
    "stated exactly: for a trace with span "
    "(lo, hi) the computation returns the "
    "unique least satisfying slice, base lo "
    "and end hi or one past hi by the guard "
    "check there, the decidable minimality "
    "boolean accepts exactly that pair, a "
    "proper satisfying slice containing the "
    "entry pc exists exactly when lo is "
    "above 0 (for a span containing the "
    "entry), and a satisfying slice ending "
    "at a failing lddw site ends strictly "
    "past hi while failing sites inside the "
    "computed interval do not block it, the "
    "computed width is exactly the span "
    "width or one more by the guard check "
    "at hi, the computed base is the entry "
    "pc exactly when the minimum is, every "
    "satisfying slice is at least as wide "
    "as the computed slice, and equality "
    "with the computed pair is exactly "
    "satisfying and tight on both sides. "
    "Which span (lo, hi) an input not run "
    "has is not claimed: no theorem here "
    "states which pcs a trace reaches on "
    "inputs not run, so for an unrun input "
    "its computed slice is neither "
    "discharged nor refuted by this leg, "
    "even though the canonical slice of "
    "iteration 61 always works in the "
    "model; the empty-trace case has no "
    "span and no computed slice is stated "
    "for it. The static route of iteration "
    "52 stays refuted for every proper "
    "interval slice containing the entry pc "
    "(iteration 54); this leg does not "
    "revive it. The callx register check is "
    "discharged only over the decided "
    "executions observed edges: 10 of 37 "
    "callx sites are visited by the one "
    "hundred eighty-two executions and 27 "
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
    "kernel-decided as 182 separate trace "
    "facts: every one of the one hundred "
    "eighty-two traces reaches pc 7232, "
    "159 reach pc 0 as well, and the trace "
    "minima are 0 (159 cases), 2 (five), 62 "
    "(two) or 282 (sixteen), so every "
    "decided execution has a span with "
    "maximum 7232 and its computed minimal "
    "slice is base its trace minimum, end "
    "7232 (the guard check at pc 7232 "
    "kernel-decided passing, so the minimal "
    "end there is 7232 itself), proper "
    "exactly for the twenty-three traces with "
    "minimum above 0 and starting exactly "
    "at the entry pc 282 for the sixteen "
    "with minimum 282. The kernel-decided "
    "concrete content is the computed pair "
    "and the span and minimality booleans "
    "at the computed pair at those spans "
    "and at the failing-hi span, the guard "
    "checks at pc 282 and pc 7232, pc 323 "
    "in the failing sites and the failing "
    "sites inside the computed entry slice "
    "counted at 197, the checker over the "
    "visited union at the proper computed "
    "slice and at the boundary, the hull, "
    "minimal end, minimality and span "
    "values of the earlier legs, and the "
    "visited-list extremes; tying each "
    "prior trace to its kernel-decided "
    "chunks is the prior-cases derivation, "
    "and the union and span arithmetic is "
    "Python-side. That each decided trace "
    "recorded span is its in-text span at "
    "its full fuel is Python-derived from "
    "the decided trace, not one Lean "
    "theorem over 182 traces; the "
    "computation theorems themselves need "
    "only the span",
    "visited means visited by these one "
    "hundred eighty-two executions and "
    "unvisited does not mean unreachable: "
    "no shape swept this leg (145 shapes: "
    "duplicate-marker values 2, 3, 4, 5, "
    "6, 7, 9, 10, 12, 20, 40, 56, 72, 88, "
    "96, 120, 160, 192, 224, 240, 252 and "
    "255 across the second and third "
    "accounts, truncations of the "
    "one-signing-account serialization to "
    "0 to 10,400 bytes in steps of 200 "
    "and extensions by 1, 8, 32, 64, 128 "
    "and 256 bytes of 0x01 and of 0xff, "
    "account counts 0 to 8 under none / "
    "first / all / last signer patterns, "
    "and the neighbouring duplicate-marker "
    "72 and 88 and truncation 9,800 "
    "shapes, swept against the "
    "176-execution union, plus the "
    "all-signer family) reached an "
    "unvisited callx site among the 27, "
    "the unvisited 0xaf opcode sites 2985 / "
    "2992 or a new abort site, and earlier "
    "legs sweeps against the 104- to "
    "176-execution unions (recorded in the "
    "guard-fault through slice-guard-entry "
    "receipts) found none either; the "
    "all-signer family reaches new "
    "non-abort sites in the interpreter "
    "only at step counts far past kernel "
    "deciding here: 150 all-signer "
    "near-zero-key accounts visit 636 / 642 "
    "/ 643 / 644 and abort at the known "
    "site 1834 after 578,187 steps, 170 "
    "all-signer accounts visit 1854 / 1860 "
    "/ 1861 / 1862, and even 60 all-signer "
    "accounts did not finish inside a "
    "280-second interpreter probe in "
    "iteration 61, so the census over "
    "decided executions is unchanged and "
    "those sites are known reachable in the "
    "interpreter at those shapes; other "
    "account shapes, keys, memo contents "
    "and serializations may reach further "
    "sites, branch outcomes and syscall "
    "sites",
    "only two of the ELF 67 abort call "
    "sites (1832 panic handler, 1834 "
    "allocation failure) and all five "
    "sol_log_ sites are visited by the one "
    "hundred seventy-nine executions; the "
    "remaining abort sites are unvisited, "
    "not proved unreachable, and no theorem "
    "here states that every reachable abort "
    "or log site behaves as modelled; no "
    "shape swept this leg reached a new "
    "abort site (the 150 all-signer "
    "differential aborts at the known "
    "allocation-failure site 1834), and the "
    "abort cases decided here abort at the "
    "known panic-handler site 1832",
    "the visited and edge unions are Python "
    "set arithmetic over the traces in the "
    "checked-in bridge receipts plus the "
    "three new cases, re-derived in tests, "
    "not one Lean theorem over one hundred "
    "seventy-nine traces; each prior trace "
    "is tied to its kernel-decided chunks "
    "before counting (trace sha256 "
    "re-derives, chunk steps cover the "
    "trace, every packed trace segment "
    "re-derives from its trace segment, and "
    "packTrace is proved injective at base "
    "8192 above every pc), and the new "
    "cases traces are decided chunk by "
    "chunk in this leg, but the union step "
    "itself is exercised, not "
    "kernel-decided; the earlier census "
    "receipts remain snapshots over their "
    "sixty-five to one hundred seventy-"
    "six executions and are not retroactively "
    "changed by this leg (this receipt is "
    "named in their later-receipt "
    "exclusions)",
    "the census decide is over literals: "
    "the packed whole text (Python-packed "
    "from the pinned fixture, hash-pinned, "
    "pages and packing re-derived in "
    "tests), the visited bitmap "
    "(kernel-decided to be sitesBitmap of "
    "the visited list, so its set bits are "
    "exactly that list by "
    "testBit_sitesBitmap) and the observed "
    "jump-edge list (547 distinct edges out "
    "of jump sites, of 3,598 distinct edges "
    "overall, unchanged from the "
    "176-execution census; the "
    "classification theorems tie an "
    "observed edge to trace adjacency when "
    "the edge list is a trace traceEdges, "
    "but constructing the union edge list "
    "from one hundred seventy-nine traces "
    "is Python-side); the per-case pc "
    "facts and trace spans, the guard-site "
    "classification and the visited callx / "
    "abort site lists are Python-derived "
    "from the decided traces and decoded "
    "slots and re-derived in tests, the "
    "remainder counts, the guard checks at "
    "pc 282 and pc 7232, the checker "
    "values, the span, minimal end, "
    "minimality, hull and computed-pair "
    "values, the failing-site membership "
    "and interior count and the "
    "visited-list extremes are "
    "kernel-decided, and the computation "
    "theorems themselves are proved for "
    "every program, slice, state and fuel "
    "in the model and need no decide "
    "beyond those facts",
    "branch outcome classes are over the "
    "observed edges of these executions: "
    "both means both successors were "
    "observed at least once across the one "
    "hundred seventy-nine traces, takenOnly "
    "/ fallOnly mean only that successor "
    "was observed, noSuccessor would mean "
    "a visited jump site no trace continued "
    "from (none occurs); the movement from "
    "the one hundred seventy-six-"
    "execution census (both 165, taken "
    "only 43, "
    "fallthrough only 89, unvisited 332) "
    "to one hundred seventy-nine is none: "
    "the three new cases move no census "
    "count, Python-derived from the two "
    "unions and re-derived in tests; the "
    "restriction theorems state the "
    "direction such movement can take in "
    "general, not these concrete counts",
    "the three new executions each pin one "
    "shape: the second-account duplicate "
    "marker 104 rewrite and the third-account "
    "duplicate marker 104 rewrite (both "
    "aborting at the known panic-handler "
    "site 1832, trace minimum 0, the checker "
    "false with first hitting index for pc 0 "
    "after pc 46, with the model disagreeing, "
    "as labelled) and the truncation of the "
    "one-signing-account serialization to "
    "9,700 bytes (faulting on an unmapped "
    "read at final pc 1034, trace minimum "
    "282, the checker true, no pc 46 visit "
    "and no edge, model disagreeing); "
    "neighbouring shapes (second- and "
    "third-account markers 120 and 136, "
    "truncation to 9,600 bytes) are "
    "interpreter-exercised only, the 150 "
    "all-signer differential is "
    "interpreter-exercised only at 578,187 "
    "steps reaching new sites 636 / 642 / "
    "643 / 644 without kernel deciding, and "
    "no theorem here states duplicate-marker, "
    "truncation or all-signer behaviour in "
    "general; the sweeps above are swept "
    "facts about those shapes, not "
    "reachability proofs for other shapes",
    "the opcode-level census is "
    "Python-derived from the decoded starts "
    "and re-derived in tests; the "
    "kernel-decided census is at "
    "instruction-kind level, not opcode "
    "level, and opcode 0xaf (sites 2985 / "
    "2992) remains the one unvisited "
    "opcode",
    "each execution chunk, the census "
    "decide, the bitmap decide, the "
    "remainder decide and the mutants run "
    "in their own Lean process in a bounded "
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
    "receipt; recorded seconds are wall "
    "time on the build machine, not a "
    "bound",
    "the serialized inputs are the bridge "
    "fixture, not validator transactions; "
    "the malformed shapes are "
    "serializations a real runtime never "
    "presents (it writes the duplicate "
    "markers and input length itself), "
    "LiteSVM/Agave agreement for these "
    "shapes is not re-run here, and how a "
    "real transaction account metas merge "
    "into this serialization is outside "
    "the decided facts",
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
    if shape == "dupmarker16":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot, 16))
    if shape == "dupmarkerthird16":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               16))
    if shape == "dupmarkerthird32":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               32))
    if shape == "dupmarker32":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot, 32))
    if shape == "dupmarker48":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot, 48))
    if shape == "dupmarkerthird48":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               48))
    if shape == "trunc10250":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:10250])
    if shape == "ext01128":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1 + b"\x01" * 128)
    if shape == "dupmarker80":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot, 80))
    if shape == "dupmarkerthird80":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               80))

    if shape == "dupmarker40":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot, 40))
    if shape == "dupmarkerthird40":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               40))
    if shape == "trunc10300":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:10300])
    if shape == "dupmarker24":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot, 24))
    if shape == "dupmarkerthird24":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               24))
    if shape == "trunc10100":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:10100])
    if shape == "dupmarker8":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot, 8))
    if shape == "dupmarkerthird8":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               8))
    if shape == "dupmarker112":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot, 112))
    if shape == "dupmarkerthird112":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               112))
    if shape == "trunc10000":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:10000])
    if shape == "dupmarker56":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot, 56))
    if shape == "dupmarkerthird56":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               56))
    if shape == "trunc9900":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:9900])
    if shape == "dupmarker72":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot, 72))
    if shape == "dupmarkerthird72":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               72))
    if shape == "dupmarker88":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot, 88))
    if shape == "dupmarkerthird88":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               88))
    if shape == "trunc9800":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:9800])
    if shape == "dupmarker104":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot,
                               104))
    if shape == "dupmarkerthird104":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               104))
    if shape == "dupmarker120":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot,
                               120))
    if shape == "dupmarkerthird120":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               120))
    if shape == "dupmarker136":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot,
                               136))
    if shape == "dupmarkerthird136":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               136))
    if shape == "trunc9700":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:9700])
    if shape == "trunc10351":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:10351])
    if shape == "trunc10352":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:10352])
    if shape == "trunc10353":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:10353])
    if shape == "trunc10354":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:10354])
    if shape == "twotrunc20686":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=base2[:20686])
    if shape == "twotrunc20687":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=base2[:20687])
    if shape == "twotrunc20688":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=base2[:20688])
    if shape == "twotrunc20689":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=base2[:20689])
    if shape == "threetrunc31023":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=base3[:31023])
    if shape == "threetrunc31024":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=base3[:31024])
    if shape == "trunc10355":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:10355])
    if shape == "threetrunc31022":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=base3[:31022])
    if shape == "threetrunc31025":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=base3[:31025])
    if shape == "trunc10356":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:10356])
    if shape == "trunc9600":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:9600])
    if shape == "twotrunc20685":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=base2[:20685])
    if shape == "dupmarker121":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot,
                               121))
    if shape == "threetrunc31026":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=base3[:31026])
    if shape == "trunc9500":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:9500])
    if shape == "dupmarkerthird121":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               121))
    if shape == "trunc10357":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:10357])
    if shape == "trunc9250":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:9250])
    if shape == "trunc9150":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:9150])
    if shape == "trunc9050":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:9050])
    if shape == "trunc8950":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:8950])
    if shape == "trunc8850":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:8850])
    if shape == "trunc8750":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:8750])
    if shape == "trunc8650":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:8650])
    if shape == "trunc8550":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:8550])
    if shape == "trunc8450":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:8450])
    if shape == "trunc8350":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:8350])
    if shape == "trunc8250":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:8250])
    if shape == "trunc8150":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:8150])
    if shape == "trunc8050":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:8050])
    if shape == "trunc7950":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:7950])
    if shape == "trunc7850":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:7850])
    if shape == "trunc7750":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:7750])
    if shape == "trunc7650":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:7650])
    if shape == "trunc7550":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:7550])
    if shape == "trunc7450":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:7450])
    if shape == "trunc7350":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:7350])
    if shape == "trunc7250":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:7250])
    if shape == "trunc7150":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:7150])
    if shape == "trunc7050":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:7050])
    if shape == "trunc6950":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:6950])
    if shape == "trunc6850":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:6850])
    if shape == "trunc6750":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:6750])
    if shape == "trunc6650":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:6650])
    if shape == "trunc6550":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:6550])
    if shape == "trunc6450":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:6450])
    if shape == "trunc6350":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:6350])
    if shape == "trunc6250":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:6250])
    if shape == "trunc6150":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:6150])
    if shape == "trunc6050":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:6050])
    if shape == "trunc5950":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:5950])
    if shape == "trunc5850":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:5850])
    if shape == "trunc5750":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:5750])
    if shape == "trunc5650":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:5650])
    if shape == "trunc5550":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:5550])
    if shape == "trunc5450":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:5450])
    if shape == "trunc5350":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:5350])
    if shape == "trunc5250":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:5250])
    if shape == "trunc5150":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:5150])
    if shape == "trunc5050":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:5050])
    if shape == "trunc4950":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:4950])
    if shape == "trunc4850":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:4850])
    if shape == "trunc4750":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:4750])
    if shape == "trunc4650":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:4650])
    if shape == "trunc4550":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:4550])
    if shape == "trunc4450":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:4450])
    if shape == "trunc4350":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:4350])
    if shape == "trunc4250":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:4250])
    if shape == "trunc4150":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:4150])
    if shape == "trunc4050":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:4050])
    if shape == "trunc3950":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:3950])
    if shape == "trunc3850":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:3850])
    if shape == "trunc3750":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:3750])
    if shape == "trunc3650":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:3650])
    if shape == "trunc9400":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:9400])
    if shape == "dupmarkerthird119":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               119))
    if shape == "trunc10358":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:10358])
    if shape == "trunc9300":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:9300])
    if shape == "trunc9350":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:9350])
    if shape == "dupmarkerthird118":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               118))
    if shape == "trunc10359":
        return ss._run_case(
            loaded, program_key, (), (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:10359])
    if shape == "twotrunc20684":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=base2[:20684])
    if shape == "dupmarker119":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot,
                               119))
    if shape == "threetrunc31021":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=base3[:31021])
    if shape == "trunc9200":
        return ss._run_case(
            loaded, program_key, (),
            (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:9200])
    if shape == "dupmarkerthird117":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               117))
    if shape == "trunc10360":
        return ss._run_case(
            loaded, program_key, (),
            (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:10360])
    if shape == "trunc9100":
        return ss._run_case(
            loaded, program_key, (),
            (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:9100])
    if shape == "dupmarkerthird116":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=put_b(base3, 8 + 2 * slot,
                               116))
    if shape == "trunc10361":
        return ss._run_case(
            loaded, program_key, (),
            (True,), data,
            chunked=chunked, accounts=one,
            buf_override=base1[:10361])
    if shape == "twotrunc20683":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=base2[:20683])
    if shape == "dupmarker117":
        return ss._run_case(
            loaded, program_key, (),
            (True, False), data,
            chunked=chunked, accounts=two,
            buf_override=put_b(base2, 8 + slot,
                               117))
    if shape == "threetrunc31020":
        return ss._run_case(
            loaded, program_key, (),
            (True, False, False), data,
            chunked=chunked, accounts=three,
            buf_override=base3[:31020])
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
    the span-start checker value, the first
    hitting index of pc 0 and its predecessor
    pc, and the summary counts the span,
    witness and classify theorems apply to
    (succeeding / failing class counts, every
    failing first hitting index a successor
    index, predecessor edge counts). Python-derived
    from the decided traces (each prior trace
    tied to its decided chunks by
    prior_cases), re-derived in tests; not
    kernel-decided as separate trace facts."""
    rows = []
    halt_by_case = {}
    for path in sorted(sc.RECEIPTS.glob("*.json")):
        if path.name == OWN_RECEIPT:
            continue
        receipt = json.loads(path.read_text())
        for case in receipt.get("cases") or []:
            halt_by_case[(path.name,
                          case["label"])] = (
                case["interpreter"]["halt"])

    def row(label, receipt, trace, halt):
        first_zero = (trace.index(0)
                      if 0 in trace else None)
        return {
            "label": label,
            "receipt": receipt,
            "trace_min": min(trace),
            "trace_max": max(trace),
            "reaches_zero": 0 in trace,
            "reaches_last": 7232 in trace,
            "checker_ok": 0 not in trace,
            "first_zero_index": first_zero,
            "predecessor_pc": (
                trace[first_zero - 1]
                if first_zero else None),
            "zero_count": trace.count(0),
            "pc46_count": trace.count(46),
            "edge46_to_0_count": sum(
                1 for a, b in itertools.pairwise(trace)
                if (a, b) == (46, 0)),
            "first_zero_from_46": (
                first_zero is not None
                and first_zero >= 1
                and trace[first_zero - 1] == 46),
            "first_edge_index": next(
                (i for i, pair in enumerate(
                    itertools.pairwise(trace))
                 if pair == (46, 0)), None),
            "failing_edge_witness": (
                first_zero - 1
                if first_zero is not None
                and first_zero >= 1
                and trace[first_zero - 1] == 46
                else None),
            "failing_edge_ok": (
                first_zero is not None
                and first_zero >= 1
                and trace[first_zero - 1] == 46),
            "witness_candidate_indices": [
                i for i, pair in enumerate(
                    itertools.pairwise(trace))
                if pair == (46, 0)
                and first_zero == i + 1],
            "witness_candidate_count": sum(
                1 for i, pair in enumerate(
                    itertools.pairwise(trace))
                if pair == (46, 0)
                and first_zero == i + 1),
            "residual_ok": (
                0 in trace
                and not (first_zero is not None
                         and first_zero >= 1
                         and trace[first_zero - 1]
                         == 46)),
            "trichotomy_class": (
                "succeeding" if 0 not in trace
                else "unique-witness"
                if first_zero is not None
                and first_zero >= 1
                and trace[first_zero - 1] == 46
                else "residual"),
            "boundary_hypothesis": (
                0 not in trace
                or (first_zero is not None
                    and first_zero >= 1
                    and trace[first_zero - 1]
                    == 46)),
            "halt": halt,
            "halted_ok": halt in ("exit", "abort",
                                  "fault"),
            "no_edge_ok": not any(
                pair == (46, 0) for pair in
                itertools.pairwise(trace)),
            "succeeding_no_edge_halt_ok": (
                not any(pair == (46, 0)
                        for pair in
                        itertools.pairwise(trace))
                and halt in ("exit", "abort",
                             "fault")),
            "class_code": (
                0 if 0 not in trace
                else 1 if first_zero is not None
                and first_zero >= 1
                and trace[first_zero - 1] == 46
                else 2),
            "class_halt_code": (
                (0 if 0 not in trace
                 else 1 if first_zero is not None
                 and first_zero >= 1
                 and trace[first_zero - 1] == 46
                 else 2)
                if halt in ("exit", "abort",
                            "fault") else 3),
            "outcome_class": (
                "halted" if halt == "exit"
                else "fault" if halt in
                ("abort", "fault")
                else "running"),
            "exec_code": (
                (0 if 0 not in trace
                 else 1 if first_zero is not None
                 and first_zero >= 1
                 and trace[first_zero - 1] == 46
                 else 2)
                if halt in ("exit", "abort",
                            "fault") else 3),
        }

    for prior in prior_cases():
        rows.append(row(
            prior["label"], prior["receipt"],
            prior["_trace"],
            halt_by_case[(prior["receipt"],
                          prior["label"])]))
    for case in cases:
        rows.append(row(
            case["label"], OWN_RECEIPT,
            case["interpreter"]["trace"],
            case["interpreter"]["halt"]))
    from collections import Counter
    minima = Counter(r["trace_min"] for r in rows)
    maxima = Counter(r["trace_max"] for r in rows)
    failing = [r for r in rows
               if not r["checker_ok"]]
    predecessors = Counter(
        r["predecessor_pc"] for r in failing)
    zero_counts = Counter(
        r["zero_count"] for r in failing)
    return {
        "total_cases": len(rows),
        "reaches_last_count": sum(
            r["reaches_last"] for r in rows),
        "reaches_both_extremes_count": sum(
            r["reaches_zero"] and r["reaches_last"]
            for r in rows),
        "trace_minima": {
            str(k): minima[k]
            for k in sorted(minima)},
        "trace_maxima": {
            str(k): maxima[k]
            for k in sorted(maxima)},
        "nonzero_minimum_cases": [
            r for r in rows if r["trace_min"] != 0],
        "checker_true_count": sum(
            r["checker_ok"] for r in rows),
        "checker_false_count": len(failing),
        "first_zero_index_min": min(
            r["first_zero_index"] for r in failing),
        "first_zero_index_max": max(
            r["first_zero_index"] for r in failing),
        "predecessor_pcs": sorted(predecessors),
        "predecessor_counts": {
            str(k): predecessors[k]
            for k in sorted(predecessors)},
        "zero_count_min": min(
            r["zero_count"] for r in failing),
        "zero_count_max": max(
            r["zero_count"] for r in failing),
        "zero_counts": {
            str(k): zero_counts[k]
            for k in sorted(zero_counts)},
        "succeeding_count": sum(
            r["checker_ok"] for r in rows),
        "failing_count": len(failing),
        "failing_first_zero_all_successor": all(
            r["first_zero_index"] >= 1
            for r in failing),
        "predecessor_edge_counts": {
            f"{k}->0": predecessors[k]
            for k in sorted(predecessors)},
        "failing_first_zero_from_46_count": sum(
            r["first_zero_from_46"]
            for r in failing),
        "succeeding_pc46_visit_count": sum(
            r["pc46_count"] > 0 for r in rows
            if r["checker_ok"]),
        "succeeding_edge46_count": sum(
            r["edge46_to_0_count"] for r in rows
            if r["checker_ok"]),
        "pc46_visit_total": sum(
            r["pc46_count"] for r in rows),
        "edge46_to_0_total": sum(
            r["edge46_to_0_count"] for r in rows),
        "succeeding_below_entry_count": sum(
            r["checker_ok"]
            and r["trace_min"] < 282
            for r in rows),
        "succeeding_at_entry_count": sum(
            r["checker_ok"]
            and r["trace_min"] == 282
            for r in rows),
        "failing_edge_count": sum(
            r["failing_edge_ok"] for r in rows),
        "succeeding_failing_edge_count": sum(
            r["failing_edge_ok"] for r in rows
            if r["checker_ok"]),
        "boundary_hypothesis_count": sum(
            r["boundary_hypothesis"]
            for r in rows),
        "failing_edge_witness_min": min(
            r["failing_edge_witness"]
            for r in failing),
        "failing_edge_witness_max": max(
            r["failing_edge_witness"]
            for r in failing),
        "first_edge_equals_witness_count": sum(
            r["first_edge_index"]
            == r["failing_edge_witness"]
            for r in failing),
        "unique_witness_count": sum(
            r["witness_candidate_count"] == 1
            for r in failing),
        "failing_no_witness_count": sum(
            r["witness_candidate_count"] == 0
            for r in failing),
        "succeeding_no_witness_count": sum(
            r["witness_candidate_count"] == 0
            for r in rows if r["checker_ok"]),
        "witness_candidate_total": sum(
            r["witness_candidate_count"]
            for r in rows),
        "failing_multiple_edge_count": sum(
            r["edge46_to_0_count"] > 1
            for r in failing),
        "multiple_edge_unique_witness_count":
            sum(r["edge46_to_0_count"] > 1
                and r["witness_candidate_count"]
                == 1 for r in failing),
        "residual_count": sum(
            r["residual_ok"] for r in rows),
        "trichotomy_counts": {
            name: sum(
                r["trichotomy_class"] == name
                for r in rows)
            for name in ("succeeding",
                         "unique-witness",
                         "residual")},
        "halt_counts": {
            name: sum(r["halt"] == name
                      for r in rows)
            for name in ("exit", "abort",
                         "fault")},
        "halted_count": sum(
            r["halted_ok"] for r in rows),
        "no_edge_count": sum(
            r["no_edge_ok"] for r in rows),
        "edge_trace_count": sum(
            not r["no_edge_ok"] for r in rows),
        "succeeding_no_edge_halt_count": sum(
            r["succeeding_no_edge_halt_ok"]
            for r in rows),
        "succeeding_and_halted_count": sum(
            r["checker_ok"] and r["halted_ok"]
            for r in rows),
        "failing_no_edge_halt_count": sum(
            r["succeeding_no_edge_halt_ok"]
            for r in rows
            if not r["checker_ok"]),
        "succeeding_halted_count": sum(
            r["halted_ok"] for r in rows
            if r["checker_ok"]),
        "succeeding_minima": {
            str(k): sum(
                r["checker_ok"]
                and r["trace_min"] == k
                for r in rows)
            for k in sorted(minima) if k != 0},
        "class_code_counts": {
            str(k): sum(r["class_code"] == k
                        for r in rows)
            for k in (0, 1, 2)},
        "class_halt_code_counts": {
            str(k): sum(
                r["class_halt_code"] == k
                for r in rows)
            for k in (0, 1, 2, 3)},
        "same_code_pair_count": sum(
            a["class_code"] == b["class_code"]
            for a in rows for b in rows),
        "diff_code_pair_count": sum(
            a["class_code"] != b["class_code"]
            for a in rows for b in rows),
        "same_halt_code_pair_count": sum(
            a["class_halt_code"]
            == b["class_halt_code"]
            for a in rows for b in rows),
        "code_eq_same_class_pair_count": sum(
            (a["class_code"] == b["class_code"])
            == (a["trichotomy_class"]
                == b["trichotomy_class"])
            for a in rows for b in rows),
        "code0_semantic_count": sum(
            r["no_edge_ok"]
            and not r["residual_ok"]
            and r["halted_ok"] for r in rows),
        "code1_semantic_count": sum(
            not r["checker_ok"]
            and r["witness_candidate_count"] == 1
            and r["first_zero_from_46"]
            and r["halted_ok"] for r in rows),
        "code2_semantic_count": sum(
            r["residual_ok"] and r["halted_ok"]
            for r in rows),
        "code3_semantic_count": sum(
            not r["halted_ok"] for r in rows),
        "checker_sound_complete_count": sum(
            (r["class_halt_code"] == 0)
            == (r["no_edge_ok"]
                and not r["residual_ok"]
                and r["halted_ok"])
            and (r["class_halt_code"] == 1)
            == (not r["checker_ok"]
                and r["witness_candidate_count"]
                == 1
                and r["first_zero_from_46"]
                and r["halted_ok"])
            and (r["class_halt_code"] == 2)
            == (r["residual_ok"]
                and r["halted_ok"])
            and (r["class_halt_code"] == 3)
            == (not r["halted_ok"])
            for r in rows),
        "exec_code_counts": {
            str(k): sum(r["exec_code"] == k
                        for r in rows)
            for k in (0, 1, 2, 3)},
        "outcome_class_counts": {
            name: sum(
                r["outcome_class"] == name
                for r in rows)
            for name in ("halted", "fault",
                         "running")},
        "exec_cross_tab": {
            f"{k}:{name}": sum(
                r["exec_code"] == k
                and r["halt"] == name
                for r in rows)
            for k in (0, 1, 2, 3)
            for name in ("exit", "abort",
                         "fault")},
        "exec_sound_complete_count": sum(
            (r["exec_code"] == 0)
            == (r["no_edge_ok"]
                and not r["residual_ok"]
                and r["outcome_class"]
                != "running")
            and (r["exec_code"] == 1)
            == (not r["checker_ok"]
                and r["witness_candidate_count"]
                == 1
                and r["first_zero_from_46"]
                and r["outcome_class"]
                != "running")
            and (r["exec_code"] == 2)
            == (r["residual_ok"]
                and r["outcome_class"]
                != "running")
            and (r["exec_code"] == 3)
            == (r["outcome_class"] == "running")
            for r in rows),
        "exec_eq_class_code_count": sum(
            r["exec_code"] == r["class_code"]
            for r in rows),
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


# Exact hull values kernel-decided in the
# remainder fragment: (lo, hi, base1, N1,
# base2, N2, hull_base, hull_end, hull_width,
# span_ok_at_hull, is_minimal_at_hull) at the
# decided span lo 282, hi 7232 (the canonical
# one-sided widenings and the minimal slice
# with a wider slice hull to the minimal
# slice; hulls tight on one side only or on
# neither satisfy but are not minimal), at
# lo 0, hi 7232, and at the failing-guard
# span lo 282, hi 323 (hull to end 324
# satisfying and minimal; the hull with a
# slice ending exactly at hi 323 does not
# satisfy, so both slices satisfying is
# needed).
HULL_VALUES = [
    (282, 7232, 282, 6951, 0, 7232,
     282, 7232, 6950, True, True),
    (282, 7232, 282, 6950, 0, 8000,
     282, 7232, 6950, True, True),
    (282, 7232, 0, 8000, 100, 7200,
     100, 7300, 7200, True, False),
    (282, 7232, 282, 7718, 0, 7300,
     282, 7300, 7018, True, False),
    (282, 7232, 0, 7232, 100, 7200,
     100, 7232, 7132, True, False),
    (0, 7232, 0, 7233, 0, 7232,
     0, 7232, 7232, True, True),
    (282, 323, 282, 43, 0, 324,
     282, 324, 42, True, True),
    (282, 323, 0, 400, 100, 300,
     100, 400, 300, True, False),
    (282, 323, 282, 41, 0, 324,
     282, 323, 41, False, False),
]


# Exact composed-bound values kernel-decided
# in the remainder fragment: (lo, hi, base,
# width, end, span_ok, is_minimal, proper,
# width_eq_span_width, base_eq_entry,
# end_in_fail_sites)
# at the decided trace spans (the entry span
# lo 282 returns the proper slice starting
# exactly at the entry pc; lo 0 returns the
# whole text, not proper), the failing-hi
# span lo 282, hi 323 (end 324, one past
# the failing site) and a passing-hi span.
COMPOSE_VALUES = [
    (282, 7232, 282, 6950, 7232,
     True, True, True, True, True, False),
    (0, 7232, 0, 7232, 7232,
     True, True, False, True, False, False),
    (2, 7232, 2, 7230, 7232,
     True, True, True, True, False, False),
    (62, 7232, 62, 7170, 7232,
     True, True, True, True, False, False),
    (282, 323, 282, 42, 324,
     True, True, True, False, True, False),
    (0, 322, 0, 322, 322,
     True, True, False, True, False, False),
]


# Exact entry-criterion values kernel-decided
# in the remainder fragment: (lo, base, width,
# end, proper, base_eq_entry, contains_entry,
# span_ok, is_minimal, reaches_zero,
# proper_exists) at hi 7232 for the decided
# minima 0 (failing: pc 0 traced, computed
# slice the whole text, not proper, no proper
# satisfying slice containing 282), 2, 62 and
# 282 (succeeding: pc 0 not traced, computed
# slice proper and containing 282, starting
# exactly at the entry pc exactly at lo 282).
ENTRY_VALUES = [
    (0, 0, 7232, 7232, False, False, True,
     True, True, True, False),
    (2, 2, 7230, 7232, True, False, True,
     True, True, False, True),
    (62, 62, 7170, 7232, True, False, True,
     True, True, False, True),
    (282, 282, 6950, 7232, True, True, True,
     True, True, False, True),
]


# Exact span-start checker / first-zero
# values kernel-decided in the remainder
# fragment: (pcs, checker_ok, first_zero)
# on concrete pc lists at the decided
# minima shapes (pc 0 present at the head
# and after the pc 46 predecessor, absent
# at minima 2, 62 and 282), plus the
# checker and first-zero over the visited
# list and the pc 46 callImm slot bytes.
WITNESS_VALUES = [
    ([282, 803, 7232], True, None),
    ([2, 282, 7232], True, None),
    ([62, 282, 7232], True, None),
    ([0, 282, 7232], False, 0),
    ([282, 46, 0, 7232], False, 2),
    ([282, 46, 0, 46, 0], False, 2),
    ([282, 803, 46, 0], False, 3),
]


# Exact succeeding / failing class boolean
# values kernel-decided in the remainder
# fragment: (pcs, succeeding_ok, failing_ok)
# on the same concrete pc lists, the two
# values exact opposites on every list, plus
# the class values over the visited list.
CLASSIFY_VALUES = [
    (pcs, ok, not ok)
    for pcs, ok, _first in WITNESS_VALUES
]


# Exact pc 46 edge boolean values
# kernel-decided in the remainder fragment:
# (pcs, edge46_to_0_ok, first_zero_from_46_ok)
# on concrete pc lists at the decided shapes
# (edge present with first entry from 46 on
# the failing shapes, both false at the
# succeeding minima shapes, edge present but
# first entry not from 46 when pc 0 comes
# first, and pc 46 visited without the edge
# when it steps elsewhere), plus the edge
# values over the visited list.
EDGE_VALUES = [
    ([282, 803, 7232], False, False),
    ([2, 282, 7232], False, False),
    ([62, 282, 7232], False, False),
    ([0, 282, 7232], False, False),
    ([282, 46, 0, 7232], True, True),
    ([282, 46, 0, 46, 0], True, True),
    ([282, 803, 46, 0], True, True),
    ([282, 0, 46, 0], True, False),
    ([282, 46, 47, 7232], False, False),
]


def edge46_to_0_ok(pcs):
    """Python mirror of Lean edge46To0Ok:
    true exactly when an adjacent pair is
    46 followed by 0. Kernel-decided on
    concrete lists and the visited list in
    remainder_kernel_check; re-derived in
    tests."""
    return any((a, b) == (46, 0)
               for a, b in itertools.pairwise(pcs))


def first_zero_from_46_ok(pcs):
    """Python mirror of Lean
    firstZeroFrom46Ok: true exactly when
    the first index of pc 0 is a successor
    index whose predecessor entry is pc 46.
    Kernel-decided on concrete lists and
    the visited list in
    remainder_kernel_check; re-derived in
    tests."""
    if 0 not in pcs:
        return False
    first = pcs.index(0)
    return first >= 1 and pcs[first - 1] == 46


# Exact failing-edge checker / witness /
# first-edge values kernel-decided in the
# remainder fragment: (pcs,
# failing_edge_ok, witness, first_edge)
# on concrete pc lists at the decided
# shapes (checker true with witness one
# before the first hitting index on the
# failing shapes, both false / none at the
# succeeding minima shapes, checker false
# with the edge present but first entry not
# from 46 when pc 0 comes first, checker
# false with no edge on the [282, 7, 0]
# counterexample shape, and pc 46 visited
# without the edge when it steps
# elsewhere), plus the values over the
# visited list.
FAILING_EDGE_VALUES = [
    ([282, 803, 7232], False, None, None),
    ([2, 282, 7232], False, None, None),
    ([62, 282, 7232], False, None, None),
    ([0, 282, 7232], False, None, None),
    ([282, 46, 0, 7232], True, 1, 1),
    ([282, 46, 0, 46, 0], True, 1, 1),
    ([282, 803, 46, 0], True, 2, 2),
    ([282, 0, 46, 0], False, None, 2),
    ([282, 7, 0], False, None, None),
    ([282, 46, 47, 7232], False, None, None),
    ([46, 0], True, 0, 0),
]


def first_edge_46_to_0(pcs):
    """Python mirror of Lean firstEdge46To0:
    the first index whose entry is pc 46 and
    whose next entry is pc 0, or None.
    Kernel-decided on concrete lists and
    the visited list in
    remainder_kernel_check; re-derived in
    tests."""
    return next(
        (i for i, pair in enumerate(
            itertools.pairwise(pcs))
         if pair == (46, 0)), None)


def failing_edge_witness(pcs):
    """Python mirror of Lean
    failingEdge46To0Witness: some k exactly
    when the first hitting index of pc 0 is
    k + 1 and the first edge occurrence is
    at k, else None. Kernel-decided on
    concrete lists and the visited list in
    remainder_kernel_check; re-derived in
    tests."""
    if 0 not in pcs:
        return None
    first = pcs.index(0)
    if first >= 1 and pcs[first - 1] == 46 \
            and first_edge_46_to_0(pcs) \
            == first - 1:
        return first - 1
    return None


def failing_edge_ok(pcs):
    """Python mirror of Lean
    failingEdge46To0Ok: true exactly when
    the failing-edge witness exists.
    Kernel-decided on concrete lists and
    the visited list in
    remainder_kernel_check; re-derived in
    tests."""
    return failing_edge_witness(pcs) is not None


# Exact witness-index candidate values
# kernel-decided in the remainder fragment:
# (pcs, [(k, candidate_ok)], witness,
# checker_ok) on concrete pc lists at the
# decided shapes (candidate true exactly at
# the witness index on the failing shapes,
# false at the second edge occurrence, at
# the near-miss edge after pc 0 is already
# entered, at the [282, 7, 0] counterexample
# predecessor and at every named index on
# the succeeding minima shapes), plus the
# values over the visited list.
WITNESS_UNIQUE_VALUES = [
    ([282, 803, 7232],
     [(0, False), (1, False)], None, False),
    ([2, 282, 7232],
     [(0, False), (1, False)], None, False),
    ([62, 282, 7232],
     [(0, False), (1, False)], None, False),
    ([0, 282, 7232],
     [(0, False), (1, False)], None, False),
    ([282, 46, 0, 7232],
     [(0, False), (1, True), (2, False)],
     1, True),
    ([282, 46, 0, 46, 0],
     [(1, True), (3, False)], 1, True),
    ([282, 803, 46, 0],
     [(1, False), (2, True)], 2, True),
    ([282, 0, 46, 0],
     [(1, False), (2, False)], None, False),
    ([282, 7, 0],
     [(0, False), (1, False)], None, False),
    ([282, 46, 47, 7232],
     [(1, False)], None, False),
    ([46, 0],
     [(0, True)], 0, True),
]


def failing_witness_index_ok(pcs, k):
    """Python mirror of Lean
    failingWitnessIndexOk: true exactly
    when entry pc 46 at k, entry pc 0 at
    k + 1 and no entry pc 0 below k + 1.
    Kernel-decided on concrete lists and
    the visited list in
    remainder_kernel_check; re-derived in
    tests."""
    return (k + 1 < len(pcs)
            and pcs[k] == 46
            and pcs[k + 1] == 0
            and 0 not in pcs[:k + 1])


def failing_witness_candidates(pcs):
    """Every witness candidate index of a
    pc list by the predicate definition:
    adjacent 46, 0 at i with the first
    hitting index of pc 0 exactly i + 1.
    At most one by
    failingWitnessIndex_unique; re-derived
    in tests."""
    first = pcs.index(0) if 0 in pcs else None
    return [i for i, pair in enumerate(
        itertools.pairwise(pcs))
        if pair == (46, 0) and first == i + 1]


# Exact residual checker values
# kernel-decided in the remainder fragment:
# (pcs, residual_ok, trichotomy_class) on
# concrete pc lists at the decided shapes
# (residual false on the succeeding minima
# shapes and the unique-witness failing
# shapes including the second-edge list,
# residual true on the [0] head-entry list,
# the [282, 0, 46, 0] near miss and the
# [282, 7, 0] counterexample), plus the
# values over the visited list.
RESIDUAL_VALUES = [
    ([282, 803, 7232], False, "succeeding"),
    ([2, 282, 7232], False, "succeeding"),
    ([62, 282, 7232], False, "succeeding"),
    ([0, 282, 7232], True, "residual"),
    ([282, 46, 0, 7232], False,
     "unique-witness"),
    ([282, 46, 0, 46, 0], False,
     "unique-witness"),
    ([282, 803, 46, 0], False,
     "unique-witness"),
    ([282, 0, 46, 0], True, "residual"),
    ([282, 7, 0], True, "residual"),
    ([282, 46, 47, 7232], False,
     "succeeding"),
    ([46, 0], False, "unique-witness"),
    ([0], True, "residual"),
    ([282], False, "succeeding"),
]


def failing_without_witness_ok(pcs):
    """Python mirror of Lean
    failingWithoutWitnessOk: true exactly
    when pc 0 is present and no witness
    index exists. Kernel-decided on
    concrete lists and the visited list in
    remainder_kernel_check; re-derived in
    tests."""
    return (0 in pcs
            and not failing_witness_candidates(
                pcs))


def trichotomy_class(pcs):
    """Python mirror of the Lean
    witness_trichotomy classes: succeeding
    when pc 0 is absent, unique-witness
    when a witness candidate exists, else
    residual. Re-derived in tests."""
    if 0 not in pcs:
        return "succeeding"
    if failing_witness_candidates(pcs):
        return "unique-witness"
    return "residual"


# Exact succeeding checker values
# kernel-decided in the remainder fragment:
# (pcs, halted, checker_ok, succeeding_ok) on
# concrete pc lists at the decided shapes
# (checker true halted on the succeeding
# minima shapes and the pc-46-no-edge shape,
# false halted on the unique-witness shapes,
# false not halted on [282] though
# succeeding, and true halted on the residual
# [282, 7, 0] and [0] shapes while failing,
# so the boundary hypothesis is needed),
# plus the values over the visited list.
SUCCEEDING_VALUES = [
    ([282, 803, 7232], True, True, True),
    ([2, 282, 7232], True, True, True),
    ([62, 282, 7232], True, True, True),
    ([282, 46, 47, 7232], True, True, True),
    ([282], True, True, True),
    ([282], False, False, True),
    ([282, 46, 0], True, False, False),
    ([282, 46, 0, 46, 0], True, False, False),
    ([282, 7, 0], True, True, False),
    ([282, 0, 46, 0], True, False, False),
    ([0], True, True, False),
]


def succeeding_no_edge_halt_ok(pcs, halted):
    """Python mirror of Lean
    succeedingNoEdgeHaltOk: true exactly when
    there is no adjacent pc 46 to pc 0 pair
    and the halt value is true.
    Kernel-decided on concrete lists and the
    visited list in remainder_kernel_check;
    re-derived in tests."""
    return (not edge46_to_0_ok(pcs)
            and bool(halted))


# Exact trichotomy class code values
# kernel-decided in the remainder fragment:
# (pcs, halted, class_code, class_halt_code)
# on concrete pc lists at the decided shapes
# (code 0 halted on the succeeding minima
# shapes, code 1 halted on the
# unique-witness shapes including the
# second-edge list, code 2 halted on the
# residual [282, 7, 0], [282, 0, 46, 0] and
# [0] shapes, and halt code 3 not halted on
# succeeding and unique-witness lists), plus
# the code values over the visited list.
CLASSCODE_VALUES = [
    ([282, 803, 7232], True, 0, 0),
    ([2, 282, 7232], True, 0, 0),
    ([62, 282, 7232], True, 0, 0),
    ([282, 46, 47, 7232], True, 0, 0),
    ([282, 46, 0], True, 1, 1),
    ([282, 46, 0, 46, 0], True, 1, 1),
    ([282, 803, 46, 0], True, 1, 1),
    ([282, 7, 0], True, 2, 2),
    ([282, 0, 46, 0], True, 2, 2),
    ([0], True, 2, 2),
    ([282], False, 0, 3),
    ([282, 46, 0], False, 1, 3),
    ([282, 7, 0], False, 2, 3),
]


def trichotomy_class_ok(pcs):
    """Python mirror of Lean
    trichotomyClassOk: 0 succeeding, 1
    unique-witness, 2 residual.
    Kernel-decided on concrete lists and
    the visited list in
    remainder_kernel_check; re-derived in
    tests."""
    if span_start_succeeding_ok(pcs):
        return 0
    if failing_edge_ok(pcs):
        return 1
    return 2


def trichotomy_class_halt_ok(pcs, halted):
    """Python mirror of Lean
    trichotomyClassHaltOk: the class code
    when halted, 3 when not halted.
    Kernel-decided on concrete lists and
    the visited list in
    remainder_kernel_check; re-derived in
    tests."""
    return (trichotomy_class_ok(pcs)
            if halted else 3)



# Exact class code equality values
# kernel-decided in the remainder fragment:
# (pcs, pcs2, halted, halted2, code_eq,
# halt_code_eq, same_class) on concrete pc
# list pairs at the decided shapes (same
# code within the succeeding, unique-witness
# second-edge and residual late-edge shapes,
# different codes across classes, halt codes
# equal unhalted across classes where the
# class is lost, and halt codes different
# halted across classes and across the halt
# value), plus the equality values over the
# visited list.
CLASSDECIDE_VALUES = [
    ([282, 803, 7232], [282], True, True,
     True, True, True),
    ([2, 282, 7232], [62, 282, 7232], True,
     True, True, True, True),
    ([282, 46, 0], [282, 46, 0, 46, 0], True,
     True, True, True, True),
    ([282, 7, 0], [282, 0, 46, 0], True, True,
     True, True, True),
    ([282, 7, 0], [0], True, True,
     True, True, True),
    ([282, 803, 7232], [282, 46, 0], True,
     True, False, False, False),
    ([282, 46, 0], [282, 7, 0], True, True,
     False, False, False),
    ([282, 803, 7232], [0], True, True,
     False, False, False),
    ([282], [282, 46, 0], False, False,
     False, True, False),
    ([282, 7, 0], [282, 46, 0], False, False,
     False, True, False),
    ([282], [282], False, True,
     True, False, True),
    ([282, 46, 0], [282, 46, 0, 46, 0],
     False, True, True, False, True),
]


def trichotomy_same_class_ok(pcs, pcs2):
    """Python mirror of the Lean
    trichotomyClassOk_eq_iff_same_class
    right side: agreement on the succeeding
    value, unique-witness existence and the
    residual class. Re-derived in tests; the
    code and halt code equalities are
    kernel-decided on concrete pairs and the
    visited list in remainder_kernel_check."""
    return (
        span_start_succeeding_ok(pcs)
        == span_start_succeeding_ok(pcs2)
        and bool(failing_witness_candidates(pcs))
        == bool(failing_witness_candidates(pcs2))
        and failing_without_witness_ok(pcs)
        == failing_without_witness_ok(pcs2))


# Exact class-code checker values
# kernel-decided in the remainder fragment:
# (pcs, halted, halt_code, edge, first_zero,
# residual) on concrete pc lists at the
# decided shapes (succeeding halted code 0
# with no edge; unique-witness halted code 1
# however often the edge occurs later;
# residual halted code 2 with no edge and
# with a late edge, so no edge and halted do
# not imply succeeding and the edge and
# halted do not imply unique-witness;
# unhalted code 3 in every class), plus the
# checker values over the visited list.
CLASSCHECK_VALUES = [
    ([282, 803, 7232], True, 0,
     False, False, False),
    ([282], True, 0, False, False, False),
    ([2, 282, 7232], True, 0,
     False, False, False),
    ([282, 46, 0], True, 1,
     True, True, False),
    ([282, 46, 0, 46, 0], True, 1,
     True, True, False),
    ([282, 7, 0], True, 2,
     False, False, True),
    ([282, 0, 46, 0], True, 2,
     True, False, True),
    ([0], True, 2, False, False, True),
    ([282], False, 3, False, False, False),
    ([282, 46, 0], False, 3,
     True, True, False),
    ([282, 7, 0], False, 3,
     False, False, True),
]


def trichotomy_class_check_ok(pcs, halted):
    """Python mirror of the Lean
    trichotomyClassHaltOk_sound_complete
    semantic conditions: (code0, code1,
    code2, code3) condition values for a pc
    list and halt value. Exactly one holds,
    at the halt code. Re-derived in tests;
    the halt code, edge, first-zero and
    residual values are kernel-decided on
    concrete lists and the visited list in
    remainder_kernel_check."""
    return (
        not edge46_to_0_ok(pcs)
        and not failing_without_witness_ok(pcs)
        and bool(halted),
        span_start_failing_ok(pcs)
        and len(failing_witness_candidates(pcs))
        == 1
        and first_zero_from_46_ok(pcs)
        and bool(halted),
        failing_without_witness_ok(pcs)
        and bool(halted),
        not halted)


# Exact outcome code values kernel-decided
# in the remainder fragment: (pcs, outcome
# class, exec code) on concrete pc lists at
# the decided shapes (succeeding terminal
# code 0 halted and faulted alike;
# unique-witness terminal code 1 however
# often the edge occurs later; residual
# terminal code 2 with no edge and with a
# late edge; running code 3 in every class),
# plus the outcome code over the visited
# list. The terminal kind is not separated.
CLASSEXEC_VALUES = [
    ([282, 803, 7232], "halted", 0),
    ([282, 803, 7232], "fault", 0),
    ([282], "halted", 0),
    ([2, 282, 7232], "fault", 0),
    ([282, 46, 0], "halted", 1),
    ([282, 46, 0], "fault", 1),
    ([282, 46, 0, 46, 0], "fault", 1),
    ([282, 7, 0], "halted", 2),
    ([282, 7, 0], "fault", 2),
    ([282, 0, 46, 0], "fault", 2),
    ([0], "halted", 2),
    ([282], "running", 3),
    ([282, 46, 0], "running", 3),
    ([282, 7, 0], "running", 3),
]


def trichotomy_outcome_ok(pcs, outcome_class):
    """Python mirror of the Lean
    trichotomyOutcomeOk: the trichotomy
    class code when the outcome class is
    terminal (halted or fault), 3 when
    running. Halted and fault give the
    same code. Re-derived in tests; the
    values are kernel-decided on concrete
    lists and the visited list in
    remainder_kernel_check."""
    if outcome_class == "running":
        return 3
    return trichotomy_class_ok(pcs)


def trichotomy_exec_semantic_ok(pcs,
                                outcome_class):
    """Python mirror of the Lean
    trichotomyExecCode_sound_complete
    semantic conditions: (code0, code1,
    code2, code3) condition values for a
    pc list and an outcome class.
    Exactly one holds, at the execution
    code. Re-derived in tests."""
    terminal = outcome_class != "running"
    return (
        not edge46_to_0_ok(pcs)
        and not failing_without_witness_ok(pcs)
        and terminal,
        span_start_failing_ok(pcs)
        and len(failing_witness_candidates(pcs))
        == 1
        and first_zero_from_46_ok(pcs)
        and terminal,
        failing_without_witness_ok(pcs)
        and terminal,
        not terminal)


def span_start_succeeding_ok(pcs):
    """Python mirror of Lean
    spanStartSucceedingOk: true exactly when
    pc 0 is absent. Kernel-decided on
    concrete lists and the visited list in
    remainder_kernel_check; re-derived in
    tests."""
    return 0 not in pcs


def span_start_failing_ok(pcs):
    """Python mirror of Lean
    spanStartFailingOk: true exactly when
    pc 0 is present, the exact opposite of
    the succeeding value. Kernel-decided on
    concrete lists and the visited list in
    remainder_kernel_check; re-derived in
    tests."""
    return 0 in pcs


def span_start_proper_ok(pcs):
    """Python mirror of Lean
    spanStartProperOk: true exactly when
    pc 0 is absent. Kernel-decided on
    concrete lists and the visited list in
    remainder_kernel_check; re-derived in
    tests."""
    return 0 not in pcs


def span_start_first_zero(pcs):
    """Python mirror of Lean
    spanStartFirstZero: the first index of
    pc 0, or None when absent.
    Kernel-decided on concrete lists and
    the visited list in
    remainder_kernel_check; re-derived in
    tests."""
    return pcs.index(0) if 0 in pcs else None


def slice_guard_hull_base(base1, base2):
    """Python mirror of Lean
    sliceGuardHullBase: the later of the two
    bases. Kernel-decided over the pinned
    text in remainder_kernel_check; re-derived
    in tests."""
    return max(base1, base2)


def slice_guard_hull_end(base1, n1, base2, n2):
    """Python mirror of Lean
    sliceGuardHullEnd: the earlier of the two
    ends. Kernel-decided over the pinned text
    in remainder_kernel_check; re-derived in
    tests."""
    return min(base1 + n1, base2 + n2)


def slice_guard_hull_width(base1, n1, base2,
                           n2):
    """Python mirror of Lean
    sliceGuardHullWidth: hull end minus hull
    base. Kernel-decided over the pinned text
    in remainder_kernel_check; re-derived in
    tests."""
    return (slice_guard_hull_end(base1, n1,
                                 base2, n2)
            - slice_guard_hull_base(base1, base2))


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


def slice_guard_compose_minimal(lo, hi,
                                guard_fail):
    """Python mirror of Lean
    sliceGuardComputeMinimal: the pair
    (base, width) computed from the span
    alone, base lo and width to the minimal
    end. Kernel-decided over the pinned text
    in remainder_kernel_check; re-derived in
    tests."""
    return (lo,
            slice_guard_minimal_end(hi, guard_fail)
            - lo)


def remainder_facts(elf, census, cases):
    """Concrete remainder counts for the pinned
    text against the decided visited union:
    callx sites split visited / unvisited,
    abort sites split, 0xaf sites, failing
    guard sites, the concrete failing site
    at pc 323, the slice-guard entry facts
    (last slot opcode, guard decode check at
    pc 7232 and at the entry pc 282, the
    computed pair at the decided spans, the
    failing sites inside the computed entry
    slice, checker values over the visited
    list at, beside and widened past the
    boundary, visited
    extremes, exact span boolean values at
    the decided trace spans inside and
    outside the characterization) and the
    per-case trace spans. Python-derived from
    the pinned fixture, census and decided
    traces, re-derived in tests; the callx
    split, failing count, guard checks at
    pc 282 and pc 7232, checker values, span
    and computed-pair values, failing-site
    membership and interior count and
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
    span = span_facts(cases)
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
        "slice_guard_classexec": {
            "slot_count": len(slots),
            "last_pc": len(slots) - 1,
            "last_opcode": slots[-1][0],
            "last_is_exit": slots[-1][0] == 0x95,
            "guard_decode_ok_last":
                (len(slots) - 1)
                not in guard["fail_sites"],
            "entry_pc": whole["entry_pc"],
            "entry_opcode": slots[282][0],
            "entry_is_lddw": slots[282][0] == 0x18,
            "guard_decode_ok_entry":
                282 not in guard["fail_sites"],
            "checker_proper_base282_n6950":
                slice_guard_checker(
                    visited, 282, 6950, len(slots),
                    set(guard["fail_sites"])),
            "failing_sites_in_entry_slice":
                sum(282 <= pc <= 7232
                    for pc in guard["fail_sites"]),
            "first_failing_site_at_or_after_entry":
                min(pc for pc in guard["fail_sites"]
                    if pc >= 282),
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
            "hull_values": [
                {"lo": lo, "hi": hi,
                 "base1": base1, "n1": n1,
                 "base2": base2, "n2": n2,
                 "hull_base": slice_guard_hull_base(
                     base1, base2),
                 "hull_end": slice_guard_hull_end(
                     base1, n1, base2, n2),
                 "hull_width":
                     slice_guard_hull_width(
                         base1, n1, base2, n2),
                 "span_ok": slice_guard_span_ok(
                     lo, hi,
                     slice_guard_hull_base(
                         base1, base2),
                     slice_guard_hull_width(
                         base1, n1, base2, n2),
                     set(guard["fail_sites"])),
                 "is_minimal":
                     slice_guard_is_minimal_ok(
                         lo, hi,
                         slice_guard_hull_base(
                             base1, base2),
                         slice_guard_hull_width(
                             base1, n1, base2, n2),
                         set(guard["fail_sites"]))}
                for (lo, hi, base1, n1, base2, n2,
                     _hb, _he, _hw, _so, _im)
                in HULL_VALUES],
            "compose_values": [
                {"lo": lo, "hi": hi,
                 "base": slice_guard_compose_minimal(
                     lo, hi,
                     set(guard["fail_sites"]))[0],
                 "width": slice_guard_compose_minimal(
                     lo, hi,
                     set(guard["fail_sites"]))[1],
                 "end": (
                     slice_guard_compose_minimal(
                         lo, hi,
                         set(guard["fail_sites"]))[0]
                     + slice_guard_compose_minimal(
                         lo, hi,
                         set(guard["fail_sites"]))[1]),
                 "span_ok": slice_guard_span_ok(
                     lo, hi,
                     slice_guard_compose_minimal(
                         lo, hi,
                         set(guard["fail_sites"]))[0],
                     slice_guard_compose_minimal(
                         lo, hi,
                         set(guard["fail_sites"]))[1],
                     set(guard["fail_sites"])),
                 "is_minimal":
                     slice_guard_is_minimal_ok(
                         lo, hi,
                         slice_guard_compose_minimal(
                             lo, hi,
                             set(guard[
                                 "fail_sites"]))[0],
                         slice_guard_compose_minimal(
                             lo, hi,
                             set(guard[
                                 "fail_sites"]))[1],
                         set(guard["fail_sites"])),
                 "proper":
                     slice_guard_compose_minimal(
                         lo, hi,
                         set(guard["fail_sites"]))[0]
                     > 0,
                 "width_eq_span_width":
                     slice_guard_compose_minimal(
                         lo, hi,
                         set(guard["fail_sites"]))[1]
                     == hi - lo,
                 "base_eq_entry":
                     slice_guard_compose_minimal(
                         lo, hi,
                         set(guard["fail_sites"]))[0]
                     == 282,
                 "end_in_fail_sites":
                     (slice_guard_compose_minimal(
                         lo, hi,
                         set(guard["fail_sites"]))[0]
                      + slice_guard_compose_minimal(
                          lo, hi,
                          set(guard["fail_sites"]))[1])
                     in set(guard["fail_sites"])}
                for (lo, hi, _b, _w, _e, _so, _im,
                     _pr, _ws, _be, _ef)
                in COMPOSE_VALUES],
            "entry_values": [
                {"lo": lo,
                 "base": slice_guard_compose_minimal(
                     lo, 7232,
                     set(guard["fail_sites"]))[0],
                 "width": slice_guard_compose_minimal(
                     lo, 7232,
                     set(guard["fail_sites"]))[1],
                 "end": (
                     slice_guard_compose_minimal(
                         lo, 7232,
                         set(guard["fail_sites"]))[0]
                     + slice_guard_compose_minimal(
                         lo, 7232,
                         set(guard["fail_sites"]))[1]),
                 "proper":
                     slice_guard_compose_minimal(
                         lo, 7232,
                         set(guard["fail_sites"]))[0]
                     > 0,
                 "base_eq_entry":
                     slice_guard_compose_minimal(
                         lo, 7232,
                         set(guard["fail_sites"]))[0]
                     == 282,
                 "contains_entry":
                     slice_guard_compose_minimal(
                         lo, 7232,
                         set(guard["fail_sites"]))[0]
                     <= 282
                     <= slice_guard_compose_minimal(
                         lo, 7232,
                         set(guard["fail_sites"]))[0]
                     + slice_guard_compose_minimal(
                         lo, 7232,
                         set(guard["fail_sites"]))[1],
                 "span_ok": slice_guard_span_ok(
                     lo, 7232,
                     slice_guard_compose_minimal(
                         lo, 7232,
                         set(guard["fail_sites"]))[0],
                     slice_guard_compose_minimal(
                         lo, 7232,
                         set(guard["fail_sites"]))[1],
                     set(guard["fail_sites"])),
                 "is_minimal":
                     slice_guard_is_minimal_ok(
                         lo, 7232,
                         slice_guard_compose_minimal(
                             lo, 7232,
                             set(guard[
                                 "fail_sites"]))[0],
                         slice_guard_compose_minimal(
                             lo, 7232,
                             set(guard[
                                 "fail_sites"]))[1],
                         set(guard["fail_sites"])),
                 "reaches_zero": lo == 0,
                 "proper_exists": lo > 0}
                for (lo, _b, _w, _e, _pr, _be, _ce,
                     _so, _im, _rz, _pe)
                in ENTRY_VALUES],
            "entry_classification": {
                "entry_pc": 282,
                "total_cases": span["total_cases"],
                "reaches_zero_count": sum(
                    row["reaches_zero"]
                    for row in span["rows"]),
                "past_zero_count": sum(
                    not row["reaches_zero"]
                    for row in span["rows"]),
                "failing_count": sum(
                    row["trace_min"] == 0
                    for row in span["rows"]),
                "succeeding_count": sum(
                    row["trace_min"] > 0
                    for row in span["rows"]),
                "trace_minima":
                    span["trace_minima"],
                "nonzero_minimum_labels": [
                    row["label"] for row in
                    span["nonzero_minimum_cases"]],
            },
            "witness_values": [
                {"pcs": pcs,
                 "checker_ok":
                     span_start_proper_ok(pcs),
                 "first_zero":
                     span_start_first_zero(pcs)}
                for pcs, _ok, _first
                in WITNESS_VALUES],
            "visited_checker_ok":
                span_start_proper_ok(
                    census["visited_sites"]),
            "visited_first_zero":
                span_start_first_zero(
                    census["visited_sites"]),
            "pc46_opcode": slots[46][0],
            "pc46_imm": struct.unpack(
                "<i", slots[46][4:8])[0],
            "pc46_target": 46 + 1 + struct.unpack(
                "<i", slots[46][4:8])[0],
            "classify_values": [
                {"pcs": pcs,
                 "succeeding_ok":
                     span_start_succeeding_ok(pcs),
                 "failing_ok":
                     span_start_failing_ok(pcs)}
                for pcs, _sok, _fok
                in CLASSIFY_VALUES],
            "visited_succeeding_ok":
                span_start_succeeding_ok(
                    census["visited_sites"]),
            "visited_failing_ok":
                span_start_failing_ok(
                    census["visited_sites"]),
            "classify_classification": {
                "total_cases": span["total_cases"],
                "succeeding_count":
                    span["succeeding_count"],
                "failing_count":
                    span["failing_count"],
                "failing_first_zero_all_successor":
                    span["failing_first_zero_"
                         "all_successor"],
                "predecessor_edge_counts":
                    span["predecessor_edge_counts"],
                "trace_minima": span["trace_minima"],
            },
            "edge_values": [
                {"pcs": pcs,
                 "edge46_to_0_ok":
                     edge46_to_0_ok(pcs),
                 "first_zero_from_46_ok":
                     first_zero_from_46_ok(pcs)}
                for pcs, _eok, _fok
                in EDGE_VALUES],
            "visited_edge46_to_0_ok":
                edge46_to_0_ok(
                    census["visited_sites"]),
            "visited_first_zero_from_46_ok":
                first_zero_from_46_ok(
                    census["visited_sites"]),
            "edge_classification": {
                "total_cases": span["total_cases"],
                "succeeding_count":
                    span["succeeding_count"],
                "failing_count":
                    span["failing_count"],
                "failing_first_zero_from_46_count":
                    span["failing_first_zero_"
                         "from_46_count"],
                "succeeding_pc46_visit_count":
                    span["succeeding_pc46_"
                         "visit_count"],
                "succeeding_edge46_count":
                    span["succeeding_edge46_count"],
                "pc46_visit_total":
                    span["pc46_visit_total"],
                "edge46_to_0_total":
                    span["edge46_to_0_total"],
                "succeeding_below_entry_count":
                    span["succeeding_below_"
                         "entry_count"],
                "succeeding_at_entry_count":
                    span["succeeding_at_"
                         "entry_count"],
                "succeeding_minima":
                    span["succeeding_minima"],
                "trace_minima": span["trace_minima"],
            },
            "failing_edge_values": [
                {"pcs": pcs,
                 "failing_edge_ok":
                     failing_edge_ok(pcs),
                 "witness":
                     failing_edge_witness(pcs),
                 "first_edge":
                     first_edge_46_to_0(pcs)}
                for pcs, _ok, _wit, _first
                in FAILING_EDGE_VALUES],
            "visited_failing_edge_ok":
                failing_edge_ok(
                    census["visited_sites"]),
            "visited_failing_edge_witness":
                failing_edge_witness(
                    census["visited_sites"]),
            "visited_first_edge":
                first_edge_46_to_0(
                    census["visited_sites"]),
            "failing_edge_classification": {
                "total_cases": span["total_cases"],
                "succeeding_count":
                    span["succeeding_count"],
                "failing_count":
                    span["failing_count"],
                "failing_edge_count":
                    span["failing_edge_count"],
                "succeeding_failing_edge_count":
                    span["succeeding_failing_"
                         "edge_count"],
                "boundary_hypothesis_count":
                    span["boundary_hypothesis_"
                         "count"],
                "failing_edge_witness_min":
                    span["failing_edge_witness_"
                         "min"],
                "failing_edge_witness_max":
                    span["failing_edge_witness_"
                         "max"],
                "first_edge_equals_witness_count":
                    span["first_edge_equals_"
                         "witness_count"],
                "trace_minima": span["trace_minima"],
            },
            "witness_unique_values": [
                {"pcs": pcs,
                 "candidates": [
                     {"k": k,
                      "candidate_ok":
                          failing_witness_index_ok(
                              pcs, k)}
                     for k, _ok in cands],
                 "witness":
                     failing_edge_witness(pcs),
                 "checker_ok":
                     failing_edge_ok(pcs),
                 "candidate_indices":
                     failing_witness_candidates(
                         pcs)}
                for pcs, cands, _wit, _ok
                in WITNESS_UNIQUE_VALUES],
            "visited_witness_candidate_ok_0":
                failing_witness_index_ok(
                    census["visited_sites"], 0),
            "visited_witness_candidates":
                failing_witness_candidates(
                    census["visited_sites"]),
            "witness_unique_classification": {
                "total_cases": span["total_cases"],
                "succeeding_count":
                    span["succeeding_count"],
                "failing_count":
                    span["failing_count"],
                "unique_witness_count":
                    span["unique_witness_count"],
                "failing_no_witness_count":
                    span["failing_no_witness_"
                         "count"],
                "succeeding_no_witness_count":
                    span["succeeding_no_witness_"
                         "count"],
                "witness_candidate_total":
                    span["witness_candidate_"
                         "total"],
                "failing_multiple_edge_count":
                    span["failing_multiple_edge_"
                         "count"],
                "multiple_edge_unique_witness_"
                "count":
                    span["multiple_edge_unique_"
                         "witness_count"],
                "boundary_hypothesis_count":
                    span["boundary_hypothesis_"
                         "count"],
                "trace_minima": span["trace_minima"],
            },
            "residual_values": [
                {"pcs": pcs,
                 "residual_ok":
                     failing_without_witness_ok(
                         pcs),
                 "trichotomy_class":
                     trichotomy_class(pcs)}
                for pcs, _ok, _cls
                in RESIDUAL_VALUES],
            "visited_residual_ok":
                failing_without_witness_ok(
                    census["visited_sites"]),
            "visited_trichotomy_class":
                trichotomy_class(
                    census["visited_sites"]),
            "residual_classification": {
                "total_cases": span["total_cases"],
                "succeeding_count":
                    span["succeeding_count"],
                "unique_witness_count":
                    span["unique_witness_count"],
                "residual_count":
                    span["residual_count"],
                "trichotomy_counts":
                    span["trichotomy_counts"],
                "boundary_hypothesis_count":
                    span["boundary_hypothesis_"
                         "count"],
                "trace_minima": span["trace_minima"],
            },
            "succeeding_values": [
                {"pcs": pcs,
                 "halted": halted,
                 "checker_ok":
                     succeeding_no_edge_halt_ok(
                         pcs, halted),
                 "succeeding_ok":
                     span_start_succeeding_ok(pcs)}
                for pcs, halted, _ok, _sok
                in SUCCEEDING_VALUES],
            "visited_succeeding_no_edge_halt_ok":
                succeeding_no_edge_halt_ok(
                    census["visited_sites"], True),
            "visited_no_edge_ok":
                not edge46_to_0_ok(
                    census["visited_sites"]),
            "succeeding_classification": {
                "total_cases": span["total_cases"],
                "succeeding_count":
                    span["succeeding_count"],
                "unique_witness_count":
                    span["unique_witness_count"],
                "residual_count":
                    span["residual_count"],
                "halt_counts": span["halt_counts"],
                "halted_count":
                    span["halted_count"],
                "no_edge_count":
                    span["no_edge_count"],
                "edge_trace_count":
                    span["edge_trace_count"],
                "succeeding_no_edge_halt_count":
                    span["succeeding_no_edge_"
                         "halt_count"],
                "succeeding_and_halted_count":
                    span["succeeding_and_"
                         "halted_count"],
                "failing_no_edge_halt_count":
                    span["failing_no_edge_"
                         "halt_count"],
                "succeeding_halted_count":
                    span["succeeding_halted_"
                         "count"],
                "boundary_hypothesis_count":
                    span["boundary_hypothesis_"
                         "count"],
                "trace_minima": span["trace_minima"],
            },
            "classcode_values": [
                {"pcs": pcs,
                 "halted": halted,
                 "class_code":
                     trichotomy_class_ok(pcs),
                 "class_halt_code":
                     trichotomy_class_halt_ok(
                         pcs, halted)}
                for pcs, halted, _code, _hcode
                in CLASSCODE_VALUES],
            "visited_class_code":
                trichotomy_class_ok(
                    census["visited_sites"]),
            "visited_class_halt_code":
                trichotomy_class_halt_ok(
                    census["visited_sites"], True),
            "classcode_classification": {
                "total_cases": span["total_cases"],
                "class_code_counts":
                    span["class_code_counts"],
                "class_halt_code_counts":
                    span["class_halt_code_counts"],
                "succeeding_count":
                    span["succeeding_count"],
                "unique_witness_count":
                    span["unique_witness_count"],
                "residual_count":
                    span["residual_count"],
                "halt_counts": span["halt_counts"],
                "halted_count":
                    span["halted_count"],
                "boundary_hypothesis_count":
                    span["boundary_hypothesis_"
                         "count"],
                "trace_minima": span["trace_minima"],
            },
            "classdecide_values": [
                {"pcs": pcs,
                 "pcs2": pcs2,
                 "halted": halted,
                 "halted2": halted2,
                 "code_eq":
                     trichotomy_class_ok(pcs)
                     == trichotomy_class_ok(pcs2),
                 "halt_code_eq":
                     trichotomy_class_halt_ok(
                         pcs, halted)
                     == trichotomy_class_halt_ok(
                         pcs2, halted2),
                 "same_class":
                     trichotomy_same_class_ok(
                         pcs, pcs2)}
                for pcs, pcs2, halted, halted2,
                _eq, _heq, _same
                in CLASSDECIDE_VALUES],
            "visited_code_eq_residual":
                trichotomy_class_ok(
                    census["visited_sites"])
                == trichotomy_class_ok(
                    [282, 7, 0]),
            "visited_code_eq_succeeding":
                trichotomy_class_ok(
                    census["visited_sites"])
                == trichotomy_class_ok([282]),
            "visited_halt_code_eq_residual":
                trichotomy_class_halt_ok(
                    census["visited_sites"], True)
                == trichotomy_class_halt_ok(
                    [282, 7, 0], True),
            "classdecide_classification": {
                "total_cases": span["total_cases"],
                "class_code_counts":
                    span["class_code_counts"],
                "class_halt_code_counts":
                    span["class_halt_code_counts"],
                "succeeding_count":
                    span["succeeding_count"],
                "unique_witness_count":
                    span["unique_witness_count"],
                "residual_count":
                    span["residual_count"],
                "same_code_pair_count":
                    span["same_code_pair_count"],
                "diff_code_pair_count":
                    span["diff_code_pair_count"],
                "same_halt_code_pair_count":
                    span["same_halt_code_"
                         "pair_count"],
                "code_eq_same_class_pair_count":
                    span["code_eq_same_class_"
                         "pair_count"],
                "halt_counts": span["halt_counts"],
                "halted_count":
                    span["halted_count"],
                "boundary_hypothesis_count":
                    span["boundary_hypothesis_"
                         "count"],
                "trace_minima": span["trace_minima"],
            },
                        "classcheck_values": [
                {"pcs": pcs,
                 "halted": halted,
                 "halt_code":
                     trichotomy_class_halt_ok(
                         pcs, halted),
                 "edge": edge46_to_0_ok(pcs),
                 "first_zero":
                     first_zero_from_46_ok(pcs),
                 "residual":
                     failing_without_witness_ok(
                         pcs)}
                for pcs, halted, _code, _edge,
                _first, _res
                in CLASSCHECK_VALUES],
            "visited_halt_code_check":
                trichotomy_class_halt_ok(
                    census["visited_sites"], True),
            "visited_edge_check":
                edge46_to_0_ok(
                    census["visited_sites"]),
            "visited_first_zero_check":
                first_zero_from_46_ok(
                    census["visited_sites"]),
            "visited_residual_check":
                failing_without_witness_ok(
                    census["visited_sites"]),
            "classcheck_classification": {
                "total_cases": span["total_cases"],
                "class_code_counts":
                    span["class_code_counts"],
                "class_halt_code_counts":
                    span["class_halt_code_counts"],
                "code0_semantic_count":
                    span["code0_semantic_count"],
                "code1_semantic_count":
                    span["code1_semantic_count"],
                "code2_semantic_count":
                    span["code2_semantic_count"],
                "code3_semantic_count":
                    span["code3_semantic_count"],
                "checker_sound_complete_count":
                    span["checker_sound_"
                         "complete_count"],
                "halt_counts": span["halt_counts"],
                "halted_count":
                    span["halted_count"],
                "trace_minima": span["trace_minima"],
            },
            "exec_values": [
                {"pcs": pcs,
                 "outcome_class": oc,
                 "exec_code":
                     trichotomy_outcome_ok(
                         pcs, oc)}
                for pcs, oc, _code
                in CLASSEXEC_VALUES],
            "visited_exec_halted_code":
                trichotomy_outcome_ok(
                    census["visited_sites"],
                    "halted"),
            "visited_exec_fault_code":
                trichotomy_outcome_ok(
                    census["visited_sites"],
                    "fault"),
            "visited_exec_running_code":
                trichotomy_outcome_ok(
                    census["visited_sites"],
                    "running"),
            "exec_classification": {
                "total_cases": span["total_cases"],
                "exec_code_counts":
                    span["exec_code_counts"],
                "outcome_class_counts":
                    span["outcome_class_counts"],
                "exec_cross_tab":
                    span["exec_cross_tab"],
                "exec_sound_complete_count":
                    span["exec_sound_"
                         "complete_count"],
                "exec_eq_class_code_count":
                    span["exec_eq_class_"
                         "code_count"],
                "halt_counts": span["halt_counts"],
                "halted_count":
                    span["halted_count"],
                "trace_minima": span["trace_minima"],
            },
"witness_classification": {
                "total_cases": span["total_cases"],
                "checker_true_count":
                    span["checker_true_count"],
                "checker_false_count":
                    span["checker_false_count"],
                "first_zero_index_min":
                    span["first_zero_index_min"],
                "first_zero_index_max":
                    span["first_zero_index_max"],
                "predecessor_pcs":
                    span["predecessor_pcs"],
                "predecessor_counts":
                    span["predecessor_counts"],
                "zero_count_min":
                    span["zero_count_min"],
                "zero_count_max":
                    span["zero_count_max"],
                "zero_counts": span["zero_counts"],
                "trace_minima": span["trace_minima"],
            },
            "span": span,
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
    bound = rem["slice_guard_classexec"]
    lines = [
        "-- Generated by "
        "proof/sbpf_slice_guard_classexec.py",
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
        "-- Guard decode check at the entry pc",
        "-- (guardDecodeOk_of_opcode_ne): pc 282",
        "-- is opcode 0xbf, not an lddw, so the",
        "-- computed entry slice starts at a",
        "-- passing guard slot.",
        "set_option maxRecDepth 100000 in",
        "example : guardDecodeOk spanFProg "
        "282 = true",
        "    := by decide +kernel",
        "",
        "-- Checker over the visited union at",
        "-- the proper computed entry slice",
        "-- (sliceGuardComputeMinimal at lo 282,",
        "-- hi 7232 is base 282, N 6950): false,",
        "-- since the union contains pc 0; the",
        "-- proper slice satisfies only for",
        "-- traces whose span minimum is 282.",
        "set_option maxRecDepth 100000 in",
        "example : sliceGuardConditionOnPcs",
        "    spanFProg 282 6950 spanVisited "
        "= false",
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
        "-- Hull base / end / width at the",
        "-- decided spans and the failing-hi",
        "-- span (sliceGuardHullBase,",
        "-- sliceGuardHullEnd,",
        "-- sliceGuardHullWidth,",
        "-- sliceGuardSpanShape_hull,",
        "-- sliceGuardHull_eq_minimal_iff_of_",
        "-- spanShape): the canonical one-sided",
        "-- widenings and the minimal slice with",
        "-- a wider slice hull to the minimal",
        "-- slice; hulls tight on one side only",
        "-- or on neither satisfy but are not",
        "-- minimal; ending exactly at hi 323",
        "-- does not satisfy.",
    ]
    for row in bound["hull_values"]:
        hull_base = (
            f"sliceGuardHullBase {row['base1']} "
            f"{row['base2']}")
        hull_end = (
            f"sliceGuardHullEnd {row['base1']} "
            f"{row['n1']} {row['base2']} "
            f"{row['n2']}")
        hull_width = (
            f"sliceGuardHullWidth {row['base1']} "
            f"{row['n1']} {row['base2']} "
            f"{row['n2']}")
        lines += [
            "set_option maxRecDepth 100000 in",
            f"example : {hull_base}"
            f" = {row['hull_base']}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            f"example : {hull_end}"
            f" = {row['hull_end']}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            f"example : {hull_width}"
            f" = {row['hull_width']}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            "example : sliceGuardSpanShapeOk "
            f"spanFProg {row['lo']} {row['hi']} "
            f"({hull_base}) ({hull_width})"
            f" = {str(row['span_ok']).lower()}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            "example : sliceGuardIsMinimalOk "
            f"spanFProg {row['lo']} {row['hi']} "
            f"({hull_base}) ({hull_width})"
            f" = {str(row['is_minimal']).lower()}",
            "    := by decide +kernel",
            "",
        ]
    lines += [
        "-- Computed pair and composed bound at",
        "-- the decided spans and the failing-hi",
        "-- span (sliceGuardComputeMinimal,",
        "-- sliceGuardComputeMinimal_width_eq_",
        "-- of_guardOk, _width_eq_succ_of_",
        "-- guardFail, _width_bounds,",
        "-- _base_eq_entry_iff,",
        "-- _end_not_mem_failSites_of_guardOk):",
        "-- lo 282, hi 7232 computes the proper",
        "-- entry slice base 282, width 6950,",
        "-- end 7232, width exactly the span",
        "-- width, base exactly the entry pc,",
        "-- end not a failing site; lo 0",
        "-- computes the whole text, not proper,",
        "-- base not the entry pc; lo 282,",
        "-- hi 323 computes width 42, one more",
        "-- than the span width, end 324, one",
        "-- past the failing site 323 and not",
        "-- itself a failing site.",
    ]
    for row in bound["compose_values"]:
        pair = ("sliceGuardComputeMinimal "
                f"spanFProg {row['lo']} "
                f"{row['hi']}")
        lines += [
            "set_option maxRecDepth 100000 in",
            f"example : ({pair}).1"
            f" = {row['base']}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            f"example : ({pair}).2"
            f" = {row['width']}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            f"example : ({pair}).1 + ({pair}).2"
            f" = {row['end']}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            "example : sliceGuardSpanShapeOk "
            f"spanFProg {row['lo']} {row['hi']} "
            f"(({pair}).1) (({pair}).2)"
            f" = {str(row['span_ok']).lower()}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            "example : sliceGuardIsMinimalOk "
            f"spanFProg {row['lo']} {row['hi']} "
            f"(({pair}).1) (({pair}).2)"
            f" = {str(row['is_minimal']).lower()}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            f"example : decide (0 < ({pair}).1)"
            f" = {str(row['proper']).lower()}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            f"example : decide (({pair}).2"
            f" = {row['hi']} - {row['lo']})"
            " = "
            f"{str(row['width_eq_span_width']).lower()}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            f"example : decide (({pair}).1 = 282)"
            " = "
            f"{str(row['base_eq_entry']).lower()}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            "example : decide ("
            f"({pair}).1 + ({pair}).2"
            " \u2208 guardDecodeFailSites spanFProg)"
            " = "
            f"{str(row['end_in_fail_sites']).lower()}",
            "    := by decide +kernel",
            "",
        ]
    lines += [
        "-- Entry criterion at the decided",
        "-- minima, hi 7232",
        "-- (sliceGuardComputeMinimal_entry282_",
        "-- concrete, serEntryTraceSpan_lo_eq_",
        "-- zero_iff_zero_mem): lo 0 computes",
        "-- the whole text, not proper, the",
        "-- failing shape; lo 2, 62 and 282",
        "-- compute proper slices containing",
        "-- 282, base exactly the entry pc",
        "-- exactly at lo 282, the succeeding",
        "-- shapes.",
    ]
    for row in bound["entry_values"]:
        pair = ("sliceGuardComputeMinimal "
                f"spanFProg {row['lo']} 7232")
        lines += [
            "set_option maxRecDepth 100000 in",
            f"example : ({pair}).1"
            f" = {row['base']}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            f"example : ({pair}).2"
            f" = {row['width']}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            f"example : ({pair}).1 + ({pair}).2"
            f" = {row['end']}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            f"example : decide (0 < ({pair}).1)"
            f" = {str(row['proper']).lower()}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            f"example : decide (({pair}).1 = 282)"
            " = "
            f"{str(row['base_eq_entry']).lower()}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            "example : decide ("
            f"({pair}).1 \u2264 282 \u2227 282 \u2264 "
            f"({pair}).1 + ({pair}).2) = "
            f"{str(row['contains_entry']).lower()}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            "example : sliceGuardSpanShapeOk "
            f"spanFProg {row['lo']} 7232 "
            f"(({pair}).1) (({pair}).2)"
            f" = {str(row['span_ok']).lower()}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            "example : sliceGuardIsMinimalOk "
            f"spanFProg {row['lo']} 7232 "
            f"(({pair}).1) (({pair}).2)"
            f" = {str(row['is_minimal']).lower()}",
            "    := by decide +kernel",
            "",
        ]
    lines += [
        "-- Span-start checker and first-zero",
        "-- witness on concrete pc lists",
        "-- (spanStartProperOk_eq_true_iff,",
        "-- spanStartFirstZero_eq_some_iff):",
        "-- true / none at the succeeding",
        "-- minima shapes, false with the exact",
        "-- first hitting index after the pc 46",
        "-- predecessor on the failing shapes.",
    ]
    for row in bound["witness_values"]:
        first = ("none" if row["first_zero"] is None
                 else f"some {row['first_zero']}")
        lines += [
            "set_option maxRecDepth 100000 in",
            "example : spanStartProperOk "
            f"{row['pcs']} = "
            f"{str(row['checker_ok']).lower()}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            "example : spanStartFirstZero "
            f"{row['pcs']} = {first}",
            "    := by decide +kernel",
            "",
        ]
    lines += [
        "-- Succeeding / failing class boolean",
        "-- values on concrete pc lists",
        "-- (spanStartSucceedingOk_eq_true_iff,",
        "-- spanStartFailingOk_eq_true_iff,",
        "-- spanStart_classify_ok_dichotomy):",
        "-- exact opposites on every list,",
        "-- succeeding at the succeeding minima",
        "-- shapes, failing after the pc 46",
        "-- predecessor on the failing shapes.",
    ]
    for row in bound["classify_values"]:
        lines += [
            "set_option maxRecDepth 100000 in",
            "example : spanStartSucceedingOk "
            f"{row['pcs']} = "
            f"{str(row['succeeding_ok']).lower()}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            "example : spanStartFailingOk "
            f"{row['pcs']} = "
            f"{str(row['failing_ok']).lower()}",
            "    := by decide +kernel",
            "",
        ]
    lines += [
        "-- Pc 46 to pc 0 edge boolean values",
        "-- on concrete pc lists",
        "-- (edge46To0Ok_eq_true_iff,",
        "-- firstZeroFrom46Ok_eq_true_iff,",
        "-- firstZeroFrom46Ok_true_imp,",
        "-- spanStartSucceedingOk_true_imp_",
        "-- edge_false): both true on the",
        "-- failing shapes, both false at the",
        "-- succeeding minima shapes, edge",
        "-- present but first entry not from",
        "-- 46 when pc 0 comes first, and pc 46",
        "-- visited without the edge when it",
        "-- steps to 47.",
    ]
    for row in bound["edge_values"]:
        lines += [
            "set_option maxRecDepth 100000 in",
            "example : edge46To0Ok "
            f"{row['pcs']} = "
            f"{str(row['edge46_to_0_ok']).lower()}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            "example : firstZeroFrom46Ok "
            f"{row['pcs']} = "
            f"{str(row['first_zero_from_46_ok']).lower()}",
            "    := by decide +kernel",
            "",
        ]
    lines += [
        "-- Edge values over the visited union:",
        "-- edge false (the union is sorted, so",
        "-- 46 is not adjacent to 0) and",
        "-- first-zero-from-46 false (pc 0 at",
        "-- the head); the edge classification",
        "-- is per trace, not for the union.",
        "set_option maxRecDepth 100000 in",
        "example : edge46To0Ok spanVisited",
        "    = false",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : firstZeroFrom46Ok",
        "    spanVisited = false",
        "    := by decide +kernel",
        "",
    ]
    lines += [
        "-- Failing-edge checker / witness /",
        "-- first-edge values on concrete pc",
        "-- lists",
        "-- (failingEdge46To0Ok_eq_true_iff,",
        "-- failingEdge46To0Witness_unique,",
        "-- firstZeroFrom46Ok_iff_",
        "-- failingEdge46To0Ok,",
        "-- failing_without_edge_",
        "-- counterexample): checker true with",
        "-- witness one before the first",
        "-- hitting index on the failing",
        "-- shapes, false / none at the",
        "-- succeeding minima shapes, false",
        "-- with the edge present but first",
        "-- entry not from 46, and false with",
        "-- no edge on [282, 7, 0].",
    ]
    for row in bound["failing_edge_values"]:
        wit = ("none" if row["witness"] is None
               else f"some {row['witness']}")
        first = ("none"
                 if row["first_edge"] is None
                 else f"some {row['first_edge']}")
        lines += [
            "set_option maxRecDepth 100000 in",
            "example : failingEdge46To0Ok "
            f"{row['pcs']} = "
            f"{str(row['failing_edge_ok']).lower()}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            "example : failingEdge46To0Witness "
            f"{row['pcs']} = {wit}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            "example : firstEdge46To0 "
            f"{row['pcs']} = {first}",
            "    := by decide +kernel",
            "",
        ]
    lines += [
        "-- Failing-edge values over the",
        "-- visited union: checker false,",
        "-- witness none, first-edge none (the",
        "-- union is sorted, so 46 is not",
        "-- adjacent to 0, and pc 0 sits at",
        "-- the head); the checker is per",
        "-- trace, not for the union.",
        "set_option maxRecDepth 100000 in",
        "example : failingEdge46To0Ok",
        "    spanVisited = false",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : failingEdge46To0Witness",
        "    spanVisited = none",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : firstEdge46To0 spanVisited",
        "    = none",
        "    := by decide +kernel",
        "",
    ]
    lines += [
        "-- Witness-index candidate values on",
        "-- concrete pc lists",
        "-- (failingWitnessIndexOk_eq_true_",
        "-- iff, failingWitnessIndex_unique,",
        "-- failingWitnessIndex_second_edge,",
        "-- failingWitnessIndex_near_miss,",
        "-- spanStartSucceedingOk_true_imp_",
        "-- no_witness): candidate true",
        "-- exactly at the witness index,",
        "-- false at the second edge",
        "-- occurrence, at the near-miss edge",
        "-- and on the succeeding shapes.",
    ]
    for row in bound["witness_unique_values"]:
        for cand in row["candidates"]:
            lines += [
                "set_option maxRecDepth 100000 in",
                "example : failingWitnessIndexOk "
                f"{row['pcs']} {cand['k']} = "
                f"{str(cand['candidate_ok']).lower()}",
                "    := by decide +kernel",
                "",
            ]
    lines += [
        "-- Witness-index candidate over the",
        "-- visited union at index 0: false",
        "-- (pc 0 sits at the head, so no",
        "-- witness index exists for the",
        "-- union); uniqueness is per trace,",
        "-- not for the union.",
        "set_option maxRecDepth 100000 in",
        "example : failingWitnessIndexOk",
        "    spanVisited 0 = false",
        "    := by decide +kernel",
        "",
    ]
    lines += [
        "-- Residual checker values on",
        "-- concrete pc lists",
        "-- (failingWithoutWitnessOk_eq_true_",
        "-- iff, witness_trichotomy,",
        "-- failingWithoutWitness_examples):",
        "-- true exactly on the residual",
        "-- shapes, false on the succeeding",
        "-- and unique-witness shapes.",
    ]
    for row in bound["residual_values"]:
        lines += [
            "set_option maxRecDepth 100000 in",
            "example : failingWithoutWitnessOk "
            f"{row['pcs']} = "
            f"{str(row['residual_ok']).lower()}",
            "    := by decide +kernel",
            "",
        ]
    lines += [
        "-- Residual checker over the visited",
        "-- union: true (pc 0 sits at the",
        "-- head, so the union itself is",
        "-- residual); the trichotomy is per",
        "-- trace, not for the union.",
        "set_option maxRecDepth 100000 in",
        "example : failingWithoutWitnessOk",
        "    spanVisited = true",
        "    := by decide +kernel",
        "",
    ]
    lines += [
        "-- Succeeding no-edge halt checker",
        "-- values on concrete pc lists",
        "-- (succeedingNoEdgeHaltOk_eq_true_",
        "-- iff_of_not_residual,",
        "-- succeedingNoEdgeHalt_examples):",
        "-- true halted on the succeeding",
        "-- shapes, false halted on the",
        "-- unique-witness shapes, false not",
        "-- halted on [282], and true halted",
        "-- on the residual shapes while",
        "-- failing.",
    ]
    for row in bound["succeeding_values"]:
        lines += [
            "set_option maxRecDepth 100000 in",
            "example : succeedingNoEdgeHaltOk "
            f"{row['pcs']} "
            f"{str(row['halted']).lower()} = "
            f"{str(row['checker_ok']).lower()}",
            "    := by decide +kernel",
            "",
        ]
    lines += [
        "-- Succeeding checker over the",
        "-- visited union halted: true (no",
        "-- adjacent 46, 0 pair in the sorted",
        "-- union), though the union itself",
        "-- is residual and not succeeding;",
        "-- the checker is per trace under",
        "-- the boundary hypothesis, not for",
        "-- the union.",
        "set_option maxRecDepth 100000 in",
        "example : succeedingNoEdgeHaltOk",
        "    spanVisited true = true",
        "    := by decide +kernel",
        "",
    ]
    lines += [
        "-- Trichotomy class code values on",
        "-- concrete pc lists",
        "-- (trichotomyClassOk_eq_zero_iff,",
        "-- trichotomyClassOk_eq_one_iff,",
        "-- trichotomyClassOk_eq_two_iff,",
        "-- trichotomyClassHaltOk_eq_three_",
        "-- iff, trichotomyClass_examples):",
        "-- code 0 succeeding, 1",
        "-- unique-witness, 2 residual with",
        "-- no edge and with a late edge,",
        "-- halt code 3 exactly not halted.",
    ]
    for row in bound["classcode_values"]:
        lines += [
            "set_option maxRecDepth 100000 in",
            "example : trichotomyClassOk "
            f"{row['pcs']} = {row['class_code']}",
            "    := by decide +kernel",
            "",
            "set_option maxRecDepth 100000 in",
            "example : trichotomyClassHaltOk "
            f"{row['pcs']} "
            f"{str(row['halted']).lower()} = "
            f"{row['class_halt_code']}",
            "    := by decide +kernel",
            "",
        ]
    lines += [
        "-- Class code over the visited",
        "-- union: 2 (pc 0 at the head with",
        "-- no witness index, so the union",
        "-- itself is residual), halt code",
        "-- 2 halted; the code is per trace,",
        "-- not for the union.",
        "set_option maxRecDepth 100000 in",
        "example : trichotomyClassOk",
        "    spanVisited = 2",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : trichotomyClassHaltOk",
        "    spanVisited true = 2",
        "    := by decide +kernel",
        "",
    ]
    lines += [
        "-- Trichotomy class code equality",
        "-- values on concrete pc list pairs",
        "-- (trichotomyClassOk_eq_iff_same_",
        "-- class, trichotomyClassHaltOk_eq_",
        "-- iff, trichotomyClass_decide_",
        "-- examples): same code exactly",
        "-- within a class, halt codes equal",
        "-- unhalted across classes where",
        "-- the class is lost.",
    ]
    for row in bound["classdecide_values"]:
        eq = "=" if row["code_eq"] else "\u2260"
        lines += [
            "set_option maxRecDepth 100000 in",
            "example : trichotomyClassOk "
            f"{row['pcs']} {eq} "
            "trichotomyClassOk "
            f"{row['pcs2']}",
            "    := by decide +kernel",
            "",
        ]
        heq = "=" if row["halt_code_eq"] else "\u2260"
        lines += [
            "set_option maxRecDepth 100000 in",
            "example : trichotomyClassHaltOk "
            f"{row['pcs']} "
            f"{str(row['halted']).lower()} {heq} "
            "trichotomyClassHaltOk "
            f"{row['pcs2']} "
            f"{str(row['halted2']).lower()}",
            "    := by decide +kernel",
            "",
        ]
    lines += [
        "-- Class code equality over the",
        "-- visited union: the union codes",
        "-- with the residual lists and not",
        "-- with the succeeding lists, halt",
        "-- code likewise halted; the code",
        "-- is per trace, not for the union.",
        "set_option maxRecDepth 100000 in",
        "example : trichotomyClassOk",
        "    spanVisited",
        "    = trichotomyClassOk [282, 7, 0]",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : trichotomyClassOk",
        "    spanVisited",
        "    \u2260 trichotomyClassOk [282]",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : trichotomyClassHaltOk",
        "    spanVisited true",
        "    = trichotomyClassHaltOk",
        "        [282, 7, 0] true",
        "    := by decide +kernel",
        "",
    ]
    lines += [
        "-- Class-code checker values on",
        "-- concrete pc lists",
        "-- (trichotomyClassHaltOk_sound_",
        "-- complete, trichotomyClassCheck_",
        "-- examples): halt code, edge,",
        "-- first-zero-from-46 and residual",
        "-- together, residual halted coding",
        "-- 2 with no edge and with a late",
        "-- edge, unhalted coding 3 in every",
        "-- class.",
    ]
    for row in bound["classcheck_values"]:
        lines += [
            "set_option maxRecDepth 100000 in",
            "example : trichotomyClassHaltOk "
            f"{row['pcs']} "
            f"{str(row['halted']).lower()}"
            f" = {row['halt_code']}"
            " ∧ edge46To0Ok "
            f"{row['pcs']} = "
            f"{str(row['edge']).lower()}"
            " ∧ firstZeroFrom46Ok "
            f"{row['pcs']} = "
            f"{str(row['first_zero']).lower()}"
            " ∧ failingWithoutWitnessOk "
            f"{row['pcs']} = "
            f"{str(row['residual']).lower()}",
            "    := by decide +kernel",
            "",
        ]
    lines += [
        "-- Class-code checker over the",
        "-- visited union: halt code 2 halted",
        "-- with no edge in the sorted union and",
        "-- residual checker true; the code",
        "-- is per trace, not for the union.",
        "set_option maxRecDepth 100000 in",
        "example : trichotomyClassHaltOk",
        "    spanVisited true = 2",
        "    ∧ edge46To0Ok spanVisited = false",
        "    ∧ firstZeroFrom46Ok spanVisited",
        "        = false",
        "    ∧ failingWithoutWitnessOk",
        "        spanVisited = true",
        "    := by decide +kernel",
        "",
    ]
    lines += [
        "-- Outcome code values on concrete",
        "-- pc lists (trichotomyOutcomeOk_",
        "-- sound_complete, trichotomyOutcomeOk_",
        "-- examples, trichotomyOutcomeOk_",
        "-- halted_eq_fault): succeeding",
        "-- terminal codes 0 halted and",
        "-- faulted alike, unique-witness",
        "-- terminal codes 1, residual",
        "-- terminal codes 2 with no edge and",
        "-- with a late edge, running codes 3",
        "-- in every class; the terminal kind",
        "-- is not separated.",
    ]
    for row in bound["exec_values"]:
        lines += [
            "set_option maxRecDepth 100000 in",
            "example : trichotomyOutcomeOk "
            f"{row['pcs']} "
            f".{row['outcome_class']}"
            f" = {row['exec_code']}",
            "    := by decide +kernel",
            "",
        ]
    lines += [
        "-- Outcome code over the visited",
        "-- union: 2 terminal halted and",
        "-- faulted alike, 3 running; the",
        "-- code is per trace, not for the",
        "-- union.",
        "set_option maxRecDepth 100000 in",
        "example : trichotomyOutcomeOk",
        "    spanVisited .halted = 2",
        "    ∧ trichotomyOutcomeOk",
        "        spanVisited .fault = 2",
        "    ∧ trichotomyOutcomeOk",
        "        spanVisited .running = 3",
        "    := by decide +kernel",
        "",
    ]
    lines += [
        "-- Checker and first-zero over the",
        "-- visited union: false / some 0, since",
        "-- the union contains pc 0 at its head;",
        "-- the checker is per trace, not for",
        "-- the union.",
        "set_option maxRecDepth 100000 in",
        "example : spanStartProperOk spanVisited",
        "    = false",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : spanStartFirstZero spanVisited",
        "    = some 0",
        "    := by decide +kernel",
        "",
        "-- Class values over the visited union:",
        "-- succeeding false, failing true,",
        "-- since the union contains pc 0; the",
        "-- classification is per trace, not",
        "-- for the union.",
        "set_option maxRecDepth 100000 in",
        "example : spanStartSucceedingOk",
        "    spanVisited = false",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : spanStartFailingOk",
        "    spanVisited = true",
        "    := by decide +kernel",
        "",
        "-- The pc 46 predecessor slot of every",
        "-- decided failing trace: callImm",
        "-- opcode 0x85, immediate -47, so the",
        "-- observed first entry into pc 0 is",
        "-- the call at 46 + 1 - 47 = 0",
        "-- (Python-derived predecessor counts;",
        "-- these slot bytes kernel-decided).",
        "set_option maxRecDepth 100000 in",
        "example : byteAt (pagedSlot",
        "    spanFProg.textPages",
        "    spanFProg.slotsPerPage 46) 0 = 133",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : slotImm (pagedSlot",
        "    spanFProg.textPages",
        "    spanFProg.slotsPerPage 46)",
        "    = (-47 : Int)",
        "    := by decide +kernel",
        "",
    ]
    lines += [
        "-- Failing lddw sites against the",
        "-- computed entry slice",
        "-- (mem_guardDecodeFailSites_iff,",
        "-- sliceGuardComputeMinimal_contains_",
        "-- span): pc 323 is a failing site, the",
        "-- first at or after the entry pc 282,",
        "-- and 197 failing sites lie inside",
        "-- the computed interval [282, 7232],",
        "-- none of them blocking it.",
        "set_option maxRecDepth 100000 in",
        "example : 323 \u2208 "
        "guardDecodeFailSites spanFProg",
        "    := by decide +kernel",
        "",
        "set_option maxRecDepth 100000 in",
        "example : ((guardDecodeFailSites "
        "spanFProg).filter (fun pc => "
        "decide (282 \u2264 pc \u2227 pc \u2264 7232)))"
        ".length = 197",
        "    := by decide +kernel",
        "",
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
        "-- Hull mutant: the canonical hull at",
        "-- lo 282 claimed not minimal; the",
        "-- false claim itself must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : sliceGuardIsMinimalOk "
        "spanFProg 282 7232 "
        "(sliceGuardHullBase 282 0) "
        "(sliceGuardHullWidth 282 6951 0 7232) "
        "\u2260 false",
        "    := by decide +kernel",
        "",
        "-- Compose mutant: the computed entry",
        "-- slice width claimed not 6951; the",
        "-- false claim itself must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : (sliceGuardComputeMinimal "
        "spanFProg 282 7232).2 \u2260 6951",
        "    := by decide +kernel",
        "",
        "-- Entry-base mutant: the computed lo-0",
        "-- base claimed not to differ from the",
        "-- entry pc; the false claim itself",
        "-- must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : decide "
        "((sliceGuardComputeMinimal "
        "spanFProg 0 7232).1 = 282) \u2260 true",
        "    := by decide +kernel",
        "",
        "-- Entry guard mutant: the entry guard",
        "-- check claimed not false; the false",
        "-- claim itself must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : guardDecodeOk spanFProg 282 "
        "\u2260 false",
        "    := by decide +kernel",
        "",
        "-- Entry-proper mutant: the lo-0",
        "-- computed slice claimed not proper;",
        "-- the false claim itself must not",
        "-- decide.",
        "set_option maxRecDepth 100000 in",
        "example : decide "
        "(0 < (sliceGuardComputeMinimal "
        "spanFProg 0 7232).1) \u2260 true",
        "    := by decide +kernel",
        "",
        "-- Witness checker mutant: the failing",
        "-- pc list claimed not true; the false",
        "-- claim itself must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : spanStartProperOk",
        "    [282, 46, 0, 7232] \u2260 true",
        "    := by decide +kernel",
        "",
        "-- Witness first-zero mutant: the",
        "-- failing pc list first-zero claimed",
        "-- not none; the false claim itself",
        "-- must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : spanStartFirstZero",
        "    [282, 46, 0, 7232] \u2260 none",
        "    := by decide +kernel",
        "",
        "-- Witness pc46 mutant: the pc 46",
        "-- immediate claimed not -46; the false",
        "-- claim itself must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : slotImm (pagedSlot",
        "    spanFProg.textPages",
        "    spanFProg.slotsPerPage 46)",
        "    \u2260 (-46 : Int)",
        "    := by decide +kernel",
        "",
        "-- Classify succeeding mutant: the",
        "-- failing pc list succeeding value",
        "-- claimed not true; the false claim",
        "-- itself must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : spanStartSucceedingOk",
        "    [282, 46, 0, 7232] \u2260 true",
        "    := by decide +kernel",
        "",
        "-- Classify failing mutant: the",
        "-- succeeding pc list failing value",
        "-- claimed not true; the false claim",
        "-- itself must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : spanStartFailingOk",
        "    [282, 803, 7232] \u2260 true",
        "    := by decide +kernel",
        "",
        "-- Edge mutant: the failing pc list",
        "-- edge value claimed not false; the",
        "-- false claim itself must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : edge46To0Ok",
        "    [282, 46, 0, 7232] \u2260 false",
        "    := by decide +kernel",
        "",
        "-- First-zero-from-46 mutant: the",
        "-- succeeding pc list value claimed",
        "-- not true; the false claim itself",
        "-- must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : firstZeroFrom46Ok",
        "    [282, 803, 7232] \u2260 true",
        "    := by decide +kernel",
        "",
        "-- Failing-edge checker mutant: the",
        "-- failing pc list checker claimed",
        "-- not false; the false claim itself",
        "-- must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : failingEdge46To0Ok",
        "    [282, 46, 0, 7232] \u2260 false",
        "    := by decide +kernel",
        "",
        "-- Failing-edge witness mutant: the",
        "-- failing pc list witness claimed",
        "-- not none; the false claim itself",
        "-- must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : failingEdge46To0Witness",
        "    [282, 46, 0, 7232] \u2260 none",
        "    := by decide +kernel",
        "",
        "-- First-edge mutant: the",
        "-- counterexample pc list first-edge",
        "-- claimed not some 0; the false claim",
        "-- itself must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : firstEdge46To0",
        "    [282, 7, 0] \u2260 some 0",
        "    := by decide +kernel",
        "",
        "-- Witness-unique candidate mutant:",
        "-- the second edge occurrence claimed",
        "-- a witness candidate; the false",
        "-- claim itself must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : failingWitnessIndexOk",
        "    [282, 46, 0, 46, 0] 3 \u2260 true",
        "    := by decide +kernel",
        "",
        "-- Witness-unique near-miss mutant:",
        "-- the near-miss edge claimed a",
        "-- witness candidate; the false",
        "-- claim itself must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : failingWitnessIndexOk",
        "    [282, 0, 46, 0] 2 \u2260 true",
        "    := by decide +kernel",
        "",
        "-- Witness-residual mutant: the",
        "-- counterexample pc list claimed",
        "-- not false; the false claim",
        "-- itself must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : failingWithoutWitnessOk",
        "    [282, 7, 0] \u2260 false",
        "    := by decide +kernel",
        "",
        "-- Witness-residual unique mutant:",
        "-- the unique-witness pc list",
        "-- claimed not true; the false",
        "-- claim itself must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : failingWithoutWitnessOk",
        "    [282, 46, 0] \u2260 true",
        "    := by decide +kernel",
        "",
        "-- Succeeding residual mutant: the",
        "-- residual pc list halted claimed",
        "-- checker not false; the false",
        "-- claim itself must not decide.",
        "set_option maxRecDepth 100000 in",
        "example : succeedingNoEdgeHaltOk",
        "    [282, 7, 0] true \u2260 false",
        "    := by decide +kernel",
        "",
        "-- Succeeding halt mutant: the",
        "-- succeeding pc list not halted",
        "-- claimed checker not true; the",
        "-- false claim itself must not",
        "-- decide.",
        "set_option maxRecDepth 100000 in",
        "example : succeedingNoEdgeHaltOk",
        "    [282] false \u2260 true",
        "    := by decide +kernel",
        "",
        "-- Succeeding edge mutant: the",
        "-- unique-witness pc list halted",
        "-- claimed checker not true; the",
        "-- false claim itself must not",
        "-- decide.",
        "set_option maxRecDepth 100000 in",
        "example : succeedingNoEdgeHaltOk",
        "    [282, 46, 0] true \u2260 true",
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
        path = tmp / "slice-guard-classexec-remainder.lean"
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
        "slice_guard_classexec": {
            k: rem["slice_guard_classexec"][k]
            for k in (
                "slot_count", "last_pc",
                "last_opcode", "last_is_exit",
                "guard_decode_ok_last",
                "entry_pc", "entry_opcode",
                "entry_is_lddw",
                "guard_decode_ok_entry",
                "checker_proper_base282_n6950",
                "failing_sites_in_entry_slice",
                "first_failing_site_at_or_after_entry",
                "visited_contains_zero",
                "visited_contains_last",
                "checker_boundary_base0_n7232",
                "checker_base1_n7232",
                "checker_base0_n7231",
                "checker_widened_base0_n7233",
                "checker_widened_base0_n8000",
                "span_values",
                "minimal_end_values",
                "minimal_values",
                "hull_values",
                "compose_values",
                "entry_values",
                "entry_classification",
                "witness_values",
                "classify_values",
                "visited_succeeding_ok",
                "visited_failing_ok",
                "classify_classification",
                "edge_values",
                "visited_edge46_to_0_ok",
                "visited_first_zero_from_46_ok",
                "edge_classification",
                "failing_edge_values",
                "visited_failing_edge_ok",
                "visited_failing_edge_witness",
                "visited_first_edge",
                "failing_edge_classification",
                "witness_unique_values",
                "visited_witness_candidate_ok_0",
                "visited_witness_candidates",
                "witness_unique_classification",
                "residual_values",
                "visited_residual_ok",
                "visited_trichotomy_class",
                "residual_classification",
                "succeeding_values",
                "visited_succeeding_no_edge_"
                "halt_ok",
                "visited_no_edge_ok",
                "succeeding_classification",
                "classcode_values",
                "visited_class_code",
                "visited_class_halt_code",
                "classcode_classification",
                "classdecide_values",
                "visited_code_eq_residual",
                "visited_code_eq_succeeding",
                "visited_halt_code_eq_residual",
                "classdecide_classification",
                "classcheck_values",
                "visited_halt_code_check",
                "visited_edge_check",
                "visited_first_zero_check",
                "visited_residual_check",
                "classcheck_classification",
                "exec_values",
                "visited_exec_halted_code",
                "visited_exec_fault_code",
                "visited_exec_running_code",
                "exec_classification",
                "visited_checker_ok",
                "visited_first_zero",
                "pc46_opcode",
                "pc46_imm",
                "pc46_target",
                "witness_classification")},
        "mutants": [{
            "name": "remainder-callx-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "checker-boundary-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "witness-checker-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "witness-first-zero-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "witness-pc46-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "classify-succeeding-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "classify-failing-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "edge-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "first-zero-from-46-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "failing-edge-checker-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "failing-edge-witness-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "first-edge-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "witness-unique-candidate-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "witness-unique-near-miss-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "witness-residual-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "witness-residual-unique-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "succeeding-residual-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "succeeding-halt-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "succeeding-edge-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "classcode-zero-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "classcode-residual-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "classcode-halt-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "classdecide-eq-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "classdecide-halt-eq-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "classdecide-visited-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "classcheck-code-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "classcheck-residual-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "classcheck-visited-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "exec-code-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "exec-running-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "exec-visited-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "span-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "minimality-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "hull-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "compose-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "entry-base-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "entry-guard-mutant",
            "rejected": run.returncode == 0,
        }, {
            "name": "entry-proper-mutant",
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
    span = rem["slice_guard_classexec"]["span"]
    proved = [
        "trichotomyOutcomeOk_eq_zero_iff, "
        "trichotomyOutcomeOk_eq_one_iff, "
        "trichotomyOutcomeOk_eq_two_iff and "
        "trichotomyOutcomeOk_eq_three_iff: "
        "outcome code 0 exactly no pc 46 to "
        "pc 0 edge, not residual and "
        "terminal, code 1 exactly failing "
        "unique-witness first entry into pc "
        "0 from pc 46 and terminal, code 2 "
        "exactly residual and terminal, code "
        "3 exactly still running (semantics "
        "model)",
        "trichotomyOutcomeOk_halted_eq_fault: "
        "halted and fault give the same "
        "outcome code on every pc list, so "
        "the terminal kind is not determined "
        "by the code (semantics model)",
        "trichotomyOutcomeOk_sound_complete "
        "and trichotomyOutcomeOk_examples: "
        "all four outcome code values "
        "exactly their semantic conditions, "
        "both directions, no fourth value; "
        "succeeding terminal codes 0 halted "
        "and faulted, unique-witness "
        "terminal codes 1, residual terminal "
        "codes 2, running codes 3 in every "
        "class (semantics model)",
        "trichotomyExecCode_eq_outcome: the "
        "execution code, the checker on the "
        "generated trace against the halt "
        "checker value of the same "
        "execution, equals the outcome code "
        "of the trace against the outcome "
        "class of the fuel-bounded run "
        "(semantics model)",
        "trichotomyExecCode_sound_complete: "
        "execution codes 0 / 1 / 2 / 3 "
        "exactly succeeding-and-terminal, "
        "failing unique-witness-and-"
        "terminal, residual-and-terminal "
        "and still running on the execution "
        "itself, terminal not saying halted "
        "or faulted (semantics model)",
        "serEntry_trichotomyExecCode_of_"
        "span: under a span containing 282 "
        "with no boundary hypothesis "
        "execution code 0 exactly succeeding "
        "and terminal, code 1 exactly "
        "failing with a unique witness and "
        "terminal, code 2 exactly failing "
        "residual and terminal, code 3 "
        "exactly still running, and the "
        "code is the outcome code of the "
        "trace against the run outcome "
        "class (semantics model)",
        "serEntry_bridge_distance_"
        "trichotomy_class_exec: "
        "BridgeDistance at entry pc 282 "
        "composed with the checker verdict "
        "against the execution outcome, "
        "with no boundary hypothesis "
        "execution codes 0 / 1 / 2 / 3 "
        "exactly their span class and "
        "outcome conditions and the code "
        "stable under every larger fuel "
        "once terminal, as the exactly "
        "stated remainder, under only the "
        "standing destination bound and "
        "well-formedness (semantics and "
        "fast models)",
        "trichotomyClassOk_eq_zero_iff_noEdge_"
        "not_residual: code 0 exactly no pc 46 "
        "to pc 0 edge and not residual, no "
        "edge alone not sufficing on "
        "[282, 7, 0] (semantics model)",
        "trichotomyClassOk_eq_one_iff_failing_"
        "unique_firstZero: code 1 exactly "
        "failing with a unique witness and "
        "first entry into pc 0 from pc 46, "
        "the edge alone not sufficing on "
        "[282, 0, 46, 0] (semantics model)",
        "trichotomyClassOk_eq_two_iff_"
        "otherwise: code 2 exactly neither "
        "succeeding nor unique-witness, the "
        "otherwise residual case (semantics "
        "model)",
        "trichotomyClassHaltOk_eq_zero_iff_"
        "noEdge_halt_not_residual, "
        "trichotomyClassHaltOk_eq_one_iff_"
        "failing_unique_firstZero_halt and "
        "trichotomyClassHaltOk_eq_two_iff_"
        "residual_halt: halt codes 0 / 1 / 2 "
        "exactly those semantic conditions "
        "and halted (semantics model)",
        "trichotomyClassHaltOk_sound_complete: "
        "all four halt code values exactly "
        "their semantic conditions, both "
        "directions, no fourth value "
        "(semantics model)",
        "trichotomyClassCheck_examples: "
        "succeeding halted codes 0 with no "
        "edge, residual halted codes 2 with "
        "no edge and with a late edge, "
        "unique-witness halted codes 1 "
        "however often the edge occurs later, "
        "unhalted codes 3 in every class "
        "(semantics model)",
        "serEntry_trichotomyClassCheck_of_"
        "span: under a span containing 282 "
        "with no boundary hypothesis code 0 "
        "exactly succeeding, code 1 exactly "
        "failing with a unique witness, code "
        "2 exactly failing residual, and the "
        "halt code against the halt checker "
        "value exactly succeeding-and-halted "
        "with no edge and not residual, "
        "failing unique-witness "
        "first-entry-from-46 and halted, "
        "residual failing and halted, and "
        "not halted (semantics model)",
        "serEntry_bridge_distance_"
        "trichotomy_class_check: "
        "BridgeDistance at entry pc 282 "
        "composed with the class-code checker "
        "sound and complete, with no boundary "
        "hypothesis code 0 exactly succeeding, "
        "code 1 exactly failing with a unique "
        "witness, code 2 exactly failing "
        "residual, halt codes 0 / 1 / 2 / 3 "
        "exactly their semantic conditions "
        "against the halt checker value and "
        "the code stable under every larger "
        "fuel once the halt condition holds, "
        "as the exactly stated remainder, "
        "under only the standing destination "
        "bound and well-formedness (semantics "
        "and fast models)",
        "trichotomyClassOk_eq_iff_same_class: "
        "two pc lists have the same trichotomy "
        "class code exactly when they agree on "
        "the succeeding value, unique-witness "
        "existence and the residual class, so "
        "the code is injective on classes, "
        "distinct classes never share a code "
        "and comparing two codes decides "
        "whether two lists are in the same "
        "class, with no hypothesis and no "
        "search over slices or indices "
        "(semantics model)",
        "trichotomyClass_decidable, "
        "spanStartSucceeding_decidable_of_class, "
        "failingWitnessExistsUnique_decidable_of_"
        "class and failingWithoutWitness_"
        "decidable_of_class: code equality and "
        "each class predicate are decidable by "
        "evaluating the class code, the "
        "predicates against 0, 1 and 2 "
        "respectively (semantics model)",
        "trichotomyClassHaltOk_eq_iff: two halt "
        "codes are equal exactly when both "
        "sides are halted with equal class "
        "codes or both sides are not halted, "
        "so below 3 the halt code recovers the "
        "class and the halt value together "
        "while at 3 only not halted is recorded "
        "and the class is lost (semantics "
        "model)",
        "trichotomyClass_decide_examples: "
        "succeeding lists share code 0, "
        "unique-witness lists share code 1 "
        "however often the edge occurs later, "
        "residual lists share code 2 with no "
        "edge and with a late edge, no code is "
        "shared across classes, halted lists "
        "share a halt code exactly within a "
        "class and unhalted lists share halt "
        "code 3 across classes (semantics "
        "model)",
        "serEntry_trichotomyClass_decide_of_"
        "boundary_of_span: under a span "
        "containing 282 and the exact boundary "
        "hypothesis the trace class code is "
        "never 2, code 0 is exactly "
        "SpanStartSucceeding, code 1 is exactly "
        "SpanStartFailing with a unique witness "
        "index, the trace code equals the code "
        "of any pc list exactly when that list "
        "agrees with the trace on all three "
        "class predicates, and the trace halt "
        "code equality is exactly both halted "
        "with equal class codes or both not "
        "halted (semantics model)",
        "serEntry_bridge_distance_trichotomy_"
        "class_decide: BridgeDistance at entry "
        "pc 282 composed with the class code "
        "classifier, under the exact boundary "
        "hypothesis code never 2 with code 0 "
        "exactly succeeding, code 1 exactly "
        "failing with a unique witness, code "
        "equality exactly same class, halt code "
        "equality exactly both halted with "
        "equal class codes or both not halted "
        "and the code stable under every larger "
        "fuel once the halt condition holds, "
        "and a residual trace coding 2, sharing "
        "its code exactly with the residual "
        "lists, not succeeding, failing and "
        "violating that boundary hypothesis, "
        "as the exactly stated remainder, under "
        "only the standing destination bound "
        "and well-formedness (semantics and "
        "fast models)",
        "trichotomyClassOk_eq_zero_iff, "
        "trichotomyClassOk_eq_one_iff and "
        "trichotomyClassOk_eq_two_iff: the "
        "computed class code is 0 exactly on "
        "the succeeding class, 1 exactly when a "
        "unique witness index exists and 2 "
        "exactly on the residual class, with no "
        "fourth value (trichotomyClassOk_lt_"
        "three), so evaluating one Nat decides "
        "which of the three classes a pc list "
        "is in, with no hypothesis (semantics "
        "model)",
        "trichotomyClassHaltOk_eq_zero_iff, "
        "trichotomyClassHaltOk_eq_one_iff, "
        "trichotomyClassHaltOk_eq_two_iff and "
        "trichotomyClassHaltOk_eq_three_iff: "
        "with the halt value folded in, codes "
        "0 / 1 / 2 are exactly that class and "
        "halted together and code 3 is exactly "
        "not halted whatever the class, with no "
        "fifth value (trichotomyClassHaltOk_lt_"
        "four) (semantics model)",
        "trichotomyClass_examples: succeeding "
        "codes 0, unique-witness codes 1 however "
        "often the edge occurs later, residual "
        "codes 2 with no edge ([282, 7, 0], [0]) "
        "and with a late edge ([282, 0, 46, 0]), "
        "and the halt code is 3 exactly when not "
        "halted (semantics model)",
        "trichotomyClass_halt_stable: once "
        "terminal within the fuel, extra fuel "
        "appends no trace pcs, so the class code "
        "is the same at every larger fuel "
        "(semantics model)",
        "serEntry_trichotomyClass_of_boundary_"
        "of_span: under a span containing 282 "
        "and the exact boundary hypothesis the "
        "trace class code is never 2, code 0 is "
        "exactly SpanStartSucceeding and code 1 "
        "is exactly SpanStartFailing with a "
        "unique witness index (semantics model)",
        "serEntry_bridge_distance_trichotomy_"
        "class: BridgeDistance at entry pc 282 "
        "composed with the class code, under the "
        "exact boundary hypothesis code never 2 "
        "with code 0 exactly succeeding, code 1 "
        "exactly failing with a unique witness "
        "and the code stable under every larger "
        "fuel once the halt condition holds, and "
        "a residual trace coding 2, not "
        "succeeding, failing and violating that "
        "boundary hypothesis, as the exactly "
        "stated remainder, under only the "
        "standing destination bound and "
        "well-formedness (semantics and fast "
        "models)",
        "haltConditionOk_eq_true_iff and "
        "haltCondition_iff_halted_or_fault: the "
        "halt checker is true exactly when the "
        "fuel-bounded outcome is terminal, and "
        "the halt condition unpacks to a halt "
        "with some value and state or a fault "
        "with some fault and state, still "
        "running being exactly its negation "
        "(semantics model)",
        "succeeding_iff_noEdge_and_not_residual: "
        "succeeding holds exactly when there is "
        "no pc 46 to pc 0 edge and the list is "
        "not residual, no edge alone not "
        "sufficing on the residual [282, 7, 0] "
        "and not residual alone not sufficing "
        "on a unique-witness list carrying the "
        "edge (semantics model)",
        "succeedingNoEdgeHaltOk_eq_true_iff_of_"
        "not_residual and succeedingNoEdgeHalt_"
        "decidable_of_not_residual: under not "
        "residual the decidable checker, no edge "
        "and the halt value, is true exactly "
        "when succeeding and halted together, "
        "so that conjunction is decidable by "
        "evaluating the checker, not by search "
        "over slices or indices (semantics "
        "model)",
        "succeedingNoEdgeHalt_examples: each "
        "hypothesis is needed, [282, 803, 7232] "
        "halted passing and succeeding, "
        "[282, 46, 0] halted failing on the "
        "edge, [282] not halted failing on the "
        "halt condition though succeeding, and "
        "the residual [282, 7, 0] halted passing "
        "the checker while failing (semantics "
        "model)",
        "succeeding_halt_stable: once terminal "
        "within the fuel, extra fuel appends no "
        "trace pcs, so the succeeding value, "
        "the edge value and the succeeding "
        "checker value at the halt value true "
        "are the same at every larger fuel "
        "(semantics model)",
        "serEntry_spanStartSucceeding_and_halt_"
        "iff_checker_of_boundary_of_span and "
        "serEntry_spanStartSucceeding_and_halt_"
        "decidable_of_boundary_of_span: under a "
        "span containing 282 and the exact "
        "boundary hypothesis, succeeding and "
        "the halt condition together hold "
        "exactly when the succeeding checker on "
        "the trace and the halt checker value "
        "is true, no edge and the halt "
        "condition, decidable by evaluating the "
        "checker (semantics model)",
        "serEntry_bridge_distance_succeeding_"
        "no_edge_halt: BridgeDistance at entry "
        "pc 282 composed with the succeeding "
        "characterization, under the exact "
        "boundary hypothesis succeeding and the "
        "halt condition together exactly the "
        "checker value with the trace not "
        "residual and the succeeding and edge "
        "values stable under every larger fuel "
        "once the halt condition holds, and a "
        "residual trace not succeeding, failing "
        "and violating that boundary hypothesis, "
        "as the exactly stated remainder, under "
        "only the standing destination bound and "
        "well-formedness (semantics and fast "
        "models)",
        "failingWithoutWitnessOk_eq_true_iff and "
        "failingWithoutWitness_decidable: the "
        "boolean residual checker (failing class "
        "value and negated failing-edge checker) is "
        "true exactly when pc 0 is present with no "
        "witness index, so the residual class is "
        "decidable by evaluating it (semantics "
        "model)",
        "witness_trichotomy: every pc list is "
        "exactly one of succeeding (no unique "
        "witness, not residual), unique-witness "
        "(not succeeding, not residual) or residual "
        "(succeeding value false, checker false, "
        "computed witness none), no fourth case and "
        "no overlap (semantics model)",
        "failingWithoutWitness_iff_firstZero: "
        "residual exactly when the first hitting "
        "index of pc 0 is index 0 or a successor "
        "index with a named predecessor entry other "
        "than pc 46 and pc 0 (semantics model)",
        "boundary_iff_not_failingWithoutWitness: "
        "succeeding, or first entry into pc 0 from "
        "pc 46, holds exactly when the list is not "
        "residual, so the boundary hypothesis is "
        "exactly the exclusion of the residual "
        "class (semantics model)",
        "failingWithoutWitness_examples: [282, 7, "
        "0], [282, 0, 46, 0] and [0] are residual "
        "with the residual checker true, [282, 46, "
        "0] and [282] are not with the checker "
        "false (semantics model)",
        "serEntry_spanStartFailing_iff_"
                       "existsUnique_of_boundary_of_span: "
        "under a span containing 282 and the exact "
        "boundary hypothesis the failing class is "
        "exactly unique-witness existence "
        "(semantics model)",
        "serEntry_bridge_distance_witness_residual: "
        "BridgeDistance at entry pc 282 composed "
        "with the trichotomy on every trace span "
        "containing 282, under the exact boundary "
        "hypothesis failing exactly when a unique "
        "witness index exists and the trace not "
        "residual, and a residual trace failing, "
        "violating that hypothesis and first "
        "entering pc 0 at a successor index from a "
        "named predecessor other than pc 46 and pc "
        "0, as the exactly stated remainder, under "
        "only the standing destination bound and "
        "well-formedness (semantics and fast "
        "models)",
        "failingWitnessIndexOk_eq_true_iff "
        "and failingWitnessIndex_decidable: "
        "the boolean candidate checker is "
        "true exactly at the witness indices "
        "(entry pc 46 at k, entry pc 0 at "
        "k + 1, no entry pc 0 below k + 1), "
        "so the predicate at a named index "
        "is decidable by evaluating it "
        "(semantics model)",
        "failingWitnessIndex_unique and "
        "failingWitnessIndex_no_earlier_edge: "
        "two witness indices are equal, "
        "however often the pc 46 to pc 0 "
        "edge occurs later, and no edge "
        "occurrence sits before the witness "
        "index (semantics model)",
        "failingEdge46To0Witness_eq_some_iff: "
        "the computed witness is some k "
        "exactly at the witness indices, the "
        "first hitting index of pc 0 being "
        "k + 1 and the first edge occurrence "
        "at k (semantics model)",
        "failingEdge46To0Ok_eq_true_iff_"
        "existsUnique and failingWitness_"
        "existsUnique_decidable: the checker "
        "is true exactly when a unique "
        "witness index exists, and that "
        "existence is decidable by evaluating "
        "the checker, not by search over "
        "indices (semantics model)",
        "failingEdge46To0Witness_eq_none_iff "
        "and failingEdge46To0Ok_eq_false_iff_"
        "no_witness: witness none and checker "
        "false exactly when no witness index "
        "exists (semantics model)",
        "failingWitnessIndex_of_firstZero and "
        "failingEdge46To0Witness_eq_some_of_"
        "firstZero: any first-entry candidate "
        "(first hitting index j + 1 with "
        "entry pc 46 at j) is the witness "
        "index and the computed witness some "
        "j, with no first-edge hypothesis "
        "needed (semantics model)",
        "spanStartSucceedingOk_true_imp_"
        "no_witness: a succeeding list has "
        "no witness at all, witness none, "
        "checker false, first-zero none and "
        "no witness index (semantics model)",
        "failingWitnessIndex_second_edge and "
        "failingWitnessIndex_near_miss: on "
        "[282, 46, 0, 46, 0] index 1 is the "
        "witness index and the second edge "
        "occurrence at index 3 is not, and "
        "[282, 0, 46, 0] carries the edge "
        "but no witness index since pc 0 is "
        "entered before it (semantics model)",
        "serEntry_spanStartFailing_iff_"
        "checker_of_boundary_of_span and "
        "serEntry_spanStartFailing_"
        "decidable_of_boundary_of_span: "
        "under a span containing 282 and the "
        "exact boundary hypothesis "
        "(succeeding, or first entry into "
        "pc 0 from pc 46) the failing class "
        "is exactly the checker value, "
        "decidable by evaluating it "
        "(semantics model)",
        "serEntry_bridge_distance_"
        "witness_unique: BridgeDistance at "
        "entry pc 282 composed with witness "
        "uniqueness, every failing trace "
        "under the exact boundary hypothesis "
        "having a unique first index "
        "entering pc 0 via the 46 to 0 edge "
        "with the computed witness, "
        "first-zero and first-edge naming "
        "that index and a running step from "
        "pc 46 to pc 0 there strictly before "
        "the terminal step, a succeeding "
        "trace having no witness, as the "
        "exactly stated remainder, under "
        "only the standing destination bound "
        "and well-formedness (semantics and "
        "fast models)",
        "firstEdge46To0_eq_some_iff and "
        "firstEdge46To0_unique: the computed "
        "first pc 46 to pc 0 edge occurrence "
        "is some k exactly when entry pc 46 "
        "at k, entry pc 0 at k + 1 and no "
        "earlier adjacent 46, 0 pair, and "
        "that index is unique among first "
        "occurrences (semantics model)",
        "firstEdge46To0_isSome_of_edge and "
        "firstEdge46To0_eq_none_iff: an "
        "adjacent 46, 0 pair anywhere makes "
        "the computation return some index, "
        "and it is none exactly when no pair "
        "occurs, equivalently the edge "
        "boolean false (semantics model)",
        "failingEdge46To0Ok_eq_true_iff and "
        "failingEdge46To0Witness_unique: the "
        "boolean checker is true exactly with "
        "the exact witness unpacked (first "
        "hitting index k + 1, first edge at "
        "k, entry pc 46 at k, entry pc 0 at "
        "k + 1, every earlier entry nonzero, "
        "no earlier edge occurrence, the edge "
        "in the trace edges), and the witness "
        "index is unique (semantics model)",
        "firstZeroFrom46Ok_iff_"
        "failingEdge46To0Ok: the checker is "
        "true exactly when the first entry "
        "into pc 0 is from pc 46, an earlier "
        "edge occurrence being impossible "
        "before the first hitting index, so "
        "the first edge and the first entry "
        "are the same occurrence (semantics "
        "model)",
        "failingEdge46To0Ok_true_imp and "
        "spanStartSucceedingOk_true_imp_"
        "failingEdge_false: checker true "
        "implies the failing class, edge and "
        "first-entry values and not the "
        "succeeding value, and a succeeding "
        "list has checker false and "
        "first-edge none (semantics model)",
        "failing_without_edge_"
        "counterexample: [282, 7, 0] is "
        "failing with edge, first-entry and "
        "checker all false, so failing alone "
        "does not imply the edge without the "
        "first-entry-from-46 hypothesis; the "
        "boundary is exact at the pc-list "
        "level (semantics model)",
        "traceFuel_succ_entry_running: "
        "adjacent trace entries are a running "
        "step from the first pc to the "
        "second, reached after exactly the "
        "index many steps, never the halting "
        "or faulting step since traceFuel "
        "stops at a halt or fault (semantics "
        "model)",
        "failingEdge46To0Ok_traceFuel_"
        "before_terminal: the checker on a "
        "trace gives the unique witness index "
        "with a running step from pc 46 to "
        "pc 0, first hitting index k + 1 "
        "inside the trace, and strictly "
        "before the terminal trace index "
        "when the execution halts or faults "
        "within the fuel, the edge taken "
        "before the halt or fault and never "
        "at or after it (semantics model)",
        "serEntry_spanStartFailingFrom46_"
        "iff_failingEdge, serEntry_spanStart"
        "FailingFrom46_iff_checker_of_span "
        "and serEntry_spanStartFailingFrom46_"
        "decidable_of_span: the "
        "failing-from-46 class is exactly "
        "the failing class with the checker "
        "true, and under a span containing "
        "282 exactly the checker value alone, "
        "hence decidable by evaluating the "
        "checker on the trace, not by search "
        "over slices (semantics model)",
        "serEntry_bridge_distance_"
        "failing_edge: BridgeDistance at "
        "entry pc 282 composed with the "
        "failing-from-46 checker "
        "characterizations, the succeeding "
        "side checker false with first-edge "
        "none, under the exact boundary "
        "hypothesis (succeeding, or first "
        "entry into pc 0 from pc 46) failing "
        "exactly when the checker is true, "
        "that is exactly when the pc 46 to "
        "pc 0 edge is taken before the halt "
        "or fault, the unique witness "
        "unpacking, as the exactly stated "
        "remainder, under only the standing "
        "destination bound and "
        "well-formedness (semantics and fast "
        "models)",
        "relPc_46_neg47 and "
        "step_callImm_46_to_0_of_depth_lt: the "
        "relative target of the call at pc 46 with "
        "immediate -47 is pc 0, and a non-syscall "
        "callImm step at pc 46 below maxCallDepth "
        "runs to pc 0 with a fresh return-47 frame "
        "pushed on the old stack, stack growing by "
        "exactly one frame (semantics model)",
        "step_callImm_46_callDepth_of_depth_ge and "
        "step_callImm_46_cases: at or past the call "
        "depth boundary the same step faults "
        "callDepth in place and the pc 46 to pc 0 "
        "edge is not taken, and those are the only "
        "two cases, the depth condition deciding "
        "which, no third outcome and no other target "
        "(semantics model)",
        "traceFuel_edge46To0_of_depth_lt: with two "
        "fuel units the trace of the pc 46 call "
        "starts 46, 0 and carries the edge (46, 0) in "
        "its trace edges, below the depth boundary "
        "(semantics model)",
        "edge46To0Ok_eq_true_iff: the edge boolean on "
        "a pc list is true exactly when the list "
        "splits around an adjacent 46, 0 pair "
        "(semantics model)",
        "firstZeroFrom46Ok_eq_true_iff: the "
        "first-entry boolean is true exactly when the "
        "first hitting index of pc 0 is a successor "
        "index whose predecessor entry is pc 46, "
        "every earlier entry nonzero and the edge in "
        "the trace edges (semantics model)",
        "firstZeroFrom46Ok_true_imp and "
        "spanStartSucceedingOk_true_imp_edge_false: "
        "first entry from pc 46 implies the failing "
        "class value and the edge value, and a "
        "succeeding list (pc 0 absent) has both edge "
        "values false, the succeeding traces exactly "
        "the edge-free side at pc 0 (semantics model)",
        "serEntry_spanStartFailingFrom46_iff: the "
        "failing-from-46 class (failing class plus "
        "first entry into pc 0 from pc 46) "
        "characterized exactly, with the exact first "
        "hitting index, predecessor entry pc 46 and "
        "edge unpacked (semantics model)",
        "serEntry_spanStartSucceeding_split_of_span: "
        "for a span containing 282 a succeeding trace "
        "is in exactly one of the below-entry "
        "(minimum below 282, computed base below 282) "
        "and at-entry (minimum exactly 282, computed "
        "base exactly 282) subclasses, neither "
        "carrying the pc 46 to pc 0 edge or a first "
        "entry from 46 (semantics model)",
        "serEntry_bridge_distance_guard_edge: "
        "BridgeDistance at entry pc 282 composed with "
        "the succeeding / failing classification, the "
        "failing-from-46 characterization, the "
        "succeeding below-entry / at-entry split with "
        "no edge on the succeeding side, and the pc "
        "46 callImm step dichotomy as the exactly "
        "stated remainder, under only the standing "
        "destination bound and well-formedness "
        "(semantics and fast models)",
        "spanStartSucceedingOk_eq_true_iff, "
        "spanStartFailingOk_eq_true_iff and "
        "spanStart_classify_ok_dichotomy: the "
        "boolean succeeding / failing class "
        "values on a pc list are true exactly "
        "when pc 0 is absent / present and "
        "are exact opposites, every list "
        "succeeding and not failing or "
        "failing and not succeeding, never "
        "both and never neither (semantics "
        "model)",
        "mem_traceEdges_of_getElem?_succ and "
        "spanStartFirstZero_succ_predecessor_"
        "edge_of_head_ne_zero: adjacent "
        "entries are a trace edge, and a "
        "first hitting index of pc 0 in a "
        "list whose head is not pc 0 is a "
        "successor index with a named nonzero "
        "predecessor entry, every entry up to "
        "the predecessor nonzero, and the "
        "predecessor edge into pc 0 in the "
        "trace edges, no index-0 case "
        "(semantics model)",
        "serEntry_trace_getElem?_zero_282_of_"
        "span: the trace at entry pc 282 "
        "starts at pc 282 whenever it has a "
        "span, so a failing trace first "
        "hitting index is never index 0 and "
        "always has a predecessor "
        "(semantics model)",
        "serEntry_spanStartSucceeding_iff_"
        "checker_true_of_span and "
        "serEntry_spanStartFailing_iff_"
        "checker_false_of_span: for a span "
        "containing 282 the succeeding class "
        "(checker true, minimum above 0, "
        "proper slice containing 282 at both "
        "layers, first-zero none, computed "
        "pair proper, containing 282 and "
        "satisfying) holds exactly when the "
        "checker is true, and the failing "
        "class (checker false, minimum 0, no "
        "proper slice containing 282 at "
        "either layer, exact first hitting "
        "index a successor index with named "
        "nonzero predecessor entry and "
        "predecessor edge into pc 0) holds "
        "exactly when the checker is false "
        "(semantics model)",
        "serEntry_spanStartSucceeding_iff_"
        "lo_pos_of_span and "
        "serEntry_spanStartFailing_iff_lo_eq_"
        "zero_of_span: the succeeding class "
        "holds exactly when the span minimum "
        "is above 0 and the failing class "
        "exactly when it is 0 (semantics "
        "model)",
        "serEntry_spanStart_classify_of_span: "
        "for a span containing 282 the trace "
        "is in exactly one of the two "
        "classes, succeeding and not failing "
        "or failing and not succeeding, no "
        "third case and no overlap "
        "(semantics model)",
        "serEntry_spanStartSucceeding_"
        "decidable_of_span and "
        "serEntry_spanStartFailing_"
        "decidable_of_span: both classes are "
        "decidable under the span hypotheses "
        "by evaluating the checker on the "
        "trace, not by search over slices "
        "(semantics model)",
        "serEntry_composed_of_"
        "spanStartSucceeding: a succeeding "
        "trace gives the composed "
        "correspondence at the computed "
        "proper slice containing 282 under "
        "only the standing destination bound "
        "and well-formedness (semantics and "
        "fast models)",
        "serEntry_spanStartFailing_"
        "predecessor_edge: a failing trace "
        "unpacked to minimum 0, no proper "
        "satisfying slice containing 282, "
        "and the exact first hitting index "
        "as a successor index with named "
        "nonzero predecessor entry and "
        "predecessor edge into pc 0 "
        "(semantics model)",
        "serEntry_bridge_distance_guard_"
        "classify: BridgeDistance at entry "
        "pc 282 composed with the succeeding "
        "and failing class characterizations "
        "by checker value and by span "
        "minimum, the exact dichotomy, the "
        "checker value as the decision of "
        "0 < lo and the composed "
        "correspondence on the succeeding "
        "side as the exactly stated "
        "remainder, under only the standing "
        "destination bound and "
        "well-formedness (semantics and fast "
        "models)",
        "spanStartProperOk_eq_true_iff and "
        "spanStartProperOk_eq_false_iff: the "
        "boolean span-start checker on a pc "
        "list is true exactly when pc 0 is "
        "absent and false exactly when pc 0 "
        "is present (semantics model)",
        "spanStartFirstZero_eq_none_iff and "
        "spanStartFirstZero_eq_some_iff: the "
        "computed first index is none exactly "
        "when pc 0 is absent and some i "
        "exactly when i is in bounds, the "
        "entry at i is pc 0 and no earlier "
        "entry is, the exact first hitting "
        "index with nothing weaker or "
        "stronger hidden in it (semantics "
        "model)",
        "spanStartFirstZero_unique and "
        "spanStartFirstZero_predecessor: the "
        "first hitting index is unique, and "
        "past index 0 its predecessor entry "
        "exists, is not pc 0 and is named "
        "exactly, the entry at the hitting "
        "index being pc 0 with no earlier "
        "pc 0 entry (semantics model)",
        "sliceGuardSpanShape_proper_"
        "containing_282_decidable and "
        "serEntrySliceGuardCondition_proper_"
        "containing_282_decidable_of_span: "
        "whether a proper slice containing "
        "the entry pc 282 exists is decidable "
        "under the span hypotheses at the "
        "span-shape layer and the "
        "named-condition layer, by transport "
        "along the iteration 66 criteria, not "
        "by search over slices (semantics "
        "model)",
        "serEntry_spanStartProperOk_eq_true_"
        "iff_of_span: for a span containing "
        "282 the checker on the trace is true "
        "exactly when the minimum is above "
        "0, a proper slice containing 282 "
        "exists at both layers, first-zero "
        "is none and the computed pair is "
        "proper, contains 282 and satisfies "
        "the named condition (semantics "
        "model)",
        "serEntry_spanStartProperOk_eq_false_"
        "iff_of_span: for a span containing "
        "282 the checker on the trace is "
        "false exactly when the minimum is "
        "0, no proper slice containing 282 "
        "exists at either layer, and the "
        "computed first hitting index of "
        "pc 0 is in bounds with entry pc 0, "
        "every earlier entry nonzero and a "
        "named nonzero predecessor past "
        "index 0, the exact failure witness "
        "(semantics model)",
        "serEntry_spanStartProperOk_eq_"
        "decide_lo_pos_of_span: the checker "
        "value on the trace is the decision "
        "of 0 < lo itself, evaluating the "
        "checker and deciding the span-start "
        "inequality giving the same boolean "
        "(semantics model)",
        "serEntry_composed_of_"
        "spanStartProperOk_true: a true "
        "checker value on the trace gives "
        "the composed correspondence at the "
        "computed proper slice containing "
        "282 under only the standing "
        "destination bound and "
        "well-formedness (semantics and fast "
        "models)",
        "serEntry_bridge_distance_guard_"
        "witness: BridgeDistance at entry pc "
        "282 composed with the checker "
        "criteria at both layers, the exact "
        "failure witness, the checker value "
        "as the decision of 0 < lo and the "
        "composed correspondence at a true "
        "checker value as the exactly stated "
        "remainder, under only the standing "
        "destination bound and "
        "well-formedness (semantics and fast "
        "models)",
        "serEntryTraceSpan_lo_eq_zero_iff_"
        "zero_mem and serEntryTraceSpan_lo_pos_"
        "iff_zero_not_mem: the span minimum is "
        "0 exactly when pc 0 is traced and "
        "above 0 exactly when pc 0 is not "
        "traced, the proper-slice criterion "
        "stated on the trace itself "
        "(semantics model)",
        "sliceGuardSpanShape_base_eq_zero_of_"
        "lo_zero and sliceGuardSpanShape_proper_"
        "containing_282_exists_iff: at the "
        "span-shape layer a shape slice for a "
        "minimum-0 span has base 0, and a "
        "proper shape slice containing the "
        "entry pc 282 exists, for a span "
        "containing 282, exactly when the "
        "minimum is above 0, the computed "
        "pair itself the witness (semantics "
        "model)",
        "serEntrySliceGuardCondition_no_proper_"
        "containing_282_of_zero_mem and "
        "serEntrySliceGuardCondition_proper_"
        "containing_282_exists_iff_zero_not_"
        "mem: at the named-condition layer a "
        "trace reaching pc 0 admits no proper "
        "satisfying slice containing 282, and "
        "one exists exactly when pc 0 is not "
        "traced (semantics model)",
        "serEntrySliceGuardCondition_entry282_"
        "dichotomy_of_span: either pc 0 is "
        "traced, every satisfying base is 0 "
        "and no proper satisfying slice "
        "containing 282 exists, or pc 0 is "
        "not traced, such a slice exists and "
        "the computed pair itself is proper, "
        "contains 282 and satisfies, with "
        "nothing between the cases (semantics "
        "model)",
        "serEntry_composed_proper_containing_"
        "282_of_zero_not_mem: the composed "
        "correspondence at the computed proper "
        "slice containing 282 for a trace not "
        "reaching pc 0, under only the "
        "standing destination bound and "
        "well-formedness (semantics and fast "
        "models)",
        "sliceGuardComputeMinimal_entry282_"
        "concrete: at maximum 7232 with the "
        "guard check passing there and "
        "minimum 0, 2, 62 or 282, the computed "
        "pair is base the minimum, width 7232 "
        "minus it, end 7232, proper exactly "
        "for the nonzero minima, starting "
        "exactly at the entry pc exactly for "
        "minimum 282, satisfying the span "
        "shape and the minimality boolean; "
        "minimum 0 is the failing shape and "
        "2, 62, 282 the succeeding shapes "
        "(semantics model)",
        "serEntry_bridge_distance_guard_"
        "entry282: BridgeDistance at entry pc "
        "282 composed with the shape-layer "
        "criterion, the named-layer criterion "
        "in trace terms, the dichotomy, the "
        "composed correspondence at the "
        "computed proper slice and the "
        "concrete decided-minima values as "
        "the exactly stated remainder, under "
        "only the standing destination bound "
        "and well-formedness (semantics and "
        "fast models)",
        "sliceGuardComputeMinimal_width_eq_"
        "of_guardOk, sliceGuardComputeMinimal_"
        "width_eq_succ_of_guardFail and "
        "sliceGuardComputeMinimal_width_bounds: "
        "the computed width is exactly hi - lo "
        "when the guard decode check at hi "
        "passes and exactly one more when it "
        "fails, trapped between those two "
        "values with nothing else deciding it "
        "(semantics model)",
        "sliceGuardComputeMinimal_base_eq_"
        "entry_iff and sliceGuardComputeMinimal_"
        "base_le_entry_iff: the computed base "
        "is the entry pc exactly when the span "
        "minimum is, at the pinned Memo entry "
        "pc 282 exactly for traces whose "
        "minimum is 282, and at or before the "
        "entry exactly when the minimum is "
        "(semantics model)",
        "serEntrySliceGuardCondition_width_ge_"
        "computeMinimal_of_span: every "
        "satisfying slice is at least as wide "
        "as the computed slice, widening on "
        "either side only adding width "
        "(semantics model)",
        "serEntrySliceGuardCondition_proper_"
        "bounds_of_span: a proper satisfying "
        "slice containing the entry pc, for a "
        "span containing the entry, carries "
        "the computed bound on every side: "
        "base above 0 and at or below the span "
        "minimum, the minimum above 0 and at "
        "or below the entry, end at or past "
        "the computed end and width at or "
        "past the computed width (semantics "
        "model)",
        "serEntrySliceGuardCondition_eq_"
        "computeMinimal_iff_of_span: a slice "
        "is the computed pair exactly when it "
        "satisfies the named condition, starts "
        "at or after the span minimum and "
        "ends at or before the minimal end, "
        "with no leastness quantifier "
        "(semantics model)",
        "sliceGuardComputeMinimal_failSite_"
        "in_span: a failing (truncated) lddw "
        "site inside the span lies inside the "
        "computed interval and does not block "
        "the computed pair satisfying the "
        "condition (semantics model)",
        "sliceGuardComputeMinimal_end_mem_"
        "failSites and sliceGuardComputeMinimal_"
        "end_not_mem_failSites_of_guardOk: "
        "the computed end is a failing site "
        "only in the failing-hi case, one past "
        "hi, and never when the guard check "
        "at hi passes (semantics model)",
        "serEntry_bridge_distance_guard_"
        "compose: BridgeDistance for the slice "
        "composed with the computed bound "
        "stated directly -- width exact cases "
        "and bounds, entry-pc base criterion, "
        "width lower bound for every "
        "satisfying slice, proper-slice bounds "
        "on base, end and width, exact "
        "equality characterization, failing-"
        "site interior and end statements, "
        "and a satisfying slice ending at a "
        "failing site ending strictly past hi "
        "-- as the exactly stated remainder, "
        "under only the standing destination "
        "bound and well-formedness (semantics "
        "and fast models)",
        "sliceGuardComputeMinimal_fst, "
        "sliceGuardComputeMinimal_snd and "
        "sliceGuardComputeMinimal_end: the "
        "computation returns the pair (base, "
        "width) from the span alone, base lo, "
        "width the minimal width, end the "
        "minimal end (semantics model)",
        "sliceGuardSpanShape_computeMinimal and "
        "sliceGuardSpanShape_computeMinimal_le: "
        "at the span-shape layer the computed "
        "pair satisfies the shape and every "
        "shape slice widens it, starting at or "
        "below its base and ending at or past "
        "its end (semantics model)",
        "sliceGuardSpanShape_eq_computeMinimal_of_least: "
        "a least shape slice is exactly the "
        "computed pair, base and width both "
        "(semantics model)",
        "sliceGuardIsMinimalOk_computeMinimal "
        "and sliceGuardIsMinimalOk_iff_eq_"
        "computeMinimal: the decidable "
        "minimality boolean passes at the "
        "computed pair and for a slice exactly "
        "when that slice is the computed pair, "
        "so the decision procedure accepts the "
        "computed output and nothing else "
        "(semantics model)",
        "serEntrySliceGuardCondition_"
        "computeMinimal_of_span and "
        "serEntrySliceGuardCondition_"
        "computeMinimal_le_of_span: at the "
        "named-condition layer the computed "
        "pair satisfies the guard condition "
        "for a trace with that span and every "
        "satisfying slice widens it, so the "
        "proper-slice statement carries the "
        "computed bound on both ends "
        "(semantics model)",
        "serEntrySliceGuardCondition_eq_"
        "computeMinimal_of_least_of_span: a "
        "satisfying least slice is exactly "
        "the computed pair, with no bounds "
        "assumed first; the computation "
        "returns the unique least satisfying "
        "slice (semantics model)",
        "serEntry_composed_of_span_"
        "computeMinimal: the composed "
        "correspondence at the computed pair "
        "under only the standing destination "
        "bound and well-formedness (semantics "
        "and fast models)",
        "sliceGuardComputeMinimal_contains_span "
        "and sliceGuardComputeMinimal_"
        "proper_iff: the computed interval "
        "contains the whole span, entry pc "
        "included whenever it lies in the "
        "span and failing lddw sites in the "
        "interior included whatever their "
        "guard check, and it is proper, base "
        "above 0, exactly when lo is above 0 "
        "(semantics model)",
        "sliceGuardComputeMinimal_end_eq_hi_iff "
        "and sliceGuardComputeMinimal_end_eq_"
        "succ_iff: the computed end is hi "
        "itself exactly when the guard decode "
        "check at hi passes and one past hi "
        "exactly when it fails, as at the "
        "failing lddw pc 323 (semantics model)",
        "serEntrySliceGuardCondition_proper_"
        "containing_exists_iff_of_span: a "
        "proper satisfying slice containing "
        "the entry pc exists, for a span "
        "containing the entry, exactly when "
        "lo is above 0, the computed pair "
        "itself the witness, and "
        "serEntrySliceGuardCondition_base_eq_"
        "zero_of_span_lo_zero: at lo 0 every "
        "satisfying slice has base 0, so no "
        "proper satisfying slice exists at "
        "all (semantics model)",
        "serEntrySliceGuardCondition_end_gt_"
        "hi_of_end_mem_failSites: a satisfying "
        "slice ending exactly at a failing "
        "lddw site, whose following immediate "
        "is nonzero in the high half so the "
        "slice would decode it truncated, "
        "ends strictly past hi, never at hi "
        "itself (semantics model)",
        "serEntry_bridge_distance_guard_"
        "compute: BridgeDistance for the "
        "slice composed with the computation "
        "facts -- the computed pair satisfying "
        "with its composed correspondence, "
        "every satisfying slice widening the "
        "computed pair, the decidable "
        "minimality boolean exact against it, "
        "a satisfying least slice exactly the "
        "computed pair, a proper satisfying "
        "slice containing the entry pc "
        "exactly when lo is above 0, and a "
        "satisfying slice ending at a failing "
        "lddw site ending strictly past hi -- "
        "as the exactly stated remainder, "
        "under only the standing destination "
        "bound and well-formedness (semantics "
        "and fast models)",
        "sliceGuardHullBase_add_width_of_spanShape: "
        "for two slices satisfying a common span "
        "shape with lo at most hi, the hull base "
        "plus the hull width is the hull end, the "
        "hull being the interval intersection from "
        "max base1 base2 to min (base1 + N1) (base2 "
        "+ N2) (semantics model)",
        "sliceGuardSpanShape_hull: the hull of two "
        "slices satisfying the span shape satisfies "
        "the span shape again, its base at most lo, "
        "its end at least hi, and ending exactly at "
        "hi forcing the guard decode check there to "
        "pass (semantics model)",
        "sliceGuardHull_widened_by_both: each of "
        "two slices widens their hull, and "
        "sliceGuardHull_greatest_of_widened_by_both: "
        "the hull is the greatest slice widened by "
        "both, so it is the meet in the widening "
        "order (semantics model)",
        "sliceGuardHull_comm and "
        "sliceGuardHull_self: the hull is "
        "commutative and idempotent, swapping the "
        "two slices or hulling a slice with itself "
        "changing neither hull base nor hull end "
        "(semantics model)",
        "sliceGuardHull_eq_minimal_iff_of_spanShape: "
        "the hull of two satisfying slices is the "
        "minimal slice exactly when one of them is "
        "tight on the left, starting exactly at lo, "
        "and one, possibly the other, is tight on "
        "the right, ending exactly at the minimal "
        "end (semantics model)",
        "serEntrySliceGuardCondition_hull_of_span: "
        "for a trace span (lo, hi) the hull of two "
        "slices satisfying the named guard "
        "condition satisfies the named condition "
        "too (semantics model)",
        "serEntrySliceGuardCondition_least_unique_of_span: "
        "the minimal satisfying slice is unique "
        "with no bounds assumed first, a satisfying "
        "slice that every satisfying slice widens "
        "being exactly the span hull, and "
        "serEntrySliceGuardCondition_least_eq_least_of_span: "
        "any two least satisfying slices have the "
        "same base and the same width (semantics "
        "model)",
        "serEntrySliceGuardCondition_hull_minimal_of_span: "
        "the hull of the minimal slice with any "
        "satisfying slice, in either order, is the "
        "minimal slice itself, base lo and end the "
        "minimal end (semantics model)",
        "serEntrySliceGuardCondition_minimal_eq_hull_of_span: "
        "the minimal slice in hull form, the hull "
        "of the two canonical one-sided widenings, "
        "the slice from lo ending one past the "
        "minimal end and the slice from 0 ending at "
        "the minimal end, both satisfying, their "
        "hull base lo, end the minimal end and "
        "width the minimal width (semantics model)",
        "serEntry_composed_of_span_hull: the "
        "composed correspondence at the hull of two "
        "satisfying slices under only the standing "
        "destination bound and well-formedness "
        "(semantics and fast models)",
        "serEntry_bridge_distance_guard_hull: "
        "BridgeDistance for the slice composed with "
        "the hull facts -- hull of any two "
        "satisfying slices satisfying with its "
        "composed correspondence, each widening "
        "their hull, the hull greatest widened by "
        "both and minimal exactly when one side is "
        "tight on each end, least satisfying slice "
        "unique and any two least the same slice, "
        "hull of the minimal slice with any "
        "satisfying slice the minimal slice, and "
        "the minimal slice the hull of the "
        "canonical one-sided widenings -- as the "
        "exactly stated remainder, under only the "
        "standing destination bound and "
        "well-formedness (semantics and fast "
        "models)",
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
        "sliceGuardHullBase / sliceGuardHullEnd "
        "/ sliceGuardHullWidth over that text "
        "at the decided span lo 282, hi 7232 "
        "hull the canonical one-sided widenings "
        "(base 282, N 6951 and base 0, N 7232) "
        "and the minimal slice with a wider "
        "slice (base 282, N 6950 and base 0, "
        "N 8000) both to base 282, end 7232, "
        "width 6950, the span and minimality "
        "booleans at the hull both true, hull "
        "base 0, N 8000 with base 100, N 7200 "
        "to base 100, end 7300, width 7200, "
        "satisfying but not minimal, hulls "
        "tight on one side only to base 282, "
        "end 7300 and base 100, end 7232, "
        "satisfying but not minimal, hull at "
        "lo 0, hi 7232 to base 0, end 7232, "
        "width 7232, satisfying and minimal, "
        "and at the failing-guard span lo 282, "
        "hi 323 hull base 282, N 43 with "
        "base 0, N 324 to base 282, end 324, "
        "width 42, satisfying and minimal, "
        "hull base 0, N 400 with base 100, "
        "N 300 to base 100, end 400, "
        "satisfying but not minimal, and hull "
        "base 282, N 41, ending exactly at "
        "hi 323, with base 0, N 324 to base "
        "282, end 323, width 41, the span and "
        "minimality booleans at the hull both "
        "false, so both slices satisfying is "
        "needed; sliceGuardComputeMinimal over "
        "that text at the decided spans "
        "returns base 282, width 6950, end "
        "7232 at lo 282, hi 7232, the proper "
        "slice starting exactly at the entry "
        "pc 282, guardDecodeOk at pc 282 "
        "true, the span and minimality "
        "booleans at the computed pair both "
        "true and the pair proper, base 0, "
        "width 7232, end 7232 at lo 0, not "
        "proper, base 2, width 7230 and base "
        "62, width 7170 at lo 2 and lo 62, "
        "base 282, width 42, end 324 at the "
        "failing-hi span lo 282, hi 323, and "
        "base 0, width 322 at lo 0, hi 322, "
        "the span and minimality booleans at "
        "each computed pair true, the "
        "width-equals-span-width value true "
        "at every decided span and false at "
        "the failing-hi span, the "
        "base-equals-entry value true exactly "
        "at lo 282, and the "
        "end-in-failing-sites value false at "
        "every decided span; the checker "
        "over the visited union at the proper "
        "computed slice base 282, N 6950 is "
        "false, since the union contains pc "
        "0; pc 323 is in guardDecodeFailSites "
        "and 197 failing sites lie inside "
        "the computed interval [282, 7232]; "
        "with the computation theorems and "
        "the per-case spans below, the "
        "computed minimal slice of each "
        "decided execution is base its trace "
        "minimum, end 7232, proper exactly "
        "when its minimum is above 0; "
        "spanStartProperOk and "
        "spanStartFirstZero on concrete pc "
        "lists are true / none at "
        "[282, 803, 7232], [2, 282, 7232] "
        "and [62, 282, 7232] and false with "
        "first index 0 at [0, 282, 7232], "
        "first index 2 at [282, 46, 0, 7232] "
        "and [282, 46, 0, 46, 0] and first "
        "index 3 at [282, 803, 46, 0], over "
        "the visited list false / some 0, "
        "and the pc 46 slot of the paged "
        "text has opcode byte 133 (0x85, "
        "callImm) and slotImm -47, so the "
        "observed first entry into pc 0 is "
        "the call at 46 + 1 - 47 = 0; "
        "spanStartSucceedingOk and "
        "spanStartFailingOk on the same "
        "concrete pc lists are exact "
        "opposites, succeeding true / "
        "failing false at [282, 803, 7232], "
        "[2, 282, 7232] and [62, 282, 7232] "
        "and succeeding false / failing "
        "true at [0, 282, 7232], "
        "[282, 46, 0, 7232], "
        "[282, 46, 0, 46, 0] and "
        "[282, 803, 46, 0], and over the "
        "visited list succeeding false / "
        "failing true (this text, this "
        "visited list)",
        f"per-case trace spans over the "
        f"{span['total_cases']} decided executions "
        f"(Python-derived from the decided traces, "
        f"re-derived in tests): all "
        f"{span['reaches_last_count']} reach pc "
        f"7232, {span['reaches_both_extremes_count']} "
        f"reach pc 0 as well, trace minima "
        f"{span['trace_minima']} and maxima "
        f"{span['trace_maxima']}, so the "
        "computed minimal slice of every "
        "decided execution is base its trace "
        "minimum, end 7232, the guard check "
        "at pc 7232 passing so the minimal "
        "end there is 7232 itself, every "
        "satisfying slice widens the computed "
        "pair, a satisfying least slice is "
        "exactly that pair, and a proper "
        "satisfying slice containing the "
        "entry pc 282 exists exactly for the "
        f"{span['succeeding_count']} traces "
        "in the succeeding class with "
        "minimum above 0, the computed pair "
        "starting exactly at the entry pc "
        f"for the {span['trace_minima']['282']} "
        "with minimum 282 and no proper "
        "satisfying slice existing for the "
        f"{span['failing_count']} in the "
        "failing class with minimum 0, pc 0 "
        "traced exactly for those by "
        "serEntryTraceSpan_lo_eq_zero_iff_"
        "zero_mem; the checker is false on "
        f"{span['checker_false_count']} of "
        f"these traces and true on "
        f"{span['checker_true_count']}, the "
        "first hitting index of pc 0 ranging "
        f"{span['first_zero_index_min']} to "
        f"{span['first_zero_index_max']} "
        "with predecessor pcs "
        f"{span['predecessor_pcs']} "
        f"({span['predecessor_counts']}) and "
        "pc 0 occurring "
        f"{span['zero_count_min']} to "
        f"{span['zero_count_max']} times per "
        "failing trace, every failing first "
        "hitting index a successor index "
        f"({span['failing_first_zero_all_successor']}) "
        "with predecessor edges "
        f"{span['predecessor_edge_counts']}, "
        "Python-derived from the decided "
        "traces (these traces)",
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
        elf, data, generator="sbpf_slice_guard_classexec.py")
    rem_kernel = remainder_kernel_check(
        elf, whole, rem)
    kernel = {**kernel, "overlay": overlay,
              "census": census_kernel,
              "slice_guard_classexec": rem_kernel,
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
    spancond = rem["slice_guard_classexec"]["span"]
    hull_rows = [
        (r["lo"], r["hi"], r["base1"], r["n1"],
         r["base2"], r["n2"], r["hull_base"],
         r["hull_end"], r["hull_width"],
         r["span_ok"], r["is_minimal"])
        for r in rem["slice_guard_classexec"]
        ["hull_values"]]
    compose_rows = [
        (r["lo"], r["hi"], r["base"],
         r["width"], r["end"], r["span_ok"],
         r["is_minimal"], r["proper"],
         r["width_eq_span_width"],
         r["base_eq_entry"],
         r["end_in_fail_sites"])
        for r in rem["slice_guard_classexec"]
        ["compose_values"]]
    return {
        "kind": "memo-slice-guard-classexec",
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
                       "checker verdict against "
                       "the actual execution "
                       "outcome in BridgeDistance "
                       "(trichotomyOutcomeOk_eq_"
                       "zero_iff, trichotomy"
                       "OutcomeOk_eq_one_iff, "
                       "trichotomyOutcomeOk_eq_"
                       "two_iff and trichotomy"
                       "OutcomeOk_eq_three_iff: "
                       "outcome codes 0 / 1 / 2 "
                       "exactly succeeding, "
                       "failing unique-witness "
                       "and residual, each and "
                       "terminal, code 3 exactly "
                       "still running; trichotomy"
                       "OutcomeOk_halted_eq_"
                       "fault: the terminal kind "
                       "is not determined; "
                       "trichotomyExecCode_eq_"
                       "outcome: the execution "
                       "code equals the outcome "
                       "code of the generated "
                       "trace against the run "
                       "outcome class; trichotomy"
                       "ExecCode_sound_complete, "
                       "serEntry_trichotomyExec"
                       "Code_of_span and serEntry_"
                       "bridge_distance_"
                       "trichotomy_class_exec: "
                       "under a span containing "
                       "282 with no boundary "
                       "hypothesis execution "
                       "codes exactly their span "
                       "class and outcome "
                       "conditions; 32 of the "
                       "206 decided traces code "
                       "0 succeeding (exit 4, "
                       "abort 8, fault 20), 174 "
                       "code 1 unique-witness "
                       "failing (exit 133, abort "
                       "39, fault 2; 248 pc 46 "
                       "visits, 248 edge "
                       "occurrences, 69 taking "
                       "the edge more than "
                       "once), 0 code 2 residual "
                       "and 0 code 3 still "
                       "running, every decided "
                       "execution terminal within "
                       "its fuel (137 exit, 47 "
                       "abort, 22 fault) so the "
                       "outcome class is halted "
                       "on 137, fault on 69 and "
                       "running on 0 and the "
                       "execution code equals "
                       "the class code on all "
                       "206, neither observed "
                       "code determining the "
                       "terminal kind, Python-"
                       "derived; which class or "
                       "outcome an input not run "
                       "falls in, whether an "
                       "unrun execution is "
                       "terminal within a given "
                       "fuel, and which terminal "
                       "kind a code came from, "
                       "are not claimed), on top "
                       "of the iteration 76 "
                       "class-code checker "
                       "soundness and "
                       "completeness; proved is "
                       "the Lean "
                       "class-code checker "
                       "soundness and completeness "
                       "in BridgeDistance "
                       "(trichotomyClassOk_eq_zero_"
                       "iff_noEdge_not_residual: "
                       "code 0 exactly no pc 46 to "
                       "pc 0 edge and not residual; "
                       "trichotomyClassOk_eq_one_"
                       "iff_failing_unique_"
                       "firstZero: code 1 exactly "
                       "failing unique-witness "
                       "first entry into pc 0 from "
                       "pc 46; trichotomyClassOk_"
                       "eq_two_iff_otherwise: code "
                       "2 exactly neither succeeding "
                       "nor unique-witness; halt "
                       "codes 0 / 1 / 2 exactly "
                       "those conditions and halted, "
                       "3 exactly not halted, all "
                       "four together in "
                       "trichotomyClassHaltOk_sound_"
                       "complete; serEntry_"
                       "trichotomyClassCheck_of_"
                       "span and serEntry_bridge_"
                       "distance_trichotomy_class_"
                       "check: under a span "
                       "containing 282 with no "
                       "boundary hypothesis code 0 "
                       "exactly succeeding, code 1 "
                       "exactly failing with a "
                       "unique witness, code 2 "
                       "exactly failing residual, "
                       "halt codes exactly their "
                       "semantic conditions; 31 of "
                       "the 203 decided traces code "
                       "0 succeeding, 172 code 1 "
                       "unique-witness failing (245 "
                       "pc 46 visits, 245 edge "
                       "occurrences, 68 taking the "
                       "edge more than once), and 0 "
                       "code 2 residual, the "
                       "semantic conditions "
                       "recounting 31 / 172 / 0 / 0, "
                       "every decided execution "
                       "terminal within its fuel "
                       "(136 exit, 46 abort, 21 "
                       "fault) so the halt code "
                       "equals the class code on "
                       "all 203 and halt code 3 "
                       "occurs on none, "
                       "Python-derived; which class "
                       "an input not run falls in, "
                       "and whether an unrun "
                       "execution reaches the halt "
                       "condition within a given "
                       "fuel, are not claimed), on "
                       "top of the iteration 75 "
                       "class-code classifier "
                       "characterization; proved is "
                       "the Lean trichotomy "
                       "class-code classifier "
                       "characterization "
                       "in BridgeDistance "
                       "(trichotomyClassOk_eq_iff_"
                       "same_class: same code exactly "
                       "agreement on the succeeding "
                       "value, unique-witness "
                       "existence and the residual "
                       "class, injective on classes, "
                       "comparing two codes deciding "
                       "same class; trichotomyClass_"
                       "decidable and the three "
                       "decidable_of_class "
                       "definitions: code equality "
                       "and each class predicate "
                       "decidable by evaluating the "
                       "code; trichotomyClassHaltOk_"
                       "eq_iff: halt codes equal "
                       "exactly both halted with "
                       "equal class codes or both "
                       "not halted, the class lost "
                       "at 3; trichotomyClass_"
                       "decide_examples; serEntry_"
                       "trichotomyClass_decide_of_"
                       "boundary_of_span: under a "
                       "span containing 282 and the "
                       "exact boundary hypothesis "
                       "code never 2, code 0 exactly "
                       "succeeding, code 1 exactly "
                       "failing with a unique "
                       "witness, trace code equality "
                       "exactly same class and halt "
                       "code equality exactly both "
                       "halted with equal codes or "
                       "both not halted; serEntry_"
                       "bridge_distance_trichotomy_"
                       "class_decide: BridgeDistance "
                       "at entry 282 with that "
                       "classifier characterization "
                       "and a residual trace coding "
                       "2, sharing its code exactly "
                       "with the residual lists, not "
                       "succeeding, failing and "
                       "violating the hypothesis; 30 "
                       "of the 200 decided traces "
                       "code 0 succeeding, 170 code "
                       "1 unique-witness failing "
                       "(242 pc 46 visits, 242 edge "
                       "occurrences, 67 taking the "
                       "edge more than once), and 0 "
                       "code 2 residual, ordered "
                       "pairs sharing a code 29,800 "
                       "of 40,000 with code equality "
                       "matching same-class on all "
                       "40,000, every decided "
                       "execution terminal within "
                       "its fuel (135 exit, 45 "
                       "abort, 20 fault) so the halt "
                       "code equals the class code "
                       "on all 200 and halt code 3 "
                       "occurs on none, the boundary "
                       "hypothesis holding for all "
                       "200, Python-derived; which "
                       "class an input not run falls "
                       "in, and whether an unrun "
                       "execution reaches the halt "
                       "condition within a given "
                       "fuel, are not claimed), on "
                       "top of the iteration 74 "
                       "trichotomy class-code "
                       "characterization; "
                       "proved is the Lean trichotomy "
                       "class-code characterization in "
                       "BridgeDistance (trichotomyClassOk "
                       "0 succeeding, 1 unique-witness, 2 "
                       "residual, each value exact, no "
                       "fourth value; trichotomyClassHaltOk "
                       "0 / 1 / 2 exactly that class and "
                       "halted together, 3 exactly not "
                       "halted, no fifth value; "
                       "trichotomyClass_examples; "
                       "trichotomyClass_halt_stable: the "
                       "code stable under every larger fuel "
                       "once terminal; "
                       "serEntry_trichotomyClass_of_"
                       "boundary_of_span: under a span "
                       "containing 282 and the exact "
                       "boundary hypothesis code never 2, "
                       "code 0 exactly succeeding, code 1 "
                       "exactly failing with a unique "
                       "witness; serEntry_bridge_distance_"
                       "trichotomy_class: BridgeDistance at "
                       "entry 282 with that code "
                       "characterization and a residual "
                       "trace coding 2, not succeeding, "
                       "failing and violating the "
                       "hypothesis; 29 of the 197 decided "
                       "traces code 0 succeeding, 168 code "
                       "1 unique-witness failing (239 pc 46 "
                       "visits, 239 edge occurrences, 66 "
                       "taking the edge more than once), "
                       "and 0 code 2 residual, every "
                       "decided execution terminal within "
                       "its fuel (134 exit, 44 abort, 19 "
                       "fault) so the halt code equals the "
                       "class code on all 197 and halt code "
                       "3 occurs on none, the boundary "
                       "hypothesis holding for all 197, "
                       "Python-derived; which class an "
                       "input not run falls in, and whether "
                       "an unrun execution reaches the halt "
                       "condition within a given fuel, are "
                       "not claimed), on top of the "
                       "iteration 73 succeeding-class "
                       "characterization; "
                       "proved is the Lean succeeding-class "
                       "characterization in BridgeDistance "
                       "(succeeding_iff_noEdge_and_not_residual: "
                       "succeeding exactly no pc 46 to pc 0 edge "
                       "and not residual; HaltCondition, "
                       "haltConditionOk_eq_true_iff and "
                       "haltCondition_iff_halted_or_fault: the "
                       "halt condition is the outcome terminal "
                       "within the fuel, halted or faulted; "
                       "succeedingNoEdgeHaltOk_eq_true_iff_of_"
                       "not_residual and succeedingNoEdgeHalt_"
                       "decidable_of_not_residual: under not "
                       "residual the checker, no edge and the "
                       "halt value, true exactly succeeding "
                       "and halted together, decidable by "
                       "evaluating it; succeedingNoEdgeHalt_"
                       "examples: each hypothesis needed; "
                       "succeeding_halt_stable: the succeeding "
                       "and edge values stable under every "
                       "larger fuel once terminal; "
                       "serEntry_spanStartSucceeding_and_halt_"
                       "iff_checker_of_boundary_of_span and "
                       "serEntry_spanStartSucceeding_and_halt_"
                       "decidable_of_boundary_of_span: under a "
                       "span containing 282 and the exact "
                       "boundary hypothesis succeeding and "
                       "the halt condition together exactly "
                       "the checker value; "
                       "serEntry_bridge_distance_succeeding_"
                       "no_edge_halt: BridgeDistance at entry "
                       "282 with that characterization, not "
                       "residual and fuel stability under the "
                       "boundary hypothesis, and a residual "
                       "trace not succeeding, failing and "
                       "violating the hypothesis; 28 of the "
                       "194 decided traces are succeeding, "
                       "166 unique-witness failing (237 pc 46 "
                       "visits, 237 edge occurrences, 66 "
                       "taking the edge more than once), and "
                       "0 residual, every decided execution "
                       "terminal within its fuel (133 exit, "
                       "43 abort, 18 fault) so the succeeding "
                       "checker is true on exactly the 28 "
                       "succeeding and false on the 166 "
                       "failing, the boundary hypothesis "
                       "holding for all 194, Python-derived; "
                       "that an unrun trace is not residual, "
                       "which class an input not run falls "
                       "in, and whether an unrun execution "
                       "reaches the halt condition within a "
                       "given fuel, are not claimed), on top "
                       "of the iteration 72 residual "
                       "characterization; "
                       "proved is the Lean residual-class "
                       "characterization in BridgeDistance "
                       "(FailingWithoutWitness naming pc 0 present "
                       "with no witness index; "
                       "failingWithoutWitnessOk_eq_true_iff and "
                       "failingWithoutWitness_decidable; "
                       "witness_trichotomy: every pc list exactly "
                       "one of succeeding, unique-witness or "
                       "residual; "
                       "failingWithoutWitness_iff_firstZero: "
                       "residual exactly a first hitting index at "
                       "index 0 or with predecessor other than pc "
                       "46 and pc 0; "
                       "boundary_iff_not_failingWithoutWitness: "
                       "the boundary hypothesis exactly not "
                       "residual; failingWithoutWitness_examples; "
                       "serEntry_spanStartFailing_iff_"
                       "existsUnique_of_boundary_of_span: "
                       "under a span containing 282 and the exact "
                       "boundary hypothesis failing exactly "
                       "unique-witness existence; "
                       "serEntry_bridge_distance_witness_residual: "
                       "BridgeDistance at entry 282 with the "
                       "trichotomy, failing exactly unique-witness "
                       "and not residual under that hypothesis, "
                       "and a residual trace failing, violating "
                       "the hypothesis and first entering pc 0 "
                       "from a named predecessor other than 46 and "
                       "0; 26 of the 191 decided traces are "
                       "succeeding, 165 unique-witness failing "
                       "(236 pc 46 visits, 236 edge occurrences, "
                       "66 taking the edge more than once), and 0 "
                       "residual, the boundary hypothesis holding "
                       "for all 191, Python-derived; that an unrun "
                       "failing trace is not residual is not "
                       "claimed, and which class an input not run "
                       "falls in is not claimed), on top of the "
                       "iteration 71 witness-uniqueness "
                       "characterization ("
                       "proved is the Lean "
                       "witness-uniqueness "
                       "characterization in "
                       "BridgeDistance "
                       "(FailingWitnessIndex "
                       "naming the first index "
                       "entering pc 0 via the "
                       "46 to 0 edge; "
                       "failingWitnessIndex_"
                       "unique: two such indices "
                       "are equal however often "
                       "the edge occurs later; "
                       "failingWitnessIndexOk_eq_"
                       "true_iff and "
                       "failingWitnessIndex_"
                       "decidable: the boolean "
                       "candidate checker "
                       "decides the predicate at "
                       "a named index; "
                       "failingEdge46To0Witness_"
                       "eq_some_iff: the computed "
                       "witness is some k "
                       "exactly at the witness "
                       "indices; "
                       "failingEdge46To0Ok_eq_"
                       "true_iff_existsUnique "
                       "and failingWitness_"
                       "existsUnique_decidable: "
                       "the checker true exactly "
                       "when a unique witness "
                       "index exists, decidable "
                       "by evaluating the "
                       "checker; "
                       "failingEdge46To0Witness_"
                       "eq_none_iff: witness "
                       "none exactly when no "
                       "witness index exists; "
                       "failingWitnessIndex_of_"
                       "firstZero: any "
                       "first-entry candidate is "
                       "the witness index; "
                       "spanStartSucceedingOk_"
                       "true_imp_no_witness: a "
                       "succeeding list has no "
                       "witness at all; "
                       "failingWitnessIndex_"
                       "second_edge and "
                       "failingWitnessIndex_"
                       "near_miss: the second "
                       "edge occurrence is not a "
                       "second witness and the "
                       "edge after pc 0 is "
                       "entered is no witness; "
                       "serEntry_spanStart"
                       "Failing_iff_checker_of_"
                       "boundary_of_span and its "
                       "decidable form; "
                       "serEntry_bridge_distance_"
                       "witness_unique: "
                       "BridgeDistance at entry "
                       "282 with every failing "
                       "trace under the exact "
                       "boundary hypothesis "
                       "having a unique first "
                       "index entering pc 0 via "
                       "46 to 0 with a running "
                       "step there strictly "
                       "before the terminal "
                       "step, and a succeeding "
                       "trace having no witness; "
                       "163 of the 188 decided "
                       "traces are in the "
                       "failing class, each with "
                       "exactly one witness "
                       "candidate index (233 "
                       "pc 46 visits, 233 edge "
                       "occurrences), and 25 in "
                       "the succeeding class "
                       "(five at minimum 2, two "
                       "at 62, eighteen at 282, "
                       "checker false, witness "
                       "none, no witness "
                       "candidate), the boundary "
                       "hypothesis holding for "
                       "all 188, Python-derived; "
                       "that an unrun failing "
                       "trace enters pc 0 from "
                       "pc 46 is not claimed), "
                       "on top of the iteration "
                       "70 failing-edge "
                       "characterization "
                       "(firstEdge46To0_eq_some_"
                       "iff and firstEdge46To0_"
                       "unique and firstEdge46To0_"
                       "eq_none_iff; "
                       "failingEdge46To0Ok_eq_"
                       "true_iff and "
                       "failingEdge46To0Witness_"
                       "unique; firstZeroFrom46Ok_"
                       "iff_failingEdge46To0Ok: "
                       "the checker true exactly "
                       "when the first entry into "
                       "pc 0 is from pc 46; "
                       "failing_without_edge_"
                       "counterexample: [282, 7, "
                       "0] failing with no edge, "
                       "the boundary exact; "
                       "traceFuel_succ_entry_"
                       "running and "
                       "failingEdge46To0Ok_"
                       "traceFuel_before_"
                       "terminal: the checker on "
                       "a trace gives the unique "
                       "witness with a running "
                       "step from pc 46 to pc 0 "
                       "strictly before the "
                       "terminal step; "
                       "serEntry_spanStartFailing"
                       "From46_iff_checker_of_"
                       "span and its decidable "
                       "form; serEntry_bridge_"
                       "distance_failing_edge: "
                       "BridgeDistance at entry "
                       "282 with, under the exact "
                       "boundary hypothesis "
                       "(succeeding, or first "
                       "entry from pc 46), "
                       "failing exactly when the "
                       "checker is true, that is "
                       "exactly when the edge is "
                       "taken before the halt or "
                       "fault; 161 of the 185 "
                       "decided traces are in the "
                       "failing class, each with "
                       "checker true and first "
                       "entry from pc 46 (230 "
                       "pc 46 visits, 230 edge "
                       "occurrences), and 24 in "
                       "the succeeding class "
                       "(five at minimum 2, two "
                       "at 62, seventeen at 282, "
                       "checker false, first-edge "
                       "none, no pc 46 visit), "
                       "the boundary hypothesis "
                       "holding for all 185, "
                       "Python-derived; that an "
                       "unrun failing trace "
                       "enters pc 0 from pc 46 "
                       "is not claimed), on top "
                       "of the iteration 69 edge "
                       "characterization (proved "
                       "is the Lean "
                       "pc 46 to pc 0 edge "
                       "characterization in "
                       "BridgeDistance "
                       "(relPc_46_neg47; "
                       "step_callImm_46_to_0_of_"
                       "depth_lt and "
                       "step_callImm_46_callDepth_"
                       "of_depth_ge and "
                       "step_callImm_46_cases: the "
                       "call at pc 46 runs to pc 0 "
                       "with a return-47 frame "
                       "below maxCallDepth and "
                       "faults callDepth in place "
                       "at or past it, no third "
                       "case; traceFuel_edge46To0_"
                       "of_depth_lt; "
                       "edge46To0Ok_eq_true_iff "
                       "and firstZeroFrom46Ok_eq_"
                       "true_iff and "
                       "firstZeroFrom46Ok_true_imp "
                       "and spanStartSucceedingOk_"
                       "true_imp_edge_false; "
                       "serEntry_spanStartFailing"
                       "From46_iff; "
                       "serEntry_spanStart"
                       "Succeeding_split_of_span: "
                       "the succeeding class "
                       "exactly below-entry or "
                       "at-entry, neither carrying "
                       "the edge; "
                       "serEntry_bridge_distance_"
                       "guard_edge: BridgeDistance "
                       "at entry 282 with the "
                       "classification, the "
                       "failing-from-46 "
                       "characterization, the "
                       "succeeding split and the "
                       "step dichotomy as the "
                       "exactly stated remainder; "
                       "159 of the 182 decided "
                       "traces are in the failing "
                       "class, each first entering "
                       "pc 0 from pc 46, pc 46 "
                       "visited only by failing "
                       "traces (228 visits, 228 "
                       "edge occurrences), and 23 "
                       "in the succeeding class "
                       "(five at minimum 2, two "
                       "at 62, sixteen at 282, no "
                       "pc 46 visit and no edge), "
                       "Python-derived; that an "
                       "unrun failing trace enters "
                       "pc 0 from pc 46 is not "
                       "claimed), on top of the "
                       "iteration 68 classification "
                       "(proved is the Lean "
                       "succeeding and failing "
                       "trace characterization in "
                       "BridgeDistance "
                       "(SpanStartSucceeding and "
                       "SpanStartFailing naming "
                       "the two classes in full; "
                       "spanStartSucceedingOk_eq_"
                       "true_iff, "
                       "spanStartFailingOk_eq_"
                       "true_iff and "
                       "spanStart_classify_ok_"
                       "dichotomy; "
                       "mem_traceEdges_of_"
                       "getElem?_succ and "
                       "spanStartFirstZero_succ_"
                       "predecessor_edge_of_head_"
                       "ne_zero; serEntry_trace_"
                       "getElem?_zero_282_of_span; "
                       "serEntry_spanStart"
                       "Succeeding_iff_checker_"
                       "true_of_span and "
                       "serEntry_spanStartFailing_"
                       "iff_checker_false_of_span "
                       "and _iff_lo_pos_of_span / "
                       "_iff_lo_eq_zero_of_span: "
                       "the succeeding class "
                       "exactly when the checker "
                       "is true and the minimum "
                       "above 0, the failing "
                       "class exactly when the "
                       "checker is false and the "
                       "minimum 0; "
                       "serEntry_spanStart_"
                       "classify_of_span: exactly "
                       "one class, never both "
                       "and never neither; "
                       "serEntry_spanStart"
                       "Succeeding_decidable_of_"
                       "span and "
                       "serEntry_spanStartFailing_"
                       "decidable_of_span; "
                       "serEntry_composed_of_"
                       "spanStartSucceeding; "
                       "serEntry_spanStartFailing_"
                       "predecessor_edge; "
                       "serEntry_bridge_distance_"
                       "guard_classify: "
                       "BridgeDistance at entry "
                       "282 with the two "
                       "characterizations, the "
                       "exact dichotomy and the "
                       "composed correspondence "
                       "on the succeeding side as "
                       "the exactly stated "
                       "remainder; 157 of the 179 "
                       "decided traces are in the "
                       "failing class, each first "
                       "hitting pc 0 after pc 46, "
                       "and 22 in the succeeding "
                       "class, Python-derived; "
                       "which class an input not "
                       "run falls in is not "
                       "claimed), on top of the "
                       "iteration 67 witness "
                       "criterion "
                       "(span-start criterion as a "
                       "decision procedure with "
                       "exact failure witnesses in "
                       "BridgeDistance "
                       "(spanStartProperOk_eq_true_"
                       "iff and _eq_false_iff; "
                       "spanStartFirstZero_eq_none_"
                       "iff and _eq_some_iff and "
                       "_unique and _predecessor; "
                       "sliceGuardSpanShape_proper_"
                       "containing_282_decidable "
                       "and serEntrySliceGuard"
                       "Condition_proper_containing_"
                       "282_decidable_of_span: the "
                       "existential proper-slice "
                       "propositions decidable at "
                       "both layers; serEntry_"
                       "spanStartProperOk_eq_true_"
                       "iff_of_span and _eq_false_"
                       "iff_of_span: the checker on "
                       "the trace true exactly on "
                       "the succeeding side and "
                       "false exactly on the "
                       "failing side with the "
                       "computed first hitting "
                       "index and named nonzero "
                       "predecessor; serEntry_"
                       "spanStartProperOk_eq_"
                       "decide_lo_pos_of_span; "
                       "serEntry_composed_of_"
                       "spanStartProperOk_true; "
                       "serEntry_bridge_distance_"
                       "guard_witness: BridgeDistance "
                       "at entry 282 with the "
                       "checker criteria and exact "
                       "failure witness as the "
                       "exactly stated remainder; "
                       "the checker is false on 157 "
                       "of the 179 decided traces, "
                       "each first hitting pc 0 "
                       "after pc 46, and true on "
                       "22, Python-derived; which "
                       "checker value an input not "
                       "run gets is not claimed), "
                       "on top of the iteration 66 "
                       "entry criterion "
                       "(proper-slice criterion "
                       "instantiated at the "
                       "concrete Memo entry pc 282 "
                       "in BridgeDistance "
                       "(serEntryTraceSpan_lo_eq_"
                       "zero_iff_zero_mem and _lo_"
                       "pos_iff_zero_not_mem: the "
                       "span minimum is 0 exactly "
                       "when pc 0 is traced and "
                       "above 0 exactly when it "
                       "is not; sliceGuardSpanShape_"
                       "base_eq_zero_of_lo_zero "
                       "and sliceGuardSpanShape_"
                       "proper_containing_282_"
                       "exists_iff: the span-shape "
                       "layer; serEntrySliceGuard"
                       "Condition_no_proper_"
                       "containing_282_of_zero_mem "
                       "and _proper_containing_282_"
                       "exists_iff_zero_not_mem: "
                       "the named-condition layer; "
                       "serEntrySliceGuardCondition_"
                       "entry282_dichotomy_of_span: "
                       "reaching pc 0 forces every "
                       "satisfying base to 0, not "
                       "reaching it makes the "
                       "computed pair proper, "
                       "containing 282 and "
                       "satisfying; serEntry_"
                       "composed_proper_containing_"
                       "282_of_zero_not_mem; "
                       "sliceGuardComputeMinimal_"
                       "entry282_concrete: the "
                       "decided minima 0, 2, 62 "
                       "and 282 at maximum 7232; "
                       "serEntry_bridge_distance_"
                       "guard_entry282: "
                       "BridgeDistance at entry "
                       "282 with the criterion as "
                       "the exactly stated "
                       "remainder; 157 of the 179 "
                       "decided traces reach pc 0 "
                       "and 22 start past it, "
                       "Python-derived; which side "
                       "an input not run falls on "
                       "is not claimed), on top "
                       "of the iteration 65 "
                       "computed bound composed "
                       "directly into the "
                       "proper-slice statement of "
                       "SerEntrySliceGuardCondition "
                       "in BridgeDistance "
                       "(sliceGuardComputeMinimal_"
                       "width_eq_of_guardOk and "
                       "_width_eq_succ_of_guardFail "
                       "and _width_bounds: width "
                       "exactly hi - lo or one "
                       "more by the guard check at "
                       "hi; sliceGuardComputeMinimal_"
                       "base_eq_entry_iff and "
                       "_base_le_entry_iff: base "
                       "the entry pc exactly when "
                       "the minimum is; "
                       "serEntrySliceGuardCondition_"
                       "width_ge_computeMinimal_of_span: "
                       "every satisfying slice at "
                       "least as wide as the "
                       "computed slice; "
                       "serEntrySliceGuardCondition_"
                       "proper_bounds_of_span: "
                       "proper containing-entry "
                       "bounds with the computed "
                       "bound stated directly; "
                       "serEntrySliceGuardCondition_"
                       "eq_computeMinimal_iff_of_span: "
                       "equality exactly satisfying "
                       "and tight on both sides; "
                       "sliceGuardComputeMinimal_"
                       "failSite_in_span: failing "
                       "sites inside the span lie "
                       "inside the computed "
                       "interval without blocking "
                       "it; sliceGuardComputeMinimal_"
                       "end_mem_failSites and "
                       "_end_not_mem_failSites_of_guardOk: "
                       "computed end a failing "
                       "site only one past a "
                       "failing hi; "
                       "serEntry_bridge_distance_"
                       "guard_compose: "
                       "BridgeDistance with the "
                       "composed bound as the "
                       "exactly stated remainder; "
                       "on top of the iteration 64 "
                       "computation behaviour "
                       "(sliceGuardComputeMinimal: "
                       "the pair (base, width) "
                       "computed from the span "
                       "alone; "
                       "sliceGuardSpanShape_computeMinimal "
                       "and _computeMinimal_le and "
                       "sliceGuardSpanShape_eq_"
                       "computeMinimal_of_least: at "
                       "the span-shape layer the "
                       "computed pair satisfies, "
                       "every shape slice widens "
                       "it, and a least shape slice "
                       "is exactly it; "
                       "sliceGuardIsMinimalOk_"
                       "computeMinimal and "
                       "sliceGuardIsMinimalOk_iff_"
                       "eq_computeMinimal: the "
                       "decidable minimality "
                       "boolean passes exactly at "
                       "the computed pair; "
                       "serEntrySliceGuardCondition_"
                       "computeMinimal_of_span and "
                       "_computeMinimal_le_of_span: "
                       "at the named-condition "
                       "layer the computed pair "
                       "satisfies and every "
                       "satisfying slice widens it, "
                       "the proper-slice statement "
                       "carrying the computed bound "
                       "on both ends; "
                       "serEntrySliceGuardCondition_"
                       "eq_computeMinimal_of_least_"
                       "of_span: a satisfying least "
                       "slice is exactly the "
                       "computed pair; "
                       "serEntry_composed_of_span_"
                       "computeMinimal; "
                       "sliceGuardComputeMinimal_"
                       "contains_span and _proper_"
                       "iff and _end_eq_hi_iff and "
                       "_end_eq_succ_iff: where the "
                       "output sits against the "
                       "span and the guard check; "
                       "serEntrySliceGuardCondition_"
                       "proper_containing_exists_"
                       "iff_of_span and _base_eq_"
                       "zero_of_span_lo_zero: a "
                       "proper satisfying slice "
                       "containing the entry pc "
                       "exists exactly when lo is "
                       "above 0; "
                       "serEntrySliceGuardCondition_"
                       "end_gt_hi_of_end_mem_"
                       "failSites: a satisfying "
                       "slice ending at a failing "
                       "lddw site ends strictly "
                       "past hi; "
                       "serEntry_bridge_distance_"
                       "guard_compute: "
                       "BridgeDistance with the "
                       "computation facts as the "
                       "exactly stated remainder), "
                       "plus kernel-decided facts: "
                       "the computed pair at the "
                       "decided spans (lo 282, hi "
                       "7232 returns base 282, "
                       "width 6950, end 7232, "
                       "proper, starting exactly "
                       "at the entry pc 282; lo 0 "
                       "returns base 0, width 7232; "
                       "lo 2 width 7230, lo 62 "
                       "width 7170; lo 282, hi 323 "
                       "width 42, end 324; lo 0, "
                       "hi 322 width 322) with the "
                       "span and minimality "
                       "booleans at the computed "
                       "pair, the width-equals-"
                       "span-width, base-equals-"
                       "entry and end-in-failing-"
                       "sites values, the checker "
                       "over the "
                       "visited union false at the "
                       "proper computed slice and "
                       "true at base 0, N 7232 and "
                       "widened, pc 323 in the "
                       "failing sites with 197 "
                       "failing sites inside the "
                       "computed entry slice, the "
                       "hull, minimal end, "
                       "minimality and span values "
                       "of the earlier legs, the "
                       "guard decode checks at pc "
                       "282 and pc 7232, pc 0 and "
                       "pc 7232 in the visited "
                       "list, the remainder counts "
                       "(37 callx sites split 10 "
                       "visited / 27 unvisited, "
                       "204 failing guard sites), "
                       "the siteCensus count list "
                       "over the packed whole "
                       "text, visited bitmap and "
                       "jump-edge list of the one "
                       "hundred seventy-nine "
                       "decided executions, the "
                       "bitmap equality, and three "
                       "further complete "
                       "executions; the per-case "
                       "trace spans, guard-site "
                       "classification and visited "
                       "site lists over the decoded "
                       "Memo slots and decided "
                       "traces are Python-derived "
                       "and re-derived in tests, "
                       "not kernel-decided; the 150 "
                       "all-signer differential "
                       "reaching new sites 636 / "
                       "642 / 643 / 644 is "
                       "interpreter-exercised only, "
                       "not kernel decided; "
                       "visited is not reachable "
                       "in general, unvisited does "
                       "not mean unreachable, which "
                       "span an input not run has "
                       "is not claimed, and "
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
            "slice-guard succeeding facts: "
            f"{spancond['succeeding_count']} "
            "succeeding, "
            f"{spancond['unique_witness_count']} "
            "unique-witness and "
            f"{spancond['residual_count']} "
            "residual over "
            f"{spancond['total_cases']} decided "
            "traces, halt counts "
            f"{spancond['halt_counts']}, halted "
            f"{spancond['halted_count']} of "
            f"{spancond['total_cases']}, no edge "
            f"{spancond['no_edge_count']}, "
            "succeeding checker true "
            f"{spancond['succeeding_no_edge_halt_count']} "
            "and failing with checker true "
            f"{spancond['failing_no_edge_halt_count']}, "
            "boundary hypothesis holding for "
            f"{spancond['boundary_hypothesis_count']} "
            "of "
            f"{spancond['total_cases']} "
            "(Python-derived, re-derived in "
            "tests); succeeding checker values on "
            "concrete pc lists including the "
            "not-halted [282] list and the "
            "residual [282, 7, 0] counterexample "
            "and over the visited list (true, "
            "though the union is residual) "
            "kernel-decided in the remainder "
            "fragment; "
            "slice-guard witness-residual facts: "
            f"{spancond['trichotomy_counts']} "
            "trichotomy recount over the decided "
            "traces, residual "
            f"{spancond['residual_count']} of "
            f"{spancond['total_cases']}, boundary "
            "hypothesis holding for "
            f"{spancond['boundary_hypothesis_count']} "
            "of "
            f"{spancond['total_cases']} "
            "(Python-derived, re-derived in "
            "tests); residual checker values on "
            "concrete pc lists including the "
            "[282, 7, 0] counterexample, the "
            "[282, 0, 46, 0] near miss and the "
            "[0] head-entry shape and over the "
            "visited list (true) kernel-decided "
            "in the remainder fragment; "
            "slice-guard witness-unique facts: "
            f"{spancond['unique_witness_count']} "
            "of "
            f"{spancond['failing_count']} "
            "failing decided traces with "
            "exactly one witness candidate "
            "index, "
            f"{spancond['succeeding_no_witness_count']} "
            "of "
            f"{spancond['succeeding_count']} "
            "succeeding decided traces with no "
            "witness candidate, "
            f"{spancond['failing_multiple_edge_count']} "
            "failing traces taking the edge "
            "more than once, all of them with "
            "a unique witness candidate "
            f"({spancond['multiple_edge_unique_witness_count']}) "
            "(Python-derived, re-derived in "
            "tests); candidate checker values "
            "on concrete pc lists including the "
            "second-edge and near-miss shapes "
            "and over the visited list (false "
            "at index 0) kernel-decided in the "
            "remainder fragment; "
            "slice-guard failing-edge facts: "
            f"{spancond['failing_edge_count']} of "
            f"{spancond['total_cases']} "
            "decided traces with checker true, "
            "boundary hypothesis holding for "
            f"{spancond['boundary_hypothesis_count']} "
            "of "
            f"{spancond['total_cases']}, "
            "witness index "
            f"{spancond['failing_edge_witness_min']} "
            "to "
            f"{spancond['failing_edge_witness_max']}, "
            "first edge at the witness in "
            f"{spancond['first_edge_equals_witness_count']} "
            "of "
            f"{spancond['failing_count']} "
            "failing traces (Python-derived, "
            "re-derived in tests); checker / "
            "witness / first-edge values on "
            "concrete pc lists including the "
            "[282, 7, 0] counterexample shape "
            "and over the visited list (false / "
            "none / none) kernel-decided in "
            "the remainder fragment; "
            "slice-guard edge facts: "
            f"{spancond['failing_count']} of "
            f"{spancond['total_cases']} "
            "decided traces in the failing "
            "class and "
            f"{spancond['succeeding_count']} "
            "in the succeeding class, every "
            "failing first hitting index a "
            "successor index "
            f"({spancond['failing_first_zero_all_successor']}) "
            "with predecessor edges "
            f"{spancond['predecessor_edge_counts']} "
            "(Python-derived, re-derived in "
            "tests); succeeding / failing "
            "class boolean values on concrete "
            "pc lists and over the visited "
            "list (succeeding false / failing "
            "true) kernel-decided in the "
            "remainder fragment; "
            "slice-guard witness facts: "
            f"checker false on "
            f"{spancond['checker_false_count']} "
            f"of {spancond['total_cases']} "
            "decided traces and true on "
            f"{spancond['checker_true_count']}, "
            "first hitting index of pc 0 "
            f"{spancond['first_zero_index_min']}"
            f" to "
            f"{spancond['first_zero_index_max']}, "
            "predecessor pcs "
            f"{spancond['predecessor_pcs']} "
            f"({spancond['predecessor_counts']}), "
            "pc 0 occurring "
            f"{spancond['zero_count_min']} to "
            f"{spancond['zero_count_max']} times "
            "per failing trace (Python-derived, "
            "re-derived in tests); checker and "
            "first-zero values on concrete pc "
            "lists and over the visited list "
            "(false / some 0) and the pc 46 "
            "callImm opcode 133 and immediate "
            "-47 kernel-decided in the "
            "remainder fragment; "
            "slice-guard entry facts: "
            f"{spancond['reaches_both_extremes_count']} "
            "of the decided traces reach pc 0 "
            "(minimum 0, failing side, no proper "
            "satisfying slice containing 282) and "
            f"{spancond['total_cases'] - spancond['reaches_both_extremes_count']} "
            "start past pc 0 (succeeding side), "
            "trace minima "
            f"{spancond['trace_minima']} "
            "(Python-derived, re-derived in "
            "tests); entry values (lo, base, "
            "width, end, proper, base eq entry, "
            "contains entry, span ok, minimal, "
            "reaches zero, proper exists) at hi "
            "7232 kernel-decided in the remainder "
            "fragment; "
            f"{spancond['reaches_both_extremes_count']} "
            "of "
            f"{spancond['total_cases']} "
            "decided traces reach both pc 0 and pc "
            "7232, all reach pc 7232, trace minima "
            f"{spancond['trace_minima']} "
            "(Python-derived from the decided "
            "traces, re-derived in tests); guard "
            "decode checks at pc 282 and pc 7232 "
            "pass, the checker over the visited "
            "list is false at the proper computed "
            "slice base 282, N 6950 and true "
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
            "at hi 323, hull values "
            f"{hull_rows} and computed values "
            "(lo, hi, base, width, end, span ok, "
            "minimal, proper, width eq span "
            "width, base eq entry, end in "
            "failing sites) "
            f"{compose_rows}, pc 323 in the "
            "failing sites and 197 failing sites "
            "inside the computed entry slice "
            "[282, 7232] (kernel-decided); "
            "concrete "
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
            "proper span, span-hull minimality, "
            "canonical hull minimality, composed "
            "width, entry base, entry guard, "
            "entry proper, witness checker, "
            "witness first-zero and witness "
            "pc46 claimed false, classify "
            "succeeding and classify failing "
            "claimed not true, edge claimed "
            "not false and first-zero-from-46 "
            "claimed not true) are "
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
        "# Memo slice guard condition: "
        "the checker verdict against the "
        "actual execution outcome, execution "
        "code 0 exactly succeeding and "
        "terminal, code 1 failing unique-"
        "witness and terminal, code 2 "
        "residual and terminal, code 3 still "
        "running, terminal kind not "
        "determined, in BridgeDistance, over "
        "the kernel-decided executions",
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
    bound = rem["slice_guard_classexec"]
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
    hull_rows = [(r['lo'], r['hi'], r['base1'],
                  r['n1'], r['base2'], r['n2'],
                  r['hull_base'], r['hull_end'],
                  r['hull_width'], r['span_ok'],
                  r['is_minimal'])
                 for r in bound['hull_values']]
    compose_rows = [(r['lo'], r['hi'],
                     r['base'], r['width'],
                     r['end'], r['span_ok'],
                     r['is_minimal'],
                     r['proper'],
                     r['width_eq_span_width'],
                     r['base_eq_entry'],
                     r['end_in_fail_sites'])
                    for r in
                    bound['compose_values']]
    entry_rows = [(r['lo'], r['base'],
                   r['width'], r['end'],
                   r['proper'],
                   r['base_eq_entry'],
                   r['contains_entry'],
                   r['span_ok'], r['is_minimal'],
                   r['reaches_zero'],
                   r['proper_exists'])
                  for r in bound['entry_values']]
    lines.append(
        f"- slice-guard entry: "
        f"{bound['entry_classification']['reaches_zero_count']} "
        f"of {bound['entry_classification']['total_cases']} "
        "decided traces reach pc 0 (minimum 0, "
        "failing side, no proper satisfying "
        "slice containing 282) and "
        f"{bound['entry_classification']['past_zero_count']} "
        "start past pc 0 (succeeding side), "
        "trace minima "
        f"{bound['entry_classification']['trace_minima']} "
        "(Python-derived spans); entry values "
        "(lo, base, width, end, proper, base "
        "eq entry, contains entry, span ok, "
        "minimal, reaches zero, proper exists) "
        f"at hi 7232 {entry_rows} "
        "(kernel-decided).")
    lines.append(
        f"- slice-guard entry: "
        f"{bound['span']['reaches_both_extremes_count']} "
        f"of {bound['span']['total_cases']} "
        "decided traces reach both pc 0 and pc "
        f"{bound['last_pc']}, all reach pc "
        f"{bound['last_pc']}, trace minima "
        f"{bound['span']['trace_minima']} "
        "(Python-derived spans); guard decode "
        f"checks at entry pc {bound['entry_pc']} "
        f"({bound['guard_decode_ok_entry']}, "
        f"opcode {bound['entry_opcode']}) and "
        f"pc {bound['last_pc']} "
        f"({bound['guard_decode_ok_last']}) "
        "pass, checker over the visited list "
        "false at the proper computed slice "
        "base 282, N 6950 "
        f"({bound['checker_proper_base282_n6950']}), "
        "true at "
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
        f"{minimal_rows}, hull (lo, hi, base1, "
        "N1, base2, N2, hull base, hull end, "
        "hull width, span ok, minimal) "
        f"{hull_rows}, composed (lo, hi, base, "
        "width, end, span ok, minimal, "
        "proper, width eq span width, base "
        "eq entry, end in failing sites) "
        f"{compose_rows}, failing "
        "sites inside the computed entry "
        "slice [282, 7232] "
        f"{bound['failing_sites_in_entry_slice']} "
        "first at pc "
        f"{bound['first_failing_site_at_or_after_entry']} "
        "(kernel-decided).")
    witness_rows = [(r['pcs'], r['checker_ok'],
                     r['first_zero'])
                    for r in bound['witness_values']]
    lines.append(
        f"- slice-guard witness: checker false "
        f"on {bound['witness_classification']['checker_false_count']} "
        f"of {bound['witness_classification']['total_cases']} "
        "decided traces and true on "
        f"{bound['witness_classification']['checker_true_count']}, "
        "first hitting index of pc 0 "
        f"{bound['witness_classification']['first_zero_index_min']} "
        f"to {bound['witness_classification']['first_zero_index_max']}, "
        "predecessor pcs "
        f"{bound['witness_classification']['predecessor_pcs']} "
        f"({bound['witness_classification']['predecessor_counts']}), "
        "pc 0 occurring "
        f"{bound['witness_classification']['zero_count_min']} "
        f"to {bound['witness_classification']['zero_count_max']} "
        "times per failing trace "
        "(Python-derived spans); witness values "
        "(pcs, checker ok, first zero) "
        f"{witness_rows}, checker over the "
        "visited list "
        f"({bound['visited_checker_ok']}, "
        f"first zero {bound['visited_first_zero']}), "
        f"pc 46 opcode {bound['pc46_opcode']} "
        f"immediate {bound['pc46_imm']} target "
        f"{bound['pc46_target']} "
        "(kernel-decided).")
    classify_rows = [(r['pcs'],
                      r['succeeding_ok'],
                      r['failing_ok'])
                     for r in bound['classify_values']]
    lines.append(
        f"- slice-guard classify: "
        f"{bound['classify_classification']['failing_count']} "
        f"of {bound['classify_classification']['total_cases']} "
        "decided traces in the failing class "
        "and "
        f"{bound['classify_classification']['succeeding_count']} "
        "in the succeeding class, every "
        "failing first hitting index a "
        "successor index "
        f"({bound['classify_classification']['failing_first_zero_all_successor']}) "
        "with predecessor edges "
        f"{bound['classify_classification']['predecessor_edge_counts']} "
        "(Python-derived spans); class "
        "values (pcs, succeeding ok, failing "
        f"ok) {classify_rows}, class values "
        "over the visited list "
        f"({bound['visited_succeeding_ok']}, "
        f"{bound['visited_failing_ok']}) "
        "(kernel-decided).")
    edge_rows = [(r['pcs'],
                  r['edge46_to_0_ok'],
                  r['first_zero_from_46_ok'])
                 for r in bound['edge_values']]
    lines.append(
        f"- slice-guard edge: "
        f"{bound['edge_classification']['failing_first_zero_from_46_count']} "
        f"of {bound['edge_classification']['failing_count']} "
        "failing decided traces first enter "
        "pc 0 from pc 46, pc 46 visited "
        f"{bound['edge_classification']['pc46_visit_total']} "
        "times with "
        f"{bound['edge_classification']['edge46_to_0_total']} "
        "edge occurrences, succeeding traces "
        "visiting pc 46 "
        f"{bound['edge_classification']['succeeding_pc46_visit_count']} "
        "times with "
        f"{bound['edge_classification']['succeeding_edge46_count']} "
        "edge occurrences, succeeding recount "
        f"{bound['edge_classification']['succeeding_minima']} "
        "by minimum ("
        f"{bound['edge_classification']['succeeding_below_entry_count']} "
        "below entry, "
        f"{bound['edge_classification']['succeeding_at_entry_count']} "
        "at entry) (Python-derived spans); "
        "edge values (pcs, edge ok, "
        f"first-zero-from-46 ok) {edge_rows}, "
        "edge values over the visited list "
        f"({bound['visited_edge46_to_0_ok']}, "
        f"{bound['visited_first_zero_from_46_ok']}) "
        "(kernel-decided).")
    failing_edge_rows = [
        (r['pcs'], r['failing_edge_ok'],
         r['witness'], r['first_edge'])
        for r in bound['failing_edge_values']]
    lines.append(
        f"- slice-guard failing-edge: "
        f"{bound['failing_edge_classification']['failing_edge_count']} "
        f"of {bound['failing_edge_classification']['total_cases']} "
        "decided traces with checker true "
        f"({bound['failing_edge_classification']['failing_count']} "
        "failing, "
        f"{bound['failing_edge_classification']['succeeding_failing_edge_count']} "
        "succeeding with checker true), "
        "boundary hypothesis holding for "
        f"{bound['failing_edge_classification']['boundary_hypothesis_count']} "
        "of "
        f"{bound['failing_edge_classification']['total_cases']}, "
        "witness index "
        f"{bound['failing_edge_classification']['failing_edge_witness_min']} "
        "to "
        f"{bound['failing_edge_classification']['failing_edge_witness_max']}, "
        "first edge at the witness in "
        f"{bound['failing_edge_classification']['first_edge_equals_witness_count']} "
        "of "
        f"{bound['failing_edge_classification']['failing_count']} "
        "failing traces (Python-derived "
        "spans); checker values (pcs, "
        "checker ok, witness, first edge) "
        f"{failing_edge_rows}, checker "
        "values over the visited list "
        f"({bound['visited_failing_edge_ok']}, "
        f"{bound['visited_failing_edge_witness']}, "
        f"{bound['visited_first_edge']}) "
        "(kernel-decided).")
    witness_unique_rows = [
        (r['pcs'],
         [(c['k'], c['candidate_ok'])
          for c in r['candidates']],
         r['witness'], r['checker_ok'],
         r['candidate_indices'])
        for r in bound['witness_unique_values']]
    ucls = bound['witness_unique_classification']
    lines.append(
        f"- slice-guard witness-unique: "
        f"{ucls['unique_witness_count']} "
        f"of {ucls['failing_count']} "
        "failing decided traces with exactly "
        "one witness candidate index, "
        f"{ucls['succeeding_no_witness_count']} "
        f"of {ucls['succeeding_count']} "
        "succeeding decided traces with no "
        "witness candidate, "
        f"{ucls['failing_multiple_edge_count']} "
        "failing traces taking the edge more "
        "than once with unique witness in "
        f"{ucls['multiple_edge_unique_witness_count']} "
        "of them, boundary hypothesis "
        "holding for "
        f"{ucls['boundary_hypothesis_count']} "
        "of "
        f"{ucls['total_cases']} "
        "(Python-derived spans); candidate "
        "values (pcs, [(k, candidate ok)], "
        "witness, checker ok, candidate "
        f"indices) {witness_unique_rows}, "
        "candidate over the visited list at "
        "index 0 "
        f"({bound['visited_witness_candidate_ok_0']}, "
        f"candidates {bound['visited_witness_candidates']}) "
        "(kernel-decided).")
    residual_rows = [
        (r['pcs'], r['residual_ok'],
         r['trichotomy_class'])
        for r in bound['residual_values']]
    rcls = bound['residual_classification']
    lines.append(
        f"- slice-guard witness-residual: "
        f"{rcls['trichotomy_counts']} "
        "trichotomy recount over the decided "
        "traces, residual "
        f"{rcls['residual_count']} of "
        f"{rcls['total_cases']}, boundary "
        "hypothesis holding for "
        f"{rcls['boundary_hypothesis_count']} "
        "of "
        f"{rcls['total_cases']} "
        "(Python-derived spans); residual "
        "values (pcs, residual ok, "
        f"trichotomy class) {residual_rows}, "
        "residual over the visited list "
        f"({bound['visited_residual_ok']}, "
        f"{bound['visited_trichotomy_class']}) "
        "(kernel-decided).")
    succeeding_rows = [
        (r['pcs'], r['halted'], r['checker_ok'],
         r['succeeding_ok'])
        for r in bound['succeeding_values']]
    scls = bound['succeeding_classification']
    lines.append(
        f"- slice-guard succeeding: "
        f"{scls['succeeding_count']} succeeding, "
        f"{scls['unique_witness_count']} "
        "unique-witness and "
        f"{scls['residual_count']} residual "
        "over "
        f"{scls['total_cases']} decided traces, "
        f"halt counts {scls['halt_counts']}, "
        f"halted {scls['halted_count']} of "
        f"{scls['total_cases']}, no edge "
        f"{scls['no_edge_count']}, succeeding "
        "checker true "
        f"{scls['succeeding_no_edge_halt_count']}, "
        "failing with checker true "
        f"{scls['failing_no_edge_halt_count']}, "
        "boundary hypothesis holding for "
        f"{scls['boundary_hypothesis_count']} "
        "of "
        f"{scls['total_cases']} "
        "(Python-derived spans); succeeding "
        "values (pcs, halted, checker ok, "
        f"succeeding ok) {succeeding_rows}, "
        "succeeding checker over the visited "
        "list halted "
        f"({bound['visited_succeeding_no_edge_halt_ok']}, "
        f"no edge {bound['visited_no_edge_ok']}) "
        "(kernel-decided).")
    classcode_rows = [
        (r['pcs'], r['halted'], r['class_code'],
         r['class_halt_code'])
        for r in bound['classcode_values']]
    ccls = bound['classcode_classification']
    lines.append(
        f"- slice-guard classcode: class code "
        f"counts {ccls['class_code_counts']}, "
        f"halt code counts "
        f"{ccls['class_halt_code_counts']} over "
        f"{ccls['total_cases']} decided traces, "
        f"halt counts {ccls['halt_counts']}, "
        f"halted {ccls['halted_count']} of "
        f"{ccls['total_cases']}, boundary "
        "hypothesis holding for "
        f"{ccls['boundary_hypothesis_count']} "
        "of "
        f"{ccls['total_cases']} "
        "(Python-derived spans); class code "
        "values (pcs, halted, class code, "
        f"halt code) {classcode_rows}, "
        "class code over the visited list "
        f"halted ({bound['visited_class_code']}, "
        f"{bound['visited_class_halt_code']}) "
        "(kernel-decided).")
    classdecide_rows = [
        (r['pcs'], r['pcs2'], r['halted'],
         r['halted2'], r['code_eq'],
         r['halt_code_eq'], r['same_class'])
        for r in bound['classdecide_values']]
    dcls = bound['classdecide_classification']
    lines.append(
        f"- slice-guard classdecide: class "
        f"code counts {dcls['class_code_counts']}, "
        f"halt code counts "
        f"{dcls['class_halt_code_counts']} over "
        f"{dcls['total_cases']} decided traces, "
        f"same-code ordered pairs "
        f"{dcls['same_code_pair_count']}, "
        f"diff-code {dcls['diff_code_pair_count']}, "
        f"same halt code "
        f"{dcls['same_halt_code_pair_count']}, "
        f"code equality matching same-class on "
        f"{dcls['code_eq_same_class_pair_count']} "
        f"ordered pairs, halt counts "
        f"{dcls['halt_counts']}, halted "
        f"{dcls['halted_count']} of "
        f"{dcls['total_cases']}, boundary "
        "hypothesis holding for "
        f"{dcls['boundary_hypothesis_count']} "
        "of "
        f"{dcls['total_cases']} "
        "(Python-derived spans); class code "
        "equality values (pcs, pcs2, halted, "
        "halted2, code eq, halt code eq, same "
        f"class) {classdecide_rows}, visited "
        "list code equality with residual / "
        "succeeding and halt code equality "
        "with residual halted "
        f"({bound['visited_code_eq_residual']}, "
        f"{bound['visited_code_eq_succeeding']}, "
        f"{bound['visited_halt_code_eq_residual']}) "
        "(kernel-decided).")
    classcheck_rows = [
        (r['pcs'], r['halted'],
         r['halt_code'], r['edge'],
         r['first_zero'], r['residual'])
        for r in bound['classcheck_values']]
    ccls = bound['classcheck_classification']
    lines.append(
        f"- slice-guard classcheck: class "
        f"code counts {ccls['class_code_counts']}, "
        f"halt code counts "
        f"{ccls['class_halt_code_counts']} over "
        f"{ccls['total_cases']} decided traces, "
        "semantic condition counts code0 "
        f"{ccls['code0_semantic_count']}, code1 "
        f"{ccls['code1_semantic_count']}, code2 "
        f"{ccls['code2_semantic_count']}, code3 "
        f"{ccls['code3_semantic_count']}, checker "
        "sound and complete on "
        f"{ccls['checker_sound_complete_count']} "
        f"of {ccls['total_cases']}, halt counts "
        f"{ccls['halt_counts']}, halted "
        f"{ccls['halted_count']} of "
        f"{ccls['total_cases']} "
        "(Python-derived spans); class-code "
        "checker values (pcs, halted, halt "
        "code, edge, first-zero, residual) "
        f"{classcheck_rows}, visited list halt "
        "code / edge / first-zero / residual "
        f"({bound['visited_halt_code_check']}, "
        f"{bound['visited_edge_check']}, "
        f"{bound['visited_first_zero_check']}, "
        f"{bound['visited_residual_check']}) "
        "(kernel-decided).")
    exec_rows = [
        (r['pcs'], r['outcome_class'],
         r['exec_code'])
        for r in bound['exec_values']]
    ecls = bound['exec_classification']
    lines.append(
        f"- slice-guard classexec: execution "
        f"code counts {ecls['exec_code_counts']}, "
        "outcome class counts "
        f"{ecls['outcome_class_counts']} over "
        f"{ecls['total_cases']} decided traces, "
        f"cross-tab {ecls['exec_cross_tab']}, "
        "checker against outcome sound and "
        "complete on "
        f"{ecls['exec_sound_complete_count']} "
        f"of {ecls['total_cases']}, execution "
        "code equals class code on "
        f"{ecls['exec_eq_class_code_count']}, "
        f"halt counts {ecls['halt_counts']}, "
        f"halted {ecls['halted_count']} of "
        f"{ecls['total_cases']} "
        "(Python-derived spans); outcome code "
        "values (pcs, outcome class, execution "
        f"code) {exec_rows}, visited list "
        "outcome code halted / fault / running "
        f"({bound['visited_exec_halted_code']}, "
        f"{bound['visited_exec_fault_code']}, "
        f"{bound['visited_exec_running_code']}) "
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
        "guard-classexec receipt.")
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
