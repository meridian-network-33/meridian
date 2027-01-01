# Receipt — Nosana Staking

Program `nosScmHY2uR24Zh751PmGj9ww9QRNHewh9H59AfrTJE`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 488628966, second read at slot 488629089. Issued 2027-01-01T14:37:32Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 706496 bytes, ELF: True, sha256 `5d7f5f3c53cdb3d20dba6e5497e0b74603d87d2c94f1b774eae4c6da8aeb66e8`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `GXs53JMXbgdMDhtmjE9iNgSmC1gu8f3adZhXuCEq1Bx9`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `52e7b48c58e28e773183fdc5396b3c9f1642967810d51647e3648e5396c3fc35` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .text, .rodata, .data.rel.ro, .dynamic, .dynsym, .dynstr, .rel.dyn, .shstrtab. .text is 262408 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 30951 instructions in 32801 slots, 58 distinct opcodes, mix {'alu': 11143, 'call': 1591, 'exit': 290, 'jump': 4537, 'lddw': 1850, 'mem': 11540}, 1591 call sites to 1488 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 37 steps, halt `exit`, r0=0, modeled CU 35 (2 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: `7eKmvirydj1RFuNAnwgU2maEBqPwwefPJSwUzwxjoRx9` data sha256 `e649cc74a3a55e8886bdd000ee413ee32a38b652df04f7323710bc0da4df593b` (1935 bytes, utf8/zlib/none, direct), metadata authority `none` — differs from the upgrade authority, mutable. Contents hashed, not parsed.
- security: no canonical account at `8KrBncC6gcyDN9vJrKbeQZSCPiGz93XTyg9PQmX5q4qm`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `off-curve PDA`. no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg.
- Verified-build record `CmjQRyjprpaxLX62zkjduRWY4GRWHriGBmAq7iJDc7o3` data sha256 `782347048487a66603eee8311dce2c211eacc6387fe7cb1e17f7540e44030c83`: repo `https://github.com/nosana-ci/nosana-programs.git`, commit `v2.2.8`, args `['--library-name', 'nosana_staking', '--base-image', 'solanafoundation/anchor:v1.0.2', '--cargo-build-sbf-args="--features mainnet"']`, recorded deploy slot 235321297 vs deployed slot 433074263 (`recorded-before-deployment`). the verification record predates the current deployment; as recorded it does not cover these bytes.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (37 steps, halt exit); empty-input path only
- upgrade authority classified off-curve PDA: no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg
- verified-build record pinned: data sha256 782347048487a66603eee8311dce2c211eacc6387fe7cb1e17f7540e44030c83, repo https://github.com/nosana-ci/nosana-programs.git commit v2.2.8, recorded deploy slot 235321297 vs deployed slot 433074263 (recorded-before-deployment); the verification record predates the current deployment; as recorded it does not cover these bytes
- canonical idl metadata pinned: data sha256 e649cc74a3a55e8886bdd000ee413ee32a38b652df04f7323710bc0da4df593b, metadata authority none (differs from upgrade authority), mutable; contents hashed, not parsed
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
