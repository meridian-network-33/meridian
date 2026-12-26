# Free receipt trial

Want a receipt for your deployed Solana program? Open a
[receipt trial request](https://github.com/meridian-network-33/meridian/issues/new?template=receipt_trial.yml)
with the program ID and cluster. That is the whole ask.

## What you get

- A receipt JSON binding program ID, deployed ELF hash, upgrade
  authority (classified: none, on-curve keypair, or off-curve PDA),
  canonical IDL/security metadata pins, and any verified-build
  record under the authority, with its recorded deploy slot compared
  to the current deployment.
- A Markdown summary stating what was checked, what was exercised,
  and what remains unchecked. Limits are labelled; a receipt is not
  an audit and says nothing about safety.
- A badge snippet for your README that turns red when the deployed
  program changes:

  ```markdown
  [![Meridian receipt](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/meridian-network-33/meridian/main/badges/<slug>.json)](https://github.com/meridian-network-33/meridian)
  ```

- Optionally, a CI workflow using the receipt-verify Action in this
  repo so an upgrade that outruns the receipt fails your build
  instead of shipping quietly. See [`docs/action.md`](action.md).

Delivery is a pull request on your repo (receipt, summary, badge
snippet, workflow) or an issue here, your choice. Nothing is opened
on your repo without permission.

## What we need from you

- Program ID and cluster (mainnet-beta or devnet).
- Repo link, and IDL link if one exists.
- Who holds the upgrade authority, if you know.
- Invariants that matter to you, if any. Behavior legs are added
  case by case; the default receipt binds bytes and authority.
- Permission to publish the receipt and badge. Public programs only;
  everything read is already on chain.

## How it works

Read-only JSON-RPC. Nothing is signed, nothing is sent to a cluster,
no keys are involved. The receipt is unsigned; anyone can re-verify
it against the chain with `python3 proof/receipt.py --verify
<receipt.json>` instead of trusting the file. When you upgrade the
program, the badge goes stale until a reviewed reissue lands, like a
lockfile diff for deployed bytes.
