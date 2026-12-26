# Meridian — Daily Devotion log

Meridian is built every day now, in public. Newest first. Each entry is one
shipped, verified change — no roadmaps, no promises.

## 2026-12-26 — All three tracks: real receipt verdicts, interpreter executes, authority leg
- Validator/BPF: commitment threaded through receipt/metadata/
  authority reads, so the lifecycle now issues and verifies
  real receipts inside the run at confirmed commitment: fresh
  after deploy, stale after upgrade, fresh on reissue, stale
  after authority rotation, fresh with authority none after
  set-authority-none. A further upgrade signed by the original
  deployer is rejected by the loader and the deployed bytes are
  unchanged. Settlement ELF asserted sBPF v3 from e_flags.
  Verified locally on Surfpool (LiteSVM-based, not Agave
  consensus); Agave CI asserts the same verdict sequence.
  Settlement still moves no lamports/tokens, deploy needs
  owner's word.
- Bytecode-to-model bridge: the in-repo sBPF interpreter now
  actually executes the pinned Memo ELF (relocations, region
  memory, internal calls, named faults) instead of exiting in
  2 steps. Three-way model vs interpreter vs LiteSVM: 101/101
  agree on outcome and error kind, log lines byte for byte,
  interpreter visiting 2,977/7,024 instructions (42.38%) and
  109/666 branch sites both ways, up from 2/7,024. Entrypoint
  always-accept/always-reject mutants killed, labelled as
  entrypoint mutants. New Lean theorems on invalid-data
  rejection kernel-checked. Proved is model-only;
  model-to-ELF equivalence still needs formal sBPF semantics.
  Receipt `proof/bridge-receipts/memo-bridge-2026-12-26.json`.
- Real-program receipt: authority leg. Receipts classify the
  upgrade authority (none / on-curve keypair / off-curve PDA,
  never labelled multisig) and pin any verified-build record
  under it, comparing its recorded deploy slot to the current
  deployment. Token-2022 and Program Metadata reissued
  2026-12-26: both authorities are off-curve PDAs and both
  verified-build records predate the current deployments, so
  they do not cover the current bytes; the receipts say so and
  no rebuild is claimed. Sixth program receipted: Squads v4,
  1,470,416-byte ELF, no upgrade authority, behavior
  unchecked. Token-2022 receipt verified fresh live after
  issue. 350 tests.

## 2026-12-25 — All three tracks: lifecycle, signer matrix, Token-2022
- Validator/BPF: `proof/test_validator.py` lifecycle leg. After
  deploy/execute/receipt read, the program is upgraded through
  the loader to a same-length variant ELF (one log-string byte
  changed, standing in for a new build, labelled as such), the
  upgraded bytes execute (fresh channel open), the upgrade
  authority rotates to a fresh key, then is set to none. Each
  transition is read back over RPC: first receipt's ELF pin
  mismatches after upgrade, authority pin mismatches after
  rotation, program ends immutable. Verified locally on
  Surfpool (LiteSVM-based, not Agave consensus); the Agave CI
  job asserts the same lifecycle fields. Remaining: settlement
  still moves no lamports/tokens, deploy needs owner's word.
- Bytecode-to-model bridge: Memo signer-set leg. New Lean
  theorems (kernel-checked): signer grouping/order/duplication
  cannot change the verdict, ASCII prefixes are transparent to
  the UTF-8 verdict, a lone multi-byte lead byte rejects.
  Signer-set matrix against the pinned deployed Memo ELF in
  LiteSVM: 14/14 agree (zero, one, duplicate and two signers;
  unsigned first, second and extra; valid and invalid memo
  each), on top of 256 generated + 23 curated with no
  divergence. Receipt `proof/bridge-receipts/
  memo-bridge-2026-12-25.json`. Proved is model-only;
  model-to-ELF equivalence still needs formal sBPF semantics.
- Real-program receipt: fifth receipt, SPL Token-2022
  `TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb`, upgradeable
  with live upgrade authority
  `AeLmXCbPaQHGWRLr2saFsEVfmMNuKnxRAbWCT9P5twgz`,
  1,382,016-byte ELF sha256 `15a2e615...`, canonical IDL and
  security absences pinned, verified fresh live after issue.
  Behavior unchecked, mint extension config not read, not an
  audit. 317 tests.

## 2026-12-24 — Canonical metadata pin on receipts
- `proof/metadata.py`: receipts now pin the canonical Program
  Metadata accounts (seeds "idl" and "security") at their derived
  PDA: existence, data sha256, metadata authority, mutable flag,
  encoding/compression/format/data source. That authority can
  diverge from the upgrade authority, so an IDL change stales
  the receipt even when the ELF and upgrade authority do not
  move; absence is pinned, so an IDL appearing later stales it
  too. PDA derivation cross-checked against @solana/kit. Stored
  data is hashed, not parsed, decompressed, or followed to a URL
  or external account; non-canonical third-party metadata is not
  read. Audit re-derives each pin address; receipts issued
  before the leg verify on bytes and authority only and say so.
  New checked-in receipt: the Program Metadata program itself,
  canonical IDL present and mutable under no metadata authority
  while an upgrade authority exists, no canonical security
  account. Verified fresh live; SPL Token receipt still fresh.
  302 tests.
- Next: real test-validator run, full bridge proof, deeper
  receipts; settlement deploy only on owner's word.

## 2026-12-23 — Receipt verify audits the file itself
- `proof/receipt.py`: `audit_receipt()` recomputes statement hash
  and attestation receipt_id, cross-checks program id / ELF hash /
  authority everywhere they repeat (attestation, tie legs,
  inventory, behavior leg), and re-adds census op mix and behavior
  case counts. `--verify` now returns one verdict: fresh / stale /
  inconsistent, inconsistent taking precedence — an edited receipt
  fails even when the chain still matches the pinned hash. Exit
  code nonzero unless fresh. Self-consistency only; the live
  re-read still ties it to the chain. Both checked-in receipts
  audit consistent; SPL Token receipt verified fresh live.
  290 tests.

## 2026-12-22 — Measured compute benchmarks (queue 32)
- `proof/cubench.py`: interpreter trace is metered. Steps and
  op-class mix measured from executed .text bytes; CU modeled at
  1 per plain instruction; syscalls counted, unpriced, so totals
  containing them are floors. `compare()` puts static estimate
  and measured run side by side, labels on every number, no
  blending. Benchmark loops (sum/mem/mix) report measured steps
  per iteration as a slope over sizes (3/5/8); `regression()`
  flags step growth past tolerance. CLI `proofseat.py cubench
  [file.elf]`. Validator CU still unchecked. 197 tests.
- Next: validator BPF run (28); settlement compile/escrow (30)
  deploy only on owner's word; checker operators (31).

## 2026-12-22 — Solana checker batch: IDL, vacuity, staleness, corpus
- `proof/idl.py`: Anchor IDL intake (current + older layout). Drafts
  signer, PDA-seed, amount, stored-authority, conservation invariants;
  warns on writable accounts with no signer. Drafts only.
- `proof/vacuity.py`: non-vacuity check. Bounded domain search for
  reachable satisfying + violating states; flags trivially-true and
  unsatisfiable invariants. Restricted expression evaluator, no calls.
- `proof/attestation.py`: receipts bind program id + ELF sha256 +
  upgrade authority + statement hash; ELF/authority change = stale.
- `proof/corpus.py`: known-bug regression corpus (missing signer,
  owner, PDA seed, CPI target, amount wrap), buggy vs fixed models
  on generated attacks. Local models, no validator execution.
- CLI: `proofseat.py idl|vacuity|corpus|attest`. 171 tests.

## 2026-12-21 — Technical copy pass
- Rewrote the Solana sections and README lead in implementation
  terms: regex intake, reviewer approval, Lean model scope,
  differential test limits, ProgramData ELF hashing, upgrade
  authority, ML-DSA-44 witness size, and live/target/draft
  transaction caps. Removed slogan copy. Corrected the quantum
  inventory wording: current reads cover upgrade authority;
  authorities in program state remain queued. No behavior change.
  Suite remains 158/158.

## 2026-12-21 — Solana-first homepage
- Owner direction: site keys on Solana. Hero, nav and first
  sections now lead with Proof seat, invariants, differential
  second reading, harness, bytecode tie, quantum/Q-Day readiness,
  checker quorum/bounty, settlement and voucher checks, each
  labelled live / partial / queued. Earlier Brain, Team and
  inference sections demoted to a collapsed archive; code stays
  in repo. Deployed plain-words page source added under
  `website/live/` so git and live site stay in sync. Suite 158/158.

## 2026-12-21 — Day 22 of the daily build
- **Quantum-migration readiness** (`proof/qday.py`,
  `proof/Qday.lean`): owner direction, build it all — the Proof
  seat gains migration arithmetic. Transaction fit when signers
  move to post-quantum keys: one ML-DSA-44 witness is 3,734
  bytes (1,312-byte key + 2,420-byte signature + tag), busting
  the live 1,232-byte cap, fitting the 8,192-byte cap targeted
  Jan 2027; hash-based recovery witnesses near 8,062 bytes need
  a 12,288-byte cap that is a draft, not adopted — every cap
  labelled live / target / draft. Witness bulk priced convexly
  (quadratic in excess 64-byte blocks; a repeated public key
  counts once, proved in Lean), a two-epoch finality bar (same
  signers at least 60% in both epochs; a missing epoch breaks
  the run instead of being skipped), consensus invariant
  templates drafted by intake (dedup, convex bulk, two-epoch
  bar, gap-breaks-chain, register-before-cutover,
  verify-before-lookup, size honesty), and a per-program
  readiness grade from the live inventory: exposed upgrade
  authority, missing backup, missing recovery commitment all
  named in the unchecked column. CLI: `proofseat.py txsize`,
  `proofseat.py readiness <id>`. Eleven new tests in
  `tests/test_proof_qday.py`, suite 153/153, Qday.lean
  kernel-checked, escape audit clean. Honest negatives: native
  post-quantum signing targeted Feb 2027, not protocol-live;
  convex pricing is a model, not an adopted fee schedule;
  finality check is a safety signal only, nothing about
  liveness; fund-moving keys inside program state still
  unchecked (queue 29). Live simplified page gets plain-words
  section 13.

## 2026-12-21 — Day 21 of the daily build
- **Proof seat tied to live bytes** (`proof/chain.py`,
  `proof/harness.py`, `proof/settlement.py`,
  `proof/settlement-program/`, `proof/quorum.py`,
  `proof/bounty.py`): owner direction, build it all — queue
  22–27 shipped as far as they honestly go. 22: vault rules run
  in a local account harness (signer, derived-account, owner and
  over-share checks; 2,000 generated sequences agree with the
  model mirror; wrong-signer / substitute-account / over-share /
  negative / foreign-owned attacks all refused, state unchanged)
  — named a harness, not a validator: no BPF execution, no
  validator binary on this machine, output says so. 23: bytecode
  tie by program id — deployed bytes fetched in slices over
  JSON-RPC, sha256 pinned, match / MISMATCH named; checked live
  Dec 21 on an immutable program (74,800 bytes, sha256
  f520eaf0…, no upgrade authority) and a large upgradeable one
  (2,189,792 bytes, authority CvQZZ23q…, deployed slot
  484256245). 24: quantum inventory from the same read —
  upgrade authority, Ed25519 today, no post-quantum backup
  registered, Feb 2027 target labelled target; fund-moving keys
  inside program state stay unchecked and named. 25: settlement
  program source (native, open/settle/close, account layout
  documented, Lean statement names in comments) plus executable
  mirror; properties hold on 2,000 generated channels, replay
  pays 0, close refunds remainder. Not deployed, not compiled
  with the Solana toolchain here, escrow token transfer not
  wired — all stated in the source. 26: checker quorum — signed
  receipts, majority of distinct keys, dissent and forged
  receipts printed; distinct keys are not distinct operators,
  named. 27: funded bounties on the voucher tab — release only
  on an accepted quorum bundle naming the statement, expiry
  refunds, signed hash-chained receipts; no real money moves.
  Fifteen new tests in `tests/test_proof_chain.py`, suite
  142/142. Live simplified page gets plain-words section 12.

## 2026-12-21 — Day 20 of the daily build
- **The Proof seat** (`proof/`, `website/index.html` #proof): owner
  direction, build it all — the Coding Team gains a seventh chair
  that only checks Solana programs. Intake drafts candidate
  invariants from Anchor/Rust source (arithmetic, authority, PDA
  seeds, CPI targets, pool, margin, quantum readiness) labelled
  draft-only for human approval; approved invariants become a
  small Lean model; the model gets a second reading against an
  independent implementation on generated inputs, disagreements
  shrunk before reporting; output is a three-column report card —
  proved / exercised / unchecked — and never an audit claim.
  Worked example `proof/Vault.lean`: five statements (deposit
  exactness, other owners untouched both ways, over-share refusal,
  pool never grows) plus a non-vacuity witness, kernel-checked
  with Lean 4.37.1 installed today, escape audit clean;
  `proof/proofseat.py` runs audit / second reading (4,000
  sequences, agree) / intake / report / price. One check priced
  as one voucher job: test price 0.25 USDC, SOL equivalent.
  Quantum angle, grounded: Solana signs Ed25519 today, native
  post-quantum signatures targeted Feb 2027, not live at protocol
  level; the seat inventories classical authority/upgrade keys,
  backup-key registration, and rotation rules — targets labelled
  targets. Eleven new tests in `tests/test_proof_seat.py` (suite 127/127).
  Honest negatives: model covers accounting, not on-chain account
  ownership; bytecode not yet tied to model; settlement still
  does not exist, so checks cannot be paid for yet; intake is
  pattern drafting, not analysis. Live simplified page gets
  plain-words section 11. Settlement invariant spec (`proof/Settlement.lean`, kernel-
  checked), checker shrine (`proof/checker.py`: core-only input,
  timeout, resource limits, receipt with statement hash + escape
  audit + verdict) and bounty escrow state machine also shipped
  this run; queue additions below carry what remains.

## 2026-12-21 — Day 19 of the daily build
- **Split the inline scripts** (`website/index.html` +
  `website/assets/js/`, `website/vercel.json`): queue item 18 — all
  15 inline script blocks moved to numbered files in
  `website/assets/js/` (01-pulse … 15-shrine-wizard), same order,
  same points in the page, no inline event handlers and no `eval`
  anywhere, so the CSP drops `script-src 'unsafe-inline'` (and the
  unused jsdelivr allowance) and now reads `script-src 'self'`:
  the browser refuses any script this site did not itself serve,
  injected code included. Tests that read the page's JavaScript now
  go through `tests/page_source.py`, which inlines the external
  files back in order, so they keep checking the exact source a
  browser runs; the registry count test's number-to-words learned
  the teens (116 is "one hundred sixteen", not "ten-six"). Six new
  tests in `tests/test_csp_scripts.py` pin the split, the order,
  `node --check` on every file, and the header — suite 116/116,
  no missing anchors on either page. Honest negative kept in:
  `style-src` still allows `'unsafe-inline'` because both pages
  use inline style attributes — a styling risk, not code
  execution, named on the page as next, not hidden. Deploy note:
  same as Days 15–18 — the live site is the simplified merged
  page, so its six blocks split the same way and the plain-words
  version shipped there as section 10, "This page can't run
  injected code", with the same `script-src 'self'` header in its
  `vercel.json`, via the Vercel connector (project meridian,
  deployment dpl_J5ZkNKwjg9C89ET4EjFJNNsXVz9w READY production),
  verified anonymously on meridian-slm-e395 + meridian-alpha-jet
  (section 10 present, `assets/js/06-shrine.js` serving, no login
  wall). Queue item 18 done; next is item 19, "Scorecard fixes PR"
  — that one needs the owner's explicit go-ahead before any push,
  so the next shippable item is 20, "A second live provider".

## 2026-12-20 — Day 18 of the daily build
- **Run your own shrine wizard** (`website/index.html` #run): queue item
  17 — pick one of the three registered models, a port and a price
  (micro-USD per million tokens, defaults are the registered shrines'
  own from `start.sh`/`providers.json`), and the wizard writes the exact
  copy-paste commands from the repo's real scripts: clone, venv + the two
  dependencies, download only that model from the README's Hugging Face
  URL, `sha256sum -c` it against the Registry weights hash, run
  `provider/server.py`, then prove it (`/v1/manifest`,
  `/v1/fingerprint`) before asking it anything. Bad inputs are clamped,
  never interpolated — an unknown model falls back to SmolLM2, ports and
  prices are bounded integers. Run for real this morning: the emitted
  provider command on :8199 served a manifest with weights `48ab3034…`
  matching the Registry, `/v1/fingerprint` returned `match: true`
  (`aa3de67d…` on this machine's llama.cpp build vs the Registry's
  `612b0f64…` from the Render build — the wizard says so), and it
  answered "Paris" from its own CPU. Six new tests in
  `tests/test_shrine_wizard.py` tie the generated commands to `start.sh`,
  `providers.json` and the README URLs, prove-before-ask ordering, and
  the clamping — suite 110/110, `node --check` clean on all 15 repo
  script blocks and all 6 live-page blocks, no missing anchors on
  either page. Honest negatives kept in: the shrine binds 127.0.0.1
  only, so nobody else can reach it or pay it yet; the price is a
  manifest label until a router routes to it and settlement still does
  not exist; small model, your CPU, slow. Deploy note: same as Days
  15–17 — the live site is the simplified merged page, so the
  plain-words version shipped there as section 09, "Run your own, on
  your own computer", with a working model picker and copy button, via
  the Vercel connector (project meridian), verified anonymously.
  Queue item 17 done; next is item 18, "Split the inline scripts".

## 2026-12-19 — Day 17 of the daily build
- **Deploy-to-Render now verifies** (`website/index.html` #run deploy
  card): queue item 16 — the deploy card no longer ends at the button.
  Paste your new Render URL and the page asks its `/v1/demo/health`,
  then checks every reported model: verified by its own gates, and its
  canary fingerprint equal to the Registry hash (smollm2-360m
  `612b0f64…`, qwen2.5-0.5b `c0aac675…`, qwen2.5-1.5b `1f05f414…`).
  URL input is forgiving (bare host, trailing slash, full health URL
  all normalize); the public demo is prefilled so a pass is one click.
  Checked against the real thing this morning: the public demo's
  health read live Dec 19, 2026 answered ok, smollm2-360m verified,
  canary matching the Registry, 0 requests served. Six new tests in
  `tests/test_deploy_verify.py` run the page's own `deployVerdict` in
  node against that real health shape, an unverified model, a canary
  mismatch, an unregistered model and the URL normalization — suite
  104/104, `node --check` clean on all 14 repo script blocks and all
  5 live-page blocks, no missing anchors on the live page. Honest
  negatives kept in: health is the backend reporting on itself (the
  #prove fingerprint endpoint is the stronger check), a canary
  mismatch can mean a different llama.cpp build rather than a
  reseller and the verdict says which, and a sleeping free service
  can take ~50s to answer — slow is not down, 90s timeout. Deploy
  note: same as Days 15–16 — the live site is the simplified merged
  page, so the plain-words version shipped there as section 08,
  "Run your own, then prove it", with the one-click Render deploy
  link and a working checker, via the Vercel connector (project
  meridian), verified anonymously. Queue item 16 done; next is item
  17, "Run your own shrine wizard".

## 2026-12-18 — Day 16 of the daily build
- **Reseller detector v2** (`website/index.html` #detector): queue item
  15 — the detector now reads the name before the answer. OpenRouter-
  style catalog ids (vendor/model slugs, optional :free/:nitro/:floor/
  :batch/:tee/:exacto routing suffix) and the openrouter.ai host are
  flagged live as you type, before any canary is sent, and an unknown
  catalog id gets a "reseller's shelf label" verdict instead of a bare
  "can't verify". Tested against the known reseller for real: OpenRouter's
  public catalog read live Dec 18, 2026 listed 472 models and every id
  was a vendor/model slug (suffixes seen: :batch x88, :tee x14, :free
  x13); its chat endpoint without a key answered 401, so no canary could
  be run against it without buying in — the name check needs no key,
  which is the point. Six new tests in `tests/test_detector_v2.py` run
  the page's own `resellerFlags` in node against real catalog ids
  (google/gemma-3-4b-it, meta-llama/llama-3.3-70b-instruct,
  scaledown/toolcall-fast:free, deepseek/deepseek-v4.1-flash-1214:batch)
  and bare registry ids (no flag) — suite 98/98, `node --check` clean on
  all 13 repo script blocks and all 4 live-page blocks, no missing
  anchors on the live page. Honest negatives kept in: a catalog flag is
  a warning, not a verdict — OpenRouter is an upfront reseller and an
  honest self-hoster can borrow the naming; the canary hash is the
  proof, and models outside the registry still cannot be fingerprint-
  checked. Deploy note: same as Day 15 — the live site is the simplified
  merged page, so the plain-words version shipped there as section 07,
  "Is it really running that model?", with a working name checker, via
  the Vercel connector (project meridian), verified anonymously.
  Queue item 15 done; next is item 16, "Deploy-to-Render now verifies".

## 2026-12-17 — Day 15 of the daily build
- **The Arena grows** (`website/index.html` #arena): queue item 14 —
  Akash and io.net join the table with the same honest columns, seven
  ways to buy an answer now. Facts checked Dec 17, 2026 against their
  own docs: Akash is a reverse auction (providers bid, lease pays per
  block from ACT escrow; ACT is a USD-pegged, non-transferable credit
  minted by burning AKT, AKT also pays gas; H100 median ~$2.56/hr on
  the Nov 10, 2026 check). io.net rents suppliers' GPUs on Solana and
  sells hosted open models via IO Intelligence; suppliers stake at
  least 200 IO per GPU and are paid in IO; H100 $2.10-$3.50/hr in its
  own guide; card top-ups cost extra, USDC/IO top-ups free. Neither
  proves the weights that answered — Meridian's proof column now
  stands against two real GPU fleets, not just resellers. Arena table
  floor widened to 1080px (still scrolls on phones). Five new tests
  in `tests/test_arena_grows.py` — suite 92/92, `node --check` clean
  on all 13 repo script blocks and all 3 live-page blocks, no missing
  anchors on either page. Honest negatives kept in: smallest mind,
  one public provider against their fleets, settlement still a local
  file. Deploy note: the live site is now the simplified merged page
  (brain-team source, byte-identical to what alpha-jet/e395 served
  this morning), so this run did NOT drop the repo's 2 MB page over
  it — the same comparison shipped to the live page in plain words
  as section 06, "Why not just rent a GPU?", via the Vercel
  connector (project meridian), and was verified anonymously.
  Queue item 14 done; next is item 15, "Reseller detector v2".

## 2026-12-17 — Day 14 of the daily build (reopened)
- **The Brain and the Team move in** (`website/index.html` #brainteam):
  daily build reopened at the owner's word — merge Second Brain + Coding
  Team into Meridian seamlessly, build endlessly each day. New section
  prices the three lanes side by side: local Ollama Brain (Qwen2.5-1.5B
  chat + wiki, $0, offline), claim-your-own free keys (Malibu 1M/day,
  Inferway up to 2M/day, keys in-tab only), and the Coding Team's six
  seats (plan → code → tune → research → words → merge/review, own
  worktree per job) on Meridian vouchers in SOL/USDC, no token. Queue
  item 13 (mobile polish) ships with it: Arena table smooth-scroll with
  640px floor on phones, calculator padding tightened, nav scrolls
  instead of wrapping. Six new tests in `tests/test_brainteam.py` —
  suite 67/67 (venv python; system python lacks `cryptography`),
  `node --check` clean on all 13 script blocks, no missing anchors,
  no owner personal info on the page. Demo backend checked live this
  morning: ok, verified, fingerprint `612b0f64…`, 0 requests since
  wake. Honest negatives kept in: settlement program still does not
  exist (vouchers are records, not on-chain payments; nothing paid to
  anyone), local Brain is 1.5B/small/slow, free-key quotas are
  third-party tiers, ledger still the same seven Nov 7 vouchers.
  Deploy note: `website-deploy.zip` rebuilt (index, vercel.json, four
  asset JSONs) but NOT deployed this run — the Vercel connector is not
  connected and this worker has no live-browser Drop route; live site
  still serves Day 13 until the owner connects Vercel or a browser run
  drops the zip. Queue item 13 done; next is item 14, "Arena grows:
  Akash and io.net".

## 2026-11-28 — Day 13 of the daily build
- **The Ledger** (`website/index.html` #ledger): every voucher the
  router ever signed, published — all seven, each verified twice
  before it is printed. New `scripts/export_ledger.py` reads
  `router/ledger.jsonl`, checks each entry's Ed25519 signature
  against its session public key and rebuilds its usage chain from
  the genesis hash through the entry's own record, and refuses to
  build on the first failure (a tampered-signature test proves the
  refusal). It writes `website/assets/ledger.json`; the page renders
  the table live from that file with the same entries as stamped
  fallback rows, and a copyable block verifies all seven from your
  own terminal (`all 7 vouchers verify: True`, run this morning).
  Channel ids are masked in the table (`chan-…-001`) and the usage
  head, signature and session key truncated — the proof of a row is
  its signature and usage head, not its channel name; the voucher
  message is not published here at all (it carries the full channel
  id) and the first voucher stays printed in full in #settlement.
  Seven new tests in `tests/test_ledger.py` tie the export, the
  redaction, the fallback rows and the verify block to the real
  ledger — suite is 61/61 now, `node --check` clean on all 13 script
  blocks, and the ledger script was run in node against stubbed DOM
  + the real JSON: 7 rows render, dates, totals, checks and the
  stamp all check out (9/9), and a failed fetch leaves the static
  rows untouched. Ruff clean on the new files (fixed 3 new findings:
  an unused import, an unused variable, a %-format). The run-it
  block, Seals card and footer all say 61 now. Honest negatives kept
  in: all seven vouchers were signed in six minutes on Nov 7, 2026
  and nothing since — the ledger has not grown in three weeks; the
  whole pot is 0.000007 USDC, nothing has settled on chain because
  there is no program, and nothing has been paid to anyone; the
  demo's free answers never touch the ledger; entry 6's running total
  resets to 1 µ$ because the router restarted, and the reset is
  printed, not smoothed over. Queue item 12 done; next is item 13,
  "Mobile polish".

## 2026-11-27 — Day 12 of the daily build
- **Oracle's Trial, harder** (`website/index.html` #trial): the trial is
  six rounds now, not three — three new questions (Canada's capital, the
  largest planet, gold's symbol), each cached answer verified live from
  the demo backend this morning (Ottawa, Jupiter, Au — all answered with
  the Registry fingerprint `612b0f64…`, gates all true, temperature 0,
  exactly as the trial asks). A right pick in a row builds your streak
  and a wrong one breaks it; your best streak is kept in this browser's
  localStorage, and the score to beat is the Oracle's mark: 5 of 6. Six
  new tests in `tests/test_trial.py` tie the rounds, the cached answers,
  the score line, the streak bookkeeping and the mark to the page —
  suite is 54/54 now, `node --check` clean on all 12 script blocks,
  and the trial script was run in node against stubbed DOM + fetch:
  three full games (5/6 beats the mark with best streak 3 persisted,
  0/6 keeps a seeded best of 4, 4/6 gets the "one short" line) pass
  11/11 checks. The run-it block, Seals card and footer all say 54 now.
  Honest negatives kept in: the best streak lives only in your browser
  — clear it and the mark is gone; the cached answers are a fallback,
  not a live check, and the page says so when you play on one. Queue
  item 11 done; next is item 12, "The Ledger".

## 2026-11-26 — Day 11 of the daily build
- **Third model in the registry** (`website/index.html` #registry +
  #providers + #prove + #calc, `router/providers.json`): Qwen2.5-1.5B-
  Instruct (Q4_K_M GGUF, 1,117,320,736 bytes) joins as the fourth shrine —
  chan-qwen15-001 on :8104, 400 µ$ in / 1000 µ$ out per 1M tokens.
  Downloaded from Hugging Face (`Qwen/Qwen2.5-1.5B-Instruct-GGUF`),
  hashed on disk (`6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970
  e434e9407e`), and canary-tested live: it answers " Canberra. The
  capital of Canada is Ottawa" (`1f05f4149f14be4745dbfb131679743aa8a375f
  233efae1a16ddb190206ad858`), reproduced identically by its manifest and
  by a live `POST /v1/fingerprint` call, and it answers a real question
  ("Paris", 41 prompt / 1 completion tokens) from its own CPU. Full
  stack verified before shipping: `./start.sh` brings up all four
  providers, the router verifies all four at startup, `/v1/manifests`
  shows qwen2.5-1.5b verified: true with the Registry hash — and the
  ledger is untouched (still 7 vouchers), because no router chat was
  sent. Registry, Shrines, calculator, Prove checks and reseller
  detector all carry the new model; the leaderboard regenerates to four
  channels and ranks it fourth at 0 answers; the Arena's biggest mind
  is 1.5B now. Seven new tests in `tests/test_registry.py` tie the
  Registry cards to `providers.json`, the on-disk file hashes to the
  Registry, the calculator rows to the channels by port, the detector's
  known models/hashes to the Registry, `start.sh` to every channel,
  and the page's three test-count mentions to the real suite size —
  suite is 48/48 now, `node --check` clean on all 12 script blocks,
  and the Prove block was run in node against stubbed DOM: all six
  model × target states render the right file, hash, port and
  demo/own variant (17/17 checks). The Prove script's own render
  check caught nothing; the harness regex first matched a CSS comment
  with the same prefix and was fixed, not the page. Honest negatives
  kept in: the new shrine has served 0 answers and the page says so;
  the Arena keeps its losing mark — 1.5B is still the smallest mind in
  the field; the public demo still serves SmolLM2 only, so the new
  shrine is local for now and the Registry note says so. Deploy note:
  `website-deploy.zip` rebuilt with the ZIP route only (index.html,
  vercel.json, the three JSONs) — a first rebuild that zipped the whole
  `assets/` dir pulled in ~4 MB of unreferenced god-art files and was
  redone before committing. Deployed the same morning via Vercel Drop
  (project meridian, team SLM; emailed identity code fetched from
  Gmail and entered) and verified live anonymously at
  meridian-alpha-jet.vercel.app — Registry shows all three models, the
  new shrine card, and the devlog shows Day 11; assets/leaderboard.json
  returns the regenerated four-channel file. Lint note: local ruff flags 3 pre-existing
  errors in `tests/test_earnings.py` (F401) and `tests/test_leaderboard
  .py` (UP031 ×2) that are in HEAD untouched by this change — likely
  local ruff version drift, not touched here. Queue item 10 done; next
  is item 11, "Oracle's Trial, harder".

## 2026-11-25 — Day 10 of the daily build
- **Provider leaderboard** (`website/index.html` #leaderboard): the three
  registered channels ranked by answers served, all time, from the
  signed voucher ledger — Qwen shrine chan-qwen-001: 4, SmolLM shrine
  chan-smollm-002: 2, SmolLM shrine chan-smollm-001: 1 (7 answers, 330
  tokens, 7 µ$ total). New `scripts/build_leaderboard.py` generates
  `website/assets/leaderboard.json` from `router/providers.json` +
  `router/ledger.jsonl`; the page renders from that file with the same
  numbers as stamped fallback rows. The public demo backend gets its
  own live row, read from `/v1/demo/health` in the browser: verified,
  up 34h 51m, 0 requests since wake, last answer never — stamped from
  this morning's read (Nov 25, 08:35 CST: `ok: true`, `uptime_seconds:
  125477`, `requests_served: 0`, `last_request_at: null`). Five new
  tests in `tests/test_leaderboard.py` tie the JSON to the providers +
  ledger, the fallback rows to the JSON, and the demo row to that
  morning's read — suite is 41/41 now, and the run-it block, Seals
  card and footer say so. The new script block was also run in node
  against stubbed DOM + the real JSON: ranked rows render, the demo
  row fills live, and a failed health fetch degrades to the
  "could not be reached" line with the stamped row untouched. Honest
  negatives kept in: the live half of the table is a zero — 0 requests
  in ~35 hours; the 34h 51m uptime is the UptimeRobot monitor pinging
  every 5 minutes, not demand; local shrines have no public endpoint
  so their uptime is unknowable, not zero; the demo is a separate
  deployment, not chan-smollm-002 (same model, same cheapest price,
  different machine); and the health check is self-reported, the
  weaker check. Deploy note: the pre-deploy live check found
  `/assets/earnings.json` and `/assets/arena-prices.json` both 404 —
  Day 8/9's flat two-file deploys had lost the assets Day 7 fixed via
  the ZIP route — so this deploy rebuilt `website-deploy.zip` with all
  three JSONs under `assets/`, and all three now return 200 live.
  Queue item 9 done; next is item 10, "Third model in the registry".

## 2026-11-24 — Day 9 of the daily build
- **Prove any provider** (`website/index.html` #prove): two terminal
  checks, copyable, with a model picker (smollm2-360m / qwen2.5-0.5b)
  and a target picker (the public demo / your own provider). Check 1
  downloads the GGUF from Hugging Face and `sha256sum -c`s it against
  the Registry; check 2 asks the provider to reproduce the canary
  live — the demo's `/v1/demo/health` or your own provider's
  `POST /v1/fingerprint` — and hashes the answer with a python3
  one-liner, comparing it to the provider's own manifest *and* to the
  Registry hash. Both blocks re-render from one `PROVE` data table so
  hashes, file names, URLs and ports can't drift apart; the static
  fallback shows the SmolLM2 + demo checks. Verified for real before
  shipping: both local GGUFs hash OK; Qwen on this machine's build
  reproduces the Registry canary exactly (`c0aac675…`, " Canberra. The
  capital of New Zealand is"); the live demo's health endpoint reports
  `verified: true` with the Registry hash `612b0f64…` (read 09:39 CST,
  uptime ~11.9h, 0 requests served since waking). Six new tests in
  `tests/test_prove.py` tie the page's hashes to `providers.json` and
  the Registry section, its URLs to the README, its ports to
  `start.sh`, and its fallback blocks to the script data — suite is
  36/36 now, and the run-it block, Seals card and footer say so (the
  Seals card was still saying twenty-two — fixed). The prove script
  block was also run in node against stubbed DOM: all four picker
  states render the right hashes, ports and URLs, and Qwen + demo
  falls back to the own-provider block with the note shown. Honest
  negatives kept in: the fingerprint is build-sensitive, observed live
  this morning — SmolLM2 on this machine's build answers " Canberra.
  [blank line] Which city is the" (`aa3de67d…`) while the Render build
  behind the demo answers the Registry hash, so live = manifest but ≠
  Registry means "weights proven, build differs", not "reseller" —
  and the demo health check is the weaker of the two, because the
  backend reports its own verification. Queue item 8 done; next is
  item 9, "Provider leaderboard".

## 2026-11-23 — Day 8 of the daily build
- **Live Arena prices** (`website/index.html` #arena + #calc): the Arena's
  OpenRouter prices are no longer a hand-copied number from Nov 17. New
  `scripts/fetch_arena_prices.py` fetches OpenRouter's public model list
  at build time (no key) and writes `website/assets/arena-prices.json`
  with per-1M prices, a fetch date, and the exact cell text; the Arena
  table and the calculator's "elsewhere" rows both read that file in the
  browser, with the same prices printed in the HTML as stamped fallback
  rows, so the page never goes blank if the fetch fails. The date is
  stamped on the table — and the stamp already has something to say:
  Gemma 3 4B moved since Nov 17, $0.05/$0.10 → $0.04/$0.05 per 1M
  tokens; Llama 3.3 70B held at $0.71/$0.71. The fetch skips the $0
  free variant (`google/gemma-3-4b-it:free`) by exact-id match. Five new
  tests cover the fetch, including one that fails if the page's fallback
  ever disagrees with the file — suite is 30/30 now, and the run-it
  block and footer say so. The new fetch block was also run in node
  against stubbed DOM + the real JSON: mapping, cell, stamp date and
  the re-render all check out. Honest negatives kept in: the stamp
  only moves when a build runs — a price change between builds still
  waits for the next morning — and the rest of the table (Orrery's
  markup, Nosana's node count, Kuzco's death) is still checked by hand,
  not by a script. Queue item 7 done; next is item 8, "Prove any
  provider".

## 2026-11-22 — Day 7 of the daily build
- **Provider earnings in USDC** (`website/index.html` #earnings): a leaderboard adding up every voucher the router ever signed — Qwen shrine 4 answers / 187 tokens / 4 µ$ (0.000004 USDC), SmolLM shrine 3 / 143 / 3 µ$ (0.000003 USDC), whole-network total 7 answers, 330 tokens, 7 µ$ = 0.000007 USDC. New `scripts/aggregate_earnings.py` generates `website/assets/earnings.json` from `router/ledger.jsonl` (sums cost per voucher, so a channel restart never double-counts); the page renders the table live from that JSON with the same numbers as stamped fallback rows, and a live line asks the demo backend how many free requests it has served since it last woke. At the 1 µ$ floor, a million answers is exactly $1.00 of provider revenue, kept in full at 0% fee. Three new tests cover the aggregation — suite is 25/25 now, and the run-it block and footer say so. Honest negatives kept in: the whole pot is $0.000007 of local test traffic from the Nov 7 build sessions, nothing has actually been paid to anyone, demo answers are free — the leaderboard is small because the network is small, and showing it is the point. Queue item 6 done; next is item 7, "Live Arena prices". Note: the demo backend took >60s to answer a health probe this morning (free tier waking) — slow, not an outage; the earnings section degrades to its "could not be reached" line if the fetch fails.

## 2026-11-21 — Day 6 of the daily build
- **Wallet-gated demo channel** (`website/index.html` #wallet): connect a Solana wallet — Phantom, Solflare or Backpack — and it opens a personal voucher channel: a running tab of your demo answers, priced in µ$ / USDC / lamports, with the channel id derived from the public key and the usage chain computed exactly as `router/voucher.py` does it. Cross-checked in node against Python's hashlib before shipping: SHA-256, the usage genesis, the first ledger entry's usage head (`1a62497e…`) and the channel id all match. `connect()` is account access only — no signature, no transaction, no spend — and the tab lives in your browser's localStorage, resumable on reconnect. The demo panel tallies each verified answer onto the open channel and shows the channel in the answer line. Honest negatives kept in: the demo backend does not enforce the channel (it stays free and open to everyone), the tab is a record not a bill, and the settlement program still does not exist. Queue item 5 done; next is item 6, "Provider earnings in USDC". Also queued (item 21): channel issuance on the demo backend — server-signed channel records — which needs a Render redeploy, noted, not shipped.

## 2026-11-20 — Day 5 of the daily build
- **No token, on purpose** (`website/index.html` #notoken): the case for a
  network that needs no token — the gate, the bleed, the rent — with
  numbers checked the same morning. $OREY (DexScreener, Nov 20): down
  8.7% in 24h and 21.7% in the last hour, $26,115 market cap, $51,849 of
  24h volume — nearly twice the whole market cap changing hands in a day.
  $NOS (CoinGecko, Nov 20): $0.345892 vs $7.83 ATH (Mar 6, 2024), down
  95.6% — $100 bought at the top is $4.42 now. A live token-tax test
  prices your month's answers against that $95.58 loss: at 10,000
  answers the Meridian bill is $0.01 USDC and the loss is 9,558x the
  bill; at 1M answers it is still 96x. The repo is the proof: no mint,
  no program, no token dependency anywhere in the code (grep-verified),
  and `router/voucher.py:24` says it in plain text. Honest negatives
  kept in: no token means no upside, no treasury, no airdrop, and the
  promise is social, not cryptographic. Also fixed: the run-it terminal
  block now reads 22 / 22 passing (flagged Day 4). Queue item 4 done;
  next is item 5, "Wallet-gated demo channel".

## 2026-11-19 — Day 4 of the daily build
- **Vouchers vs x402** (`website/index.html` #x402): the Meridian voucher
  side by side with Coinbase's x402 — the same pay-per-request idea on two
  different rails. Both flows in four beats (402 handshake + EIP-3009 +
  facilitator settle vs deposit-capped channel + off-chain answers +
  one-transaction settle), a twelve-row table (who moves first, what the
  signature proves, smallest practical price, who verifies, who you trust,
  standard vs bespoke, live today), and a live thousand-answer test:
  1,000 answers cost 0.001 USDC in vouchers against $5.00 at Brave Search's
  live x402 price ($0.005/request), one settlement against a thousand.
  Honest negatives kept in: x402 is a live open standard with SDKs and
  ~40 member orgs while Meridian's settlement program still does not exist;
  the voucher proves the work, x402 proves only the payment. Sources
  checked Nov 19, 2026 and cited on the page. Queue item 3 done; next is
  item 4, "No token, on purpose".

## 2026-11-18 — Day 3 of the daily build
- **Vouchers, on chain** (`website/index.html` #settlement): the exact map from a
  Meridian voucher to a Solana settlement — deposit-capped channel, off-chain
  answers, one-transaction settle — with the program instructions
  (open_channel / settle / close_channel) and their checks. The first real
  voucher from `router/ledger.jsonl` is printed verbatim, with a working
  one-liner to verify it (`True`, checked). The money maps 1:1: 1 micro-USD =
  1 USDC base unit (USDC mint EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v,
  6 decimals), so the voucher total is the amount the program pays. Honest
  negative kept in: the program does not exist yet, and the session key is
  still generated fresh at startup, so a real channel needs a persistent key.
  Queue item 2 done; next is item 3, vouchers vs x402.

## 2026-11-17 — Day 2 of the daily build
- **Priced in SOL + USDC** (`website/index.html` #calc): the scales of Themis
  now show the Meridian pick's cost in lamports and SOL at the live SOL price
  (CoinGecko, $73.03 at build time, refreshed live in the browser with the
  stamped price as fallback), plus USDC — beside the µ$ figure, per request
  and per million tokens. A request at the 1 µ$ floor costs ≈ 13.7 lamports;
  1 SOL buys ≈ 73,030,000 of them. OpenRouter rows show their SOL cost too.
  Queue item 1 done; next is item 2, vouchers on-chain.

## 2026-11-17 — Day 1 of the daily build
- **The Arena opens** (`website/index.html` #arena): Meridian vs Orrery, Kuzco,
  Nosana and OpenRouter — status, who runs the model, proof, reseller risk,
  token, fee, biggest mind, price per million tokens — with sources and an
  honest paragraph on where Meridian loses.
- **The scales of Themis now price elsewhere too**: the cost calculator shows
  the same request at OpenRouter's live list prices (Gemma 3 4B, Llama 3.3 70B,
  fetched Nov 17, 2026) beside the Meridian pick, with the multiple.
- **The Daily Devotion** section on the site (`#devlog`): the public dated log.
- Footer corrected: twenty-two tests, not twenty.

## Queue — one item per day, in order (reorder freely, skip nothing silently)

Crypto-friendly first — the owner's direction, 2026-11-17: build with crypto
people in mind. The Arena already speaks their language (tokens, fees,
Solana); the next days lean into it.
1. Prices in SOL + USDC: the calculator shows the Meridian pick's cost in SOL
   (live SOL price) and USDC per 1M tokens and per request, beside the µ$
   figure — crypto people think in SOL.
2. Vouchers, on-chain: a section showing exactly how a Meridian voucher maps
   to a Solana settlement — the voucher format, the Ed25519 key, the program
   design that would accept it unchanged. Honest: the program does not exist
   yet; the format is built so it can.
3. Meridian vouchers vs x402: same idea (pay per request), different rails —
   a short honest comparison with Coinbase's HTTP-402 payment protocol.
4. "No token, on purpose": the case for a network that needs no token — no
   emissions, no unlocks, no rent-seeking — with the numbers, aimed at
   people burned by token-gated networks.
5. Wallet-gated demo channel: connect a Solana wallet (read-only, no
   transaction signing) to open a personal voucher channel on the demo
   backend — real wallet UX, still free.
6. Provider earnings in USDC: leaderboard showing what each shrine has
   earned in micro-USD and USDC, live from the ledger.
7. Live Arena prices: fetch OpenRouter list at build time, stamp the date on
   the table, so the prices never go stale without saying so.
8. "Prove any provider": one-click copy of the curl + sha256sum check that
   verifies a provider's weights and canary from your own terminal.
9. Provider leaderboard: uptime and answers served, read live from the demo
   backend's health endpoint (honest numbers, even when they are small).
10. Third model in the registry: a ~1B GGUF model, downloaded, hashed,
   canary-tested and listed (bigger day — model fetch + tests).
11. Oracle's Trial, harder: more questions, streak tracking, a score to beat.
12. The Ledger: a public page of the voucher ledger's real entries (redacted
   channel ids), proving micropayments happen.
13. Mobile polish: the Arena table and calculator on a phone screen.
14. Arena grows: Akash and io.net join the table with the same honest columns.
15. Reseller detector v2: flag OpenRouter-style model ids and test the
   detector against a known reseller endpoint.
16. Deploy-to-Render now verifies: after a one-click deploy, the button
    checks the new backend's health and reports the fingerprint.
17. "Run your own shrine" wizard: copy-paste setup commands, generated from
    the repo's real scripts, in one place.
18. Split the inline scripts (CSP `unsafe-inline` fix) — the Observatory
    miss. Bigger rework; the single file becomes a small bundle.
19. Scorecard fixes PR (prepped in `~/workspace/meridian-scorecard-fixes.md`) —
    needs the owner's go-ahead first; never push without it.
20. A second live provider: the Qwen shrine on a second Render free service,
    so the demo backend is not the only public proof.
21. Channel issuance on the demo backend: POST /v1/demo/channel returns a
    server-signed channel record bound to a wallet pubkey, so the tab the
    site keeps in your browser becomes a tab the backend recognises.
    Needs a Render redeploy of demo/server.py (which deploys from GitHub
    — not done without the owner's word).

## Standing rules for the daily build
- Every change is verified before it ships: tests 116/116, `node --check`
  on every script block, and an anonymous live read of the deployed site.
- Honest negatives stay on the page. A comparison that only flatters is a
  brochure. Low scores stay off the site until they are worth showing.
- Nothing is pushed to GitHub without the owner's word where he has asked for
  it (Scorecard PR, domain purchase). The site deploys are covered by his
  standing "keep devving it" instruction.
- If a day's item cannot ship (blocked, broken, needs his input), say so in
  the log and move to the next shippable item — never silently skip a day.

## Queue additions 2026-12-17 (owner direction: use saved 50 repos, implement somehow)
- MarkItDown/Docling ingest pipeline for Brain wiki
- Mem0/Graphiti memory layer evaluation for Brain
- Repomix repo-pack input for Coding Team seats
- Context7/GitMCP fresh-docs for Research seat
- Promptfoo seat prompt tests + Langfuse tracing in daily checks
- Serena semantic edits; Spec Kit/Superpowers Plan methodology
- Firecrawl/Crawl4AI research reading; shadcn/ui components

## Queue additions 2026-12-21 (owner direction: Proof seat, build it all)
22. DONE Day 21 (local account harness; validator/BPF run remains
    — see 28).
23. DONE Day 21 (bytecode tie by program id, mismatch named).
24. DONE Day 21 (upgrade-authority quantum inventory; fund-moving
    keys inside program state remain — see 29).
25. PARTIAL Day 21 (program source + executable mirror; compile,
    escrow transfer and deploy remain — see 30).
26. PARTIAL Day 21 (quorum receipts; provider wiring / distinct
    operators remain — see 31).
27. PARTIAL Day 21 (bounty money path on voucher tab; real escrow
    waits on settlement deploy — see 30).
28. PARTIAL 2026-12-22 sBPF ELF interpreter (not validator). Validator run: execute a real program's bytecode in a local
    validator harness and second-read it against its model.
29. DONE 2026-12-22 IDL layout inventory. Fund-moving key inventory: per-program account layouts so
    authority keys inside state join the quantum inventory.
30. Settlement compile + escrow: build with the Solana toolchain,
    wire token escrow transfer, test on a local validator; deploy
    only on the owner's explicit word, no funds before then.
31. Checker network: provider wiring so quorum keys are distinct
    operators, with reproducible receipts.

## 2026-12-22 batch: declaration map, budgets, trust ledger
- Declaration map from IDL with audit-surface count; sBPF version gate in attestation; static CU estimate flagged over 1.4M incl. PQ verify cost; wire budget 1,232 vs 4,096; fixed-size key scan; trust ledger receipt; explorer stale-badge JSON; differential corpus 0-difference report. 182 tests. Estimates labelled.

## 2026-12-22 batch: interpreter, keys, PR gate
- sBPF ELF interpreter executes instruction bytes, labelled not-validator; fund-moving key inventory from IDL; GitHub Action proof gate fails stale/vacuous; invariant templates vault/AMM/perps/multisig. 190 tests.
32. DONE 2026-12-22 measured CU benchmarks. Measured CU benchmarks: replace static CU estimates with measured
    runs where the harness allows, label measured vs estimated per
    number. (Item 4 of the 2026-12-22 approved list; invariant
    templates, item 5, already shipped in the interpreter batch.)

## 2026-12-23 batch: txwire, CPI reach, PQ binding, layout, drift
- txwire structural parser legacy/v0/v1/v2 typed rows, config-mask and unset-CU warnings, stale-constant scan. CPI authority-reach lexical scan + snapshot check. PQ authority-binding record/source/Cargo checks. Native repr(C) layout intake, layout hash bound into attestation receipts. PR gate artifact-drift check with capped diff + regen command. 215 tests. Lexical/structural limits labelled; no signature verification, no validator run.

- 2026-12-23 tracks: LiteSVM runtime execution (serialization+CPI, not a validator), bytecode differential bridge, Memo program receipt. 246 tests.

Rule 2026-12-23: as the 3 tracks (runtime, bridge, receipt) improve, update Vercel site + main project points each time.

## 2026-12-23 compiled + LiteSVM bridge + SPL Token receipt
Compiled Rust settlement ELF in LiteSVM (createAccount/open/settle/close, refusals; no lamports/tokens, not Anchor, not deployed). Bridge differential inside LiteSVM with coverage/shrinking, proved []. SPL Token receipt: pinned ELF, no upgrade authority, 22 model-checked instructions in LiteSVM. LiteSVM is not a validator.

## 2026-12-24 lock-in queue (Jeronimo: "Lock in")
Daily builds now aim in order: (1) real test-validator run, deploy + execute + receipt reads from validator, target under a week; (2) Memo bridge proof, one invariant proved end to end bytecode to Lean model, proved list non-empty; (3) receipt depth. Supporting checks only if they unblock 1 or 2.

## 2026-12-24 track 3: Associated Token Account receipt
Fourth real-program receipt, issued live read-only over public RPC: Associated Token Account program ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL at slot 485456125, immutable loader, no upgrade authority, 105032-byte ELF sha256 6804554e69fd3a58caa191dc4a58f4c67223d30ca28ab8987f39fc18d2f7374d, opcode census 11219 instructions, canonical IDL/security metadata absences pinned. --verify verdict fresh, internal consistent, metadata_changes {}. Behavior unchecked, proved nothing, not an audit. Files proof/receipts/associated-token-2026-12-24.json/.md.

## 2026-12-24 lock-in step 2: Memo bridge, proved list non-empty
Lean model of Memo acceptance (proof/Memo.lean: every account a signer, instruction data strict UTF-8, zero accounts accepted, no state written), 7 theorem groups kernel-checked, escape-free. Python mirror (proof/memo_bridge.py) differentially run against pinned deployed Memo ELF (sha256 f520eaf0..., pin match) in LiteSVM: 256 generated inputs 256 agree / 0 diverge (102 ok, 154 fail), 23 curated boundary inputs all agree, unsigned-account rejected and zero-account accepted as modelled. Mirror also exhaustive vs Python UTF-8 decoder on all 1-2 byte inputs in tests. Receipt proof/bridge-receipts/memo-bridge-2026-12-24.json/.md. Honest limit: proved is model-only; model-to-ELF equivalence is differential, formal sBPF semantics is the remaining obligation. 309 tests.

## 2026-12-24 lock-in step 1: local validator deploy + execute + receipt read
proof/test_validator.py: checked-in settlement ELF (sha256 6472bfd3...) deployed through the upgradeable loader (create buffer, initialize, 24 writes, create program account, deploy) to a local Surfpool 1.12.0 offline validator, createAccount/open/settle executed as signed legacy transactions, over-cap settle refused, channel spent 400000/1000000 cap, program/programdata read back over RPC: deployed ELF hash matches checked-in, upgrade authority is the throwaway deployer. Pure-Python Ed25519 signing (RFC 8032 vector in tests), PDA derivation for programdata. Honest limits: Surfpool is LiteSVM-based, not Agave consensus. Agave path kept in same module: 4.4.2 panics asserting io_uring in this VM, 3.0.14 boots/produces slots but user transactions never land (UDP send blocked, RPC-to-TPU forwarding dead; faucet airdrop also fails, genesis funding used there). Settlement still moves no lamports/tokens, not on mainnet. Integration test gated MERIDIAN_TEST_VALIDATOR=1.

## 2026-12-24 lock-in step 1b: Agave test-validator verified in CI
.github/workflows/validator.yml runs proof/test_validator.py with MERIDIAN_VALIDATOR_BACKEND=agave on a GitHub-hosted runner (no io_uring/UDP block there), Agave pinned 4.4.2, asserts backend agave + ELF hash match + authority is deployer, uploads receipt artifact. First run failed only on receipt readback: default finalized commitment lags a fresh validator, program account read not-found; fixed by reading at confirmed commitment with a poll (proof/chain.py commitment param). Second run green (51660772807): slot 71, solana-core 4.4.2, deploy/createAccount/open/settle ok, over-cap refused, channel spent 400000/1000000, receipt tie match, authority is deployer. One local validator node, no mainnet, throwaway keys, settlement moves no lamports/tokens. README/site labels updated from Surfpool-only to Agave CI verified; Surfpool remains local default.

## 2026-12-26 GitHub surface: badges, quickstart, contributor path
Stars 0, forks 0 at audit. README badges replaced with real ones (tests
and validator workflow status, release, MIT license, Python 3.12, Lean
4 models); two-minute quickstart added (verify Squads v4 receipt live,
issue a receipt, run 350 tests) and the verify command run by hand:
verdict fresh. CONTRIBUTING rewritten for the receipt product (setup,
tests, claim process, exact-claims PR rules; token/settlement out of
scope), CODE_OF_CONDUCT and issue/PR templates added. Repo
description/topics updated from local-inference to receipt/sBPF/Lean.
Pre-rebrand good-first issues closed as superseded; new scoped issues
opened for bridge, receipt, authority, and docs work. Release v0.3.0
cut from the Dec 26 iteration so the release badge points at current
work. No fake engagement; growth is devs finding a working quickstart.

## 2026-12-26 non-X growth: receipt badge, trial, Action packaging
Sequence per Jeronimo: repo surface first (done, 66f2f56), then the
thing outreach links to. proof/badge.py re-verifies each checked-in
receipt live (read-only RPC) and writes shields endpoint JSON under
badges/ for all six programs; fresh green, stale/inconsistent red,
verification error grey unknown, never stale. All six fresh at
generation. .github/workflows/badges.yml regenerates daily and
commits only badges/*.json. Free receipt trial: docs/receipt-trial.md
plus receipt_trial issue form (program ID, cluster, repo, IDL,
authority, invariants, publish/PR permission). Receipt-verify Action
packaged in-repo at action.yml (uses: meridian-network-33/meridian@main,
inputs receipt/rpc/fail-on-stale, output verdict, RPC error fails as
error not stale); tested locally fresh exit 0, tampered receipt
inconsistent exit 1, bad RPC error exit 1 with no verdict output.
Marketplace dedicated repo not created; exact publish steps in
docs/action.md pending approval. Awesome-list PR drafts finalized in
hidden files, not opened. Outreach (trial offers, dev.to) waits until
badge and Action are live.
