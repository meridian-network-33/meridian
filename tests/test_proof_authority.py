"""Authority classification + verified-build leg tests.

No network: classification and the verified-build pin take
fetched account fixtures shaped like chain._account output.
Curve and PDA vectors are the live values read 2026-12-26.
"""
import base64
import hashlib
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent
                       / "proof"))

import authority
import chain
import receipt
import sbpf

TOKEN_2022 = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
TOKEN_2022_AUTHORITY = \
    "AeLmXCbPaQHGWRLr2saFsEVfmMNuKnxRAbWCT9P5twgz"
TOKEN_2022_RECORD = "6q6H47cif1dfAr7cHDn8pPZyrdVwPKtTJ28FjfnNbUb6"
# SPL Name Service authority, on-curve when probed 2026-12-26.
ON_CURVE = "NAMESwRMGCgyHhZoMZHXz1jNt4VhGUQ69FBiEKPZTSr"


def account(data=b"", owner="11111111111111111111111111111111",
            lamports=1):
    return {"owner": owner, "lamports": lamports,
            "space": len(data), "executable": False,
            "data": [base64.b64encode(data).decode(), "base64"]}


def record_bytes(program_id=TOKEN_2022,
                 signer=TOKEN_2022_AUTHORITY,
                 deploy_slot=427147035, bump=253):
    def string(text):
        raw = text.encode()
        return struct.pack("<I", len(raw)) + raw
    return (bytes.fromhex("ce65c2888771730c")
            + chain.b58decode(program_id)
            + chain.b58decode(signer)
            + string("0.5.2")
            + string("https://github.com/solana-program/"
                     "token-2022")
            + string("8867f751c0f69367ba03af4f85510b5611989491")
            + struct.pack("<I", 2)
            + string("--library-name") + string("spl_token_2022")
            + struct.pack("<Q", deploy_slot)
            + bytes([bump]))


class CurveTest(unittest.TestCase):
    def test_known_vectors(self):
        self.assertFalse(chain.is_on_curve(
            chain.b58decode(TOKEN_2022_AUTHORITY)))
        self.assertTrue(chain.is_on_curve(
            chain.b58decode(ON_CURVE)))
        self.assertTrue(chain.is_on_curve(bytes(32)))

    def test_classification_labels(self):
        none = authority.classify_authority(None)
        self.assertEqual(none["classification"], "none")
        pda = authority.classify_authority(
            TOKEN_2022_AUTHORITY,
            fetched=(account(), 10))
        self.assertEqual(pda["classification"], "off-curve PDA")
        self.assertIn("only a CPI", pda["note"])
        key = authority.classify_authority(
            ON_CURVE, fetched=(account(), 10))
        self.assertEqual(key["classification"],
                         "on-curve keypair")


class VerifiedBuildTest(unittest.TestCase):
    def test_pda_vector(self):
        address, bump = chain.find_program_address(
            [authority.VERIFY_SEED,
             chain.b58decode(TOKEN_2022_AUTHORITY),
             chain.b58decode(TOKEN_2022)],
            authority.VERIFY_PROGRAM)
        self.assertEqual(address, TOKEN_2022_RECORD)
        self.assertEqual(bump, 253)

    def test_parse_round_trip(self):
        parsed = authority.parse_build_params(record_bytes())
        self.assertTrue(parsed["valid"])
        self.assertEqual(parsed["address"], TOKEN_2022)
        self.assertEqual(parsed["signer"],
                         TOKEN_2022_AUTHORITY)
        self.assertEqual(parsed["args"],
                         ["--library-name", "spl_token_2022"])
        self.assertEqual(parsed["recorded_deploy_slot"],
                         427147035)
        self.assertEqual(parsed["trailing_bytes"], 0)

    def test_parse_failures_named_not_crash(self):
        for data in (b"", b"\0" * 80,
                     record_bytes()[:90],
                     record_bytes()[:72]
                     + struct.pack("<I", 99999)):
            parsed = authority.parse_build_params(data)
            self.assertFalse(parsed["valid"])
            self.assertIn("reason", parsed)

    def test_lag_relation(self):
        leg = authority.verified_build_leg(
            TOKEN_2022, TOKEN_2022_AUTHORITY, 460497271,
            fetched=(account(record_bytes(),
                             owner=authority.VERIFY_PROGRAM),
                     486180477))
        self.assertEqual(leg["status"], "present")
        self.assertEqual(leg["deploy_slot_relation"],
                         "recorded-before-deployment")
        self.assertIn("does not cover these bytes", leg["note"])
        self.assertEqual(
            leg["data_sha256"],
            hashlib.sha256(record_bytes()).hexdigest())

    def test_absent_and_not_derivable(self):
        absent = authority.verified_build_leg(
            TOKEN_2022, TOKEN_2022_AUTHORITY, 460497271,
            fetched=(None, 1))
        self.assertEqual(absent["status"], "absent")
        self.assertEqual(absent["address"], TOKEN_2022_RECORD)
        none = authority.verified_build_leg(
            TOKEN_2022, None, 460497271)
        self.assertEqual(none["status"], "not-derivable")
        self.assertIn("absence is not claimed", none["reason"])

    def test_leg_changes(self):
        pinned = {
            "classification": {
                "classification": "off-curve PDA",
                "on_curve": False,
                "account_owner": "11111111111111111111111111111111",
                "account_space": 0},
            "verified_build": {"status": "absent"}}
        current = {
            "classification": dict(pinned["classification"]),
            "verified_build": {
                "status": "present", "data_sha256": "ab" * 32,
                "record": {"recorded_deploy_slot": 5}}}
        self.assertEqual(
            authority.leg_changes(pinned, current),
            ["verified-build-changed",
             "verified-build-deploy-slot-moved"])
        # Lamport movement alone never stales.
        moved = {"classification": dict(
            pinned["classification"], account_lamports=99),
            "verified_build": {"status": "absent"}}
        self.assertEqual(authority.leg_changes(pinned, moved),
                         [])


class ReceiptIntegration(unittest.TestCase):
    def _receipt(self):
        elf = sbpf.make_elf(sbpf.encode(0x95))
        info = {"program_id": TOKEN_2022, "found": True,
                "slot": 100, "owner": chain.UPGRADEABLE_LOADER,
                "executable": True, "loader": "upgradeable",
                "programdata": "Pd111",
                "upgrade_authority": TOKEN_2022_AUTHORITY,
                "deployed_slot": 460497271,
                "bytecode_len": len(elf),
                "bytecode_sha256":
                    hashlib.sha256(elf).hexdigest(),
                "is_elf": True}
        leg = {
            "program_id": TOKEN_2022,
            "classification": authority.classify_authority(
                TOKEN_2022_AUTHORITY, fetched=(account(), 100)),
            "verified_build": authority.verified_build_leg(
                TOKEN_2022, TOKEN_2022_AUTHORITY, 460497271,
                fetched=(account(
                    record_bytes(),
                    owner=authority.VERIFY_PROGRAM), 100)),
            "unchecked": ["fixture unchecked"]}
        return receipt.assemble_receipt(
            info, elf, dict(info, slot=101),
            "2026-12-26T00:00:00Z", label="Fixture",
            authority_leg=leg), info

    def test_leg_in_statement_exercised_audit_summary(self):
        r, _info = self._receipt()
        self.assertIn("off-curve PDA",
                      r["attestation"]["statement"])
        self.assertIn("recorded-before-deployment",
                      r["attestation"]["statement"])
        self.assertTrue(any("does not cover these bytes" in e
                            for e in r["exercised"]))
        self.assertEqual(receipt.audit_receipt(r)["status"],
                         "consistent")
        summary = receipt.render_summary(r)
        self.assertIn("## Authority leg", summary)
        self.assertIn("no rebuild", summary)

    def test_tampered_record_is_inconsistent(self):
        r, _info = self._receipt()
        r["authority"]["verified_build"]["record"][
            "git_url"] = "https://example.invalid/x"
        # git_url is not itself hashed in the file; the data
        # hash pin is what verify re-reads. Tampering the
        # signer breaks audit cross-checks.
        r["authority"]["verified_build"]["record"][
            "signer"] = ON_CURVE
        audit = receipt.audit_receipt(r)
        self.assertEqual(audit["status"], "inconsistent")
        self.assertTrue(any("record.signer" in p
                            for p in audit["problems"]))

    def test_verified_build_appearing_stales(self):
        r, info = self._receipt()
        current = {
            "program_id": TOKEN_2022,
            "classification": r["authority"]["classification"],
            "verified_build": {"status": "absent"},
            "unchecked": []}
        out = receipt.verify_against(
            r, info, current_authority=current)
        self.assertEqual(out["verdict"], "stale")
        self.assertIn("verified-build-changed",
                      out["authority_changes"])


class CommitmentThreading(unittest.TestCase):
    def test_commitment_reaches_account_reads(self):
        seen = []
        real = chain._account

        def fake(pubkey, url, commitment=None):
            seen.append(commitment)
            return None, 7

        chain._account = fake
        try:
            import metadata
            metadata.pin_seed(TOKEN_2022, "idl",
                              commitment="confirmed")
            authority.classify_authority(
                TOKEN_2022_AUTHORITY, commitment="confirmed")
        finally:
            chain._account = real
        self.assertEqual(seen, ["confirmed", "confirmed"])


if __name__ == "__main__":
    unittest.main()
