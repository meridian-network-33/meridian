"""Solana-first homepage: proof work leads, earlier work archived."""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPO_PAGE = (ROOT / "website" / "index.html").read_text(encoding="utf-8")
LIVE_PAGE = (ROOT / "website" / "live" / "index.html").read_text(
    encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")


class SolanaSiteTest(unittest.TestCase):
    def test_solana_leads_both_pages(self):
        for page in (REPO_PAGE, LIVE_PAGE):
            self.assertIn("receipt for a deployed Solana program", page)
            self.assertLess(page.index('id="solana"'),
                            page.index('id="proof"'))
            self.assertLess(page.index('id="proof"'),
                            page.index('id="archive"'))
            self.assertLess(page.index('id="archive"'),
                            page.index('id="brainteam"'))

    def test_status_labels_present(self):
        for page in (REPO_PAGE, LIVE_PAGE):
            for label in ("Live in repo", "Live read", "Partial",
                          "Queued", "not an audit"):
                self.assertIn(label, page)

    def test_solana_surfaces_named(self):
        for page in (REPO_PAGE, LIVE_PAGE):
            for term in ("Proof seat", "invariant", "Differential",
                          "bytecode", "Quantum", "quorum",
                          "voucher"):
                self.assertIn(term.lower(), page.lower())

    def test_no_personal_info(self):
        for page in (REPO_PAGE, LIVE_PAGE, README):
            leaks = ("Jero" + "nimo", "Lheu" + "reux",
                     "381" + "19", "Field" + "stone")
            for leak in leaks:
                self.assertNotIn(leak, page)

    def test_readme_leads_with_solana(self):
        self.assertTrue(README.startswith(
            "# Meridian — receipt for a deployed Solana program"))
        self.assertLess(README.index("Proof seat"),
                        README.index("Earlier Brain"))


if __name__ == "__main__":
    unittest.main()
