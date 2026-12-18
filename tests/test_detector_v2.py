"""Reseller detector v2 (Day 16, queue item 15).

The detector now reads the name before the answer: OpenRouter-style
catalog ids (vendor/model slugs, optional :free/:batch/:tee routing
suffix) and the openrouter.ai host are flagged live, before any
canary is sent. Grounded in a live check Dec 18, 2026: OpenRouter's
public catalog listed 472 models and every id was a vendor/model
slug; its chat endpoint without a key answered 401. The flag is a
warning, not proof -- the page must keep saying so.
"""
import json
import re
import subprocess
import unittest
from pathlib import Path

PAGE = (Path(__file__).resolve().parent.parent
        / "website" / "index.html").read_text(encoding="utf-8")


def detector_fn():
    m = re.search(r"function resellerFlags\(base, model\)\{.*?\n  \}\n",
                  PAGE, re.S)
    assert m, "resellerFlags not found on page"
    return m.group(0)


def run_flags(cases):
    js = detector_fn() + (
        "var cases=%s;console.log(JSON.stringify(cases.map("
        "function(c){return resellerFlags(c[0],c[1]);})));"
        % json.dumps(cases))
    out = subprocess.run(["node", "-e", js], capture_output=True,
                         text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


class TestDetectorV2(unittest.TestCase):
    def test_real_openrouter_ids_are_flagged(self):
        # ids read from the live catalog Dec 18, 2026
        flags = run_flags([
            ["https://openrouter.ai/api", "google/gemma-3-4b-it"],
            ["https://api.example.com",
             "meta-llama/llama-3.3-70b-instruct"],
            ["https://api.example.com", "scaledown/toolcall-fast:free"],
            ["https://api.example.com",
             "deepseek/deepseek-v4.1-flash-1214:batch"],
        ])
        self.assertTrue(all(f for f in flags))
        self.assertIn("openrouter.ai", flags[0][0])
        self.assertIn('vendor \u201cgoogle\u201d', flags[0][1])
        self.assertTrue(any(":free" in x for x in flags[2]))
        self.assertTrue(any(":batch" in x for x in flags[3]))

    def test_bare_registry_ids_raise_no_flag(self):
        flags = run_flags([
            ["https://api.example.com", "smollm2-360m"],
            ["http://127.0.0.1:8104", "qwen2.5-1.5b"],
            ["https://api.example.com", "llama-3-8b"],
        ])
        self.assertEqual(flags, [[], [], []])

    def test_host_flag_alone(self):
        flags = run_flags([["https://openrouter.ai", "smollm2-360m"]])
        self.assertEqual(len(flags[0]), 1)
        self.assertIn("reseller catalog", flags[0][0])

    def test_flags_show_live_before_submit(self):
        for hook in ('baseInput.addEventListener("input", refreshFlags)',
                     'otherInput.addEventListener("input", refreshFlags)',
                     'id="detFlags"'):
            self.assertIn(hook, PAGE)

    def test_flag_is_warning_not_proof(self):
        self.assertIn("A catalog-id flag is a warning, not a verdict",
                      PAGE)
        self.assertIn("472 model ids", PAGE)
        self.assertIn("the canary hash is the proof", PAGE)

    def test_unknown_catalog_id_gets_reseller_verdict(self):
        self.assertIn("Catalog id \\u2014 that's a reseller's shelf label",
                      PAGE)


if __name__ == "__main__":
    unittest.main()
