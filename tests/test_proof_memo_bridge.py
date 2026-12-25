"""Memo bridge: Lean model mirror vs strict UTF-8, receipt shape.

Offline: the mirror is checked exhaustively on 1- and 2-byte
inputs against Python's UTF-8 decoder, on curated boundaries,
and the receipt assembler runs against a fake LiteSVM runner.
The live differential against the deployed Memo ELF is
proof/memo_bridge.py --write; its receipt is checked in under
proof/bridge-receipts/.
"""
import itertools
import json
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "proof"))

import memo_bridge as mb  # noqa: E402
import proofseat  # noqa: E402
import validator  # noqa: E402


def py_valid(data):
    try:
        data.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


class MirrorVsDecoder(unittest.TestCase):
    def test_exhaustive_one_and_two_bytes(self):
        for n in (1, 2):
            for tup in itertools.product(range(256), repeat=n):
                data = bytes(tup)
                self.assertEqual(mb.valid_utf8(data), py_valid(data),
                                 data.hex())

    def test_random_and_structured(self):
        rng = random.Random(20261224)
        cases = []
        for _ in range(4000):
            cases.append(bytes(rng.randrange(256)
                               for _ in range(rng.randrange(12))))
        for _ in range(2000):
            # Random code points, sometimes corrupted.
            text = "".join(chr(rng.choice(
                [rng.randrange(0x80), rng.randrange(0x800),
                 rng.randrange(0x10000),
                 rng.randrange(0x110000)]))
                for _ in range(rng.randrange(6)))
            data = bytearray(text.encode("utf-8", "surrogatepass")
                             if any(0xD800 <= ord(c) <= 0xDFFF
                                    for c in text)
                             else text.encode("utf-8"))
            if data and rng.random() < 0.5:
                data[rng.randrange(len(data))] = rng.randrange(256)
            cases.append(bytes(data))
        for data in cases:
            self.assertEqual(mb.valid_utf8(data), py_valid(data),
                             data.hex())

    def test_curated_expectations(self):
        for label, data in mb.CURATED:
            self.assertEqual(mb.valid_utf8(data), py_valid(data),
                             label)


class LeanModel(unittest.TestCase):
    def test_escape_free_and_kernel(self):
        audit = proofseat.audit_lean([ROOT / "proof" / "Memo.lean"])
        self.assertEqual(audit["escapes"], [])
        if audit["kernel"]["checked"]:
            self.assertTrue(audit["kernel"]["ok"],
                            audit["kernel"].get("stderr"))


def fake_runner(elf, cases, fixture):
    results = []
    for case in cases:
        ok = mb.memo_accepts(fixture.get("signers", (True,)),
                             case["instruction_data"])
        results.append({
            "ok": ok,
            "err": None if ok else
            "TransactionErrorInstructionError { index: 0, "
            "error: InvalidInstructionData }",
            "logs": ["Program log: Memo"],
            "compute_units": 15000,
            "return_data_b64": None,
            "account": {"lamports": 1_000_000, "data_b64": "",
                        "owner": "x", "executable": False},
            "payer_lamports": 1_999_995_000,
        })
    return {"level": "litesvm", "payer_address": "Payer111",
            "data_address": fixture["data_address"],
            "results": results}


class ReceiptAssembly(unittest.TestCase):
    def test_receipt_labels_honest(self):
        elf = validator.counter_program()
        audit = {"escapes": [],
                 "kernel": {"toolchain": "lean", "checked": True,
                            "ok": True}}
        receipt = mb.memo_bridge_receipt(
            elf, rounds=32, runner=fake_runner, lean_audit=audit)
        self.assertEqual(receipt["proved"], mb.LEAN_THEOREMS)
        self.assertIn("model only", receipt["proved_note"])
        self.assertEqual(
            receipt["differential_generated"]["results"]["agree"],
            32)
        self.assertTrue(all(r["agree"]
                            for r in receipt["curated"]["rows"]))
        matrix = receipt["signer_matrix"]["rows"]
        self.assertEqual(len(matrix),
                         2 * len(mb.SIGNER_MATRIX))
        self.assertTrue(all(r["agree"] for r in matrix))
        labels = {r["label"] for r in matrix}
        self.assertIn("duplicate-signer", labels)
        self.assertIn("signer-plus-extra-unsigned", labels)
        self.assertTrue(any("formal sBPF semantics" in u
                            for u in receipt["unchecked"]))
        md = mb.render_markdown(receipt)
        self.assertIn("Proved (model only)", md)
        self.assertIn("not a validator", md)

    def test_no_kernel_no_proved(self):
        elf = validator.counter_program()
        audit = {"escapes": [],
                 "kernel": {"toolchain": None, "checked": False,
                            "ok": None}}
        receipt = mb.memo_bridge_receipt(
            elf, rounds=8, runner=fake_runner, lean_audit=audit)
        self.assertEqual(receipt["proved"], [])

    def test_checked_in_receipt(self):
        path = (ROOT / "proof" / "bridge-receipts"
                / "memo-bridge-2026-12-24.json")
        receipt = json.loads(path.read_text())
        self.assertEqual(receipt["elf_sha256"],
                         mb.MEMO_ELF_SHA256)
        self.assertEqual(receipt["pin"]["verdict"], "match")
        self.assertEqual(
            receipt["differential_generated"]["results"],
            {"agree": 256, "diverge": 0, "inconclusive": 0,
             "model-error": 0})
        self.assertTrue(receipt["proved"])
        self.assertTrue(all(r["agree"]
                            for r in receipt["curated"]["rows"]))

    def test_checked_in_signer_matrix_receipt(self):
        path = (ROOT / "proof" / "bridge-receipts"
                / "memo-bridge-2026-12-25.json")
        receipt = json.loads(path.read_text())
        matrix = receipt["signer_matrix"]["rows"]
        self.assertEqual(len(matrix), 14)
        self.assertTrue(all(r["agree"] for r in matrix))
        self.assertEqual(len(receipt["proved"]),
                         len(mb.LEAN_THEOREMS))


if __name__ == "__main__":
    unittest.main()
