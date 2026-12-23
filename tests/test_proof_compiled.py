import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "proof"))
import compiled_program
import validator

ELF, ELF_SOURCE = compiled_program.settlement_elf()
HAS_RUNTIME = validator.find_litesvm_home() is not None


class Base58Test(unittest.TestCase):
    def test_round_trip_and_known_values(self):
        self.assertEqual(compiled_program.b58encode(bytes(32)),
                         validator.SYSTEM_PROGRAM)
        for raw in (bytes([7]) * 32, bytes([8]) * 32,
                    bytes(range(32))):
            self.assertEqual(
                compiled_program.b58decode(
                    compiled_program.b58encode(raw)), raw)


class ScenarioShapeTest(unittest.TestCase):
    def test_scenario_is_create_open_settle_close(self):
        scenario = compiled_program.settlement_scenario(b"\x7fELF")
        self.assertEqual(len(scenario["instructions"]), 8)
        self.assertEqual(scenario["keypairs"], ["channel"])
        first = scenario["instructions"][0]
        self.assertEqual(first["program_role"], "system")
        self.assertTrue(first["accounts"][1]["signer"])

    def test_parse_channel_layout(self):
        data = bytearray(89)
        data[0:32] = bytes([1]) * 32
        data[32:64] = bytes([8]) * 32
        struct.pack_into("<QQQ", data, 64, 100, 40, 3)
        data[88] = 1
        out = compiled_program.parse_channel(bytes(data))
        self.assertEqual((out["cap"], out["spent"],
                          out["last_nonce"], out["open"]),
                         (100, 40, 3, 1))
        self.assertEqual(out["provider"],
                         compiled_program.b58encode(bytes([8]) * 32))


@unittest.skipUnless(ELF, "no settlement ELF (build with "
                           "cargo-build-sbf; see compiled_program.py)")
class ElfFactsTest(unittest.TestCase):
    def test_elf_is_bpf_and_hashable(self):
        facts = compiled_program.elf_facts(ELF)
        self.assertTrue(facts["elf_magic_ok"])
        self.assertGreater(facts["elf_bytes"], 10_000)
        self.assertEqual(len(facts["elf_sha256"]), 64)


@unittest.skipUnless(ELF and HAS_RUNTIME,
                     "needs settlement ELF and litesvm npm package")
class CompiledSettlementRuntimeTest(unittest.TestCase):
    """Real sBPF ELF, real accounts, LiteSVM runtime. Not a
    validator; no escrow payout exists to check."""

    @classmethod
    def setUpClass(cls):
        cls.out = compiled_program.demo_settlement(ELF)

    def test_transaction_outcomes_in_order(self):
        # create, open, settle, over-cap, replay, close,
        # settle-after-close, open-without-signer
        self.assertEqual(self.out["tx_ok"],
                         [True, True, True, False,
                          True, True, False, False])

    def test_channel_state_after_close(self):
        channel = self.out["channel"]
        self.assertEqual(channel["cap"], 1_000_000)
        self.assertEqual(channel["spent"], 400_000)
        self.assertEqual(channel["last_nonce"], 1)
        self.assertEqual(channel["open"], 0)
        self.assertEqual(channel["payer"],
                         self.out["addresses"]["payer"])
        self.assertEqual(channel["provider"],
                         self.out["addresses"]["provider"])
        self.assertEqual(self.out["channel_owner"],
                         self.out["addresses"]["settlement"])
        self.assertEqual(self.out["channel_lamports"], 2_000_000)

    def test_logs_and_compute_units(self):
        logs = ["\n".join(r["logs"]) for r in self.out["results"]]
        self.assertIn("channel opened: cap 1000000", logs[1])
        self.assertIn("settled to 400000 (payout 400000)", logs[2])
        self.assertIn("channel closed: refund 600000", logs[5])
        for result in self.out["results"]:
            self.assertGreater(result["compute_units"], 0)

    def test_labels_name_what_did_not_run(self):
        self.assertEqual(self.out["level"], "litesvm")
        self.assertIn("test-validator", self.out["not"])
        self.assertIn("token/lamport escrow payout", self.out["not"])


if __name__ == "__main__":
    unittest.main()
