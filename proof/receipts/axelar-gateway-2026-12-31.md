# Receipt — Axelar Gateway

Program `gtwqvLL93XK7pC2eMvfGamqokvs19AytzaVhrL2iKiz`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 488416911, second read at slot 488417018. Issued 2027-01-01T01:53:47Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 493848 bytes, ELF: True, sha256 `4e15f4c3683c0ba1c2b34a1ebb4831c19663457e29c2784c10df27d7d2aa3141`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `upasKKwjeYapRCgP98S4zmUJmPRi9qcmRyr6ji8xHQd`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `41337334f245be863444e7b73bc204f0b5eb58228059dde215a79da761f7049b` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .text, .rodata, .data.rel.ro, .dynamic, .dynsym, .dynstr, .rel.dyn, .shstrtab. .text is 428880 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 50827 instructions in 53610 slots, 59 distinct opcodes, mix {'alu': 19935, 'call': 2623, 'exit': 377, 'jump': 6683, 'lddw': 2783, 'mem': 18426}, 2623 call sites to 2470 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 14 steps, halt `exit`, r0=0, modeled CU 13 (1 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: `8WQ2WRHGpzzqeVyCALh7otms14kdUttA3EJvfxk8qTrD` data sha256 `95a1e1154fc3a22e5cd82ef5b74f6879a76f6d87e6585675adb359fa0fd67a96` (4357 bytes, utf8/zlib/json, direct), metadata authority `none` — differs from the upgrade authority, mutable. Contents hashed, not parsed.
- security: no canonical account at `B7u2YLBrU6YftmaBr4Jqy48ogUEy7Hn2mbFfpD2WWB88`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `on-curve keypair`. a private key can sign for this authority directly; hardware custody and key sharing are not readable from chain state.
- Verified-build record `3YFL6B6CtECC5z3UGmj8FvzYjYKmPWD7SPci8F79idDa` data sha256 `4646101f4aaeaffd0b039bb95e1256a1097d747d065eae1f9ce2d1d8d745f5a2`: repo `https://github.com/axelarnetwork/axelar-amplifier-solana`, commit `3a1f2e7fa4c545e00f3334befa6b07d9f6d6a08c`, args `['--library-name', 'solana_axelar_gateway', '--base-image', 'solanafoundation/solana-verifiable-build:3.1.12', '--', '--features', 'mainnet', '--no-default-features']`, recorded deploy slot 414500148 vs deployed slot 414500148 (`equal`). the record's deploy slot is the live deployment slot; the claim at least names this deployment. Meridian does not rebuild, so source correspondence is still unchecked.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (14 steps, halt exit); empty-input path only
- upgrade authority classified on-curve keypair: a private key can sign for this authority directly; hardware custody and key sharing are not readable from chain state
- verified-build record pinned: data sha256 4646101f4aaeaffd0b039bb95e1256a1097d747d065eae1f9ce2d1d8d745f5a2, repo https://github.com/axelarnetwork/axelar-amplifier-solana commit 3a1f2e7fa4c545e00f3334befa6b07d9f6d6a08c, recorded deploy slot 414500148 vs deployed slot 414500148 (equal); the record's deploy slot is the live deployment slot; the claim at least names this deployment. Meridian does not rebuild, so source correspondence is still unchecked
- canonical idl metadata pinned: data sha256 95a1e1154fc3a22e5cd82ef5b74f6879a76f6d87e6585675adb359fa0fd67a96, metadata authority none (differs from upgrade authority), mutable; contents hashed, not parsed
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
