"""LiteSVM bridge: model vs ELF bytes executed by the runtime.

Classification, shrinking, and coverage run against a fake batch
runner (no node needed); the runtime tests skip unless the
litesvm npm package is installed under proof/.
"""
import base64
import contextlib
import hashlib
import io
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "proof"))

import bridge  # noqa: E402
import litesvm_bridge as lb  # noqa: E402
import proofseat  # noqa: E402
import sbpf  # noqa: E402
import validator  # noqa: E402

HAS_RUNTIME = validator.find_litesvm_home() is not None
COUNTER = validator.counter_program()


def result(ok=True, code=None, err=None, cu=100, return_data=None,
           account_data=b"", account_lamports=1_000_000,
           payer_lamports=1_999_995_000, logs=None):
    if code is not None:
        ok = code == 0
        err = None if ok else (
            "TransactionErrorInstructionError { index: 0, error: "
            f"InstructionErrorCustom {{ code: {code} }} }}")
    return {
        "ok": ok, "err": err, "logs": logs or ["Program log: hi"],
        "compute_units": cu,
        "return_data_b64": base64.b64encode(return_data).decode()
        if return_data else None,
        "account": {"lamports": account_lamports,
                    "data_b64": base64.b64encode(
                        account_data).decode(),
                    "owner": "x", "executable": False},
        "payer_lamports": payer_lamports,
    }


def fake_runner(fn):
    """fn(case) -> result dict, in run_program_batch shape."""
    def run(elf, cases, fixture):
        return {"level": "litesvm", "payer_address": "Payer111",
                "data_address": fixture["data_address"],
                "results": [fn(c) for c in cases]}
    return run


class ModelContract(unittest.TestCase):
    def test_int_is_exit_code(self):
        self.assertEqual(lb.normalize_model_output(0),
                         {"exit_code": 0})
        self.assertEqual(lb.normalize_model_output(42),
                         {"exit_code": 42})

    def test_dict_validation(self):
        out = lb.normalize_model_output(
            {"ok": True, "return_data": "2a00",
             "logs_contains": "hi"})
        self.assertEqual(out["return_data"], b"\x2a\x00")
        self.assertEqual(out["logs_contains"], ["hi"])
        for bad in ({}, {"nope": 1}, {"ok": 1}, {"exit_code": "x"},
                    {"return_data": "zz"}, True, "x", None):
            with self.assertRaises(lb.ModelError, msg=repr(bad)):
                lb.normalize_model_output(bad)

    def test_compare_fields(self):
        actual = lb.classify_actual(result(
            code=0, return_data=b"\x2a", account_data=b"\x01\x02"))
        outcome, mismatches = lb.compare(
            {"ok": True, "return_data": b"\x2a",
             "account_data": b"\x01\x02", "cu_max": 100}, actual)
        self.assertEqual((outcome, mismatches), ("agree", []))
        outcome, mismatches = lb.compare(
            {"return_data": b"\x2b", "cu_max": 99}, actual)
        self.assertEqual(outcome, "diverge")
        self.assertEqual({m["field"] for m in mismatches},
                         {"return_data", "cu_max"})

    def test_error_kinds(self):
        custom = lb.classify_actual(result(code=7))
        self.assertEqual((custom["error_kind"],
                          custom["exit_code"]), ("custom", 7))
        invalid = lb.classify_actual(result(
            ok=False, err="... error: InvalidError }"))
        self.assertEqual(invalid["error_kind"],
                         "invalid-error-code")
        self.assertIsNone(invalid["exit_code"])
        pre = lb.classify_actual(result(
            ok=False, err="TransactionErrorAccountNotFound"))
        outcome, _ = lb.compare({"exit_code": 0}, pre)
        self.assertEqual(outcome, "inconclusive")


class FakeRunnerBridge(unittest.TestCase):
    def test_agree_receipt_scope_exact(self):
        def fn(case):
            data = case["account_data"]
            if len(data) < 8:
                return result(code=3)
            v = (int.from_bytes(data[:8], "little") + 1) & lb.MASK
            return result(code=0, return_data=struct.pack("<Q", v),
                          account_data=struct.pack("<Q", v)
                          + data[8:])

        def model(data):
            if len(data) < 8:
                return 3
            v = (int.from_bytes(data[:8], "little") + 1) & lb.MASK
            return {"ok": True, "return_data": struct.pack("<Q", v),
                    "account_data": struct.pack("<Q", v) + data[8:]}

        r = lb.bridge_litesvm(COUNTER, model, model_name="counter",
                              rounds=64, input_target="account",
                              max_len=16, runner=fake_runner(fn))
        self.assertEqual(r["verdict"], "agree-on-exercised")
        self.assertTrue(r["ok"])
        self.assertEqual(r["kind"], "litesvm-bridge")
        self.assertEqual(r["proved"], [])
        self.assertIn("not a proof", r["proved_note"])
        self.assertEqual(r["results"]["agree"], 64)
        self.assertEqual(r["model"]["observables_named"],
                         ["account_data", "exit_code", "ok",
                          "return_data"])
        joined = " ".join(r["unchecked"])
        for term in ("validator consensus", "upgradeable-loader",
                     "did not name", "no PC trace"):
            self.assertIn(term, joined)
        self.assertTrue(r["not_an_audit"])
        # deterministic receipt: same run, same id
        again = lb.bridge_litesvm(COUNTER, model,
                                  model_name="counter", rounds=64,
                                  input_target="account",
                                  max_len=16, runner=fake_runner(fn))
        self.assertEqual(r["receipt_id"], again["receipt_id"])

    def test_diverge_shrunk_same_error_kind(self):
        # program exits 2 iff instruction data starts with 0x05
        def fn(case):
            data = case["instruction_data"]
            return result(code=2 if data[:1] == b"\x05" else 0)

        r = lb.bridge_litesvm(COUNTER, lambda d: 0, rounds=64,
                              runner=fake_runner(fn))
        self.assertEqual(r["verdict"], "diverge")
        self.assertFalse(r["ok"])
        first = r["divergences"][0]
        self.assertEqual(first["actual"]["exit_code"], 2)
        self.assertEqual(first["shrunk_input_hex"], "05")
        self.assertEqual(first["shrunk_actual"]["exit_code"], 2)
        self.assertGreater(first["shrink_evaluations"], 0)

    def test_model_error_and_empty_dict_never_agree(self):
        def boom(data):
            raise RuntimeError("nope")

        r = lb.bridge_litesvm(COUNTER, boom, rounds=8,
                              runner=fake_runner(lambda c: result()))
        self.assertEqual(r["results"]["model-error"], 8)
        self.assertEqual(r["verdict"], "inconclusive")
        r = lb.bridge_litesvm(COUNTER, lambda d: {}, rounds=8,
                              runner=fake_runner(lambda c: result()))
        self.assertEqual(r["results"]["model-error"], 8)
        self.assertEqual(r["results"]["agree"], 0)

    def test_not_run_is_inconclusive(self):
        def run(elf, cases, fixture):
            return {"level": "not-run", "stage": "addProgram",
                    "reason": "Error: Failed to add program: x"}

        r = lb.bridge_litesvm(COUNTER, lambda d: 0, rounds=16,
                              runner=run)
        self.assertEqual(r["verdict"], "inconclusive")
        self.assertFalse(r["ok"])
        self.assertEqual(r["results"]["inconclusive"], 16)
        self.assertEqual(r["inputs"]["run"], 0)
        self.assertEqual(r["runtime"]["stage"], "addProgram")
        self.assertEqual(r["proved"], [])

    def test_pin_mismatch_not_ok(self):
        r = lb.bridge_litesvm(
            COUNTER, lambda d: 0, rounds=8,
            expected_sha256="0" * 64,
            runner=fake_runner(lambda c: result(code=0)))
        self.assertEqual(r["verdict"], "agree-on-exercised")
        self.assertEqual(r["pin"]["verdict"], "MISMATCH")
        self.assertFalse(r["ok"])

    def test_coverage_runtime_and_proxy(self):
        r = lb.bridge_litesvm(
            COUNTER, lambda d: 3 if len(d) < 8 else 0, rounds=64,
            input_target="account", max_len=16,
            runner=fake_runner(
                lambda c: result(
                    code=3 if len(c["account_data"]) < 8 else 0,
                    cu=9 if len(c["account_data"]) < 8 else 326)))
        runtime = r["coverage"]["runtime"]
        self.assertEqual(runtime["inputs_run"], 64)
        self.assertEqual(runtime["distinct_exit_codes"], [0, 3])
        self.assertEqual(runtime["compute_units"]["min"], 9)
        self.assertEqual(runtime["compute_units"]["max"], 326)
        proxy = r["coverage"]["interpreter_proxy"]
        self.assertTrue(proxy["available"])
        self.assertGreater(proxy["instructions_visited"], 0)
        self.assertLessEqual(proxy["instructions_visited"],
                             proxy["instructions_total"])
        self.assertGreaterEqual(proxy["paths_distinct"], 2)
        self.assertGreater(proxy["branch_sites_total"], 0)
        self.assertIn("proxy", proxy["note"])
        # Region interpreter, not the flat stub: most of the
        # counter program is actually visited and branches are
        # seen both ways across the generated inputs.
        self.assertEqual(proxy["level"],
                         "sbpf-interpreter-v0-regions")
        self.assertGreater(proxy["instructions_visited"],
                           proxy["instructions_total"] // 2)
        self.assertGreaterEqual(
            proxy["branch_sites_both_outcomes"], 1)
        self.assertEqual(proxy["fault_counts"], {})

    def test_bad_fixture_refused(self):
        with self.assertRaises(ValueError):
            lb.bridge_litesvm(COUNTER, lambda d: 0,
                              input_target="sideways")
        with self.assertRaises(ValueError):
            lb.bridge_litesvm(COUNTER, lambda d: 0,
                              input_target="account",
                              layout=("payer",))
        with self.assertRaises(ValueError):
            lb.bridge_litesvm(COUNTER, lambda d: 0,
                              max_len=lb.MAX_LEN + 1)

    def test_deployed_pins_and_loads_at_real_id(self):
        seen = {}

        def run(elf, cases, fixture):
            seen["program_address"] = fixture["program_address"]
            return {"level": "litesvm", "payer_address": "Payer111",
                    "data_address": fixture["data_address"],
                    "results": [result(code=0) for _ in cases]}

        info = {"program_id": "Prog111", "found": True, "slot": 99,
                "loader": "upgradeable",
                "upgrade_authority": "Auth111",
                "bytecode_len": len(COUNTER),
                "bytecode_sha256":
                    hashlib.sha256(COUNTER).hexdigest()}
        r = lb.bridge_deployed_litesvm(
            "Prog111", lambda d: 0, rounds=8,
            expected_sha256=info["bytecode_sha256"],
            fetched=(COUNTER, info), runner=run)
        self.assertEqual(r["pin"]["verdict"], "match")
        self.assertEqual(seen["program_address"], "Prog111")
        self.assertEqual(r["slot"], 99)
        self.assertTrue(r["ok"])


@unittest.skipUnless(HAS_RUNTIME,
                     "litesvm npm package not installed "
                     "(npm install in proof/)")
class LiteSvmRuntimeBridge(unittest.TestCase):
    def counter_model(self, data):
        if len(data) < 8:
            return 3
        v = (int.from_bytes(data[:8], "little") + 1) & lb.MASK
        return {"ok": True, "exit_code": 0,
                "return_data": struct.pack("<Q", v),
                "account_data": struct.pack("<Q", v) + data[8:],
                "logs_contains": "counter incremented"}

    def test_counter_agrees_in_runtime(self):
        r = lb.bridge_litesvm(COUNTER, self.counter_model,
                              model_name="counter", rounds=64,
                              input_target="account", max_len=16)
        self.assertEqual(r["verdict"], "agree-on-exercised", r)
        self.assertEqual(r["results"]["agree"], 64)
        self.assertEqual(r["coverage"]["runtime"]
                         ["distinct_exit_codes"], [0, 3])
        self.assertEqual(r["coverage"]["runtime"]
                         ["compute_units"]["max"], 326)

    def test_readonly_diverges_and_shrinks(self):
        r = lb.bridge_litesvm(
            COUNTER, lambda d: 0, rounds=16,
            account_data=struct.pack("<Q", 41),
            account_writable=False)
        self.assertEqual(r["verdict"], "diverge")
        self.assertEqual(r["results"]["diverge"], 16)
        first = r["divergences"][0]
        self.assertEqual(first["actual"]["exit_code"], 2)
        self.assertEqual(first["shrunk_input_hex"], "")

    def test_loader_rejected_elf_is_inconclusive(self):
        # sbpf.make_elf shape has no dynamic section; the runtime
        # loader refuses it. That is not a program result.
        elf = sbpf.make_elf(sbpf.encode(0x95))
        r = lb.bridge_litesvm(elf, lambda d: 0, rounds=8)
        self.assertEqual(r["verdict"], "inconclusive")
        self.assertEqual(r["runtime"]["level"], "not-run")
        self.assertEqual(r["runtime"]["stage"], "addProgram")
        self.assertEqual(r["results"]["agree"], 0)

    def test_cli_litesvm_counter(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "counter.so"
            path.write_bytes(COUNTER)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = proofseat.main(
                    ["bridge", "--elf", str(path), "--model",
                     "zero", "--runtime", "litesvm", "--rounds",
                     "16", "--account-hex",
                     struct.pack("<Q", 41).hex()])
            out = json.loads(buf.getvalue())
            self.assertEqual(code, 0, out)
            self.assertEqual(out["kind"], "litesvm-bridge")
            self.assertEqual(out["verdict"], "agree-on-exercised")


class BridgeInputReuse(unittest.TestCase):
    def test_same_generator_as_interpreter_bridge(self):
        self.assertEqual(
            bridge.generate_inputs(rounds=8, seed=1),
            bridge.generate_inputs(rounds=8, seed=1))
        self.assertEqual(
            lb.b58decode(lb.DEFAULT_PROGRAM_ADDRESS).__len__(), 32)
        self.assertEqual(
            lb.b58encode(lb.b58decode("11111111111111111111111111111111")),
            "11111111111111111111111111111111")



@unittest.skipUnless(HAS_RUNTIME,
                     "litesvm npm package not installed "
                     "(npm install in proof/)")
class BatchHarnessRuntime(unittest.TestCase):
    def test_cpi_through_batch_harness(self):
        # data = source (system-owned, signer), payer = recipient,
        # extra = system program reference (not set, builtin)
        r = lb.bridge_litesvm(
            validator.cpi_transfer_program(),
            lambda d: (3 if len(d) < 8 else
                       {"ok": True,
                        "account_lamports":
                            1_000_000_000
                            - int.from_bytes(d[:8], "little"),
                        "payer_lamports":
                            2_000_000_000
                            + int.from_bytes(d[:8], "little")
                            - 5_000}),
            rounds=8, max_len=8,
            account_lamports=1_000_000_000,
            account_owner=validator.SYSTEM_PROGRAM,
            data_signer=True,
            extra_accounts=[{
                "address": validator.SYSTEM_PROGRAM,
                "owner": validator.SYSTEM_PROGRAM,
                "lamports": 1, "data": b"", "writable": False,
                "set": False}])
        # generated amounts include ones over the source balance;
        # those diverge from the naive model, small ones agree.
        # Either way CPI executed: no inconclusive, logs show it.
        self.assertEqual(r["results"]["inconclusive"], 0, r)
        self.assertGreater(r["results"]["agree"], 0, r)
        self.assertEqual(r["fixture"]["account_owner"],
                         validator.SYSTEM_PROGRAM)
        self.assertGreater(
            r["coverage"]["runtime"]["compute_units"]["max"], 1000)

    def test_empty_rodata_program_loads(self):
        a = validator.Asm()
        for reg in (1, 2, 3, 4, 5):
            a.emit(0xB7, reg, 0, 0, 0)
        a.call("sol_log_64_")
        a.emit(0xB7, 0, 0, 0, 0)
        a.emit(0x95)
        r = lb.bridge_litesvm(a.build(), lambda d: 0, rounds=8)
        self.assertEqual(r["verdict"], "agree-on-exercised", r)


if __name__ == "__main__":
    unittest.main()
