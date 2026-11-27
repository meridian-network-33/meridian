"""Tests for the #trial section — Oracle's Trial, harder.

Six rounds now, not three: a right pick in a row builds a streak, a
wrong pick breaks it, the best streak is kept in this browser's
localStorage, and the score to beat is the Oracle's mark: 5 of 6.
These tests fail if the page ever drifts from the rounds, the
morning's live demo read, the streak bookkeeping, or the mark.

Run:  python -m unittest discover -s tests -v
No model, no network, no API keys needed.
"""

import os
import re
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)

# The three new cached answers, verified live from the demo backend
# this morning, Nov 27, 2026 ~08:37-08:40 CST — each answered with
# the Registry fingerprint 612b0f64... and gates all true, at
# temperature 0 (greedy), max_tokens 16, exactly as the trial asks.
# The first three were verified the same way when the trial shipped.
LIVE_VERIFIED = {
    "What is the capital of France? Answer in one word.": "Paris",
    "What is the capital of Japan? Answer in one word.": "Tokyo",
    "What color is the sky on a clear day? Answer in one word.": "Blue",
    "What is the capital of Canada? Answer in one word.": "Ottawa",
    "What is the largest planet in our solar system? Answer in one word.": "Jupiter",
    "What is the chemical symbol for gold? Answer in one word.": "Au",
}

_ROUND_RE = re.compile(
    r'\{\s*q: "([^"]*)",\s*cached: "([^"]*)",\s*'
    r'fake: "([^"]*)",\s*note: "([^"]*)"\s*\}')


def _rounds(html):
    script = re.search(
        r'/\* ---------- Oracle\'s Trial.*?\*/(.*?)\n  </script>',
        html, re.S).group(1)
    rounds = [{
        "q": m.group(1), "cached": m.group(2),
        "fake": m.group(3), "note": m.group(4),
    } for m in _ROUND_RE.finditer(script)]
    return script, rounds


class TestTrialSection(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(_REPO, "website", "index.html"),
                  encoding="utf-8") as f:
            self.html = f.read()
        self.section = re.search(
            r'<section id="trial".*?</section>', self.html, re.S).group(0)
        self.script, self.rounds = _rounds(self.html)

    def test_six_rounds_each_with_question_cached_fake_and_note(self):
        self.assertEqual(len(self.rounds), 6)
        for r in self.rounds:
            self.assertTrue(r["q"].endswith("Answer in one word."))
            self.assertTrue(r["cached"])
            self.assertTrue(r["fake"])
            self.assertNotEqual(r["cached"], r["fake"])
            # The note explains why the fake is wrong, never empty.
            self.assertTrue(len(r["note"]) > 20)
        # No question repeats, and no cached answer repeats a fake.
        self.assertEqual(len({r["q"] for r in self.rounds}), 6)
        fakes = {r["fake"] for r in self.rounds}
        cached = {r["cached"] for r in self.rounds}
        self.assertFalse(cached & fakes)

    def test_new_cached_answers_match_live_demo_read(self):
        by_q = {r["q"]: r["cached"] for r in self.rounds}
        self.assertEqual(by_q, LIVE_VERIFIED)
        # The three new rounds are the last three, in order.
        self.assertEqual(
            [r["cached"] for r in self.rounds[3:]],
            ["Ottawa", "Jupiter", "Au"])

    def test_score_line_shows_streak_best_and_mark(self):
        # The Oracle's mark is a named constant, 5 of 6 — not a
        # magic number buried in the final screen.
        self.assertIn("var ORACLE_MARK = 5;", self.script)
        self.assertIn("var TOTAL_ROUNDS = ROUNDS.length;", self.script)
        self.assertIn("var BEST_KEY = \"meridian-trial-best-streak\";",
                      self.script)
        score_fn = re.search(
            r'function updateScore\(\)\{(.*?)\n  \}', self.script,
            re.S).group(1)
        self.assertIn('"Score: " + score + " / " + TOTAL_ROUNDS', score_fn)
        self.assertIn('" \\u00B7 Streak: " + streak', score_fn)
        self.assertIn('" \\u00B7 Best: " + bestStreak', score_fn)
        self.assertIn('" \\u00B7 Round "', score_fn)
        # The static line a no-JS visitor reads says the same thing.
        self.assertIn(
            'Score: 0 / 6 &middot; Streak: 0 &middot; Best: 0 '
            '&middot; Round 1 of 6', self.section)

    def test_best_streak_persisted_in_localstorage(self):
        # Loaded at startup, saved only when beaten, and guarded so
        # a browser that blocks storage never breaks the game.
        self.assertIn("localStorage.getItem(BEST_KEY)", self.script)
        self.assertIn("localStorage.setItem(BEST_KEY", self.script)
        self.assertIn("try {", self.script)
        pick_fn = re.search(
            r'function pick\(side\)\{(.*?)\n  \}', self.script,
            re.S).group(1)
        self.assertIn("streak++;", pick_fn)
        self.assertIn("if (streak > bestStreak)", pick_fn)
        self.assertIn("saveBest();", pick_fn)
        # A wrong pick breaks the streak — it does not just stop it.
        self.assertIn("} else {\n      streak = 0;\n    }", pick_fn)
        # A new game resets the run's streak, never the stored best.
        self.assertIn("streak = 0;", self.script)

    def test_final_beats_oracles_mark_at_five_of_six(self):
        final_fn = re.search(
            r'function showFinal\(\)\{(.*?)\n  \}', self.script,
            re.S).group(1)
        self.assertIn("score >= ORACLE_MARK", final_fn)
        self.assertIn("beat the Oracle's mark", final_fn)
        self.assertIn("ORACLE_MARK + \" / \" + TOTAL_ROUNDS", final_fn)
        # One short gets its own line; below that, the reseller won.
        self.assertIn("score === ORACLE_MARK - 1", final_fn)
        self.assertIn("One short of the Oracle's mark", final_fn)
        self.assertIn("the reseller won this round", final_fn)
        # The final screen reports the best streak, and says where
        # it lives — the honest negative about the storage.
        self.assertIn("Best streak: \" + bestStreak", final_fn)
        self.assertIn("kept in this browser", final_fn)

    def test_heading_and_intro_name_six_rounds_and_the_mark(self):
        self.assertIn("Spot the real model. Six rounds.", self.section)
        self.assertIn("the Oracle&rsquo;s mark to beat is 5 of 6",
                      self.section)
        self.assertIn("A right pick in a row builds your streak",
                      self.section)
        self.assertIn("a wrong one breaks it", self.section)
        self.assertIn("Your best streak is remembered in this browser",
                      self.section)


if __name__ == "__main__":
    unittest.main()
