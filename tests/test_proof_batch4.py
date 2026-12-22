import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "proof"))
import attestation  # noqa: E402
import keys  # noqa: E402
import prcheck  # noqa: E402
import sbpf  # noqa: E402
import templates  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


class SbpfTest(unittest.TestCase):
    def test_elf_arithmetic_exit(self):
        text = (sbpf.encode(0xB7, 0, 0, 0, 40)
                + sbpf.encode(0x07, 0, 0, 0, 2)
                + sbpf.encode(0x95))
        out = sbpf.run_elf(sbpf.make_elf(text))
        self.assertEqual(out["r0"], 42)
        self.assertEqual(out["halt"], "exit")
        self.assertEqual(out["level"], "sbpf-interpreter")

    def test_jump_and_memory(self):
        # r0=7; store r0 at [r10-8]; load back to r1; r0=r1+1; exit
        text = (sbpf.encode(0xB7, 0, 0, 0, 7)
                + sbpf.encode(0x7B, 10, 0, -8, 0)
                + sbpf.encode(0x79, 1, 10, -8, 0)
                + sbpf.encode(0xBF, 0, 1, 0, 0)
                + sbpf.encode(0x07, 0, 0, 0, 1)
                + sbpf.encode(0x95))
        self.assertEqual(sbpf.run_text(text)["r0"], 8)

    def test_syscall_recorded_not_executed(self):
        text = sbpf.encode(0x85, 0, 0, 0, 1234) + sbpf.encode(0x95)
        out = sbpf.run_text(text)
        self.assertEqual(out["syscalls"], [1234])
        self.assertIn("validator", out["not"])


class KeysTest(unittest.TestCase):
    def test_vault_authority(self):
        idl = (ROOT / "proof/examples/vault.idl.json").read_text()
        out = keys.inventory_idl(idl)
        self.assertEqual(out["count"], 1)
        self.assertEqual(out["keys"][0]["field"], "authority")
        self.assertTrue(out["keys"][0]["pubkey_typed"])


class TemplatesTest(unittest.TestCase):
    def test_all_non_vacuous(self):
        for t in templates.check_templates():
            self.assertEqual(t["vacuity"]["verdict"], "non-vacuous",
                             t["name"])


class PrCheckTest(unittest.TestCase):
    def test_vacuous_fails(self):
        out = prcheck.run_gate({"invariants": [
            {"expression": "pooled >= 0",
             "domain": {"pooled": [0, 100]}}]})
        self.assertFalse(out["ok"])

    def test_stale_fails_fresh_passes(self):
        r = attestation.issue_receipt("P", "abc", "A", "stmt")
        cur = {"program_id": "P", "elf_sha256": "abc",
               "upgrade_authority": "A"}
        self.assertTrue(prcheck.run_gate(
            {"receipts": [{"receipt": r, "current": cur}]})["ok"])
        cur["elf_sha256"] = "def"
        self.assertFalse(prcheck.run_gate(
            {"receipts": [{"receipt": r, "current": cur}]})["ok"])

    def test_example_gate(self):
        spec = json.loads(
            (ROOT / "proof/examples/gate.json").read_text())
        self.assertTrue(prcheck.run_gate(spec)["ok"])


if __name__ == "__main__":
    unittest.main()
