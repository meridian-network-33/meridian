"""Behavior leg: model, layouts and the differential comparator.

No network and no LiteSVM here: the live run is exercised when a
receipt is issued with --behavior, and the checked-in receipt's
cases are asserted in test_proof_receipt. These tests pin the
model the live run is checked against, so a model edit that
changes a prediction fails loudly instead of silently agreeing
with whatever the program does.
"""
import base64
import hashlib
import itertools
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "proof"))

import behavior  # noqa: E402
import chain  # noqa: E402


class Ed25519(unittest.TestCase):
    def test_throwaway_payer_address(self):
        # Cross-checked against the JS driver's derivation when
        # the leg was built; the live run also asserts the
        # driver derives the same addresses the model names.
        pub = behavior.ed25519_pubkey(behavior._seed("payer"))
        self.assertEqual(
            chain.b58encode(pub),
            "4meRgxau2y3LJKWJCMnM4k6E9qmBdTzQApv7rw2GmBcK")

    def test_seed_length_checked(self):
        with self.assertRaises(ValueError):
            behavior.ed25519_pubkey(b"short")


class Layouts(unittest.TestCase):
    def test_mint_round_trip(self):
        keys, _cases = behavior.token_cases()
        mint = {"initialized": True, "decimals": 6,
                "supply": 940_000,
                "mint_authority": keys["payer"],
                "freeze_authority": None}
        raw = behavior.encode_mint(mint)
        self.assertEqual(len(raw), behavior.MINT_LEN)
        decoded = behavior.decode_mint(raw)
        self.assertEqual(decoded["supply"], 940_000)
        self.assertEqual(decoded["decimals"], 6)
        self.assertEqual(decoded["mint_authority"],
                         chain.b58encode(keys["payer"]))
        self.assertIsNone(decoded["freeze_authority"])

    def test_account_round_trip_and_stale_delegate(self):
        keys, _cases = behavior.token_cases()
        acct = behavior._blank_account()
        acct.update(initialized=True, mint=keys["mint"],
                    owner=keys["payer"], amount=640_000, state=1,
                    delegate=None,
                    delegate_stale=keys["mallory"])
        raw = behavior.encode_account(acct)
        self.assertEqual(len(raw), behavior.ACCOUNT_LEN)
        self.assertIsNone(behavior.decode_account(raw)["delegate"])
        # Zero tag, stale pubkey bytes still in the slot.
        self.assertEqual(struct.unpack_from("<I", raw, 72)[0], 0)
        self.assertEqual(raw[76:108], keys["mallory"])

    def test_instruction_coption_is_one_byte_tag(self):
        keys, _cases = behavior.token_cases()
        self.assertEqual(behavior._ix_coption(None), b"\x00")
        self.assertEqual(behavior._ix_coption(keys["mallory"]),
                         b"\x01" + keys["mallory"])


class ModelSequence(unittest.TestCase):
    def test_case_shape(self):
        _keys, cases = behavior.token_cases()
        self.assertEqual(len(cases), 22)
        names = [c["name"] for c in cases]
        self.assertEqual(len(set(names)), len(names))
        failures = [c for c in cases if not c["expect_ok"]]
        self.assertEqual(len(failures), 8)
        for case in failures:
            self.assertTrue(case["expect_reason"], case["name"])

    def test_failure_cases_leave_model_unchanged(self):
        _keys, cases = behavior.token_cases()
        for prev, case in itertools.pairwise(cases):
            if not case["expect_ok"]:
                self.assertEqual(case["model"], prev["model"],
                                 case["name"])

    def test_final_model_state(self):
        keys, cases = behavior.token_cases()
        final = cases[-1]["model"]
        mint = behavior.decode_mint(final["mint"])
        src = behavior.decode_account(final["src"])
        self.assertEqual(mint["supply"], 1_000_000)
        self.assertEqual(mint["mint_authority"],
                         chain.b58encode(keys["mallory"]))
        self.assertEqual(src["amount"], 1_000_000)
        self.assertEqual(final["dst"], "closed")


def fake_results(cases, corrupt=None):
    results = []
    for case in cases:
        accounts = {}
        for role in ("mint", "src", "dst"):
            expected = case["model"][role]
            if expected == "closed":
                accounts[role] = None
            else:
                raw = bytearray(expected)
                if corrupt == (case["name"], role):
                    raw[0] ^= 1
                accounts[role] = {
                    "lamports": 10_000_000,
                    "data_b64": base64.b64encode(
                        bytes(raw)).decode(),
                    "owner": behavior.TOKEN_PROGRAM_ID,
                    "executable": False}
        results.append({"ok": case["expect_ok"], "err": None,
                        "logs": [], "compute_units": 1,
                        "accounts_after": accounts})
    return results


class Comparator(unittest.TestCase):
    def test_exact_model_matches(self):
        _keys, cases = behavior.token_cases()
        compared = behavior.compare_cases(
            cases, fake_results(cases))
        self.assertTrue(all(c["match"] for c in compared))
        self.assertEqual(
            compared[0]["model_sha256"]["mint"],
            hashlib.sha256(cases[0]["model"]["mint"]).hexdigest())

    def test_one_flipped_byte_is_a_mismatch(self):
        _keys, cases = behavior.token_cases()
        compared = behavior.compare_cases(
            cases, fake_results(cases, corrupt=("burn", "dst")))
        by_name = {c["name"]: c for c in compared}
        self.assertFalse(by_name["burn"]["match"])
        self.assertTrue(by_name["transfer"]["match"])

    def test_wrong_outcome_is_a_mismatch(self):
        _keys, cases = behavior.token_cases()
        results = fake_results(cases)
        results[5]["ok"] = True  # over-balance transfer "succeeds"
        compared = behavior.compare_cases(cases, results)
        self.assertFalse(compared[5]["match"])


if __name__ == "__main__":
    unittest.main()
