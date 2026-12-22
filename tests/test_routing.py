import unittest

from meridian.evals import load_fixtures, quality_by_seat, score_output
from meridian.routing import Candidate, route

FREE = Candidate("local", "qwen2.5-1.5b", 0, 0, 0.45, 3000)
BIG = Candidate("malibu", "glm-uncensored", 200_000, 600_000, 0.85, 1500)
MID = Candidate("inferway", "qwen-35b", 100_000, 300_000, 0.75, 1200)

class TestRouting(unittest.TestCase):
    def test_plan_picks_quality_words_picks_cheap(self):
        self.assertEqual(route("plan", [FREE, BIG, MID]).model, "glm-uncensored")
        self.assertEqual(route("words", [FREE, BIG, MID]).model, "qwen2.5-1.5b")
    def test_reviewer_excludes_coder_model(self):
        d = route("review", [FREE, BIG, MID], exclude_models=("glm-uncensored",))
        self.assertNotEqual(d.model, "glm-uncensored")
        self.assertTrue(any("excluded" in r for r in d.reasons))
    def test_budget_cap(self):
        d = route("code", [FREE, BIG], max_cost_micro_usd=0)
        self.assertEqual(d.provider, "local")
    def test_unknown_seat_and_empty_pool(self):
        with self.assertRaises(ValueError):
            route("nope", [FREE])
        with self.assertRaises(ValueError):
            route("plan", [])
    def test_decision_logs_alternatives(self):
        d = route("code", [FREE, BIG, MID])
        self.assertEqual(len(d.alternatives), 2)
        self.assertIn("glm-uncensored", d.to_json())
    def test_seat_quality_override(self):
        c = Candidate("x", "m", 0, 0, 0.1, 100, {"plan": 0.99})
        self.assertEqual(route("plan", [c, BIG]).model, "m")

class TestEvals(unittest.TestCase):
    def test_fixtures_load_and_score(self):
        fx = load_fixtures("evals")
        self.assertEqual(len(fx), 6)
        good = {"plan-1": "Step 1: schema. Step 2: auth.",
                "code-1": "def add(a, b):\n    return a + b",
                "review-1": '{"verdict": "ok", "issues": []}',
                "words-1": "Short summary.",
                "research-1": "It says X [docs/auth.md].",
                "tune-1": "The loop takes 420ms."}
        q = quality_by_seat(fx, good)
        self.assertTrue(all(v == 1.0 for v in q.values()), q)
    def test_bad_output_scores_low(self):
        fx = load_fixtures("evals")[0]
        self.assertLess(score_output(fx, "nope")["score"], 1.0)

if __name__ == "__main__":
    unittest.main()
