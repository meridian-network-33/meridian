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
        model = mb.memo_model_full(
            fixture.get("signers", (True,)),
            case["instruction_data"])
        ok = model["ok"]
        results.append({
            "ok": ok,
            "err": None if ok else
            "TransactionErrorInstructionError { index: 0, "
            f"error: {model['error_kind']} }}",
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


class ErrorKindModel(unittest.TestCase):
    def test_unsigned_precedence_over_invalid_data(self):
        self.assertEqual(
            mb.memo_model_full([False], b"\xff"),
            {"ok": False,
             "error_kind": "MissingRequiredSignature"})
        self.assertEqual(
            mb.memo_model_full([True, False], b"hi"),
            {"ok": False,
             "error_kind": "MissingRequiredSignature"})
        self.assertEqual(
            mb.memo_model_full([True], b"\xc0\x80"),
            {"ok": False,
             "error_kind": "InvalidInstructionData"})
        self.assertEqual(mb.memo_model_full([], b"hi"),
                         {"ok": True, "error_kind": None})

    def test_error_kind_mappings(self):
        self.assertEqual(
            mb.interpreter_error_kind(
                {"halt": "exit", "r0": 8 << 32, "fault": None}),
            (False, "MissingRequiredSignature"))
        self.assertEqual(
            mb.interpreter_error_kind(
                {"halt": "exit", "r0": 3 << 32, "fault": None}),
            (False, "InvalidInstructionData"))
        self.assertEqual(
            mb.interpreter_error_kind(
                {"halt": "exit", "r0": 0, "fault": None}),
            (True, None))
        self.assertEqual(
            mb.litesvm_error_kind(
                {"ok": False, "err": "InstructionError { "
                 "error: MissingRequiredSignature }"}),
            (False, "MissingRequiredSignature"))
        ok, kind = mb.litesvm_error_kind(
            {"ok": False, "err": "ProgramFailedToComplete"})
        self.assertFalse(ok)
        self.assertEqual(kind, "ProgramFailedToComplete")

    def test_duplicate_signer_serialization_aligns(self):
        # Duplicate accounts occupy an 8-byte slot in the
        # runtime input; the local serializer pads, so the
        # instruction data lands where a deserializer reads it.
        accounts = mb._interp_accounts(
            ("payer", "payer"), (True, True), {}, None)
        buf = mb._serialize_input(bytes(32), accounts, b"hi")
        self.assertTrue(buf.endswith(b"hi" + bytes(32)))
        single = mb._serialize_input(bytes(32), accounts[:1],
                                     b"hi")
        self.assertEqual(len(buf) - len(single), 8)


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
        # Three-way + mutants run against the counter fixture:
        # shape and sensitivity, not agreement (counter is not
        # the Memo program).
        three = receipt["three_way"]
        self.assertEqual(three["total"],
                         len(mb.CURATED)
                         + 2 * len(mb.SIGNER_MATRIX) + 32)
        self.assertGreater(
            three["coverage"]["instructions_counted"], 0)
        self.assertEqual(receipt["mutants"]["total"], 3)
        self.assertEqual(receipt["mutants"]["killed"], 3)
        self.assertTrue(all(
            r["agree_error_kind"]
            for r in receipt["signer_matrix"]["rows"]))
        self.assertTrue(any("three-way" in e
                            for e in receipt["exercised"]))
        self.assertTrue(any("entrypoint mutants" in e
                            for e in receipt["exercised"]))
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
        # The theorem list grows as Memo.lean gains theorems;
        # an older receipt claims a subset of today's list.
        self.assertTrue(receipt["proved"])
        self.assertTrue(set(receipt["proved"])
                        <= set(mb.LEAN_THEOREMS))

    def test_checked_in_three_way_receipt(self):
        path = (ROOT / "proof" / "bridge-receipts"
                / "memo-bridge-2026-12-26.json")
        receipt = json.loads(path.read_text())
        self.assertEqual(receipt["elf_sha256"],
                         mb.MEMO_ELF_SHA256)
        three = receipt["three_way"]
        self.assertEqual(three["total"], 101)
        self.assertEqual(three["agree"], 101)
        self.assertEqual(three["logs_agree"], 101)
        coverage = three["coverage"]
        self.assertEqual(coverage["instructions_counted"], 7024)
        self.assertGreater(coverage["instructions_visited"],
                           1000)
        self.assertGreater(
            coverage["branch_sites_both_outcomes"], 0)
        self.assertEqual(receipt["mutants"]["killed"], 3)
        self.assertEqual(receipt["mutants"]["total"], 3)
        self.assertTrue(all(
            r["agree_error_kind"]
            for r in receipt["curated"]["rows"]))
        self.assertTrue(all(
            r["agree_error_kind"]
            for r in receipt["signer_matrix"]["rows"]))
        self.assertTrue(any("not proved" in u
                            for u in receipt["unchecked"]))


if __name__ == "__main__":
    unittest.main()
