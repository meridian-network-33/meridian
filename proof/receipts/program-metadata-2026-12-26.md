# Receipt — Program Metadata

Program `ProgM6JCCvbYkfKqJYHePx4xxSUSqJp7rh8Lyv7nk7S`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 486182383, second read at slot 486182429. Issued 2026-12-26T11:35:56Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 47800 bytes, ELF: True, sha256 `3d0c0f7504c01b1f6996d30a5c3dc2cccb8b65dedba80d6fceb60a7cada093e0`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `7M7wSLFM65js7NamVhXnBBb8ooop1MHuracJbQNHuXWT`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `5beb349867de95c3364bca0cfff19bb62bf8f699bf78ce4b26148704d038938d` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .text, .rodata, .data.rel.ro, .dynamic, .dynsym, .dynstr, .rel.dyn, .shstrtab. .text is 37672 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 4479 instructions in 4709 slots, 47 distinct opcodes, mix {'alu': 1203, 'call': 89, 'exit': 25, 'jump': 1053, 'lddw': 230, 'mem': 1879}, 89 call sites to 75 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 8459 steps, halt `exit`, r0=0, modeled CU 7947 (512 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: `9zzVPVwZojagC4mBCMrTi17Zu9KvXKoTvqnBL1vxYDyM` data sha256 `56db6b843204cc923a15e6cde1113056bf599d3cb2e888b8e91525ed4002c2b5` (2474 bytes, utf8/zlib/none, direct), metadata authority `none` — differs from the upgrade authority, mutable. Contents hashed, not parsed.
- security: no canonical account at `DvywNFapF2dQJTLLU1WdPb4F1pUjaB5JtR936rsmEN9Z`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `off-curve PDA`. no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg.
- Verified-build record `HJ9uRJJxrN1GHLiHsnvfYVW3N5coGnCL93ieN8UGivB5` data sha256 `2c049b17c6d459b76707319cdfe0f9048a69ffe9d865a102bb3637f2100a4fcd`: repo `https://github.com/solana-program/program-metadata`, commit `a41788e3ede0a388eb71c5122700cc63f19045cb`, args `['--library-name', 'spl_program_metadata']`, recorded deploy slot 370557174 vs deployed slot 431987340 (`recorded-before-deployment`). the verification record predates the current deployment; as recorded it does not cover these bytes.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (8459 steps, halt exit); empty-input path only
- upgrade authority classified off-curve PDA: no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg
- verified-build record pinned: data sha256 2c049b17c6d459b76707319cdfe0f9048a69ffe9d865a102bb3637f2100a4fcd, repo https://github.com/solana-program/program-metadata commit a41788e3ede0a388eb71c5122700cc63f19045cb, recorded deploy slot 370557174 vs deployed slot 431987340 (recorded-before-deployment); the verification record predates the current deployment; as recorded it does not cover these bytes
- canonical idl metadata pinned: data sha256 56db6b843204cc923a15e6cde1113056bf599d3cb2e888b8e91525ed4002c2b5, metadata authority none (differs from upgrade authority), mutable; contents hashed, not parsed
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
