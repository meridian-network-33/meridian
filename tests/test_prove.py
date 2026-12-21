"""Tests for the "Prove any provider" section (website/index.html #prove).

The section prints terminal checks with real hashes, file names,
download URLs and ports. Every one of those values already lives
somewhere authoritative — the registry, the provider config, the
README — so these tests fail if the page ever drifts from them.

Run:  python -m unittest discover -s tests -v
No model, no network, no API keys needed.
"""

import json
import os
import re
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)

# The local build's SmolLM2 canary, observed Nov 24, 2026: same
# weights as the Registry, different llama.cpp build, different
# greedy completion. The page names it in the honest paragraph —
# if a future build changes it, the paragraph (and this test) must
# change with it.
LOCAL_SMOL_CANARY = (
    "aa3de67db008c4e1cff7f847b6b22bd1232ec6539de63ea0959a17ae497a1fe7")
DEMO_URL = "https://meridian-demo-3z7h.onrender.com"


def _read(relpath):
    with open(os.path.join(_REPO, relpath), encoding="utf-8") as f:
        return f.read()


def _prove_table(html):
    """The PROVE data table from the section's script block."""
    table = {}
    for model in ("smollm2-360m", "qwen2.5-0.5b", "qwen2.5-1.5b"):
        m = re.search(
            r'"' + re.escape(model) + r'": \{\s*'
            r'file: "([^"]+)",\s*'
            r'hf: "([^"]+)",\s*'
            r'weights: "([0-9a-f]{64})",\s*'
            r'canary: "([0-9a-f]{64})",\s*'
            r'port: (\d+)\s*\}',
            html)
        assert m is not None, f"PROVE entry for {model} not found"
        table[model] = {
            "file": m.group(1), "hf": m.group(2),
            "weights": m.group(3), "canary": m.group(4),
            "port": int(m.group(5)),
        }
    return table


def _registry_canaries(html):
    """Canary output hash per model, from the Registry section."""
    section = re.search(
        r'<section id="registry".*?</section>', html, re.S).group(0)
    out = {}
    for article in re.findall(
            r'<article class="provider">(.*?)</article>', section, re.S):
        model = re.search(r'<p class="model-id">([^<]+)</p>', article)
        canary = re.search(
            r'Canary output <b class="hash">([0-9a-f]{64})</b>', article)
        assert model and canary, "registry article missing model/canary"
        out[model.group(1)] = canary.group(1)
    return out


class TestProveSection(unittest.TestCase):
    def setUp(self):
        from page_source import read_page
        self.html = read_page()
        self.prove = _prove_table(self.html)

    def test_prove_weights_match_provider_registry(self):
        with open(os.path.join(_REPO, "router", "providers.json"),
                  encoding="utf-8") as f:
            entries = json.load(f)
        by_model = {}
        for e in entries:
            by_model.setdefault(e["model_id"], e["weights_sha256"])
        for model, p in self.prove.items():
            self.assertEqual(p["weights"], by_model[model],
                             f"weights hash for {model}")

    def test_prove_canary_matches_registry_section(self):
        canaries = _registry_canaries(self.html)
        for model, p in self.prove.items():
            self.assertEqual(p["canary"], canaries[model],
                             f"canary hash for {model}")

    def test_prove_downloads_match_readme(self):
        readme = _read("README.md")
        for model, p in self.prove.items():
            url = p["hf"]
            self.assertIn(url, readme,
                          f"download URL for {model} not in README")
            # The file the check downloads is the file the URL serves.
            self.assertTrue(url.split("/")[-1].startswith(
                p["file"].split("-instruct-")[0]),
                f"file name for {model}")

    def test_prove_ports_match_local_providers(self):
        start = _read("start.sh")
        for model, p in self.prove.items():
            m = re.search(
                r'--model models/' + re.escape(p["file"]) +
                r'[\s\S]{0,200}?--port (\d+)', start)
            self.assertIsNotNone(m, f"no start.sh port for {model}")
            self.assertEqual(int(m.group(1)), p["port"],
                             f"port for {model}")

    def test_static_fallback_blocks_agree_with_prove_data(self):
        # The no-JS fallback shows the SmolLM2 checks; it must say
        # exactly what the script renders for that model + target.
        smol = self.prove["smollm2-360m"]
        weights = re.search(
            r'<code id="proveWeightsCode">(.*?)</code>', self.html,
            re.S).group(1)
        for field in (smol["file"], smol["hf"], smol["weights"]):
            self.assertIn(field, weights)
        self.assertIn("sha256sum -c -", weights)
        canary = re.search(
            r'<code id="proveCanaryCode">(.*?)</code>', self.html,
            re.S).group(1)
        for field in (DEMO_URL, "/v1/demo/health", smol["canary"]):
            self.assertIn(field, canary)
        # The own-provider variant in the script names the same
        # fingerprint endpoint the provider actually serves.
        script = re.search(
            r'<script>\s*/\* Prove any provider.*?\*/(.*?)\n  </script>',
            self.html, re.S).group(1)
        self.assertIn("/v1/fingerprint", script)
        self.assertIn(str(smol["port"]), script)

    def test_honest_negative_names_the_build_difference(self):
        section = re.search(
            r'<section id="prove".*?</section>', self.html, re.S).group(0)
        # The observed local-build canary, dated, with the verdict
        # it forces: weights proven, build differs — not reseller.
        self.assertIn(LOCAL_SMOL_CANARY, section)
        self.assertIn("Nov 24, 2026", section)
        self.assertIn("build differs", section)
        self.assertIn("not", section.split("build differs")[1][:40])
        # The demo check is stated as the weaker of the two.
        self.assertIn("weaker", section)


if __name__ == "__main__":
    unittest.main()
