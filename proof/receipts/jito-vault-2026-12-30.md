# Receipt — Jito Vault

Program `Vau1t6sLNxnzB7ZDsef8TLbPLfyZMYXH8WTNqUdm9g8`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 487735786, second read at slot 487735871. Issued 2026-12-30T08:58:01Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 310752 bytes, ELF: True, sha256 `44033e8da94e5fc410a4e93526a1f922939dc999650b7dc3f9d2233b54208c77`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `5eosrve6LktMZgVNszYzebgmmC7BjLK8NoWyRQtcmGTF`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `209bd88b2b5e052859cde3c75cc32aab2987084b91288f666b231d5432ed40e6` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .rodata, .text, .shstrtab. .text is 286344 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 34214 instructions in 35793 slots, 59 distinct opcodes, mix {'alu': 13642, 'call': 2548, 'exit': 329, 'jump': 4511, 'lddw': 1579, 'mem': 11605}, 2548 call sites to 2206 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 22 steps, halt `exit`, r0=0, modeled CU 22 (0 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: no canonical account at `9z96AsFjp4JhpzjKtuy92cwiAsvEbtjsU5xq6ST5bcGJ`; absence pinned, so one appearing stales this receipt.
- security: no canonical account at `AEjBepvLNfXajuc3ABmt8QgtFPQ2hmdKHtEs1zGghxKM`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `off-curve PDA`. no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg.
- No verified-build record under the current upgrade authority at `12P26bBexHqdscatBkp54VjXd3RCKPiY9vT42LBw2vpe`; absence pinned.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (22 steps, halt exit); empty-input path only
- upgrade authority classified off-curve PDA: no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg
- verified-build record: none under the current upgrade authority at 12P26bBexHqdscatBkp54VjXd3RCKPiY9vT42LBw2vpe; absence pinned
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
