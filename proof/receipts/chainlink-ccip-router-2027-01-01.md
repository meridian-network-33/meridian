# Receipt — Chainlink CCIP Router

Program `Ccip842gzYHhvdDkSyi2YVCoAWPbYJoApMFzSxQroE9C`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 488495920, second read at slot 488497655. Issued 2027-01-01T06:46:20Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 5242880 bytes, ELF: True, sha256 `fbea9e5725e47b876905f99133b61d94ac5a84fdcf761edef636643dc8581b05`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `GoFoFfEDgALWRTw5dSY3VZQSwbFpvBEhDv1sFAWzYpbf`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `672a147ffe5fb4cafa527300db94fa68165f9d7272a59f81c6606bc52ccbd701` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .rodata, .text, .shstrtab. .text is 1176744 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 140708 instructions in 147093 slots, 61 distinct opcodes, mix {'alu': 46597, 'call': 7533, 'exit': 779, 'jump': 16687, 'lddw': 6385, 'mem': 62727}, 7533 call sites to 7142 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 67 steps, halt `exit`, r0=0, modeled CU 63 (4 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: `88xvFQJuXHhKUggwCFBAad5k666KfE7icF9nKqC7uucA` data sha256 `3df1527f00409b52e1e22c72c59a1617335dfb07b2210ed94591d667f4f7c31e` (14415 bytes, utf8/zlib/json, direct), metadata authority `none` — differs from the upgrade authority, mutable. Contents hashed, not parsed.
- security: no canonical account at `8apBBmoMnfS9iHr2eqZDecNR5avnmVzMi5KhCpgVtumM`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `off-curve PDA`. no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg.
- Verified-build record `4S93MJGreZYVgsUAdoQEFAvAE3FBVbUoaR1x9RyYkREm` data sha256 `b9420788be4dc8a645ac4984497b19d0a25ff6e9f155ee0a4b3c8ce48ca08f35`: repo `https://github.com/smartcontractkit/chainlink-ccip-solana`, commit `eb216bf476c25845cd2dda0033822b1fa238e496`, args `['--mount-path', 'contracts', '--base-image', 'solanafoundation/solana-verifiable-build:4.3.0', '--library-name', 'ccip_router', '--cargo-build-sbf-args=--arch v3']`, recorded deploy slot 470542742 vs deployed slot 470542742 (`equal`). the record's deploy slot is the live deployment slot; the claim at least names this deployment. Meridian does not rebuild, so source correspondence is still unchecked.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (67 steps, halt exit); empty-input path only
- upgrade authority classified off-curve PDA: no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg
- verified-build record pinned: data sha256 b9420788be4dc8a645ac4984497b19d0a25ff6e9f155ee0a4b3c8ce48ca08f35, repo https://github.com/smartcontractkit/chainlink-ccip-solana commit eb216bf476c25845cd2dda0033822b1fa238e496, recorded deploy slot 470542742 vs deployed slot 470542742 (equal); the record's deploy slot is the live deployment slot; the claim at least names this deployment. Meridian does not rebuild, so source correspondence is still unchecked
- canonical idl metadata pinned: data sha256 3df1527f00409b52e1e22c72c59a1617335dfb07b2210ed94591d667f4f7c31e, metadata authority none (differs from upgrade authority), mutable; contents hashed, not parsed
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
