# Receipt — Jupiter Lend Referral

Program `LrefWFcNXGnLxnQUdKmuJ1U3fUrFBdNkm6xCfVfWwQW`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 488616764, second read at slot 488616914. Issued 2027-01-01T13:53:40Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 844408 bytes, ELF: True, sha256 `9cc89b941d9c6e7c9d2668c4120e0465dbe84a5bff37a12ffa7874024a890b66`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `HYbxGkNvEwvZ14RzJHPB9h3dWfXjxwAEhkyzJRHx1hBf`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `cee0fb6a9dc8aed96eb9bf3687a0fa7c244125768fbc4da174087ecdb9a56970` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .text, .rodata, .data.rel.ro, .dynamic, .dynsym, .dynstr, .rel.dyn, .shstrtab. .text is 743648 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 88417 instructions in 92956 slots, 55 distinct opcodes, mix {'alu': 29413, 'call': 4627, 'exit': 631, 'jump': 11579, 'lddw': 4539, 'mem': 37628}, 4627 call sites to 4348 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 14 steps, halt `exit`, r0=0, modeled CU 13 (1 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: no canonical account at `4zhTx7wk5suvK7xZUtFQQvhpfd8ua8pCBCsdBsXSaQVN`; absence pinned, so one appearing stales this receipt.
- security: no canonical account at `Ar1Lxe8fm2HtJ2r763yxo2XMgiWca4FNc8DwuFNvtfBp`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `on-curve keypair`. a private key can sign for this authority directly; hardware custody and key sharing are not readable from chain state.
- No verified-build record under the current upgrade authority at `FNUMrAmHFJhBfMbxvg6TWCxqe3NohVToydFdp5dCfAA9`; absence pinned.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (14 steps, halt exit); empty-input path only
- upgrade authority classified on-curve keypair: a private key can sign for this authority directly; hardware custody and key sharing are not readable from chain state
- verified-build record: none under the current upgrade authority at FNUMrAmHFJhBfMbxvg6TWCxqe3NohVToydFdp5dCfAA9; absence pinned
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
