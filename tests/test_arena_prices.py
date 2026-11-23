"""Tests for scripts/fetch_arena_prices.py.

Run:  python -m unittest discover -s tests -v
No model, no network, no API keys needed — the fetch itself is the
only part that touches the network, and it is not tested here.
"""

import importlib.util
import json
import os
import re
import unittest
from datetime import datetime

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)

_spec = importlib.util.spec_from_file_location(
    "fetch_arena_prices",
    os.path.join(_REPO, "scripts", "fetch_arena_prices.py"))
fetch_arena_prices = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fetch_arena_prices)


def _sample_list():
    # A cut-down OpenRouter /api/v1/models payload, including the free
    # variant of Gemma (priced $0) that the exact-id match must skip.
    return [
        {"id": "google/gemma-3-4b-it:free", "name": "Gemma 3 4B (free)",
         "pricing": {"prompt": "0", "completion": "0"}},
        {"id": "google/gemma-3-4b-it", "name": "Google: Gemma 3 4B",
         "pricing": {"prompt": "0.00000004", "completion": "0.00000005"}},
        {"id": "meta-llama/llama-3.3-70b-instruct",
         "name": "Meta: Llama 3.3 70B Instruct",
         "pricing": {"prompt": "0.00000071", "completion": "0.00000071"}},
    ]


class TestArenaPrices(unittest.TestCase):
    def test_price_per_1m_converts_per_token_strings(self):
        self.assertEqual(fetch_arena_prices.price_per_1m("0.00000004"), 0.04)
        self.assertEqual(fetch_arena_prices.price_per_1m("0.00000005"), 0.05)
        self.assertEqual(fetch_arena_prices.price_per_1m("0.00000071"), 0.71)

    def test_find_model_prefers_exact_id_over_free_variant(self):
        m = fetch_arena_prices.find_model(
            _sample_list(), "google/gemma-3-4b-it")
        self.assertEqual(m["pricing"]["prompt"], "0.00000004")

    def test_find_model_raises_on_missing_model(self):
        with self.assertRaises(ValueError):
            fetch_arena_prices.find_model(
                _sample_list(), "openai/gpt-5")

    def test_build_payload_shape_and_cell(self):
        fetched = datetime(2026, 11, 23, 15, 0, 0)
        payload = fetch_arena_prices.build_payload(_sample_list(), fetched)
        self.assertEqual(payload["fetched_date"], "Nov 23, 2026")
        self.assertEqual(payload["fetched_utc"], "2026-11-23T15:00:00Z")
        self.assertEqual(payload["source"],
                         "https://openrouter.ai/api/v1/models")
        self.assertEqual(
            payload["arena_cell"],
            "$0.04 / $0.05 (Gemma 3 4B) to $0.71 / $0.71 (Llama 3.3 70B)")
        by_id = {m["id"]: m for m in payload["models"]}
        self.assertEqual(by_id["google/gemma-3-4b-it"]["prompt_usd_per_1m"], 0.04)
        self.assertEqual(
            by_id["meta-llama/llama-3.3-70b-instruct"]["completion_usd_per_1m"],
            0.71)

    def test_committed_json_and_site_fallback_agree(self):
        # The deployed JSON and the HTML fallback must say the same
        # thing — if the script runs and the page is not updated, the
        # table would show one price and the calculator another.
        with open(os.path.join(_REPO, "website", "assets",
                               "arena-prices.json"), encoding="utf-8") as f:
            payload = json.load(f)
        # The stamp parses as a real date, and every price is positive.
        datetime.strptime(payload["fetched_date"], "%b %d, %Y")
        self.assertEqual([m["id"] for m in payload["models"]],
                         [t[0] for t in fetch_arena_prices.TRACKED_MODELS])
        for m in payload["models"]:
            self.assertGreater(m["prompt_usd_per_1m"], 0)
            self.assertGreater(m["completion_usd_per_1m"], 0)
        with open(os.path.join(_REPO, "website", "index.html"),
                  encoding="utf-8") as f:
            html = f.read()
        cell = re.search(
            r'<td id="arenaOpenRouterPrice">(.*?)</td>', html).group(1)
        self.assertEqual(cell, payload["arena_cell"])
        # The calculator's stamped fallback rows price the same models
        # in micro-USD (USD per 1M * 1e6), and carry the same date.
        for m in payload["models"]:
            row = re.search(
                r'\{ name: "OpenRouter · ' + re.escape(m["name"]) + r'", '
                r'note: "list, \$([\d.]+) / \$([\d.]+) per 1M — checked '
                + re.escape(payload["fetched_date"]) + r'", '
                r'pin: (\d+), pout: (\d+) \}', html)
            self.assertIsNotNone(row, f"calculator fallback row for {m['name']}")
            self.assertEqual(float(row.group(1)), m["prompt_usd_per_1m"])
            self.assertEqual(float(row.group(2)), m["completion_usd_per_1m"])
            self.assertEqual(int(row.group(3)),
                             round(m["prompt_usd_per_1m"] * 1_000_000))
            self.assertEqual(int(row.group(4)),
                             round(m["completion_usd_per_1m"] * 1_000_000))


if __name__ == "__main__":
    unittest.main()
