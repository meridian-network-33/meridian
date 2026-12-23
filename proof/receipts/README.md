# Receipts

One JSON receipt plus one generated Markdown summary per real
deployed program run through the pipeline in `proof/receipt.py`
(bytecode tie, upgrade-authority inventory, attestation staleness,
ELF section parse, opcode census, one bounded zeroed-input
interpreter run). Receipts take in no source and no IDL, so
layout, fund-moving key inventory, CPI reach and IDL intake do
not run; each receipt lists them under `not_run` with the reason.
A receipt proves nothing about program behavior or safety and is
not an audit. Receipts are unsigned — re-verify against the
chain:

```bash
python3 proof/receipt.py --verify proof/receipts/<receipt>.json
python3 proof/receipt.py <program-id> --label "<name>" \
    --out proof/receipts/<name>-<date>.json \
    --summary proof/receipts/<name>-<date>.md
```

- `memo-v2-2026-12-23.json` / `.md` — Memo program (v2),
  `MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr`, immutable
  loader, no upgrade authority, ELF sha256
  `f520eaf096361abbb9639ea4dc3e5388a87b9330e121f476607b87c46ef67954`
  at issue.
