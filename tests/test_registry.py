"""Tests for the third registry model (qwen2.5-1.5b, Day 11).

The Registry, the Shrines, the calculator, the Prove checks and the
reseller detector all carry the same model list, weights hashes,
canary hashes, prices and ports. Every one of those values lives
somewhere authoritative — router/providers.json, the model file on
disk, the README — so these tests fail if the page ever drifts from
them.

The model files are git-ignored and not downloaded in CI, so the
on-disk hash check skips when a file is absent; it still runs on any
machine that actually has the weights.

Run:  python -m unittest discover -s tests -v
No model, no network, no API keys needed.
"""

import glob
import hashlib
import json
import os
import re
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)

# The new model's canary, produced Nov 26, 2026 by running the
# registered weights locally (greedy, temperature 0, max 8 tokens):
# the manifest and a live POST /v1/fingerprint call agreed exactly.
QWEN15_CANARY_OUTPUT = " Canberra. The capital of Canada is Ottawa"
QWEN15_CANARY_SHA256 = (
    "1f05f4149f14be4745dbfb131679743aa8a375f233efae1a16ddb190206ad858")

_ONES = ["", "one", "two", "three", "four", "five", "six", "seven",
         "eight", "nine"]


def _words(n):
    """Forty-eight style: the number as the page spells it."""
    if n >= 100:
        hundreds, rest = divmod(n, 100)
        head = _ONES[hundreds] + " hundred"
        return head + (" " + _words(rest) if rest else "")
    if n < 10:
        return _ONES[n]
    if n < 20:
        return {10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen",
                14: "fourteen", 15: "fifteen", 16: "sixteen",
                17: "seventeen", 18: "eighteen", 19: "nineteen"}[n]
    tens, ones = divmod(n, 10)
    word = {1: "ten", 2: "twenty", 3: "thirty", 4: "forty",
            5: "fifty", 6: "sixty", 7: "seventy", 8: "eighty",
            9: "ninety"}[tens]
    return word + ("-" + _ONES[ones] if ones else "")


def _read(relpath):
    with open(os.path.join(_REPO, relpath), encoding="utf-8") as f:
        return f.read()


def _providers():
    with open(os.path.join(_REPO, "router", "providers.json"),
              encoding="utf-8") as f:
        return json.load(f)


def _registry_articles(html):
    """One dict per Registry card: model, channel, prices, hashes."""
    section = re.search(
        r'<section id="registry".*?</section>', html, re.S).group(0)
    out = []
    for article in re.findall(
            r'<article class="provider">(.*?)</article>', section, re.S):
        model = re.search(r'<p class="model-id">([^<]+)</p>', article)
        channel = re.search(r'Channel <b>([^<]+)</b>', article)
        pin = re.search(r'Price in <b>(\d+)', article)
        pout = re.search(r'Price out <b>(\d+)', article)
        weights = re.search(
            r'SHA-256 <b class="hash">([0-9a-f]{64})</b>', article)
        canary = re.search(
            r'Canary output <b class="hash">([0-9a-f]{64})</b>', article)
        assert model and channel and pin and pout and weights and canary, (
            "registry article missing a field")
        out.append({
            "model": model.group(1), "channel": channel.group(1),
            "price_in": int(pin.group(1)),
            "price_out": int(pout.group(1)),
            "weights": weights.group(1), "canary": canary.group(1),
            "raw": article,
        })
    return out


def _prove_table(html):
    """The PROVE data table: model -> file, hf URL, hashes, port."""
    table = {}
    for m in re.finditer(
            r'"([^"]+)": \{\s*'
            r'file: "([^"]+)",\s*'
            r'hf: "([^"]+)",\s*'
            r'weights: "([0-9a-f]{64})",\s*'
            r'canary: "([0-9a-f]{64})",\s*'
            r'port: (\d+)\s*\}', html):
        table[m.group(1)] = {
            "file": m.group(2), "hf": m.group(3),
            "weights": m.group(4), "canary": m.group(5),
            "port": int(m.group(6)),
        }
    return table


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class TestThirdModelRegistry(unittest.TestCase):
    def setUp(self):
        from page_source import read_page
        self.html = read_page()
        self.entries = _providers()
        self.registry = _registry_articles(self.html)

    def test_registry_lists_every_model(self):
        # Three models — one card per model, not per channel: the
        # SmolLM2 card carries both of its channels. The card's
        # weights hash is the registry's word on the model, and every
        # channel and price for that model is printed on the card.
        self.assertEqual(len(self.entries), 4)
        self.assertEqual(len(self.registry), 3)
        self.assertEqual(
            {c["model"] for c in self.registry},
            {e["model_id"] for e in self.entries})
        for card in self.registry:
            entries = [e for e in self.entries
                       if e["model_id"] == card["model"]]
            self.assertEqual(card["weights"],
                             entries[0]["weights_sha256"])
            for e in entries:
                self.assertIn(e["channel_id"], card["raw"])
                self.assertIn(str(e["price_in"]), card["raw"])
                self.assertIn(str(e["price_out"]), card["raw"])

    def test_registry_canary_is_the_observed_output(self):
        # The 1.5B canary hash is the SHA-256 of the completion the
        # weights actually produced, not a number typed by hand.
        self.assertEqual(
            hashlib.sha256(
                QWEN15_CANARY_OUTPUT.encode("utf-8")).hexdigest(),
            QWEN15_CANARY_SHA256)
        card = next(c for c in self.registry
                    if c["model"] == "qwen2.5-1.5b")
        self.assertEqual(card["canary"], QWEN15_CANARY_SHA256)
        self.assertIn(QWEN15_CANARY_OUTPUT.strip(), self.html)

    def test_model_files_on_disk_hash_to_the_registry(self):
        # Skips in CI, where the git-ignored GGUFs are absent.
        files = sorted(glob.glob(
            os.path.join(_REPO, "models", "*.gguf")))
        if not files:
            self.skipTest("no model files on disk")
        hashes = {e["weights_sha256"] for e in self.entries}
        for path in files:
            self.assertIn(_sha256_file(path), hashes,
                          f"unexpected weights file: {path}")

    def test_calculator_providers_match_registry(self):
        m = re.search(
            r'var providers = \[(.*?)\];', self.html, re.S)
        calc = []
        for name, shrine, pin, pout in re.findall(
                r'\{ name: "([^"]+)", shrine: "([^"]+)", '
                r'pin: (\d+), pout: (\d+) \}', m.group(1)):
            calc.append({"model": name, "shrine": shrine,
                         "pin": int(pin), "pout": int(pout)})
        self.assertEqual(len(calc), len(self.entries))
        # Calculator rows are per channel (SmolLM2 has two), so
        # match each row to its channel by the port in its shrine.
        by_port = {e["url"].rsplit(":", 1)[1]: e for e in self.entries}
        for row in calc:
            port = re.search(r":(\d+)", row["shrine"]).group(1)
            e = by_port[port]
            self.assertEqual(row["model"], e["model_id"])
            self.assertEqual(row["pin"], e["price_in"])
            self.assertEqual(row["pout"], e["price_out"])
        # The new model has a toggle button, so the scales can pick it.
        self.assertIn('id="modelQwen15"', self.html)
        self.assertIn('setModel("qwen2.5-1.5b")', self.html)

    def test_detector_knows_all_registry_models(self):
        models = re.search(
            r'var KNOWN_MODELS = \[(.*?)\];', self.html).group(1)
        known = re.findall(r'"([^"]+)"', models)
        hashes = re.search(
            r'var KNOWN_CANARY_HASHES = \{(.*?)\};', self.html,
            re.S).group(1)
        known_hashes = dict(re.findall(
            r'"([^"]+)": "([0-9a-f]{64})"', hashes))
        for card in self.registry:
            self.assertIn(card["model"], known)
            self.assertEqual(known_hashes[card["model"]],
                             card["canary"],
                             f"detector hash for {card['model']}")
        self.assertIn('<option value="qwen2.5-1.5b">', self.html)

    def test_start_sh_starts_every_channel(self):
        start = _read("start.sh")
        prove = _prove_table(self.html)
        for e in self.entries:
            model = e["model_id"]
            m = re.search(
                r'--model models/' + re.escape(prove[model]["file"]) +
                r'[\s\S]{0,200}?--model-id ' + re.escape(model) +
                r' --port ' + str(e["url"].rsplit(":", 1)[1]) +
                r' --price-in ' + str(e["price_in"]) +
                r' --price-out ' + str(e["price_out"]), start)
            self.assertIsNotNone(
                m, f"no start.sh block for {e['channel_id']}")

    def test_page_test_counts_match_the_suite(self):
        # The page states the suite size in three places; all three
        # must equal the number of test methods actually in tests/.
        total = 0
        for path in glob.glob(os.path.join(_REPO, "tests", "test_*.py")):
            with open(path, encoding="utf-8") as f:
                total += len(re.findall(r'^\s*def (test_\w+)\(', f.read(),
                                        re.M))
        m = re.search(r'<span class="g">(\d+) / (\d+) passing</span>',
                      self.html)
        self.assertIsNotNone(m, "run-it test count not found")
        self.assertEqual((int(m.group(1)), int(m.group(2))),
                         (total, total))
        spelled = _words(total)
        self.assertIn(spelled.capitalize() + " tests", self.html)
        self.assertIn(spelled + " tests", self.html)


if __name__ == "__main__":
    unittest.main()
