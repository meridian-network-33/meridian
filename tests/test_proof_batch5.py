import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent
                       / "proof"))
import attestation
import cpireach
import layout
import pqbind
import prcheck
import txwire


def v1_tx(version=0x81, mask=0x0C, sig_rows=None):
    header = bytes([1, 0, 1])
    addrs = bytes(range(32)) + bytes(range(32, 64))
    config = (200_000).to_bytes(4, "little") + \
        (262_144).to_bytes(4, "little")
    ix_header = bytes([1, 1]) + (2).to_bytes(2, "little")
    payload = bytes([0, 7, 8])
    msg = (bytes([version]) + header
           + mask.to_bytes(4, "little") + bytes(32)
           + bytes([1, 2]) + addrs + config + ix_header + payload)
    if sig_rows is None:
        sig_rows = bytes(64)
    return msg + sig_rows


class TxWire(unittest.TestCase):
    def test_v1_parse(self):
        out = txwire.parse_transaction(v1_tx())
        self.assertEqual(out["version"], "v1")
        self.assertEqual(out["config"]["compute_unit_limit"],
                         200_000)
        self.assertEqual(out["instructions"][0]["data_len"], 2)
        self.assertFalse(out["over_cap"])

    def test_v1_unset_cu_warns(self):
        header = bytes([1, 0, 1])
        addrs = bytes(range(32)) + bytes(range(32, 64))
        msg = (bytes([0x81]) + header + (0).to_bytes(4, "little")
               + bytes(32) + bytes([1, 2]) + addrs
               + bytes([1, 1]) + (0).to_bytes(2, "little")
               + bytes([0]))
        out = txwire.parse_transaction(msg + bytes(64))
        self.assertTrue(any("compute_unit_limit unset" in w
                            for w in out["warnings"]))

    def test_v2_typed_ml_dsa_row(self):
        row = bytes([0x01, 3]) + bytes(1312) + bytes(2420)
        out = txwire.parse_transaction(v1_tx(0x82, sig_rows=row))
        self.assertEqual(out["version"], "v2")
        self.assertEqual(out["signatures"][0]["bytes"], 3734)

    def test_v2_unknown_scheme_rejected(self):
        with self.assertRaises(txwire.WireError):
            txwire.parse_transaction(
                v1_tx(0x82, sig_rows=bytes([0x09]) + bytes(64)))

    def test_trailing_bytes_rejected(self):
        with self.assertRaises(txwire.WireError):
            txwire.parse_transaction(v1_tx() + b"\x00")

    def test_legacy_parse(self):
        msg = (bytes([1, 0, 1, 2]) + bytes(64) + bytes(32)
               + bytes([1, 1, 1, 0, 1, 9]))
        tx = bytes([1]) + bytes(64) + msg
        out = txwire.parse_transaction(tx)
        self.assertEqual(out["version"], "legacy")
        self.assertEqual(out["cap_bytes"], 1232)

    def test_stale_constants(self):
        hits = txwire.scan_stale_constants(
            "const MAX: usize = 1232; // lookup table\n")["hits"]
        self.assertEqual(len(hits), 2)


class CpiReach(unittest.TestCase):
    def test_unpinned_signed_cpi_flagged(self):
        src = ("invoke_signed(&ix, accounts, seeds)?;\n"
               "token::transfer(ctx, amount)?;")
        out = cpireach.scan_source(src)
        self.assertIn("token-transfer", out["authority_reach"])
        self.assertTrue(out["findings"])

    def test_snapshot_token_drain_fails(self):
        before = {"lamports": 100, "token_amount": 50,
                  "authority": "A"}
        after = {"lamports": 100, "token_amount": 0,
                 "authority": "A"}
        self.assertFalse(cpireach.snapshot_check(
            before, after, allowed_lamport_out=100)["ok"])

    def test_snapshot_clean_passes(self):
        state = {"lamports": 90, "token_amount": 50,
                 "authority": "A"}
        before = dict(state, lamports=100)
        self.assertTrue(cpireach.snapshot_check(
            before, state, allowed_lamport_out=10)["ok"])


class PqBind(unittest.TestCase):
    def test_missing_fields_fail(self):
        out = pqbind.check_binding({"program_id": "P"})
        self.assertFalse(out["ok"])
        self.assertIsNone(out["digest"])

    def test_full_binding_and_expiry(self):
        rec = {"program_id": "P", "authority": "A",
               "action": "upgrade", "payload_hash": "a" * 64,
               "nonce": 1, "expiry_slot": 100}
        self.assertTrue(pqbind.check_binding(rec, 50)["ok"])
        self.assertFalse(pqbind.check_binding(rec, 101)["ok"])

    def test_cargo_overflow_flagged(self):
        out = pqbind.check_cargo(
            '[package]\nname="v"\n[profile.release]\n'
            "overflow-checks = true\n")
        self.assertFalse(out["ok"])

    def test_falcon_witness_fits_legacy_body(self):
        out = pqbind.falcon_witness(100)
        self.assertTrue(out["fits_legacy_1232"])


class Layout(unittest.TestCase):
    SRC = ("#[repr(C)]\npub struct Vault { pub authority: Pubkey,"
           " pub amount: u64, pub bump: u8, pub flag: u32 }\n")

    def test_offsets_and_padding(self):
        lay = layout.parse_layouts(self.SRC)["layouts"][0]
        fields = {f["name"]: f for f in lay["fields"]}
        self.assertEqual(fields["amount"]["offset"], 32)
        self.assertEqual(fields["flag"]["offset"], 44)
        self.assertEqual(lay["size"], 48)
        self.assertTrue(lay["layout_hash"])

    def test_layout_change_stales_receipt(self):
        h1 = layout.parse_layouts(self.SRC)["layouts"][0][
            "layout_hash"]
        receipt = attestation.issue_receipt(
            "P", "elf", "auth", "stmt", layout_hash=h1)
        current = {"program_id": "P", "elf_sha256": "elf",
                   "upgrade_authority": "auth",
                   "layout_hash": "different"}
        out = attestation.check_staleness(receipt, current)
        self.assertEqual(out["status"], "stale")
        current["layout_hash"] = h1
        self.assertEqual(attestation.check_staleness(
            receipt, current)["status"], "fresh")


class Drift(unittest.TestCase):
    def test_drift_diff_and_regen(self):
        failures, checked = prcheck.check_artifacts([{
            "path": "gen.md", "expected": "a\nb\n",
            "actual": "a\nc\n", "regen": "make gen"}])
        self.assertEqual(checked, 1)
        self.assertEqual(failures[0]["kind"], "artifact-drift")
        self.assertTrue(any("-b" in line
                            for line in failures[0]["diff"]))
        self.assertEqual(failures[0]["regen"], "make gen")

    def test_gate_includes_artifacts(self):
        out = prcheck.run_gate({"artifacts": [{
            "path": "x", "expected": "1", "actual": "1"}]})
        self.assertTrue(out["ok"])


if __name__ == "__main__":
    unittest.main()
