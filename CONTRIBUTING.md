# Contributing to Meridian

## Running it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
./start.sh   # providers on :8101/:8102/:8103, router on :7171
./stop.sh
```

Models are downloaded on first start into `models/` (git-ignored). No API
keys are needed anywhere — providers run GGUF weights on local CPU.

## Tests

```bash
python -m unittest discover -s tests
```

Tests must pass before a pull request. New providers must publish a
manifest (weights SHA-256 + prices) and answer the fingerprint canary;
anything declaring an `upstream` is rejected by design.

## Pull requests

- Keep the router OpenAI-compatible (`/v1/chat/completions`, `/v1/models`).
- Keep the voucher format backwards compatible, or bump its version string.
- No external inference APIs, no tokens, no admin keys. If a change needs
  trust, it needs a verification mechanism, not a promise.
- Update the README's comparison table when a documented limitation changes.
