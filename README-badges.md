# Meridian README badges

Copy this block to the top of the public repo README
(`meridian-dev-33/meridian-demo`, file `README.md`). Do not paste it into the
local repo's README — the local repo is not on GitHub, so its badges
would point at the public repo anyway.

Notes:
- The CI badge works as soon as `.github/workflows/tests.yml` lands on `main`.
- The Scorecard badge 404s / renders broken for ~24–48 h after the first
  `scorecard.yml` run publishes results to the OpenSSF database — that is
  normal, not a broken link.
- The Codecov badge 404s until the first coverage upload from CI lands.
  Codecov upload is tokenless for this public repo (OIDC); if it ever
  fails, add a `CODECOV_TOKEN` secret and pass it to the action.

```markdown
[![Tests](https://github.com/meridian-dev-33/meridian-demo/actions/workflows/tests.yml/badge.svg)](https://github.com/meridian-dev-33/meridian-demo/actions/workflows/tests.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/meridian-dev-33/meridian-demo/badge)](https://scorecard.dev/viewer/?uri=github.com/meridian-dev-33/meridian-demo)
[![codecov](https://codecov.io/gh/meridian-dev-33/meridian-demo/branch/main/graph/badge.svg)](https://codecov.io/gh/meridian-dev-33/meridian-demo)
```
