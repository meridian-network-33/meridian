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
        "proof/receipts/"
        "associated-token-2026-12-26-behavior.json",
    "program-metadata":
        "proof/receipts/program-metadata-2026-12-26.json",
    "spl-token-2022":
        "proof/receipts/spl-token-2022-2026-12-26-behavior.json",
    "squads-v4": "proof/receipts/squads-v4-2026-12-26.json",
    "address-lookup-table":
        "proof/receipts/address-lookup-table-2026-12-26.json",
    "spl-governance":
        "proof/receipts/spl-governance-2026-12-26.json",
    "jupiter-v6":
        "proof/receipts/jupiter-v6-2026-12-26.json",
    "metaplex-token-metadata":
        "proof/receipts/"
        "metaplex-token-metadata-2026-12-26.json",
    "orca-whirlpool":
        "proof/receipts/orca-whirlpool-2026-12-26.json",
    "raydium-amm-v4":
        "proof/receipts/raydium-amm-v4-2026-12-26.json",
    "meteora-dlmm":
        "proof/receipts/meteora-dlmm-2026-12-26.json",
    "kamino-lend":
        "proof/receipts/kamino-lend-2026-12-26.json",
    "marinade-finance":
        "proof/receipts/marinade-finance-2026-12-26.json",
    "phoenix-v1":
        "proof/receipts/phoenix-v1-2026-12-26.json",
    "pump-fun":
        "proof/receipts/pump-fun-2026-12-27.json",
    "drift-v2":
        "proof/receipts/drift-v2-2026-12-27.json",
    "raydium-clmm":
        "proof/receipts/raydium-clmm-2026-12-27.json",
    "jito-tip-distribution":
        "proof/receipts/jito-tip-distribution-2026-12-27.json",
    "marginfi-v2":
        "proof/receipts/marginfi-v2-2026-12-27.json",
    "openbook-v2":
        "proof/receipts/openbook-v2-2026-12-27.json",
    "pump-swap":
        "proof/receipts/pump-swap-2026-12-27.json",
    "raydium-cpmm":
        "proof/receipts/raydium-cpmm-2026-12-27.json",
    "wormhole-core":
        "proof/receipts/wormhole-core-2026-12-27.json",
    "pyth-solana-receiver":
        "proof/receipts/pyth-solana-receiver-2026-12-27.json",
    "save-solend":
        "proof/receipts/save-solend-2026-12-27.json",
    "tensor-marketplace":
        "proof/receipts/tensor-marketplace-2026-12-27.json",
    "sanctum-infinity":
        "proof/receipts/sanctum-infinity-2026-12-27.json",
    "metaplex-bubblegum":
        "proof/receipts/metaplex-bubblegum-2026-12-27.json",
    "switchboard-on-demand":
        "proof/receipts/switchboard-on-demand-2026-12-27.json",
    "jupiter-perps":
        "proof/receipts/jupiter-perps-2026-12-27.json",
    "meteora-damm-v2":
        "proof/receipts/meteora-damm-v2-2026-12-27.json",
    "metaplex-core":
        "proof/receipts/metaplex-core-2026-12-27.json",
    "metaplex-core-candy-machine":
        "proof/receipts/"
        "metaplex-core-candy-machine-2026-12-27.json",
    "spl-stake-pool":
        "proof/receipts/spl-stake-pool-2026-12-28.json",
    "raydium-launchlab":
        "proof/receipts/raydium-launchlab-2026-12-28.json",
    "kamino-vaults":
        "proof/receipts/kamino-vaults-2026-12-28.json",
    "metaplex-core-candy-guard":
        "proof/receipts/"
        "metaplex-core-candy-guard-2026-12-28.json",
    "drift-vaults":
        "proof/receipts/drift-vaults-2026-12-28.json",
    "jupiter-dca":
        "proof/receipts/jupiter-dca-2026-12-28.json",
    "mango-v4":
        "proof/receipts/mango-v4-2026-12-28.json",
    "spl-name-service":
        "proof/receipts/spl-name-service-2026-12-28.json",
    "spl-account-compression":
        "proof/receipts/"
        "spl-account-compression-2026-12-28.json",
    "metaplex-auction-house":
        "proof/receipts/"
        "metaplex-auction-house-2026-12-28.json",
    "metaplex-token-auth-rules":
        "proof/receipts/"
        "metaplex-token-auth-rules-2026-12-28.json",
    "metaplex-gumdrop":
        "proof/receipts/"
        "metaplex-gumdrop-2026-12-28.json",
    "metaplex-mpl-hybrid":
        "proof/receipts/"
        "metaplex-mpl-hybrid-2026-12-28.json",
    "metaplex-auctioneer":
        "proof/receipts/"
        "metaplex-auctioneer-2026-12-28.json",
    "metaplex-hydra":
        "proof/receipts/"
        "metaplex-hydra-2026-12-28.json",
    "metaplex-inscription":
        "proof/receipts/"
        "metaplex-inscription-2026-12-28.json",
    "circle-cctp-token-messenger-minter-v2":
        "proof/receipts/"
        "circle-cctp-token-messenger-minter-v2-2026-12-29.json",
    "wormhole-token-bridge":
        "proof/receipts/"
        "wormhole-token-bridge-2026-12-29.json",
    "mpl-account-compression":
        "proof/receipts/"
        "mpl-account-compression-2026-12-29.json",
    "metaplex-candy-machine-v3":
        "proof/receipts/"
        "metaplex-candy-machine-v3-2026-12-29.json",
    "metaplex-candy-guard":
        "proof/receipts/"
        "metaplex-candy-guard-2026-12-29.json",
    "spl-single-pool":
        "proof/receipts/"
        "spl-single-pool-2026-12-29.json",
    "metaplex-genesis":
        "proof/receipts/"
        "metaplex-genesis-2026-12-29.json",
    "metaplex-token-entangler":
        "proof/receipts/"
        "metaplex-token-entangler-2026-12-29.json",
    "metaplex-fair-launch":
        "proof/receipts/"
        "metaplex-fair-launch-2026-12-29.json",
    "spl-feature-proposal":
        "proof/receipts/"
        "spl-feature-proposal-2026-12-29.json",
    "metaplex-fusion":
        "proof/receipts/"
        "metaplex-fusion-2026-12-29.json",
    "spl-record":
        "proof/receipts/"
        "spl-record-2026-12-30.json",
    "metaplex-nft-packs":
        "proof/receipts/"
        "metaplex-nft-packs-2026-12-30.json",
    "mpl-noop":
        "proof/receipts/"
        "mpl-noop-2026-12-30.json",
    "zk-elgamal-proof":
        "proof/receipts/"
        "zk-elgamal-proof-2026-12-30.json",
    "jito-vault":
        "proof/receipts/"
        "jito-vault-2026-12-30.json",
    "mpl-agent-identity":
        "proof/receipts/"
        "mpl-agent-identity-2026-12-30.json",
    "jito-restaking":
        "proof/receipts/"
        "jito-restaking-2026-12-30.json",
    "metaplex-fixed-price-sale":
        "proof/receipts/"
        "metaplex-fixed-price-sale-2026-12-30.json",
    "metaplex-candy-machine-v2":
        "proof/receipts/"
        "metaplex-candy-machine-v2-2026-12-30.json",
    "solana-attestation-service":
        "proof/receipts/"
        "solana-attestation-service-2026-12-30.json",
    "mpl-agent-tools":
        "proof/receipts/"
        "mpl-agent-tools-2026-12-30.json",
    "mpl-system-extras":
        "proof/receipts/"
        "mpl-system-extras-2026-12-31.json",
    "mpl-token-extras":
        "proof/receipts/"
        "mpl-token-extras-2026-12-31.json",
    "mpl-distro":
        "proof/receipts/"
        "mpl-distro-2026-12-31.json",
    "manifest":
        "proof/receipts/"
        "manifest-2026-12-31.json",
    "meteora-dynamic-bonding-curve":
        "proof/receipts/"
        "meteora-dynamic-bonding-curve-2026-12-31.json",
    "squads-v3":
        "proof/receipts/"
        "squads-v3-2026-12-31.json",
    "meteora-damm-v1":
        "proof/receipts/"
        "meteora-damm-v1-2026-12-31.json",
    "meteora-alpha-vault":
        "proof/receipts/"
        "meteora-alpha-vault-2026-12-31.json",
    "kamino-farms":
        "proof/receipts/"
        "kamino-farms-2026-12-31.json",
    "kamino-scope":
        "proof/receipts/"
        "kamino-scope-2026-12-31.json",
    "jupiter-limit-order-v2":
        "proof/receipts/"
        "jupiter-limit-order-v2-2026-12-31.json",
    "circle-cctp-token-messenger-minter-v1":
        "proof/receipts/"
        "circle-cctp-token-messenger-minter-v1-"
        "2026-12-31.json",
    "debridge-dln-source":
        "proof/receipts/"
        "debridge-dln-source-2026-12-31.json",
    "layerzero-endpoint-v2":
        "proof/receipts/"
        "layerzero-endpoint-v2-2026-12-31.json",
    "hyperlane-mailbox":
        "proof/receipts/"
        "hyperlane-mailbox-2026-12-31.json",
    "axelar-gateway":
        "proof/receipts/"
        "axelar-gateway-2026-12-31.json",
    "mayan-swift-v2":
        "proof/receipts/"
        "mayan-swift-v2-2026-12-31.json",
    "across-svm-spoke":
        "proof/receipts/"
        "across-svm-spoke-2026-12-31.json",
    "allbridge-core":
        "proof/receipts/"
        "allbridge-core-2026-12-31.json",
    "debridge-dln-destination":
        "proof/receipts/"
        "debridge-dln-destination-2026-12-31.json",
    "chainlink-ccip-router":
        "proof/receipts/"
        "chainlink-ccip-router-2027-01-01.json",
    "circle-cctp-message-transmitter-v2":
        "proof/receipts/"
        "circle-cctp-message-transmitter-v2-2027-01-01.json",
    "nosana-jobs":
        "proof/receipts/"
        "nosana-jobs-2027-01-01.json",
    "streamflow":
        "proof/receipts/"
        "streamflow-2027-01-01.json",
    "jupiter-lend-earn":
        "proof/receipts/"
        "jupiter-lend-earn-2027-01-01.json",
    "circle-cctp-message-transmitter-v1":
        "proof/receipts/"
        "circle-cctp-message-transmitter-v1-"
        "2027-01-01.json",
    "jupiter-lend-liquidity":
        "proof/receipts/"
        "jupiter-lend-liquidity-2027-01-01.json",
    "jupiter-vaults-borrow":
        "proof/receipts/"
        "jupiter-vaults-borrow-2027-01-01.json",
    "jupiter-oracle":
        "proof/receipts/"
        "jupiter-oracle-2027-01-01.json",
    "jupiter-flashloan":
        "proof/receipts/"
        "jupiter-flashloan-2027-01-01.json",
    "jupiter-lending-rewards-rate-model":
        "proof/receipts/"
        "jupiter-lending-rewards-rate-model-2027-01-01.json",
    "jupiter-lend-amm":
        "proof/receipts/"
        "jupiter-lend-amm-2027-01-01.json",
    "jupiter-lend-referral":
        "proof/receipts/"
        "jupiter-lend-referral-2027-01-01.json",
    "nosana-staking":
        "proof/receipts/"
        "nosana-staking-2027-01-01.json",
    "meteora-dlmm-pro":
        "proof/receipts/"
        "meteora-dlmm-pro-2027-01-01.json",
    "flash-trade":
        "proof/receipts/"
        "flash-trade-2027-01-01.json",
    "adrena":
        "proof/receipts/"
        "adrena-2027-01-01.json",
    "exponent-core":
        "proof/receipts/"
        "exponent-core-2027-01-02.json",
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
