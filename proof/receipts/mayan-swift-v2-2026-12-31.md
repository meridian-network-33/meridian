# Receipt — Mayan Swift v2

Program `mayan34VedncxdK2XobtvWFDXQASUTBXhUVzt2kKgny`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 488432258, second read at slot 488432402. Issued 2027-01-01T02:49:13Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 778728 bytes, ELF: True, sha256 `01640d60a772f7e49b31d0f4edf5f71f47d6e6e8b2861b616bd2af37406b4815`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `CdzQ3EsNGEzu5K9w1RG9m1rPW6gbckV823VWDJ9ghkdr`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `d9dade6102ebd22ba8cc49822d5539cdfb8768e16ba01bc2004e21bbd17cc014` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .text, .rodata, .data.rel.ro, .dynamic, .dynsym, .dynstr, .rel.dyn, .shstrtab. .text is 689256 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 82386 instructions in 86157 slots, 46 distinct opcodes, mix {'alu': 26483, 'call': 4326, 'exit': 556, 'jump': 10942, 'lddw': 3771, 'mem': 36308}, 4326 call sites to 4118 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 14 steps, halt `exit`, r0=0, modeled CU 13 (1 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: no canonical account at `8EdDbsFxkRith7DpJry9b93YJ5F3hr3xLd4mnATo7anE`; absence pinned, so one appearing stales this receipt.
- security: no canonical account at `BGLP1kC24Nqs2Tp2LvefsQckoFWWNa9JPFzYZqatRVZT`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `off-curve PDA`. no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg.
- No verified-build record under the current upgrade authority at `FwdTDeXPXjVAgcgM7Ex9gko1tTCNs1dMKcSSkfNoSXXj`; absence pinned.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (14 steps, halt exit); empty-input path only
- upgrade authority classified off-curve PDA: no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg
- verified-build record: none under the current upgrade authority at FwdTDeXPXjVAgcgM7Ex9gko1tTCNs1dMKcSSkfNoSXXj; absence pinned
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
