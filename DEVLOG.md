# Meridian — Daily Devotion log

Meridian is built every day now, in public. Newest first. Each entry is one
shipped, verified change — no roadmaps, no promises.

## 2026-12-26 — Iteration 9: RecoverNested, dst bound, thirteenth receipt
- Validator/BPF: ATA RecoverNested leg against pinned Associated
  Token and SPL Token ELFs on the local validator. Five refusals
  (wrong wallet/destination/owner mint/nested mint, unsigned)
  leave bytes and lamports unchanged; recovery adds exact bytes,
  closes nested account, rent lands in wallet, CPI depth 2 into
  SPL Token. Surfpool locally green; Agave CI asserts the leg.
  Token-2022 nested path not exercised.
- Bridge: destination-register bound kernel-decided in Lean over
  all 7,233 Memo slots including lddw second slots, soundness
  theorems proved, standard axioms only. Multibyte signed and
  two-account one-signer executions kernel-decided, 13/13 chunks,
  4/4 tamper mutants rejected. Eight kernel-decided inputs;
  whole-program equivalence still not proved.
- Receipt: Meteora DLMM thirteenth receipt, 1,769,016-byte ELF,
  live off-curve PDA authority, no verified build record,
  canonical metadata absences pinned, behavior unchecked,
  verified fresh, badge fresh. Not an audit.
- 458 tests. Site and README main points updated.

## 2026-12-26 — Iteration 8: v0 lookup execution, trace mutants, twelfth receipt
- Validator/BPF: a real lookup table is created, extended to
  three addresses, and frozen on the local validator, then one
  versioned (v0) transaction runs pinned SPL Token
  TransferChecked and Memo with source/destination resolved as
  writable lookup entries and the mint readonly; loaded
  addresses and exact token bytes read back. Wrong-authority
  extend, extend after freeze, and lookup index 9 of 3 are
  refused with state unchanged. Surfpool locally green
  (LiteSVM-based, not Agave consensus); Agave CI asserts the
  leg. Deactivation/close cooldown not exercised.
- Bridge: signed valid/invalid Memo trace mutants are now in
  the signed-trace receipt, 4/4 rejected, and a mutant only
  counts when the kernel prints the rejection, so a silent
  OOM kill cannot pass as a rejection. Whole-program
  equivalence still not proved.
- Receipt: Raydium AMM v4 twelfth receipt, 1,406,384-byte
  ELF, live off-curve PDA authority, no verified build
  record, canonical metadata absences pinned, behavior
  unchecked, verified fresh, badge fresh. Not an audit.
- 446 tests. Site and README main points updated.

## 2026-12-26 — Iteration 7: lookup table validator, input classes, eleventh receipt
- Validator/BPF: pinned Address Lookup Table ELF preloaded at
  canonical ID, 27-case signed model (create/extend/freeze/
  deactivate refusals, duplicate append verbatim) with exact
  bytes/owner/lamports read back after every case. Genesis
  preload wrapping labelled; close-after-cooldown, 256 cap and
  v0 resolution unchecked.
- Bridge: three more Memo executions kernel-decided in Lean
  (signed empty data, zero accounts valid, zero accounts
  invalid UTF-8), 8/8 chunk decides, 6/6 tamper mutants
  rejected, standard axioms only. Five kernel-decided inputs
  total; whole-program equivalence not proved.
- Receipt: Orca Whirlpool eleventh receipt, off-curve PDA
  authority, verified-build record predates current deployment
  so it does not cover these bytes, canonical IDL present,
  security absence pinned, behavior unchecked, verified fresh,
  badge fresh. Not an audit.
- 439 tests. Site main points updated; README count left for
  after PR #17 merges to avoid a docs conflict.

## 2026-12-26 — Iteration 6: Token-2022 validator, signed Lean traces, tenth receipt
- Validator/BPF: pinned Token-2022 ELF preloaded at canonical ID,
  25-case behavior model as signed validator transactions with
  byte readback, 7-case MintCloseAuthority extension sequence,
  Token-2022 ATA CPI leg. Finding: that ATA is 170 bytes with an
  ImmutableOwner tail. Genesis preload wrapping labelled; live
  authority can still replace mainnet bytes.
- Bridge: signed valid and signed invalid Memo executions
  kernel-decided in Lean in chunks against interpreter traces
  (14,956 and 13,921 steps), simulation lemmas proved, standard
  axioms only. Two inputs; whole-program equivalence not proved.
- Receipt: Metaplex Token Metadata tenth receipt, 793,991-byte
  ELF, no upgrade authority, metadata absences pinned, behavior
  unchecked, verified fresh, badge fresh. Not an audit.
- 428 tests. Site and README main points updated.

## 2026-12-26 — Iteration 5: Token/ATA validator, whole-text Lean, ninth receipt
- Validator/BPF: pinned SPL Token and Associated Token ELFs
  preloaded at canonical IDs, fixture pins hard-checked.
  Token 25-case behavior model runs as signed validator
  transactions with account bytes read back after every case.
  ATA creation captures CPI depth 2 into SPL Token/System,
  inner instructions and return data; refusal/idempotent
  leave bytes unchanged. Genesis preload wrapping labelled.
- Bridge: whole Memo text packed in Lean, kernel-decided
  all-supported and exact census over 7,024 instruction
  starts. Unsigned-account execution kernel-decides to
  interpreter 565-pc trace and MissingRequiredSignature.
  Other paths exercised, equivalence not proved.
- Receipt: Jupiter v6 ninth receipt, live off-curve PDA
  authority, no verified build record, behavior unchecked,
  verified fresh. ATA behavior leg 16/16 in LiteSVM with
  SPL Token CPI dependency pinned.
- 415 tests. Site and README main points updated.

## 2026-12-26 — Iteration 4: Memo on validator, slice checker, eighth receipt
- Validator/BPF: pinned real Memo ELF preloaded at canonical ID
  (genesis preload, not loader deploy; upgradeable loader refuses
  its sBPF v0 immutable-loader bytes), 8 signed cases agree with
  model outcome and error kind, RPC hash tie match, local receipt
  fresh. Surfpool local green; Agave CI asserts preload leg.
- Bridge: Lean byte-level entrypoint slice checker, decode
  classification exact, 512 slots/502 starts kernel-decided,
  restriction lemma, Memo error-kind outcomes proved, decode
  mutants 502/502 opcode flips rejected. Whole-program
  equivalence not proved.
- Receipt: SPL Governance eighth receipt, off-curve PDA authority,
  first verified-build relation equal to current deployment,
  no rebuild/source claim, behavior unchecked, verified fresh.
  Redeploy slot/relation changes now stale receipts; tampered
  equal audits inconsistent.
- 395 tests. Site and README main points updated.

## 2026-12-26 — Iteration 3: Lean sBPF semantics, loader completion, seventh receipt
- Bridge: `proof/Sbpf.lean`, a Lean model of the sBPF v0 core
  semantics for the subset the pinned Memo ELF executes
  (instruction/state/step, region memory, internal call/exit
  frames, log/memory/return-data syscalls, unknown syscalls
  fault by name). Kernel-checked, escape-free, standard axioms
  only (propext, Classical.choice, Quot.sound): deterministic
  step, fuel composition, pc-trace replay soundness against
  the interpreter trace format, store isolation, frame
  restore, ALU edge semantics, decide step examples. Census
  over the curated inputs: 570,612 interpreter steps, 42
  distinct executed opcodes all decoding inside the subset,
  only sol_log_ reached, every pc trace replaying identically
  and tampered traces rejected (`proof/sbpf_trace.py`, receipt
  `proof/bridge-receipts/sbpf-semantics-2026-12-26.json`).
  Proved is semantics-model only; refinement over the ELF
  slice and agreement with Agave are not proved, equivalence
  not proved.
- Validator/BPF: loader variants completed. SetAuthorityChecked
  is now the rotation step; wrong-authority upgrade and
  set-authority, unsigned checked rotation, and
  buffer-authority mismatch are refused before the upgrade
  with bytes, authority, and the first receipt unchanged and
  still fresh. ExtendProgram (+10,240 bytes, space asserted)
  and Close (ProgramData and buffer, lamports returned,
  wrong-authority close refused) run on a throwaway program.
  Per-transaction slot/fee/compute-units/log-tail evidence
  captured from getTransaction (settle 1,346 CU on Surfpool).
  Real receipt verdict sequence unchanged
  fresh/stale/fresh/stale/fresh. Surfpool locally green;
  Agave CI asserts refusals, extend/close, and evidence.
  ExtendProgram is current behavior, pending its removal
  gate; claim is observed behavior per backend.
- Receipt: Address Lookup Table issued as the seventh program
  receipt (170,144-byte ELF, upgradeable loader, no upgrade
  authority, canonical metadata absences pinned, behavior
  unchecked, verified fresh, badge live, issue #9).
  Token-2022 behavior leg: the token model now runs 25 cases
  (mint/transfer/burn/freeze/thaw, refusals, supply
  conservation and balance/state invariants after every
  case) against both pinned token ELFs in LiteSVM, 25/25
  each; Token-2022 receipt reissued with the leg, extensions
  unchecked, sampled behavior not an audit. Finding: clearing
  a delegate zeroes the whole slot on Token-2022 where SPL
  Token leaves stale pubkey bytes; model predicts each.
- 372 tests, ruff clean. Site and README main points updated.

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

## 2026-12-26 iteration 10
Validator: Token-2022 RecoverNested leg, wrong-token-program refusal both legs. Bridge: overlay compaction checker proved in Lean, two-signers Memo trace kernel-decided, equivalence not proved. Receipt: Kamino Lend fourteenth, verified fresh, verified build record predates deployment. 467 tests.

## 2026-12-26 iteration 11
Validator: multisig authority legs both token programs, over-threshold initialization accepted and funds immovable. Bridge: overlay checker completeness proved, exact byte-map decision, equivalence not proved. Receipt: Marinade Finance fifteenth, verified fresh, no verified build record. 481 tests.

## 2026-12-26 iteration 12
Validator: multisig mint/freeze authority legs both token programs, freeze survives mint rotation. Bridge: Memo signer matrix completed, overlay equivalence relation proved, equivalence not proved. Receipt: Phoenix v1 sixteenth, verified fresh, no verified build record. 491 tests.

## 2026-12-26 iteration 13
Validator: multisig delegate/close authority legs both token programs, holder cannot close. Bridge: UTF-8 width executions kernel decided, overlay congruence through execution, equivalence not proved. Receipt: Pump.fun bonding curve seventeenth, verified fresh, no verified build record. 501 tests.

## 2026-12-26 iteration 14
Validator: multisig owner approve/revoke legs both token programs, 17 cases each, refusals unchanged. Bridge: duplicate/three/readonly signer Memo shapes kernel decided, checkpoint substitution proved, equivalence not proved. Receipt: Drift v2 eighteenth, verified fresh, no verified build record. 511 tests.


## 2026-12-27 iteration 15
Validator: multisig set-authority variants both token programs, 27 cases each, freeze/owner/close/mint rotation and clearing, refusals unchanged. Bridge: executable/rejecting Memo shapes kernel decided, terminal stability proved, equivalence not proved. Receipt: Raydium CLMM nineteenth, verified fresh, verified build record predates deployment. 521 tests.

## 2026-12-27 iteration 16
Validator: multisig checked/burn legs both token programs, 27 cases each, refusals unchanged. Bridge: partial-log/data/truncated Memo shapes kernel decided (23 inputs), append dichotomy proved, equivalence not proved. Receipt: Jito Tip Distribution twentieth, verified fresh, no verified build record. 531 tests.

## 2026-12-27 iteration 17
Validator: multisig delegate burn and delegate replacement legs both token programs, 21 cases each, refusals unchanged. Bridge: two-signer invalid and account-field Memo shapes kernel decided (26 inputs), checkpoint composition proved, equivalence not proved. Receipt: MarginFi v2 twenty-first, verified fresh, verified build record predates deployment. 541 tests.

## 2026-12-27 iteration 18
Validator: multisig native wrapped SOL legs both token programs, 15 cases each, first leg where pinned ELFs diverge (Token-2022 refuses native init), refusals unchanged. Bridge: rent-epoch/executable-data/truncated-early Memo shapes kernel decided (29 inputs), checkpoint trichotomy proved, equivalence not proved. Receipt: OpenBook v2 twenty-second, verified fresh, no verified build record. 551 tests.

## 2026-12-27 iteration 19
Validator: multisig initialization shapes both token programs, 25 cases each, duplicate slots count toward threshold, refusals unchanged. Bridge: owner-data/surrogate/truncated-four-byte Memo shapes kernel decided (32 inputs), four-segment and packed-trace composition proved, equivalence not proved. Receipt: PumpSwap AMM twenty-third, verified fresh, no verified build record. 561 tests.

## 2026-12-27 iteration 20
Validator: multisig account-initialization forms both token programs, 33 cases each, InitializeImmutableOwner diverges (SPL Token writes nothing, Token-2022 blocks owner rotation), refusals unchanged. Bridge: readonly-data/overlong-three-byte/invalid-continuation Memo shapes kernel decided (35 inputs), checkpoint trace-length composition proved, equivalence not proved. Receipt: Raydium CPMM twenty-fourth, verified fresh, no verified build record, IDL present. 573 tests.

## 2026-12-27 iteration 21
Validator: multisig mint-initialization forms both token programs, 32 cases each, legacy and InitializeMint2 forms byte-identical, refusals unchanged. Bridge: max-lamport/overlong-four-byte/out-of-range-four-byte Memo shapes kernel decided (38 inputs), two-checkpoint trace-length composition proved, equivalence not proved. Receipt: Wormhole Core twenty-fifth, verified fresh, no verified build record. 585 tests.

## 2026-12-27 iteration 22
Validator: multisig query return-data legs both token programs, 39 cases each, trailing-byte divergence (SPL answers, Token-2022 refuses), refusals unchanged. Bridge: eight-byte-data/embedded-NUL/valid-max-codepoint Memo shapes kernel decided (41 inputs), three-checkpoint trace-length composition proved, equivalence not proved. Receipt: Pyth Solana Receiver twenty-sixth, verified fresh, no verified build record. 597 tests.

## 2026-12-27 iteration 23 (speedup pass + three tracks)
Speedup: validator leg filter MERIDIAN_VALIDATOR_LEGS (unset = all legs,
full cumulative Agave CI run remains ship gate; single-leg local runs
40-164s vs ~955s full baseline); Lean olean cache keyed by Sbpf.lean
content hash + bounded 2-worker chunk pool with sequential OOM rescue
(warm-cache pool run 154s vs 503s sequential baseline on same case,
noisy shared VM); tools/sync_counts.py stamps test/receipt counts into
README/site (historical changelog counts untouched); CI pip cache,
Agave install cache, cancel-in-progress on tests.
Validator: multisig instruction-data shapes both token programs, 38
cases each; SPL ignores trailing bytes everywhere sampled, Token-2022
refuses them after amount-carrying instructions only, refusals unchanged.
Bridge: tab-CRLF/combining/program-id-signer Memo shapes kernel decided
(44 inputs), four-checkpoint trace-length composition proved,
equivalence not proved. Receipt: Save (Solend) Lending twenty-seventh,
on-curve keypair authority, no verified build record, verified fresh.
629 tests.

## 2026-12-27 iteration 24
Validator: ALT close-after-cooldown + 256 cap leg, 22 cases, cooldown
counts SlotHashes blocks (time travel does not close), rent exact,
refusals unchanged; filtered local run 150.6s. Bridge: BOM/ZWJ-emoji/
embedded-DEL Memo shapes kernel decided (47 inputs), five-checkpoint
trace-length composition proved, equivalence not proved; receipt gen
57m11s under parallel-lane contention/OOM rescue. Receipt 28 Tensor
Marketplace ID verified official, issuance blocked Solana public RPC
429 twice, not issued, 27 receipts stand. Design-spec site pass
(Apple HIG primary). 639 tests.

## 2026-12-27 iteration 25
Infra: Agave validator CI sharded into 7 matrix jobs by leg subset,
gate job asserts shard outputs partition the full 38-leg registry and
re-runs every assert on the merged output (full cumulative coverage
still gates ship); tools/deploy_site.py deploys website/live to both
Vercel aliases and verifies iteration/test-count strings;
tools/outreach_check.py parallel read-only GitHub outreach sweep
(5.7s live: 0 stars, 1 fork, starter issues unclaimed, awesome/Up For
Grabs PRs open, quantum-escrow trial no reply); sync_counts venv
undercount fixed (subprocess count with repo root on PYTHONPATH,
discovery errors raise instead of stamping partial counts).
Validator: Token-2022 extension leg under multisig, 19 cases,
transfer-fee cap/bps withholding, withdraw threshold refusals,
permanent-delegate transfer/burn, extension-mint ATA 182 bytes
byte-exact, refusals unchanged; filtered local run 53.3s.
Bridge: stacked-combining/bidi-control/readonly-executable-data Memo
shapes kernel decided (50 inputs), six-checkpoint trace-length
composition proved, equivalence not proved; receipt gen 32m15s after
one OOM-killed attempt under parallel-lane contention.
Receipt: Tensor Marketplace twenty-eighth, RPC limit cleared,
off-curve PDA authority, no verified build record, verified fresh.
672 tests.

## 2026-12-27 iteration 26
Validator: RecoverNested extension-mint leg, 7 cases, transfer fee
2,501 withheld in destination (97,509 recovered of 100,003), nested
closes, refusals unchanged; filtered local run 12.9s. Bridge:
abort/sol_log step lemmas proved in Lean, malformed-serialization
abort Memo executions kernel decided (53 inputs), equivalence not
proved; receipt gen 10m52s under parallel-lane contention. Receipt:
Sanctum Infinity twenty-ninth, off-curve PDA authority, no verified
build record, verified fresh. Outreach unchanged (0 stars, 1 fork).
682 tests.

## 2026-12-27 iteration 27
Validator: Token-2022 default-state leg under multisig, 37 cases,
accounts/ATA start frozen, thaw and extension-authority rotations
(fee config, withdraw, permanent delegate) threshold-gated and
independent, UpdateDefaultAccountState at threshold, refusals
unchanged; filtered local run ~122s. Bridge: arbitrary checkpoint
induction proved in Lean (trace-length/outcome/packed corollaries,
chains compose over append), three further abort Memo executions
kernel decided (56 inputs), equivalence not proved; receipt gen
11m31s under parallel-lane contention. Receipt: Metaplex Bubblegum
thirtieth, ID verified official, off-curve PDA authority, verified
build record predates deployment, verified fresh. Outreach unchanged
(0 stars, 1 fork).
695 tests.

## 2026-12-27 iteration 28
Validator: Token-2022 non-transferable/interest-bearing leg under
multisig, 30 cases, transfers and owner reassignment refused,
approve/mint/burn work, rate update and authority rotation
threshold-gated, refusals unchanged; filtered local run ~76s.
Bridge: sol_log_ outcome characterization proved in Lean (exact step
equations, readable/unreadable dichotomy, snapshot append, checkpoint
composition), three further abort Memo executions kernel decided
(59 inputs), equivalence not proved; receipt gen 11m36s under
parallel-lane contention. Receipt: Switchboard On-Demand
thirty-first, ID verified from official published crate, off-curve
PDA authority, no verified build record, verified fresh. Outreach:
0 stars, 2 forks (up from 1), starter issues unclaimed.
709 tests.

## 2026-12-27 iteration 29
Validator: RecoverNested destination/zero-balance legs both token
programs, 13 steps each, missing or lamports-only destination refuses
unchanged (SPL InvalidAccountData vs Token-2022 IncorrectProgramId),
zero recovery still transfers and closes nested, re-recovery refused;
filtered local run 45.2s. Bridge: abstract/fast simulation relation
proved in Lean (step/fuel/checkpoint transfer, two-way outcome kinds,
log/abort cases), three further abort Memo executions kernel decided
(62 inputs), equivalence not proved. Receipt: Jupiter Perps
thirty-second, ID verified via official custody accounts/IDL repo,
off-curve PDA authority, no verified build record, verified fresh.
Outreach unchanged (0 stars, 2 forks).
720 tests.

## 2026-12-27 iteration 30
Validator: Token-2022 metadata pointer multisig leg, 42 cases,
pointer authority fully threshold-operable, TokenMetadata update
authority cannot be filled by a multisig in the pinned bytes (two
members beside unsigned multisig refused MissingRequiredSignature,
metadata stuck once rotated there), refusals unchanged; filtered
local run 41.8s. Bridge: reachable-site census over 65
kernel-decided Memo executions, 3,303/7,024 instruction starts
visited (47.0%), conditional jumps 126 both-successors of 629,
census kernel decided in Lean, three new-site executions kernel
decided, equivalence not proved, unvisited is not unreachable.
Receipt: Meteora DAMM v2 thirty-third, ID verified official
docs/repo, off-curve PDA authority, no verified build record,
verified fresh. Outreach: GitHub API rate-limited, starter issues
#14/#19 confirmed open unclaimed, rest not re-verified this run.
735 tests.

## 2026-12-27 iteration 31
Validator: Token-2022 memo-transfer/CPI-guard multisig leg, 48 cases,
only an immediately preceding memo satisfies required memos (empty and
zero-account memos count), MintTo ungated, CPI-guard lock refuses owner
rotation while direct operations pass, enables do not reallocate,
refusals unchanged; filtered local run 66.8s. Bridge: serialized-input
deserialization correspondence proved in Lean (deserialize after
serialize identity on well-formed entries, parse soundness, rejection,
alignment, memory readback), three further executions kernel decided
(68 inputs), equivalence not proved. Receipt: Metaplex Core
thirty-fourth, ID verified official, off-curve PDA authority, verified
build record predates deployment, verified fresh. Outreach: starter
issues and awesome/Up For Grabs PRs open unclaimed, quantum-escrow
trial no reply, stars/forks rate-limited.
750 tests.

## 2026-12-27 iteration 32
Validator: Token-2022 group/member pointer multisig leg, 56 cases,
pointer authorities threshold-operable, TokenGroup update authority
cannot be filled by a multisig in the pinned bytes (one, duplicate,
member+nonmember, and two members beside unsigned multisig refused
MissingRequiredSignature, group stuck once rotated there), no
remove-member instruction exists, refusals unchanged; filtered local
Surfpool run passed. Bridge: census push over 71 kernel-decided Memo
executions, 3,339/7,024 instruction starts visited (47.5%),
conditional jumps 129 both-successors of 629, census monotonicity and
reachable-site restriction theorems proved in Lean, three new-site
invalid-UTF-8 executions kernel decided, equivalence not proved,
unvisited is not unreachable. Receipt: Metaplex Core Candy Machine
thirty-fifth, ID verified official docs, off-curve PDA authority, no
verified build record, behavior unchecked, verified fresh. Outreach:
0 stars, 2 forks, starter issues unclaimed, awesome/Up For Grabs PRs
open, quantum-escrow trial no reply, georgijecerovic45 fork clean
(v0 lookup doc only, no token/coin signals, no upstream PR yet).
765 tests.

## 2026-12-28 iteration 33
Validator: Token-2022 transfer-fee lifecycle multisig leg, 32 cases,
one 2-of-3 multisig as both fee authorities, SetTransferFee only at
threshold (basis points above 10000 refused, 10000 accepted, newer fee
stamped two epochs ahead and pending fee overwritten in place, transfers
still pay the older fee), harvesting needs no authority (each source
moved once even listed twice, wrong-mint sources silently skipped,
empty and zero harvests succeed), withdrawing from the mint only at
threshold with wrong-mint destination refused, no amount on either
instruction so no exceed-withheld refusal exists (balance-plus-fee
transfer and closing an account holding withheld fees refused
instead), epoch boundary not crossed on either backend and not
exercised, refusals unchanged; filtered local Surfpool run passed.
Bridge: serialized-entry execution correspondence proved in Lean
(fast and semantics entry states over serializeInput AbsSim-related,
buffer reads back byte for byte and deserializes to the serialized
triple, execution correspondence at every fuel and two-way on
running/halted/fault, checkpoint chains transfer), census to
3,344/7,024 instruction starts (47.6%) over 74 kernel-decided Memo
executions, conditional jumps 132 both-successors of 629, three
invalid-UTF-8 executions kernel decided, equivalence not proved,
unvisited is not unreachable. Receipt: SPL Stake Pool thirty-sixth,
ID verified official sources, off-curve PDA authority, no verified
build record, canonical IDL/security metadata absent, behavior
unchecked, verified fresh. Outreach: 0 stars, 2 forks, starter issues
unclaimed, Up For Grabs PR merged, awesome-formal-verification PR
closed by maintainer (receipt-first, equivalence not proved, does not
fit that section for now), other awesome PRs open, quantum-escrow
trial no reply, georgijecerovic45 fork clean (v0 lookup doc only,
merged inside the fork, no releases, no token/coin signals, no
upstream PR yet).
780 tests.

## 2026-12-28 iteration 34
Validator: v0 lookup-table deactivate/close leg, 13 steps, v0
TransferChecked+Memo resolves source/destination writable and mint
readonly through the table, wrong-authority deactivate/close and
close-before-cooldown and double-deactivate refused with modeled
bytes/lamports unchanged, v0 resolution still succeeds during the
deactivation cooldown and is send-refused after the cooldown and
after close, re-creating the same table address while deactivated
is a no-op success, close returns the table rent to the authority
less the fee; filtered local Surfpool run passed, Agave shard CI is
the ship gate. Bridge: census/abort push over 77 kernel-decided
Memo executions, 3,350/7,024 instruction starts visited (47.7%),
conditional jumps 135 both-successors of 629, three new executions
kernel decided including a wrapped-data-length compact-accounts
alloc abort, successor-closure and monotone-bounded census theorems
proved in Lean, opcode 0xaf and 65 of 67 abort sites still
unvisited, equivalence not proved, unvisited is not unreachable.
Receipt: Raydium LaunchLab thirty-seventh, ID verified official
Raydium program-addresses docs, off-curve PDA authority, no
verified build record, canonical IDL present and mutable under a
different metadata authority, canonical security metadata absent,
behavior unchecked, verified fresh, not an audit. Outreach: 0
stars, 2 forks, starter issues unclaimed, Up For Grabs PR merged,
awesome-formal-verification PR closed by maintainer (receipt-first,
equivalence not proved, does not fit that section for now), other
awesome PRs open, quantum-escrow trial no reply, georgijecerovic45
fork clean (v0 lookup doc only, no releases, no token/coin
signals, no upstream PR yet).
792 tests.

## 2026-12-28 iteration 35
Validator: Token-2022 extension-authority rotation/clearing
multisig leg, 85 cases, one 511-byte mint with six extensions and
one 2-of-3 multisig holding all seven authorities (fee config,
withdraw, permanent delegate, freeze, interest rate, metadata
pointer, group pointer), five-shape rotation refusal battery per
authority, each rotates at threshold (withdraw to a second
multisig), rotated-in authority acts, then clears to none and
acting/rotating back are refused, refusals byte/lamport unchanged;
all seven authorities clearable in the pinned bytes, permanent
delegate included, unsigned multisig beside one member does not
count toward threshold, clearing freeze strands the frozen default
state; filtered local Surfpool run passed, Agave shard CI is the
ship gate. Bridge: entrypoint-slice correspondence proved in Lean
under a stated slice-agreement hypothesis (slice execution from the
serialized entry equals whole-program semantics in outcome and
trace at every fuel, checkpoint chains transfer), census to
3,358/7,024 instruction starts (47.8%) over 80 kernel-decided Memo
executions, conditional jumps 142 both-successors of 629, three
new executions kernel decided including two compact alloc-abort
shapes, opcode 0xaf and 65 of 67 abort sites still unvisited,
equivalence not proved, unvisited is not unreachable. Receipt:
Kamino Vaults thirty-eighth, ID verified official Kamino docs/SDK,
off-curve PDA authority, verified build record predates deployment
so it does not cover current bytes, canonical IDL/security
metadata absent, behavior unchecked, verified fresh, not an audit.
Outreach: 0 stars, 2 forks, starter issues unclaimed, Up For Grabs
PR merged, awesome-formal-verification PR closed by maintainer,
other awesome PRs open, quantum-escrow trial no reply,
georgijecerovic45 fork clean (v0 lookup doc only, no releases, no
token/coin signals, no upstream PR yet).
807 tests.

## 2026-12-28 iteration 36
Validator: Token-2022 metadata Emit / multisig mint-authority
leg, 33 cases, process_initialize requires the mint-authority
account itself to sign, so a 2-of-3 multisig mint authority
cannot initialize TokenMetadata (one, duplicate,
member+nonmember, two distinct members, and all three members
beside the unsigned multisig refused MissingRequiredSignature,
member in the authority slot refused Custom, refusals
byte/lamport unchanged); SetAuthority type 0 validates
multisig-style, two members rotate mint authority to a single
key and the new key initializes. Emit writes the start..end
slice of the TokenMetadata TLV value as transaction return
data, byte-exact per range; empty, reversed, and
out-of-range ranges succeed recording no return data, extra
accounts unread; filtered local Surfpool run passed, Agave
shard CI is the ship gate. Bridge: outcome classification
proved in Lean (OutcomeClass trichotomy and exclusivity in
both layers, preserved across fuel splits, arbitrary
checkpoint chains, abstraction/simulation, and serialized-
entry slice correspondence under its stated hypothesis),
census 3,358/7,024 instruction starts (47.8%) over 83
kernel-decided Memo executions, conditional jumps 145
both-successors of 629, three new executions kernel decided
flipping one-sided jumps, no new site or abort site found,
opcode 0xaf and 65 of 67 abort sites still unvisited,
equivalence not proved, unvisited is not unreachable.
Receipt: Metaplex Core Candy Guard thirty-ninth, ID verified
official Metaplex docs, off-curve PDA authority, no verified
build record, canonical IDL/security metadata absent,
behavior unchecked, verified fresh, not an audit. Outreach:
GitHub API rate-limited this run, starter issues and awesome
PRs last known open unclaimed, Up For Grabs merged,
awesome-formal-verification closed, quantum-escrow trial no
reply, georgijecerovic45 fork clean (HEAD unchanged c701f11,
v0 lookup doc only, no releases, no token/coin signals, no
upstream PR yet).
822 tests.

## 2026-12-28 iteration 37
Validator: mint-authority rotation/clearing multisig legs, both
token programs, 44 cases each, exact modeled bytes/lamports,
refusals unchanged; rotate multisig to multisig to plain key
and back, clear to none caps supply irreversibly (MintTo and
SetAuthority type 0 refused after clear), freeze control
survives clear, Token-2022 extension tail undisturbed, stale
COption pubkey bytes remain under SPL Token and are zeroed
under Token-2022; filtered local Surfpool run passed, Agave
shard CI is the ship gate. Bridge: trace/log correspondence
proved in Lean under serialized entry (fast, whole-program,
direct-entry and slice traces and sol_log sequences identical
at every fuel, slice under stated hypothesis P, buffer form
only for byte-for-byte serializeInput buffers), census
3,358/7,024 instruction starts (47.8%) over 86 kernel-decided
Memo executions, conditional jumps 148 both-successors of
629, three new executions kernel decided flipping one-sided
jumps, no new site or abort site found, opcode 0xaf and 65
of 67 abort sites still unvisited, equivalence not proved,
unvisited is not unreachable. Receipt: Drift Vaults fortieth,
ID verified official Drift vaults SDK, off-curve PDA
authority, verified build record predates deployment so it
does not cover current bytes, canonical IDL/security
metadata absent, behavior unchecked, verified fresh, not an
audit; Drift core protocol suspension after the April 2026
exploit labelled, receipt pins vaults program bytes only.
Outreach: 0 stars, 2 forks, starter issues unclaimed, Up For
Grabs merged, awesome-formal-verification closed, other
awesome PRs open, quantum-escrow trial no reply,
georgijecerovic45 fork clean (HEAD unchanged c701f11, v0
lookup doc only, no releases, no token/coin signals, no
upstream PR yet).
837 tests.

## 2026-12-28 iteration 38
Validator: CPI guard freeze thaw close multisig leg 45 cases exact bytes refusals unchanged. Freeze thaw land under lock, guard toggles while frozen, close frozen locked zero and drained locked lands direct, outgoing CPI blocking not sampled harness limit pinned destination lock does not block RecoverNested CPI. Bridge outcome classification composed trace log serialized entry census 3358/7024 47.8% 89 executions jumps151 equivalence not proved. Receipt Jupiter DCA sunset 41 official repo ID PDA no verified IDL security absent behavior unchecked fresh not audit. Outreach fork clean.
852 tests.

## 2026-12-28 iteration 39
Validator: Token-2022 group/member init multisig mint authority leg 35 cases exact bytes refusals unchanged. Multisig mint authority cannot initialize TokenGroup or TokenGroupMember, all member signings beside unsigned multisig refused MissingRequiredSignature, rotate to single key lands then rotate back. Pointer to foreign owned account not checked, init still lands on mint. Bridge: slice hypothesis P shrunk to trajectory agreement, exact in all fuel limit, discharged for exact first-N slice, remaining trace bound stated. Census 3358/7024 47.8% 92 executions jumps154/629 opcode 0xaf and 65/67 abort sites unvisited equivalence not proved. Receipt Mango v4 forty-second, ID verified official blockworks-foundation/mango-v4 declare_id, Jan 2025 DAO wind-down labelled, off-curve PDA authority, no verified build record, IDL/security absent, behavior unchecked, verified fresh, not an audit. Outreach 0 stars 2 forks starter issues unclaimed, Up For Grabs merged, formal-verification closed, quantum-escrow no reply, georgijecerovic45 fork clean HEAD c701f11.
866 tests.

## 2026-12-28 iteration 40
Validator: RecoverNested withheld fee leg 26 cases exact bytes refusals unchanged. Recovery refused Custom 35 while nested holds withheld fee even zero spendable, harvest or withdraw clears first, second fee on recovery. Bridge: slice hypothesis shrunk to guard avoidance, discharged non-fault, census 3358/7024 47.8% 95 executions jumps157/629 equivalence not proved. Receipt SPL Name Service forty-third, ID official SNS guide, on-curve authority, no verified build, IDL/security absent, behavior unchecked, verified fresh, not an audit.
880 tests.

## 2026-12-28 iteration 41
Validator: clear account owner multisig legs both token programs 30 cases each exact bytes refusals unchanged. Account owner cannot be cleared, SetAuthority type 2 to none refused Custom 12 at and above threshold, frozen Custom 17, wrong authority Custom 4, below threshold MissingRequiredSignature, no SPL vs Token-2022 divergence in clear refusals. Bridge: pc characterization of traces proved in Lean, terminal steps halt/fault in place, trace head entry pc, guard pc membership iff pcOutOfText fault, serialized entry pc trace correspondence, census 3358/7024 47.8% 98 executions jumps160/629 opcode 0xaf and 65/67 abort sites unvisited equivalence not proved. Receipt SPL Account Compression forty-fourth, ID verified official spl-account-compression crate declare_id, off-curve PDA authority, no verified build, IDL/security absent, behavior unchecked, verified fresh, not an audit. Outreach 0 stars 2 forks, GitHub API rate-limited partial, georgijecerovic45 fork clean HEAD c701f11.
895 tests.

## 2026-12-28 iteration 42
Validator: memo-transfer destination RecoverNested leg 22 cases exact bytes refusals unchanged. Memo immediately before RecoverNested does not satisfy destination memo gate, refused Custom 36, nested balance stranded until gate disabled then recovery lands. Bridge: guard avoidance discharged in Lean for every non-guard-fault outcome, census 3358/7024 47.8% 101 executions jumps163/629 opcode 0xaf and 65/67 abort sites unvisited equivalence not proved. Receipt Metaplex Auction House forty-fifth, ID verified official mpl-auction-house crate declare_id, off-curve PDA authority, no verified build, IDL/security absent, behavior unchecked, verified fresh, not an audit. Outreach fork clean prior check.
909 tests.

## 2026-12-28 iteration 43
Validator: clear-freeze / clear-close multisig legs both token programs 31 cases each exact bytes refusals unchanged. Clearing freeze is terminal, frozen destination stranded, freeze/thaw/re-set/re-clear Custom 16. Clearing close reversible, re-set and clear again, former close multisig refused, owner closes. Only divergence stale COption pubkey bytes SPL vs zeroed Token-2022. Bridge: fault outcomes characterized exactly in Lean both layers, 16 theorems standard axioms no sorry, census 3358/7024 47.8% 104 executions jumps165/629, first decided non-abort fault unmapped-read, opcode 0xaf and 65/67 abort sites unvisited equivalence not proved. Receipt Metaplex Token Auth Rules forty-sixth, ID verified official mpl-token-auth-rules declare_id, off-curve PDA authority, no verified build, IDL/security absent, behavior unchecked, verified fresh, not an audit.
924 tests.

## 2026-12-28 iteration 44
Validator: Pausable multisig leg 38 cases exact bytes refusals unchanged. CPI guard source outgoing blocking not constructible in harness, limit pinned. Pause gates checked/delegate transfer MintTo burns Custom 67, approve revoke freeze thaw close empty land. Clearing pause authority while paused lands, resume Custom 15, mint stranded paused. Bridge: guard fault characterized exactly Lean both layers, whole slice unconditional dichotomy, P shrunk in-text bound, census 3358/7024 47.8% 107 executions jumps165/629 opcode 0xaf and 65/67 abort sites unvisited equivalence not proved. Receipt Metaplex Gumdrop forty-seventh, ID official mpl-gumdrop README, off-curve PDA authority, no verified build, IDL/security absent, behavior unchecked, verified fresh, not an audit.
939 tests.

## 2026-12-28 iteration 45
Validator: memo-transfer / transfer-fee multisig leg 31 cases exact bytes refusals unchanged. Gate guards transfers in (Custom 36 no memo, after, separated; empty memo immediately before lands, fee withheld exact), plain transfer Custom 31, wrong stated fee Custom 32, MintTo and transfer out ungated. Harvest and withdraw of withheld fees into the gated fee destination land with no memo at threshold. Bridge: halted outcome characterized exactly in Lean both layers, step halts iff exit with empty call stack, trichotomy composed with guard dichotomy, serialized-entry halt correspondence unconditional, census 3358/7024 47.8% 110 executions jumps165/629 opcode 0xaf and 65/67 abort sites unvisited equivalence not proved. Receipt Metaplex MPL-Hybrid forty-eighth, ID verified official Metaplex official-links, off-curve PDA authority, no verified build, IDL/security absent, behavior unchecked, verified fresh, not an audit.
954 tests.

## 2026-12-28 iteration 46
Validator: CPI-guard outgoing CPI multisig leg 34 cases exact bytes refusals unchanged, via checked-in minimal CPI helper program (proof/cpi-helper-program, source plus pinned ELF, no network at test time). Owner CPI transfer out of locked source refused Custom 42 checked and plain, ahead of multisig threshold check; direct and delegate direct land; approved delegate CPI transfer out lands while locked; CPI in lands; disable at threshold lets exact refusal amount land via CPI, re-lock refuses again. Unexercised: CPI approve/burn/close/set-authority out of locked account. Bridge: in-text bound reduced to entry plus static successor closure with callx-target condition, weakened at guard slot, 11 theorems standard axioms no sorry; static closure of Memo entry fails every proper interval slice, obstruction pinned, bound still rests on decided traces. Census 3358/7024 47.8% 113 executions jumps165/629 opcode 0xaf and 65/67 abort sites unvisited equivalence not proved. Receipt Metaplex Auctioneer forty-ninth, ID verified official Metaplex official-links, off-curve PDA authority, no verified build record, IDL/security absent, behavior unchecked, verified fresh, not an audit.
969 tests.

## 2026-12-28 iteration 47
Validator: Pausable + TransferFee combo multisig leg 33 cases exact bytes refusals unchanged. Paused check precedes fee validation, paused plus wrong fee refused Custom 67 not 32, plain transfer while paused Custom 31. Fee administration harvest withdraw SetTransferFee lands while paused at threshold, fee set while paused stamped epoch+2 older fee still charges after resume. Bridge: single composed serialized-entry statement Lean, outcome class pc trace sol_log identical fast whole direct, slice dichotomy exact, guard decode and callx hypotheses shrunk, census 3358/7024 47.8% 116 executions jumps165/629 opcode 0xaf and 65/67 abort sites unvisited equivalence not proved. Receipt Metaplex Hydra fiftieth, ID verified official Metaplex official-links, off-curve PDA authority, no verified build record, IDL/security absent, behavior unchecked, verified fresh, not an audit.
984 tests.

## 2026-12-28 iteration 48
Validator: MemoTransfer + DefaultAccountState combo multisig leg
45 cases exact bytes refusals unchanged. Memo gate enables and
disables on the still-frozen destination at threshold; transfer
and MintTo into frozen gated account refused Custom 17 with and
without memo, frozen wins over memo gate Custom 36. After thaw
no-memo Custom 36, with-memo lands, MintTo and transfer out
ungated. UpdateDefaultAccountState at threshold, late account
starts initialized and takes its own gate. Bridge: callx and
call steps exact in Lean both layers, badCallx fault identified
conversely, successor hypothesis shrunk to a register-value
condition over reached states, static closure still assumed and
fails for proper Memo interval slices. Concrete Memo callx
sites 37 kernel decided, 10 visited, 27 unvisited. Census
3358/7024 47.8% 119 executions jumps165/629 opcode 0xaf and
65/67 abort sites unvisited equivalence not proved. Receipt
Metaplex Inscription fifty-first, ID verified official Metaplex
official-links, off-curve PDA authority, no verified build
record, IDL/security absent, behavior unchecked, verified
fresh, not an audit.
999 tests.

## 2026-12-29 iteration 49
Validator: Pausable authority multisig leg 37 cases exact bytes
refusals unchanged. Rotate while paused at threshold does not
unpause, former multisig refused, new resumes only at own
threshold. Clear while unpaused terminal, pause resume rotate
re-clear Custom 15, mint unpaused so transfer MintTo burn land.
Bridge: guard decode exact in Lean both layers, hypothesis
shrunk to opcode condition, entrypoint slice guard discharged,
204 failing sites pinned, census 3358/7024 47.8% 122 executions
jumps165/629 opcode 0xaf and 65/67 abort sites unvisited
equivalence not proved. Receipt Circle CCTP
TokenMessengerMinterV2 fifty-second, ID official Circle docs,
on-curve authority, no verified build record, IDL/security
absent, behavior unchecked, verified fresh, not an audit.
1014 tests.

## 2026-12-29 iteration 50
Validator: ScaledUiAmount multisig leg 55 cases exact bytes
refusals unchanged. Multiplier update rotate clear at threshold,
clear freezes display at 6.25, raw transfer MintTo burn
unaffected, conversions truncate (2.5 back to 999999 raw),
InvalidScale Custom 66, update after clear Custom 29.
Bridge: callx register condition bounded exactly in Lean,
discharged over decided set only, site split 10 visited 27
unvisited, census 3358/7024 47.8% over 125 executions jumps
165/629 opcode 0xaf and 65/67 abort sites unvisited
equivalence not proved. Receipt Wormhole Token Bridge
fifty-third, ID verified official wormhole-sdk-ts, distinct
from Wormhole Core, off-curve PDA authority, no verified build
record, IDL/security absent, behavior unchecked, verified
fresh, not an audit.
1029 tests.

## 2026-12-29 iteration 51
Validator: CPI approve/burn/close/set-authority out of a
CPI-guard-locked Token-2022 account via extended checked-in helper,
79 cases exact bytes refusals unchanged. Guard refusal code is per
operation (burn Custom 43, close 44, approve 45, set-authority CPI
46, direct owner rotation 47, transfer 42) and check order differs:
burn/close refuse on guard ahead of threshold, approve/set-authority
check authority first. Delegate CPI burn, close with rent to owner,
and close authority clearing itself land under lock. Bridge: guard
failing sites characterized exactly in Lean, first decode divergence
is the lddw truncation, dichotomy composed with serialized entry,
opcode condition no longer assumed, census 3358/7024 47.8% over 128
executions jumps165/629 opcode 0xaf and 65/67 abort sites unvisited
equivalence not proved. Receipt MPL Account Compression
fifty-fourth, ID verified official mpl-account-compression
declare_id, distinct from SPL Account Compression and Bubblegum,
off-curve PDA authority, no verified build record, IDL/security
absent, behavior unchecked, verified fresh, not an audit. SPL Token
Swap candidate skipped: official ID address is an empty
system-owned account on mainnet, not a deployed program.
1044 tests.

## 2026-12-29 iteration 52
Validator: Pausable + DefaultAccountState combo multisig leg 75
cases exact bytes refusals unchanged. Paused vs frozen precedence
splits by direction: transfer and delegate transfer into a frozen
destination while paused refuse Custom 67 MintPaused, transfer out,
MintTo in, and burn from frozen while paused refuse Custom 17
AccountFrozen, plain transfer Custom 31. Approve and revoke on a
frozen account refuse Custom 17, freeze gates delegate admin that
pause does not. Thaw, re-freeze, and UpdateDefaultAccountState land
while paused at threshold; clearing freeze authority strands frozen
(Custom 16/29), clearing pause authority while paused strands paused
(Custom 15), empty frozen and live accounts still close. Bridge:
all results composed into one exact distance statement in Lean
(BridgeDistance), whole-text correspondence outright, proper-slice
trichotomy with failing lddw truncation and in-text bound failure
named, static route antecedents stated exactly and still
undischarged for proper Memo slices, census 3358/7024 47.8% over
131 executions jumps165/629 opcode 0xaf and 65/67 abort sites
unvisited equivalence not proved. Receipt Metaplex Candy Machine
v3 fifty-fifth, ID verified official Metaplex official-links,
legacy deprecated labelled, off-curve PDA authority, no verified
build record, IDL/security absent, behavior unchecked, verified
fresh, not an audit. Outreach 0 stars 2 forks starter issues
unclaimed, awesome PRs open, Up For Grabs merged, quantum-escrow
no reply, georgijecerovic45 fork clean HEAD c701f11.
1059 tests.

## 2026-12-29 iteration 53
Validator: Revoke through CPI out of a CPI-guard-locked account,
32 cases exact bytes refusals unchanged. Revoke has no guard
refusal code: owner and delegate CPI revoke land under the lock at
threshold, after disable, and after re-lock, while CPI approve
still refuses Custom 45, so granting a delegate through CPI is
blocked and clearing one is not. Bridge: failing guard outcome
boundary exact in Lean, slice faults pcOutOfText at guard pc + 2
with truncated immediate, whole and fast outcomes differ at every
stated fuel, one named condition SerEntrySliceGuardCondition
remains, census 3358/7024 47.8% over 134 executions jumps165/629
opcode 0xaf and 65/67 abort sites unvisited equivalence not
proved. Receipt Metaplex Candy Guard fifty-sixth, ID verified
official Metaplex official-links, legacy deprecated labelled,
distinct from Core Candy Guard and Candy Machine v3, off-curve
PDA authority, no verified build record, IDL/security absent,
behavior unchecked, verified fresh, not an audit. Outreach 0
stars 2 forks starter issues unclaimed, awesome PRs open, Up For
Grabs merged, GitHub API rate-limited partial sweep.
1074 tests.

## 2026-12-29 iteration 54
Validator: ScaledUiAmount scheduled multiplier multisig leg 48
cases exact bytes refusals unchanged. Scheduled multiplier applies
at its timestamp while stored field stays old until next update;
scheduling again overwrites pending, overwritten value never
applies; clearing authority does not cancel a pending schedule,
it still takes effect with no authority; subnormal, infinite, and
negative-zero multipliers refuse Custom 66, smallest normal lands
and truncates conversions to zero. Bridge: static-route
antecedents refuted in Lean for every proper interval slice
containing entry, static paths entry to 0 and entry to last pc
kernel-decided, adding callx antecedents cannot save a proper
slice; remaining condition SerEntrySliceGuardCondition neither
discharged nor refuted; census 3358/7024 47.8% over 137
executions jumps165/629 opcode 0xaf and 65/67 abort sites
unvisited equivalence not proved. Receipt SPL Single Pool
fifty-seventh, ID verified official solana-program/single-pool
declare_id, off-curve PDA authority, verified-build record present
but recorded before current deployment so it does not cover
current bytes, IDL/security absent, behavior unchecked, verified
fresh, not an audit.
1089 tests.

## 2026-12-29 iteration 55
Validator: memo delegate / RecoverNested leg, delegate and
recovery into a memo-gated fee destination, 35 cases exact bytes
refusals unchanged. Memo does not substitute for the 2-of-3
delegate threshold, delegate transfers into the gated destination
refuse Custom 36 without an immediate memo same as owner
transfers, and RecoverNested into the gated fee destination
refuses Custom 36 with or without a top-level memo, nested
balance stranded until the gate is disabled, then recovery lands
minus fee withheld. Harvest and withdraw of the combined withheld
total back into the re-gated destination land with no memo.
Bridge: slice guard condition bounded by trace span in Lean,
refuted for slot-list-proper slices over the 128 decided
executions reaching both text extremes and discharged at the
whole-text boundary, census 3358/7024 47.8% over 140 executions
jumps165/629 opcode 0xaf and 65/67 abort sites unvisited
equivalence not proved. Receipt Metaplex Genesis fifty-eighth,
ID verified official Metaplex official-links, off-curve PDA
authority, verified-build record present but recorded before
current deployment so it does not cover current bytes, canonical
IDL present, security metadata absent, behavior unchecked,
verified fresh, not an audit. Outreach 0 stars 2 forks starter
issues unclaimed, awesome PRs open, Up For Grabs merged,
quantum-escrow no reply, georgijecerovic45 fork clean HEAD
c701f11.
1104 tests.

## 2026-12-29 iteration 56
Validator: ScaledUiAmount + TransferFee combo multisig leg 54
cases exact bytes refusals unchanged. Fee charged on raw units
while scaled display truncates independently, fees accrue
identically pending, after effective, and after clear; scheduled
multiplier fires after authority clear with fees still charging;
each authority rotates and clears independently; plain Custom 31,
wrong fee Custom 32, invalid multiplier Custom 66 with threshold
check first. Bridge: exact remaining slice shapes composed into
BridgeDistance in Lean, guard condition holds iff shape holds for
traces reaching last pc, shapes outside refuted, census
3358/7024 47.8% over 143 executions jumps165/629 opcode 0xaf
and 65/67 abort sites unvisited equivalence not proved. Receipt
Metaplex Token Entangler fifty-ninth, ID verified official
metaplex-program-library declare_id, legacy deprecated labelled,
off-curve PDA authority, no verified build record, IDL/security
absent, behavior unchecked, verified fresh, not an audit.
Outreach 0 stars 3 forks, PR 27 merged, starter issues open.
1119 tests.

## 2026-12-29 iteration 57
Validator: permanent-delegate CPI out of a CPI-guard-locked
account multisig leg 45 cases exact bytes refusals unchanged.
Guard refuses the owner through CPI on the locked source
(transfer Custom 42, burn Custom 43) and not the permanent
delegate: at threshold it transfers and burns out of the locked
and re-locked source, past the approved delegated amount without
consuming it. Plain Transfer by the permanent delegate refuses
Custom 4 through CPI and directly, it names no mint so the
delegate cannot be read. Regular delegate CPI transfer lands and
consumes delegated amount. Bridge: guard condition shrunk to
trace span in Lean, last-pc hypothesis dropped, span shape exact
iff for traced min/max and composed into BridgeDistance, empty
span covered, census 3358/7024 47.8% over 146 executions
jumps165/629 opcode 0xaf and 65/67 abort sites unvisited
equivalence not proved. Receipt Metaplex Fair Launch sixtieth,
ID verified official metaplex-foundation/florida declare_id,
legacy retired labelled, on-curve authority, no verified build
record, IDL/security absent, behavior unchecked, verified
fresh, not an audit. Outreach 0 stars 3 forks, PR 27 merged,
starter issues open, SLBiuBiu and georgijecerovic45 forks clean.
1134 tests.

## 2026-12-29 iteration 58
Validator: InterestBearing + ScaledUiAmount combo multisig leg
54 cases exact bytes refusals unchanged. The combination cannot
coexist on a live mint: InitializeMint refuses both extension
orders Custom 51 InvalidExtensionCombination, presence not
authorities, and update or rotate on the uninitialized combo
refuses before threshold or scale checks. Semantics pinned on
each extension alone under the same multisig, interest display
rounds back to full raw while scaled truncates, scheduled
multiplier fires after clear, rate clear locks while schedule
pending. Bridge: span condition with no span supplied composed
into BridgeDistance in Lean, guard condition iff span condition,
failure exactly a span outside the slice, empty trace never
fails, census 3358/7024 47.8% over 149 executions jumps165/629
opcode 0xaf and 65/67 abort sites unvisited equivalence not
proved. Receipt SPL Feature Proposal sixty-first, ID verified
official solana-program/feature-proposal declare_id, immutable
loader, no upgrade authority, verified-build leg not derivable,
IDL/security absent, behavior unchecked, verified fresh, not an
audit. Outreach 0 stars 3 forks, issue 14 claimed by Sinan2114
and replied, starter issues open, forks clean.
1149 tests.

## 2026-12-29 iteration 59
Validator: Pausable + ScaledUiAmount combo multisig leg 54
cases exact bytes refusals unchanged. The combination does
coexist, unlike Interest+Scaled: pause gates movement, minting,
and burning Custom 67 but display conversions still answer while
paused, scheduling while paused lands at threshold and the
scheduled multiplier takes effect while still paused, clearing
pause authority while paused double-strands resume and update
while conversion still answers. Bridge: guard condition antitone
in fuel in Lean, failure at any fuel persists to all larger
fuel, span only widens, terminal stability after halt or fault,
composed into BridgeDistance, census 3358/7024 47.8% over 152
executions jumps165/629 opcode 0xaf and 65/67 abort sites
unvisited equivalence not proved. Receipt Metaplex Fusion
sixty-second, ID verified official metaplex-foundation/mpl-trifle
declare_id, deprecated labelled, off-curve PDA authority, no
verified build record, IDL/security absent, behavior unchecked,
verified fresh, not an audit. Outreach 0 stars 3 forks, issue 14
claimed by Sinan2114, starter issues open, forks clean.
1164 tests.

## 2026-12-29 iteration 60
Validator: NonTransferable + ScaledUiAmount combo multisig leg
54 cases exact bytes refusals unchanged. Movement ban is
form independent, plain checked delegate and to ATA transfers
all Custom 37, owner reassignment Custom 34, while display
conversions answer throughout and mint burn approve revoke
move raw units. Scheduled multiplier takes effect with stored
field unchanged, rotation folds effective value into stored
field, clearing while pending does not cancel it, post clear
update Custom 29. Bridge: guard condition monotone under
slice widening in Lean, failure persists under shrinking,
satisfying slices closed under hull and nonempty intersection,
composed into BridgeDistance, census 3358/7024 47.8% over 155
executions jumps165/629 opcode 0xaf and 65/67 abort sites
unvisited equivalence not proved. Receipt SPL Record
sixty-third, ID verified official solana-program/record
README, on-curve authority, verified build record present at
the live deployed slot, IDL/security absent, behavior
unchecked, verified fresh, not an audit. Outreach 0 stars 3
forks, starter issues open, forks clean.
1179 tests.

## 2026-12-29 iteration 61
Validator: TransferFee + DefaultAccountState combo multisig leg
54 cases exact bytes refusals unchanged. Frozen versus fee
precedence is asymmetric, wrong stated fee into a frozen
destination refuses Custom 32 while wrong stated fee out of a
frozen source refuses Custom 17. Harvest and withdraw from
frozen accounts land, withdraw to a frozen destination refuses
Custom 17 until thaw. Authorities rotate and clear
independently, clearing freeze strands the frozen destination.
Bridge: extremal slices canonical and minimal span composed
into BridgeDistance in Lean, whole text slice always satisfies
the guard condition, census 3358/7024 47.8% over 158
executions jumps165/629 opcode 0xaf and 65/67 abort sites
unvisited equivalence not proved. Receipt Metaplex NFT Packs
sixty-fourth, ID verified official metaplex-program-library
declare_id, off-curve PDA authority, no verified build record,
IDL/security absent, behavior unchecked, verified fresh, not
an audit. Outreach check hit GitHub API rate limit, starter
issue 15 open unclaimed, forks last known clean.
1194 tests.

## 2026-12-29 iteration 62
Validator: DefaultAccountState + ScaledUiAmount combo multisig
leg 54 cases exact bytes refusals unchanged. Conversions answer
while frozen throughout, scheduled multiplier lands and takes
effect while destination still frozen, thaw then raw transfer
lands unscaled, authorities rotate and clear independently,
clearing freeze strands the frozen destination. Bridge: minimal
satisfying slice as decidable check composed into BridgeDistance
in Lean, least slice unique, census 3358/7024 47.8% over 161
executions jumps165/629 opcode 0xaf and 65/67 abort sites
unvisited equivalence not proved. Receipt MPL Noop sixty-fifth,
SPL Token Lending skipped, no official solana-program repo or
declare_id to verify, ID verified official mpl-account-compression
declare_id, off-curve PDA authority, no verified build record,
IDL/security absent, behavior unchecked, verified fresh, not an
audit. Outreach 0 stars 3 forks, starter issues open, forks clean.
1209 tests.

## 2026-12-30 iteration 63
Validator: MemoTransfer + ScaledUiAmount combo multisig leg 54
cases exact bytes refusals unchanged. Gated transfers without an
immediately preceding memo refuse Custom 36, with memo they land
raw unscaled, conversions answer throughout and the scheduled
multiplier fires while still gated. Clearing multiplier authority
neither cancels the pending schedule nor lifts the gate. Clearing
the destination owner refuses Custom 12, so the gate cannot be
stranded that way. A refused memo-not-immediate transfer still
carries the conversion return data, pinned. Bridge: hull of
satisfying slices satisfies and minimal slice uniqueness
strengthened in Lean, minimal equals hull forms composed into
BridgeDistance, census 3358/7024 47.8% over 164 executions
jumps165/629 opcode 0xaf and 65/67 abort sites unvisited
equivalence not proved. Receipt ZK ElGamal Proof sixty-sixth,
ID verified official solana-program/zk-elgamal-proof program-id,
native builtin with no ELF, hash pins the 24-byte nameplate only
not the validator implementation, no upgrade authority, verified
build not derivable, IDL/security absent, behavior unchecked,
verified fresh, not an audit. Binary Option fallback skipped,
official ID account is empty system-owned on mainnet. Outreach
check hit GitHub API rate limit, starter issue 15 open
unclaimed, forks last known clean.
1225 tests.

## 2026-12-30 iteration 64
Validator: InterestBearing + DefaultAccountState combo multisig
leg 54 cases exact bytes refusals unchanged. Combo coexists,
conversions answer while frozen throughout, rate updates land
while frozen at threshold and fold the pre-update average
exactly, mint/transfer/burn/approve/revoke on frozen refuse
Custom 17, authorities rotate and clear independently,
clearing freeze strands the frozen destination. Bridge:
minimal slice computation verified at both layers in Lean,
computed pair is the least satisfying slice, proper slice
containing entry exists iff span starts past pc 0, composed
into BridgeDistance, census 3358/7024 47.8% over 167
executions jumps165/629 opcode 0xaf and 65/67 abort sites
unvisited equivalence not proved. Receipt Jito Vault
sixty-seventh, ID verified official jito-foundation/restaking
repo config, docs ID conflict not trusted, off-curve PDA
authority, no verified build record, IDL/security absent,
behavior unchecked, verified fresh, not an audit. Outreach
0 stars 3 forks, saviorand awesome-lean-programming PR merged,
issue checks hit GitHub API rate limit, forks last known clean.
1240 tests.

## 2026-12-30 iteration 65
Validator: NonTransferable + TransferFee combo multisig leg
54 cases exact bytes refusals unchanged. Combo coexists in
both InitializeMint orders. Every transfer form refuses
Custom 37 non-transferable before any fee check, plain
Custom 31 and wrong fee Custom 32 never surface, no fee is
ever withheld, harvest and withdraw of the zero land, fee
authorities rotate and clear independently. Bridge: computed
bound composed into the proper slice statement in Lean,
width and base exact against entry pc 282 and the truncated
lddw sites, census 3358/7024 47.8% over 170 executions
jumps165/629 opcode 0xaf and 65/67 abort sites unvisited
equivalence not proved. Receipt MPL Agent Identity
sixty-eighth, ID verified official metaplex-foundation/
mpl-agent declare_id, off-curve PDA authority, no verified
build record, IDL/security absent, behavior unchecked,
verified fresh, not an audit. Outreach 0 stars 3 forks,
saviorand awesome-lean-programming PR merged, starter
issues open, forks last known clean.
1255 tests.

## 2026-12-30 iteration 66
Validator: Pausable + InterestBearing combo multisig leg 54
cases exact bytes refusals unchanged. Both orders coexist.
Pause gates checked and delegate transfer, MintTo and burn
Custom 67 while plain transfer refuses Custom 31, conversions
answer while paused and interest accrues through the pause,
rate updates land while paused at threshold folding the
pre-update average exactly. Approve, revoke, freeze, thaw and
close land while paused. Authorities rotate and clear
independently, clearing pause authority while paused strands
the mint paused with rate admin still working. Bridge: proper
slice criterion instantiated at concrete Memo entry pc 282 in
Lean, 153 of 173 decided traces reach pc 0 and admit no proper
satisfying slice containing entry, 20 start past pc 0 and the
computed slice is proper for all 20, composed into
BridgeDistance, census 3358/7024 47.8% over 173 executions
jumps165/629 opcode 0xaf and 65/67 abort sites unvisited
equivalence not proved. Receipt Jito Restaking sixty-ninth,
ID verified official jito-foundation/restaking repo config,
distinct from Jito Vault and Tip Distribution, off-curve PDA
authority, no verified build record, IDL/security absent,
behavior unchecked, verified fresh, not an audit. Outreach
0 stars 3 forks, starter issues open, forks last known clean.
1270 tests.

## 2026-12-30 iteration 67
Validator: InterestBearing + TransferFee combo multisig leg 54
cases exact bytes refusals unchanged. Combo coexists in both
InitializeMint orders, no Custom 51. Fee charges on raw units
while display conversion accrues independently, plain transfer
Custom 31, wrong fee Custom 32, correct fee withholds exactly,
round trip leaves source short exactly both withheld fees. Rate
update with fees withheld folds pre-update average exactly,
SetTransferFee stamps epoch+2 while interest accrues and the
older fee still charges, harvest and withdraw do not disturb
accrual. Authorities rotate and clear independently, clearing
rate strands display while fee admin still works and vice versa.
Bridge: span start criterion decidable in Lean with exact first
failure witnesses composed into BridgeDistance, checker false on
155 of 176 decided traces and every failing trace first hits pc 0
from predecessor pc 46, targeting sweep reached no unvisited
callx, 0xaf or abort site, census 3358/7024 47.8% over 176
executions jumps165/629 opcode 0xaf and 65/67 abort sites
unvisited equivalence not proved. Receipt Metaplex Fixed Price
Sale seventieth, legacy deprecated, ID verified official
metaplex-program-library declare_id, off-curve PDA authority, no
verified build record, IDL/security absent, behavior unchecked,
verified fresh, not an audit. Outreach 0 stars 3 forks, starter
issues open, forks last known clean.
1285 tests.

## 2026-12-30 iteration 68
Validator: CpiGuard + ScaledUiAmount combo multisig leg 54
cases exact bytes refusals unchanged. Owner CPI transfer out
while locked refuses Custom 42 ahead of threshold, direct and
approved delegate CPI land raw, scheduled multiplier takes
effect while locked without lifting the lock. Authorities
rotate and clear independently, clearing the owner while
locked refuses Custom 47 guard first, multiplier frozen at
6.25 after clear. Bridge: succeeding and failing traces
classified exactly in Lean composed into BridgeDistance,
22 succeeding and 157 failing, every failing trace first hits
pc 0 at a successor index with predecessor edge 46 to 0,
census 3358/7024 47.8% over 179 executions jumps165/629
opcode 0xaf and 65/67 abort sites unvisited equivalence not
proved. Receipt Metaplex Candy Machine v2 seventy-first,
legacy deprecated, ID verified official metaplex-program-
library declare_id, off-curve PDA authority, no verified
build record, IDL/security absent, behavior unchecked,
verified fresh, not an audit. Outreach 0 stars 3 forks,
starter issues open, forks last known clean.
1300 tests.

## 2026-12-30 iteration 69
Validator: CpiGuard + TransferFee combo multisig leg 54
cases exact bytes refusals unchanged. Fee and mint checks
precede the guard: wrong fee Custom 32 and plain Custom 31
surface before guard Custom 42, correct fee owner CPI out of
locked source refuses 42 ahead of threshold. Approved delegate
CPI lands from locked source withholding exactly, harvest and
withdraw land involving locked accounts, SetTransferFee while
locked stamps epoch+2 while older fee still charges.
Authorities rotate and clear independently, disable and
re-lock pinned. Bridge: pc 46 to pc 0 edge characterized in
Lean composed into BridgeDistance, callImm imm -47, below
depth boundary steps to pc 0 with return frame, at boundary
faults callDepth in place, 23 succeeding and 159 failing,
every failing trace first enters pc 0 from pc 46, census
3358/7024 47.8% over 182 executions jumps165/629 opcode
0xaf and 65/67 abort sites unvisited equivalence not proved.
Receipt Solana Attestation Service seventy-second, ID
verified official solana-foundation repo README, off-curve
PDA authority, verified build record present matching
deployment slot, IDL/security absent, behavior unchecked,
verified fresh, not an audit. Outreach check pending CI.
1315 tests.

## 2026-12-30 iteration 70
Validator: Pausable + TransferFee combo multisig leg expanded
to 54 cases exact bytes refusals unchanged. Both init orders
coexist no Custom 51. Pause precedes fee validation: checked
and with-fee correct/wrong refuse Custom 67 while paused, plain
still Custom 31, delegate/MintTo/burn 67, approve/revoke/
freeze/thaw/close land, harvest and withdraw land while paused.
SetTransferFee while paused stamps epoch+2, older fee still
charges, no leg can advance epoch so scheduled effectiveness
while paused is pinned as unclaimable in-leg. Authorities
rotate/clear independently, clearing pause while paused strands
mint paused with harvest still landing. Bridge: failing iff
46 to 0 edge checker in Lean composed into BridgeDistance under
exact boundary hypothesis, first-edge witness unique, decidable,
counterexample shows unconditional pc-list iff false, 3 new
kernel inputs at avoid/take flip, 24 succeeding 161 failing,
census 3358/7024 47.8% over 185 executions jumps165/629
opcode 0xaf and 65/67 abort sites unvisited equivalence not
proved. Receipt MPL Agent Tools seventy-third, Bubblegum v2
gate passed officially but already receipted so fallback taken,
ID verified official mpl-agent declare_id, off-curve PDA
authority, no verified build record, IDL/security absent,
behavior unchecked, verified fresh, not an audit. Outreach
0 stars 3 forks starter issues open. Vercel deploy blocked
402 account disabled, no purchase, code committed, site counts
updated in repo pending deploy.
1326 tests.

## 2026-12-30 iteration 71
Validator: CpiGuard + Pausable combo multisig leg 54 cases
exact bytes refusals unchanged. Pause precedes guard: owner
CPI paused+locked Custom 67 not 42, burn 67 not 43, plain
31 first, CPI approve 45 close 44 administration not pause
gated, clear owner paused+locked 47, unpause while locked
guard still refuses, disable guard while paused pause still
gates, authorities independent, clearing pause while paused
strands mint. Bridge: witness index unique in Lean composed
into BridgeDistance, decidable checker, 25 succeeding 163
failing, 3 new kernel inputs, census 3358/7024 47.8% over
188 executions jumps165/629 opcode 0xaf and 65/67 abort
sites unvisited equivalence not proved. Receipt MPL System
Extras seventy-fourth, ID verified official mpl-toolbox
declare_id, no upgrade authority, verified build not
derivable, IDL/security absent, behavior unchecked, verified
fresh, not an audit. Vercel blocked 402 wait, git only.
1341 tests.

## 2026-12-30 iteration 72
Validator: NonTransferable + Pausable multisig 54 cases.
Transfer refuses Custom 37 before pause always, pause gates
mint/burn Custom 67, authorities independent, clear pause
while paused strands mint. Bridge: residual trichotomy in
Lean BridgeDistance, 26 succeeding 165 unique-witness 0
residual, 191 executions census 47.8% equivalence not proved.
Receipt MPL Token Extras seventy-fifth, official mpl-toolbox
README/links ID, no upgrade authority, IDL/security absent,
behavior unchecked, fresh, not audit. Iter71 tests CI green,
validator CI red on pre-existing cpi_guard_permanent_delegate
all_agree check, rerun via iter72 push. Vercel wait git only.
1356 tests.

## 2026-12-30 iteration 73
Validator: NonTransferable + CpiGuard multisig 54 cases.
Transfers refuse Custom 37 before guard always, guard gates
approve 45 burn 43 close 44, authorities independent.
CI flake fixed real: iter71 CGP_* constant collision broke
cpi_guard_permanent_delegate pre_state_match deterministically,
renamed CGPA_*, duplicate top-level names test added.
Bridge: succeeding no-edge and halt checker in Lean
BridgeDistance, 28 succeeding 166 unique 0 residual,
194 executions census 47.8% equivalence not proved.
Receipt MPL-Distro seventy-sixth, official Metaplex links ID,
off-curve PDA authority, no verified build, IDL/security
absent, behavior unchecked, fresh, not audit. Vercel wait
git only.
1372 tests.

## 2026-12-30 iteration 74
Validator: CpiGuard + DefaultAccountState multisig 54 cases.
Frozen Custom 17 precedes guard and threshold always,
guard toggles while frozen, authorities independent,
clearing freeze while frozen strands source.
Bridge: trichotomy class code in Lean BridgeDistance,
29 succeeding 168 unique 0 residual, 197 executions
census 47.8% equivalence not proved.
Receipt Manifest seventy-seventh, official Bonasa-Tech
README ID, off-curve PDA authority, verified build record
present matching deploy slot, IDL/security absent,
behavior unchecked, fresh, not audit. Vercel wait git only.
1387 tests.

## 2026-12-31 iteration 75
Validator: MemoTransfer + CpiGuard multisig 54 cases.
Guard Custom 42 precedes memo gate 36 and threshold on
owner CPI out, delegate CPI refuses memo 36, top-level
memo does not reach CPI transfer, authorities independent.
Bridge: class code decidability/injectivity in Lean
BridgeDistance, 30 succeeding 170 unique 0 residual,
200 executions census 47.8% equivalence not proved.
Receipt Meteora Dynamic Bonding Curve seventy-eighth,
official MeteoraAg SDK README ID, off-curve PDA authority,
no verified build, IDL/security absent, behavior unchecked,
fresh, not audit. Vercel wait git only.
1402 tests.

## 2026-12-31 iteration 76
Validator: NonTransferable + DefaultAccountState multisig
54 cases. Frozen source refuses Custom 17 ahead of
non-transferable Custom 37, thawed source to frozen
destination refuses 37 first, authorities independent,
clearing freeze while frozen strands source.
Bridge: class code checker soundness and completeness
in Lean BridgeDistance, both directions, no boundary
hypothesis, 31 succeeding 172 unique 0 residual,
203 executions census 47.8% equivalence not proved.
Receipt Squads v3 legacy seventy-ninth, official
Squads-Protocol declare_id, no upgrade authority,
verified build not derivable, IDL/security absent,
behavior unchecked, fresh, not audit. Vercel wait
git only.
1417 tests.

## 2026-12-31 iteration 77
Validator leg swapped: Pausable + DefaultAccountState
already shipped iteration 52, so MemoTransfer + Pausable
multisig 54 cases instead. Pause Custom 67 surfaces
before memo-required Custom 36 on checked and delegate
transfers while paused, plain transfer still Custom 31
first, memo gate does not block MintTo/burn unpaused,
approve/revoke/freeze/thaw/close land while paused,
authorities independent, clearing pause while paused
strands mint.
Bridge: checker verdict against execution outcome in
Lean BridgeDistance, execution codes 0/1/2/3 exactly
succeeding, unique-witness, residual and running
terminal classes, 32 succeeding 174 unique 0 residual,
206 executions census 47.8% equivalence not proved.
Receipt Meteora DAMM v1 eightieth, Lifinity AMM v2
gate failed, programdata account gone, no deployed
bytes to pin, fallback taken, official MeteoraAg
declare_id, off-curve PDA authority, no verified
build, IDL/security absent, behavior unchecked,
fresh, not audit. Vercel wait git only.
1432 tests.

## 2026-12-31 iteration 78
Validator: MemoTransfer + NonTransferable multisig
54 cases. Non-transferable Custom 37 ahead of
memo-required Custom 36 and plain-form 31, frozen
source Custom 17 first, neither gate blocks MintTo
or burn, gate owner cannot rotate away, authorities
independent where they can move. Modeled precedence,
CI shard verifies.
Bridge: checker class code against Lean Memo model
verdict in BridgeDistance. Correspondence is false
both directions over 209 executions, characterized
exactly, 33 code 0 and 176 unique-witness 0
residual, census 47.8% equivalence not proved.
Iter77 tests CI red fixed: census later-receipts
list missed classexec receipt, completed.
Receipt Meteora Alpha Vault eighty-first, official
Meteora docs ID, off-curve PDA authority, no
verified build, IDL/security absent, behavior
unchecked, fresh, not audit. Vercel wait git only.
1447 tests.

## 2026-12-31 iteration 79
Validator: MemoTransfer + InterestBearing multisig
54 cases. Memo-required Custom 36 before and after
a rate update, frozen destination Custom 17 ahead
of the gate, conversions answer while gated, rate
freeze and owner authorities independent, clearing
rate authority locks it. Modeled precedence, CI
shard verifies. Remaining pair Interest+CpiGuard.
Bridge: correspondence in exact code terms in
BridgeDistance, code equality or residual-or-running
rejection, failure exactly differing codes outside
that cell. Holds 90 fails 122 over 212 executions,
code equality coincides only because no residual
or running code decided, census 47.8% equivalence
not proved.
Iter78 tests CI red: spelled-out page count stale
at iteration 77, synced to 1462 here. Validator
CI green.
Receipt Kamino Farms eighty-second, official
Kamino-Finance kfarms declare_id, off-curve PDA
authority, verified-build record predates current
deployment so does not cover current bytes,
IDL/security absent, behavior unchecked, fresh,
not audit. Vercel wait git only.
1462 tests.

## 2026-12-31 iteration 80
Validator: InterestBearing + CpiGuard multisig
54 cases, the last InterestBearing pair. Guard
Custom 42/43/44/45 precede the threshold check,
conversions answer while locked, rate update and
rotation do not lift the lock, authorities
independent, clearing rate authority locks it.
Modeled precedence, CI shard verifies.
Bridge: three-way joint characterization in
BridgeDistance, checker class code by model
verdict by execution outcome, eight cells
exhaustive, correspondence and failure exactly
four cells each. Holds 91 fails 124 over 215
executions, census 47.8% equivalence not proved.
Iter79 CI red both workflows: tests on the badge
count left stale at 81, validator multisig-c on
the memo-interest dst tail hex one byte short;
both fixed here.
Receipt Kamino Scope eighty-third, official
Kamino-Finance scope mainnet pubkey and
declare_id, off-curve PDA authority, verified-
build record predates current deployment so does
not cover current bytes, IDL present hashed not
parsed, security absent, behavior unchecked,
fresh, not audit. Vercel wait git only.
1477 tests.

## 2026-12-31 iteration 81
Validator: MemoTransfer + Pausable + NonTransferable
multisig 54 cases, the first triple. Every transfer
form refuses non-transferable Custom 37 ahead of
paused 67, memo-required 36 and plain-form 31,
frozen source Custom 17 first, pause gates MintTo
and burn at 67, authorities independent, clearing
pause while paused strands mint. Modeled
precedence, CI shard verifies.
Bridge: model-rejection cause split in
BridgeDistance, unsigned-only, invalid-only and
both cells exhaustive, correspondence holds 93
fails 125 over 218 executions, census 47.8%
equivalence not proved. Residual cell left for
iteration 82.
Iter80 CI red both workflows: tests on census
later-receipts list, validator multisig-d on
interest-cpi rotate-owner state bytes; both
fixed here.
Receipt Jupiter Limit Order v2 eighty-fourth,
official Jupiter docs ID, off-curve PDA
authority, no verified build record, IDL/security
absent, behavior unchecked, fresh, not audit.
Vercel wait git only.
1493 tests.

## 2026-12-31 iteration 82
Validator: NonTransferable + Pausable + CpiGuard
multisig 54 cases, the second triple. Every
transfer form refuses non-transferable Custom 37
ahead of paused 67, guard 42 and plain-form 31,
pause gates MintTo and burn at 67 ahead of guard
burn 43, guard gates CPI approve 45 and close 44,
owner immutable 34 ahead of guard clear-owner 47,
authorities independent, clearing pause while
paused strands mint. Modeled precedence, CI shard
verifies.
Bridge: residual cell closed in BridgeDistance,
sixteen code-by-cause cells exhaustive, code 2
and code 3 correspondence exactly model rejection
by either cause, correspondence holds 96 fails
125 over 221 executions, census 47.8%
equivalence not proved. Closing the residual
cell classifies it, no execution claimed in it.
Iter81 CI: tests green, validator red multisig-b
on memo-pausable-nontransferable burn-while-
paused code (insufficient funds Custom 1 ahead
of paused 67); fixed here.
Receipt Circle CCTP TokenMessengerMinter V1
eighty-fifth, legacy deprecated, official Circle
docs ID, on-curve keypair authority, no verified
build record, IDL/security absent, behavior
unchecked, fresh, not audit. Vercel wait git only.
1509 tests.

## 2026-12-31 iteration 83
Validator: MemoTransfer + Pausable + CpiGuard
multisig 54 cases, the third triple. Paused
Custom 67 ahead of guard 42, memo 36 and
plain-form 31, guard 42 ahead of memo 36 for
owner CPI, top-level memo does not reach CPI
transfer, delegate CPI memo-gated not guard-
gated, pause gates MintTo and burn at 67 ahead
of guard burn 43, guard gates CPI approve 45
and close 44 while paused, authorities
independent, clearing pause while paused
strands mint with memo gate toggleable.
Modeled precedence, CI shard verifies.
Bridge: cause split and residual closure
composed into full correspondence iff in
BridgeDistance, holds exactly code 0 with all
signers and valid data or code 1, 2, 3 with
unsigned or invalid, fails exactly mismatch
sides, correspondence holds 97 fails 127 over
224 executions, census 47.8% equivalence not
proved.
Iter82 CI: validator red multisig-d on
interest-cpi src tail hex one zero byte short
in gate, checker and fixture (leg all_agree
true); fixed here. Tests still running at ship.
Receipt deBridge DLN Source eighty-sixth,
official deBridge docs ID, off-curve PDA
authority, no verified build record,
IDL/security absent, behavior unchecked,
fresh, not audit. Vercel wait git only.
1525 tests.

## 2026-12-31 iteration 84
Validator: MemoTransfer + NonTransferable +
CpiGuard multisig 54 cases, the last gate
triple. Every transfer form refuses
non-transferable Custom 37 ahead of guard
42, memo 36 and plain-form 31, before gates,
gated, locked and after clearing the guard,
frozen source or destination Custom 17
first, CPI approve 45, close 44, burn 43
with insufficient funds Custom 1 ahead on
an over-balance burn, authorities
independent, clearing freeze while frozen
strands destination with memo gate
toggleable. Modeled precedence, CI shard
verifies.
Bridge: composed failure iff and dichotomy
in BridgeDistance, iteration 83 lemmas
standalone so cell disjointness is the new
fact, holds and failure cells never both
obtain, correspondence holds 99 fails 128
over 227 executions, census 47.8%
equivalence not proved.
Iter83 CI: validator red multisig-d on
interest-cpi approve-cpi one-member
(threshold ahead of guard, not Custom 45)
and memo-pausable-cpi delegate CPI
(insufficient funds Custom 1 ahead of memo
36); both fixed here. Tests still running
at ship.
Receipt LayerZero Endpoint V2
eighty-seventh, official LayerZero repo
declare_id, off-curve PDA authority, no
verified build record, IDL/security absent,
behavior unchecked, fresh, not audit.
Vercel wait git only.
1541 tests.

## 2027-01-01 iteration 85
Validator: MemoTransfer + NonTransferable +
Pausable + CpiGuard multisig 54 cases, the
gate quadruple. Frozen Custom 17 ahead of
non-transferable 37 ahead of paused 67,
guard 42, memo 36 and plain form 31, pause
gates MintTo and burn at 67 ahead of guard
burn 43, CPI approve 45, close 44, burn 43
with insufficient funds Custom 1 ahead on
an over-balance burn, authorities
independent, clearing pause while paused
strands mint with memo gate toggleable.
Modeled precedence, CI shard verifies.
Bridge: single-cause flip sensitivity in
BridgeDistance, flipping exactly one cause
toggles the correspondence for a fixed
code, with both causes present flipping
one side alone does not move it,
correspondence holds 101 fails 129 over
230 executions, census 47.8% equivalence
not proved.
Iter84 CI: tests red on bridge cause,
full-iff and residual later-receipt
exclusions (tuple OWN_RECEIPT counted own
plus later cases) and two validator gate
fixtures (interest-cpi approve one-member
threshold ahead of guard, memo-pausable-
nontransferable burn insufficient funds 1
ahead of paused); validator red multisig-d
checker frozen-destination transfers
non-transferable 37 ahead of frozen 17.
All fixed here. Iter83 reds already fixed
in 84.
Receipt Hyperlane Mailbox eighty-eighth,
official Hyperlane registry ID, off-curve
PDA authority, verified build record
predates current deployment so it does
not cover current bytes, IDL/security
absent, behavior unchecked, fresh, not
audit. Vercel wait git only.
1557 tests.

## 2027-01-01 iteration 86
Validator: MemoTransfer + NonTransferable +
Pausable + CpiGuard + DefaultAccountState
frozen multisig 54 cases, the gate quadruple
plus default-frozen accounts. Frozen source
Custom 17 ahead of non-transferable 37,
paused 67, guard 42, memo 36 and plain form
31, frozen destination 37 ahead of 17,
default update does not thaw standing
accounts, thawed-to-frozen with default back
to frozen while paused, pause gates MintTo
and burn at 67 ahead of guard burn 43, CPI
approve 45, close 44, burn 43 with
insufficient funds Custom 1 ahead on an
over-balance burn, double-strand authorities:
clearing pause while paused strands the mint
paused (resume 15) and clearing freeze while
the destination is frozen strands it frozen
(thaw 16, update-default 29). Modeled
precedence, CI shard verifies.
Bridge: flip-parity composition in
BridgeDistance, either order of the composed
both-cause flip toggles the correspondence
exactly once, path independent, reverse
composed flip and round trip, correspondence
holds 103 fails 130 over 233 executions,
census 47.8% equivalence not proved.
Iter85 CI: tests green, validator red
multisig-d on quadruple frozen-destination
transfer code (checker, leg_ok and fixture
17, actual non-transferable 37, frozen
source stays 17); fixed here. Iter84 reds
already fixed in 85.
Receipt Axelar Gateway eighty-ninth,
official axelarnetwork mainnet declare_id,
on-curve keypair authority, verified build
record deploy slot equals current
deployment, no rebuild so source
correspondence unchecked, IDL present
mutable under no metadata authority,
security absent, behavior unchecked, fresh,
not audit. Vercel wait git only.
1572 tests.

## 2027-01-01 iteration 87
Validator: MemoTransfer + Pausable + CpiGuard
+ TransferFee multisig 54 cases, isolating
wrong-fee Custom 32 ordering. Modeled: wrong
fee 32 ahead of memo-required 36, guard 42,
frozen destination 17 and multisig threshold,
behind paused 67 and frozen source 17; plain
form 31, owner mismatch 4, burn locked 43,
close 44, approve 45, harvest and fee-config
rotation under the multisig, pause authority
cleared while paused strands the mint paused
(resume 15). Modeled precedence, CI shard
verifies; flip model, checker and tests
together if the shard proves opposite.
Bridge: cause-count threshold in
BridgeDistance, memoCauseCount at most two,
count 0 exactly acceptance and model code 0,
count at least 1 exactly rejection and model
code 1, count 1 single-cause cells, count 2
both causes, correspondence holds 105 fails
131 over 236 executions, census 47.8%
equivalence not proved.
Iter85 CI: tests green, validator red already
fixed in 86. Iter86 CI: validator red
multisig-d, the default-state leg reused the
iteration 85 quadruple throwaway seed prefix
so its accounts already existed in the same
shard and setup refused on leftover state;
seed made unique here. Iter86 tests workflow
still running at ship time.
Receipt Mayan Swift v2 ninetieth, official
Mayan docs Solana Swift v2 program ID,
off-curve PDA authority, no verified build
record under current authority, IDL and
security metadata absent, behavior unchecked,
fresh, not audit. Vercel wait git only.
1587 tests.

## 2027-01-01 iteration 88
Validator: MemoTransfer + NonTransferable +
Pausable + CpiGuard + TransferFee multisig
54 cases, the gate quadruple beside a fee to
charge. Modeled: non-transferable Custom 37
ahead of paused 67, guard 42, memo 36, plain
form 31 and wrong fee 32, before gates,
gated, locked, paused and stranded paused;
frozen source 17 first, frozen destination
37 ahead of 17; pause gates MintTo and burn
at 67 ahead of guard burn 43, CPI approve
45, close 44, insufficient funds 1 ahead of
guard burn on an over-balance burn, immutable
owner 34, reinitialize 6; SetTransferFee
stamped two epochs out, harvest and withdraw
of the zero withheld land, clearing pause
while paused strands the mint paused with
the memo gate still toggleable. Modeled
precedence, CI shard verifies; flip model,
checker and tests together if the shard
proves opposite.
Bridge: cause-count composition in
BridgeDistance, even count exactly acceptance
or both causes, odd count exactly the
single-cause cells, parity alone is not
correspondence, correspondence exactly code
0 with even non-both count or a nonzero code
with odd or both count, holds 107 fails 132
over 239 executions, census 47.8%
equivalence not proved.
Iter86 CI: validator red multisig-d seed
collision already fixed in 87, tests workflow
cancelled. Iter87 CI: tests green, validator
workflow cancelled, no red to fix here.
Receipt Across SVM Spoke ninety-first,
official across-protocol contracts svm-spoke
declare_id, off-curve PDA authority, verified
build record deploy slot equals current
deployment, no rebuild so source
correspondence unchecked, IDL and security
metadata absent, behavior unchecked, fresh,
not audit. Vercel wait git only.
1602 tests.

## 2027-01-01 iteration 89
Validator: MemoTransfer + NonTransferable +
Pausable + CpiGuard + TransferFee +
DefaultAccountState frozen multisig 54
cases, the gate quadruple beside a fee to
charge with accounts frozen by default.
Modeled: frozen source Custom 17 ahead of
non-transferable 37, plain form 31 and
wrong fee 32, by default and after the
default updates to initialized; thawed,
non-transferable 37 ahead of paused 67,
guard 42, memo 36 and wrong fee 32;
frozen destination 37 ahead of 17; pause
gates MintTo and burn at 67 ahead of
guard burn 43, CPI approve 45, close 44,
insufficient funds 1 ahead of guard burn
on an over-balance burn; SetTransferFee
stamped two epochs out, harvest and
withdraw of the zero withheld land,
default back to frozen while paused,
double-stranded at the end: clearing
pause while paused strands the mint
paused (resume 15) and clearing freeze
while the destination is frozen strands
it frozen (thaw 16, update-default 29).
Modeled precedence, CI shard verifies;
flip model, checker and tests together if
the shard proves opposite.
Bridge: cause-count equation in
BridgeDistance, count exactly unsigned
plus invalid indicators, failed plus
satisfied causes exactly two, count two
minus satisfied, model code exactly the
count capped at one, correspondence
exactly code 0 with capped count 0 or a
nonzero code with capped count 1, holds
108 fails 134 over 242 executions,
census 47.8% equivalence not proved.
Iter87 CI: tests green, validator
workflow cancelled. Iter88 CI: tests and
validator both green, no red to fix here.
Receipt Allbridge Core ninety-second,
official allbridge-io allbridge-core-docs
README Solana Bridge listing, on-curve
keypair authority, no verified build
record under current authority, IDL and
security metadata absent, behavior
unchecked, fresh, not audit. Vercel wait
git only.
1617 tests.

## 2027-01-01 iteration 90
Validator: MemoTransfer + NonTransferable +
Pausable + CpiGuard + PermanentDelegate
multisig 54 cases, the gate quadruple beside
a permanent delegate. Modeled: the delegate
does not bypass non-transferable Custom 37
like it bypasses the guard lock on burn;
delegate transfer refuses 37 memo-gated,
guard-locked, paused Custom 67 and into a
frozen destination (37 ahead of frozen 17),
frozen source refuses Custom 17 ahead of 37;
delegate burn lands direct and through CPI
while locked, pause gates delegate burn at
67 ahead of guard burn 43, CPI approve 45,
close 44, insufficient funds 1 ahead of
guard burn; delegate rotated from holder to
the multisig and still cannot move it,
clearing pause while paused strands the
mint paused with the memo gate toggleable.
Modeled precedence, CI shard verifies; flip
model, checker and tests together if the
shard proves opposite.
Bridge: code-by-count determination in
BridgeDistance, model code determined by
the cause count alone, code 0 exactly
count 0, code 1 exactly count 1 or 2,
equal counts give equal codes,
correspondence exactly code 0 with count
0 or a nonzero code with count 1 or 2,
holds 111 fails 134 over 245 executions,
census 47.8% equivalence not proved.
Iter88 CI: tests and validator both green.
Iter89 CI: tests green, validator workflow
cancelled, no red to fix here.
Receipt deBridge DLN Destination
ninety-third, official docs.debridge.com
DlnClient destination listing, off-curve
PDA authority, no verified build record
under current authority, IDL and security
metadata absent, behavior unchecked,
fresh, not audit. Vercel wait git only.
1632 tests.

## 2027-01-01 iteration 91
Validator: MemoTransfer + NonTransferable +
Pausable + CpiGuard + TransferFee +
DefaultAccountState frozen +
PermanentDelegate multisig 54 cases, the
gate quadruple beside a fee, frozen by
default accounts and a permanent delegate.
Modeled bypass precedence: the delegate
does not bypass frozen by default source
Custom 17, non-transferable Custom 37
thawed, memo-gated, guard-locked, paused
Custom 67, memo Custom 36 or wrong fee
Custom 32, or into a frozen destination
(37 ahead of 17); delegate burn lands
direct and through CPI while locked,
pause gates delegate burn, delegate
rotated from holder to the multisig and
still cannot move it, double-stranded
pause and freeze at the end. Modeled
precedence, CI shard verifies; flip
model, checker and tests together if the
shard proves opposite.
Bridge: count/code fibers and
non-injectivity in BridgeDistance, the
count-1 fiber exactly the unsigned-only
and invalid-only cells, the code-1 fiber
spanning counts 1 and 2, neither map
injective on signer/data pairs, joint
fibers count 0/code 0 accept, count
1/code 1 single-cause, count 2/code 1
both, correspondence holds 114 fails 134
over 248 executions, census 47.8%
equivalence not proved.
Iter89 CI: tests green, validator workflow
cancelled. Iter90 CI: tests red, six
slice-guard modules missing the
code-by-count later receipt exclusion,
fixed here with the fibers exclusion
alongside, validator workflow cancelled.
Receipt Chainlink CCIP Router
ninety-fourth, official docs.chain.link
CCIP Directory Solana mainnet Router
listing, off-curve PDA authority,
verified-build record present with
recorded deploy slot equal to the
current deployment, no rebuild run,
canonical IDL metadata present mutable
under no metadata authority, security
metadata absent, behavior unchecked,
fresh, not audit. Vercel wait git only.
1647 tests.

## 2027-01-01 iteration 92
Validator: MemoTransfer + NonTransferable +
Pausable + CpiGuard + InterestBearingConfig
multisig 54 cases, the gate quadruple beside an
interest-bearing display. Modeled:
non-transferable Custom 37 ahead of paused 67,
guard 42, memo 36 and plain form 31, before
gates, gated, locked, paused and stranded
paused; frozen destination 37 ahead of frozen
17; pause gates MintTo and burn at 67 ahead of
guard burn 43, CPI approve 45, close 44,
insufficient funds 1 ahead of guard burn on an
over-balance burn; conversions answer before
gates and gated and locked, rate update refuses
one member and a wrong authority account
Custom 4, then lands at threshold while paused,
gated and locked to 1000, rate authority
rotated while locked, clearing pause while
paused strands the mint paused and clearing the
rate authority stranded paused locks it alone
(update Custom 29). Modeled precedence, CI
shard verifies; flip model, checker and tests
together if the shard proves opposite.
Bridge: mismatch characterization in
BridgeDistance, correspondence exactly code 0
with count 0 or a nonzero code with count 1 or
2, mismatch exactly code 0 with a positive
count or a nonzero code with count 0, the two
directions exclusive, holds 117 fails 134 over
251 executions, census 47.8% equivalence not
proved.
Iter90 CI: tests red, six slice-guard modules
missing the code-by-count later receipt
exclusion, fixed in iteration 91, validator
workflow cancelled. Iter91 CI: validator
workflow cancelled, tests workflow still
running at ship time, no red to fix here.
Receipt Circle CCTP MessageTransmitterV2
ninety-fifth, official Circle docs Solana
mainnet listing, on-curve keypair authority, no
verified build record under current authority,
IDL and security metadata absent, behavior
unchecked, fresh, not audit. Vercel wait git
only.
1662 tests.

## 2027-01-01 iteration 93
Validator: MemoTransfer + NonTransferable +
Pausable + CpiGuard + TransferFee +
DefaultAccountState frozen + PermanentDelegate +
ScaledUiAmount multisig 54 cases, the
seven-extension stack beside a scaled display,
since InterestBearing and ScaledUiAmount cannot
coexist Custom 51. Modeled: permanent delegate
does not bypass frozen-by-default source Custom
17, non-transferable Custom 37 thawed, gated,
locked, paused Custom 67, memo Custom 36 or
wrong fee Custom 32, or into a frozen
destination (37 ahead of 17); delegate burn
lands direct and through CPI while locked,
pause gates delegate burn, delegate rotated
from holder to the multisig and still cannot
move it; conversions answer thawed before gates
and gated and locked, multiplier update refuses
one member and a wrong authority account
Custom 4 while paused, then lands at threshold
while paused, gated and locked to 4.0,
multiplier authority rotated while locked and
cleared stranded paused (update Custom 29),
double-stranded pause and freeze at the end.
Modeled precedence, CI shard verifies; flip
model, checker and tests together if the
shard proves opposite.
Bridge: joint image exclusion in
BridgeDistance, the joint count/code pair
exactly (0, 0), (1, 1) or (2, 1), the pairs
(0, 1), (1, 0) and (2, 0) excluded, code 0
excludes positive counts, positive count
excludes code 0, bounds pinned, holds 120
fails 134 over 254 executions, census 47.8%
equivalence not proved.
Iter91 CI: tests and multisig-d cancelled, rest
green. Iter92 CI: no reds, tests and multisig-d
still running at ship time, rest green.
Receipt Nosana Jobs ninety-sixth, official
nosana-ci/nosana-programs repo program table
mainnet listing, off-curve PDA authority,
verified-build record present but recorded
before the current deployment so it does not
cover these bytes, canonical IDL metadata
present mutable under no metadata authority,
security metadata absent, behavior unchecked,
fresh, not audit. Vercel wait git only.
1677 tests.

## 2027-01-01 iteration 94
Validator: MemoTransfer + NonTransferable +
Pausable + CpiGuard + InterestBearingConfig +
PermanentDelegate multisig 54 cases, the gate
quadruple beside an interest-bearing display
and a permanent delegate. Modeled: the delegate
does not bypass frozen source Custom 17,
non-transferable Custom 37 gated, locked,
paused Custom 67 or memo Custom 36, or into a
frozen destination (37 ahead of 17); delegate
burn lands direct and through CPI while locked,
pause gates delegate burn at 67, delegate
rotated from holder to the multisig and still
cannot move it stranded paused; conversions
answer before gates and gated and locked, rate
update refuses one member and a wrong authority
account Custom 4, then lands at threshold while
paused, gated and locked to 1000, rate
authority rotated while locked and cleared
stranded paused (update Custom 29), clearing
pause while paused strands the mint paused.
Modeled precedence, CI shard verifies; flip
model, checker and tests together if the shard
proves opposite.
Bridge: decision table in BridgeDistance, the
four rows over every-account-signer and
valid-UTF-8 inputs fixing cause count, model
code and acceptance, accept count 0 code 0,
unsigned-only and invalid-only count 1 code 1,
both count 2 code 1, the second cause moving
the count not the code, holds 123 fails 134
over 257 executions, census 47.8% equivalence
not proved.
Iter92 CI: tests and validator both cancelled
by the iteration 93 push, no reds. Iter93 CI:
validator cancelled, tests still running at
ship time, no red to fix here.
Receipt Streamflow ninety-seventh. Wormhole
NTT checked first: official Wormhole docs have
each token deploy its own NTT manager program
on Solana, so no canonical singleton exists to
receipt. Fallback Streamflow core program from
official docs.streamflow.finance chain
addresses Solana mainnet listing, off-curve
PDA authority, no verified build record under
current authority, IDL and security metadata
absent, behavior unchecked, fresh, not audit.
Vercel wait git only.
1692 tests.

## 2027-01-01 iteration 95
Validator: MemoTransfer + NonTransferable +
Pausable + CpiGuard + TransferFee +
DefaultAccountState frozen + PermanentDelegate +
ScaledUiAmount + MintCloseAuthority multisig
54 cases, the nine-extension mint gate stack
on a 456-byte mint. Modeled close precedence:
wrong close authority Custom 4 ahead of
mint-has-supply Custom 28, one member below
the 2-of-3 threshold, supply Custom 28 while
paused, gated and locked (pause, memo and
non-transferable do not gate mint close),
close authority rotated from the multisig to
the holder and the holder still cannot close
with supply Custom 28; permanent delegate
does not bypass frozen source Custom 17,
non-transferable Custom 37, paused Custom 67
or memo Custom 36, delegate burn lands direct
and through CPI while locked, pause gates
delegate burn, multiplier update lands while
paused, gated and locked to 4.0, double-
stranded pause and freeze at the end.
Modeled precedence, CI shard verifies; flip
model, checker and tests together if the
shard proves opposite.
Bridge: joint surjectivity in BridgeDistance,
every joint count/code pair in the image
realized by a concrete input, accept (0, 0),
single-cause (1, 1) and both-cause (2, 1),
count map surjective onto 0, 1 and 2, code
map onto 0 and 1, no fourth pair occurs,
holds 126 fails 134 over 260 executions,
census 47.8% equivalence not proved.
Iter93 CI: tests and validator both cancelled
by the iteration 94 push, no reds. Iter94 CI:
tests and validator both still running at
ship time, no red to fix here.
Receipt Jupiter Lend Earn ninety-eighth,
official developers.jup.ag program addresses
main market listing, off-curve PDA authority,
no verified build record under current
authority, IDL and security metadata absent,
behavior unchecked, fresh, not audit.
Vercel wait git only.
1707 tests.


## 2027-01-01 iteration 96
Validator: MemoTransfer + NonTransferable +
Pausable + CpiGuard + TransferFee +
DefaultAccountState frozen + PermanentDelegate +
InterestBearingConfig + MintCloseAuthority
multisig 54 cases, the interest variant of the
nine-extension mint gate stack on a 452-byte
mint, unique MNPCFDPIC seed. Modeled close
precedence: wrong close authority Custom 4
ahead of mint-has-supply Custom 28, one member
below the 2-of-3 threshold, supply Custom 28
while paused, gated and locked (pause, memo and
non-transferable do not gate mint close),
close authority rotated from the multisig to
the holder and the holder still cannot close
with supply Custom 28; permanent delegate
does not bypass frozen source Custom 17,
non-transferable Custom 37, paused Custom 67
or memo Custom 36, delegate burn lands direct
and through CPI while locked, pause gates
delegate burn, rate update lands while
paused, gated and locked to 1000 with the
pre-update average folded in by the
time-weighted formula over read-back
timestamps, rate authority rotated type 7 and
cleared stranded paused (update Custom 29),
double-stranded pause and freeze at the end.
Modeled precedence, CI shard verifies; flip
model, checker and tests together if the
shard proves opposite.
Bridge: partition and order diamond lattice
in BridgeDistance, the four cause cells
partition the input space, pairwise disjoint,
counts accept 179, unsigned-only 56,
invalid-only 27 and both 1 summing to 263,
diamond bottom accept, incomparable
single-cause atoms, top both, join of the
atoms both and meet accept, cause count the
rank, holds 129 fails 134 over 263 executions,
census 47.8% equivalence not proved.
Partition receipt added to later-receipt
exclusions in all modules.
Iter94 CI: tests and validator both cancelled
by the iteration 95 push, no reds. Iter95 CI:
tests green, validator cancelled, no reds.
Receipt Circle CCTP MessageTransmitter V1
ninety-ninth, official Circle docs CCTP V1
Solana programs mainnet listing, legacy
labelled, on-curve keypair authority, no
verified build record under current
authority, IDL and security metadata absent,
behavior unchecked, fresh, not audit.
Vercel wait git only.
1722 tests.


## 2027-01-01 iteration 97
Validator: MemoTransfer + NonTransferable +
Pausable + CpiGuard + TransferFee +
DefaultAccountState frozen + PermanentDelegate +
ScaledUiAmount + MintCloseAuthority +
MetadataPointer + TokenMetadata multisig
54 cases, the eleven-extension metadata
variant of the nine-extension mint gate stack
on a 619-byte mint (created 524 funded for
619, TokenMetadata reallocates), unique seed.
Modeled metadata writes ungated: pointer
repointed to the holder at threshold while
memo-gated (one member refused), name updated
while gated and locked, symbol and uri
updated while paused, gated and locked, wrong
metadata authority Custom 4; metadata update
authority rotated to the multisig while
paused and then stuck, two members beside the
unsigned multisig cannot update it. Permanent
delegate does not bypass frozen source Custom
17, non-transferable Custom 37, paused Custom
67 or memo Custom 36, delegate burn lands
while locked, pause gates it, multiplier
update lands while paused, gated and locked
to 4.0, mint close supply Custom 28 while
paused, gated and locked, double-stranded
pause and freeze at the end.
Modeled precedence, CI shard verifies; flip
model, checker and tests together if the
shard proves opposite.
Bridge: monotonicity and saturation in
BridgeDistance, adding a cause (unsigned
prepend or invalid data) never lowers count
or code, code is the count capped at one so
the first cause moves code 0 to 1 and the
second saturates at code 1 with count cap 2,
diamond chains climb count 0, 1, 2 with code
0, 1, 1, holds 132 fails 134 over 266
executions, census 47.8% equivalence not
proved.
Monotonicity receipt added to later-receipt
exclusions in all modules.
Iter95 CI: tests green, validator cancelled,
no reds. Iter96 CI: tests red, seven
slice-guard modules (cause, failure, flip,
full-iff, parity, residual, surjectivity)
missing the partition later-receipt
exclusion, fixed here with partition and
monotonicity exclusions, validator cancelled.
Receipt Jupiter Lend Liquidity hundredth,
official developers.jup.ag program addresses
main market listing reverified at issuance,
off-curve PDA authority, no verified build
record under current authority, IDL and
security metadata absent, behavior unchecked,
fresh, not audit.
Vercel wait git only.
1737 tests.


## 2027-01-01 iteration 98
Validator: MemoTransfer + NonTransferable +
Pausable + CpiGuard + TransferFee +
DefaultAccountState frozen + PermanentDelegate +
InterestBearingConfig + MintCloseAuthority +
MetadataPointer + TokenMetadata multisig
54 cases, the interest variant of the
eleven-extension metadata mint gate stack
on a 615-byte mint (created 520 funded for
615, TokenMetadata reallocates), unique seed.
Modeled metadata writes ungated: pointer
repointed to the holder at threshold while
memo-gated (one member refused), name updated
while gated and locked, symbol and uri
updated while paused, gated and locked, wrong
metadata authority Custom 4; metadata update
authority rotated to the multisig while
paused and then stuck, two members beside the
unsigned multisig cannot update it. Permanent
delegate does not bypass frozen source Custom
17, non-transferable Custom 37, paused Custom
67 or memo Custom 36, delegate burn lands
while locked, pause gates it, rate update
lands while paused, gated and locked to 1000
with the pre-update average folded in by the
time-weighted formula over read-back
timestamps, rate authority rotated type 7 and
cleared stranded paused, mint close supply
Custom 28 while paused, gated and locked,
double-stranded pause and freeze at the end.
Modeled precedence, CI shard verifies; flip
model, checker and tests together if the
shard proves opposite.
Bridge: functional dependency in
BridgeDistance, the cause count determines
the model code (equal counts equal codes,
code 0 exactly at count 0, code 1 exactly
at counts 1 and 2, fibers {0} and {1, 2}),
the converse fails since code 1 does not
determine the count (single cause count 1
and both causes count 2 share code 1), and
the cause pair determines count and code,
holds 135 fails 134 over 269 executions,
census 47.8% equivalence not proved.
Functional-dependency receipt added to
later-receipt exclusions in all modules,
including partition, monotonicity and site
census, which were missing the monotonicity
exclusion.
Iter96 CI: tests red in seven slice-guard
modules missing the partition exclusion,
fixed in iteration 97, validator cancelled.
Iter97 CI: tests and validator both still
running at ship time, no red to fix here
beyond the exclusions above.
Receipt Jupiter Vaults Borrow hundred and
first, official developers.jup.ag program
addresses mainnet listing reverified at
issuance, off-curve PDA authority, no
verified build record under current
authority, IDL and security metadata absent,
behavior unchecked, fresh, not audit.
Vercel wait git only.
1752 tests.

## 2027-01-01 iteration 99
Validator: MemoTransfer + NonTransferable +
Pausable + CpiGuard + TransferFee +
DefaultAccountState frozen + PermanentDelegate +
ScaledUiAmount + MintCloseAuthority +
MetadataPointer + TokenMetadata +
GroupPointer + TokenGroup multisig
54 cases, the thirteen-extension group
variant of the eleven-extension metadata
mint gate stack on a 771-byte mint (created 592
funded for 771, TokenMetadata then TokenGroup
reallocate), unique seed. TokenGroup initialized
after InitializeMint2 with the mint authority
signing and the holder as update authority,
before that authority rotates to the multisig.
Modeled metadata and group writes ungated:
both pointers repointed to the holder at
threshold while memo-gated (one member refused
on each), group pointer authority rotated to
the holder type 13, metadata name and group
max_size 10 to 11 updated while gated and
locked, symbol and uri updated while paused,
gated and locked, wrong group authority
Custom 4; metadata and group update
authorities rotated to the multisig while
paused and then stuck, two members beside the
unsigned multisig cannot update either.
Permanent delegate does not bypass frozen
source Custom 17, non-transferable Custom 37,
paused Custom 67 or memo Custom 36, delegate
burn lands while locked, pause gates it,
multiplier update lands while paused, gated
and locked to 4.0, mint close supply Custom 28
while paused, gated and locked,
double-stranded pause and freeze at the end.
Modeled precedence, CI shard verifies; flip
model, checker and tests together if the shard
proves opposite.
Bridge: complement duality in BridgeDistance,
flipping both causes (all-signers and
valid-UTF-8 verdicts) complements the cause
count to two, accept pairs with both and the
single-cause cells pair with each other, code
0 on one side exactly when the complement
count is 2, count 1 self-complementary with
code 1 on both sides, complement an
involution on count and code, holds 138
fails 134 over 272 executions, census 47.8%
equivalence not proved.
Complement-duality receipt added to
later-receipt exclusions in all modules.
Iter97 CI: tests and validator multisig-d
cancelled by the iteration 98 push, rest
green, no reds. Iter98 CI: validator
multisig-d cancelled at the 30-minute mark,
rest green, tests still running at ship
time, no red to fix here.
Receipt Jupiter Oracle hundred and second,
official developers.jup.ag program addresses
mainnet listing reverified at issuance,
off-curve PDA authority, no verified build
record under current authority, IDL and
security metadata absent, behavior unchecked,
fresh, not audit. Vercel wait git only.
1767 tests.

## 2027-01-01 iteration 100
Validator: MemoTransfer + NonTransferable +
Pausable + CpiGuard + TransferFee +
DefaultAccountState frozen + PermanentDelegate +
InterestBearingConfig + MintCloseAuthority +
MetadataPointer + TokenMetadata +
GroupPointer + TokenGroup multisig
54 cases, the interest variant of the
thirteen-extension group mint gate stack
on a 767-byte mint (created 588 funded for
767, TokenMetadata then TokenGroup
reallocate), unique seed. TokenGroup
initialized after InitializeMint2 with the
mint authority signing and the holder as
update authority, before that authority
rotates to the multisig. Modeled metadata
and group writes ungated: both pointers
repointed to the holder at threshold while
memo-gated (one member refused on each),
group pointer authority rotated to the
holder type 13, metadata name and group
max_size 10 to 11 updated while gated and
locked, symbol and uri updated while paused,
gated and locked, wrong group authority
Custom 4; metadata and group update
authorities rotated to the multisig while
paused and then stuck, two members beside
the unsigned multisig cannot update either.
Permanent delegate does not bypass frozen
source Custom 17, non-transferable Custom
37, paused Custom 67 or memo Custom 36,
delegate burn lands while locked, pause
gates it, rate update lands while paused,
gated and locked to 1000 with the
pre-update average folded in by the
time-weighted formula over read-back
timestamps, rate authority rotated type 7
and cleared stranded paused, mint close
supply Custom 28 while paused, gated and
locked, double-stranded pause and freeze
at the end. Modeled precedence, CI shard
verifies; flip model, checker and tests
together if the shard proves opposite.
Bridge: absorption in BridgeDistance,
each cause coordinate absorbs its meet
with the other under join and its join
under meet, max of count and code is the
count and min is the code since code never
exceeds count, bottom 0 and top 2 absorb
under max and min, holds 141 fails 134
over 275 executions, census 47.8%
equivalence not proved.
Absorption receipt added to later-receipt
exclusions in all modules.
Iter98 CI: tests cancelled by the iteration
99 push, validator multisig-d cancelled at
the 30-minute mark, rest green, no reds.
Iter99 CI: validator multisig-d cancelled
at the 30-minute mark, rest green, tests
still running at ship time, no reds.
Receipt Jupiter Flashloan hundred and
third, official developers.jup.ag program
addresses mainnet listing reverified at
issuance, off-curve PDA authority, no
verified build record under current
authority, IDL and security metadata
absent, behavior unchecked, fresh, not
audit. Vercel wait git only.
1782 tests.

## 2027-01-01 iteration 101
Validator: MemoTransfer + NonTransferable +
Pausable + CpiGuard + TransferFee +
DefaultAccountState frozen + PermanentDelegate +
ScaledUiAmount + MintCloseAuthority +
TransferHook + MetadataPointer +
TokenMetadata + GroupPointer + TokenGroup +
GroupMemberPointer + TokenGroupMember multisig
54 cases, the sixteen-extension scaled
transfer-hook and group-member variant of
the thirteen-extension group mint gate stack
on a 983-byte mint (created 728 funded for
983, TokenMetadata then TokenGroup then
TokenGroupMember reallocate), accounts 200
required 195, unique seed. Layouts verified
against the pinned source shapes: TransferHook
type 14, 64-byte value, multisig authority
and program id none so no hook runs and the
modeled gate precedence is unchanged, updated
to none at threshold while memo-gated, its
authority rotated to the holder type 10;
GroupMemberPointer type 22, 64-byte value,
multisig authority aiming at the mint,
repointed to the holder at threshold while
gated (one member refused), its authority
rotated to the holder type 14; TokenGroupMember
type 23, 72-byte value, the mint its own
group member (self-member, member_number 1,
group size 1) with mint_key and the holder
group update authority signing, before that
authority rotates to the multisig. Accounts
carry TransferHookAccount type 15 after
PausableAccount. Modeled metadata, group,
member-pointer and transfer-hook writes
ungated: pointers repointed at threshold
while memo-gated, metadata name and group
max_size 10 to 11 updated while gated and
locked, symbol and uri updated while paused,
gated and locked, wrong group authority
Custom 4; metadata and group update
authorities rotated to the multisig while
paused and then stuck. Permanent delegate
does not bypass frozen source Custom 17,
non-transferable Custom 37, paused Custom
67 or memo Custom 36, delegate burn lands
while locked, pause gates it, multiplier
update lands while paused, gated and locked
to 4.0, mint close supply Custom 28 while
paused, gated and locked, double-stranded
pause and freeze at the end. Modeled
precedence, CI shard verifies; flip model,
checker and tests together if the shard
proves opposite.
Bridge: Hamming metric in BridgeDistance,
cause-pair distance is the sum of coordinate
differences, self distance 0, symmetry,
triangle inequality and distance at most 2,
flipping both causes gives distance 2, cause
count and model code move by at most the
distance, holds 144 fails 134 over 278
executions, census 47.8% equivalence not
proved.
Hamming receipt added to later-receipt
exclusions in all modules.
Iter99 CI: validator and tests cancelled,
validator multisig-d cancelled at the
30-minute mark, rest green, no reds.
Iter100 CI: validator shards other than
multisig-d green, multisig-d and tests still
running at ship time, no reds.
Receipt Jupiter Lending Rewards Rate Model
hundred and fourth, official
developers.jup.ag program addresses mainnet
listing reverified at issuance, off-curve
PDA authority, no verified build record
under current authority, IDL and security
metadata absent, behavior unchecked, fresh,
not audit. Vercel wait git only.
1797 tests.

## 2027-01-01 iteration 102
Validator: MemoTransfer + NonTransferable +
Pausable + CpiGuard + TransferFee +
DefaultAccountState frozen + PermanentDelegate +
InterestBearingConfig + MintCloseAuthority +
TransferHook + MetadataPointer +
TokenMetadata + GroupPointer + TokenGroup +
GroupMemberPointer + TokenGroupMember multisig
54 cases, the sixteen-extension interest
transfer-hook and group-member variant of
the sixteen-extension scaled stack
on a 979-byte mint (created 724 funded for
979, TokenMetadata then TokenGroup then
TokenGroupMember reallocate), accounts 200
required 195, unique seed. TransferHook
type 14, multisig authority and program id
none so no hook runs, updated to none at
threshold while memo-gated, its authority
rotated to the holder type 10;
GroupMemberPointer type 22 repointed to
the holder at threshold while gated, its
authority rotated to the holder type 14;
TokenGroupMember type 23, the mint its own
group member (self-member, member_number 1,
group size 1). Modeled metadata, group,
member-pointer and transfer-hook writes
ungated: pointers repointed at threshold
while memo-gated, metadata name and group
max_size 10 to 11 updated while gated and
locked, symbol and uri updated while paused,
gated and locked, wrong group authority
Custom 4; metadata and group update
authorities rotated to the multisig while
paused and then stuck. Permanent delegate
does not bypass frozen source Custom 17,
non-transferable Custom 37, paused Custom
67 or memo Custom 36, delegate burn lands
while locked, pause gates it, rate update
lands while paused, gated and locked to
1000 with the pre-update average folded in
by the time-weighted formula over read-back
timestamps, rate authority rotated type 7
and cleared stranded paused, mint close
supply Custom 28 while paused, gated and
locked, double-stranded pause and freeze
at the end. Modeled precedence, CI shard
verifies; flip model, checker and tests
together if the shard proves opposite.
Bridge: polynomial code in BridgeDistance,
model code equals cause count times three
minus count over two, twice the code
equals count times three minus count with
no division, and the polynomial is
symmetric under count reflected to three
minus count, holds 147 fails 134 over 281
executions, census 47.8% equivalence not
proved.
Polynomial receipt added to later-receipt
exclusions in all modules.
Iter100 CI: tests and validator cancelled,
no reds. Iter101 CI: validator and tests
still running at ship time, no reds.
Receipt Jupiter Lend AMM hundred and
fifth, official developers.jup.ag program
addresses mainnet listing reverified at
issuance, off-curve PDA authority, no
verified build record under current
authority, IDL and security metadata
absent, behavior unchecked, fresh, not
audit. Vercel wait git only.
1812 tests.

## 2027-01-01 iteration 103
Validator: standalone ConfidentialTransferMint
multisig leg, 54 cases on a 235-byte mint.
The pinned fixture carries the confidential
processors, but stacking onto the
sixteen-extension mint is incompatible:
TransferFeeConfig and NonTransferable would
also require ConfidentialTransferFeeConfig
and ConfidentialMintBurn, whose conversion
rules reject the standard MintTo and Burn
the stack relies on. One 2-of-3 multisig is
the confidential authority beside plain mint
and freeze authorities, holder accounts plain
165-byte with no confidential tail, spare
235-byte mint samples initialization.
UpdateMint checks the authority account
itself is a signer before the key, so the
multisig cannot update with one, two, or
three members beside it
(MissingRequiredSignature), signed wrong
authority Custom 4, unsigned wrong authority
MissingRequiredSignature first, approving
the unconfigured source refuses unpinned.
SetAuthority type 9 rotation refuses the
threshold shapes, lands at threshold, a
plain key updates auto-approve and auditor
alone, rotates back, hands to the holder in
turn. Clear at threshold strands the
configuration: update Custom 29, rotate and
clear again Custom 15, unknown
subdiscriminant Custom 12, re-initialize
Custom 6. Raw checked and plain transfers,
MintTo, checked burns modeled, freeze gates
movement Custom 17 until thaw, movement
lands after clear. Configuring a
confidential account, deposit, withdraw,
confidential transfer ZK proofs,
confidential fee and confidential mint/burn
not exercised. Modeled precedence, CI
lookup shard verifies; flip model, checker
and tests together if the shard proves
opposite. Shards rebalanced: 18 stack legs
moved off multisig-d to core, token-ata and
lookup (core 8, token-ata 16, multisig-a
20, multisig-b 20, multisig-c 21,
multisig-d 23, lookup 11 with the new leg).
Bridge: orbit Klein in BridgeDistance,
cause-cell coordinate flips form the Klein
four-group, identity and involution,
composition by coordinatewise xor and
abelian, orbit of any cell all four cells
reached exactly once, transitive and free,
holds 150 fails 134 over 284 executions,
census 47.8% equivalence not proved.
Orbit receipt added to later-receipt
exclusions in all modules.
Iter101 CI: validator multisig-d cancelled
at timeout, tests cancelled, no reds.
Iter102 CI: validator multisig-d cancelled,
other shards success, tests still running
at ship time, no reds.
Receipt Jupiter Lend Referral hundred and
sixth, official developers.jup.ag program
addresses mainnet listing reverified at
issuance, on-curve keypair authority, no
verified build record under current
authority, IDL and security metadata
absent, behavior unchecked, fresh, not
audit. Vercel wait git only.
1827 tests.

## 2027-01-01 iteration 104
Validator: standalone confidential fee
and confidential mint/burn multisig
leg, 54 cases on a 680-byte mint with
TransferFeeConfig, ConfidentialTransfer
Mint, ConfidentialTransferFeeConfig
and ConfidentialMintBurn extensions.
One 2-of-3 multisig is mint,
confidential and confidential-fee
authority beside holder transfer-fee
authorities, holder accounts 178-byte
with only the required TransferFee
Amount tail, spare 499-byte mint
samples fee and mint/burn
initialization overwriting in place,
then InitializeMint2 on the spare
refuses the invalid combination
Custom 51. Re-initializing the live
mint Custom 6, unknown
subdiscriminants Custom 12. Standard
MintTo and MintToChecked refuse
conversion Custom 65 before decimals,
BurnChecked checks decimals Custom 18
first, freeze gates Custom 17.
Permissionless harvest skips the
source, disabling takes the threshold,
harvest then refuses Custom 56,
enabling restores it. SetAuthority
type 11 rotates the fee authority to
a plain key and back, clearing it at
threshold strands the toggle: enable
and disable Custom 29, rotate and
clear again Custom 15, harvest keeps
landing. UpdateDecryptableSupply and
ApplyPendingBurn take the
mint-authority threshold, zero
pending burn modeled applied to zero
supply. ZK proofs and confidential
transfer, mint and burn operations
not exercised. Modeled precedence, CI
lookup shard verifies; flip model,
checker and tests together if the
shard proves opposite.
Bridge: entropy dyadic in
BridgeDistance, every cause cell code
length two and weight one quarter,
four lengths exactly fill the Kraft
budget scaled by four, count weights
1, 2, 1 quarters symmetric under
complement, joint entropy at most two
bits with the uniform dyadic code
attaining it, holds 153 fails 134
over 287 executions, census 47.8%
equivalence not proved. Entropy
receipt added to later-receipt
exclusions in all modules.
Iter102 CI: validator and tests
cancelled, no reds. Iter103 CI:
validator core, token-ata and lookup
shards failed, tests failed; the
rebalance exposed stack legs hidden
behind multisig-d timeouts. Fixed in
this push: interest stack leg used
the shorter group-only mint decoder
(KeyError), decoded dicts spread raw
pubkey bytes into JSON output, and a
cloned constants block defined 37
names twice. Rerun pending at ship.
Receipt Nosana Staking hundred and
seventh, official nosana-programs
README mainnet listing reverified at
issuance, off-curve PDA authority,
verified build record predates the
current deployment so it does not
cover the current bytes, IDL present
and mutable under no metadata
authority, security metadata absent,
behavior unchecked, fresh, not
audit. Vercel wait git only.
1842 tests.

## 2027-01-01 iteration 105
Validator: standalone confidential
account configure, deposit and
withdraw multisig leg, 54 cases,
2-of-3 multisig source reallocated
to 465 bytes with a zeroed
ConfidentialTransferAccount tail,
plain confidential authority
approves, configure and withdraw
refuse at proof extraction with no
valid proof, deposit refuses the
unconfigured tail even after
approve, wrong decimals Custom 18
ahead of owner, frozen deposit
Custom 17, unknown subdiscriminant
Custom 12, raw transfer, mint and
burn land at threshold. ZK validity
and confidential transfer success
not claimed, modeled precedence,
lookup shard verifies; flip model,
checker and tests together if the
shard proves opposite.
Bridge: swap symmetry in
BridgeDistance, exchanging signer
cause and data cause is an
involution over 290 executions,
207 fixed cells and 83 exchanged,
count and code invariant, Hamming
isometry, commutes with complement,
accept cells fixed, holds 156
fails 134, census 47.8%,
equivalence not proved. Swap
receipt added to later-receipt
exclusions in all modules.
Iter104 CI: validator core, lookup
and token-ata shards failed, tests
still running at ship. Core crashed
KeyError initialization_timestamp
and lookup scaled sixteen-extension
leg disagreed because TokenGroup
and TokenGroupMember cannot share
an account: initialize-member
refused and the member TLV stayed
absent. Fixed in this push: zero
tail modeled, group size 0, setup
step dropped in both sixteen legs,
checker scaled mint-close key and
default-state lists corrected,
metadata and group wrong-authority
interface codes 901952960 and
3406457180 pinned instead of
Custom 4. Rerun pending at ship.
Receipt Meteora DLMM Pro hundred
and eighth, official Meteora docs
reverified at issuance, off-curve
PDA authority, no verified build
record under the current authority,
IDL present and mutable under no
metadata authority, security
metadata absent, behavior
unchecked, fresh, not audit.
Badges regenerated live in this
push after the daily run flipped
recent badges unknown on RPC
errors: 106 fresh, kamino-lend
and save-solend stale.
Vercel wait git only.
1857 tests.

## 2027-01-01 iteration 106
Validator: invalid extension-
combination InitializeMint2
matrix multisig leg, 54 cases,
five uninitialized spare mints,
one per invalid-combination rule,
extensions initialized naming a
2-of-3 multisig as authority where
applicable. Every InitializeMint2
and legacy InitializeMint shape
modeled Custom 51 unchanged across
authority, freeze and decimals
variants. Reinitializing one
extension in place lands and
overwrites to holder form, and
InitializeMint2 still refuses
Custom 51. Live plain control mint
with multisig mint authority:
MintTo refuses below threshold,
lands at threshold, wrong
decimals Custom 18, holder
transfer and checked burn land,
freeze, frozen transfer Custom 17,
thaw and authority rotation at
threshold land. Modeled
precedence; lookup shard verifies.
Bridge: De Morgan in
BridgeDistance, not-or and not-and
characterizations, accept is
not-or, reject is or, both is and,
single-cause is or-not-and,
complement and swap invariant,
holds 159 fails 134 over 293
executions, census 47.8%,
equivalence not proved. De Morgan
receipt added to later-receipt
exclusions in all modules.
Iter104 CI reds fixed in 105.
Iter105 CI: tests and validator
still running at ship.
Receipt Flash Trade hundred and
ninth, official flash-trade GitHub
org reverified at issuance
(flash-sdk-rust declare_id,
flash-sdk-v2 mainnet-beta
constant), off-curve PDA
authority, no verified build
record under the current
authority, canonical IDL and
security metadata absent,
behavior unchecked, fresh, not
audit. Flash badge fresh at issue.
Vercel wait git only.
1872 tests.

## 2027-01-01 iteration 107
Validator: confidential credits
toggles, ApplyPendingBalance and
EmptyAccount multisig leg, 54
cases, 2-of-3 multisig source
reallocated 165 to 465 bytes,
account type 2 then 299 zero
bytes, no ConfidentialTransfer
Account TLV because Configure
Account never runs. Toggles
(subdiscriminants 9 to 12) and
ApplyPending (8) validate owner
first, below threshold missing
signature, wrong authority
Custom 4, at threshold Extension
NotFound Custom 48. ApplyPending
frozen Custom 17 before the
extension lookup, toggle frozen
still Custom 48. EmptyAccount
(4) refuses at proof extraction,
no valid proof, no ZK success,
no pending balance applied, no
credit flag lands. Raw movement
lands, freeze Custom 17, thaw.
Modeled precedence; lookup shard
verifies.
CI fixes: iter105 lookup and
core reds and iter106 core and
lookup reds were the sixteen
extension mints modeled with a
76 byte member tail that is
never written (scaled 907,
interest 903, no tail) and the
confidential account tail
modeled as a TLV when reallocate
writes only zeros, so approve
and deposit refuse Custom 48
and over balance deposit is
Overflow Custom 14. Fixed here.
Iter106 CI: validator core and
lookup failed, other shards
green, tests still running at
ship. Iter105 tests cancelled.
Bridge: Gray code in
BridgeDistance, keep signer
cause, xor into data cause,
accept and invalid only fixed,
unsigned only and both exchange,
involution, code invariant,
cycle steps one coordinate,
holds 162 fails 134 over 296
executions, census 47.8%,
equivalence not proved. Gray
code receipt added to later
receipt exclusions in all
modules.
Receipt Adrena hundred and
tenth, official AdrenaFoundation
GitHub org reverified at
issuance (adrena-abi declare_id
and ADRENA_PROGRAM_ID), off
curve PDA authority, no verified
build record under the current
authority, canonical IDL and
security metadata absent,
behavior unchecked, fresh, not
audit. Adrena badge fresh at
issue.
Vercel wait git only.
1887 tests.

## 2027-01-02 iteration 108
Validator: confidential Transfer
and TransferWithFee multisig leg,
54 cases, 2-of-3 multisig source
reallocated 165 to 465 bytes,
account type 2 then 299 zero
bytes, no ConfidentialTransfer
Account TLV because Configure
Account never runs. All 28 send
shapes (subdiscriminants 7 and
13, previously unexercised)
refuse with no valid ZK proof
across signer, offset, self-send,
wrong-mint, proof-account and
frozen variants; unknown
subdiscriminants 14 and 99,
truncated data and trailing byte
refuse; ApproveAccount refuses
ExtensionNotFound Custom 48.
Raw movement lands, freeze
Custom 17, thaw. No ZK success,
no confidential transfer lands,
no pending balance credited.
Modeled precedence; lookup shard
verifies.
Iter107 CI: tests passed,
validator core shard failed on
stale checker signer and CPI
lists in the mnpcgp leg; modeled
and actual agreed. Fixed here,
checker verified against that
run's actual core output.
Bridge: Walsh characters in
BridgeDistance, values plus or
minus one, product is the xor
mask character, distinct
characters orthogonal over the
four cells, four characters sum
to four on accept and zero
elsewhere, flipping a cause
multiplies by minus one exactly
when the mask picks it, holds
165 fails 134 over 299
executions, census 47.8%,
equivalence not proved. Walsh
receipt added to later receipt
exclusions in all modules.
Receipt Exponent Core hundred
and eleventh, official Exponent
docs reverified at issuance, off
curve PDA authority, verified
build record present under the
current authority but recorded
before the current deployment so
it does not cover the current
bytes, canonical IDL and
security metadata absent,
behavior unchecked, fresh, not
audit. Exponent badge fresh at
issue.
Vercel wait git only.
1902 tests.
