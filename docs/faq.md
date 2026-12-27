# Frequently asked questions

## What is a Meridian receipt?

A receipt binds a deployed Solana program to the facts that were checked about it: the program ID, the deployed ELF hash, the upgrade authority, the account layout and the invariants checked against the real bytes. If the program is upgraded, the receipt goes stale. Status labels are meant literally.

## Is a receipt an audit?

No. Each checked in receipt states what was checked, what was exercised and what remains unchecked. Read those sections before relying on a receipt, and treat anything listed as unchecked as unknown rather than safe.

## How do I verify a receipt?

Clone the repository and verify a checked in receipt against the live chain:

```bash
python3 proof/receipt.py --verify proof/receipts/squads-v4-2026-12-26.json
```

This re-reads the program over public RPC and reports `fresh` only if the deployed bytes, upgrade authority, metadata pins and authority leg still match.

## How do I issue a receipt for my own program?

Issuing a receipt is read only over RPC. Nothing is signed or sent:

```bash
python3 proof/receipt.py <program-id> --out receipt.json --summary receipt.md
```

Replace `<program-id>` with the deployed program you want to check. The README links to the free receipt trial page if you want a checked in receipt and badge for your program.

## What do fresh, stale and unknown mean?

Fresh means the deployed program still matches the receipt. Stale means something the receipt binds has changed, for example after an upgrade. Unknown means verification could not be completed, for example because of an RPC error, so the receipt should not be treated as either fresh or stale until it is verified again.

## How do I run the tests?

Create a virtual environment, install the requirements and run the unit tests:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests
```

## Where do I report a problem?

Open an issue with the program ID, the receipt file, the exact command, the output you got and the output you expected. For security problems, follow [SECURITY.md](../SECURITY.md). To contribute a receipt or a fix, read [CONTRIBUTING.md](../CONTRIBUTING.md).
