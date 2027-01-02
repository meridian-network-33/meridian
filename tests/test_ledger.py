"""Tests for scripts/export_ledger.py and the #ledger section.

The Ledger publishes every voucher the router ever signed — all
seven, from Nov 7, 2026 — each verified twice (Ed25519 signature
against the session public key, and the usage chain rebuilt from
genesis) before it is printed, with channel ids masked and long
values truncated. These tests fail if the page ever drifts from the
real ledger, prints an unverified voucher, or leaks a full
identifier.

Run:  python -m unittest discover -s tests -v
No model, no network, no API keys needed.
"""

import html as html_lib
import importlib.util
import json
import os
import re
import sys
import unittest
from datetime import datetime

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)

sys.path.insert(0, os.path.join(_REPO, "router"))
from voucher import SessionKey, canonical_message  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "export_ledger",
    os.path.join(_REPO, "scripts", "export_ledger.py"))
export_ledger = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(export_ledger)

_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _entry(channel, model, prompt, completion, cost, cumulative,
           issued, key):
    """A real signed ledger entry, built with a live session key."""
    msg = canonical_message(channel, cumulative, "0" * 64, issued)
    sig = key.sign(msg)
    return {
        "channel": channel, "model": model,
        "prompt_tokens": prompt, "completion_tokens": completion,
        "cost_micro_usd": cost, "cumulative_micro_usd": cumulative,
        "usage_head": "0" * 64,
        "voucher_message": msg.decode("utf-8"),
        "voucher_signature_hex": sig.hex(),
        "session_public_key_hex": key.public_hex(),
        "issued": issued,
    }


def _fmt_utc(iso):
    d = datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ")
    return (f"{_MONTHS[d.month - 1]} {d.day}, "
            f"{d.hour:02d}:{d.minute:02d} UTC")


def _fallback_rows(page_html):
    """The stamped rows of tbody#ledgerBody, as dicts."""
    body = re.search(
        r'<tbody id="ledgerBody">(.*?)</tbody>', page_html, re.S).group(1)
    rows = []
    for m in re.finditer(
            r'<th scope="row">(\d+)</th>\s*'
            r'<td>([^<]+)</td>\s*'
            r'<td><span class="mono">([^<]+)</span></td>\s*'
            r'<td><span class="mono">([^<]+)</span></td>\s*'
            r'<td>(\d+)</td>\s*'
            r'<td>(\d+) &micro;\$</td>\s*'
            r'<td>(\d+) &micro;\$</td>\s*'
            r'<td><span class="mono">([^<]+)</span></td>\s*'
            r'<td><span class="mono">([^<]+)</span></td>\s*'
            r'<td>([^<]+)</td>', body):
        rows.append({
            "seq": int(m.group(1)),
            "issued": m.group(2),
            "channel": html_lib.unescape(m.group(3)),
            "model": m.group(4),
            "tokens": int(m.group(5)),
            "cost_micro_usd": int(m.group(6)),
            "cumulative_micro_usd": int(m.group(7)),
            "usage_head": html_lib.unescape(m.group(8)),
            "signature": html_lib.unescape(m.group(9)),
            "checks": html_lib.unescape(m.group(10)),
        })
    return rows


class TestExportLedger(unittest.TestCase):
    def test_build_verifies_signature_and_chain_then_redacts(self):
        key = SessionKey()
        first = _entry("chan-qwen-001", "qwen2.5-0.5b",
                       41, 1, 1, 1, 1794043877, key)
        # The usage head must be the real chain head for the entry
        # to build: genesis -> this record.
        from voucher import usage_genesis, usage_next
        rec = export_ledger._usage_record(first)
        first["usage_head"] = usage_next(
            usage_genesis(), rec).hex()
        msg = canonical_message(
            first["channel"], first["cumulative_micro_usd"],
            first["usage_head"], first["issued"])
        first["voucher_message"] = msg.decode("utf-8")
        first["voucher_signature_hex"] = key.sign(msg).hex()
        data = export_ledger.build([first])
        self.assertEqual(data["ledger_entries"], 1)
        row = data["entries"][0]
        self.assertTrue(row["signature_valid"])
        self.assertTrue(row["usage_chain_valid"])
        self.assertEqual(row["channel"], "chan-\u2026-001")
        self.assertNotIn("chan-qwen-001", row["channel"])
        self.assertIn("\u2026", row["usage_head"])
        self.assertIn("\u2026", row["signature"])
        self.assertIn("\u2026", row["session_public_key"])
        self.assertEqual(data["total"]["tokens"], 42)
        self.assertEqual(data["total"]["earned_micro_usd"], 1)

    def test_tampered_signature_stops_the_build(self):
        key = SessionKey()
        entry = _entry("chan-qwen-001", "qwen2.5-0.5b",
                       41, 1, 1, 1, 1794043877, key)
        from voucher import usage_genesis, usage_next
        rec = export_ledger._usage_record(entry)
        entry["usage_head"] = usage_next(
            usage_genesis(), rec).hex()
        msg = canonical_message(
            entry["channel"], entry["cumulative_micro_usd"],
            entry["usage_head"], entry["issued"])
        entry["voucher_message"] = msg.decode("utf-8")
        entry["voucher_signature_hex"] = key.sign(msg).hex()
        # Flip one signature byte: the build must refuse to print it.
        bad = dict(entry)
        sig = bytearray.fromhex(entry["voucher_signature_hex"])
        sig[0] ^= 0xFF
        bad["voucher_signature_hex"] = sig.hex()
        with self.assertRaises(ValueError):
            export_ledger.build([bad])

    def test_real_ledger_matches_committed_json(self):
        if not os.path.exists(export_ledger.LEDGER):
            self.skipTest("router/ledger.jsonl not on this machine")
        entries = export_ledger.load_ledger()
        data = export_ledger.build(entries)
        with open(os.path.join(_REPO, "website", "assets",
                               "ledger.json"), encoding="utf-8") as f:
            committed = json.load(f)
        # generated_utc moves on every build; everything else must
        # be identical to a fresh build from the same ledger.
        data.pop("generated_utc")
        committed.pop("generated_utc")
        self.assertEqual(committed, data)
        self.assertEqual(committed["ledger_entries"], 7)
        self.assertEqual(committed["total"]["answers"], 7)
        self.assertEqual(committed["total"]["tokens"], 330)
        self.assertEqual(committed["total"]["earned_micro_usd"], 7)
        self.assertAlmostEqual(committed["total"]["earned_usdc"],
                               0.000007)
        # Every entry verified twice, in order, no gaps.
        self.assertEqual([e["seq"] for e in committed["entries"]],
                         list(range(1, 8)))
        for e in committed["entries"]:
            self.assertTrue(e["signature_valid"])
            self.assertTrue(e["usage_chain_valid"])
        # Entry 6 is the restart: running total back to 1, and a
        # different session key from entries 1-3.
        self.assertEqual(committed["entries"][5]["cumulative_micro_usd"], 1)
        self.assertNotEqual(
            committed["entries"][5]["session_public_key"],
            committed["entries"][0]["session_public_key"])

    def test_redaction_hides_every_full_identifier(self):
        if not os.path.exists(export_ledger.LEDGER):
            self.skipTest("router/ledger.jsonl not on this machine")
        with open(os.path.join(_REPO, "website", "assets",
                               "ledger.json"), encoding="utf-8") as f:
            raw = f.read()
        committed = json.loads(raw)
        entries = export_ledger.load_ledger()
        with open(os.path.join(_REPO, "router", "providers.json"),
                  encoding="utf-8") as f:
            providers = json.load(f)
        # No full channel id anywhere in the published file.
        for p in providers:
            self.assertNotIn(p["channel_id"], raw)
        # No full signature (128 hex), pubkey (64 hex) or usage
        # head (64 hex) anywhere in it either.
        for e in entries:
            self.assertNotIn(e["voucher_signature_hex"], raw)
            self.assertNotIn(e["session_public_key_hex"], raw)
            self.assertNotIn(e["usage_head"], raw)
            self.assertNotIn(e["voucher_message"], raw)
        # What is printed is truncated in the documented shape.
        for row in committed["entries"]:
            self.assertRegex(row["channel"], r"^chan-\u2026-\d{3}$")
            self.assertRegex(row["usage_head"],
                             r"^[0-9a-f]{8}\u2026[0-9a-f]{8}$")
            self.assertRegex(row["signature"],
                             r"^[0-9a-f]{16}\u2026[0-9a-f]{16}$")
            self.assertRegex(row["session_public_key"],
                             r"^[0-9a-f]{8}\u2026[0-9a-f]{8}$")


class TestLedgerSection(unittest.TestCase):
    def setUp(self):
        from page_source import read_page
        self.html = read_page()
        with open(os.path.join(_REPO, "website", "assets",
                               "ledger.json"), encoding="utf-8") as f:
            self.data = json.load(f)
        self.section = re.search(
            r'<section id="ledger".*?</section>', self.html, re.S).group(0)

    def test_page_fallback_rows_match_json(self):
        rows = _fallback_rows(self.html)
        self.assertEqual(len(rows), len(self.data["entries"]))
        by_seq = {e["seq"]: e for e in self.data["entries"]}
        for row in rows:
            want = by_seq[row["seq"]]
            self.assertEqual(row["issued"], _fmt_utc(want["issued_utc"]))
            self.assertEqual(row["channel"], want["channel"])
            self.assertEqual(row["model"], want["model"])
            self.assertEqual(row["tokens"], want["tokens"])
            self.assertEqual(row["cost_micro_usd"],
                             want["cost_micro_usd"])
            self.assertEqual(row["cumulative_micro_usd"],
                             want["cumulative_micro_usd"])
            self.assertEqual(row["usage_head"], want["usage_head"])
            self.assertEqual(row["signature"], want["signature"])
            self.assertEqual(row["checks"], "\u2713 sig \u00b7 \u2713 chain")
        # The stamp line carries the same totals.
        stamp = re.search(
            r'<p class="mono" id="ledgerStamp"[^>]*>(.*?)</p>',
            self.section, re.S).group(1)
        stamp = html_lib.unescape(stamp)
        self.assertIn("7 vouchers", stamp)
        self.assertIn("330 tokens", stamp)
        self.assertIn("7 \u00b5$ = 0.000007 USDC", stamp)
        self.assertIn("all 7 verified", stamp)

    def test_verify_block_and_script(self):
        # The copyable block checks every entry, not just the first.
        self.assertIn("all 7 vouchers verify", self.section)
        self.assertIn("SessionKey.verify", self.section)
        self.assertIn("usage_next", self.section)
        self.assertIn("canonical_message", self.section)
        self.assertIn("all 7 vouchers verify: True", self.section)
        # The copy button's text is the same one-liner, in the map.
        texts = re.search(
            r'var texts = \{(.*?)\n  \};', self.html, re.S).group(1)
        m = re.search(
            r'verifyledger: "(.*?)"(?=,\n    \w+:|$)',
            texts, re.S)
        self.assertIsNotNone(m, "verifyledger copy text missing")
        self.assertIn("all 7 vouchers verify", m.group(1))
        self.assertIn("usage_next", m.group(1))
        # The render script fetches the generated JSON.
        script = re.search(
            r'/\* ---------- The Ledger.*?\*/(.*?)\n  </script>',
            self.html, re.S).group(1)
        self.assertIn("assets/ledger.json", script)
        self.assertIn("ledgerBody", script)
        self.assertIn("ledgerStamp", script)

    def test_honest_negatives_present(self):
        # All seven were signed in six minutes on Nov 7 — and
        # nothing since; the page says so, with the gap in weeks.
        self.assertIn("six minutes on Nov 7, 2026", self.section)
        self.assertIn("nothing since", self.section)
        self.assertIn("three weeks", self.section)
        # The whole pot is $0.000007 and nothing has settled.
        self.assertIn("0.000007 USDC", self.section)
        self.assertIn("no program to settle with", self.section)
        self.assertIn("nothing has been paid to anyone", self.section)
        # Demo answers are free and never touch the ledger.
        self.assertIn("never touch the ledger", self.section)
        # Entry 6's reset is printed, not smoothed over.
        self.assertIn("resets to 1", self.section)
        # The masking is explained, not hidden.
        self.assertIn("masked", self.section)


if __name__ == "__main__":
    unittest.main()
