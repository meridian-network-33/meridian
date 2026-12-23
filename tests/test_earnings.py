"""Tests for scripts/aggregate_earnings.py.

Run:  python -m unittest discover -s tests -v
No model, no network, no API keys needed.
"""

import importlib.util
import os
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)

_spec = importlib.util.spec_from_file_location(
    "aggregate_earnings",
    os.path.join(_REPO, "scripts", "aggregate_earnings.py"))
aggregate_earnings = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(aggregate_earnings)


def _entry(model, channel, prompt, completion, cost):
    return {"model": model, "channel": channel,
            "prompt_tokens": prompt, "completion_tokens": completion,
            "cost_micro_usd": cost}


class TestAggregateEarnings(unittest.TestCase):
    def test_sums_cost_per_entry_not_cumulative(self):
        # A channel that restarts resets cumulative_micro_usd to 1;
        # summing cost_micro_usd per voucher is the only count that
        # stays right across restarts.
        entries = [
            _entry("qwen2.5-0.5b", "chan-a", 40, 2, 1),
            _entry("qwen2.5-0.5b", "chan-a", 30, 10, 1),
            _entry("smollm2-360m", "chan-b", 35, 6, 1),
        ]
        data = aggregate_earnings.aggregate(entries)
        self.assertEqual(data["ledger_entries"], 3)
        self.assertEqual(data["total"]["answers"], 3)
        self.assertEqual(data["total"]["tokens"], 40 + 2 + 30 + 10 + 35 + 6)
        self.assertEqual(data["total"]["earned_micro_usd"], 3)
        self.assertAlmostEqual(data["total"]["earned_usdc"], 0.000003)
        rows = {r["model"]: r for r in data["rows"]}
        self.assertEqual(rows["qwen2.5-0.5b"]["answers"], 2)
        self.assertEqual(rows["qwen2.5-0.5b"]["tokens"], 82)
        self.assertEqual(rows["qwen2.5-0.5b"]["earned_micro_usd"], 2)
        self.assertEqual(rows["smollm2-360m"]["answers"], 1)
        self.assertEqual(rows["smollm2-360m"]["earned_micro_usd"], 1)
        # Rows are richest first; shares sum to 1.
        self.assertEqual(data["rows"][0]["model"], "qwen2.5-0.5b")
        self.assertAlmostEqual(
            sum(r["share"] for r in data["rows"]), 1.0)

    def test_empty_ledger_aggregates_to_zero(self):
        data = aggregate_earnings.aggregate([])
        self.assertEqual(data["total"]["earned_micro_usd"], 0)
        self.assertEqual(data["rows"], [])

    def test_real_ledger_totals_match_the_file(self):
        if not os.path.exists(aggregate_earnings.LEDGER):
            self.skipTest("router/ledger.jsonl not on this machine")
        # The real ledger: totals must equal what the file itself says
        # — entry count, and the sum of every voucher's cost. No
        # hard-coded totals here, so the test stays true as the ledger
        # grows; the generated JSON is checked against the same rule.
        entries = aggregate_earnings.load_ledger()
        data = aggregate_earnings.aggregate(entries)
        self.assertEqual(data["ledger_entries"], len(entries))
        self.assertEqual(data["total"]["earned_micro_usd"],
                         sum(int(e["cost_micro_usd"]) for e in entries))
        self.assertEqual(data["total"]["answers"], len(entries))
        self.assertEqual(
            data["total"]["tokens"],
            sum(int(e["prompt_tokens"]) + int(e["completion_tokens"])
                for e in entries))


if __name__ == "__main__":
    unittest.main()
