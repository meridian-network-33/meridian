# Troubleshooting

Meridian is a receipt for a deployed Solana program. It checks the deployed ELF hash, upgrade authority, account layout and invariants against the real on chain bytes. If something looks off, these checks usually help.

## Setup fails

- The README uses Python 3.12. Check yours with `python3.12 --version`.
- Create the virtual environment and install the packages the README lists:

  ```bash
  python3.12 -m venv .venv
  .venv/bin/pip install llama-cpp-python cryptography
  ```

- There is no installed `meridian` command to reinstall. This repo is run through its scripts, so a missing `meridian` command is expected.

## Starting and stopping

- `./start.sh` starts the local providers and the router. If it says a provider is already running, it leaves that provider alone.
- `./stop.sh` stops them again.
- For the MCP tools, run `.venv/bin/python mcp/server.py`, or `.venv/bin/python mcp/bridge.py` for the local bridge.
- To verify a receipt, run `.venv/bin/python proof/receipt.py --verify receipts/<program>.json`.

## A receipt does not verify

- Check the program ID and cluster first. The same program can differ between clusters.
- Stale means the deployed bytes changed after the receipt was made, which can happen after a program upgrade.
- Unknown means Meridian could not get the evidence it needed, often because the RPC endpoint timed out or was unreachable. Retry with a reachable RPC endpoint before treating it as a mismatch. See [v0 transaction account lookups](v0-lookups.md) if you are debugging a versioned (`v0`) transaction or Address Lookup Table resolution failure.
- Look at which fields disagreed, such as the ELF hash, upgrade authority or layout, rather than relying on the headline result alone.

## Reporting a problem

Open an issue with the program ID, cluster, receipt file, exact command you ran and the error text. Please do not share private keys, seed phrases, private RPC URLs or API keys.
