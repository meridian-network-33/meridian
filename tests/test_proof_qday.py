"""Q-Day readiness checks: sizes, convex witness pricing,
two-epoch finality, readiness report card. Original models;
targets and drafts labelled, never claimed live."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "proof"))
import qday  # noqa: E402
import proofseat  # noqa: E402


class Qday(unittest.TestCase):
    def test_pq_signer_busts_live_cap_fits_target(self):
        out = qday.txsize(300, ["ml-dsa-44"])
        assert out["witness_bytes"] == 3734
        fits = {f["limit"]: f for f in out["fits"]}
        assert fits[1232]["fits"] is False
        assert fits[1232]["status"] == "live"
        assert fits[8192]["fits"] is True
        assert fits[8192]["status"] == "target"
        assert fits[12288]["status"] == "draft"


    def test_classical_signer_fits_live_cap(self):
        out = qday.txsize(300, ["ed25519"])
        assert out["total_bytes"] == 365
        assert out["fits"][0]["fits"] is True


    def test_hash_based_witness_needs_draft_cap(self):
        out = qday.txsize(300, ["slh-dsa-128s"])
        fits = {f["limit"]: f["fits"] for f in out["fits"]}
        assert fits[8192] is False and fits[12288] is True
        assert "not live" in qday.SCHEMES["slh-dsa-128s"]["status"]


    def test_witness_dedup_counts_key_once(self):
        one = qday.witness_cost([("a", "ml-dsa-44")])
        dup = qday.witness_cost([("a", "ml-dsa-44")] * 5)
        assert dup["fee_units"] == one["fee_units"]
        assert dup["duplicates_ignored"] == 4


    def test_witness_pricing_is_convex(self):
        costs = [qday.witness_cost(
            [(str(i), "ml-dsa-44") for i in range(n)])["fee_units"]
            for n in range(5)]
        diffs = [b - a for a, b in zip(costs, costs[1:])]
        assert diffs == sorted(diffs) and diffs[-1] > diffs[0] > 0
        assert costs[0] == 0


    def test_finality_needs_same_signers_both_epochs(self):
        strong = qday.finality({"x": 40, "y": 30}, {"x": 40, "y": 25})
        assert strong["finalized"] is True
        swapped = qday.finality({"x": 40, "y": 30}, {"x": 40, "z": 30})
        assert swapped["finalized"] is False
        assert swapped["counted_signers"] == ["x"]


    def test_finality_gap_breaks_chain(self):
        out = qday.finality_chain([70, 65, None, 90])
        assert out["epochs_counted"] == 2
        assert out["chain_intact"] is False
        assert qday.finality_chain([70, 61])["chain_intact"] is True


    def test_readiness_exposed_authority_named(self):
        out = qday.readiness({"upgrade_authority": "abc"})
        assert out["grade"] == "exposed"
        assert any("no post-quantum backup" in u
                   for u in out["unchecked"])
        assert any("no recovery commitment" in u
                   for u in out["unchecked"])
        assert out["not_an_audit"] is True


    def test_readiness_immutable_and_inventory_shape(self):
        out = qday.readiness({"keys": [], "immutable": True,
                              "recovery_registered": True,
                              "fund_moving_keys_checked": True})
        assert any("cannot be replaced" in e for e in out["exercised"])
        inv = {"keys": [{"pubkey": "xyz"}]}
        assert qday.readiness(inv)["grade"] == "exposed"


    def test_intake_drafts_consensus_witness_recovery(self):
        src = ("vote_account epoch witness dedup recovery backup_key "
               "rotate_key")
        kinds = {d["kind"] for d in proofseat.intake(src)}
        assert {"consensus", "witness", "recovery"} <= kinds


    def test_qday_lean_escape_clean(self):
        here = Path(__file__).resolve().parent.parent / "proof"
        out = proofseat.audit_lean([here / "Qday.lean"])
        assert out["escapes"] == []
        if out["kernel"]["checked"]:
            assert out["kernel"]["ok"] is True


if __name__ == "__main__":
    unittest.main()
