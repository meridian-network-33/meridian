# Memo slice guard condition: the Memo model verdict against the checker class code in BridgeDistance, model code 0 exactly acceptance and 1 exactly rejection, the correspondence characterized and not holding over the decided executions


Program: `MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr` (Memo), pinned ELF sha256 `f520eaf096361abbb9639ea4dc3e5388a87b9330e121f476607b87c46ef67954`, pin match True.

Visited by the 209 kernel-decided executions (206 prior + 3 new, 1,751,755 steps): 3358 of 7024 instruction starts (47.8%), 3666 unvisited, unchanged from the 206-execution census (the three new executions visit no new site and move no census count). Visited is not reachable in general and unvisited does not mean unreachable.

Conditional jumps: 629 sites, both successors observed 165, taken only 43, fallthrough only 89, unvisited 332.

Model against class code over the 209 decided executions (Python-derived from the decided receipts, re-derived in tests):

- code 0 succeeding: 33 (24 model acceptance, 9 model rejection)
- code 1 unique-witness: 176 (112 model acceptance, 64 model rejection)
- code 2 residual: 0, code 3 still running: 0
- correspondence (code 0 exactly when the model accepts) holds on 88 and fails on 121, in both mismatch directions, so no unconditional code-0-iff-accepts claim over the decided set and no forall-input claim is made.

- signer-truncated-9100: 283 steps in 1 chunks, 234 distinct pcs, new sites [], halt fault, fault fault:unmapped-read:0x400002860+8, final pc 1034, model ok True, agree False.
- second-account-duplicate-marker-117: 4129 steps in 2 chunks, 1204 distinct pcs, new sites [], halt abort, fault abort, final pc 1832, model ok False, agree False.
- signer-truncated-10361: 15124 steps in 7 chunks, 2256 distinct pcs, new sites [], halt exit, fault None, final pc 322, model ok True, agree True.

- remainder: callx 37 sites, visited [5303, 5330, 5571, 5702, 6029, 6201, 6502, 6528, 6553, 6560], unvisited 27; abort visited [1832, 1834] of 67; opcode 0xaf sites [2985, 2992] unvisited.

## Proved

- memoAcceptsOk_iff
- memoModelCode_eq_zero_iff
- memoModelCode_eq_one_iff
- memoModelCode_sound_complete
- memoModelCode_unsigned
- memoModelCode_invalid_data
- memoModelCode_examples
- memoExecCorresponds_iff
- memoExecCorresponds_not_iff
- memoExecCorresponds_iff_modelCode
- serEntry_bridge_distance_trichotomy_model

proved is the Lean Memo model verdict against the checker class code in BridgeDistance (memoModelCode 0 exactly model acceptance, 1 exactly rejection; the correspondence predicate characterized on its matching and mismatch cells, not asserted; serEntry_bridge_distance_trichotomy_model composing it with the iteration 77 execution characterization as the exactly stated remainder), on top of the iteration 77 checker verdict against the execution outcome; over the 209 decided executions the correspondence holds on 88 and fails on 121 in both mismatch directions, Python-derived, so no unconditional code-0-iff-accepts claim is made.

## Unchecked

- proved is the Lean Memo model verdict against the checker class code in BridgeDistance (memoModelCode_eq_zero_iff: model code 0 exactly model acceptance; memoModelCode_eq_one_iff: model code 1 exactly model rejection; memoModelCode_sound_complete and memoModelCode_examples; memoModelCode_unsigned and memoModelCode_invalid_data: unsigned accounts and invalid UTF-8 code 1; memoExecCorresponds_iff: execution code 0 exactly when the model accepts holds exactly on code 0 with acceptance or a nonzero code with rejection; memoExecCorresponds_not_iff: it fails exactly on code 0 with rejection or a nonzero code with acceptance; serEntry_bridge_distance_trichotomy_model: BridgeDistance at entry 282 with the iteration 77 execution characterization, the model code readings and the correspondence characterization as the exactly stated remainder; memoValidUtf8 and memoAcceptsOk are transcribed from validUtf8 and memoAccepts in proof/Memo.lean, the files compiling separately with no import, so the transcription equality is by identical definition bodies and kernel-decided values, not a proved import lemma)
- the correspondence does not hold over the decided set: of the 209 decided executions 33 code 0 succeeding (24 model acceptance, 9 model rejection) and 176 code 1 unique-witness (112 model acceptance, 64 model rejection), 0 code 2 residual and 0 code 3 still running, so execution code 0 exactly when the model accepts holds on 88 and fails on 121, in both mismatch directions, Python-derived from the decided receipts and re-derived in tests; no unconditional code-0-iff-accepts claim over the decided set and no forall-input claim is made
- which signer list and data list a serialized input presents, whether the correspondence holds on an unrun input, which class or outcome an unrun input falls in, and whether an unrun execution is terminal within a given fuel, are not claimed
- callx, syscall and memory behaviour outside the decided set is not modelled here; the callx register check is discharged only over the decided executions observed edges (10 of 37 callx sites visited, 27 unvisited, unvisited is not unreachable), opcode 0xaf at 2985 / 2992 and 65 of 67 abort sites stay unvisited by decided executions
- whole-program equivalence is not proved; agreement with Agave is not claimed; this is the model against the checker class, it does not prove the model matches the ELF, the interpreter or Agave on any input

Whole-program equivalence is not proved. Agreement with Agave is not claimed. This receipt is not an audit.
