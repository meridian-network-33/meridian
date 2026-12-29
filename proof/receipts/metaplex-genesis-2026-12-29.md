# Receipt — Metaplex Genesis

Program `GNS1S5J5AspKXgpjz6SvKL66kPaKWAhaGRhCqPRxii2B`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 487451283, second read at slot 487451440. Issued 2026-12-29T15:52:31Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 955616 bytes, ELF: True, sha256 `c57aece3771fb1d2415265fc5ee4b4e8f21e0c1c62fd414173ebfa09fb3975bb`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `3b8c416bea56dde96edf72ac5140081fa60ec7982330023a0928623432a3d719` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .rodata, .text, .shstrtab. .text is 900608 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 107654 instructions in 112576 slots, 60 distinct opcodes, mix {'alu': 36351, 'call': 4448, 'exit': 586, 'jump': 17555, 'lddw': 4922, 'mem': 43792}, 4448 call sites to 4174 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 7 steps, halt `exit`, r0=0, modeled CU 7 (0 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: `84zTuAQyxS1X3CseT9ddL1TWHHRAGwQhtnvoGA2oXkB4` data sha256 `a6f9c1c840b50ef38a6ae8a144a51426757b56b60267f6d9ffa5f64abcdbd187` (32848 bytes, utf8/zlib/json, direct), metadata authority `none` — differs from the upgrade authority, mutable. Contents hashed, not parsed.
- security: no canonical account at `CFhMmo2TVv9y7nuZfb8ygVkuZukBGi4kpAgWnxifD3JE`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `off-curve PDA`. no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg.
- Verified-build record `5Z9WAdezuZWpZxEVCcz3YNMhb1VLhyHBak9AgAxbM4Fb` data sha256 `a6ba10286d33237ce96d1220a1845b20ba4b422e278377f8842397bb92765ed5`: repo `https://github.com/metaplex-foundation/genesis.git`, commit `ad1747aebea3b57faa58ca3f9ebf0e6d951908ec`, args `['--mount-path', '.', '--library-name', 'genesis_program', '--base-image', 'solanafoundation/solana-verifiable-build@sha256:06efdbb110abe38f76b89e0a41ed0605884f854396ae8fafce5ec85cd7603996', '--', '--package', 'genesis-program']`, recorded deploy slot 465975685 vs deployed slot 481581875 (`recorded-before-deployment`). the verification record predates the current deployment; as recorded it does not cover these bytes.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (7 steps, halt exit); empty-input path only
- upgrade authority classified off-curve PDA: no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg
- verified-build record pinned: data sha256 a6ba10286d33237ce96d1220a1845b20ba4b422e278377f8842397bb92765ed5, repo https://github.com/metaplex-foundation/genesis.git commit ad1747aebea3b57faa58ca3f9ebf0e6d951908ec, recorded deploy slot 465975685 vs deployed slot 481581875 (recorded-before-deployment); the verification record predates the current deployment; as recorded it does not cover these bytes
- canonical idl metadata pinned: data sha256 a6f9c1c840b50ef38a6ae8a144a51426757b56b60267f6d9ffa5f64abcdbd187, metadata authority none (differs from upgrade authority), mutable; contents hashed, not parsed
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
