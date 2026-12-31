# Receipt — Kamino Scope

Program `HFn8GnPADiny6XqUoWE8uRPPxb29ikn4yTuPa9MF2fWJ`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 488293993, second read at slot 488294228. Issued 2026-12-31T18:31:04Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 958064 bytes, ELF: True, sha256 `f56908f5c9f44b9ae04fd0a819ebff09a59d59f90c08848b13da232498e51296`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `4R33WT7isNgzALNyvpZKiZQARtZNAXarWB3prUbPkXX7`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `d3c528e553689698fd57b07cd63edd115fee0743a16cc2dc7ce982fb1e28244b` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .rodata, .text, .shstrtab. .text is 871032 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 102173 instructions in 108879 slots, 62 distinct opcodes, mix {'alu': 38605, 'call': 5701, 'exit': 1002, 'jump': 14540, 'lddw': 6706, 'mem': 35619}, 5701 call sites to 5262 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 75 steps, halt `exit`, r0=0, modeled CU 71 (4 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: `HMg25YLSAY5gfDgAvuv7vA1cbZ71FkHQ9pEkzArNQbgf` data sha256 `36fe4b4f09cb4038ad39a16449ea7fa4aaac259e027f0f6f0a207cb866b31ae4` (8903 bytes, utf8/zlib/json, direct), metadata authority `none` — differs from the upgrade authority, mutable. Contents hashed, not parsed.
- security: no canonical account at `HA7dCJo67w3hJEAE3pxgTPVxto2pxRoR8snUd41FFP9u`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `off-curve PDA`. no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg.
- Verified-build record `AoD2pikWNeKFaRj7WYRNZr9xycmFtsAdW2TU5SMx8uJz` data sha256 `b63b41d352dc8aaba5c4dc9b51e93ba050202c18689990a471876fee543f8628`: repo `https://github.com/Kamino-Finance/scope`, commit `eff5d61b35f21246c02c263087c57f80238f52e7`, args `['--library-name', 'scope', '--base-image', 'solanafoundation/solana-verifiable-build@sha256:c4af3f46594d74759cf6bb0cc0565ec46a1b6abd66272a5bc969601947df4a3a']`, recorded deploy slot 467682419 vs deployed slot 488167110 (`recorded-before-deployment`). the verification record predates the current deployment; as recorded it does not cover these bytes.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (75 steps, halt exit); empty-input path only
- upgrade authority classified off-curve PDA: no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg
- verified-build record pinned: data sha256 b63b41d352dc8aaba5c4dc9b51e93ba050202c18689990a471876fee543f8628, repo https://github.com/Kamino-Finance/scope commit eff5d61b35f21246c02c263087c57f80238f52e7, recorded deploy slot 467682419 vs deployed slot 488167110 (recorded-before-deployment); the verification record predates the current deployment; as recorded it does not cover these bytes
- canonical idl metadata pinned: data sha256 36fe4b4f09cb4038ad39a16449ea7fa4aaac259e027f0f6f0a207cb866b31ae4, metadata authority none (differs from upgrade authority), mutable; contents hashed, not parsed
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
