"""Canonical metadata pin. No network: synthetic header bytes and
an injected fetcher. PDA vectors were cross-checked against
@solana/kit getProgramDerivedAddress on 2026-12-24."""
import base64
import copy
import hashlib
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "proof"))

import chain  # noqa: E402
import metadata  # noqa: E402
import receipt  # noqa: E402
import sbpf  # noqa: E402

MEMO = "MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr"
# A real 32-byte pubkey shape for fixtures (SPL Token id bytes).
AUTH = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"


def header(program=MEMO, authority=AUTH, mutable=1, seed="idl",
           data=b'{"name":"fixture"}', encoding=1, compression=0,
           fmt=1, source=0, canonical=1, discriminator=2):
    out = bytes([discriminator])
    out += chain.b58decode(program)
    out += (b"\0" * 32 if authority is None
            else chain.b58decode(authority))
    out += bytes([mutable, canonical])
    out += metadata.seed_bytes(seed)
    out += bytes([encoding, compression, fmt, source])
    out += struct.pack("<I", len(data)) + b"\0" * 5
    assert len(out) == metadata.HEADER_LEN
    return out + data


def account(data, owner=metadata.METADATA_PROGRAM):
    return {"owner": owner, "executable": False,
            "data": [base64.b64encode(data).decode(), "base64"]}


def leg_with(idl_data, upgrade_authority=None):
    def fetcher(seed):
        if seed == "idl" and idl_data is not None:
            return account(idl_data), 100
        return None, 100
    return metadata.metadata_leg(
        MEMO, upgrade_authority=upgrade_authority,
        fetcher=fetcher)


class Pda(unittest.TestCase):
    def test_known_vectors(self):
        self.assertEqual(
            metadata.find_canonical_pda(MEMO, "idl"),
            ("872HbCZmh3DzsHtxcTuyM825tZJ5VtmBcqouV3o8dTp3", 253))
        self.assertEqual(
            metadata.find_canonical_pda(MEMO, "security"),
            ("2UXNPeP9mBtA6kykRTJ3HBJQqgV6wqDKs9pCKRWdAYCS", 255))

    def test_seed_field_is_16_bytes(self):
        self.assertEqual(metadata.seed_bytes("idl"),
                         b"idl" + b"\0" * 13)
        with self.assertRaises(ValueError):
            metadata.seed_bytes("x" * 17)


class Parse(unittest.TestCase):
    def test_header_fields(self):
        parsed = metadata.parse_metadata(header())
        self.assertTrue(parsed["valid"])
        self.assertEqual(parsed["program"], MEMO)
        self.assertEqual(parsed["authority"], AUTH)
        self.assertTrue(parsed["mutable"])
        self.assertTrue(parsed["canonical"])
        self.assertEqual(parsed["seed"], "idl")
        self.assertEqual(parsed["encoding"], "utf8")
        self.assertEqual(parsed["format"], "json")
        self.assertEqual(
            parsed["data_sha256"],
            hashlib.sha256(b'{"name":"fixture"}').hexdigest())

    def test_zero_authority_is_none_and_immutable(self):
        parsed = metadata.parse_metadata(
            header(authority=None, mutable=0))
        self.assertIsNone(parsed["authority"])
        self.assertFalse(parsed["mutable"])

    def test_bad_discriminator_and_truncation(self):
        self.assertFalse(metadata.parse_metadata(
            header(discriminator=1))["valid"])
        self.assertFalse(metadata.parse_metadata(b"\x02" * 10)
                         ["valid"])


class Leg(unittest.TestCase):
    def test_absence_is_pinned_and_appearing_changes_it(self):
        absent = leg_with(None)
        self.assertFalse(absent["pins"][0]["exists"])
        present = leg_with(header())
        changes = metadata.leg_changes(absent, present)
        self.assertIn("exists", changes["idl"])
        self.assertIn("data_sha256", changes["idl"])

    def test_authority_divergence_named(self):
        leg = leg_with(header(), upgrade_authority=None)
        pin = leg["pins"][0]
        self.assertTrue(pin["exists"])
        self.assertFalse(pin["authority_matches_upgrade"])
        leg2 = leg_with(header(), upgrade_authority=AUTH)
        self.assertTrue(
            leg2["pins"][0]["authority_matches_upgrade"])

    def test_wrong_owner_or_program_invalidates_pin(self):
        def fetcher(seed):
            return account(header(program=AUTH)), 100
        leg = metadata.metadata_leg(MEMO, fetcher=fetcher)
        self.assertFalse(leg["pins"][0]["valid"])
        self.assertFalse(
            leg["pins"][0]["header_program_matches"])


def fixture_receipt(with_metadata=True):
    text = sbpf.encode(0x95)
    elf = sbpf.make_elf(text)
    info = {"program_id": MEMO, "found": True, "slot": 100,
            "owner": "BPFLoader2111111111111111111111111111111111",
            "executable": True, "loader": "immutable",
            "upgrade_authority": None, "deployed_slot": None,
            "bytecode_len": len(elf),
            "bytecode_sha256": hashlib.sha256(elf).hexdigest(),
            "is_elf": True}
    leg = leg_with(header()) if with_metadata else None
    return receipt.assemble_receipt(
        info, elf, dict(info, slot=101), "2026-12-24T00:00:00Z",
        label="Fixture", metadata=leg), info


class ReceiptIntegration(unittest.TestCase):
    def test_metadata_in_statement_exercised_and_audit(self):
        r, _info = fixture_receipt()
        self.assertIn("canonical idl metadata",
                      r["attestation"]["statement"])
        self.assertIn("differs from upgrade authority",
                      " ".join(r["exercised"]))
        self.assertEqual(receipt.audit_receipt(r)["status"],
                         "consistent")
        summary = receipt.render_summary(r)
        self.assertIn("## Canonical metadata pin", summary)
        self.assertLess(summary.index("Canonical metadata"),
                        summary.index("## Exercised"))

    def test_tampered_metadata_address_is_inconsistent(self):
        r, _info = fixture_receipt()
        bad = copy.deepcopy(r)
        bad["metadata"]["pins"][0]["address"] = AUTH
        audit = receipt.audit_receipt(bad)
        self.assertEqual(audit["status"], "inconsistent")
        self.assertTrue(any("metadata.idl.address" in p
                            for p in audit["problems"]))

    def test_metadata_change_alone_stales_verify(self):
        r, info = fixture_receipt()
        same = leg_with(header())
        fresh = receipt.verify_against(
            r, dict(info, slot=200), current_metadata=same)
        self.assertEqual(fresh["verdict"], "fresh")
        moved = leg_with(header(data=b'{"name":"changed"}'))
        stale = receipt.verify_against(
            r, dict(info, slot=200), current_metadata=moved)
        self.assertEqual(stale["verdict"], "stale")
        self.assertIn("data_sha256",
                      stale["metadata_changes"]["idl"])

    def test_old_receipt_without_leg_still_verifies(self):
        r, info = fixture_receipt(with_metadata=False)
        self.assertIsNone(r["metadata"])
        result = receipt.verify_against(r, dict(info, slot=200))
        self.assertEqual(result["verdict"], "fresh")
        self.assertIn("predates the metadata leg",
                      result["note"])


if __name__ == "__main__":
    unittest.main()
