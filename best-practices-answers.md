# Meridian — OpenSSF Best Practices "Passing" answers (updated)

Updated 2026-11-08 (second pass) after the morning's uploads and the
lint/static-analysis work. Criterion IDs and text are from the canonical
list at https://www.bestpractices.dev/en/criteria/0 (67 Passing
criteria: Basics 13, Change Control 9, Reporting 8, Quality 13,
Security 16, Analysis 8).

**Scope note:** "Public repo" below means
`github.com/meridian-dev-33/meridian-demo`, re-verified via the GitHub API on
2026-11-08 ~11:00 CST: LICENSE, SECURITY.md, CONTRIBUTING.md, README,
`.github/workflows/{scorecard,tests}.yml`, `tests/{test_demo,
test_meridian}.py` all present; release **v0.1.0 published** (not
draft); Issues enabled (`has_issues: true`); latest Actions runs green
(tests, Scorecard, CodeQL all `success` on 03d202d). "Local repo" means
`~/workspace/orrery-real/`. Answers judge the **public** repo, since
that is what the badge evaluates; the only files not yet uploaded are
the ones from this second pass (lint config, updated workflow, updated
source/test files — listed at the bottom).

## Tally

- **Met: 54** · **Unmet: 3** · **N/A: 8** · **UNKNOWN: 2** · Total: 67
  (Basics 13/0/0/0, Change Control 8/0/1/0, Reporting 5/0/3/0,
  Quality 12/1/0/0, Security 12/0/2/2, Analysis 4/2/2/0.)
- MUST criteria currently Unmet: **none**.
- MUST criteria UNKNOWN (need maintainer self-attestation in the form):
  `know_secure_design`, `know_common_errors`.
- Unmet (all SUGGESTED, none blocks Passing): `test_most` (coverage
  48%, measured — not "most"), `dynamic_analysis`,
  `dynamic_analysis_enable_assertions` (no fuzzing/dynamic analysis).

## Basics (13)

| Criterion | Verdict | Evidence / gap |
|---|---|---|
| `description_good` (MUST) | Met | README.md header + live site describe what Meridian does in plain language. |
| `interact` (MUST) | Met | README covers how to obtain; CONTRIBUTING.md (in the public repo since this morning) covers feedback/contribution. |
| `contribution` (MUST) | Met | CONTRIBUTING.md in the public repo: PR process stated. |
| `contribution_requirements` (SHOULD) | Met | Same file states requirements (tests must pass, OpenAI-compatible router, no external APIs). |
| `floss_license` (MUST) | Met | MIT LICENSE at the public repo root (verified via API). |
| `floss_license_osi` (SUGGESTED) | Met | MIT is OSI-approved; LICENSE file present in the public repo. |
| `license_location` (MUST) | Met | LICENSE at the public repo root (verified via API). |
| `documentation_basics` (MUST) | Met | README.md + demo/README.md cover install, start, use; SECURITY.md covers the secure-use notes (no keys/secrets). |
| `documentation_interface` (MUST) | Met | README documents router/provider/demo HTTP interfaces (`/v1/chat/completions`, `/v1/models`, `/v1/manifest`, `/v1/fingerprint`, `/v1/demo/health`, `/v1/demo/chat`). |
| `sites_https` (MUST) | Met | Repo (github.com), site (meridian-alpha-jet.vercel.app), demo backend (meridian-demo-3z7h.onrender.com) all HTTPS. |
| `discussion` (MUST) | Met | GitHub Issues enabled on the public repo (`has_issues: true`, verified via API 2026-11-08). |
| `english` (SHOULD) | Met | All docs, README, site, and code comments are in English. |
| `maintained` (MUST) | Met | Active development 2026-11-07–08; commits in 2 days; solo maintainer responding. |

## Change Control (9)

| Criterion | Verdict | Evidence / gap |
|---|---|---|
| `repo_public` (MUST) | Met | Public repo: github.com/meridian-dev-33/meridian-demo. |
| `repo_track` (MUST) | Met | Git history tracks what/who/when for every change. |
| `repo_interim` (MUST) | Met | Commits between scaffold and now — interim versions, not only final releases. |
| `repo_distributed` (SUGGESTED) | Met | Git. |
| `version_unique` (MUST) | Met | Release v0.1.0 published (verified via API, not a draft). |
| `version_semver` (SUGGESTED) | Met | v0.1.0 follows semver. |
| `version_tags` (SUGGESTED) | Met | Git tag v0.1.0 on the release (verified via API). |
| `release_notes` (MUST) | Met | v0.1.0 GitHub release carries the drafted notes (what's in it + known limitations). |
| `release_notes_vulns` (MUST) | N/A | No publicly known vulnerabilities to list in the notes. |

## Reporting (8)

| Criterion | Verdict | Evidence / gap |
|---|---|---|
| `report_process` (MUST) | Met | GitHub Issues enabled (`has_issues: true`); CONTRIBUTING.md points bug reports there. |
| `report_tracker` (SHOULD) | Met | Same — GitHub Issues is the tracker. |
| `report_responses` (MUST) | N/A | No bug reports submitted in the last 2–12 months — project is 2 days old, 0 stars. |
| `enhancement_responses` (SHOULD) | N/A | No enhancement requests yet. |
| `report_archive` (MUST) | Met | GitHub Issues archive (enabled with Issues). |
| `vulnerability_report_process` (MUST) | Met | SECURITY.md in the public repo documents the process (GitHub private vulnerability reporting only, no email). |
| `vulnerability_report_private` (MUST) | Met | Same file; private vulnerability reporting was enabled in repo Settings this morning (browser-verified) and the file instructs private reports only. |
| `vulnerability_report_response` (MUST) | N/A | No vulnerability reports received in the last 6 months. |

## Quality (13)

| Criterion | Verdict | Evidence / gap |
|---|---|---|
| `build` (MUST) | Met | Dockerfile + requirements.txt + start.sh; Render builds the demo from the Dockerfile. |
| `build_common_tools` (SUGGESTED) | Met | pip, Docker, bash — standard tools. |
| `build_floss_tools` (SHOULD) | Met | All build tools are FLOSS. |
| `test` (MUST) | Met | 22 tests in the public repo (`tests/test_demo.py`, `tests/test_meridian.py`, verified via API) and passing in CI (latest run `success`). |
| `test_invocation` (SHOULD) | Met | Documented in CONTRIBUTING.md (`python -m unittest discover -s tests -v`); file is in the public repo. |
| `test_most` (SUGGESTED) | Unmet | Coverage measured 2026-11-08: **48%** total (demo/server.py 56%, provider/server.py 21%, router/server.py 45%, router/voucher.py 96%). The uncovered bulk is the real-model paths. 48% is not "most". Does not block Passing (SUGGESTED). |
| `test_continuous_integration` (SUGGESTED) | Met | `.github/workflows/tests.yml` in the public repo; latest run green (verified via API). |
| `test_policy` (MUST) | Met | Policy in CONTRIBUTING.md ("tests must pass before a PR; major new functionality must come with tests") and in practice — see git history. |
| `tests_are_added` (MUST) | Met | Git history: test commits accompany feature commits (vouchers/verification/failover tests; demo backend tests added with the demo). |
| `tests_documented_added` (SUGGESTED) | Met | Stated in CONTRIBUTING.md, which is in the public repo. |
| `warnings` (MUST) | Met | Ruff configured (`pyproject.toml`, explicit rule set E/F/UP/I/B/BLE/RUF) and enforced in CI (`ruff check .` on every push/PR). |
| `warnings_fixed` (MUST) | Met | Ruff's first run found 15 issues, all fixed (verified clean 2026-11-08). ResourceWarnings in test output fixed: HTTPError responses closed, `server_close()` after every `shutdown()`, and the `llama_cpp` import made lazy (its import leaks a /dev/null handle). Suite runs clean with `PYTHONWARNINGS=error::ResourceWarning`. |
| `warnings_strict` (SUGGESTED) | Met | CI runs tests with `PYTHONWARNINGS=error::ResourceWarning`, so any future warning fails the run. |

## Security (16)

| Criterion | Verdict | Evidence / gap |
|---|---|---|
| `know_secure_design` (MUST) | UNKNOWN | Requires maintainer self-attestation (Saltzer/Schroeder principles); cannot be verified from the repo alone. **The maintainer must attest in the bestpractices.dev form.** |
| `know_common_errors` (MUST) | UNKNOWN | Requires maintainer self-attestation; cannot be verified from the repo alone. **Same — attest in the form.** |
| `crypto_published` (MUST) | Met | Only published, expert-reviewed algorithms: Ed25519 signatures, SHA-256. |
| `crypto_call` (SHOULD) | Met | Uses the `cryptography` library; no home-rolled crypto. |
| `crypto_floss` (MUST) | Met | `cryptography` is FLOSS (Apache/BSD). |
| `crypto_keylength` (MUST) | Met | Ed25519 (256-bit curve) and SHA-256 exceed the NIST 2030 minimums (224-bit ECC / 224-bit hash). |
| `crypto_working` (MUST) | Met | No broken algorithms in the code — grep found no MD5/SHA-1/DES/RC4 usage. |
| `crypto_weaknesses` (SHOULD) | Met | No SHA-1 or other known-seriously-weak mechanisms. |
| `crypto_pfs` (SHOULD) | N/A | No key-agreement protocols — vouchers are signatures, not key exchange. |
| `crypto_password_storage` (MUST) | N/A | No passwords stored; no user authentication anywhere in the project. |
| `crypto_random` (MUST) | Met | `Ed25519PrivateKey.generate()` uses the OS CSPRNG via the `cryptography` library; no insecure RNG used for keys/nonces. |
| `delivery_mitm` (MUST) | Met | GitHub, Vercel, and Render all over HTTPS; GGUF downloads over HTTPS. |
| `delivery_unsigned` (MUST) | Met | Model downloads are fetched over HTTPS and SHA-256-verified in the Dockerfile; no hash is retrieved over plain HTTP. |
| `vulnerabilities_fixed_60_days` (MUST) | Met | No publicly known medium-or-higher vulnerabilities; project is 2 days old, none reported. |
| `vulnerabilities_critical_fixed` (SHOULD) | Met | No critical vulnerabilities reported. |
| `no_leaked_credentials` (MUST) | Met | Grep of the repo found no private keys or passwords; by design there are no secrets at all (no API keys anywhere). |

## Analysis (8)

| Criterion | Verdict | Evidence / gap |
|---|---|---|
| `static_analysis` (MUST) | Met | Ruff + bandit configured and run: `ruff check .` clean, `bandit -r demo provider router` 0 issues (2 documented `# nosec B310` — registry-only, scheme-checked URLs). Both run in CI on every push/PR (`.github/workflows/tests.yml`). |
| `static_analysis_common_vulnerabilities` (SUGGESTED) | Met | Bandit (common-vulnerability scanner) in CI; first run 0 issues. |
| `static_analysis_fixed` (MUST) | Met | Ruff found 15 issues on its first run — all fixed, re-run clean. Bandit found 2 (B310 urlopen) — addressed with scheme validation (`_check_scheme` in router/server.py) plus documented `# nosec`. |
| `static_analysis_often` (SUGGESTED) | Met | Ruff + bandit steps in `tests.yml`, run on every push and pull request. First public run triggers on the upload push itself (not yet observed in the public repo — verify the run goes green after upload). |
| `dynamic_analysis` (SUGGESTED) | Unmet | No fuzzing or dynamic analysis tool used. Does not block Passing (SUGGESTED). |
| `dynamic_analysis_unsafe` (SUGGESTED) | N/A | Project code is Python (memory-safe); llama.cpp is a dependency, not software produced by the project. |
| `dynamic_analysis_enable_assertions` (SUGGESTED) | Unmet | No assertion-enabled analysis configuration. Does not block Passing (SUGGESTED). |
| `dynamic_analysis_fixed` (MUST) | N/A | No dynamic analysis run, so no findings to fix. |

## What blocks "Passing" now (in priority order)

1. **Upload this second pass to the public repo** — `pyproject.toml`,
   updated `.github/workflows/tests.yml`, updated CONTRIBUTING.md,
   updated `demo/server.py`, `provider/server.py`, `router/server.py`,
   `tests/test_demo.py`, `tests/test_meridian.py`. Staged in
   `~/workspace/meridian-demo-render/` (mirror layout). After upload,
   verify the first CI run goes green (ruff + bandit + tests with
   warnings-as-errors).
2. **Maintainer attestation in the form** — `know_secure_design` and
   `know_common_errors` are the only MUSTs not verifiable from the
   repo. The person submitting the badge must attest the project
   follows secure-design principles and knows common error types.
   Nothing else blocks Passing: no MUST is Unmet.

## Notes / honest caveats

- **Coverage is 48%** (measured 2026-11-08, after this pass: 639
  statements). `test_most` stays Unmet. This does not block Passing
  (SUGGESTED), but do not claim the badge says anything about
  coverage — and do not publish the Codecov badge yet, it would show
  48%.
- **Scorecard is live at 4.0/10** (api.securityscorecards.dev,
  2026-11-08 15:34 UTC) — License 10, Security-Policy 10, Vulnerabilities
  10, but Branch-Protection -1, CI-Tests -1, Code-Review 0,
  Pinned-Dependencies 1, Dependency-Update-Tool 0. The score predates
  some of this morning's work and may be stale; Branch-Protection -1
  despite the rule being created is worth a re-check (Scorecard may
  want stricter settings or a fresh scan). Scorecard is a separate
  badge from Best Practices — it does not block the Best Practices
  application, but a 4.0 public score is modest.
- **First CI run of the new workflow is unobserved.** The ruff +
  bandit steps have only run locally (clean). The upload push will
  trigger the first public run; confirm it goes green before calling
  `static_analysis_often` fully settled.
- The two UNKNOWN criteria are attestation, not code — they cannot be
  closed by prep work alone.
