# Receipt — Associated Token Account program

Program `ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 485456125, second read at slot 485456156. Issued 2026-12-24T15:58:23Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `immutable` (owner `BPFLoader2111111111111111111111111111111111`), executable: True; upgrade authority is none, so the loader cannot replace these bytes.
- Deployed bytes: 105032 bytes, ELF: True, sha256 `6804554e69fd3a58caa191dc4a58f4c67223d30ca28ab8987f39fc18d2f7374d`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `none`. Inventory keys: 0. Readiness grade: `partial` (grade is about authority-key migration exposure, not safety).
- Attestation `6309a9131a43342048317770e6f1eb56804e26044f4472b2f578b9a3d20ae4ef` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: .text, .rodata, .data.rel.ro, .dynamic, .dynsym, .dynstr, .rel.dyn, .shstrtab. .text is 92056 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 11219 instructions in 11507 slots, 43 distinct opcodes, mix {'alu': 4760, 'call': 696, 'exit': 139, 'jump': 1673, 'lddw': 288, 'mem': 3663}, 696 call sites to 558 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 3 steps, halt `exit`, r0=0, modeled CU 3 (0 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: no canonical account at `BguSEP2dQbqTHxECKrtAr8NPV77Z3EXgS8tMreJG19ge`; absence pinned, so one appearing stales this receipt.
- security: no canonical account at `FRsEx44QToycCavdsXXLNvAY36AEoR3znu1NWDBnW8DG`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory: no upgrade authority on chain for this program
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (3 steps, halt exit); empty-input path only
- canonical idl metadata: no account at the derived address; absence pinned
- canonical security metadata: no account at the derived address; absence pinned

## Unchecked

- program behavior on any real instruction
- whether deployed bytes correspond to any source
- fund-moving authority keys inside program state
- account layouts (no source or IDL taken in)
- CPI targets and authority reach
- validator execution and runtime CU
- whether any authority key is a multisig or hardware-held
- canonical metadata contents (hashed, not parsed, decompressed, or followed to a URL/external account) and non-canonical third-party metadata

## Not run

- layout intake (proof/layout.py): no source taken in; layout_hash is null, so this receipt binds bytes and authority only.
- fund-moving key inventory (proof/keys.py): needs an IDL or source account layout; neither was taken in.
- CPI authority reach (proof/cpireach.py): lexical source scan; no source taken in.
- IDL intake (proof/idl.py): canonical IDL metadata account is pinned by hash (see metadata); its contents are not parsed and no invariants were drafted, approved or modeled for this program.
- validator execution: no validator in this repo yet; the interpreter run is flat-memory, syscalls stubbed.

Proved: nothing. No invariants were drafted or modeled for this program, and the hash identifies bytes without connecting them to any source or model. This is not an audit.
