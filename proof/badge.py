"""Embeddable receipt badge: shields.io endpoint JSON per receipt.

A badge is only as honest as its last verification. This generator
re-verifies each receipt against the live chain (read-only RPC, via
receipt.verify_receipt) and writes one shields endpoint JSON per
program under badges/. Fresh is green, stale/inconsistent is red,
and any verification error is grey "unknown" — an RPC failure must
never read as stale, or adopters will rip the badge out after one
false red.

Adopters embed:

  [![Meridian receipt](https://img.shields.io/endpoint?url=
  https://raw.githubusercontent.com/meridian-network-33/meridian/
  main/badges/<slug>.json)](https://github.com/meridian-network-33/meridian)

Regenerated daily by .github/workflows/badges.yml, which commits
only badges/*.json. The badge says the deployed bytes and authority
still match the receipt at last check; it says nothing about safety
and is not an audit.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import receipt as receipt_mod

# Latest checked-in receipt per program slug. Add a row when a new
# receipt lands; the slug is the badge filename adopters embed.
RECEIPTS = {
    "memo": "proof/receipts/memo-v2-2026-12-23.json",
    "spl-token": "proof/receipts/spl-token-2026-12-23.json",
    "associated-token":
        "proof/receipts/associated-token-2026-12-24.json",
    "program-metadata":
        "proof/receipts/program-metadata-2026-12-26.json",
    "spl-token-2022":
        "proof/receipts/spl-token-2022-2026-12-26.json",
    "squads-v4": "proof/receipts/squads-v4-2026-12-26.json",
}

COLORS = {
    "fresh": "brightgreen",
    "stale": "red",
    "inconsistent": "red",
}


def badge_payload(verdict):
    """Shields endpoint payload for one verdict string."""
    message = verdict if verdict in COLORS else "unknown"
    return {
        "schemaVersion": 1,
        "label": "meridian receipt",
        "message": message,
        "color": COLORS.get(verdict, "lightgrey"),
        "cacheSeconds": 3600,
    }


def generate(receipts, out_dir, rpc=None, verifier=None):
    """Verify each receipt and write badges/<slug>.json.

    verifier(receipt_dict) -> verdict string; injectable for tests.
    Default verifier is the live read-only chain check. Any error
    becomes "unknown", never "stale".
    """
    if verifier is None:
        def verifier(receipt):
            kwargs = {"url": rpc} if rpc else {}
            return receipt_mod.verify_receipt(
                receipt, **kwargs)["verdict"]
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {}
    for slug, path in sorted(receipts.items()):
        try:
            receipt = json.loads(Path(path).read_text())
            verdict = verifier(receipt)
        except Exception as exc:  # noqa: BLE001 - RPC down or bad file must read unknown, never stale
            print(f"{slug}: unknown ({exc})", file=sys.stderr)
            verdict = "unknown"
        payload = badge_payload(verdict)
        (out_dir / f"{slug}.json").write_text(
            json.dumps(payload, indent=2) + "\n")
        results[slug] = payload["message"]
        print(f"{slug}: {payload['message']}")
    return results


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Regenerate receipt badge JSON from live "
                    "verification.")
    ap.add_argument("--out-dir", default="badges")
    ap.add_argument("--rpc", default=None,
                    help="Solana JSON-RPC endpoint (read-only)")
    ap.add_argument("--receipt", action="append", default=[],
                    metavar="SLUG=PATH",
                    help="override/add a receipt (repeatable)")
    args = ap.parse_args(argv)
    receipts = dict(RECEIPTS)
    for item in args.receipt:
        slug, _, path = item.partition("=")
        if not slug or not path:
            ap.error(f"--receipt expects SLUG=PATH, got {item!r}")
        receipts[slug] = path
    generate(receipts, args.out_dir, rpc=args.rpc)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
