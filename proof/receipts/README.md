# Receipts

One JSON receipt plus one generated Markdown summary per real
deployed program run through the pipeline in `proof/receipt.py`
(bytecode tie, upgrade-authority inventory, attestation staleness,
ELF section parse, opcode census, one bounded zeroed-input
interpreter run). Where a behavior model exists
(`proof/behavior.py`), `--behavior` also runs the pinned ELF in
LiteSVM through a fixed sequence of real instructions, each step
checked against the model's predicted account bytes and
success/failure; the cases and their limits are in the receipt.
Receipts also classify the upgrade authority (none / on-curve
keypair / off-curve PDA) and pin any verified-build record
under it, comparing its recorded deploy slot to the current
deployment; a record from before the current deployment does
not cover the current bytes. Receipts take in no source and no IDL, so layout, fund-moving key
inventory, CPI reach and IDL intake do not run; each receipt
lists them under `not_run` with the reason. A receipt proves
nothing about safety, and behavior only on its listed cases; it
is not an audit. Receipts are unsigned — re-verify against the
chain (`--verify` re-checks bytes, authority, and the
canonical metadata pins; reproduce
behavior by re-issuing with `--behavior`):

```bash
python3 proof/receipt.py --verify proof/receipts/<receipt>.json
python3 proof/receipt.py <program-id> --label "<name>" \
    --out proof/receipts/<name>-<date>.json \
    --summary proof/receipts/<name>-<date>.md
python3 proof/receipt.py <program-id> --label "<name>" --behavior \
    --out proof/receipts/<name>-<date>.json \
    --summary proof/receipts/<name>-<date>.md
```

- `memo-v2-2026-12-23.json` / `.md` — Memo program (v2),
  `MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr`, immutable
  loader, no upgrade authority, ELF sha256
  `f520eaf096361abbb9639ea4dc3e5388a87b9330e121f476607b87c46ef67954`
  at issue.
- `spl-token-2026-12-23.json` / `.md` — SPL Token program,
  `TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA`, upgradeable
  loader with no upgrade authority (deployed slot 419472000),
  ELF sha256
  `8190d3f7ceb6cb7a7a8d8924bff89f9f611e15ce1f806f2b6237f3311a98f697`
  at issue. Behavior leg: 22/22 modeled instruction cases
  matched in LiteSVM (14 success, 8 expected failures), exact
  mint/token-account bytes after every step.

- `program-metadata-2026-12-24.json` / `.md` — Program Metadata
  program, `ProgM6JCCvbYkfKqJYHePx4xxSUSqJp7rh8Lyv7nk7S`,
  upgradeable, ELF sha256
  `3d0c0f7504c01b1f6996d30a5c3dc2cccb8b65dedba80d6fceb60a7cada093e0`
  at issue. First receipt with the canonical metadata pin: its
  own canonical IDL account is present, mutable, data sha256
  `56db6b843204cc923a15e6cde1113056bf599d3cb2e888b8e91525ed4002c2b5`,
  under no metadata authority while an upgrade authority exists;
  no canonical security account, absence pinned. Behavior
  unchecked.

- `associated-token-2026-12-24.json` / `.md` — Associated Token
  Account program, `ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL`,
  immutable loader, no upgrade authority, ELF sha256
  `6804554e69fd3a58caa191dc4a58f4c67223d30ca28ab8987f39fc18d2f7374d`
  at issue (slot 485456125). No canonical IDL or security
  metadata account; both absences pinned. Behavior unchecked.
  Verified fresh live after issue.

- `spl-token-2022-2026-12-25.json` / `.md` — SPL Token-2022
  program, `TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb`,
  upgradeable with a live upgrade authority
  (`AeLmXCbPaQHGWRLr2saFsEVfmMNuKnxRAbWCT9P5twgz` at issue,
  deployed slot 460497271), 1,382,016-byte ELF sha256
  `15a2e615a42e20f31714bbaaee43002ae6f1cda2e8d7118243117ab3c1342e2d`
  at issue (slot 485849291). No canonical IDL or security
  metadata account; both absences pinned. Behavior unchecked.
  Verified fresh live after issue. Extension config inside
  individual mints is not read by this receipt; it pins the
  program bytes and authority only.

- `spl-token-2022-2026-12-26.json` / `.md` and
  `program-metadata-2026-12-26.json` / `.md` — reissues with
  the authority leg. Both upgrade authorities are off-curve
  PDAs. Both verified-build records were recorded before the
  current deployments (Token-2022 slot 427147035 vs deployed
  460497271; Program Metadata 370557174 vs 431987340), so
  neither record covers the current bytes. No rebuild run or
  claimed. Token-2022 verified fresh live after issue.

- `squads-v4-2026-12-26.json` / `.md` — Squads v4 program,
  `SQDS4ep65T869zMMBKyuUq6aD6EgTu8psMjkvj52pCf`, upgradeable
  loader with no upgrade authority (deployed slot 302582236),
  1,470,416-byte ELF sha256
  `dec8d3e0fae58c7c8f2416e5f67c25e673f047afd6dd2bba4a47e0b29a01d34c`
  at issue. Sixth program receipted. Behavior unchecked.
