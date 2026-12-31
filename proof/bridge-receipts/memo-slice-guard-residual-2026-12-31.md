# Memo slice guard condition: the residual cell closed in BridgeDistance, code 2 and code 3 classified by cause, correspondence not holding over the decided executions


Program: `MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr` (Memo), pinned ELF sha256 `f520eaf096361abbb9639ea4dc3e5388a87b9330e121f476607b87c46ef67954`, pin match True.

Visited by the 221 kernel-decided executions (218 prior + 3 new, 1,813,159 steps): 3358 of 7024 instruction starts (47.8%), 3666 unvisited, unchanged from the 218-execution census (the three new executions visit no new site and move no census count). Visited is not reachable in general and unvisited does not mean unreachable.

Conditional jumps: 629 sites, both successors observed 165, taken only 43, fallthrough only 89, unvisited 332.

Model against class code over the 221 decided executions (Python-derived from the decided receipts, re-derived in tests):

- code 0 succeeding: 38 (25 model acceptance, 13 model rejection)
- code 1 unique-witness: 183 (112 model acceptance, 71 model rejection)
- cause cells: code 0 25 accept, 12 unsigned-only, 0 invalid-only, 1 both; code 1 112 accept, 44 unsigned-only, 27 invalid-only, 0 both
- code 2 residual: 0, code 3 still running: 0
- correspondence (code 0 exactly when the model accepts) holds on 96 and fails on 125, in both mismatch directions, so no unconditional code-0-iff-accepts claim over the decided set and no forall-input claim is made.

- two-accounts-truncated-20689: 13596 steps in 6 chunks, 1768 distinct pcs, new sites [], halt exit, fault None, final pc 322, model ok False, agree True.
- third-account-duplicate-marker-121: 4338 steps in 2 chunks, 1205 distinct pcs, new sites [], halt abort, fault abort, final pc 1832, model ok False, agree False.
- three-accounts-truncated-31026: 13892 steps in 6 chunks, 1768 distinct pcs, new sites [], halt exit, fault None, final pc 322, model ok False, agree True.

- remainder: callx 37 sites, visited [5303, 5330, 5571, 5702, 6029, 6201, 6502, 6528, 6553, 6560], unvisited 27; abort visited [1832, 1834] of 67; opcode 0xaf sites [2985, 2992] unvisited.

## Proved

- memoResidual_code_lt_four
- memoResidual_code_two_corresponds
- memoResidual_code_three_corresponds
- memoResidual_cells_exhaustive
- memoResidual_correspondence_by_code
- memoResidual_examples
- serEntry_bridge_distance_trichotomy_residual

proved is the residual cell closed in BridgeDistance (the execution code is one of 0, 1, 2, or 3; at code 2 or 3 correspondence holds exactly when the model rejects by either cause; the sixteen code-by-cause cells are exhaustive; correspondence exactly code 0 with all signers and valid data, or code 1, 2, or 3 with an unsigned account or invalid data; serEntry_bridge_distance_trichotomy_residual composing those with the iteration 81 remainder as the exactly stated remainder; closing the residual cell classifies it, it does not show any execution falls in it), on top of the cause split; over the 221 decided executions the correspondence holds on 96 and fails on 125 in both mismatch directions, Python-derived, so no unconditional code-0-iff-accepts claim is made.

## Unchecked

- proved is the residual cell closed in BridgeDistance (memoResidual_code_lt_four: the execution code is one of 0, 1, 2, or 3; memoResidual_code_two_corresponds and memoResidual_code_three_corresponds: at code 2 or 3 correspondence holds exactly when the model rejects by either cause and fails exactly on all signers and valid data; memoResidual_cells_exhaustive: the sixteen code-by-cause cells are exhaustive; memoResidual_correspondence_by_code: correspondence exactly code 0 with all signers and valid data, or code 1, 2, or 3 with an unsigned account or invalid data; memoResidual_examples; serEntry_bridge_distance_trichotomy_residual: the iteration 81 remainder plus the residual closure; on top of the cause split, the joint cells, the correspondence in exact code terms and the model code readings of iterations 78 to 81; closing the residual cell classifies it, it does not show any decided or unrun execution falls in it or that it is empty in general; memoValidUtf8 and memoAcceptsOk are transcribed from validUtf8 and memoAccepts in proof/Memo.lean, the files compiling separately with no import, so the transcription equality is by identical definition bodies and kernel-decided values, not a proved import lemma)
- the correspondence does not hold over the decided set: of the 221 decided executions 38 code 0 succeeding (25 model acceptance, 12 unsigned-only rejection, 0 invalid-only rejection, 1 both-cause rejection) and 183 code 1 unique-witness (112 model acceptance, 44 unsigned-only rejection, 27 invalid-only rejection, 0 both-cause rejection), 0 code 2 residual and 0 code 3 still running, so execution code 0 exactly when the model accepts holds on 96 and fails on 125, in both mismatch directions; the cause cell census is Python-derived from the decided receipts and re-derived in tests; no unconditional code-0-iff-accepts claim over the decided set and no forall-input claim is made
- which signer list and data list a serialized input presents, whether the correspondence holds on an unrun input, which class or outcome an unrun input falls in, and whether an unrun execution is terminal within a given fuel, are not claimed
- callx, syscall and memory behaviour outside the decided set is not modelled here; the callx register check is discharged only over the decided executions observed edges (10 of 37 callx sites visited, 27 unvisited, unvisited is not unreachable), opcode 0xaf at 2985 / 2992 and 65 of 67 abort sites stay unvisited by decided executions
- whole-program equivalence is not proved; agreement with Agave is not claimed; this is the model against the checker class, it does not prove the model matches the ELF, the interpreter or Agave on any input

Whole-program equivalence is not proved. Agreement with Agave is not claimed. This receipt is not an audit.
