# Meridian v0.1.0 — release notes (draft, not yet cut)

## What Meridian is

Meridian is a peer-to-peer AI inference network that actually runs
models locally. A local OpenAI-compatible router sends each request to
a provider machine running a real GGUF model on its own CPU via
llama.cpp, and pays per answer with signed Ed25519 running-total
vouchers. There is no external inference API anywhere in the path, no
API key, no token, no admin, and no protocol fee. Before routing, the
router verifies each provider two ways: it checks the provider's
published weights SHA-256, and it runs a live fingerprint canary —
greedy-decoding a fixed prompt and comparing the output hash — so a
reseller forwarding to someone else's API cannot fake being a real
provider. Meridian was built as a direct answer to Orrery
(orrerynode.com), whose design it borrows and whose deployment it
fixes: Orrery's only live provider resells OpenRouter at a markup.

## What's in this release

- **Local GGUF inference on CPU** — providers run Qwen2.5-0.5B and
  SmolLM2-360M via llama.cpp, with a manifest endpoint publishing
  weights SHA-256 and prices (`provider/server.py`).
- **Router with weights + fingerprint verification** — the router
  fetches each provider's manifest, runs the canary check, rejects any
  provider declaring an `upstream`, and fails over to the next verified
  provider if one dies mid-run (`router/server.py`).
- **Ed25519 voucher micropayments** — canonical signed vouchers with a
  usage hash chain and a local ledger; the router's session key is
  generated fresh on every start (`router/voucher.py`).
- **Live demo backend** — a public server that loads the real models
  and answers visitor questions only after all four verification gates
  pass, otherwise HTTP 503 (`demo/server.py`, Docker image with
  SHA-256-verified model downloads).
- **Website** — the Meridian site with a "Try it live" panel wired to
  the demo backend, a "Watch it work" walkthrough, a reseller
  detector, the Oracle's Trial game, a live pulse strip, and a public
  weights registry.
- **Tests** — 22 unit tests covering vouchers, verification, failover,
  and the demo backend; CI workflow (`.github/workflows/tests.yml`)
  runs them on every push and pull request.
- MIT licensed.

## Known limitations

- **Single-model demo on Render free tier.** The live demo backend
  runs on Render's free plan: it sleeps after 15 minutes idle, so the
  first request after a pause takes ~30–60 seconds while the model
  loads. Later requests answer in ~1 second.
- **Canary fingerprint is build-sensitive.** The same weights and the
  same code can produce different greedy completions on different
  builds/CPUs (observed between the local build and the Render build).
  A fingerprint only proves the weights on a given build.
- **Prototype, not a production network.** One maintainer, no
  multi-provider network yet — the shipped registry has three local
  providers (two models) for development. No hardware attestation;
  Meridian does not claim enclave privacy it cannot verify.
- **No release history before this one** — v0.1.0 is the first release.
