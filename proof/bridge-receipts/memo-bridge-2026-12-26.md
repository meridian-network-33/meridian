# Memo bridge receipt — Lean model vs deployed ELF

Program `MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr`, ELF sha256 `f520eaf096361abbb9639ea4dc3e5388a87b9330e121f476607b87c46ef67954` (74800 bytes), pin verdict `match`, slot 486181390, upgrade authority None. Receipt id `abe328b3d2e8889ccbbbeaf4c8b58f0ef69f582f2eaa9dedfb02bbaf53a46529`.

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
- memo_invalid_data_rejected: invalid UTF-8 rejects whatever the account list is (model)
- e0_second_byte_rejected / ed_second_byte_rejected / f0_second_byte_rejected / f4_second_byte_rejected: the restricted second-byte ranges reject as general rules, not only as witnesses (model)

Lean theorems about the model only, kernel-checked in this run. Nothing here proves the ELF implements the model..

## Exercised (differential, not proof)

- model mirror vs deployed Memo ELF in LiteSVM on 256 generated inputs (seed 20261224): 256 agree, 0 diverge, 0 inconclusive
- curated boundary inputs in LiteSVM: 23/23 agree (overlong, surrogate, above-max, truncated, boundary code points)
- unsigned-account rejection and zero-account acceptance legs in LiteSVM
- signer-set matrix in LiteSVM: 14/14 agree (zero, one, duplicate and two signers; unsigned first, second and extra; valid and invalid memo each)
- three-way model vs local sBPF interpreter vs LiteSVM, ok and error kind: 101/101 agree (curated 23, signer matrix 14, generated subset 64 of the differential inputs, seed 20261224); interpreter logs matched LiteSVM Program-log lines byte for byte on 101/101 rows
- interpreter coverage over the three-way rows: 2977/7024 instructions visited (42.38%), 109/666 branch sites both outcomes, syscalls hit {'sol_log_': 198} (interpreter union, not a LiteSVM PC trace)
- mutant sensitivity: 3/3 killed (entrypoint always-accept and always-reject mutants of the ELF vs the model, and a surrogate-accepting mutated model vs the ELF in the interpreter; entrypoint mutants, not signer-branch mutants)
- ELF pinned by sha256 f520eaf096361abbb9639ea4dc3e5388a87b9330e121f476607b87c46ef67954 (pin verdict: match)

Generated-input verdict: `agree-on-exercised`, results {'agree': 256, 'diverge': 0, 'inconclusive': 0, 'model-error': 0}. Curated rows and full coverage are in the JSON receipt beside this file.

Three-way (model / interpreter / LiteSVM, ok and error kind): 101/101 agree; interpreter coverage 2977/7024 instructions, 109/666 branch sites both outcomes; mutants killed 3/3 (entrypoint mutants plus mutated model). Equivalence for all inputs is not proved.

## Unchecked / remaining obligations

- formal sBPF semantics: the local interpreter (proof/sbpf.py run_program) executes the pinned ELF with v0 relocations, region memory and internal calls, and is differentially pinned to LiteSVM on the three-way inputs, but it is Python, not a proved semantics; model-to-ELF equivalence for all inputs is not proved
- the deployed program's UTF-8 check is assumed to be the strict table in Memo.lean; agreement is exercised on generated/curated inputs and against Python's decoder, not proved for all byte strings against the ELF
- error kind (MissingRequiredSignature before InvalidInstructionData) is exercised on the three-way, curated and signer-matrix rows, not stated in the Lean model yet
- log lines are compared byte for byte only where the three-way receipt counts them; log truncation/escaping beyond those rows is unchecked
- validator execution: LiteSVM is a local VM, not consensus; the interpreter is not LiteSVM (no CPI, no CU metering, stack gaps not faulted, unknown syscalls fault by name)
- compute-unit and heap resource limits: somewhere in signer-count x memo-length space the ELF can fail where the model accepts; that boundary is unchecked
- mutants are entrypoint mutants (always-accept / always-reject patched at the entrypoint) plus a mutated model, not signer-branch or UTF-8-branch mutants of the ELF; they prove harness sensitivity, nothing about the deployed bytes

This is not an audit. LiteSVM is not a validator.
