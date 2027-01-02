# Receipt — Exponent Core

Program `ExponentnaRg3CQbW6dqQNZKXp7gtZ9DGMp1cwC4HAS7`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 489045445, second read at slot 489045604. Issued 2027-01-02T15:38:19Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 2023961 bytes, ELF: True, sha256 `dd2b8426f820ef010b2a27564c89aa38a62422183ccb45197b5377d295e8d938`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `2tX7aHkV1r7am6bnTPqQJNBbEkbqDpNWHBYPahSQb9TP`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `325f341a4643b93f2201b9dbeb0c2f46b4e1fc576421df62aba5f78446812209` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .rodata, .text, .shstrtab. .text is 1434520 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 172650 instructions in 179315 slots, 61 distinct opcodes, mix {'alu': 52888, 'call': 9451, 'exit': 870, 'jump': 20178, 'lddw': 6665, 'mem': 82598}, 9451 call sites to 9168 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 34 steps, halt `exit`, r0=0, modeled CU 33 (1 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: no canonical account at `82sdqRWiKxE9C12WQLFzFM16NJPntCFkgGf5gx6QR6WN`; absence pinned, so one appearing stales this receipt.
- security: no canonical account at `EPp2nfjp3sBmEhcJqPyrkbtxk3Dknywaad7XhGdk2URj`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `off-curve PDA`. no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg.
- Verified-build record `5fK1unpfoDfegYUT9eYYeLEaAVKpoGWbgNwJJnWbrUbw` data sha256 `45baf71c6e0f2946d772e35f4822033dcde045225c11b210135e5f3f3202df42`: repo `https://github.com/exponent-finance/exponent-core`, commit `f78b6818e8445b47b113abdf435f018ef1e4a8d6`, args `['--library-name', 'exponent_core', '--base-image', 'solanafoundation/solana-verifiable-build:2.1.16']`, recorded deploy slot 419311653 vs deployed slot 456483984 (`recorded-before-deployment`). the verification record predates the current deployment; as recorded it does not cover these bytes.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (34 steps, halt exit); empty-input path only
- upgrade authority classified off-curve PDA: no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg
- verified-build record pinned: data sha256 45baf71c6e0f2946d772e35f4822033dcde045225c11b210135e5f3f3202df42, repo https://github.com/exponent-finance/exponent-core commit f78b6818e8445b47b113abdf435f018ef1e4a8d6, recorded deploy slot 419311653 vs deployed slot 456483984 (recorded-before-deployment); the verification record predates the current deployment; as recorded it does not cover these bytes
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
