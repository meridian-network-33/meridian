# Receipt — Meteora DLMM Pro

Program `dPro1D5wiqnGMH8vMDG23jh35btTHoWdyqXjqkqxe8n`, read live over JSON-RPC (`https://api.mainnet-beta.solana.com`) at slot 488639625, second read at slot 488639764. Issued 2027-01-01T15:16:00Z. Schema `meridian-receipt/1`. Unsigned; re-verify against the chain instead of trusting this file:

```bash
python3 proof/receipt.py --verify <this-receipt.json>
```

## What was checked

- Loader: `upgradeable` (owner `BPFLoaderUpgradeab1e11111111111111111111111`), executable: True.
- Deployed bytes: 1594944 bytes, ELF: True, sha256 `f5772ba1320cb9aa633c2f73081d7650656443d1f3773b5ac0e7125e97153a95`.
- Tie: pinned on first read, second read verdict `match`.
- Upgrade authority: `JADaUV8kvDpDbJr55wxXJHVaBS3VCj8thZZHjfeuCVLd`. Inventory keys: 1. Readiness grade: `exposed` (grade is about authority-key migration exposure, not safety).
- Attestation `567eff39ea69dc53f4222f497369163f7256e6471c00cdaed964f5e10ebf04c2` binds program id, ELF hash, upgrade authority and statement hash; staleness at issue: `fresh`. layout_hash is null — no source or IDL was taken in.
- ELF sections: ?, .rodata, .text, .shstrtab. .text is 1556392 bytes.
- Opcode census (linear sweep, unreachable bytes counted): 184284 instructions in 194549 slots, 61 distinct opcodes, mix {'alu': 59501, 'call': 10087, 'exit': 846, 'jump': 25239, 'lddw': 10265, 'mem': 78346}, 10087 call sites to 9701 distinct immediates (listed raw in the JSON; not named).
- Interpreter run on zeroed input: 17 steps, halt `exit`, r0=2, modeled CU 17 (0 unpriced calls). Empty-input path only; not a validator run, not a real instruction.

## Canonical metadata pin

- idl: `5YmRW29jcdEAsXTmHtvWwvN8K9znERwYjqy7KydQMLNt` data sha256 `fd173a8b76734f48b83779621ef59bf9b771a76b019683081f55828d3ea5ebde` (11464 bytes, utf8/zlib/json, direct), metadata authority `none` — differs from the upgrade authority, mutable. Contents hashed, not parsed.
- security: no canonical account at `DfyxZMyuzmZyY9U8NjvACRb1hbtFcQy5tackMQKyHCKC`; absence pinned, so one appearing stales this receipt.
- A metadata authority, mutable flag, or data hash change stales this receipt even when the ELF and upgrade authority do not move. Non-canonical third-party metadata is not read.

## Authority leg

- Classification: `off-curve PDA`. no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg.
- No verified-build record under the current upgrade authority at `9Lj8vuxHJehsDMjoa9MdjkX4XKYgWicRnkQKZT7t5KF6`; absence pinned.
- Strings above are read from chain and pinned; they are not fetched or run, and no rebuild checks them against the deployed bytes.

## Exercised

- bytecode tie: deployed ELF hash pinned on first read, matched on second read
- upgrade-authority inventory read from the loader account
- attestation issued and checked fresh against the second read
- ELF sections parsed; .text opcode census by linear sweep
- one bounded interpreter run on zeroed input (17 steps, halt exit); empty-input path only
- upgrade authority classified off-curve PDA: no private key can sign for this authority; only a CPI from the deriving program can. Which program derives it, and any threshold, members or timelock behind it, are not read by this leg
- verified-build record: none under the current upgrade authority at 9Lj8vuxHJehsDMjoa9MdjkX4XKYgWicRnkQKZT7t5KF6; absence pinned
- canonical idl metadata pinned: data sha256 fd173a8b76734f48b83779621ef59bf9b771a76b019683081f55828d3ea5ebde, metadata authority none (differs from upgrade authority), mutable; contents hashed, not parsed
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
