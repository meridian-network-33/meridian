# Memo slice guard condition: Hamming metric in BridgeDistance, correspondence not holding over the decided executions


Program: `MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr` (Memo), pinned ELF sha256 `f520eaf096361abbb9639ea4dc3e5388a87b9330e121f476607b87c46ef67954`, pin match True.

Visited by the 278 kernel-decided executions (275 prior + 3 new, 1,962,859 steps): 3358 of 7024 instruction starts (47.8%), 3666 unvisited, unchanged from the 275-execution census (the three new executions visit no new site and move no census count). Visited is not reachable in general and unvisited does not mean unreachable.

Conditional jumps: 629 sites, both successors observed 165, taken only 43, fallthrough only 89, unvisited 332.

Model against class code over the 278 decided executions (Python-derived from the decided receipts, re-derived in tests):

- code 0 succeeding: 86 (73 model acceptance, 13 model rejection)
- code 1 unique-witness: 192 (121 model acceptance, 71 model rejection)
- cause cells: code 0 73 accept, 12 unsigned-only, 0 invalid-only, 1 both; code 1 121 accept, 44 unsigned-only, 27 invalid-only, 0 both
- code 2 residual: 0, code 3 still running: 0
- correspondence (code 0 exactly when the model accepts) holds on 144 and fails on 134, in both mismatch directions, so no unconditional code-0-iff-accepts claim over the decided set and no forall-input claim is made.
- mismatch directions: code 0 rejection 13, nonzero acceptance 121; cause parity: even 195, odd 83; Hamming counts distance0-from-accept 194, distance1-from-accept 83, distance2-from-accept 1, self-distance-zero 278, complement-distance-two 278, triangle-via-both 278; cells accept 194, unsigned-only 56, invalid-only 27, both 1.

- signer-truncated-6250: 283 steps in 1 chunks, 234 distinct pcs, new sites [], halt fault, fault fault:unmapped-read:0x400002860+8, final pc 1034, model ok True, agree False.
- signer-truncated-6150: 283 steps in 1 chunks, 234 distinct pcs, new sites [], halt fault, fault fault:unmapped-read:0x400002860+8, final pc 1034, model ok True, agree False.
- signer-truncated-6050: 283 steps in 1 chunks, 234 distinct pcs, new sites [], halt fault, fault fault:unmapped-read:0x400002860+8, final pc 1034, model ok True, agree False.

- remainder: callx 37 sites, visited [5303, 5330, 5571, 5702, 6029, 6201, 6502, 6528, 6553, 6560], unvisited 27; abort visited [1832, 1834] of 67; opcode 0xaf sites [2985, 2992] unvisited.

## Proved

- memoCauseHamming_metric
- memoCauseHamming_complement
- memoCauseHamming_count_bound
- memoHammingMetric_examples
- serEntry_bridge_distance_trichotomy_hamming_metric

proved is the Hamming metric in BridgeDistance (a cell is distance 0 from itself, distance is symmetric, the triangle inequality holds, flipping both causes gives distance two, and count and code move by at most the distance; serEntry_bridge_distance_trichotomy_hamming_metric), on top of iterations 78 to 100; over the 278 decided executions the correspondence holds on 144 and fails on 134 in both mismatch directions, Python-derived, so no unconditional code-0-iff-accepts claim is made.

## Unchecked

- proved is the Hamming metric in BridgeDistance (memoCauseHamming_metric, memoCauseHamming_complement, memoCauseHamming_count_bound, memoHammingMetric_examples, serEntry_bridge_distance_trichotomy_hamming_metric; the Hamming metric does not show correspondence holds on any particular or unrun execution; memoValidUtf8 and memoAcceptsOk are transcribed from proof/Memo.lean with no import, equality by identical bodies and kernel values)
- the correspondence does not hold over the decided set: of the 278 decided executions 86 code 0 succeeding (73 model acceptance, 12 unsigned-only rejection, 0 invalid-only rejection, 1 both-cause rejection) and 192 code 1 unique-witness (121 model acceptance, 44 unsigned-only rejection, 27 invalid-only rejection, 0 both-cause rejection), 0 code 2 residual and 0 code 3 still running, even cause counts 195 and odd counts 83, joint rows accept 194, unsigned-only 56, invalid-only 27 and both 1, joint image (0, 0) 194, (1, 1) 83 and (2, 1) 1, so execution code 0 exactly when the model accepts holds on 144 and fails on 134, in both mismatch directions; the cause cell census is Python-derived from the decided receipts and re-derived in tests; no unconditional code-0-iff-accepts claim over the decided set and no forall-input claim is made
- which signer list and data list a serialized input presents, whether the correspondence holds on an unrun input, which class or outcome an unrun input falls in, and whether an unrun execution is terminal within a given fuel, are not claimed
- callx, syscall and memory behaviour outside the decided set is not modelled here; the callx register check is discharged only over the decided executions observed edges (10 of 37 callx sites visited, 27 unvisited, unvisited is not unreachable), opcode 0xaf at 2985 / 2992 and 65 of 67 abort sites stay unvisited by decided executions
- whole-program equivalence is not proved; agreement with Agave is not claimed; this is the model against the checker class, it does not prove the model matches the ELF, the interpreter or Agave on any input

Whole-program equivalence is not proved. Agreement with Agave is not claimed. This receipt is not an audit.
