# Memo slice guard condition: joint image exclusion in BridgeDistance, correspondence not holding over the decided executions


Program: `MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr` (Memo), pinned ELF sha256 `f520eaf096361abbb9639ea4dc3e5388a87b9330e121f476607b87c46ef67954`, pin match True.

Visited by the 254 kernel-decided executions (251 prior + 3 new, 1,956,067 steps): 3358 of 7024 instruction starts (47.8%), 3666 unvisited, unchanged from the 251-execution census (the three new executions visit no new site and move no census count). Visited is not reachable in general and unvisited does not mean unreachable.

Conditional jumps: 629 sites, both successors observed 165, taken only 43, fallthrough only 89, unvisited 332.

Model against class code over the 254 decided executions (Python-derived from the decided receipts, re-derived in tests):

- code 0 succeeding: 62 (49 model acceptance, 13 model rejection)
- code 1 unique-witness: 192 (121 model acceptance, 71 model rejection)
- cause cells: code 0 49 accept, 12 unsigned-only, 0 invalid-only, 1 both; code 1 121 accept, 44 unsigned-only, 27 invalid-only, 0 both
- code 2 residual: 0, code 3 still running: 0
- correspondence (code 0 exactly when the model accepts) holds on 120 and fails on 134, in both mismatch directions, so no unconditional code-0-iff-accepts claim over the decided set and no forall-input claim is made.
- mismatch directions: code 0 rejection 13, nonzero acceptance 121; cause parity: even 171, odd 83; joint image (0, 0) 170, (1, 1) 83, (2, 1) 1, excluded pairs (0, 1), (1, 0) and (2, 0) at 0 each; count fibers 170/83/1 with the count-1 fiber split 56 unsigned-only and 27 invalid-only; code fibers 170 code 0 and 84 code 1 spanning counts 1 and 2.

- signer-truncated-8650: 283 steps in 1 chunks, 234 distinct pcs, new sites [], halt fault, fault fault:unmapped-read:0x400002860+8, final pc 1034, model ok True, agree False.
- signer-truncated-8550: 283 steps in 1 chunks, 234 distinct pcs, new sites [], halt fault, fault fault:unmapped-read:0x400002860+8, final pc 1034, model ok True, agree False.
- signer-truncated-8450: 283 steps in 1 chunks, 234 distinct pcs, new sites [], halt fault, fault fault:unmapped-read:0x400002860+8, final pc 1034, model ok True, agree False.

- remainder: callx 37 sites, visited [5303, 5330, 5571, 5702, 6029, 6201, 6502, 6528, 6553, 6560], unvisited 27; abort visited [1832, 1834] of 67; opcode 0xaf sites [2985, 2992] unvisited.

## Proved

- memoCountCode_joint_image
- memoCountCode_image_exclusion
- memoCountCode_code_zero_excludes
- memoCountCode_count_pos_excludes
- memoCountCode_bounds_image
- memoCountCode_joint_examples
- serEntry_bridge_distance_trichotomy_joint_image

proved is the joint image exclusion in BridgeDistance (joint count/code pair exactly (0, 0), (1, 1) or (2, 1), the pairs (0, 1), (1, 0) and (2, 0) excluded; serEntry_bridge_distance_trichotomy_joint_image), on top of iterations 78 to 92; over the 254 decided executions the correspondence holds on 120 and fails on 134 in both mismatch directions, Python-derived, so no unconditional code-0-iff-accepts claim is made.

## Unchecked

- proved is the joint image exclusion in BridgeDistance (memoCountCode_joint_image, the joint count/code pair exactly (0, 0), (1, 1) or (2, 1), memoCountCode_image_exclusion, the pairs (0, 1), (1, 0) and (2, 0) excluded, memoCountCode_code_zero_excludes, memoCountCode_count_pos_excludes, memoCountCode_bounds_image, memoCountCode_joint_examples, serEntry_bridge_distance_trichotomy_joint_image; the exclusion does not show correspondence holds on any particular or unrun execution; memoValidUtf8 and memoAcceptsOk are transcribed from proof/Memo.lean with no import, equality by identical bodies and kernel values)
- the correspondence does not hold over the decided set: of the 254 decided executions 62 code 0 succeeding (49 model acceptance, 12 unsigned-only rejection, 0 invalid-only rejection, 1 both-cause rejection) and 192 code 1 unique-witness (121 model acceptance, 44 unsigned-only rejection, 27 invalid-only rejection, 0 both-cause rejection), 0 code 2 residual and 0 code 3 still running, even cause counts 171 and odd cause counts 83, joint image (0, 0) 170, (1, 1) 83 and (2, 1) 1 with the excluded pairs (0, 1), (1, 0) and (2, 0) at 0 each, count fibers 170 count 0, 83 count 1 (56 unsigned-only and 27 invalid-only) and 1 count 2, code fibers 170 code 0 and 84 code 1, so execution code 0 exactly when the model accepts holds on 120 and fails on 134, in both mismatch directions; the cause cell census is Python-derived from the decided receipts and re-derived in tests; no unconditional code-0-iff-accepts claim over the decided set and no forall-input claim is made
- which signer list and data list a serialized input presents, whether the correspondence holds on an unrun input, which class or outcome an unrun input falls in, and whether an unrun execution is terminal within a given fuel, are not claimed
- callx, syscall and memory behaviour outside the decided set is not modelled here; the callx register check is discharged only over the decided executions observed edges (10 of 37 callx sites visited, 27 unvisited, unvisited is not unreachable), opcode 0xaf at 2985 / 2992 and 65 of 67 abort sites stay unvisited by decided executions
- whole-program equivalence is not proved; agreement with Agave is not claimed; this is the model against the checker class, it does not prove the model matches the ELF, the interpreter or Agave on any input

Whole-program equivalence is not proved. Agreement with Agave is not claimed. This receipt is not an audit.
