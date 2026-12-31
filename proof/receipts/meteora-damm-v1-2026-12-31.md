# Receipt — Meteora DAMM v1

Program `Eo7WjKq67rjJQSZxS6z3YkapzY3eMj6Xy8X5EQVn5UaB`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 488166841, second read at slot 488167030. Issued 2026-12-31T10:52:32Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 1270496 bytes, ELF: True, sha256 `14f791cb90dfe1d1328fe645a8f0c2edd38abb70d2570635eadf1f0d0fc80ac0`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `JADaUV8kvDpDbJr55wxXJHVaBS3VCj8thZZHjfeuCVLd`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `14fe25d08c77d5c0a40a5b60c015c02de47707f206c4e2f4cc4c88f227125606` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .rodata, .text, .shstrtab. .text is 1226792 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 145816 instructions in 153349 slots, 60 distinct opcodes, mix {'alu': 42167, 'call': 7702, 'exit': 706, 'jump': 18817, 'lddw': 7533, 'mem': 68891}, 7702 call sites to 7431 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 9 steps, halt `exit`, r0=0, modeled CU 8 (1 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: no canonical account at `fJuFLrG9ucYr9usUqeosQHa3Hk93DUH3o6hXj1wtHTA`; absence pinned, so one appearing stales this receipt.
- security: no canonical account at `5vKpjPZ8FNyYhH8pmMoj3txcMk7A12V8DqStLbj7yc9Z`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `off-curve PDA`. no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg.
- No verified-build record under the current upgrade authority at `3SiebhNtAfpKwecZ1Ju34XMFCzK9SLRj8NG9peDUYGzv`; absence pinned.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (9 steps, halt exit); empty-input path only
- upgrade authority classified off-curve PDA: no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg
- verified-build record: none under the current upgrade authority at 3SiebhNtAfpKwecZ1Ju34XMFCzK9SLRj8NG9peDUYGzv; absence pinned
- canonical idl metadata: no account at the derived address; absence pinned
- canonical security metadata: no account at the derived address; absence pinned

## Unchecked

- program behavior on any real instruction
- whether deployed bytes correspond to any source
- fund-moving authority keys inside program state
- account layouts (no source or IDL taken in)
- CPI targets and authority reach
- validator execution and runtime CU
- which program derives an off-curve authority, and any threshold, members or timelock behind it
- hardware custody or key sharing for an on-curve authority
- whether deployed bytes correspond to the recorded repo and commit (no rebuild is run)
- verification records under signers other than the current upgrade authority
- canonical metadata contents (hashed, not parsed, decompressed, or followed to a URL/external account) and non-canonical third-party metadata

## Not run

- layout intake (proof/layout.py): no source taken in; layout_hash is null, so this receipt binds bytes and authority only.
- fund-moving key inventory (proof/keys.py): needs an IDL or source account layout; neither was taken in.
- CPI authority reach (proof/cpireach.py): lexical source scan; no source taken in.
- IDL intake (proof/idl.py): canonical IDL metadata account is pinned by hash (see metadata); its contents are not parsed and no invariants were drafted, approved or modeled for this program.
- validator execution: not run for this receipt; the local validator leg (proof/test_validator.py) deploys and executes the settlement program locally, it does not execute this mainnet program.

Proved: nothing. No invariants were drafted or modeled for this program, and the hash identifies bytes without connecting them to any source or model. This is not an audit.
