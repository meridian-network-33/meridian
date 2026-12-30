# Receipt — Solana Attestation Service

Program `22zoJMtdu4tQc2PzL74ZUT7FrwgB1Udec8DdW4yw4BdG`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 487891978, second read at slot 487892045. Issued 2026-12-30T18:20:56Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 135680 bytes, ELF: True, sha256 `afacc7215d6ab6759bcf5edb958a1ad1d9de7559d53ac807c6aa4775a1a5a357`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `8b9gfG1UTVxaANPdrC19jnmd5XFeHFYei96eEjjFfiDP`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `c982eaee964aacb9672eadc1523f86bbef70b37672cdceda96da0848e6e4c61d` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .text, .rodata, .data.rel.ro, .dynamic, .dynsym, .dynstr, .rel.dyn, .shstrtab. .text is 122688 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 14811 instructions in 15336 slots, 43 distinct opcodes, mix {'alu': 6001, 'call': 560, 'exit': 131, 'jump': 2168, 'lddw': 525, 'mem': 5426}, 560 call sites to 520 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 26 steps, halt `exit`, r0=0, modeled CU 25 (1 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: no canonical account at `C5EY8LofUWTvZ5SsEo8tXwkx7b5PonribZtAf2XjSbAS`; absence pinned, so one appearing stales this receipt.
- security: no canonical account at `F1J1musSZCtzcFc2pvRL2fiZXF3TEKfavZ5SjLrhVBCi`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `off-curve PDA`. no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg.
- Verified-build record `2sicsxC9VWvWxe2nyu2dmdERP4ZFEBy9iphTBQ7P4foq` data sha256 `517f5e572620ccb2a556c846e5a5bd7e213721eff99f7d405024c8f937857ce0`: repo `https://github.com/solana-foundation/solana-attestation-service`, commit `01d4bd976877072b14a7da86827b295e7347bcc4`, args `['--library-name', 'solana_attestation_service']`, recorded deploy slot 345635788 vs deployed slot 345635788 (`equal`). the record's deploy slot is the live deployment slot; the claim at least names this deployment. Meridian does not rebuild, so source correspondence is still unchecked.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (26 steps, halt exit); empty-input path only
- upgrade authority classified off-curve PDA: no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg
- verified-build record pinned: data sha256 517f5e572620ccb2a556c846e5a5bd7e213721eff99f7d405024c8f937857ce0, repo https://github.com/solana-foundation/solana-attestation-service commit 01d4bd976877072b14a7da86827b295e7347bcc4, recorded deploy slot 345635788 vs deployed slot 345635788 (equal); the record's deploy slot is the live deployment slot; the claim at least names this deployment. Meridian does not rebuild, so source correspondence is still unchecked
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
