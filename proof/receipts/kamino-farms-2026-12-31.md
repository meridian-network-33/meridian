# Receipt — Kamino Farms

Program `FarmsPZpWu9i7Kky8tPN37rs2TpmMrAZrC7S7vJa91Hr`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 488275118, second read at slot 488276674. Issued 2026-12-31T17:31:03Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 10485715 bytes, ELF: True, sha256 `67c4a989342024efedf6181c1d91cf6aac2bb2bcd17f43b8848c9f3d8ba21011`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `CivjSDKgTpmkRNL4zYcmv9D9QqPJg6yTxBVxMGcXvMuY`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `ed5370a399f845ed9cb6aa147b57371c484d772d2ef39ba42e28fac876cf83c0` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .text, .rodata, .data.rel.ro, .dynamic, .security.txt, .dynsym, .dynstr, .rel.dyn, .shstrtab. .text is 726888 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 87249 instructions in 90861 slots, 44 distinct opcodes, mix {'alu': 33431, 'call': 6910, 'exit': 706, 'jump': 10184, 'lddw': 3612, 'mem': 32406}, 6910 call sites to 5918 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 13 steps, halt `exit`, r0=0, modeled CU 12 (1 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: no canonical account at `9oxbs7myWcL1ZvauyxccHi8DBPTytaHhcSCDEwncP2h`; absence pinned, so one appearing stales this receipt.
- security: no canonical account at `Aa3x2Q7G7ALdHWByMbUNZr385vgJZSKByV8tuAtUS6uF`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `off-curve PDA`. no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg.
- Verified-build record `DajJUW7yGZJyeUS2Ue3r14E8Bce1fUSSghhMJ5CFqYsL` data sha256 `7bf5f61769469d00a6679846a668b16758ff7b810659f87f9943ae22ed1663f1`: repo `https://github.com/Kamino-Finance/kfarms`, commit `bfa186034ba8ecd36e7faf27cae6b38ee24d0bc4`, args `['--library-name', 'farms']`, recorded deploy slot 379693642 vs deployed slot 444035168 (`recorded-before-deployment`). the verification record predates the current deployment; as recorded it does not cover these bytes.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (13 steps, halt exit); empty-input path only
- upgrade authority classified off-curve PDA: no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg
- verified-build record pinned: data sha256 7bf5f61769469d00a6679846a668b16758ff7b810659f87f9943ae22ed1663f1, repo https://github.com/Kamino-Finance/kfarms commit bfa186034ba8ecd36e7faf27cae6b38ee24d0bc4, recorded deploy slot 379693642 vs deployed slot 444035168 (recorded-before-deployment); the verification record predates the current deployment; as recorded it does not cover these bytes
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
