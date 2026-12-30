# Receipt — SPL Record

Program `recr1L3PCGKLbckBqMNcJhuuyU1zgo8nBhfLVsJNwr5`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 487602080, second read at slot 487602128. Issued 2026-12-30T00:56:15Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 30552 bytes, ELF: True, sha256 `dbc470deb72b63724a7faf7d27c3b82ac6f6f69b6d423fa1e8c503ea34beff15`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `7VaWK6qq7WLBiMQ8TTAGwrFJfAekAwra4UPKr4S5UNjB`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `fa387831e4de8af6fd56beec7cc4fb6472052e098f1920fee07e4e41927488c3` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .text, .rodata, .data.rel.ro, .dynamic, .dynsym, .dynstr, .rel.dyn, .shstrtab. .text is 24104 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 2849 instructions in 3013 slots, 41 distinct opcodes, mix {'alu': 1176, 'call': 139, 'exit': 50, 'jump': 513, 'lddw': 164, 'mem': 807}, 139 call sites to 114 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 9 steps, halt `exit`, r0=0, modeled CU 9 (0 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: no canonical account at `6ePRW4TA9oofZEDtkUtkBPrKWx5UZynxi9dax5bfi6Ub`; absence pinned, so one appearing stales this receipt.
- security: no canonical account at `Bc8NPpQ75pMzbp7EtBNoUw4cmKhvdu6kyWMdxADibUvU`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `on-curve keypair`. a private key can sign for this authority directly; hardware custody and key sharing are not readable from chain state.
- Verified-build record `CpQ7jGmn8FboAzNJyP8f2pvWFXpZTMkcyeaMsUmLGvFm` data sha256 `1edc529d4b4c67bf4ef65be135abd996633c7a4572fde02a411a162da7b4ad49`: repo `https://github.com/solana-program/record`, commit `6dee61627718508b75ae676ffe584482e4b86c20`, args `['--library-name', 'spl_record']`, recorded deploy slot 356854496 vs deployed slot 356854496 (`equal`). the record's deploy slot is the live deployment slot; the claim at least names this deployment. Meridian does not rebuild, so source correspondence is still unchecked.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (9 steps, halt exit); empty-input path only
- upgrade authority classified on-curve keypair: a private key can sign for this authority directly; hardware custody and key sharing are not readable from chain state
- verified-build record pinned: data sha256 1edc529d4b4c67bf4ef65be135abd996633c7a4572fde02a411a162da7b4ad49, repo https://github.com/solana-program/record commit 6dee61627718508b75ae676ffe584482e4b86c20, recorded deploy slot 356854496 vs deployed slot 356854496 (equal); the record's deploy slot is the live deployment slot; the claim at least names this deployment. Meridian does not rebuild, so source correspondence is still unchecked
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
