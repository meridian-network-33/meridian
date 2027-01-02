"""Receipt badge generator. No network: verifier is injected."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "proof"))

import badge  # noqa: E402


class BadgePayloadTest(unittest.TestCase):
    def test_fresh_green(self):
        p = badge.badge_payload("fresh")
        self.assertEqual(p["message"], "fresh")
        self.assertEqual(p["color"], "brightgreen")
        self.assertEqual(p["schemaVersion"], 1)
        self.assertEqual(p["label"], "meridian receipt")

    def test_stale_red(self):
        p = badge.badge_payload("stale")
        self.assertEqual(p["message"], "stale")
        self.assertEqual(p["color"], "red")

    def test_inconsistent_red(self):
        self.assertEqual(
            badge.badge_payload("inconsistent")["color"], "red")

    def test_error_is_unknown_grey_never_stale(self):
        for verdict in ("error", "", None, "whatever"):
            p = badge.badge_payload(verdict)
            self.assertEqual(p["message"], "unknown")
            self.assertEqual(p["color"], "lightgrey")


class GenerateTest(unittest.TestCase):
    def test_generate_writes_one_json_per_slug(self):
        with tempfile.TemporaryDirectory() as tmp:
            receipt = Path(tmp) / "r.json"
            receipt.write_text(json.dumps({"program_id": "X"}))
            out = Path(tmp) / "badges"
            results = badge.generate(
                {"alpha": str(receipt), "beta": str(receipt)},
                out,
                verifier=lambda r: "fresh")
            self.assertEqual(results,
                             {"alpha": "fresh", "beta": "fresh"})
            payload = json.loads(
                (out / "alpha.json").read_text())
            self.assertEqual(payload["color"], "brightgreen")

    def test_verifier_error_becomes_unknown(self):
        def boom(receipt):
            raise RuntimeError("rpc down")
        with tempfile.TemporaryDirectory() as tmp:
            receipt = Path(tmp) / "r.json"
            receipt.write_text("{}")
            out = Path(tmp) / "badges"
            results = badge.generate(
                {"alpha": str(receipt)}, out, verifier=boom)
            self.assertEqual(results["alpha"], "unknown")
            payload = json.loads(
                (out / "alpha.json").read_text())
            self.assertEqual(payload["message"], "unknown")

    def test_checked_in_receipts_exist(self):
        self.assertEqual(len(badge.RECEIPTS), 110)
        self.assertIn("tensor-marketplace", badge.RECEIPTS)
        self.assertIn("sanctum-infinity", badge.RECEIPTS)
        self.assertIn("metaplex-bubblegum", badge.RECEIPTS)
        self.assertIn("switchboard-on-demand", badge.RECEIPTS)
        self.assertIn("jupiter-perps", badge.RECEIPTS)
        self.assertIn("meteora-damm-v2", badge.RECEIPTS)
        self.assertIn("metaplex-core", badge.RECEIPTS)
        self.assertIn("metaplex-core-candy-machine",
                      badge.RECEIPTS)
        self.assertIn("spl-stake-pool", badge.RECEIPTS)
        self.assertIn("raydium-launchlab", badge.RECEIPTS)
        self.assertIn("kamino-vaults", badge.RECEIPTS)
        self.assertIn("metaplex-core-candy-guard",
                      badge.RECEIPTS)
        self.assertIn("drift-vaults", badge.RECEIPTS)
        self.assertIn("jupiter-dca", badge.RECEIPTS)
        self.assertIn("mango-v4", badge.RECEIPTS)
        self.assertIn("spl-name-service", badge.RECEIPTS)
        self.assertIn("spl-account-compression",
                      badge.RECEIPTS)
        self.assertIn("metaplex-auction-house",
                      badge.RECEIPTS)
        self.assertIn("metaplex-token-auth-rules",
                      badge.RECEIPTS)
        self.assertIn("metaplex-gumdrop",
                      badge.RECEIPTS)
        self.assertIn("metaplex-mpl-hybrid",
                      badge.RECEIPTS)
        self.assertIn("metaplex-auctioneer",
                      badge.RECEIPTS)
        self.assertIn("metaplex-hydra",
                      badge.RECEIPTS)
        self.assertIn("metaplex-inscription",
                      badge.RECEIPTS)
        self.assertIn(
            "circle-cctp-token-messenger-minter-v2",
            badge.RECEIPTS)
        self.assertIn("wormhole-token-bridge",
                      badge.RECEIPTS)
        self.assertIn("mpl-account-compression",
                      badge.RECEIPTS)
        self.assertIn("metaplex-candy-machine-v3",
                      badge.RECEIPTS)
        self.assertIn("metaplex-candy-guard",
                      badge.RECEIPTS)
        self.assertIn("spl-single-pool",
                      badge.RECEIPTS)
        self.assertIn("metaplex-genesis",
                      badge.RECEIPTS)
        self.assertIn("metaplex-token-entangler",
                      badge.RECEIPTS)
        self.assertIn("metaplex-fair-launch",
                      badge.RECEIPTS)
        self.assertIn("spl-feature-proposal",
                      badge.RECEIPTS)
        self.assertIn("metaplex-fusion",
                      badge.RECEIPTS)
        self.assertIn("spl-record",
                      badge.RECEIPTS)
        self.assertIn("metaplex-nft-packs",
                      badge.RECEIPTS)
        self.assertIn("mpl-noop",
                      badge.RECEIPTS)
        self.assertIn("zk-elgamal-proof",
                      badge.RECEIPTS)
        self.assertIn("jito-vault",
                      badge.RECEIPTS)
        self.assertIn("mpl-agent-identity",
                      badge.RECEIPTS)
        self.assertIn("jito-restaking",
                      badge.RECEIPTS)
        self.assertIn("metaplex-fixed-price-sale",
                      badge.RECEIPTS)
        self.assertIn("metaplex-candy-machine-v2",
                      badge.RECEIPTS)
        self.assertIn("solana-attestation-service",
                      badge.RECEIPTS)
        self.assertIn("mpl-agent-tools",
                      badge.RECEIPTS)
        self.assertIn("mpl-system-extras",
                      badge.RECEIPTS)
        self.assertIn("mpl-token-extras",
                      badge.RECEIPTS)
        self.assertIn("mpl-distro",
                      badge.RECEIPTS)
        self.assertIn("manifest",
                      badge.RECEIPTS)
        self.assertIn("meteora-dynamic-bonding-curve",
                      badge.RECEIPTS)
        self.assertIn("squads-v3",
                      badge.RECEIPTS)
        self.assertIn("meteora-damm-v1",
                      badge.RECEIPTS)
        self.assertIn("meteora-alpha-vault",
                      badge.RECEIPTS)
        self.assertIn("kamino-farms",
                      badge.RECEIPTS)
        self.assertIn("kamino-scope",
                      badge.RECEIPTS)
        self.assertIn("jupiter-limit-order-v2",
                      badge.RECEIPTS)
        self.assertIn(
            "circle-cctp-token-messenger-minter-v1",
            badge.RECEIPTS)
        self.assertIn("debridge-dln-source",
                      badge.RECEIPTS)
        self.assertIn("layerzero-endpoint-v2",
                      badge.RECEIPTS)
        self.assertIn("hyperlane-mailbox",
                      badge.RECEIPTS)
        self.assertIn("axelar-gateway",
                      badge.RECEIPTS)
        self.assertIn("mayan-swift-v2",
                      badge.RECEIPTS)
        self.assertIn("across-svm-spoke",
                      badge.RECEIPTS)
        self.assertIn("allbridge-core",
                      badge.RECEIPTS)
        self.assertIn("debridge-dln-destination",
                      badge.RECEIPTS)
        self.assertIn("chainlink-ccip-router",
                      badge.RECEIPTS)
        self.assertIn(
            "circle-cctp-message-transmitter-v2",
            badge.RECEIPTS)
        self.assertIn("nosana-jobs", badge.RECEIPTS)
        self.assertIn("streamflow", badge.RECEIPTS)
        self.assertIn("jupiter-lend-earn",
                      badge.RECEIPTS)
        self.assertIn(
            "circle-cctp-message-transmitter-v1",
            badge.RECEIPTS)
        self.assertIn("jupiter-lend-liquidity",
                      badge.RECEIPTS)
        self.assertIn("jupiter-vaults-borrow",
                      badge.RECEIPTS)
        self.assertIn("jupiter-oracle",
                      badge.RECEIPTS)
        self.assertIn("jupiter-flashloan",
                      badge.RECEIPTS)
        self.assertIn(
            "jupiter-lending-rewards-rate-model",
            badge.RECEIPTS)
        self.assertIn("jupiter-lend-amm",
                      badge.RECEIPTS)
        self.assertIn("jupiter-lend-referral",
                      badge.RECEIPTS)
        self.assertIn("nosana-staking",
                      badge.RECEIPTS)
        self.assertIn("meteora-dlmm-pro",
                      badge.RECEIPTS)
        self.assertIn("flash-trade",
                      badge.RECEIPTS)
        self.assertIn("adrena",
                      badge.RECEIPTS)
        self.assertIn("exponent-core",
                      badge.RECEIPTS)
        for slug, path in badge.RECEIPTS.items():
            self.assertTrue((ROOT / path).exists(), slug)

    def test_meteora_damm_v1_badge_registered(self):
        # Receipt #80 slug points at the checked-in
        # receipt, and the checked-in badge payload
        # is the fresh/green shields endpoint shape
        # generated from live verification at issue.
        self.assertEqual(
            badge.RECEIPTS["meteora-damm-v1"],
            "proof/receipts/"
            "meteora-damm-v1-2026-12-31.json")
        payload = json.loads(
            (ROOT / "badges"
             / "meteora-damm-v1.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_meteora_alpha_vault_badge_registered(self):
        # Receipt #81 slug points at the checked-in
        # receipt, and the checked-in badge payload
        # is the fresh/green shields endpoint shape
        # generated from live verification at issue.
        self.assertEqual(
            badge.RECEIPTS["meteora-alpha-vault"],
            "proof/receipts/"
            "meteora-alpha-vault-2026-12-31.json")
        payload = json.loads(
            (ROOT / "badges"
             / "meteora-alpha-vault.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")


    def test_kamino_farms_badge_registered(self):
        # Receipt #82 slug points at the checked-in
        # receipt, and the checked-in badge payload
        # is the fresh/green shields endpoint shape
        # generated from live verification at issue.
        self.assertEqual(
            badge.RECEIPTS["kamino-farms"],
            "proof/receipts/"
            "kamino-farms-2026-12-31.json")
        payload = json.loads(
            (ROOT / "badges"
             / "kamino-farms.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")


    def test_kamino_scope_badge_registered(self):
        # Receipt #83 slug points at the checked-in
        # receipt, and the checked-in badge payload
        # is the fresh/green shields endpoint shape
        # generated from live verification at issue.
        self.assertEqual(
            badge.RECEIPTS["kamino-scope"],
            "proof/receipts/"
            "kamino-scope-2026-12-31.json")
        payload = json.loads(
            (ROOT / "badges"
             / "kamino-scope.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")


    def test_jupiter_limit_order_v2_badge_registered(self):
        # Receipt #84 slug points at the checked-in
        # receipt, and the checked-in badge payload
        # is the fresh/green shields endpoint shape
        # generated from live verification at issue.
        self.assertEqual(
            badge.RECEIPTS["jupiter-limit-order-v2"],
            "proof/receipts/"
            "jupiter-limit-order-v2-2026-12-31.json")
        payload = json.loads(
            (ROOT / "badges"
             / "jupiter-limit-order-v2.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")


    def test_circle_cctp_v1_badge_registered(self):
        # Receipt #85 slug points at the checked-in
        # receipt, and the checked-in badge payload
        # is the fresh/green shields endpoint shape
        # generated from live verification at issue.
        self.assertEqual(
            badge.RECEIPTS[
                "circle-cctp-token-messenger-"
                "minter-v1"],
            "proof/receipts/"
            "circle-cctp-token-messenger-minter-v1-"
            "2026-12-31.json")
        payload = json.loads(
            (ROOT / "badges"
             / "circle-cctp-token-messenger-"
               "minter-v1.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_debridge_dln_source_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["debridge-dln-source"],
            "proof/receipts/"
            "debridge-dln-source-2026-12-31.json")
        payload = json.loads(
            (ROOT / "badges"
             / "debridge-dln-source.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_layerzero_endpoint_v2_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["layerzero-endpoint-v2"],
            "proof/receipts/"
            "layerzero-endpoint-v2-2026-12-31.json")
        payload = json.loads(
            (ROOT / "badges"
             / "layerzero-endpoint-v2.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")


    def test_hyperlane_mailbox_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["hyperlane-mailbox"],
            "proof/receipts/"
            "hyperlane-mailbox-2026-12-31.json")
        payload = json.loads(
            (ROOT / "badges"
             / "hyperlane-mailbox.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")


    def test_axelar_gateway_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["axelar-gateway"],
            "proof/receipts/"
            "axelar-gateway-2026-12-31.json")
        payload = json.loads(
            (ROOT / "badges"
             / "axelar-gateway.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")


    def test_mayan_swift_v2_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["mayan-swift-v2"],
            "proof/receipts/"
            "mayan-swift-v2-2026-12-31.json")
        payload = json.loads(
            (ROOT / "badges"
             / "mayan-swift-v2.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")


    def test_across_svm_spoke_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["across-svm-spoke"],
            "proof/receipts/"
            "across-svm-spoke-2026-12-31.json")
        payload = json.loads(
            (ROOT / "badges"
             / "across-svm-spoke.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")


    def test_jupiter_lend_earn_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["jupiter-lend-earn"],
            "proof/receipts/"
            "jupiter-lend-earn-2027-01-01.json")
        payload = json.loads(
            (ROOT / "badges"
             / "jupiter-lend-earn.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_jupiter_lend_liquidity_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["jupiter-lend-liquidity"],
            "proof/receipts/"
            "jupiter-lend-liquidity-2027-01-01.json")
        payload = json.loads(
            (ROOT / "badges"
             / "jupiter-lend-liquidity.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_meteora_dlmm_pro_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["meteora-dlmm-pro"],
            "proof/receipts/"
            "meteora-dlmm-pro-2027-01-01.json")
        payload = json.loads(
            (ROOT / "badges"
             / "meteora-dlmm-pro.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_exponent_core_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["exponent-core"],
            "proof/receipts/"
            "exponent-core-2027-01-02.json")
        payload = json.loads(
            (ROOT / "badges"
             / "exponent-core.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_adrena_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["adrena"],
            "proof/receipts/"
            "adrena-2027-01-01.json")
        payload = json.loads(
            (ROOT / "badges"
             / "adrena.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_flash_trade_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["flash-trade"],
            "proof/receipts/"
            "flash-trade-2027-01-01.json")
        payload = json.loads(
            (ROOT / "badges"
             / "flash-trade.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_nosana_staking_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["nosana-staking"],
            "proof/receipts/"
            "nosana-staking-2027-01-01.json")
        payload = json.loads(
            (ROOT / "badges"
             / "nosana-staking.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_jupiter_lend_referral_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["jupiter-lend-referral"],
            "proof/receipts/"
            "jupiter-lend-referral-2027-01-01.json")
        payload = json.loads(
            (ROOT / "badges"
             / "jupiter-lend-referral.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_jupiter_lend_amm_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["jupiter-lend-amm"],
            "proof/receipts/"
            "jupiter-lend-amm-2027-01-01.json")
        payload = json.loads(
            (ROOT / "badges"
             / "jupiter-lend-amm.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_jupiter_lending_rewards_rate_model_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS[
                "jupiter-lending-rewards-rate-model"],
            "proof/receipts/"
            "jupiter-lending-rewards-"
            "rate-model-2027-01-01.json")
        payload = json.loads(
            (ROOT / "badges"
             / "jupiter-lending-rewards-"
               "rate-model.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_jupiter_flashloan_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["jupiter-flashloan"],
            "proof/receipts/"
            "jupiter-flashloan-2027-01-01.json")
        payload = json.loads(
            (ROOT / "badges"
             / "jupiter-flashloan.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_jupiter_oracle_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["jupiter-oracle"],
            "proof/receipts/"
            "jupiter-oracle-2027-01-01.json")
        payload = json.loads(
            (ROOT / "badges"
             / "jupiter-oracle.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_jupiter_vaults_borrow_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["jupiter-vaults-borrow"],
            "proof/receipts/"
            "jupiter-vaults-borrow-2027-01-01.json")
        payload = json.loads(
            (ROOT / "badges"
             / "jupiter-vaults-borrow.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_circle_cctp_message_transmitter_v1_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS[
                "circle-cctp-message-transmitter-v1"],
            "proof/receipts/"
            "circle-cctp-message-transmitter-v1-"
            "2027-01-01.json")
        payload = json.loads(
            (ROOT / "badges"
             / "circle-cctp-message-transmitter-v1.json"
             ).read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_streamflow_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["streamflow"],
            "proof/receipts/"
            "streamflow-2027-01-01.json")
        payload = json.loads(
            (ROOT / "badges"
             / "streamflow.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_nosana_jobs_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["nosana-jobs"],
            "proof/receipts/"
            "nosana-jobs-2027-01-01.json")
        payload = json.loads(
            (ROOT / "badges"
             / "nosana-jobs.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_circle_cctp_message_transmitter_v2_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS[
                "circle-cctp-message-transmitter-v2"],
            "proof/receipts/"
            "circle-cctp-message-transmitter-v2-2027-01-01.json")
        payload = json.loads(
            (ROOT / "badges"
             / "circle-cctp-message-transmitter-v2.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_chainlink_ccip_router_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["chainlink-ccip-router"],
            "proof/receipts/"
            "chainlink-ccip-router-2027-01-01.json")
        payload = json.loads(
            (ROOT / "badges"
             / "chainlink-ccip-router.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_debridge_dln_destination_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["debridge-dln-destination"],
            "proof/receipts/"
            "debridge-dln-destination-2026-12-31.json")
        payload = json.loads(
            (ROOT / "badges"
             / "debridge-dln-destination.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")

    def test_allbridge_core_badge_registered(self):
        self.assertEqual(
            badge.RECEIPTS["allbridge-core"],
            "proof/receipts/"
            "allbridge-core-2026-12-31.json")
        payload = json.loads(
            (ROOT / "badges"
             / "allbridge-core.json").read_text())
        self.assertEqual(payload["schemaVersion"], 1)
        self.assertEqual(payload["label"],
                         "meridian receipt")
        self.assertEqual(payload["message"], "fresh")
        self.assertEqual(payload["color"],
                         "brightgreen")


if __name__ == "__main__":
    unittest.main()
