"""Tests for the #brainteam section (Day 14) and mobile polish.

Day 14 merges the Second Brain and the Coding Team into Meridian as
one product with three lanes (local Ollama, claim-your-own free keys,
Meridian vouchers in SOL/USDC) and ships queue item 13, mobile
polish. These tests fail if the lanes, the six-seat loop, the
free-key numbers, the honest negatives, or the mobile rules drift
off the page, or if owner personal info ever appears on it.

Run:  python -m unittest discover -s tests -v
No model, no network, no API keys needed.
"""

import os
import re
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)


def _page():
    with open(os.path.join(_REPO, "website", "index.html"),
              encoding="utf-8") as fh:
        return fh.read()


def _section(page):
    start = page.index('id="brainteam"')
    end = page.index('id="run"', start)
    return page[start:end]


class BrainTeamTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = _page()
        cls.section = _section(cls.page)

    def test_three_lanes_priced_side_by_side(self):
        for lane in ("Lane 1", "Lane 2", "Lane 3",
                     "local Ollama $0", "your free key $0",
                     "Meridian voucher", "SOL/USDC", "no token"):
            self.assertIn(lane, self.section)
        # nav and footer both reach the section
        self.assertGreaterEqual(
            self.page.count('href="#brainteam"'), 2)

    def test_coding_team_six_seats_in_order(self):
        seats = ["plan", "code", "tune", "research", "words",
                 "merge/review"]
        positions = [self.section.index(seat) for seat in seats]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("six seats", self.section)
        self.assertIn("worktree", self.section)

    def test_free_key_claim_numbers_stated(self):
        self.assertIn("Malibu (1M tokens/day)", self.section)
        self.assertIn("Inferway (up to 2M/day)", self.section)
        self.assertIn("held in the tab only", self.section)
        self.assertIn("Qwen2.5-1.5B", self.section)

    def test_honest_negatives_stated(self):
        for negative in (
                "settlement program still does not exist",
                "nothing has been paid to anyone",
                "small and slow",
                "third-party free tiers",
                "same seven vouchers from Nov 7"):
            self.assertIn(negative, self.page)

    def test_mobile_polish_rules_present(self):
        css = self.page[self.page.index("<style"):
                        self.page.index("</style>")]
        self.assertIn("mobile polish (queue 13)", css)
        self.assertIn("-webkit-overflow-scrolling:touch", css)
        self.assertRegex(css, r"table\.arena\{min-width:640px")
        self.assertRegex(css, r"\.calc\{padding:20px 16px\}")
        self.assertRegex(css, r"\.nav-links\{overflow-x:auto")

    def test_no_owner_personal_info_on_the_page(self):
        for leak in ("Jeronimo", "Lheureux", "38119", "Memphis",
                     "Fieldstone"):
            self.assertNotIn(leak, self.page)


if __name__ == "__main__":
    unittest.main()
