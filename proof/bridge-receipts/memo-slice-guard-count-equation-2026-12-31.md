# Memo slice guard condition: cause-count equation in BridgeDistance, correspondence not holding over the decided executions


Program: `MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr` (Memo), pinned ELF sha256 `f520eaf096361abbb9639ea4dc3e5388a87b9330e121f476607b87c46ef67954`, pin match True.

Visited by the 242 kernel-decided executions (239 prior + 3 new, 1,952,671 steps): 3358 of 7024 instruction starts (47.8%), 3666 unvisited, unchanged from the 239-execution census (the three new executions visit no new site and move no census count). Visited is not reachable in general and unvisited does not mean unreachable.

Conditional jumps: 629 sites, both successors observed 165, taken only 43, fallthrough only 89, unvisited 332.

Model against class code over the 242 decided executions (Python-derived from the decided receipts, re-derived in tests):

- code 0 succeeding: 50 (37 model acceptance, 13 model rejection)
- code 1 unique-witness: 192 (121 model acceptance, 71 model rejection)
- cause cells: code 0 37 accept, 12 unsigned-only, 0 invalid-only, 1 both; code 1 121 accept, 44 unsigned-only, 27 invalid-only, 0 both
- code 2 residual: 0, code 3 still running: 0
- correspondence (code 0 exactly when the model accepts) holds on 108 and fails on 134, in both mismatch directions, so no unconditional code-0-iff-accepts claim over the decided set and no forall-input claim is made.
- cause parity: even 159, odd 83; the model code is the count capped at one, so count 2 codes the same as count 1.

- signer-truncated-10357: 15124 steps in 7 chunks, 2256 distinct pcs, new sites [], halt exit, fault None, final pc 322, model ok True, agree True.
- signer-truncated-10356: 15124 steps in 7 chunks, 2256 distinct pcs, new sites [], halt exit, fault None, final pc 322, model ok True, agree True.
- signer-truncated-9500: 283 steps in 1 chunks, 234 distinct pcs, new sites [], halt fault, fault fault:unmapped-read:0x400002860+8, final pc 1034, model ok True, agree False.

- remainder: callx 37 sites, visited [5303, 5330, 5571, 5702, 6029, 6201, 6502, 6528, 6553, 6560], unvisited 27; abort visited [1832, 1834] of 67; opcode 0xaf sites [2985, 2992] unvisited.

## Proved

- memoCauseCount_eq_add_indicators
- memoCauseCount_add_satisfied_eq_two
- memoCauseCount_eq_two_sub_satisfied
- memoModelCode_eq_min_count
- memoCountEquation_corresponds
- memoCountEquation_examples
- serEntry_bridge_distance_trichotomy_count_equation

proved is the cause-count equation in BridgeDistance (count exactly unsigned plus invalid indicators, failed plus satisfied causes exactly two, count two minus satisfied, model code exactly the count capped at one, correspondence exactly code 0 with capped count 0 or a nonzero code with capped count 1; serEntry_bridge_distance_trichotomy_count_equation), on top of iterations 78 to 88; over the 242 decided executions the correspondence holds on 108 and fails on 134 in both mismatch directions, Python-derived, so no unconditional code-0-iff-accepts claim is made.

## Unchecked

- proved is the cause-count equation in BridgeDistance (memoCauseCount_eq_add_indicators, memoCauseCount_add_satisfied_eq_two, memoCauseCount_eq_two_sub_satisfied, memoModelCode_eq_min_count, the model code exactly the count capped at one, memoCountEquation_corresponds and memoCountEquation_examples, serEntry_bridge_distance_trichotomy_count_equation; classifying the equation does not show correspondence holds on any particular or unrun execution; memoValidUtf8 and memoAcceptsOk are transcribed from proof/Memo.lean with no import, equality by identical bodies and kernel values)
- the correspondence does not hold over the decided set: of the 242 decided executions 50 code 0 succeeding (37 model acceptance, 12 unsigned-only rejection, 0 invalid-only rejection, 1 both-cause rejection) and 190 code 1 unique-witness (121 model acceptance, 44 unsigned-only rejection, 27 invalid-only rejection, 0 both-cause rejection), 0 code 2 residual and 0 code 3 still running, even cause counts 159 and odd cause counts 83, so execution code 0 exactly when the model accepts holds on 108 and fails on 134, in both mismatch directions; the cause cell census is Python-derived from the decided receipts and re-derived in tests; no unconditional code-0-iff-accepts claim over the decided set and no forall-input claim is made
- which signer list and data list a serialized input presents, whether the correspondence holds on an unrun input, which class or outcome an unrun input falls in, and whether an unrun execution is terminal within a given fuel, are not claimed
- callx, syscall and memory behaviour outside the decided set is not modelled here; the callx register check is discharged only over the decided executions observed edges (10 of 37 callx sites visited, 27 unvisited, unvisited is not unreachable), opcode 0xaf at 2985 / 2992 and 65 of 67 abort sites stay unvisited by decided executions
- whole-program equivalence is not proved; agreement with Agave is not claimed; this is the model against the checker class, it does not prove the model matches the ELF, the interpreter or Agave on any input

Whole-program equivalence is not proved. Agreement with Agave is not claimed. This receipt is not an audit.
