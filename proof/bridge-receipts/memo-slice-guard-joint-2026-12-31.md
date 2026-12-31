# Memo slice guard condition: the three-way joint characterization in BridgeDistance, class code by model verdict by execution outcome, correspondence not holding over the decided executions


Program: `MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr` (Memo), pinned ELF sha256 `f520eaf096361abbb9639ea4dc3e5388a87b9330e121f476607b87c46ef67954`, pin match True.

Visited by the 215 kernel-decided executions (212 prior + 3 new, 1,762,558 steps): 3358 of 7024 instruction starts (47.8%), 3666 unvisited, unchanged from the 212-execution census (the three new executions visit no new site and move no census count). Visited is not reachable in general and unvisited does not mean unreachable.

Conditional jumps: 629 sites, both successors observed 165, taken only 43, fallthrough only 89, unvisited 332.

Model against class code over the 215 decided executions (Python-derived from the decided receipts, re-derived in tests):

- code 0 succeeding: 37 (25 model acceptance, 12 model rejection)
- code 1 unique-witness: 178 (112 model acceptance, 66 model rejection)
- code 2 residual: 0, code 3 still running: 0
- correspondence (code 0 exactly when the model accepts) holds on 91 and fails on 124, in both mismatch directions, so no unconditional code-0-iff-accepts claim over the decided set and no forall-input claim is made.

- two-accounts-truncated-20685: 545 steps in 1 chunks, 288 distinct pcs, new sites [], halt fault, fault fault:unmapped-read:0x4000050c8+8, final pc 882, model ok False, agree False.
- third-account-duplicate-marker-118: 4338 steps in 2 chunks, 1205 distinct pcs, new sites [], halt abort, fault abort, final pc 1832, model ok False, agree False.
- three-accounts-truncated-31022: 754 steps in 1 chunks, 288 distinct pcs, new sites [], halt fault, fault fault:unmapped-read:0x400007928+8, final pc 882, model ok False, agree False.

- remainder: callx 37 sites, visited [5303, 5330, 5571, 5702, 6029, 6201, 6502, 6528, 6553, 6560], unvisited 27; abort visited [1832, 1834] of 67; opcode 0xaf sites [2985, 2992] unvisited.

## Proved

- memoJoint_cells_exhaustive
- memoJoint_corresponds_cells
- memoJoint_fails_cells
- memoJoint_outcome_cells
- memoJoint_examples
- serEntry_bridge_distance_trichotomy_joint

proved is the three-way joint characterization in BridgeDistance (every execution in exactly one of the eight class-code by model-verdict cells, correspondence exactly the succeeding-accept, unique-witness-reject, residual-reject and running-reject cells, failure exactly the other four, each code cell tied to its execution outcome class; serEntry_bridge_distance_trichotomy_joint composing those with the iteration 79 remainder as the exactly stated remainder), on top of the correspondence in exact code terms; over the 215 decided executions the correspondence holds on 91 and fails on 124 in both mismatch directions, Python-derived, so no unconditional code-0-iff-accepts claim is made.

## Unchecked

- proved is the three-way joint characterization in BridgeDistance (memoJoint_cells_exhaustive: every execution in exactly one of the eight cells, class code 0 to 3 by model acceptance or rejection; memoJoint_corresponds_cells: correspondence exactly the succeeding-accept, unique-witness-reject, residual-reject and running-reject cells; memoJoint_fails_cells: failure exactly the other four cells; memoJoint_outcome_cells: each code cell tied to its execution outcome class; memoJoint_examples; serEntry_bridge_distance_trichotomy_joint: the iteration 79 remainder plus the joint characterization; on top of the correspondence in exact code terms and the model code readings of iterations 78 and 79; memoValidUtf8 and memoAcceptsOk are transcribed from validUtf8 and memoAccepts in proof/Memo.lean, the files compiling separately with no import, so the transcription equality is by identical definition bodies and kernel-decided values, not a proved import lemma)
- the correspondence does not hold over the decided set: of the 215 decided executions 37 code 0 succeeding (25 model acceptance, 12 model rejection) and 178 code 1 unique-witness (112 model acceptance, 66 model rejection), 0 code 2 residual and 0 code 3 still running, so execution code 0 exactly when the model accepts holds on 91 and fails on 124, in both mismatch directions; the joint cell census is Python-derived from the decided receipts and re-derived in tests; no unconditional code-0-iff-accepts claim over the decided set and no forall-input claim is made
- which signer list and data list a serialized input presents, whether the correspondence holds on an unrun input, which class or outcome an unrun input falls in, and whether an unrun execution is terminal within a given fuel, are not claimed
- callx, syscall and memory behaviour outside the decided set is not modelled here; the callx register check is discharged only over the decided executions observed edges (10 of 37 callx sites visited, 27 unvisited, unvisited is not unreachable), opcode 0xaf at 2985 / 2992 and 65 of 67 abort sites stay unvisited by decided executions
- whole-program equivalence is not proved; agreement with Agave is not claimed; this is the model against the checker class, it does not prove the model matches the ELF, the interpreter or Agave on any input

Whole-program equivalence is not proved. Agreement with Agave is not claimed. This receipt is not an audit.
