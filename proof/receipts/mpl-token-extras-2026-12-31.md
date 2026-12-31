# Receipt — MPL Token Extras

Program `TokExjvjJmhKaRBShsBAsbSvEWMA1AgUNK7ps4SAc2p`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 488027705, second read at slot 488027750. Issued 2026-12-31T02:30:29Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True; upgrade authority is none, so the loader cannot replace these bytes.
- Deployed bytes: 136592 bytes, ELF: True, sha256 `926e79d7e3fdef66242ff48cbb0a11f53c30f887e89ac79c134ab0185b512730`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `none`. Inventory keys: 0. Readiness grade: `partial` (grade is about authority-key migration exposure, not safety).
- Attestation `3ef58228d8300c9dc19323568c42a945cf1c3cb0e68d848a1a6a002094594dce` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .text, .rodata, .data.rel.ro, .dynamic, .dynsym, .dynstr, .rel.dyn, .shstrtab. .text is 53528 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 6407 instructions in 6691 slots, 42 distinct opcodes, mix {'alu': 2685, 'call': 373, 'exit': 109, 'jump': 1184, 'lddw': 284, 'mem': 1772}, 373 call sites to 275 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 3 steps, halt `exit`, r0=0, modeled CU 3 (0 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: no canonical account at `FpiNQRA8VHCzJQdNyi1YqU8dKNhpUALMBntFzA2UUApg`; absence pinned, so one appearing stales this receipt.
- security: no canonical account at `69A5be1XoqZVrLKe659nwEjMNBTju4wmrMtkyHpgYLhX`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `none`. no upgrade authority; the loader cannot replace these bytes.
- Verified-build leg `not-derivable`: no upgrade authority to derive the verification record address from; a whitelisted signer may exist and is not read, so absence is not claimed.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory: no upgrade authority on chain for this program
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (3 steps, halt exit); empty-input path only
- upgrade authority classified none: no upgrade authority; the loader cannot replace these bytes
- verified-build leg not-derivable: no upgrade authority to derive the verification record address from; a whitelisted signer may exist and is not read, so absence is not claimed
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
