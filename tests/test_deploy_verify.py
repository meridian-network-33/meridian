"""Deploy-to-Render now verifies (Day 17, queue item 16).

After a one-click deploy, the deploy card asks the new backend's
/v1/demo/health and checks every reported model: verified, and its
canary fingerprint equal to the Registry hash. Grounded in the live
public demo read Dec 19, 2026: ok true, smollm2-360m verified,
canary 612b0f64... matching the Registry. Health is self-reported --
the page must keep saying the #prove fingerprint check is stronger.
"""
import json
import re
import subprocess
import unittest
from pathlib import Path

PAGE = (Path(__file__).resolve().parent.parent
        / "website" / "index.html").read_text(encoding="utf-8")

SMOLLM_CANARY = ("612b0f64883eca3bfe62f3a52010eb36e7441567f5317"
                 "b00711731a347336f6b")


def run_js(expr):
    m = re.search(r"var REGISTRY_CANARY=\{.*?\n  \};", PAGE, re.S)
    assert m, "REGISTRY_CANARY not found"
    fns = []
    for name in ("deployHealthUrl", "deployVerdict"):
        fm = re.search(r"function %s\(.*?\)\{.*?\n  \}\n" % name,
                       PAGE, re.S)
        assert fm, name + " not found"
        fns.append(fm.group(0))
    js = m.group(0) + "\n" + "\n".join(fns) + (
        "\nconsole.log(JSON.stringify(%s));" % expr)
    out = subprocess.run(["node", "-e", js], capture_output=True,
                         text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


class TestDeployVerify(unittest.TestCase):
    def test_health_url_normalization(self):
        urls = run_js(
            "[deployHealthUrl('https://x.onrender.com/'),"
            "deployHealthUrl('x.onrender.com'),"
            "deployHealthUrl('https://x.onrender.com/v1/demo/health'),"
            "deployHealthUrl('  ')]")
        self.assertEqual(urls, [
            "https://x.onrender.com/v1/demo/health",
            "https://x.onrender.com/v1/demo/health",
            "https://x.onrender.com/v1/demo/health",
            "",
        ])

    def test_real_demo_health_passes(self):
        # shape read live from the public demo Dec 19, 2026
        health = {"ok": True, "models": [{
            "model_id": "smollm2-360m", "verified": True,
            "weights_sha256": "48ab3034d0dd401f",
            "canary_expected_output_sha256": SMOLLM_CANARY,
            "price_in": 100, "price_out": 250}],
            "requests_served": 0}
        v = run_js("deployVerdict(%s)" % json.dumps(health))
        self.assertTrue(v["ok"])
        self.assertIn("PASS", v["lines"][0])
        self.assertIn("612b0f64883eca3b", v["lines"][1])

    def test_unverified_model_fails(self):
        health = {"ok": True, "models": [{
            "model_id": "smollm2-360m", "verified": False,
            "canary_expected_output_sha256": SMOLLM_CANARY}]}
        v = run_js("deployVerdict(%s)" % json.dumps(health))
        self.assertFalse(v["ok"])
        self.assertIn("NOT verified", v["lines"][1])

    def test_canary_mismatch_fails_with_build_note(self):
        health = {"ok": True, "models": [{
            "model_id": "smollm2-360m", "verified": True,
            "canary_expected_output_sha256": "aa3de67d" + "0" * 56}]}
        v = run_js("deployVerdict(%s)" % json.dumps(health))
        self.assertFalse(v["ok"])
        self.assertIn("different build or different weights",
                      v["lines"][1])

    def test_unregistered_model_cannot_pass(self):
        health = {"ok": True, "models": [{
            "model_id": "someone-elses-model", "verified": True,
            "canary_expected_output_sha256": SMOLLM_CANARY}]}
        v = run_js("deployVerdict(%s)" % json.dumps(health))
        self.assertFalse(v["ok"])
        self.assertIn("not in the Registry", v["lines"][1])

    def test_card_wiring_and_honest_limits(self):
        self.assertIn('id="deployVerifyBtn"', PAGE)
        self.assertIn('id="deployUrlIn"', PAGE)
        self.assertIn("health is the backend reporting on itself",
                      PAGE)
        self.assertIn("Slow is not down", PAGE)
        self.assertIn("110 / 110 passing", PAGE)


if __name__ == "__main__":
    unittest.main()
