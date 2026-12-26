# Receipt-verify Action

Fail CI when a deployed Solana program no longer matches its
receipt. Read-only RPC; nothing is signed or sent to a cluster. An
RPC error reports `verdict=error` and fails the job; it never
reports stale.

## Use it today (in-repo packaging)

```yaml
name: receipt
on:
  schedule:
    - cron: "23 6 * * *"
  workflow_dispatch:
permissions:
  contents: read
jobs:
  verify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: meridian-network-33/meridian@main
        with:
          receipt: receipt.json
          # rpc: https://your-own-endpoint.example
          fail-on-stale: "true"
```

Inputs: `receipt` (required), `rpc`, `fail-on-stale`. Output:
`verdict` (`fresh`, `stale`, `inconsistent`, or `error`). Pin a
commit SHA instead of `@main` if you want the verifier itself
frozen; public RPC rate limits are the usual failure, so teams
should pass their own endpoint.

Pair it with the badge: the Action fails your build, the badge
shows users. See [`docs/receipt-trial.md`](receipt-trial.md) for
the free trial that produces both.

## Marketplace packaging (prepared, not published)

Marketplace requires a dedicated public repo with a single
`action.yml` at its root, a name unique across Marketplace,
branding, a README, a semver release with the Marketplace box
ticked, the Marketplace Developer Agreement accepted by the repo
owner, and 2FA on the publishing account. Exact steps when
approved:

1. Create `meridian-network-33/meridian-receipt-verify` (public).
2. Copy `action.yml` to its root; vendor `proof/` at the release
   tag (never track main in a published action) and point the
   verify step at the vendored copy.
3. README with the workflow above, categories Security and
   Continuous integration, self-test workflow verifying a
   checked-in receipt on a schedule.
4. Accept the Marketplace Developer Agreement, draft release
   `v1.0.0`, tick Marketplace, publish; move the floating `v1`
   tag on each release.
