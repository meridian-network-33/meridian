# Contributing to Meridian

Meridian was prompted into existence by one person directing AI,
then improved one verified change a day. Daily builds got it here;
developers can take it further. If you see a place where the code is
naive, the tests are thin, or a claim outruns its proof, that is
exactly the contribution this project wants — improve the project
started, and keep the honest negatives honest.

You do not need to believe in the pitch to contribute. Pick a
`good first issue`, break something in a test, or make a hard core
harder. Small, verified, and plainly explained beats big and vague.

## Running it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
./start.sh   # providers on :8101/:8102/:8103, router on :7171
./stop.sh
```

Models are downloaded on first start into `models/` (git-ignored). No API
keys are needed anywhere — providers run GGUF weights on local CPU.

## Running the demo server locally

```bash
source .venv/bin/activate
python demo/server.py            # defaults to 127.0.0.1:8181
python demo/server.py --port 9000 --model models/smollm2-360m-instruct-q8_0.gguf --model-id smollm2-360m
```

Check it with `curl http://127.0.0.1:8181/v1/demo/health` — every model
listed must show `"verified": true` before you trust the answers.
The same server is what runs on Render behind the website's
"Try it live" panel; see `demo/README.md` for endpoints and limits
(prompt max 500 chars, output max 64 tokens, 10 req/min per IP).

## Tests

```bash
source .venv/bin/activate
python -m unittest discover -s tests -v
```

87 tests, covering vouchers and tab settlement, provider verification,
routing and evals, memory contradiction detection, router failover, and
the demo backend (validation, rate limiting, CORS,
verification-failure 503).
Tests must pass before a pull request, and major new functionality must
come with tests for it.

## Lint and static analysis

```bash
source .venv/bin/activate
pip install ruff bandit   # dev tools only — not in requirements.txt,
                          # not shipped in the Docker image
ruff check .              # lint config lives in pyproject.toml
bandit -r demo provider router
PYTHONWARNINGS=error::ResourceWarning python -m unittest discover -s tests
```

All three run in CI on every push and pull request (see
`.github/workflows/tests.yml`). The suite must be warning-clean:
`ResourceWarning` is an error in CI, so an unclosed socket or file
fails the run. Known exception: importing `llama_cpp` leaks a
`/dev/null` handle inside that library — `provider/server.py` imports
it lazily in `Provider.__init__` so the leak never appears in the test
path (and `main()` still fails fast at startup if llama.cpp is
missing).

## The fingerprint canary is build-sensitive

The fingerprint check greedy-decodes a fixed canary prompt and compares
the output hash to the manifest. **The same weights and the same code
can give different greedy completions on different builds/CPUs** —
the canary fingerprint was observed to differ between a local build and
the Render build. So:

- Any change to model loading, prompting, decoding, or build flags
  (llama.cpp version, compiler flags, thread count, context size)
  **must re-verify the canary** against the live backend's published
  hash (`GET /v1/demo/health` → each model's `fingerprint`) before
  the change ships.
- If the fingerprint changes, update the registry
  (`router/providers.json`) and the website's Registry section to the
  new live value — never hard-code a hash from a different build.
- A provider whose fingerprint does not match its manifest is
  rejected by the router; that is the system working, not a bug.

## Pull requests

- Keep the router OpenAI-compatible (`/v1/chat/completions`, `/v1/models`).
- Keep the voucher format backwards compatible, or bump its version string.
- No external inference APIs, no tokens, no admin keys. If a change needs
  trust, it needs a verification mechanism, not a promise.
- Update the README's comparison table when a documented limitation changes.

## Good first issues

Labelled `good first issue` on GitHub. Small, scoped, each with a
test to write first. The three hard cores (`meridian/tab.py`,
`meridian/routing.py` + `evals.py`, `meridian/memory.py`) are the
best places to make a real mark — settlement, routing quality, and
memory correctness are where this project lives or dies.

Rules that never bend: honest negatives stay in the docs, no
claiming on-chain settlement exists until it does, no personal
info in code or commits, tests green before merge.
