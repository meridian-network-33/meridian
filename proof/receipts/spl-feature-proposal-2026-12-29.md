# Receipt — SPL Feature Proposal

Program `Feat1YXHhH6t1juaWF74WLcfv4XoNocjXA6sPWHNgAse`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 487553050, second read at slot 487553090. Issued 2026-12-29T21:59:22Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `immutable` (owner `BPFLoader2111111111111111111111111111111111`), executable: True; upgrade authority is none, so the loader cannot replace these bytes.
- Deployed bytes: 191328 bytes, ELF: True, sha256 `50894773b17fe9dfae0950d11356a6fb19505338065cced404ac2e48f57b8ce9`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `none`. Inventory keys: 0. Readiness grade: `partial` (grade is about authority-key migration exposure, not safety).
- Attestation `8c4c9583c19e8f285d51dd6b983885e7cccd6763bfcd50547c80def71a45526e` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .text, .rodata, .eh_frame, .dynamic, .data.rel.ro, .dynsym, .dynstr, .gnu.hash, .rel.dyn, .hash, .shstrtab. .text is 163424 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 19909 instructions in 20428 slots, 42 distinct opcodes, mix {'alu': 7135, 'call': 1862, 'exit': 488, 'jump': 1909, 'lddw': 519, 'mem': 7996}, 1862 call sites to 1552 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 1 steps, halt `exit`, r0=0, modeled CU 1 (0 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: no canonical account at `3CFikzZzA7N9V7r5e684EmtnGuQ2mCav6jg9cyjTVHbN`; absence pinned, so one appearing stales this receipt.
- security: no canonical account at `F8DTW5Mdrpc95Tc3JmtfNyvp5j8KL1hPZumTtoosRWve`; absence pinned, so one appearing stales this receipt.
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
- one bounded interpreter run on zeroed input (1 steps, halt exit); empty-input path only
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
