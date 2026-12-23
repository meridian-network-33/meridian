"""Bytecode bridge: model vs ELF bytes on generated inputs.

No network: deployed path runs on a fetched fixture shaped like
chain.fetch output; ELF fixtures are built with sbpf.make_elf.
"""
import contextlib
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "proof"))

import bridge  # noqa: E402
import proofseat  # noqa: E402
import sbpf  # noqa: E402


def elf_of(*insns):
    return sbpf.make_elf(b"".join(insns))


# ldxb r0, [r1+0]; exit  -> r0 = first input byte (0 when empty)
FIRST_BYTE = elf_of(sbpf.encode(0x71, 0, 1, 0, 0),
                    sbpf.encode(0x95))
# mov r0, 42; exit
CONST42 = elf_of(sbpf.encode(0xB7, 0, 0, 0, 42),
                 sbpf.encode(0x95))
# call 1234; exit -> r0 = stubbed syscall result
SYSCALL = elf_of(sbpf.encode(0x85, 0, 0, 0, 1234),
                 sbpf.encode(0x95))


class Generator(unittest.TestCase):
    def test_deterministic_deduped_edges_first(self):
        a = bridge.generate_inputs(rounds=64, seed=7)
        b = bridge.generate_inputs(rounds=64, seed=7)
        self.assertEqual(a, b)
        self.assertEqual(len(a), len(set(a)))
        self.assertEqual(a[0], b"")
        self.assertIn(b"\xff" * 8, a)

    def test_bounds(self):
        with self.assertRaises(ValueError):
            bridge.generate_inputs(rounds=0)
        with self.assertRaises(ValueError):
            bridge.generate_inputs(max_len=bridge.MAX_INPUT + 1)
        small = bridge.generate_inputs(rounds=32, max_len=4)
        self.assertTrue(all(len(d) <= 4 for d in small))


class Bridge(unittest.TestCase):
    def test_agree_receipt_scope_exact(self):
        r = bridge.bridge(FIRST_BYTE, bridge.MODELS["first-byte"],
                          model_name="first-byte", rounds=128)
        self.assertEqual(r["verdict"], "agree-on-exercised")
        self.assertTrue(r["ok"])
        self.assertEqual(r["results"]["agree"], r["inputs"]["run"])
        self.assertEqual(r["results"]["diverge"], 0)
        self.assertEqual(r["elf_sha256"],
                         hashlib.sha256(FIRST_BYTE).hexdigest())
        self.assertEqual(r["pin"]["verdict"], "pinned")
        self.assertEqual(r["proved"], [])
        self.assertIn("not a proof", r["proved_note"])
        joined = " ".join(r["unchecked"])
        for term in ("validator", "account serialization", "CPI",
                     "relocations", "CU metering"):
            self.assertIn(term, joined)
        self.assertEqual(r["coverage"]["instructions_visited"], 2)
        self.assertEqual(r["coverage"]["visited_pct"], 100.0)
        self.assertTrue(r["not_an_audit"])
        # deterministic receipt: same run, same id
        again = bridge.bridge(FIRST_BYTE,
                              bridge.MODELS["first-byte"],
                              model_name="first-byte", rounds=128)
        self.assertEqual(r["receipt_id"], again["receipt_id"])

    def test_diverge_shrunk_and_counted(self):
        r = bridge.bridge(CONST42, bridge.MODELS["zero"],
                          model_name="zero", rounds=32)
        self.assertEqual(r["verdict"], "diverge")
        self.assertFalse(r["ok"])
        self.assertEqual(r["results"]["diverge"], r["inputs"]["run"])
        first = r["divergences"][0]
        self.assertEqual(first["model_r0"], 0)
        self.assertEqual(first["elf_r0"], 42)
        self.assertEqual(first["shrunk_input_hex"], "")
        self.assertEqual(first["shrunk_elf_r0"], 42)

    def test_syscall_is_inconclusive_never_agreement(self):
        r = bridge.bridge(SYSCALL, bridge.MODELS["zero"], rounds=16)
        self.assertEqual(r["verdict"], "inconclusive")
        self.assertEqual(r["results"]["agree"], 0)
        self.assertEqual(r["results"]["inconclusive"],
                         r["inputs"]["run"])
        self.assertIn("syscall",
                      r["inconclusive_examples"][0]["reason"])

    def test_model_error_and_bad_elf(self):
        def boom(data):
            raise RuntimeError("nope")

        r = bridge.bridge(FIRST_BYTE, boom, rounds=8)
        self.assertEqual(r["results"]["model-error"],
                         r["inputs"]["run"])
        self.assertEqual(r["verdict"], "inconclusive")
        with self.assertRaises(ValueError):
            bridge.bridge(b"not an elf at all", bridge.MODELS["zero"])
        with self.assertRaises(ValueError):
            bridge.bridge(sbpf.make_elf(b""), bridge.MODELS["zero"])

    def test_pin_match_and_mismatch(self):
        good = hashlib.sha256(FIRST_BYTE).hexdigest()
        r = bridge.bridge(FIRST_BYTE, bridge.MODELS["first-byte"],
                          rounds=16, expected_sha256=good)
        self.assertEqual(r["pin"]["verdict"], "match")
        self.assertTrue(r["ok"])
        bad = bridge.bridge(FIRST_BYTE, bridge.MODELS["first-byte"],
                            rounds=16, expected_sha256="0" * 64)
        self.assertEqual(bad["pin"]["verdict"], "MISMATCH")
        # agreement on the wrong bytes is not ok
        self.assertEqual(bad["verdict"], "agree-on-exercised")
        self.assertFalse(bad["ok"])

    def test_shrink_keeps_divergence(self):
        text = sbpf.parse_elf(FIRST_BYTE)["text"]
        small = bridge.shrink_divergence(
            text, lambda d: len(d), b"\x05\x00\x00\x00")
        out = bridge.run_one(text, lambda d: len(d), small)
        self.assertEqual(out["outcome"], "diverge")
        self.assertLessEqual(len(small), 1)

    def test_load_model_file(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "m.py"
            path.write_text(
                "def expected(data):\n"
                "    return (data[0] if data else 0) + 1\n")
            fn = bridge.load_model(f"{path}:expected")
            self.assertEqual(fn(b"\x04"), 5)
            with self.assertRaises(ValueError):
                bridge.load_model(f"{path}:missing")
            with self.assertRaises(ValueError):
                bridge.load_model("no-colon")


class Deployed(unittest.TestCase):
    def fetched(self):
        info = {"program_id": "Prog111", "found": True, "slot": 99,
                "loader": "upgradeable",
                "upgrade_authority": "Auth111",
                "bytecode_len": len(FIRST_BYTE),
                "bytecode_sha256":
                    hashlib.sha256(FIRST_BYTE).hexdigest()}
        return FIRST_BYTE, info

    def test_bridge_deployed_pins_via_chain(self):
        elf, info = self.fetched()
        r = bridge.bridge_deployed(
            "Prog111", bridge.MODELS["first-byte"],
            model_name="first-byte", rounds=32,
            expected_sha256=info["bytecode_sha256"],
            fetched=(elf, info))
        self.assertEqual(r["pin"]["verdict"], "match")
        self.assertEqual(r["program_id"], "Prog111")
        self.assertEqual(r["slot"], 99)
        self.assertEqual(r["upgrade_authority"], "Auth111")
        self.assertTrue(r["ok"])
        bad = bridge.bridge_deployed(
            "Prog111", bridge.MODELS["first-byte"], rounds=32,
            expected_sha256="0" * 64, fetched=(elf, info))
        self.assertEqual(bad["pin"]["verdict"], "MISMATCH")
        self.assertFalse(bad["ok"])


class Cli(unittest.TestCase):
    def run_cli(self, argv):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = proofseat.main(argv)
        return code, json.loads(buf.getvalue())

    def test_bridge_cli_agree_and_diverge_exit_codes(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "prog.so"
            path.write_bytes(FIRST_BYTE)
            code, out = self.run_cli(
                ["bridge", "--elf", str(path),
                 "--model", "first-byte", "--rounds", "32"])
            self.assertEqual(code, 0)
            self.assertEqual(out["verdict"], "agree-on-exercised")
            code, out = self.run_cli(
                ["bridge", "--elf", str(path), "--model", "zero",
                 "--rounds", "32"])
            self.assertEqual(code, 1)
            self.assertEqual(out["verdict"], "diverge")

    def test_bridge_cli_model_file_and_bad_elf(self):
        with tempfile.TemporaryDirectory() as td:
            elf_path = Path(td) / "prog.so"
            elf_path.write_bytes(FIRST_BYTE)
            model_path = Path(td) / "m.py"
            model_path.write_text(
                "def expected(data):\n"
                "    return data[0] if data else 0\n")
            code, out = self.run_cli(
                ["bridge", "--elf", str(elf_path), "--model-file",
                 f"{model_path}:expected", "--rounds", "32"])
            self.assertEqual(code, 0)
            self.assertEqual(out["model"]["name"],
                             f"{model_path}:expected")
            bad = Path(td) / "bad.so"
            bad.write_bytes(b"junk")
            code, out = self.run_cli(
                ["bridge", "--elf", str(bad), "--model", "zero"])
            self.assertEqual(code, 1)
            self.assertFalse(out["ok"])


if __name__ == "__main__":
    unittest.main()
