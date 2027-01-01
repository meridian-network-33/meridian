# Receipt — Hyperlane Mailbox

Program `E588QtVUvresuXq2KoNEwAmoifCzYGpRBdHByN9KQMbi`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 488399426, second read at slot 488399502. Issued 2027-01-01T00:50:33Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 211024 bytes, ELF: True, sha256 `751c8abb466b9ca3aca48bd1ddaedfc84dd1e22e53bada18b779b2b7aa44385c`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `3oocunLfAgATEqoRyW7A5zirsQuHJh6YjD4kReiVVKLa`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `0253e4318ef95b2c1aa97d0c7b5bcf75dddf08b44ac7ff7ef19f6aec35decd1b` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .text, .rodata, .data.rel.ro, .dynamic, .dynsym, .dynstr, .rel.dyn, .shstrtab. .text is 151520 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 18155 instructions in 18940 slots, 57 distinct opcodes, mix {'alu': 7157, 'call': 814, 'exit': 220, 'jump': 2544, 'lddw': 785, 'mem': 6635}, 814 call sites to 754 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 31 steps, halt `exit`, r0=0, modeled CU 29 (2 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: no canonical account at `EQfv68jxCKZJ6QdrLzyw3zWpZzHNR25mfRic4sHF69hD`; absence pinned, so one appearing stales this receipt.
- security: no canonical account at `F7M81PBWSD1Rm4KUSBbjtBphvzk8Jki1fgHVzuiSCHM5`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `off-curve PDA`. no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg.
- Verified-build record `DB4aB1pxshcRG79zSBfbw8vMGWiNbycpvBVPTkmWu5it` data sha256 `f861c5eefb6fc8cc10c721b535bd06f21dbcf040a4b54e1cf617c99e9c777f32`: repo `https://github.com/hyperlane-xyz/hyperlane-monorepo.git`, commit `b8f4ed3bfa07909d73f82042da0b8f78bba1a584`, args `['--mount-path', 'rust', '--library-name', 'hyperlane_sealevel_mailbox', '--', '-p', 'hyperlane-sealevel-mailbox', '--features', 'no-spl-noop']`, recorded deploy slot 287360692 vs deployed slot 479943291 (`recorded-before-deployment`). the verification record predates the current deployment; as recorded it does not cover these bytes.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (31 steps, halt exit); empty-input path only
- upgrade authority classified off-curve PDA: no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg
- verified-build record pinned: data sha256 f861c5eefb6fc8cc10c721b535bd06f21dbcf040a4b54e1cf617c99e9c777f32, repo https://github.com/hyperlane-xyz/hyperlane-monorepo.git commit b8f4ed3bfa07909d73f82042da0b8f78bba1a584, recorded deploy slot 287360692 vs deployed slot 479943291 (recorded-before-deployment); the verification record predates the current deployment; as recorded it does not cover these bytes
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
