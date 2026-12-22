"""Proof seat queue 22-27: account harness, bytecode tie, quantum
inventory, settlement mirror + program source, checker quorum,
bounty money path. No network: chain parsing runs on fixtures
shaped like the live accounts read Dec 21, 2026."""
import hashlib
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "proof"))
sys.path.insert(0, str(ROOT))

import bounty as bounty_mod  # noqa: E402
import chain  # noqa: E402
import harness  # noqa: E402
import quorum as quorum_mod  # noqa: E402
import settlement  # noqa: E402

from router.voucher import SessionKey  # noqa: E402


def fetched(elf=b"\x7fELF" + b"\0" * 100, authority=None,
            loader="immutable"):
    return {"program_id": "Prog111", "found": True, "slot": 1,
            "loader": loader, "upgrade_authority": authority,
            "bytecode_len": len(elf),
            "bytecode_sha256": hashlib.sha256(elf).hexdigest()}


class Harness(unittest.TestCase):
    def test_sequences_agree_with_model(self):
        self.assertTrue(harness.run_sequences(rounds=600)["agree"])

    def test_attacks_all_refused_state_unchanged(self):
        for a in harness.attack_cases():
            self.assertTrue(a["refused"], a)
            self.assertTrue(a.get("state_unchanged", True), a)

    def test_report_names_validator_absence_or_presence(self):
        r = harness.harness_report(rounds=50)
        self.assertIn("validator", r["validator_note"])
        self.assertTrue(r["not_an_audit"])


class ChainTie(unittest.TestCase):
    def test_b58_roundtrip(self):
        raw = bytes(range(32))
        self.assertEqual(chain.b58decode(chain.b58encode(raw)), raw)

    def test_parse_upgradeable_program_account(self):
        pd = bytes([7] * 32)
        data = struct.pack("<I", 2) + pd
        out = chain.parse_program_account(chain.UPGRADEABLE_LOADER, data)
        self.assertEqual(out["programdata"], chain.b58encode(pd))

    def test_parse_programdata_with_authority(self):
        auth = bytes([9] * 32)
        elf = b"\x7fELFpayload"
        data = struct.pack("<I", 3) + struct.pack("<Q", 42) \
            + b"\x01" + auth + elf
        out = chain.parse_programdata(data)
        self.assertEqual(out["deployed_slot"], 42)
        self.assertEqual(out["upgrade_authority"], chain.b58encode(auth))
        self.assertEqual(out["elf"], elf)

    def test_tie_match_mismatch_pinned(self):
        f = fetched()
        self.assertEqual(
            chain.tie("P", f["bytecode_sha256"], fetched=f)["verdict"],
            "match")
        bad = chain.tie("P", "0" * 64, fetched=f)
        self.assertEqual(bad["verdict"], "MISMATCH")
        self.assertIn("does not cover", bad["note"])
        self.assertEqual(chain.tie("P", fetched=f)["verdict"], "pinned")

    def test_quantum_inventory_immutable_and_upgradeable(self):
        inv = chain.quantum_inventory("P", fetched=fetched())
        self.assertTrue(inv["immutable"])
        self.assertEqual(inv["keys"], [])
        inv2 = chain.quantum_inventory(
            "P", fetched=fetched(authority="Auth111",
                                 loader="upgradeable"))
        self.assertFalse(inv2["immutable"])
        self.assertEqual(inv2["keys"][0]["scheme_today"],
                         "Ed25519 (classical)")
        self.assertIn("none registered",
                      inv2["keys"][0]["post_quantum_backup"])
        self.assertIn("target", inv2["target_note"])


class Settlement(unittest.TestCase):
    def test_spec_properties_hold(self):
        out = settlement.spec_properties(rounds=400)
        self.assertTrue(out["properties_hold"])

    def test_replay_and_refund(self):
        ch = settlement.Channel("payer", "provider", 1000)
        self.assertEqual(ch.settle(400, nonce=1), 400)
        self.assertEqual(ch.settle(400, nonce=1), 0)  # replay
        self.assertEqual(ch.close(), 600)
        with self.assertRaises(settlement.SettlementRefused):
            ch.settle(500, nonce=2)

    def test_program_source_matches_spec_and_is_honest(self):
        src = (ROOT / "proof" / "settlement-program" / "src"
               / "lib.rs").read_text()
        for name in ("open_channel", "settle", "close_channel"):
            self.assertIn(name, src)
        self.assertIn("not deployed", src)
        self.assertIn("Settlement.lean", src)


def signed_receipt(name, verdict="accepted", escapes=0):
    key = SessionKey()
    r = {"checker": name, "statement_sha256": "ab" * 32,
         "verdict": verdict, "escapes": [{}] * escapes,
         "public_key_hex": key.public_hex()}
    r["signature_hex"] = key.sign(quorum_mod._message(r)).hex()
    return r


class QuorumAndBounty(unittest.TestCase):
    def test_quorum_majority_and_dissent_named(self):
        receipts = [signed_receipt("a"), signed_receipt("b"),
                    signed_receipt("c", verdict="refused")]
        out = quorum_mod.tally(receipts)
        self.assertEqual(out["verdict"], "accepted")
        self.assertEqual(out["agreeing_checkers"], 2)
        self.assertEqual(out["dissent"][0]["checker"], "c")

    def test_forged_receipt_excluded(self):
        good = signed_receipt("a")
        forged = signed_receipt("mallory")
        forged["verdict"] = "accepted"
        forged["signature_hex"] = "00" * 64
        out = quorum_mod.tally([good, forged], needed=2)
        self.assertEqual(out["verdict"], "no-quorum")
        self.assertEqual(out["forged_or_unsigned"], ["mallory"])

    def test_bounty_release_and_expire(self):
        bundle = quorum_mod.tally(
            [signed_receipt("a"), signed_receipt("b")])
        b = bounty_mod.FundedBounty(bundle["statement_sha256"], 250000)
        self.assertEqual(b.claim("solver", bundle), 250000)
        self.assertTrue(b.audit()["tab"]["ok"])
        self.assertFalse(b.audit()["real_money_moved"])
        b2 = bounty_mod.FundedBounty(bundle["statement_sha256"], 1000)
        self.assertEqual(b2.expire(), 1000)
        with self.assertRaises(bounty_mod.BountyRefused):
            b2.claim("late", bundle)

    def test_bounty_refuses_wrong_statement(self):
        bundle = quorum_mod.tally(
            [signed_receipt("a"), signed_receipt("b")])
        b = bounty_mod.FundedBounty("cd" * 32, 1000)
        with self.assertRaises(bounty_mod.BountyRefused):
            b.claim("solver", bundle)
        self.assertEqual(b.state, "open")


if __name__ == "__main__":
    unittest.main()
