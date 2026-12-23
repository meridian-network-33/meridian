"""Tests for queue item 14 (Day 15): Akash and io.net join the Arena.

The comparison must stay honest in both directions: the two GPU
networks rent real H100s Meridian cannot match, and neither proves
the weights that answered. The live, simplified page carries the
same comparison in plain words as section 06.

Run:  python -m unittest discover -s tests -v
No model, no network, no API keys needed.
"""

import os
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


class ArenaGrowsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = _read(os.path.join(_REPO, "website", "index.html"))
        start = cls.page.index('id="arena"')
        end = cls.page.index('id="stamps"', start)
        cls.arena = cls.page[start:end]

    def test_seven_columns_in_order(self):
        self.assertIn("Seven ways to buy an answer", self.arena)
        heads = ["Meridian", "Orrery", "Kuzco", "Nosana", "Akash",
                 "io.net", "OpenRouter"]
        positions = [self.arena.index(
            f'<th scope="col">{h}</th>') for h in heads]
        self.assertEqual(positions, sorted(positions))
        # every body row carries all seven cells plus its row header
        for row in self.arena.split("<tr>")[2:]:
            self.assertEqual(row.count("<td"), 7, row[:80])

    def test_akash_cells_are_the_checked_facts(self):
        for fact in ("Reverse-auction cloud", "ACT escrow",
                     "burn AKT to mint ACT", "non-transferable",
                     "H100 median ~$2.56/hr (Nov 10, 2026 check)"):
            self.assertIn(fact, self.arena)

    def test_ionet_cells_are_the_checked_facts(self):
        for fact in ("IO Intelligence", "at least 200 IO per GPU",
                     "paid in IO", "$2.10&ndash;$3.50/hr",
                     "card top-ups cost extra"):
            self.assertIn(fact, self.arena)

    def test_honest_negatives_and_sources(self):
        self.assertIn("real GPU fleets Akash and io.net rent",
                      self.arena)
        self.assertIn("smallest models on the table", self.arena)
        self.assertEqual(
            self.arena.count("no weight proof"), 4)  # Kuzco..io.net
        for url in ("akash.network/docs/learn/core-concepts/"
                    "deployments/",
                    "akash.network/roadmap/aep-76/",
                    "io.net/docs/guides/staking/io-staking",
                    "io.net/docs/guides/payment/"
                    "io-intelligence-payments"):
            self.assertIn(url, self.arena)
        self.assertIn("checked Dec 17, 2026", self.arena)

    def test_live_page_plain_words_section(self):
        path = os.path.expanduser(
            "~/workspace/ts-spaces/brain-team/index.html")
        if not os.path.exists(path):
            self.skipTest("live page source not on this machine")
        live = _read(path)
        self.assertIn('id="compare"', live)
        self.assertIn("Why not just rent a GPU?", live)
        for fact in ("Akash", "io.net", "200 IO", "burning their AKT",
                     "does not prove which model",
                     "small and slow next to a rented H100"):
            self.assertIn(fact, live)
        # the simplified page keeps the owner's wording rule
        self.assertNotIn("no token", live.lower())


if __name__ == "__main__":
    unittest.main()
