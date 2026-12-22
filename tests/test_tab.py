import unittest

from meridian.tab import Tab, TabError


class TestTab(unittest.TestCase):
    def setUp(self):
        self.tab = Tab(provider="prov-a", deposit_micro_usd=10_000)
    def test_charge_and_receipt_verifies(self):
        r = self.tab.charge("qwen2.5-1.5b", 250, 100, 50)
        self.assertTrue(r.verify())
        self.assertEqual(self.tab.remaining_micro_usd, 9_750)
    def test_insufficient_balance_rejected(self):
        with self.assertRaises(TabError):
            self.tab.charge("m", 10_001)
    def test_settle_pays_once_replay_pays_zero(self):
        r1 = self.tab.charge("m", 100)
        r2 = self.tab.charge("m", 150)
        self.assertEqual(self.tab.settle(r2), 250)
        self.assertEqual(self.tab.settle(r2), 0)   # replay
        self.assertEqual(self.tab.settle(r1), 0)   # older receipt
    def test_forged_receipt_rejected(self):
        r = self.tab.charge("m", 100)
        r.cost_micro_usd = 9_999
        with self.assertRaises(TabError):
            self.tab.settle(r)
    def test_foreign_tab_receipt_rejected(self):
        other = Tab(provider="prov-b", deposit_micro_usd=10_000)
        r = other.charge("m", 100)
        with self.assertRaises(TabError):
            self.tab.settle(r)
    def test_refund_and_close(self):
        self.tab.charge("m", 400)
        self.assertEqual(self.tab.refund(), 9_600)
        self.assertEqual(self.tab.refund(), 0)
        with self.assertRaises(TabError):
            self.tab.charge("m", 1)
        self.assertEqual(self.tab.payout_due_micro_usd(), 400)
    def test_audit_catches_tampering(self):
        self.tab.charge("m", 100)
        self.tab.charge("m", 100)
        self.assertTrue(self.tab.audit()["ok"])
        self.tab.receipts[0].cost_micro_usd = 1
        self.assertFalse(self.tab.audit()["ok"])
    def test_chain_binds_history(self):
        a = Tab(provider="p", deposit_micro_usd=1000)
        b = Tab(provider="p", deposit_micro_usd=1000)
        ra = a.charge("m", 100)
        rb = b.charge("m", 100)
        self.assertNotEqual(ra.chain_head, rb.chain_head)  # tab-bound

if __name__ == "__main__":
    unittest.main()
