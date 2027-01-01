# Meridian — receipt for a deployed Solana program

[![tests](https://github.com/meridian-network-33/meridian/actions/workflows/tests.yml/badge.svg)](https://github.com/meridian-network-33/meridian/actions/workflows/tests.yml) [![validator](https://github.com/meridian-network-33/meridian/actions/workflows/validator.yml/badge.svg)](https://github.com/meridian-network-33/meridian/actions/workflows/validator.yml) [![release](https://img.shields.io/github/v/release/meridian-network-33/meridian)](https://github.com/meridian-network-33/meridian/releases) [![license: MIT](https://img.shields.io/github/license/meridian-network-33/meridian)](LICENSE) [![python 3.12](https://img.shields.io/badge/python-3.12-blue)](.github/workflows/tests.yml) [![Lean 4 models](https://img.shields.io/badge/Lean%204-models-blueviolet)](proof/Memo.lean) [![stars](https://img.shields.io/github/stars/meridian-network-33/meridian?style=social)](https://github.com/meridian-network-33/meridian/stargazers)

**Live site: https://meridian-slm-e395.vercel.app/**

Meridian issues a receipt for a deployed Solana program. The receipt binds
the program ID, the deployed ELF hash, upgrade authority, account layout
and the invariants checked against the real bytes. Upgrade the program and
the receipt goes stale. That is the product. The checks below support it.
Status labels are meant literally. Code lives under `proof/`; the UI calls it the Proof seat.

## Try it in two minutes

Verify a checked-in receipt against the live chain. This re-reads the
program over public RPC and reports `fresh` only if the deployed bytes,
upgrade authority, metadata pins, and authority leg still match:

```bash
git clone https://github.com/meridian-network-33/meridian
cd meridian
python3 proof/receipt.py --verify proof/receipts/squads-v4-2026-12-26.json
```

Issue a receipt for any deployed program (read-only RPC, nothing signed
or sent):

```bash
python3 proof/receipt.py <program-id> --out receipt.json --summary receipt.md
```

Run the test suite (1541 tests):

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests
```

Receipts checked in so far: Memo, SPL Token, Associated Token,
Program Metadata, SPL Token-2022, Squads v4, Address Lookup Table, SPL
Governance, Jupiter Aggregator v6, Metaplex Token Metadata, Orca
Whirlpool, Raydium AMM v4, Meteora DLMM, and Kamino Lend. See
[`proof/receipts/`](proof/receipts/). Each one states what was checked,
what was exercised, and what remains unchecked. None is an audit.

If a receipt that goes stale when the deployed program changes is
useful to you, a star helps other Solana devs find it. Issues and
small verified pull requests are welcome; see
[`CONTRIBUTING.md`](CONTRIBUTING.md) and the `good first issue` label.

## Badge, trial, CI

Every checked-in receipt has a live badge, re-verified daily
against the chain. Fresh is green, stale is red, a verification
error is grey `unknown`, never stale:

[![Meridian receipt](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/meridian-network-33/meridian/main/badges/squads-v4.json)](https://github.com/meridian-network-33/meridian)

Want one for your program? [Free receipt trial](docs/receipt-trial.md):
open an issue with the program ID and cluster, get the receipt,
summary, badge snippet, and CI workflow back. The
[receipt-verify Action](docs/action.md) fails your build when an
upgrade outruns the receipt; read-only RPC, nothing signed.

Intake is regex-based. It scans Anchor/Rust source for patterns such as
`checked_add`, `has_one = authority`, `seeds =`, and `invoke`, then drafts
candidate invariants. A pattern hit is not a finding. A reviewer still has
to decide whether the invariant holds, whether it matters, and how it should
be modeled.

Approved invariants can be encoded in Lean. Current models cover a vault
(`proof/Vault.lean`), voucher settlement (`proof/Settlement.lean`), and
quantum-migration arithmetic (`proof/Qday.lean`). `proofseat.py audit` scans
for `sorry`, `axiom`, `unsafe`, `admit`, and `native_decide`. It also runs
Lean when a toolchain is installed. Kernel checking validates the model as
written. It does not establish that deployed sBPF implements the model.

Differential tests compare a Python mirror of the vault model with a
separate ledger implementation. The default run uses 4,000 generated
deposit/withdraw sequences. If the outputs differ, the shrinker deletes
operations while the mismatch remains. Agreement is test evidence, not an
equivalence proof.

Other implemented components:

- **Account harness** (`proof/harness.py`): signer, PDA/account
  substitution, owner, and over-share checks against local account
  state. No sBPF execution.
- **Bytecode pinning** (`proof/chain.py`): reads the Program and
  ProgramData accounts over JSON-RPC, extracts the ELF bytes,
  computes SHA-256, and compares the digest with a report value.
  Match or `MISMATCH`. The hash identifies bytes; it does not connect
  those bytes to a Lean model.
- **Quantum-migration checks** (`proof/qday.py`): upgrade-authority
  reads, ML-DSA-44 witness-size arithmetic, transaction-cap checks,
  duplicate-key handling in a convex cost model, and a two-epoch
  signer threshold check. Caps are labeled live, target, or draft.
- **Checker receipts** (`proof/quorum.py`, `proof/bounty.py`):
  signed receipts grouped by distinct public keys, dissent retained
  in the output, bounty release gated on an accepted quorum bundle.
  Distinct keys do not prove distinct operators.

- **IDL intake** (`proof/idl.py`): drafts invariants from Anchor IDL
  accounts, signer/writable flags, PDA seeds, and argument types.
  Writable accounts with no signer are warned on. Drafts only.
- **Non-vacuity** (`proof/vacuity.py`): bounded search for a reachable
  satisfying state and a reachable violating state. Trivially-true and
  unsatisfiable statements are flagged. Bounded absence is not proof.
- **Receipt staleness** (`proof/attestation.py`): receipts bind program
  id, ELF SHA-256, upgrade authority, and statement hash. Changed ELF
  or authority makes the receipt stale.
- **Bug corpus** (`proof/corpus.py`): signer, owner, PDA seed, CPI
  target, and amount-wrap cases. Buggy model must violate the
  invariant; fixed model must reject generated attacks.

- **Transaction wire parser** (`proof/txwire.py`): structural parse of
  legacy/v0 and v1 (0x81) / v2 (0x82, typed signature rows)
  transactions. Bounds, index, trailing-byte, and config-mask
  checks; unset v1/v2 compute limit flagged (default is 0).
  Signatures are not verified.
- **CPI authority reach** (`proof/cpireach.py`): lexical scan for
  CPI sites, target pinning, PDA-signed calls, and token/authority
  operations a lamport bound does not cover. Snapshot comparison
  fails on token or authority-field changes.
- **PQ authority binding** (`proof/pqbind.py`): a post-quantum
  second lock must bind program, authority, action, payload hash,
  nonce, and expiry; missing fields fail. Cargo profile check
  flags overflow-checks in non-dev profiles of verifier crates.
- **Native layout intake** (`proof/layout.py`): repr(C) struct
  offsets, padding, and a layout hash. Receipts can bind the
  layout hash; a changed layout makes the receipt stale.
- **Artifact drift gate** (`proof/prcheck.py`): generated files
  checked against the checked-in copy in manifest order, failure
  carries a capped unified diff and the regeneration command.

Current limits: local validator execution runs on a real Agave
solana-test-validator (4.4.2) in CI on a GitHub-hosted runner
(`.github/workflows/validator.yml`, receipt uploaded as an artifact),
because the build VM blocks Agave (io_uring assert on Agave >= 3.1,
UDP blocked for TPU forwarding). Surfpool offline (LiteSVM-based,
not Agave consensus) is the local default in the same module. One
validator node, no mainnet state.
Authorities stored inside program state are not
inventoried. The settlement program is compiled to sBPF, deployed to a
local validator only, and token escrow transfer is not wired; it is
not deployed on mainnet. The 0.25 USDC check price is a test
value; payment is closed. This is not an audit.

Earlier Brain, Team, and local-inference code remains in the repo. Current
work is the Solana checking code under `proof/`. Deployed site source:
[`website/live/`](website/live/).

## Earlier components


- **Voucher tab settlement** (`meridian/tab.py`) — prepaid tabs,
  Ed25519-signed receipts in a hash chain, replay-safe settle and
  refund. Honest scope: off-chain core; the on-chain settlement
  program is **not deployed yet**.
- **Provider routing + evals** (`meridian/routing.py`,
  `meridian/evals.py`, `evals/`) — each seat routed by measured
  quality/cost/latency; quality comes from an offline eval harness,
  not vibes. Reviewer is never the coder's model.
- **Memory that checks itself** (`meridian/memory.py`) — wiki
  claims extracted into a graph; pages that contradict each other
  get flagged with citations.

Runtime execution (`proof/validator.py`): LiteSVM execution with account serialization and CPI; LiteSVM is not a validator. Local validator (`proof/test_validator.py`): checked-in settlement ELF deployed through the upgradeable loader, open/settle executed as signed transactions with an over-cap refusal, deployed ELF hash and upgrade authority read back over RPC and tied to the checked-in ELF; then a lifecycle leg upgrades to a same-length variant ELF (one log-string byte, standing in for a new build), executes the upgraded bytes, rotates the upgrade authority, and sets it to none, with real receipts issued and verified inside the lifecycle at confirmed commitment: fresh after deploy, stale after the upgrade, fresh on reissue, stale after authority rotation, fresh and immutable after set-authority-none, and a further upgrade attempt signed by the original deployer rejected by the loader with the deployed bytes unchanged; before the upgrade, wrong-authority upgrade and set-authority attempts, an unsigned SetAuthorityChecked rotation, and an upgrade from a buffer written under another authority are all refused with bytes, authority, and the first receipt unchanged, rotation itself uses SetAuthorityChecked, ExtendProgram and Close (ProgramData and buffer, plus a wrong-authority close refusal) run on a throwaway program, and per-transaction slot, fee, compute units, and log tail are captured from getTransaction where the backend provides them (Surfpool locally, Agave in CI); the pinned real Memo ELF is also preloaded at its canonical ID (genesis preload, not loader deploy, because its sBPF v0 immutable-loader bytes are refused by the upgradeable loader) and executed in 8 signed cases agreeing with the model on outcome and error kind, with RPC readback tying bytecode hash to the pin and a local receipt verifying fresh; pinned SPL Token and Associated Token ELFs are also preloaded at canonical IDs, Token runs the 25-case behavior model as signed validator transactions with account bytes read back after every case, and ATA creation shows CPI depth 2 into SPL Token and System with return data captured, genesis preload wrapping labelled not mainnet loader wrapping; pinned Token-2022 also runs the 25-case model plus a 7-case MintCloseAuthority extension sequence and a Token-2022 ATA leg (170-byte account, ImmutableOwner tail) on the validator; a real lookup table is created, extended, and frozen on the local validator and a versioned (v0) transaction then runs the pinned SPL Token and Memo programs through it, with wrong-authority, post-freeze, and out-of-range-index refusals leaving state unchanged, deactivation/close cooldown not exercised. Verified on a real Agave solana-test-validator 4.4.2 in CI (`.github/workflows/validator.yml`, backend asserted `agave`, receipt artifact uploaded; first green run 2026-12-24), because the build VM blocks Agave (io_uring/UDP). Surfpool offline is the local default and is LiteSVM-based, not Agave consensus. Compiled program (`proof/compiled_program.py`): the Rust settlement program built with cargo-build-sbf (checked-in ELF, hash pinned in `proof/settlement-program/README.md`) executed in LiteSVM through createAccount/open/settle/close with over-cap, replay, closed, and missing-signer refusals; it moves no lamports or tokens. Bytecode differential (`proof/bridge.py`): model vs ELF bytes, receipt with proved/exercised/unchecked. LiteSVM differential (`proof/litesvm_bridge.py`, `proofseat.py bridge --runtime litesvm`): same check executed by LiteSVM, agree/diverge/inconclusive, divergence shrunk, runtime coverage plus interpreter coverage from the in-repo sBPF interpreter (`proof/sbpf.py` load_program/run_program: relocations, region memory, internal calls, named faults), proved empty. Program receipts (`proof/receipts/`): Memo program pinned; Memo bridge (`proof/Memo.lean`, `proof/memo_bridge.py`): Lean model of the acceptance rule (every account a signer, instruction data strict UTF-8), theorems kernel-checked about the model, Python mirror differentially agreed with the pinned deployed ELF in LiteSVM on 256 generated + 23 curated inputs with no divergence, plus a 14-case signer-set matrix (zero, one, duplicate and two signers; unsigned first, second and extra; valid and invalid memo each) agreeing 14/14, with signer grouping/order/duplication and ASCII-prefix transparency proved in the model; three-way model vs in-repo interpreter vs LiteSVM agreed 101/101 on outcome and error kind with log lines byte for byte, interpreter visiting 2,977/7,024 instructions and 109/666 branch sites both ways (was 2/7,024 before the interpreter actually executed the ELF), entrypoint always-accept/always-reject mutants killed; model-to-ELF equivalence is not proved; a Lean sBPF v0 core semantics for the executed subset now exists (`proof/Sbpf.lean`: instruction/state/step, deterministic step, fuel composition, pc-trace replay soundness, store isolation, frame restore, kernel-checked, standard axioms only), with every executed opcode on the curated Memo path (42 distinct, only sol_log_ reached) decoding inside the subset and interpreter pc traces replaying identically, receipt in `proof/bridge-receipts/sbpf-semantics-2026-12-26.json`; the entrypoint slice is now checked byte by byte in Lean: decode classification proved exact, the first 512 relocated slots (502 instruction starts, 0 unsupported) kernel-decided against the field-exact decode, a restriction lemma proved for programs agreeing at visited pcs, error-kind outcomes stated and proved in the Memo model, and decode mutants rejected 502/502 on opcode flips; whole-program equivalence and semantics agreement with Agave remain unproved; the whole Memo text is now packed into Lean and kernel-decided all-supported with exact kind census over 7,024 instruction starts, and one unsigned-account execution kernel-decides to the interpreter 565-pc trace and MissingRequiredSignature outcome, other paths exercised not kernel-decided; signed valid and signed invalid Memo executions are now kernel-decided in chunks against interpreter traces (14,956 and 13,921 steps), whole-program equivalence still not proved. SPL Token pinned plus 22 model-checked instruction cases in LiteSVM on the pinned bytes at issue (the behavior model now runs 25 cases including freeze/thaw and supply-conservation invariants); SPL Token-2022 pinned (1,382,016-byte ELF, live upgrade authority named, canonical metadata absences pinned) with a behavior receipt carrying 25/25 base-instruction cases model-checked in LiteSVM on the pinned bytes, mint/transfer/burn/freeze/thaw sampled, supply conservation checked after every case, extensions unchecked, not an audit; clearing a delegate zeroes the whole slot on Token-2022 where SPL Token leaves stale pubkey bytes, and the model predicts each byte for byte. Squads v4 pinned (1,470,416-byte ELF, no upgrade authority); Address Lookup Table pinned as the seventh receipt (170,144-byte ELF, no upgrade authority, behavior unchecked); SPL Governance pinned as the eighth (1,319,856-byte ELF, off-curve PDA authority, behavior unchecked, verified fresh after issue), the first receipt whose verified build record names the current deployment slot exactly, with no rebuild run or source correspondence claimed; a redeploy that moves the deployment slot or changes that relation now stales a receipt even under the same authority and record; Jupiter Aggregator v6 is the ninth receipt (2,189,792-byte ELF, live off-curve PDA authority, no verified build record, behavior unchecked), and Associated Token now carries a 16/16 LiteSVM behavior leg with its SPL Token CPI dependency pinned to the checked-in Token receipt; Metaplex Token Metadata is the tenth receipt (793,991-byte ELF, no upgrade authority, behavior unchecked); Orca Whirlpool is the eleventh and Raydium AMM v4 the twelfth (1,406,384-byte ELF, live off-curve PDA authority, no verified build record, behavior unchecked, verified fresh); Meteora DLMM is the thirteenth and Kamino Lend the fourteenth (off-curve PDA authority, verified build record predates current deployment so it does not cover current bytes, behavior unchecked, verified fresh); none is an audit. Receipts also classify the upgrade authority (none / on-curve keypair / off-curve PDA, never labelled multisig) and pin any verified-build record under the authority, with its recorded deploy slot compared to the current deployment: Token-2022 and Program Metadata both carry records from before their current deployments, so those records do not cover the current bytes and the receipts say so; no rebuild is run or claimed. `receipt.py --verify` re-reads the chain and audits the receipt file itself (statement hash, receipt id, cross-field hashes, census and behavior counts); an edited file reports `inconsistent` even when the chain still matches, and the exit code is nonzero unless the verdict is `fresh`. Receipts also pin the canonical Program Metadata accounts (seeds `idl` and `security`, `proof/metadata.py`): data hash, metadata authority, and mutable flag, with absence pinned. That authority can diverge from the upgrade authority, so an IDL change stales the receipt even when the ELF does not move; stored data is hashed, not parsed or followed, and non-canonical third-party metadata is not read. Checked-in example: the Program Metadata program itself, whose canonical IDL is present and mutable under no metadata authority while an upgrade authority exists.

1541 tests: `.venv/bin/python -m unittest discover -s tests`

The honest limits are real — settlement is not on-chain yet, the local models are small, the network is tiny — and closing those gaps is where contributors come in. See [`CONTRIBUTING.md`](CONTRIBUTING.md). Day-by-day build record: [`DEVLOG.md`](DEVLOG.md).

---
## How Meridian differs from Orrery

| Orrery's flaw | Meridian's fix |
|---|---|
| Only provider resells OpenRouter (config points at `openrouter.ai/api/v1`, models are 1:1 renames, 1.5–2.7× markup) | Providers run a real GGUF on local CPU via llama.cpp. No external inference API exists anywhere in the code — `grep -ri openrouter .` returns nothing. Model files live on disk; their SHA-256 is published. |
| No way to tell a reseller from a real provider | **Fingerprint verification.** Before routing, the router fetches the provider's manifest (weights SHA-256) and runs a live canary check: greedy-decode a fixed prompt and compare the output hash to the manifest. A reseller cannot fake this — reproducing the output requires running the weights. A provider that declares any `upstream` is rejected outright. |
| One wallet is admin + upgrade authority + token creator + seed provider; program is upgradeable, so "admin can't add a fee" is only true for the current code | There is no admin, no upgrade authority, no on-chain program in this prototype. The router's session key is generated fresh on every start and can only sign totals for its own channels. Nothing can change the rules under you. |
| $OREY token; buyback-and-burn roadmap with no funding source (the program earns 0%) | No token. Payments are plain micro-USD running totals recorded in a local ledger (`router/ledger.jsonl`). No buyback promises, no tokenomics. |
| Hardware-attestation verifier for the `:private` route unfinished | Meridian doesn't claim enclave privacy it can't verify. The fingerprint check above is the trust mechanism, and it is implemented and tested — not a roadmap item. |
| Network scale at diligence: 12 channels, $0.0167 settled, 1 provider | Three providers ship in this repo, all verifiable — two different models, plus a cheaper duplicate of one so failover is exercised live, not just in tests (kill one mid-run; the router falls through and the ledger records the surviving channel). |

## What you get

```
meridian/
├── provider/server.py     local model server (llama.cpp, OpenAI-compatible)
│                          /v1/chat/completions, /v1/models,
│                          /v1/manifest (weights hash + prices),
│                          /v1/fingerprint (canary proof)
├── router/server.py       verifies providers, routes, signs vouchers
├── router/voucher.py      Ed25519 vouchers + usage hash chain + ledger
├── router/providers.json  the registry: URLs + expected weights hashes
├── demo/server.py         public demo backend (GET /v1/demo/health,
│                          POST /v1/demo/chat) — the website's
│                          "Try it live" panel talks to this
├── demo/Dockerfile        CPU image; downloads the GGUFs at build
│                          time and verifies their SHA-256
├── demo/README.md         local / Docker / Hugging Face Spaces /
│                          VPS deploy guide for the demo backend
├── tests/test_meridian.py unit tests (vouchers, verification, failover)
├── tests/test_demo.py     demo backend tests (validation, rate limit,
│                          CORS, verification-failure 503)
├── models/                GGUF files (git-ignored, downloaded below)
└── README.md
```

### The voucher format (original to Meridian)

A voucher is a canonical UTF-8 string signed with Ed25519:

```
meridian-voucher/1
channel=<channel id>
total_micro_usd=<cumulative integer>
usage=<sha256 hex of the usage chain head>
issued=<unix seconds>
```

The usage chain binds each voucher to the work it pays for:
`h0 = sha256("meridian-usage/1")`,
`hn = sha256(h(n-1) || "<channel>|<model>|<in>|<out>|<cost>")`.
This maps directly to on-chain settlement later: a program holding
channel deposits only needs to check
`ed25519_verify(session_key, message, signature)` — the message
format is already chain-ready.

## Run it

```bash
# 1. environment (Python 3.12)
python3 -m venv .venv && .venv/bin/pip install llama-cpp-python cryptography

# 2. models (small, CPU-friendly; ~2.0 GB total)
cd models
curl -LO https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf
curl -LO https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf
curl -LO "https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF/resolve/main/smollm2-360m-instruct-q8_0.gguf?download=true"
cd ..

# 3. four providers (three models; SmolLM2 runs twice at different
#    prices so :cheap routing and failover are both real)
.venv/bin/python provider/server.py --model models/qwen2.5-0.5b-instruct-q4_k_m.gguf \
    --model-id qwen2.5-0.5b --port 8101 --price-in 200 --price-out 500 &
.venv/bin/python provider/server.py --model models/qwen2.5-1.5b-instruct-q4_k_m.gguf \
    --model-id qwen2.5-1.5b --port 8104 --price-in 400 --price-out 1000 &
.venv/bin/python provider/server.py --model models/smollm2-360m-instruct-q8_0.gguf \
    --model-id smollm2-360m --port 8102 --price-in 120 --price-out 300 &
.venv/bin/python provider/server.py --model models/smollm2-360m-instruct-q8_0.gguf \
    --model-id smollm2-360m --port 8103 --price-in 100 --price-out 250 &
# (or just run ./start.sh — it starts all four providers + router)

# 4. router (verifies all four providers at startup)
.venv/bin/python router/server.py --port 7171 --providers router/providers.json

# 5. ask it something (in another terminal)
curl -s http://127.0.0.1:7171/v1/chat/completions -H 'Content-Type: application/json' -d '{
  "model": "qwen2.5-0.5b",
  "messages": [{"role": "user", "content": "What is the capital of France? Answer in one word."}],
  "max_tokens": 32, "temperature": 0
}'
# cheapest route: "model": "smollm2-360m:cheap" (or qwen2.5-0.5b:cheap)

# 6. check verification + ledger
curl -s http://127.0.0.1:7171/v1/manifests | python3 -m json.tool
curl -s http://127.0.0.1:7171/v1/ledger | python3 -m json.tool
```

## Live demo backend

`demo/server.py` is the server behind the website's **"Try it
live"** panel. It loads the same two GGUFs, verifies them on every
request (weights SHA-256, oath, canary fingerprint — see
`demo/README.md`), and only then answers greedily. No canned
answers, no mock, no external inference API. Rate-limited to 10
requests/minute per IP; prompts are never logged or stored.

```bash
.venv/bin/python demo/server.py --port 8181
curl -s localhost:8181/v1/demo/health
curl -s localhost:8181/v1/demo/chat -H 'Content-Type: application/json' -d '{
  "prompt": "What is the capital of France? Answer in one word.",
  "model": "qwen2.5-0.5b", "max_tokens": 32}'
```

To put the panel live: deploy the backend (Docker image in
`demo/Dockerfile`, or Hugging Face Spaces — see `demo/README.md`),
then set `DEMO_API_URL` at the top of the website's script to the
backend URL and redeploy the site. Until then the panel shows a
"not connected yet" state and Run stays disabled.

## Verify no OpenRouter is involved

```bash
grep -ri "openrouter\|OPENROUTER" provider/ router/ tests/
# -> no matches (the string appears in this README only, in the
#    comparison table explaining what Meridian does NOT do)

# no API keys in the environment of any running process:
for p in $(pgrep -f "provider/server.py|router/server.py"); do
  echo "== $p =="; tr '\0' '\n' < /proc/$p/environ | grep -v JARVIS_TRACE_CONTEXT \
    | grep -iE "API_KEY|OPENROUTER|OPENAI|ANTHROPIC" || echo "no keys"
done

# the weights are the files on disk — compare the manifest hash:
sha256sum models/*.gguf
curl -s http://127.0.0.1:8101/v1/manifest | python3 -c "import json,sys; print(json.load(sys.stdin)['weights_sha256'])"
# the two hashes must match, and the fingerprint endpoint must agree:
curl -s -X POST http://127.0.0.1:8101/v1/fingerprint | python3 -m json.tool
```

## Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Covers: voucher sign/verify + tamper detection, usage-chain binding,
cost math, manifest hash rejection, fingerprint mismatch rejection,
reseller (upstream-declaring) rejection, and router failover from a
dead provider to a live one. No model or network needed.

## Limitations (honest)

- CPU inference of 0.5B models is slow-ish (~5–20 tok/s per provider
  on this VM) and the models are small — answers are short and
  simple. That is the price of *provably local* on a plain VM.
- The ledger is local JSONL, not on-chain settlement. The voucher
  format is designed so a future Solana program can accept it
  unchanged; that program does not exist yet, and Meridian does not
  pretend otherwise.
- Fingerprint verification proves the provider runs the claimed
  weights *at check time*. A provider could in principle swap
  weights between checks; re-verification runs every 120 seconds to
  bound that window.
- No enclave/private route: Meridian makes no privacy claim it
  cannot verify.

## Declaration map, budgets, trust ledger

`proof/budget.py`, CLI: `proofseat.py spec <idl.json>`, `pqscan <source>`, `diffcorpus`. Example inputs in `proof/examples/` (vault IDL + Rust source). CU and wire figures are static estimates, labelled as such; PQ sizes are published parameters. Receipts name what was not proved.

Proof gate: `python3 proof/prcheck.py proof/examples/gate.json` exits 1 on stale receipts or vacuous invariants; wired as a pull-request GitHub Action. sBPF interpreter: `proof/proofseat.py run-elf <file>` executes ELF instruction bytes, not a validator run.

## Receipt fields

Every field in a receipt JSON file is explained in the [receipt JSON field glossary](docs/receipt-fields.md). For how versioned (`v0`) transactions resolve Address Lookup Tables into account lists and how lookup errors map to verdicts, see the [v0 transaction account lookups explainer](docs/v0-lookups.md).


## Contributors

- [@zaiduuxd](https://github.com/zaiduuxd) — receipt JSON field glossary ([#17](https://github.com/meridian-network-33/meridian/pull/17))

