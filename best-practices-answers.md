# Meridian — OpenSSF Best Practices "Passing" first-pass answers

Drafted 2026-11-08 from the actual repo state. Criterion IDs and text are
from the canonical list at https://www.bestpractices.dev/en/criteria/0
(67 Passing criteria: Basics 13, Change Control 9, Reporting 8,
Quality 13, Security 16, Analysis 8).

**Scope note:** "Public repo" below means
`github.com/meridian-dev-33/meridian-demo` as verified via the GitHub API on
2026-11-08: NO license file, NO `.github/workflows`, NO releases, NO
SECURITY.md, NO tests directory, 0 stars, created 2026-11-07, default
branch `main`. "Local repo" means `~/workspace/orrery-real/`, which has
the full project (tests, workflow, LICENSE, docs) but is not all pushed.
Answers judge the **public** repo, since that is what the badge
evaluates; where the local repo already has the fix, the gap line says
so — uploading those files is the main unblocker.

## Tally

- **Met: 27** · **Unmet: 24** · **N/A: 9** · **UNKNOWN: 7** · Total: 67
  (Basics 6/6/0/1, Change Control 4/4/1/0, Reporting 0/2/3/3,
  Quality 5/7/0/1, Security 12/0/2/2, Analysis 0/5/3/0.)
- MUST criteria currently Unmet (these block Passing): `interact`,
  `contribution`, `floss_license`, `license_location`, `version_unique`,
  `release_notes`, `vulnerability_report_process`,
  `vulnerability_report_private`, `test`, `warnings`, `warnings_fixed`,
  `static_analysis`.
- MUST criteria UNKNOWN (need verification/attestation): `discussion`,
  `report_process`, `report_archive`, `know_secure_design`,
  `know_common_errors`.

## Basics (13)

| Criterion | Verdict | Evidence / gap |
|---|---|---|
| `description_good` (MUST) | Met | README.md header + live site describe what Meridian does in plain language. |
| `interact` (MUST) | Unmet | README covers how to obtain; how to give feedback / contribute lives in CONTRIBUTING.md, which exists only locally, not in the public repo or on the site. |
| `contribution` (MUST) | Unmet | CONTRIBUTING.md drafted locally (PR process stated); not in the public repo. |
| `contribution_requirements` (SHOULD) | Unmet | Same file states requirements (tests must pass, OpenAI-compatible router, no external APIs); not published yet. |
| `floss_license` (MUST) | Unmet | MIT license present locally; **missing in the public repo** — the single biggest blocker. (LICENSE copy is staged in `meridian-demo-render/` ready to upload.) |
| `floss_license_osi` (SUGGESTED) | Unmet | MIT is OSI-approved, but no license file exists in the public repo to point at. |
| `license_location` (MUST) | Unmet | No LICENSE/COPYING file at the public repo root. |
| `documentation_basics` (MUST) | Met | README.md + demo/README.md cover install, start, use; SECURITY.md covers the secure-use notes (no keys/secrets). |
| `documentation_interface` (MUST) | Met | README documents router/provider/demo HTTP interfaces (`/v1/chat/completions`, `/v1/models`, `/v1/manifest`, `/v1/fingerprint`, `/v1/demo/health`, `/v1/demo/chat`). |
| `sites_https` (MUST) | Met | Repo (github.com), site (meridian-alpha-jet.vercel.app), demo backend (meridian-demo-3z7h.onrender.com) all HTTPS. |
| `discussion` (MUST) | UNKNOWN | GitHub Issues/PRs are the presumed mechanism (on by default); not verified via the GitHub API. |
| `english` (SHOULD) | Met | All docs, README, site, and code comments are in English. |
| `maintained` (MUST) | Met | Active development 2026-11-07–08; 18 commits in 2 days; solo maintainer responding. |

## Change Control (9)

| Criterion | Verdict | Evidence / gap |
|---|---|---|
| `repo_public` (MUST) | Met | Public repo: github.com/meridian-dev-33/meridian-demo. |
| `repo_track` (MUST) | Met | Git history tracks what/who/when for every change. |
| `repo_interim` (MUST) | Met | 18 commits between scaffold and now — interim versions, not only final releases. |
| `repo_distributed` (SUGGESTED) | Met | Git. |
| `version_unique` (MUST) | Unmet | No release cut yet; no version identifier assigned to anything users run. |
| `version_semver` (SUGGESTED) | Unmet | v0.1.0 planned (release notes drafted), not cut. |
| `version_tags` (SUGGESTED) | Unmet | No git tags. |
| `release_notes` (MUST) | Unmet | `release-notes-v0.1.0.md` drafted locally; no GitHub release published. |
| `release_notes_vulns` (MUST) | N/A | No release notes exist yet and there are no publicly known vulnerabilities to list. |

## Reporting (8)

| Criterion | Verdict | Evidence / gap |
|---|---|---|
| `report_process` (MUST) | UNKNOWN | Presumably GitHub Issues (on by default); not verified via the GitHub API. |
| `report_tracker` (SHOULD) | UNKNOWN | Same as above. |
| `report_responses` (MUST) | N/A | No bug reports submitted in the last 2–12 months — project is 1 day old, 0 stars. |
| `enhancement_responses` (SHOULD) | N/A | No enhancement requests yet. |
| `report_archive` (MUST) | UNKNOWN | Presumably GitHub Issues archive (on by default); not verified via API. |
| `vulnerability_report_process` (MUST) | Unmet | SECURITY.md drafted locally, not in the public repo; whether GitHub private vulnerability reporting is enabled on the repo was not verified. |
| `vulnerability_report_private` (MUST) | Unmet | Same — process not published yet (draft says GitHub private reporting only, no email). |
| `vulnerability_report_response` (MUST) | N/A | No vulnerability reports received in the last 6 months. |

## Quality (13)

| Criterion | Verdict | Evidence / gap |
|---|---|---|
| `build` (MUST) | Met | Dockerfile + requirements.txt + start.sh; Render builds the demo from the Dockerfile. |
| `build_common_tools` (SUGGESTED) | Met | pip, Docker, bash — standard tools. |
| `build_floss_tools` (SHOULD) | Met | All build tools are FLOSS. |
| `test` (MUST) | Unmet | 22 tests exist locally (11 + 11) and pass, but the public repo has **no tests directory**. |
| `test_invocation` (SHOULD) | Unmet | Documented in the local CONTRIBUTING.md (`python -m unittest discover -s tests -v`); not published. |
| `test_most` (SUGGESTED) | UNKNOWN | No coverage measurement has been run. |
| `test_continuous_integration` (SUGGESTED) | Unmet | `.github/workflows/tests.yml` exists locally; not in the public repo, so no CI runs there. |
| `test_policy` (MUST) | Met | Policy in CONTRIBUTING.md draft ("tests must pass before a PR; major new functionality must come with tests") and in practice — see git history. |
| `tests_are_added` (MUST) | Met | Git history: test commits accompany feature commits (vouchers/verification/failover tests; demo backend tests added with the demo). |
| `tests_documented_added` (SUGGESTED) | Unmet | Stated only in the local CONTRIBUTING.md draft; not published. |
| `warnings` (MUST) | Unmet | No linter or warning-flag setup configured (no ruff/flake8/pylint config). |
| `warnings_fixed` (MUST) | Unmet | No warning tooling in place; test runs currently emit ResourceWarnings (unclosed sockets) that are not addressed. |
| `warnings_strict` (SUGGESTED) | Unmet | No strict-warnings configuration. |

## Security (16)

| Criterion | Verdict | Evidence / gap |
|---|---|---|
| `know_secure_design` (MUST) | UNKNOWN | Requires maintainer self-attestation (Saltzer/Schroeder principles); cannot be verified from the repo alone. |
| `know_common_errors` (MUST) | UNKNOWN | Requires maintainer self-attestation; cannot be verified from the repo alone. |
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
| `vulnerabilities_fixed_60_days` (MUST) | Met | No publicly known medium-or-higher vulnerabilities; project is 1 day old, none reported. |
| `vulnerabilities_critical_fixed` (SHOULD) | Met | No critical vulnerabilities reported. |
| `no_leaked_credentials` (MUST) | Met | Grep of the repo found no private keys or passwords; by design there are no secrets at all (no API keys anywhere). |

## Analysis (8)

| Criterion | Verdict | Evidence / gap |
|---|---|---|
| `static_analysis` (MUST) | Unmet | No static analysis tool configured or run (e.g. ruff/bandit not set up). |
| `static_analysis_common_vulnerabilities` (SUGGESTED) | Unmet | No static analysis tool in use. |
| `static_analysis_fixed` (MUST) | N/A | No static analysis run, so no findings to fix. |
| `static_analysis_often` (SUGGESTED) | Unmet | No CI static analysis on commits. |
| `dynamic_analysis` (SUGGESTED) | Unmet | No fuzzing or dynamic analysis tool used. |
| `dynamic_analysis_unsafe` (SUGGESTED) | N/A | Project code is Python (memory-safe); llama.cpp is a dependency, not software produced by the project. |
| `dynamic_analysis_enable_assertions` (SUGGESTED) | Unmet | No assertion-enabled analysis configuration. |
| `dynamic_analysis_fixed` (MUST) | N/A | No dynamic analysis run, so no findings to fix. |

## What blocks "Passing" (in priority order)

1. **Upload the LICENSE to the public repo** — fixes `floss_license`,
   `floss_license_osi`, `license_location` (3 criteria). File is staged
   in `meridian-demo-render/LICENSE`, ready to upload.
2. **Upload SECURITY.md** — fixes `vulnerability_report_process`,
   `vulnerability_report_private` (2 MUSTs). File is staged in both
   repos; also verify GitHub private vulnerability reporting is enabled
   on the repo.
3. **Upload CONTRIBUTING.md + tests + CI workflow** — fixes `interact`,
   `contribution`, `contribution_requirements`, `test`,
   `test_invocation`, `test_continuous_integration`,
   `tests_documented_added` (7 criteria).
4. **Cut the v0.1.0 release** (tag + GitHub release with the drafted
   notes) — fixes `version_unique`, `version_semver`, `version_tags`,
   `release_notes` (4 criteria).
5. **Add a linter and fix warnings** — fixes `warnings`,
   `warnings_fixed`, `warnings_strict` (3 criteria; the ResourceWarnings
   in test output need addressing too).
6. **Add static analysis** (e.g. ruff + bandit, run in CI) — fixes
   `static_analysis` and its SUGGESTED companions (3 criteria).
7. **Verify via the GitHub API** whether Issues are enabled (fixes
   `discussion`, `report_process`, `report_tracker`, `report_archive`)
   and get the maintainer's self-attestation for `know_secure_design`
   and `know_common_errors`.

After steps 1–6 plus the verifications in step 7, the project should be
at or near Passing: 27 Met today, with 24 Unmet mostly fixable by
uploading files that already exist locally.
