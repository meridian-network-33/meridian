# Receipt — Nosana Jobs

Program `nosJhNRqr2bc9g1nfGDcXXTXvYUmxD4cVwy2pMWhrYM`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 488524578, second read at slot 488524751. Issued 2027-01-01T08:21:58Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 914080 bytes, ELF: True, sha256 `610f52b957aaa51ce04b0aaa9cb3a396a7dcbfc2939e599ad4cc6474c87f3d20`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `GXs53JMXbgdMDhtmjE9iNgSmC1gu8f3adZhXuCEq1Bx9`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `fafb9c2e8855f0b56f13b2dcb6eddedd52854245dd0ff63352e5b11ec9972f87` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .text, .rodata, .data.rel.ro, .dynamic, .dynsym, .dynstr, .rel.dyn, .shstrtab. .text is 490888 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 57961 instructions in 61361 slots, 60 distinct opcodes, mix {'alu': 19089, 'call': 3117, 'exit': 426, 'jump': 7982, 'lddw': 3400, 'mem': 23947}, 3117 call sites to 2957 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 34 steps, halt `exit`, r0=0, modeled CU 30 (4 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: `2SfHeDUkwMpCiH3AUQWpRcdc3Sh3Pp6cVfTnwVCLqEqx` data sha256 `b77a53adc62ec77768f9289b4984acff63ba4db2db9ac47469e651329a157a5f` (3965 bytes, utf8/zlib/none, direct), metadata authority `none` — differs from the upgrade authority, mutable. Contents hashed, not parsed.
- security: no canonical account at `BJpTUtriWKrYggAzGWRsHjtBLUuxag3QsjM9t9GF2XAs`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `off-curve PDA`. no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg.
- Verified-build record `Gy4Z12yXTDZq4Ayy5iHFCMD8y8S5YEhtr9FX6nqretsw` data sha256 `7880ad5209d0ba0fccc781cfa00fe933cca2d5d71ea46eb4082cfedec0a85611`: repo `https://github.com/nosana-ci/nosana-programs.git`, commit `v2.2.16`, args `['--library-name', 'nosana_jobs', '--base-image', 'solanafoundation/anchor:v1.0.2', '--cargo-build-sbf-args="--features mainnet"']`, recorded deploy slot 462434394 vs deployed slot 479824629 (`recorded-before-deployment`). the verification record predates the current deployment; as recorded it does not cover these bytes.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (34 steps, halt exit); empty-input path only
- upgrade authority classified off-curve PDA: no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg
- verified-build record pinned: data sha256 7880ad5209d0ba0fccc781cfa00fe933cca2d5d71ea46eb4082cfedec0a85611, repo https://github.com/nosana-ci/nosana-programs.git commit v2.2.16, recorded deploy slot 462434394 vs deployed slot 479824629 (recorded-before-deployment); the verification record predates the current deployment; as recorded it does not cover these bytes
- canonical idl metadata pinned: data sha256 b77a53adc62ec77768f9289b4984acff63ba4db2db9ac47469e651329a157a5f, metadata authority none (differs from upgrade authority), mutable; contents hashed, not parsed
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
