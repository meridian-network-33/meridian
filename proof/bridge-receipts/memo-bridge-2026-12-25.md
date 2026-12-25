# Memo bridge receipt — Lean model vs deployed ELF

Program `MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr`, ELF sha256 `f520eaf096361abbb9639ea4dc3e5388a87b9330e121f476607b87c46ef67954` (74800 bytes), pin verdict `match`, slot 485850822, upgrade authority None. Receipt id `bbea5506c19522a9325efca71eb1fdfc4a0eb2028e20b04737174350a2857410`.

Model: accept iff every account is a signer and the instruction data is strict UTF-8; zero accounts accepted; no state written. Lean model `proof/Memo.lean`, Python mirror `proof/memo_bridge.py`.

## Proved (model only)

- memo_accepts_iff: acceptance iff every account is a signer and the data is well-formed UTF-8 (model)
- memo_unsigned_rejected: any unsigned account rejects (model)
- memo_no_accounts: zero accounts reduces to the UTF-8 check (model)
- ascii_valid / ascii_memo_accepted: pure ASCII always well-formed, always accepted with signer accounts (model)
- invalid_lead_rejected: continuation/overlong/0xF5+ lead byte rejects the whole input (model)
- memo_step_identity: the model writes no account state
- strictness witnesses by kernel decide: overlong, surrogate, above-U+10FFFF and truncated sequences reject; boundary code points accept (model)
- memo_accepts_append / memo_accepts_reverse / memo_accepts_duplicate: account grouping, order and duplication cannot change the verdict (model)
- valid_utf8_cons_ascii / valid_utf8_ascii_prefix: an ASCII prefix is transparent to the UTF-8 verdict (model)
- lone_lead_rejected: a lone multi-byte lead byte always rejects (model)

Lean theorems about the model only, kernel-checked in this run. Nothing here proves the ELF implements the model..

## Exercised (differential, not proof)

- model mirror vs deployed Memo ELF in LiteSVM on 256 generated inputs (seed 20261224): 256 agree, 0 diverge, 0 inconclusive
- curated boundary inputs in LiteSVM: 23/23 agree (overlong, surrogate, above-max, truncated, boundary code points)
- unsigned-account rejection and zero-account acceptance legs in LiteSVM
- signer-set matrix in LiteSVM: 14/14 agree (zero, one, duplicate and two signers; unsigned first, second and extra; valid and invalid memo each)
- ELF pinned by sha256 f520eaf096361abbb9639ea4dc3e5388a87b9330e121f476607b87c46ef67954 (pin verdict: match)

Generated-input verdict: `agree-on-exercised`, results {'agree': 256, 'diverge': 0, 'inconclusive': 0, 'model-error': 0}. Curated rows and full coverage are in the JSON receipt beside this file.

## Unchecked / remaining obligations

- formal sBPF semantics: no instruction-level semantics of the ELF exists in this repo, so model-to-ELF equivalence is differential only, never proved
- the deployed program's UTF-8 check is assumed to be the strict table in Memo.lean; agreement is exercised on generated/curated inputs and against Python's decoder, not proved for all byte strings against the ELF
- signer checking order and the exact Signed-by log lines are observed, not modelled or compared byte for byte
- validator execution: LiteSVM is a local VM, not consensus (lock-in step 1, parallel work)
- compute-unit cost, log truncation/escaping for control characters, and instruction data near transaction size limits are unchecked

This is not an audit. LiteSVM is not a validator.
