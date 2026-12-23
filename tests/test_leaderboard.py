"""Tests for scripts/build_leaderboard.py and the #leaderboard section.

The leaderboard ranks the registered channels by answers served, all
time, from the signed voucher ledger — and prints the public demo
backend as its own live row, read from /v1/demo/health. These tests
fail if the page ever drifts from the ledger, the provider registry,
or the morning's live health read.

Run:  python -m unittest discover -s tests -v
No model, no network, no API keys needed.
"""

import importlib.util
import json
import os
import re
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)

_spec = importlib.util.spec_from_file_location(
    "build_leaderboard",
    os.path.join(_REPO, "scripts", "build_leaderboard.py"))
build_leaderboard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build_leaderboard)

# The demo backend's health read this morning, Nov 25, 2026 at
# 08:35 CST — the numbers the site's demo row is stamped from. If a
# later build re-reads the endpoint, the row (and these constants)
# must move with it.
DEMO_READ = {
    "uptime_seconds": 125477,   # -> "up 34h 51m"
    "requests_served": 0,
    "last_request_at": None,    # -> "never"
}


def _entry(channel, model, prompt, completion, cost):
    return {"channel": channel, "model": model,
            "prompt_tokens": prompt, "completion_tokens": completion,
            "cost_micro_usd": cost}


def _providers():
    return [
        {"channel_id": "chan-qwen-001", "model_id": "qwen2.5-0.5b"},
        {"channel_id": "chan-smollm-001", "model_id": "smollm2-360m"},
        {"channel_id": "chan-smollm-002", "model_id": "smollm2-360m"},
    ]


def _fallback_rows(html):
    """The stamped rows of tbody#leaderboardBody, as dicts."""
    body = re.search(
        r'<tbody id="leaderboardBody">(.*?)</tbody>', html, re.S).group(1)
    rows = []
    for m in re.finditer(
            r'<th scope="row">(\d+)</th>\s*'
            r'<td>([^<]+) <span class="mono">([^<]+)</span></td>\s*'
            r'<td><span class="mono">([^<]+)</span></td>\s*'
            r'<td>Local only</td>\s*'
            r'<td>Verified</td>\s*'
            r'<td>&mdash;</td>\s*'
            r'<td>(\d+)</td>', body):
        rows.append({
            "rank": int(m.group(1)), "shrine": m.group(2).strip(),
            "channel": m.group(3), "model": m.group(4),
            "answers": int(m.group(5)),
        })
    return rows


class TestBuildLeaderboard(unittest.TestCase):
    def test_ranks_channels_by_ledger_answers(self):
        entries = [
            _entry("chan-a", "qwen2.5-0.5b", 40, 2, 1),
            _entry("chan-a", "qwen2.5-0.5b", 30, 10, 1),
            _entry("chan-b", "smollm2-360m", 35, 6, 1),
        ]
        providers = [
            {"channel_id": "chan-a", "model_id": "qwen2.5-0.5b"},
            {"channel_id": "chan-b", "model_id": "smollm2-360m"},
            {"channel_id": "chan-c", "model_id": "smollm2-360m"},
        ]
        data = build_leaderboard.build(providers, entries)
        self.assertEqual(data["ledger_entries"], 3)
        self.assertEqual(data["total"]["answers"], 3)
        self.assertEqual(data["total"]["tokens"], 40 + 2 + 30 + 10 + 35 + 6)
        self.assertEqual(data["total"]["earned_micro_usd"], 3)
        # Richest first; the channel with no vouchers still ranks,
        # at zero — absence is a result, not a gap.
        self.assertEqual([r["channel"] for r in data["rows"]],
                         ["chan-a", "chan-b", "chan-c"])
        self.assertEqual([r["rank"] for r in data["rows"]], [1, 2, 3])
        self.assertEqual(data["rows"][0]["answers"], 2)
        self.assertEqual(data["rows"][2]["answers"], 0)
        self.assertEqual(data["rows"][2]["tokens"], 0)

    def test_real_providers_and_ledger_match_json(self):
        if not os.path.exists(build_leaderboard.LEDGER):
            self.skipTest("router/ledger.jsonl not on this machine")
        providers = build_leaderboard.load_providers()
        entries = build_leaderboard.load_ledger()
        data = build_leaderboard.build(providers, entries)
        with open(os.path.join(_REPO, "website", "assets",
                               "leaderboard.json"), encoding="utf-8") as f:
            committed = json.load(f)
        # generated_utc moves on every build; everything else must
        # be identical to a fresh build from the same ledger.
        data.pop("generated_utc")
        committed.pop("generated_utc")
        self.assertEqual(committed, data)
        # Every registered channel appears, ranked by answers desc.
        self.assertEqual(
            {r["channel"] for r in committed["rows"]},
            {p["channel_id"] for p in providers})
        answers = [r["answers"] for r in committed["rows"]]
        self.assertEqual(answers, sorted(answers, reverse=True))
        self.assertEqual([r["rank"] for r in committed["rows"]],
                         list(range(1, len(committed["rows"]) + 1)))
        self.assertEqual(committed["total"]["answers"], len(entries))
        self.assertEqual(
            committed["total"]["tokens"],
            sum(int(e["prompt_tokens"]) + int(e["completion_tokens"])
                for e in entries))
        self.assertEqual(
            committed["total"]["earned_micro_usd"],
            sum(int(e["cost_micro_usd"]) for e in entries))


class TestLeaderboardSection(unittest.TestCase):
    def setUp(self):
        from page_source import read_page
        self.html = read_page()
        with open(os.path.join(_REPO, "website", "assets",
                               "leaderboard.json"), encoding="utf-8") as f:
            self.data = json.load(f)
        self.section = re.search(
            r'<section id="leaderboard".*?</section>', self.html, re.S).group(0)

    def test_page_fallback_rows_match_json(self):
        rows = _fallback_rows(self.html)
        self.assertEqual(len(rows), len(self.data["rows"]))
        by_channel = {r["channel"]: r for r in self.data["rows"]}
        for row in rows:
            want = by_channel[row["channel"]]
            self.assertEqual(row["rank"], want["rank"])
            self.assertEqual(row["shrine"], want["shrine"])
            self.assertEqual(row["model"], want["model"])
            self.assertEqual(row["answers"], want["answers"])

    def test_demo_row_stamped_from_this_mornings_health_read(self):
        demo = re.search(
            r'<tbody id="leaderboardDemoBody">(.*?)</tbody>',
            self.html, re.S).group(1)
        # 125477s is 34h 51m; 0 requests; last_request_at null.
        self.assertIn("up 34h 51m", demo)
        self.assertIn("0 since wake", demo)
        self.assertIn("Verified", demo)
        self.assertIn("smollm2-360m", demo)
        self.assertIn("meridian-demo-3z7h.onrender.com", demo)
        # The sources paragraph names the raw read, dated.
        self.assertIn("Nov 25, 2026 at 08:35 CST", self.section)
        self.assertIn(
            f"uptime_seconds: {DEMO_READ['uptime_seconds']:d}",
            self.section)
        self.assertIn(
            f"requests_served: {DEMO_READ['requests_served']:d}",
            self.section)
        self.assertIn("last_request_at: null", self.section)
        # The script asks the same endpoint live, for the same model.
        script = re.search(
            r'/\* ---------- Provider leaderboard.*?\*/(.*?)\n  </script>',
            self.html, re.S).group(1)
        self.assertIn("/v1/demo/health", script)
        self.assertIn("smollm2-360m", script)
        self.assertIn("assets/leaderboard.json", script)

    def test_honest_negatives_present(self):
        # The live half of the table is a zero, and the page says so.
        self.assertIn("served 0 requests", self.section)
        # The long uptime is the monitor pinging, not demand.
        self.assertIn("every 5 minutes", self.section)
        self.assertIn("UptimeRobot", self.section)
        # Local uptime is unknowable from outside — not zero.
        self.assertIn("no public endpoint", self.section)
        # The demo is a separate deployment, not a ledger channel.
        self.assertIn("separate deployment", self.section)
        self.assertIn("not", self.section.split("separate deployment")[1][:60])
        self.assertIn("chan-smollm-002", self.section)
        # The health check is self-reported — the weaker check.
        self.assertIn("self-reported", self.section)


if __name__ == "__main__":
    unittest.main()
