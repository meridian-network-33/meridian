# Receipt — Circle CCTP TokenMessengerMinter V1

Program `CCTPiPYPc6AsJuwueEnWgSgucamXDZwBd53dQ11YiKX3`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 488347594, second read at slot 488347991. Issued 2026-12-31T21:45:32Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 1617968 bytes, ELF: True, sha256 `3de2987ea1d72128517559d712d3a9f482aa4c4e36bc3fd8011feaaa1abdf722`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `2GXyj7EKxhS2Ryig2Kv7f39VDvBMidHE2shNDtYusTeB`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `0ae8ab3c299c11db33bf76857da7015bffbe0d1745c2d5e85062ae5a93829511` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .text, .rodata, .data.rel.ro, .dynamic, .security.txt, .dynsym, .dynstr, .rel.dyn, .shstrtab. .text is 727744 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 88619 instructions in 90968 slots, 45 distinct opcodes, mix {'alu': 37750, 'call': 7524, 'exit': 612, 'jump': 10401, 'lddw': 2349, 'mem': 29983}, 7524 call sites to 6659 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 85 steps, halt `exit`, r0=0, modeled CU 77 (8 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: no canonical account at `4TPWoom3JxJN7i6gi3iAQXPGWAeWJoZGPjkNCoeBmkZx`; absence pinned, so one appearing stales this receipt.
- security: no canonical account at `F9GukMVDSa2kS6iv9K9wxrukqRqVu34DrXeBJB8qxaM9`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `on-curve keypair`. a private key can sign for this authority directly; hardware custody and key sharing are not readable from chain state.
- No verified-build record under the current upgrade authority at `2Gj3dV4J29c4bD8Kq1ufGzjhiR2jL6XjdB7uTitXKNYv`; absence pinned.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (85 steps, halt exit); empty-input path only
- upgrade authority classified on-curve keypair: a private key can sign for this authority directly; hardware custody and key sharing are not readable from chain state
- verified-build record: none under the current upgrade authority at 2Gj3dV4J29c4bD8Kq1ufGzjhiR2jL6XjdB7uTitXKNYv; absence pinned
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
