import base64
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "proof"))
import sbpf
import validator

HAS_RUNTIME = validator.find_litesvm_home() is not None


def acct(key_byte, data=b"", **kw):
    base = {"key": bytes([key_byte]) * 32, "owner": bytes([9]) * 32,
            "lamports": 5000, "data": data, "is_signer": False,
            "is_writable": True, "executable": False, "rent_epoch": 7}
    base.update(kw)
    return base


class SerializationTest(unittest.TestCase):
    def test_exact_offsets_first_account(self):
        buf = validator.serialize_input(
            bytes(32), [acct(1, struct.pack("<Q", 41), is_signer=True)],
            b"\x02\x03")
        self.assertEqual(struct.unpack_from("<Q", buf, 0)[0], 1)
        self.assertEqual(buf[8], 0xFF)          # dup marker
        self.assertEqual(buf[9:12], bytes([1, 1, 0]))
        self.assertEqual(buf[16:48], bytes([1]) * 32)
        self.assertEqual(struct.unpack_from("<Q", buf, 80)[0], 5000)
        self.assertEqual(struct.unpack_from("<Q", buf, 88)[0], 8)
        self.assertEqual(struct.unpack_from("<Q", buf, 96)[0], 41)
        # data + 10240 realloc headroom, aligned, rent_epoch, then
        # instruction data length + data + program id
        tail = 96 + 8 + validator.MAX_PERMITTED_DATA_INCREASE
        self.assertEqual(struct.unpack_from("<Q", buf, tail)[0], 7)
        self.assertEqual(struct.unpack_from("<Q", buf, tail + 8)[0], 2)
        self.assertEqual(buf[tail + 16:tail + 18], b"\x02\x03")
        self.assertEqual(len(buf), tail + 16 + 2 + 32)

    def test_round_trip_and_duplicate(self):
        accounts = [acct(1, b"hello", is_signer=True),
                    acct(2, bytes(13), is_writable=False),
                    acct(1, b"ignored duplicate payload")]
        buf = validator.serialize_input(bytes([3]) * 32, accounts,
                                        b"ix-data")
        out = validator.deserialize_input(buf)
        self.assertEqual(out["program_id"], bytes([3]) * 32)
        self.assertEqual(out["instruction_data"], b"ix-data")
        self.assertEqual(out["accounts"][0]["data"], b"hello")
        self.assertTrue(out["accounts"][0]["is_signer"])
        self.assertEqual(out["accounts"][1]["data"], bytes(13))
        self.assertFalse(out["accounts"][1]["is_writable"])
        self.assertEqual(out["accounts"][2], {"duplicate_of": 0})

    def test_truncated_input_refused(self):
        buf = validator.serialize_input(bytes(32), [acct(1, b"12345678")])
        with self.assertRaises(ValueError):
            validator.deserialize_input(buf[:60])


class ElfBuilderTest(unittest.TestCase):
    def test_counter_elf_shape(self):
        elf = validator.counter_program()
        parsed = sbpf.parse_elf(elf)
        self.assertIn(".text", parsed["sections"])
        self.assertIn(".dynsym", parsed["sections"])
        self.assertIn(".rel.dyn", parsed["sections"])
        self.assertEqual(elf[4:6], bytes([2, 1]))       # 64-bit LE
        self.assertEqual(struct.unpack_from("<HH", elf, 16), (3, 247))
        for name in (b"sol_log_", b"sol_log_64_",
                     b"sol_set_return_data"):
            self.assertIn(name, elf)

    def test_cpi_elf_names_invoke_syscall(self):
        self.assertIn(b"sol_invoke_signed_c",
                      validator.cpi_transfer_program())

    def test_murmur3_known_value(self):
        # value the runtime registers sol_log_ under, verified by
        # execution: a call bound to this name logs (see runtime
        # tests) and costs the syscall's 100 CU
        self.assertEqual(validator.murmur3_32(b"sol_log_"), 544561597)


class InterpreterFallbackTest(unittest.TestCase):
    def test_counter_increments_on_serialized_input(self):
        out = validator.interpreter_counter(start=41)
        self.assertEqual(out["level"], "interpreter")
        self.assertEqual(out["counter_after"], 42)
        self.assertEqual(out["r0"], 0)
        self.assertIn("CPI", out["not"])

    def test_readonly_account_refused(self):
        out = validator.interpreter_counter(start=41, writable=False)
        self.assertEqual(out["r0"], 2)
        self.assertEqual(out["counter_after"], 41)


class ProbeTest(unittest.TestCase):
    def test_probe_names_every_tool(self):
        probe = validator.probe_toolchain()
        for name in ("solana", "solana-test-validator", "cargo",
                     "anchor", "node"):
            self.assertIn(name, probe["tools"])
        self.assertIn(probe["level_available"],
                      ("litesvm", "interpreter-only"))


@unittest.skipUnless(HAS_RUNTIME,
                     "litesvm npm package not installed "
                     "(npm install in proof/)")
class LiteSvmRuntimeTest(unittest.TestCase):
    def test_counter_executes_in_runtime(self):
        out = validator.demo_counter(start=41)
        self.assertEqual(out["level"], "litesvm")
        self.assertTrue(out["results"][0]["ok"])
        self.assertEqual(out["counter_after"], 42)
        self.assertGreater(out["results"][0]["compute_units"], 100)
        logs = "\n".join(out["results"][0]["logs"])
        self.assertIn("Program log: counter incremented", logs)
        returned = base64.b64decode(out["results"][0]["return_data_b64"])
        self.assertEqual(struct.unpack("<Q", returned)[0], 42)

    def test_readonly_counter_refused_by_program(self):
        out = validator.demo_counter(start=41, writable=False)
        self.assertFalse(out["results"][0]["ok"])
        self.assertIn("Custom", out["results"][0]["err"])
        self.assertEqual(out["counter_after"], 41)

    def test_cpi_transfer_moves_lamports(self):
        out = validator.demo_cpi(amount=123_456_789)
        self.assertTrue(out["results"][0]["ok"])
        self.assertEqual(out["recipient_lamports"], 1_000_000 + 123_456_789)
        # payer pays amount plus the 5000-lamport signature fee
        self.assertEqual(out["payer_lamports_after"],
                         2_000_000_000 - 123_456_789 - 5_000)
        logs = "\n".join(out["results"][0]["logs"])
        self.assertIn("invoke [2]", logs)


if __name__ == "__main__":
    unittest.main()
