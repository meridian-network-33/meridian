# Receipt — Jupiter Lending Rewards Rate Model

Program `jup7TthsMgcR9Y3L277b8Eo9uboVSmu1utkuXHNUKar`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 488602135, second read at slot 488602196. Issued 2027-01-01T13:00:35Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 332632 bytes, ELF: True, sha256 `293e359f42eb3ddee9366b8e4def1603379b1e48b59972059bb67b4306c59e66`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `4MsgBB5VPoTrUSp5XnfbViV386C1UnsTdifLBw33ZMSJ`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `7d4377af6d14f8ee47e843eea3b21eacbb6d2e1d13c20eed2336accce6f7b017` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .text, .rodata, .data.rel.ro, .dynamic, .dynsym, .dynstr, .rel.dyn, .shstrtab. .text is 277568 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 32556 instructions in 34696 slots, 54 distinct opcodes, mix {'alu': 12111, 'call': 1576, 'exit': 346, 'jump': 4888, 'lddw': 2140, 'mem': 11495}, 1576 call sites to 1459 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 15 steps, halt `exit`, r0=0, modeled CU 14 (1 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: no canonical account at `GdYbJAGTjSasWDr8wGvpXdWAVM4JZTa3vRi2JrPZCuBD`; absence pinned, so one appearing stales this receipt.
- security: no canonical account at `CPmAsTq1icRom6tPWbtf4szT6JBsAkDfrsx2jvKVKAxz`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `off-curve PDA`. no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg.
- No verified-build record under the current upgrade authority at `GJAs8MMRvoegGfTdNNX2fFowLm4xzCgEmoTMSDTxujpH`; absence pinned.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (15 steps, halt exit); empty-input path only
- upgrade authority classified off-curve PDA: no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg
- verified-build record: none under the current upgrade authority at GJAs8MMRvoegGfTdNNX2fFowLm4xzCgEmoTMSDTxujpH; absence pinned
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
