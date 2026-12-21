"""Split the inline scripts (Day 19, queue item 18).

All 15 inline <script> blocks moved to website/assets/js/*.js, in the
same order and at the same points in the page, so the Content Security
Policy can drop script-src 'unsafe-inline' -- the browser now refuses
to run any script that is not a file this site itself serves. The
live simplified page got the same treatment (6 blocks). Honest
negative, kept in the test so it stays true on purpose: style-src
still allows 'unsafe-inline' because the pages use inline style
attributes; that is a styling risk, not a code-execution one.
"""
import json
import os
import re
import subprocess
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
_LIVE = os.path.expanduser("~/workspace/ts-spaces/brain-team/index.html")


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class TestSplitInlineScripts(unittest.TestCase):
    def setUp(self):
        self.html = _read(os.path.join(_REPO, "website", "index.html"))
        self.srcs = re.findall(r'<script src="(assets/js/[^"]+)"></script>',
                               self.html)

    def test_no_inline_script_blocks_or_handlers(self):
        tags = re.findall(r"<script[^>]*>", self.html)
        self.assertEqual(len(tags), 16)
        for tag in tags:
            self.assertIn('src="assets/js/', tag)
        self.assertNotRegex(self.html, r"\son[a-z]+=\"")

    def test_scripts_exist_in_order_and_parse(self):
        # Wallet (08) moved up with the Solana-first sections; every
        # other script keeps its original section position.
        self.assertEqual([os.path.basename(s)[:2] for s in self.srcs],
                         ["08"] + ["%02d" % n for n in range(1, 8)] +
                         ["%02d" % n for n in range(9, 17)])
        for src in self.srcs:
            path = os.path.join(_REPO, "website", src)
            self.assertTrue(os.path.getsize(path) > 0, src)
            out = subprocess.run(["node", "--check", path],
                                 capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, src + out.stderr)

    def test_csp_script_src_has_no_unsafe_inline(self):
        cfg = json.loads(_read(os.path.join(_REPO, "website",
                                            "vercel.json")))
        headers = {h["key"]: h["value"]
                   for h in cfg["headers"][0]["headers"]}
        csp = headers["Content-Security-Policy"]
        script_src = re.search(r"script-src ([^;]+)", csp).group(1)
        self.assertEqual(script_src, "'self'")
        # the honest remainder: inline styles are still allowed
        self.assertIn("style-src 'self' 'unsafe-inline'", csp)

    def test_page_says_current_and_historical_test_counts(self):
        self.assertIn("142 / 142 passing", self.html)  # Day 21 entry
        self.assertIn("158 / 158 passing", self.html)
        self.assertIn("One hundred fifty-eight tests", self.html)

    def test_devlog_names_the_split_and_the_remainder(self):
        self.assertIn("Split the inline scripts", self.html)
        self.assertIn("style-src", self.html)

    def test_live_page_scripts_are_external_too(self):
        if not os.path.exists(_LIVE):
            self.skipTest("live page source not on this machine")
        live = _read(_LIVE)
        tags = re.findall(r"<script[^>]*>", live)
        self.assertEqual(len(tags), 7)
        for tag in tags:
            self.assertIn('src="assets/js/', tag)
        self.assertIn("This page can&rsquo;t run injected code", live)


if __name__ == "__main__":
    unittest.main()
