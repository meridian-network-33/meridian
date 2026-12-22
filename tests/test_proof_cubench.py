import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "proof"))
import cubench  # noqa: E402
import sbpf  # noqa: E402


class MeasureTest(unittest.TestCase):
    def test_steps_measured_exact(self):
        m = cubench.measure_text(cubench.sum_loop(100))
        self.assertEqual(m["measured_steps"], 303)
        self.assertEqual(m["r0"], 5050)
        self.assertTrue(m["complete"])
        self.assertEqual(m["modeled_cu"], 303)

    def test_op_mix_counts_trace(self):
        m = cubench.measure_text(cubench.mem_loop(10))
        self.assertEqual(m["measured_op_mix"]["mem"], 20)
        self.assertEqual(sum(m["measured_op_mix"].values()),
                         m["measured_steps"])

    def test_syscall_unpriced_not_hidden(self):
        text = sbpf.encode(0x85, 0, 0, 0, 1234) + sbpf.encode(0x95)
        m = cubench.measure_text(text)
        self.assertEqual(m["unpriced_calls"], 1)
        self.assertFalse(m["complete"])
        self.assertIn("floor", m["labels"]["modeled_cu"])
        self.assertIn("unchecked", m["labels"]["validator_cu"])

    def test_measure_elf(self):
        m = cubench.measure_elf(sbpf.make_elf(cubench.sum_loop(5)))
        self.assertEqual(m["r0"], 15)
        self.assertEqual(m["measured_steps"], 18)

    def test_compare_labels_separate(self):
        out = cubench.compare(
            [{"name": "deposit", "accounts": 4, "cpi": 1}],
            cubench.sum_loop(100))
        self.assertGreater(out["static_cu_estimate"],
                           out["measured_steps"])
        self.assertIn("estimated", out["static_label"])
        self.assertIn("measured", out["measured_label"])


class BenchTest(unittest.TestCase):
    def test_per_iter_slope_measured(self):
        out = cubench.run_benchmarks(sizes=(10, 100))
        slopes = {b["bench"]: b["measured_steps_per_iter"]
                  for b in out["benchmarks"]}
        self.assertEqual(slopes, {"sum_loop": 3.0, "mem_loop": 5.0,
                                  "mix_loop": 8.0})

    def test_regression_flags_growth(self):
        out = cubench.regression({"sum_loop": 303},
                                 {"sum_loop": 400, "new_bench": 10})
        self.assertFalse(out["ok"])
        kinds = {f["bench"]: f["status"] for f in out["flags"]}
        self.assertEqual(kinds["sum_loop"], "regressed")
        self.assertEqual(kinds["new_bench"], "new")
        self.assertTrue(cubench.regression(
            {"sum_loop": 303}, {"sum_loop": 310})["ok"])


if __name__ == "__main__":
    unittest.main()
