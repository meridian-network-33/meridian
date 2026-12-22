import unittest

from meridian.memory import ClaimGraph, extract_claims


class TestMemory(unittest.TestCase):
    def test_extracts_claims_with_citation(self):
        cs = extract_claims("a.md", "Meridian is a router. It is fast.")
        self.assertEqual(len(cs), 1)
        self.assertEqual(cs[0].entity, "Meridian")
        self.assertIn("Meridian is a router", cs[0].quote)
    def test_contradiction_flagged_with_both_pages(self):
        g = ClaimGraph()
        g.ingest("a.md", "Swarmcoin costs $35K.")
        g.ingest("b.md", "Swarmcoin costs $1.5K.")
        contra = g.contradictions()
        self.assertEqual(len(contra), 1)
        pages = {c["page"] for v in contra[0]["values"].values() for c in v}
        self.assertEqual(pages, {"a.md", "b.md"})
    def test_agreeing_numbers_do_not_flag(self):
        g = ClaimGraph()
        g.ingest("a.md", "Widget costs $35K.")
        g.ingest("b.md", "Widget costs $35000.")
        self.assertEqual(g.contradictions(), [])
    def test_entity_graph_and_lint(self):
        g = ClaimGraph()
        g.ingest("a.md", "Meridian runs on Solana. Meridian is a router.")
        self.assertIn("Meridian", g.entities())
        self.assertTrue(g.lint()["ok"])
        g.ingest("b.md", "Meridian runs on Ethereum.")
        self.assertFalse(g.lint()["ok"])

if __name__ == "__main__":
    unittest.main()
