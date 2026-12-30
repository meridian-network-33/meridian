# Receipt — ZK ElGamal Proof

Program `ZkE1Gama1Proof11111111111111111111111111111`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 487711268, second read at slot 487711305. Issued 2026-12-30T07:29:36Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `native` (owner `NativeLoader1111111111111111111111111111111`), executable: True; native/builtin program with no on-chain ELF and no upgrade authority — the implementation is selected by validator software and feature gates, which this receipt does not pin.
- Account data (nameplate only, not bytecode): `zk_elgamal_proof_program`, 24 bytes, ELF: False, sha256 `823847f35c17abb45e5a2ac63f3465cfb1a940ed4463d6c5cd511c430bd04aec`. The hash pins the nameplate, not the validator implementation.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `none`. Inventory keys: 0. Readiness grade: `partial` (grade is about authority-key migration exposure, not safety).
- Attestation `d3b8de5e6452f3f006b2c59caa0b305b9d41b63eced66ea64196768b42935527` binds program id, nameplate hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF: none on chain. No ELF sections, opcode census or interpreter run exist for this receipt; behavior is unchecked and a validator or feature-gate change can change it without this account moving.

## Canonical metadata pin

- idl: no canonical account at `E61EZ3CXMkfNznwiogP1wK5JkPKNnNWciaSUvaswsZoJ`; absence pinned, so one appearing stales this receipt.
- security: no canonical account at `HbEF6DsJYvvgFrSXXHDiAECNkabUybZgYbAgEkXD7ecW`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the nameplate and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `none`. no upgrade authority; this is a native/builtin program, so the implementation is selected by validator software and feature gates rather than by an on-chain ELF or an authority key.
- Verified-build leg `not-derivable`: native/builtin program: no on-chain ELF and no upgrade authority, so no verified-build record is derivable; the validator implementation and its source correspondence are not checked by this leg and absence of a record is not claimed.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- native/builtin program: account owner is the NativeLoader and the account data is a nameplate, not bytecode; there is no on-chain ELF to pin
- account-data tie: nameplate hash pinned on first read, matched on second read; this pins the nameplate only, not the validator implementation
- upgrade-authority inventory: no upgrade authority on chain for this native program
- attestation issued and checked fresh against the second read
- upgrade authority classified none: no upgrade authority; this is a native/builtin program, so the implementation is selected by validator software and feature gates rather than by an on-chain ELF or an authority key
- verified-build leg not-derivable: native/builtin program: no on-chain ELF and no upgrade authority, so no verified-build record is derivable; the validator implementation and its source correspondence are not checked by this leg and absence of a record is not claimed
- canonical idl metadata: no account at the derived address; absence pinned
- canonical security metadata: no account at the derived address; absence pinned

## Unchecked

- program behavior on any real instruction
- fund-moving authority keys inside program state
- account layouts (no source or IDL taken in)
- CPI targets and authority reach
- validator execution and runtime CU
- the native implementation itself: no ELF is on chain, so the nameplate hash does not pin validator code
- validator software version and feature-gate state selecting the native implementation; behavior can change without this account moving
- validator software version and feature-gate state selecting the native implementation
- whether the validator implementation corresponds to any recorded repo and commit (no rebuild is run and no ELF is on chain)
- verification records under any signer (none is derivable without an upgrade authority)
- canonical metadata contents (hashed, not parsed, decompressed, or followed to a URL/external account) and non-canonical third-party metadata

## Not run

- ELF census and interpreter run: native/builtin program with no on-chain ELF; the account data is a nameplate, not bytecode, so there is no .text to census or execute.
- layout intake (proof/layout.py): no source taken in; layout_hash is null, so this receipt binds the nameplate, metadata and authority pins only, not the native implementation.
- fund-moving key inventory (proof/keys.py): needs an IDL or source account layout; neither was taken in.
- CPI authority reach (proof/cpireach.py): lexical source scan; no source taken in.
- IDL intake (proof/idl.py): canonical IDL metadata account is pinned by hash (see metadata); its contents are not parsed and no invariants were drafted, approved or modeled for this program.
- validator execution: not run for this receipt; the local validator leg (proof/test_validator.py) deploys and executes the settlement program locally, it does not execute this mainnet program.

Proved: nothing. No invariants were drafted or modeled for this program, and the hash identifies bytes without connecting them to any source or model. This is not an audit.
