# Meridian live demo backend

The server behind the **"Try it live"** panel on the Meridian
website. It loads the real GGUF models from local disk (llama.cpp on
CPU) and answers visitor questions — no canned answers, no mock, no
external inference API anywhere in the path.

Every request is verified before it is answered, with the same four
gates the router uses: weights SHA-256 matches the registry, the
oath holds (`upstream: null`, `inference: local-llama.cpp-cpu`), the
canary fingerprint reproduces greedily, and only then is the road
opened. If any gate fails the server answers 503 with
`verified: false` and serves no answer.

## Endpoints

```
GET  /v1/demo/health
     {"ok": true, "models": [{"model_id": "qwen2.5-0.5b",
       "verified": true, "weights_sha256": "74a4da8c…",
       "price_in": 200, "price_out": 500}, ...],
      "requests_served": 12}

POST /v1/demo/chat
     {"prompt": "What is the capital of France? Answer in one word.",
      "model": "qwen2.5-0.5b", "max_tokens": 32}
     -> {"answer": "Paris", "model": "qwen2.5-0.5b", "verified": true,
         "gates": {"weights_sha256_match": true, "oath_ok": true,
                   "fingerprint_match": true, "verified": true},
         "fingerprint": "…", "weights_sha256": "74a4da8c…",
         "cost_micro_usd": 1, "latency_ms": 2341,
         "prompt_tokens": 14, "completion_tokens": 1,
         "price_in": 200, "price_out": 500, "max_tokens": 32}
```

Limits, by design: prompt max 500 characters, output max 64 tokens
(clamped, not rejected), greedy decoding (temperature 0), 10
requests/minute per IP (429 after that), CORS open to any origin.
No API keys, no auth, no payments, no persistence — prompts are
never logged or stored; only a request counter is kept. Cost uses
the router's own ceiling arithmetic at the cheapest published price
for the model (the `:cheap` road).

## Run it locally

```bash
# from the repo root; models already in models/ (see main README)
.venv/bin/python demo/server.py --port 8181

# health + a real question
curl -s localhost:8181/v1/demo/health | python3 -m json.tool
curl -s localhost:8181/v1/demo/chat -H 'Content-Type: application/json' -d '{
  "prompt": "What is the capital of France? Answer in one word.",
  "model": "qwen2.5-0.5b", "max_tokens": 32}' | python3 -m json.tool

# only the SmolLM2 model, or a different port / rate limit
.venv/bin/python demo/server.py --port 8182 --model2 "" \
    --model models/smollm2-360m-instruct-q8_0.gguf --model-id smollm2-360m
DEMO_RATE_LIMIT=30 .venv/bin/python demo/server.py --port 8181
```

Environment variables: `MODEL_PATH`, `MODEL_ID`, `MODEL_PATH_2`,
`MODEL_ID_2`, `DEMO_HOST` (default 127.0.0.1), `DEMO_PORT` (default
8181; `PORT` also honoured, as set by Hugging Face Spaces),
`DEMO_RATE_LIMIT` (default 10).

## Run it in Docker

```bash
docker build -t meridian-demo -f demo/Dockerfile .
docker run --rm -p 8181:8181 meridian-demo
curl -s localhost:8181/v1/demo/health
```

The build downloads both GGUFs from Hugging Face and verifies their
SHA-256 against the registry hashes before accepting the image, so a
bad or swapped download fails the build instead of serving silently.

## Deploy it

**Hugging Face Spaces (Docker SDK, free CPU tier)** — the simplest
free host for this:

1. Create a Space with SDK "Docker" (blank template).
2. Push this repo's `demo/Dockerfile` plus `provider/`, `router/`,
   `demo/` and `requirements.txt` as the Space files (the Dockerfile
   fetches the models at build time — do not upload the GGUFs).
3. The Space sets `$PORT`; the Dockerfile's `CMD` already honours
   it. Wait out the build (llama-cpp-python compiles from source,
   ~10 minutes; model download ~880 MB) and the first start (model
   load, ~30–60 s).
4. Take the Space URL (`https://<user>-meridian-demo.hf.space`) and
   paste it into `website/index.html` as `DEMO_API_URL`, then
   redeploy the site.

**Any VPS with Docker:**

```bash
docker build -t meridian-demo -f demo/Dockerfile .
docker run -d --restart unless-stopped -p 8181:8181 \
    --memory 2g --cpus 2 meridian-demo
```

Put it behind a reverse proxy with TLS (Caddy/Nginx) if the site is
served over HTTPS — browsers block a plain-`http://` API call from
an `https://` page.

## Limits (honest)

- **Cold start:** model load is ~30–60 s for both models; a host
  that kills slow starters (or a free tier that sleeps) will look
  down until the load finishes. Health only answers once models
  are loaded.
- **CPU latency:** ~5–20 tokens/second per model on a plain VM, so
  a 32-token answer takes roughly 2–6 s plus ~1 s for the per-request
  canary re-run. The `latency_ms` in each response is the real
  number, not an estimate.
- **Memory:** ~1 GB RAM for both models loaded (weights ~880 MB
  plus context). Give the container at least 2 GB.
- **Throughput:** one model answers one request at a time (the
  llama.cpp lock); concurrent visitors queue. Two models can answer
  in parallel, one per model. This is a demo, not a fleet.
- **Verification window:** the fingerprint proves the claimed
  weights were running at check time; the demo re-runs the canary
  on every request, so the window is one request, not 120 s.
