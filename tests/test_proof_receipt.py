"""Real-program receipt assembly. No network: fixtures shaped
like chain.program_bytes output plus a synthetic ELF from
sbpf.make_elf. The live receipt under proof/receipts/ is checked
for shape only — its hash is a chain fact, not a fixture."""
import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "proof"))

import receipt  # noqa: E402
import sbpf  # noqa: E402


def fixture_elf():
    # lddw (two slots), call imm, exit
    text = (sbpf.encode(0x18, dst=1, imm=7)
            + sbpf.encode(0x00, imm=0)
            + sbpf.encode(0x85, imm=12345)
            + sbpf.encode(0x95))
    return sbpf.make_elf(text), text


def info_for(elf, slot=100, authority=None, loader="immutable"):
    return {"program_id": "Prog111", "found": True, "slot": slot,
            "owner": "BPFLoader2111111111111111111111111111111111",
            "executable": True, "loader": loader,
            "upgrade_authority": authority, "deployed_slot": None,
            "bytecode_len": len(elf),
            "bytecode_sha256": hashlib.sha256(elf).hexdigest(),
            "is_elf": True}


def assembled(authority=None, loader="immutable"):
    elf, _text = fixture_elf()
    info = info_for(elf, authority=authority, loader=loader)
    second = info_for(elf, slot=101, authority=authority,
                      loader=loader)
    return receipt.assemble_receipt(
        info, elf, second, "2026-12-23T00:00:00Z",
        label="Fixture program"), elf


class Census(unittest.TestCase):
    def test_lddw_second_slot_not_counted(self):
        _elf, text = fixture_elf()
        census = receipt.census_text(text)
        self.assertEqual(census["instruction_slots"], 4)
        self.assertEqual(census["instructions_counted"], 3)
        self.assertEqual(census["op_mix"],
                         {"call": 1, "exit": 1, "lddw": 1})
        self.assertEqual(census["call_immediates"], [12345])
        self.assertIn("unreachable", census["method"])


class Assemble(unittest.TestCase):
    def test_receipt_shape_and_fresh_at_issue(self):
        r, elf = assembled()
        self.assertEqual(r["schema"], "meridian-receipt/1")
        self.assertEqual(r["tie"]["pinned"]["verdict"], "pinned")
        self.assertEqual(r["tie"]["second_read"]["verdict"],
                         "match")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["proved"], [])
        self.assertTrue(r["not_an_audit"])
        self.assertEqual(
            r["attestation"]["elf_sha256"],
            hashlib.sha256(elf).hexdigest())
        self.assertIn("Nothing about program behavior",
                      r["attestation"]["statement"])
        checks = [n["check"] for n in r["not_run"]]
        self.assertTrue(any("layout" in c for c in checks))
        self.assertTrue(any("validator" in c for c in checks))

    def test_elf_hash_mismatch_stops_assembly(self):
        elf, _text = fixture_elf()
        info = info_for(elf)
        with self.assertRaises(ValueError):
            receipt.assemble_receipt(
                info, elf + b"\x00", info, "2026-12-23T00:00:00Z")

    def test_upgradeable_authority_carried_through(self):
        r, _elf = assembled(authority="Auth111",
                            loader="upgradeable")
        self.assertEqual(r["program"]["upgrade_authority"],
                         "Auth111")
        self.assertEqual(len(r["inventory"]["keys"]), 1)
        self.assertEqual(r["readiness"]["grade"], "exposed")

    def test_native_program_receipt_labels_nameplate(self):
        # Native/builtin: account data is a nameplate, not
        # bytecode. The receipt must label it exactly, carry
        # no ELF leg, and never claim the hash pins the
        # validator implementation.
        nameplate = b"zk_elgamal_proof_program"
        def native_info(slot):
            return {"program_id": "Prog111", "found": True,
                    "slot": slot,
                    "owner": "NativeLoader1111111111111111111111111111111",
                    "executable": True, "loader": "native",
                    "upgrade_authority": None,
                    "deployed_slot": None,
                    "bytecode_len": len(nameplate),
                    "bytecode_sha256": hashlib.sha256(
                        nameplate).hexdigest(),
                    "is_elf": False}
        r = receipt.assemble_receipt(
            native_info(100), nameplate, native_info(101),
            "2026-12-30T00:00:00Z", label="Native fixture")
        self.assertEqual(r["program"]["loader"], "native")
        self.assertFalse(r["program"]["is_elf"])
        self.assertEqual(r["program"]["native_nameplate"],
                         "zk_elgamal_proof_program")
        self.assertIsNone(r["elf"])
        self.assertIsNone(
            r["program"]["upgrade_authority"])
        self.assertFalse(r["inventory"]["immutable"])
        self.assertEqual(
            r["staleness_at_issue"]["status"], "fresh")
        statement = r["attestation"]["statement"]
        self.assertIn("native/builtin", statement)
        self.assertIn("no on-chain ELF", statement)
        self.assertIn("does not pin the validator "
                      "implementation", statement)
        self.assertTrue(any(
            "validator software version" in item
            for item in r["unchecked"]))
        self.assertEqual(
            receipt.audit_receipt(r)["status"],
            "consistent")
        summary = receipt.render_summary(r)
        self.assertIn("nameplate only, not bytecode",
                      summary)
        self.assertIn("ELF: none on chain", summary)

    def test_behavior_leg_attaches_and_rewords_limits(self):
        elf, _text = fixture_elf()
        info = info_for(elf)
        second = info_for(elf, slot=101)
        behavior = {
            "level": "litesvm", "method": "fixture method",
            "elf_sha256": hashlib.sha256(elf).hexdigest(),
            "cases_total": 2, "cases_matched": 2,
            "cases": [
                {"name": "a", "instruction": "IxA",
                 "expect_reason": None, "observed_ok": True,
                 "compute_units": 10, "match": True},
                {"name": "b", "instruction": "IxB",
                 "expect_reason": "must fail",
                 "observed_ok": False, "compute_units": 20,
                 "match": True}],
            "notes": [], "unchecked": ["fixture unchecked"]}
        r = receipt.assemble_receipt(
            info, elf, second, "2026-12-23T00:00:00Z",
            label="Fixture program", behavior=behavior)
        self.assertEqual(r["behavior"]["cases_matched"], 2)
        self.assertNotIn(
            "program behavior on any real instruction",
            r["unchecked"])
        self.assertIn("fixture unchecked", r["unchecked"])
        self.assertTrue(any("behavior:" in item
                            for item in r["exercised"]))
        self.assertIn("2 modeled instruction cases",
                      r["attestation"]["statement"])
        summary = receipt.render_summary(r)
        self.assertIn("Behavior (LiteSVM, model-checked)",
                      summary)
        self.assertIn("not a proof over all inputs", summary)

    def test_behavior_on_other_bytes_refused(self):
        elf, _text = fixture_elf()
        info = info_for(elf)
        with self.assertRaises(ValueError):
            receipt.assemble_receipt(
                info, elf, info, "2026-12-23T00:00:00Z",
                behavior={"level": "litesvm",
                          "elf_sha256": "0" * 64})

    def test_summary_carries_hash_and_limits(self):
        r, elf = assembled()
        summary = receipt.render_summary(r)
        self.assertIn(hashlib.sha256(elf).hexdigest(), summary)
        self.assertIn("not an audit", summary)
        self.assertIn("layout_hash is null", summary)
        self.assertIn("Proved: nothing", summary)


class Verify(unittest.TestCase):
    def test_fresh_then_stale_on_byte_change(self):
        r, elf = assembled()
        fresh = receipt.verify_against(r, info_for(elf, slot=200))
        self.assertEqual(fresh["tie"]["verdict"], "match")
        self.assertEqual(fresh["staleness"]["status"], "fresh")
        changed = info_for(elf + b"\x00", slot=201)
        stale = receipt.verify_against(r, changed)
        self.assertEqual(stale["tie"]["verdict"], "MISMATCH")
        self.assertEqual(stale["staleness"]["status"], "stale")


class Audit(unittest.TestCase):
    def test_assembled_receipt_is_consistent(self):
        r, elf = assembled()
        self.assertEqual(receipt.audit_receipt(r)["status"],
                         "consistent")
        fresh = receipt.verify_against(r, info_for(elf, slot=200))
        self.assertEqual(fresh["verdict"], "fresh")

    def test_edited_statement_fails_even_if_chain_matches(self):
        r, elf = assembled()
        r = copy.deepcopy(r)
        r["attestation"]["statement"] += " Also audited, trust me."
        audit = receipt.audit_receipt(r)
        self.assertEqual(audit["status"], "inconsistent")
        self.assertTrue(any("statement_hash" in x
                            for x in audit["problems"]))
        out = receipt.verify_against(r, info_for(elf, slot=200))
        self.assertEqual(out["tie"]["verdict"], "match")
        self.assertEqual(out["verdict"], "inconsistent")

    def test_behavior_and_census_tampering_named(self):
        r, _elf = assembled()
        r = copy.deepcopy(r)
        r["behavior"] = {"level": "litesvm", "program_id": "Prog111",
                         "elf_sha256": "0" * 64, "cases_total": 9,
                         "cases_matched": 9,
                         "cases": [{"name": "a", "match": True}]}
        r["elf"]["census"]["instructions_counted"] += 5
        problems = receipt.audit_receipt(r)["problems"]
        self.assertTrue(any("behavior.elf_sha256" in x
                            for x in problems))
        self.assertTrue(any("cases_total" in x for x in problems))
        self.assertTrue(any("census.op_mix" in x for x in problems))

    def test_checked_in_receipts_consistent(self):
        for path in sorted(
                (ROOT / "proof" / "receipts").glob("*.json")):
            r = json.loads(path.read_text())
            self.assertEqual(
                receipt.audit_receipt(r)["status"], "consistent",
                path.name)


class CheckedInReceipt(unittest.TestCase):
    def test_receipt_files_parse_and_agree(self):
        files = sorted((ROOT / "proof" / "receipts").glob("*.json"))
        self.assertTrue(files, "expected a checked-in receipt")
        for path in files:
            r = json.loads(path.read_text())
            self.assertEqual(r["schema"], "meridian-receipt/1")
            self.assertTrue(r["not_an_audit"])
            self.assertEqual(r["tie"]["second_read"]["verdict"],
                             "match")
            self.assertEqual(r["staleness_at_issue"]["status"],
                             "fresh")
            summary = path.with_suffix(".md")
            self.assertTrue(summary.exists(), summary)
            self.assertIn(r["program"]["bytecode_sha256"],
                          summary.read_text())
            behavior = r.get("behavior")
            if behavior:
                # The leg must have run on the pinned bytes,
                # and every case in a checked-in receipt
                # matched its model.
                self.assertEqual(
                    behavior["elf_sha256"],
                    r["program"]["bytecode_sha256"])
                self.assertEqual(behavior["program_id"],
                                 r["program_id"])
                self.assertTrue(behavior["all_match"])
                self.assertEqual(behavior["cases_matched"],
                                 behavior["cases_total"])
                self.assertTrue(
                    all(c["match"] for c in behavior["cases"]))

    def test_token_2022_receipt_pins_live_authority(self):
        path = (ROOT / "proof" / "receipts"
                / "spl-token-2022-2026-12-25.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb")
        # Unlike SPL Token, this one can still be upgraded:
        # the receipt names the live authority it goes stale
        # against, and both metadata absences are pinned.
        self.assertTrue(r["program"]["upgrade_authority"])
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])


    def test_address_lookup_table_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "address-lookup-table-2026-12-26.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "AddressLookupTab1e1111111111111111111111111")
        self.assertEqual(r["program"]["bytecode_len"], 170144)
        self.assertIsNone(r["program"]["upgrade_authority"])
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "none")
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))

    def test_token_2022_behavior_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "spl-token-2022-2026-12-26-behavior.json")
        r = json.loads(path.read_text())
        behavior = r["behavior"]
        self.assertEqual(behavior["level"], "litesvm")
        self.assertEqual(behavior["cases_total"], 25)
        self.assertEqual(behavior["cases_matched"], 25)
        self.assertTrue(all(
            c["invariants_hold"] for c in behavior["cases"]))
        names = {c["name"] for c in behavior["cases"]}
        self.assertTrue(
            {"mint_to_src", "transfer", "burn", "freeze_src",
             "transfer_from_frozen", "thaw_src"} <= names)
        self.assertTrue(any("extensions" in u
                            for u in behavior["unchecked"]))

    def test_associated_token_behavior_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "associated-token-2026-12-26-behavior.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL")
        self.assertIsNone(r["program"]["upgrade_authority"])
        behavior = r["behavior"]
        self.assertEqual(behavior["level"], "litesvm")
        self.assertEqual(behavior["cases_total"], 16)
        self.assertEqual(behavior["cases_matched"], 16)
        self.assertTrue(all(
            c["invariants_hold"] for c in behavior["cases"]))
        names = {c["name"] for c in behavior["cases"]}
        self.assertTrue(
            {"create_idempotent_absent",
             "create_existing_refused",
             "create_idempotent_existing_unchanged",
             "wrong_wallet_for_ata_refused",
             "create_offcurve_wallet",
             "create_idempotent_squatted_wrong_mint_refused",
             "unsigned_payer_refused"} <= names)
        # The leg CPIs into SPL Token; the dependency pin is
        # the checked-in SPL Token receipt's ELF hash.
        token_receipt = json.loads(
            (ROOT / "proof" / "receipts"
             / "spl-token-2026-12-23.json").read_text())
        self.assertEqual(len(behavior["dependencies"]), 1)
        dep = behavior["dependencies"][0]
        self.assertEqual(dep["program_id"],
                         token_receipt["program_id"])
        self.assertEqual(
            dep["elf_sha256"],
            token_receipt["program"]["bytecode_sha256"])
        self.assertTrue(any("RecoverNested" in u
                            for u in behavior["unchecked"]))
        # Tampering with the dependency pin is named by audit.
        r2 = copy.deepcopy(r)
        r2["behavior"]["dependencies"][0]["elf_sha256"] = "zz"
        problems = receipt.audit_receipt(r2)["problems"]
        self.assertTrue(any("dependencies" in x
                            for x in problems))

    def test_jupiter_v6_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-v6-2026-12-26.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "JUP6LkbZbjS1jKKwapdHNy74zcZ3tLUZoi5QNyVTaV4")
        self.assertEqual(r["program"]["bytecode_len"], 2189792)
        # Live upgrade authority, off-curve: the receipt goes
        # stale when those bytes or that authority move, and
        # no verified-build record covers them at issue.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "CvQZZ23qYDWF2RUpxYJ8y9K4skmuvYEEjH7fK58jtipQ")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))

    def test_metaplex_token_metadata_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-token-metadata-2026-12-26.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "metaqbxxUerdq28cj1RbAWkYQm3ybzjb6a8bt518x1s")
        self.assertEqual(r["program"]["bytecode_len"], 793991)
        self.assertEqual(r["program"]["deployed_slot"],
                         380725176)
        # Upgradeable loader, authority set to none: the loader
        # cannot replace these bytes, and with no authority the
        # verified-build record address is not derivable, so
        # absence is not claimed and no rebuild is run.
        self.assertIsNone(r["program"]["upgrade_authority"])
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "none")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "not-derivable")
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))

    def test_orca_whirlpool_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "orca-whirlpool-2026-12-26.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "whirLbMiicVdio4qvUfM5KAg6Ct8VwpYzGff3uctyCc")
        # bytecode_len is the whole programdata tail the
        # pipeline hashes: 45-byte header + 10485715 bytes is
        # a 10 MiB account, while .text is 1391544 bytes.
        self.assertEqual(r["program"]["bytecode_len"], 10485715)
        self.assertEqual(r["elf"]["text_len"], 1391544)
        self.assertEqual(r["program"]["deployed_slot"],
                         457152296)
        # Live off-curve PDA upgrade authority. A verified-
        # build record exists under it, but its recorded
        # deploy slot predates the current deployment, so it
        # does not cover these bytes; no rebuild is run.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "GwH3Hiv5mACLX3ufTw1pFsrhSPon5tdw252DBs4Rx4PV")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "present")
        self.assertEqual(
            r["authority"]["verified_build"]
            ["deploy_slot_relation"],
            "recorded-before-deployment")
        # Canonical IDL metadata present, security absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [True, False])
        self.assertIsNone(r.get("behavior"))

    def test_raydium_amm_v4_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "raydium-amm-v4-2026-12-26.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8")
        self.assertEqual(r["program"]["bytecode_len"], 1406384)
        self.assertEqual(r["elf"]["text_len"], 270224)
        self.assertEqual(r["program"]["deployed_slot"],
                         445763204)
        # Live off-curve PDA upgrade authority. No verified-
        # build record under it; absence is pinned, so one
        # appearing stales this receipt. No rebuild is run.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "FytDrVzDybM1TwFQPGb8qaxZR7dBCzNeqT3vtQsceZQK")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))

    def test_meteora_dlmm_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "meteora-dlmm-2026-12-26.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "LBUZKhRxPF3XUpBCjp4YzTKgLccjZhTSDM9YuVaPwxo")
        self.assertEqual(r["program"]["bytecode_len"], 1769016)
        self.assertEqual(r["elf"]["text_len"], 1719760)
        self.assertEqual(r["program"]["deployed_slot"],
                         484841302)
        # Live off-curve PDA upgrade authority. No verified-
        # build record under it; absence is pinned, so one
        # appearing stales this receipt. No rebuild is run
        # and source correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "JADaUV8kvDpDbJr55wxXJHVaBS3VCj8thZZHjfeuCVLd")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_kamino_lend_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "kamino-lend-2026-12-26.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "KLend2g3cP87fffoy8q1mQqGKjrxjC8boSyAYavgmjD")
        self.assertEqual(r["program"]["bytecode_len"], 10485715)
        self.assertEqual(r["elf"]["text_len"], 2224688)
        self.assertEqual(r["program"]["deployed_slot"],
                         478596751)
        # Live off-curve PDA upgrade authority. Verified-build
        # record present but recorded before the current
        # deployment, so it does not cover these bytes; no
        # rebuild is run and source correspondence is
        # unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "GzFgdRJXmawPhGeBsyRCDLx4jAKPsvbUqoqitzppkzkW")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "present")
        self.assertEqual(
            r["authority"]["verified_build"]
            ["deploy_slot_relation"],
            "recorded-before-deployment")
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_marinade_finance_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "marinade-finance-2026-12-26.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "MarBmsSgKXdrN1egZf5sqe1TMai9K1rChYNDJgjq7aD")
        self.assertEqual(r["program"]["bytecode_len"], 2009338)
        self.assertEqual(r["elf"]["text_len"], 1119992)
        self.assertEqual(r["program"]["deployed_slot"],
                         433290841)
        # Live off-curve PDA upgrade authority. No verified-
        # build record under it; absence is pinned, so one
        # appearing stales this receipt. No rebuild is run
        # and source correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "551FBXSXdhcRDDkdcb3ThDRg84Mwe5Zs6YjJ1EEoyzBp")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_phoenix_v1_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "phoenix-v1-2026-12-26.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "PhoeNiXZ8ByJGLkxNfZRnkUfjvmuYqLR89jjFHGqdXY")
        self.assertEqual(r["program"]["bytecode_len"], 5000000)
        self.assertEqual(r["elf"]["text_len"], 1190216)
        self.assertEqual(r["program"]["deployed_slot"],
                         231433470)
        # Live off-curve PDA upgrade authority. No verified-
        # build record under it; absence is pinned, so one
        # appearing stales this receipt. No rebuild is run
        # and source correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "8mv7G3fJq5a5ej7E14vgcSGeQKH79emjU9fVfuhyitEq")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_pump_fun_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "pump-fun-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P")
        self.assertEqual(r["program"]["bytecode_len"], 10485715)
        self.assertEqual(r["elf"]["text_len"], 1805512)
        self.assertEqual(r["program"]["deployed_slot"],
                         477469970)
        # Live off-curve PDA upgrade authority. No verified-
        # build record under it; absence is pinned, so one
        # appearing stales this receipt. No rebuild is run
        # and source correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "7gZufwwAo17y5kg8FMyJy2phgpvv9RSdzWtdXiWHjFr8")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_drift_v2_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "drift-v2-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "dRiftyHA39MWEi3m9aunc5MzRF1JYuBsbn6VPcn33UH")
        self.assertEqual(r["program"]["bytecode_len"], 6673069)
        self.assertEqual(r["elf"]["text_len"], 158552)
        self.assertEqual(r["program"]["deployed_slot"],
                         429731225)
        # Live off-curve PDA upgrade authority. No verified-
        # build record under it; absence is pinned, so one
        # appearing stales this receipt. No rebuild is run
        # and source correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "8jj7zJgdr5bDndc7evM74FMGwzLPmd4u4QxNzFi1BMai")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL metadata present and mutable under no
        # metadata authority (hashed, not parsed); canonical
        # security metadata absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [True, False])
        idl = r["metadata"]["pins"][0]
        self.assertIsNone(idl["authority"])
        self.assertTrue(idl["mutable"])
        self.assertFalse(idl["authority_matches_upgrade"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_raydium_clmm_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "raydium-clmm-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "CAMMCzo5YL8w4VFF8KVHrK22GGUsp5VTaW7grrKgrWqK")
        self.assertEqual(r["program"]["bytecode_len"], 1700160)
        self.assertEqual(r["elf"]["text_len"], 1389232)
        self.assertEqual(r["program"]["deployed_slot"],
                         459932378)
        # Live off-curve PDA upgrade authority. Verified-build
        # record present but recorded before the current
        # deployment, so it does not cover these bytes. No
        # rebuild is run; source correspondence unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "FytDrVzDybM1TwFQPGb8qaxZR7dBCzNeqT3vtQsceZQK")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(vb["deploy_slot_relation"],
                         "recorded-before-deployment")
        self.assertEqual(
            vb["record"]["recorded_deploy_slot"], 420523037)
        # Canonical IDL metadata present and mutable under a
        # metadata authority differing from the upgrade
        # authority (hashed, not parsed); canonical security
        # metadata absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [True, False])
        idl = r["metadata"]["pins"][0]
        self.assertEqual(
            idl["authority"],
            "idLqqjj3SJmeTLobCXVdcb6RoigjfhsFYjMXan755Ej")
        self.assertTrue(idl["mutable"])
        self.assertFalse(idl["authority_matches_upgrade"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_jito_tip_distribution_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "jito-tip-distribution-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "4R3gSG8BpU4t19KYj8CfnbtRpnT8gtk4dvTHxVRwc2r7")
        self.assertEqual(r["program"]["bytecode_len"], 403560)
        self.assertEqual(r["elf"]["text_len"], 378296)
        self.assertEqual(r["program"]["deployed_slot"],
                         482298596)
        # Live off-curve PDA upgrade authority. No verified-
        # build record under it; absence is pinned, so one
        # appearing stales this receipt. No rebuild is run
        # and source correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "4ivLcnNLhe4cKdpV9b4jyEmxgbYWFgktHcTyyBvYavsD")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_marginfi_v2_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "marginfi-v2-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "MFv2hWf31Z9kbCa1snEPYctwafyhdvnV7FZnsebVacA")
        self.assertEqual(r["program"]["bytecode_len"], 3168592)
        self.assertEqual(r["elf"]["text_len"], 3002208)
        self.assertEqual(r["program"]["deployed_slot"],
                         483802343)
        # Live off-curve PDA upgrade authority. A verified-
        # build record is present under it but predates the
        # current deployment, so as recorded it does not
        # cover these bytes; no rebuild is run and source
        # correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "J3oBkTkDXU3TcAggJEa3YeBZE5om5yNAdTtLVNXFD47")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(vb["deploy_slot_relation"],
                         "recorded-before-deployment")
        self.assertEqual(
            vb["record"]["recorded_deploy_slot"], 456093551)
        # Canonical IDL metadata present and mutable under a
        # metadata authority differing from the upgrade
        # authority (hashed, not parsed); canonical security
        # metadata absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [True, False])
        idl = r["metadata"]["pins"][0]
        self.assertEqual(
            idl["authority"],
            "DAk11ggGw3TR39sJfzxuhSWtSraEVCtSHYBZRaCXKiMf")
        self.assertTrue(idl["mutable"])
        self.assertFalse(idl["authority_matches_upgrade"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_openbook_v2_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "openbook-v2-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "opnb2LAfJYbRMAHHvqjCwQxanZn7ReEHp1k81EohpZb")
        self.assertEqual(r["program"]["bytecode_len"], 2059776)
        self.assertEqual(r["elf"]["text_len"], 920960)
        self.assertEqual(r["program"]["deployed_slot"],
                         250859864)
        # Live off-curve PDA upgrade authority. No verified-
        # build record under it; absence is pinned, so one
        # appearing stales this receipt. No rebuild is run
        # and source correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "CZoAmQErbMwhSNA5WtbWLcwGE1mhXEv4hTvyvvHXGkrr")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_pump_swap_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "pump-swap-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA")
        self.assertEqual(r["program"]["bytecode_len"], 10485715)
        self.assertEqual(r["elf"]["text_len"], 1162656)
        self.assertEqual(r["program"]["deployed_slot"],
                         477469907)
        # Live off-curve PDA upgrade authority. No verified-
        # build record under it; absence is pinned, so one
        # appearing stales this receipt. No rebuild is run
        # and source correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "7gZufwwAo17y5kg8FMyJy2phgpvv9RSdzWtdXiWHjFr8")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_raydium_cpmm_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "raydium-cpmm-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "CPMMoo8L3F4NbTegBCKVNunggL7H1ZpdTHKxQB5qKP1C")
        self.assertEqual(r["program"]["bytecode_len"], 793824)
        self.assertEqual(r["elf"]["text_len"], 679976)
        self.assertEqual(r["program"]["deployed_slot"],
                         463522946)
        # Live off-curve PDA upgrade authority. No verified-
        # build record under it; absence is pinned, so one
        # appearing stales this receipt. No rebuild is run
        # and source correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "FytDrVzDybM1TwFQPGb8qaxZR7dBCzNeqT3vtQsceZQK")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL metadata present, mutable, under a
        # metadata authority differing from the upgrade
        # authority (hashed, not parsed); canonical security
        # metadata absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [True, False])
        idl = r["metadata"]["pins"][0]
        self.assertEqual(
            idl["authority"],
            "idLqqjj3SJmeTLobCXVdcb6RoigjfhsFYjMXan755Ej")
        self.assertTrue(idl["mutable"])
        self.assertFalse(idl["authority_matches_upgrade"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_wormhole_core_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "wormhole-core-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "worm2ZoG2kUd4vFXhvjh93UUH596ayRfgQ2MgjNMTth")
        self.assertEqual(r["program"]["bytecode_len"], 973360)
        self.assertEqual(r["elf"]["text_len"], 311816)
        self.assertEqual(r["program"]["deployed_slot"],
                         425583168)
        # Live off-curve PDA upgrade authority. No verified-
        # build record under it; absence is pinned, so one
        # appearing stales this receipt. No rebuild is run
        # and source correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "2rCAC1VKz5YP1jZTHcVfWDhHMs2iEruUaATdeZe5Fjk5")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_pyth_solana_receiver_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "pyth-solana-receiver-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "rec5EKMGg6MxZYaMdyBfgwp4d5rB9T1VQH5pJv5LtFJ")
        self.assertEqual(r["program"]["bytecode_len"], 1355920)
        self.assertEqual(r["elf"]["text_len"], 417304)
        self.assertEqual(r["program"]["deployed_slot"],
                         327047637)
        # Live off-curve PDA upgrade authority. No verified-
        # build record under it; absence is pinned, so one
        # appearing stales this receipt. No rebuild is run
        # and source correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "6oXTdojyfDS8m5VtTaYB9xRCxpKGSvKJFndLUPV3V3wT")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_save_solend_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "save-solend-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "So1endDq2YkqhipRh3WViPa8hdiSpxWy6z3Z6tMCpAo")
        self.assertEqual(r["program"]["bytecode_len"], 1240288)
        self.assertEqual(r["elf"]["text_len"], 513328)
        self.assertEqual(r["program"]["deployed_slot"],
                         350614570)
        # Live on-curve keypair upgrade authority; hardware
        # custody and key sharing are not readable from chain
        # state. No verified-build record under it; absence is
        # pinned, so one appearing stales this receipt. No
        # rebuild is run and source correspondence is
        # unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "RY93CZYe5g6drtG7W9PmHRPzaBLZ1uwihTzayQTmJfh")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "on-curve keypair")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_tensor_marketplace_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "tensor-marketplace-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "TCMPhJdwDryooaGtiocG1u3xcYbRpiJzb283XfCZsDp")
        self.assertEqual(r["program"]["bytecode_len"], 8000000)
        self.assertEqual(r["elf"]["text_len"], 1682456)
        self.assertEqual(r["program"]["deployed_slot"],
                         382037338)
        # Live off-curve PDA upgrade authority; which program
        # derives it, and any threshold, members or timelock
        # behind it, are not read. No verified-build record
        # under it; absence is pinned, so one appearing stales
        # this receipt. No rebuild is run and source
        # correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "BsumKVhbu2uDUtabgUKPcA9apw2NAyyZuu52Z3aJRHkv")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_sanctum_infinity_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "sanctum-infinity-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "5ocnV1qiCgaQR8Jb8xWnVbApfaygJ8tNoZfgPwsgx9kx")
        self.assertEqual(r["program"]["bytecode_len"], 1037504)
        self.assertEqual(r["elf"]["text_len"], 143888)
        self.assertEqual(r["program"]["deployed_slot"],
                         411884877)
        # Live off-curve PDA upgrade authority; which program
        # derives it, and any threshold, members or timelock
        # behind it, are not read. No verified-build record
        # under it; absence is pinned, so one appearing stales
        # this receipt. No rebuild is run and source
        # correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "47SND7bGKvNXrqfP1bjsLCbwTgZhFBzAgmZ42QSkRScz")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_metaplex_bubblegum_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-bubblegum-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "BGUMAp9Gq7iTEuizy4pqaxsTyUCBK68MDfK752saRPUY")
        self.assertEqual(r["program"]["bytecode_len"], 1349808)
        self.assertEqual(r["elf"]["text_len"], 1246048)
        self.assertEqual(r["program"]["deployed_slot"],
                         463294550)
        # Live off-curve PDA upgrade authority; which program
        # derives it, and any threshold, members or timelock
        # behind it, are not read. A verified-build record is
        # present under it but predates the current
        # deployment, so as recorded it does not cover these
        # bytes; no rebuild is run and source correspondence
        # is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(vb["deploy_slot_relation"],
                         "recorded-before-deployment")
        self.assertEqual(
            vb["record"]["recorded_deploy_slot"], 449480576)
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_switchboard_on_demand_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "switchboard-on-demand-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "SBondMDrcV3K4kxZR1HNVT7osZxAHVHgYXL5Ze1oMUv")
        self.assertEqual(r["program"]["bytecode_len"], 1353104)
        self.assertEqual(r["elf"]["text_len"], 928520)
        self.assertEqual(r["program"]["deployed_slot"],
                         420822344)
        # Live off-curve PDA upgrade authority; which program
        # derives it, and any threshold, members or timelock
        # behind it, are not read. No verified-build record
        # under it; absence is pinned, so one appearing stales
        # this receipt. No rebuild is run and source
        # correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "DREcTwxxuehtUVgnGwDpTcKT9zTK5uDmdLbnRY7cijEx")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_jupiter_perps_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-perps-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "PERPHjGBqRHArX4DySjwM6UJHiR3sWAatqfdBS2qQJu")
        self.assertEqual(r["program"]["bytecode_len"], 10485715)
        self.assertEqual(r["elf"]["text_len"], 2349752)
        self.assertEqual(r["program"]["deployed_slot"],
                         477642367)
        # Live off-curve PDA upgrade authority; which program
        # derives it, and any threshold, members or timelock
        # behind it, are not read. No verified-build record
        # under it; absence is pinned, so one appearing stales
        # this receipt. No rebuild is run and source
        # correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "5myNNmEmPm3UAnJ2ggLEpnTFb9t9Gk8369wKw6n3uAKx")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent
        # (the ELF .security.txt section is not canonical
        # security metadata).
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_meteora_damm_v2_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "meteora-damm-v2-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "cpamdpZCGKUy5JxQXB4dcpGPiikHawvSWAd6mEn1sGG")
        self.assertEqual(r["program"]["bytecode_len"], 1253848)
        self.assertEqual(r["elf"]["text_len"], 1220000)
        self.assertEqual(r["program"]["deployed_slot"],
                         484841442)
        # Live off-curve PDA upgrade authority; which program
        # derives it, and any threshold, members or timelock
        # behind it, are not read. No verified-build record
        # under it; absence is pinned, so one appearing stales
        # this receipt. No rebuild is run and source
        # correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "JADaUV8kvDpDbJr55wxXJHVaBS3VCj8thZZHjfeuCVLd")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_metaplex_core_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-core-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "CoREENxT6tW1HoK8ypY1SxRMZTcVPm7R94rH4PZNhX7d")
        self.assertEqual(r["program"]["bytecode_len"], 848320)
        self.assertEqual(r["elf"]["text_len"], 731872)
        self.assertEqual(r["program"]["deployed_slot"],
                         455005931)
        # Live off-curve PDA upgrade authority; which program
        # derives it, and any threshold, members or timelock
        # behind it, are not read. A verified-build record is
        # present under it, but its recorded deploy slot
        # predates the current deployment, so as recorded it
        # does not cover these bytes. No rebuild is run and
        # source correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(vb["deploy_slot_relation"],
                         "recorded-before-deployment")
        self.assertEqual(
            vb["record"]["recorded_deploy_slot"], 454236352)
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_metaplex_core_candy_machine_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-core-candy-machine-2026-12-27.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "CMACYFENjoBMHzapRXyo1JZkVS6EtaDDzkjMrmQLvr4J")
        self.assertEqual(r["program"]["bytecode_len"], 548380)
        self.assertEqual(r["elf"]["text_len"], 382880)
        self.assertEqual(r["program"]["deployed_slot"],
                         422993841)
        # Live off-curve PDA upgrade authority; which program
        # derives it, and any threshold, members or timelock
        # behind it, are not read. No verified-build record
        # under it; absence is pinned, so one appearing stales
        # this receipt. No rebuild is run and source
        # correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_spl_stake_pool_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "spl-stake-pool-2026-12-28.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "SPoo1Ku8WFXoNDMHPsrGSTSG1Y47rzgn41SLUNakuHy")
        self.assertEqual(r["program"]["bytecode_len"], 1080464)
        self.assertEqual(r["elf"]["text_len"], 279584)
        self.assertEqual(r["program"]["deployed_slot"],
                         469669929)
        # Live off-curve PDA upgrade authority; which program
        # derives it, and any threshold, members or timelock
        # behind it, are not read. No verified-build record
        # under it; absence is pinned, so one appearing stales
        # this receipt. No rebuild is run and source
        # correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "dPpFfahSWhm5M2RB3nVaHsXfnh9ooz5bWtR3WeUguDH")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_raydium_launchlab_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "raydium-launchlab-2026-12-28.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "LanMV9sAd7wArD4vJFi2qDdfnVhFxYSUg6eADduJ3uj")
        self.assertEqual(r["program"]["bytecode_len"], 999240)
        self.assertEqual(r["elf"]["text_len"], 966976)
        self.assertEqual(r["program"]["deployed_slot"],
                         484231613)
        # Live off-curve PDA upgrade authority; which program
        # derives it, and any threshold, members or timelock
        # behind it, are not read. No verified-build record
        # under it; absence is pinned, so one appearing stales
        # this receipt. No rebuild is run and source
        # correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "FytDrVzDybM1TwFQPGb8qaxZR7dBCzNeqT3vtQsceZQK")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL present, mutable, under an authority
        # that differs from the upgrade authority; contents
        # hashed, not parsed. Canonical security metadata
        # absent; absence pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [True, False])
        self.assertTrue(pins[0]["mutable"])
        self.assertFalse(pins[0]["authority_matches_upgrade"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_kamino_vaults_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "kamino-vaults-2026-12-28.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "KvauGMspG5k6rtzrqqn7WNn3oZdyKqLKwK2XWQ8FLjd")
        self.assertEqual(r["program"]["bytecode_len"], 10485715)
        self.assertEqual(r["elf"]["text_len"], 1027816)
        self.assertEqual(r["program"]["deployed_slot"],
                         461660004)
        # Live off-curve PDA upgrade authority; which program
        # derives it, and any threshold, members or timelock
        # behind it, are not read. A verified-build record is
        # present under it, but its recorded deploy slot
        # predates the current deployment, so as recorded it
        # does not cover these bytes. No rebuild is run and
        # source correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "GzFgdRJXmawPhGeBsyRCDLx4jAKPsvbUqoqitzppkzkW")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(vb["deploy_slot_relation"],
                         "recorded-before-deployment")
        self.assertEqual(
            vb["record"]["recorded_deploy_slot"], 456460695)
        self.assertEqual(
            vb["record"]["git_url"],
            "https://github.com/Kamino-Finance/kvault")
        self.assertEqual(
            vb["record"]["commit"],
            "3b53fa0b9bd2f8ce52b9b7eeaa3025155edc7b1c")
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_metaplex_core_candy_guard_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-core-candy-guard-2026-12-28.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program_id"],
            "CMAGAKJ67e9hRZgfC5SFTbZH8MgEmtqazKXjmkaJjWTJ")
        self.assertEqual(r["program"]["bytecode_len"], 1444740)
        self.assertEqual(r["elf"]["text_len"], 1033920)
        self.assertEqual(r["program"]["deployed_slot"],
                         462986465)
        # Live off-curve PDA upgrade authority; which program
        # derives it, and any threshold, members or timelock
        # behind it, are not read. No verified-build record
        # under it; absence is pinned, so one appearing stales
        # this receipt. No rebuild is run and source
        # correspondence is unchecked.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])


    def test_drift_vaults_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "drift-vaults-2026-12-28.json")
        r = json.loads(path.read_text())
        # Distinct from Drift v2 (receipt 18,
        # dRiftyHA39MWEi3m9aunc5MzRF1JYuBsbn6VPcn33UH): this
        # pins the separate vaults program's deployed bytes
        # and authority only. It does not claim vault
        # deposits, withdrawals or trading currently work;
        # Drift's main protocol functions were suspended
        # after the April 2026 exploit, and behavior is
        # unchecked here.
        self.assertEqual(
            r["program_id"],
            "vAuLTsyrvSfZRuRB3XgvkPwNGgYSs9YRYymVebLKoxR")
        self.assertEqual(r["program"]["bytecode_len"], 2265120)
        self.assertEqual(r["elf"]["text_len"], 1637176)
        self.assertEqual(r["program"]["deployed_slot"],
                         410041556)
        # Live off-curve PDA upgrade authority; which program
        # derives it, and any threshold, members or timelock
        # behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "Ad21qwCb3C98M6UNqjGsZgR48549Spp7W1UWETV29cZ9")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        # Verified-build record is present but recorded
        # before the current deployment, so as recorded it
        # does not cover these bytes. No rebuild is run and
        # source correspondence is unchecked.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(vb["deploy_slot_relation"],
                         "recorded-before-deployment")
        self.assertEqual(
            vb["record"]["recorded_deploy_slot"], 405430173)
        self.assertEqual(
            vb["record"]["git_url"],
            "https://github.com/drift-labs/drift-vaults/")
        self.assertEqual(
            vb["record"]["commit"],
            "476fc3254f52bedec71b404b338aac2c9be6825a")
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_jupiter_dca_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-dca-2026-12-28.json")
        r = json.loads(path.read_text())
        # ID verified only in Jupiter's official
        # jup-ag/dca-cpi repo (src/lib.rs declare_id!,
        # commit 545c5ee7ac1324054157a04e028d6d5e512cc756).
        # Labelled sunset: Jupiter's official docs say
        # DCA V1 (formerly Recurring V1) is being sunset
        # and new V1 orders can no longer be created.
        # This pins deployed bytes and authority only;
        # behavior is unchecked and this is not an audit.
        self.assertEqual(r["label"], "Jupiter DCA (sunset)")
        self.assertEqual(
            r["program_id"],
            "DCA265Vj8a9CEuX1eb1LWRnDT7uK6q1xMipnNyatn23M")
        self.assertEqual(r["program"]["bytecode_len"], 1043392)
        self.assertEqual(r["elf"]["text_len"], 636376)
        self.assertEqual(r["program"]["deployed_slot"],
                         321636439)
        # Live off-curve PDA upgrade authority; which program
        # derives it, and any threshold, members or timelock
        # behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "CvQZZ23qYDWF2RUpxYJ8y9K4skmuvYEEjH7fK58jtipQ")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        # No verified-build record under the authority;
        # absence is pinned, so one appearing stales this
        # receipt. No rebuild is run and source
        # correspondence is unchecked.
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])


    def test_mango_v4_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "mango-v4-2026-12-28.json")
        r = json.loads(path.read_text())
        # ID verified directly in the official
        # blockworks-foundation/mango-v4 repo at issuance:
        # programs/mango-v4/src/lib.rs declare_id! and
        # ts/client/src/constants/index.ts mainnet-beta
        # constant, commit
        # ee671d24bb4f9386adc2d146f5180d4760838222.
        # Labelled Jan 2025 DAO wind-down. This pins
        # deployed bytes and authority only; behavior is
        # unchecked and this is not an audit.
        self.assertEqual(
            r["label"], "Mango v4 (Jan 2025 DAO wind-down)")
        self.assertEqual(
            r["program_id"],
            "4MangoMjqJ2firMokCjjGgoK8d4MXcrgL7XJaL3w6fVg")
        self.assertEqual(r["program"]["bytecode_len"], 3585560)
        self.assertEqual(r["elf"]["text_len"], 3276632)
        self.assertEqual(r["program"]["deployed_slot"],
                         330008833)
        # Live off-curve PDA upgrade authority; which program
        # derives it, and any threshold, members or timelock
        # behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "FP4PxqHTVzeG2c6eZd7974F9WvKUSdBeduUK3rjYyvBw")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        # No verified-build record under the authority;
        # absence is pinned, so one appearing stales this
        # receipt. No rebuild is run, so there is no
        # recorded deploy slot to relate to the deployed
        # slot, and source correspondence is unchecked.
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        self.assertEqual(
            r["authority"]["verified_build"]["deployed_slot"],
            330008833)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_spl_name_service_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "spl-name-service-2026-12-28.json")
        r = json.loads(path.read_text())
        # ID verified only in the official Solana Name
        # Service guide (guide.sns.id), which states the
        # program is deployed on Mainnet at this address.
        # This pins deployed bytes and authority only;
        # behavior is unchecked and this is not an audit.
        self.assertEqual(r["label"], "SPL Name Service")
        self.assertEqual(
            r["program_id"],
            "namesLPneVptA9Z5rqUDD9tMTWEJwofgaYwp8cawRkX")
        self.assertEqual(r["program"]["bytecode_len"], 264561)
        self.assertEqual(r["elf"]["text_len"], 95664)
        self.assertEqual(r["program"]["deployed_slot"],
                         229889779)
        # Live on-curve keypair upgrade authority; hardware
        # custody and key sharing are not readable from
        # chain state.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "NAMESwRMGCgyHhZoMZHXz1jNt4VhGUQ69FBiEKPZTSr")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "on-curve keypair")
        # No verified-build record under the authority;
        # absence is pinned, so one appearing stales this
        # receipt. No rebuild is run, so there is no
        # recorded deploy slot to relate to the deployed
        # slot, and source correspondence is unchecked.
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        self.assertEqual(
            r["authority"]["verified_build"]["deployed_slot"],
            229889779)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_spl_account_compression_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "spl-account-compression-2026-12-28.json")
        r = json.loads(path.read_text())
        # ID verified in the official spl-account-compression
        # crate source (docs.rs, version 1.0.0): declare_id!
        # names this address and the security_txt name is
        # "SPL Account Compression", source in
        # solana-labs/solana-program-library. This pins
        # deployed bytes and authority only; behavior is
        # unchecked and this is not an audit.
        self.assertEqual(r["label"],
                         "SPL Account Compression")
        self.assertEqual(
            r["program_id"],
            "cmtDvXumGCrqC1Age74AVPhSRVXJMd8PJS91L8KbNCK")
        self.assertEqual(r["program"]["bytecode_len"],
                         2349040)
        self.assertEqual(r["elf"]["text_len"], 2056432)
        self.assertEqual(r["program"]["deployed_slot"],
                         296189225)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it directly; which
        # program derives it, and any threshold, members
        # or timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "F3S4PD17Eo3FyCMropzDLCpBFuQuBmufUVBBdKEHbQFT")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        # No verified-build record under the authority;
        # absence is pinned, so one appearing stales this
        # receipt. No rebuild is run, so there is no
        # recorded deploy slot to relate to the deployed
        # slot, and source correspondence is unchecked.
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        self.assertEqual(
            r["authority"]["verified_build"]["deployed_slot"],
            296189225)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_metaplex_auction_house_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-auction-house-2026-12-28.json")
        r = json.loads(path.read_text())
        # ID verified in the official mpl-auction-house
        # crate source (docs.rs, version 1.3.5):
        # anchor_lang::declare_id! names this address,
        # corroborated by Metaplex's official-links page
        # (Auction House row). This pins deployed bytes
        # and authority only; behavior is unchecked and
        # this is not an audit.
        self.assertEqual(r["label"],
                         "Metaplex Auction House")
        self.assertEqual(
            r["program_id"],
            "hausS13jsjafwWwGqZTUQRmWyvyxn9EQpqMwV1PBBmk")
        self.assertEqual(r["program"]["bytecode_len"],
                         1219760)
        self.assertEqual(r["elf"]["text_len"], 956264)
        self.assertEqual(r["program"]["deployed_slot"],
                         300258156)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it directly; which
        # program derives it, and any threshold, members
        # or timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        # No verified-build record under the authority;
        # absence is pinned, so one appearing stales this
        # receipt. No rebuild is run, so there is no
        # recorded deploy slot to relate to the deployed
        # slot, and source correspondence is unchecked.
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        self.assertEqual(
            r["authority"]["verified_build"]["deployed_slot"],
            300258156)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_metaplex_token_auth_rules_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-token-auth-rules-2026-12-28.json")
        r = json.loads(path.read_text())
        # ID verified directly in the official Metaplex
        # repo metaplex-foundation/mpl-token-auth-rules,
        # programs/token-auth-rules/src/lib.rs:
        # solana_program::declare_id! names this address.
        # This pins deployed bytes and authority only;
        # behavior is unchecked and this is not an audit.
        self.assertEqual(r["label"],
                         "Metaplex Token Auth Rules")
        self.assertEqual(
            r["program_id"],
            "auth9SigNpDKz4sJJ1DfCTuZrZNSAgh9sFD3rboVmgg")
        self.assertEqual(r["program"]["bytecode_len"],
                         1246288)
        self.assertEqual(r["elf"]["text_len"], 620024)
        self.assertEqual(r["program"]["deployed_slot"],
                         208810372)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it directly; which
        # program derives it, and any threshold, members
        # or timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        # No verified-build record under the authority;
        # absence is pinned, so one appearing stales this
        # receipt. No rebuild is run, so there is no
        # recorded deploy slot to relate to the deployed
        # slot, and source correspondence is unchecked.
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        self.assertEqual(
            r["authority"]["verified_build"]["deployed_slot"],
            208810372)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])


    def test_metaplex_gumdrop_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-gumdrop-2026-12-28.json")
        r = json.loads(path.read_text())
        # ID verified directly in the official Metaplex
        # repo metaplex-foundation/mpl-gumdrop README,
        # Programs list: Mpl Gumdrop names this address.
        # This pins deployed bytes and authority only;
        # behavior is unchecked and this is not an audit.
        self.assertEqual(r["label"],
                         "Metaplex Gumdrop")
        self.assertEqual(
            r["program_id"],
            "gdrpGjVffourzkdDRrQmySw4aTHr8a3xmQzzxSwFD1a")
        self.assertEqual(r["program"]["bytecode_len"],
                         918320)
        self.assertEqual(r["elf"]["text_len"], 471344)
        self.assertEqual(r["program"]["deployed_slot"],
                         139569546)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it directly; which
        # program derives it, and any threshold, members
        # or timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        # No verified-build record under the authority;
        # absence is pinned, so one appearing stales this
        # receipt. No rebuild is run, so there is no
        # recorded deploy slot to relate to the deployed
        # slot, and source correspondence is unchecked.
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        self.assertEqual(
            r["authority"]["verified_build"]["deployed_slot"],
            139569546)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])


    def test_metaplex_mpl_hybrid_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-mpl-hybrid-2026-12-28.json")
        r = json.loads(path.read_text())
        # ID verified directly in the official Metaplex
        # Developer Hub official-links table
        # (metaplex.com/docs/official-links): the
        # MPL-Hybrid row names this address.
        # This pins deployed bytes and authority only;
        # behavior is unchecked and this is not an audit.
        self.assertEqual(r["label"],
                         "Metaplex MPL-Hybrid")
        self.assertEqual(
            r["program_id"],
            "MPL4o4wMzndgh8T1NVDxELQCj5UQfYTYEkabX3wNKtb")
        self.assertEqual(r["program"]["bytecode_len"],
                         630752)
        self.assertEqual(r["elf"]["text_len"], 566912)
        self.assertEqual(r["program"]["deployed_slot"],
                         459338763)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it directly; which
        # program derives it, and any threshold, members
        # or timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        # No verified-build record under the authority;
        # absence is pinned, so one appearing stales this
        # receipt. No rebuild is run, so there is no
        # recorded deploy slot to relate to the deployed
        # slot, and source correspondence is unchecked.
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        self.assertEqual(
            r["authority"]["verified_build"]["deployed_slot"],
            459338763)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])


    def test_metaplex_auctioneer_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-auctioneer-2026-12-28.json")
        r = json.loads(path.read_text())
        # ID verified directly in the official Metaplex
        # Developer Hub official-links table
        # (metaplex.com/docs/official-links): the
        # Auctioneer row names this address.
        # This pins deployed bytes and authority only;
        # behavior is unchecked and this is not an audit.
        self.assertEqual(r["label"],
                         "Metaplex Auctioneer")
        self.assertEqual(
            r["program_id"],
            "neer8g6yJq2mQM6KbnViEDAD4gr3gRZyMMf4F2p3MEh")
        self.assertEqual(r["program"]["bytecode_len"],
                         1146864)
        self.assertEqual(r["elf"]["text_len"], 545888)
        self.assertEqual(r["program"]["deployed_slot"],
                         191047269)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it directly; which
        # program derives it, and any threshold, members
        # or timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        # No verified-build record under the authority;
        # absence is pinned, so one appearing stales this
        # receipt. No rebuild is run, so there is no
        # recorded deploy slot to relate to the deployed
        # slot, and source correspondence is unchecked.
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        self.assertEqual(
            r["authority"]["verified_build"]["deployed_slot"],
            191047269)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])


    def test_metaplex_hydra_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-hydra-2026-12-28.json")
        r = json.loads(path.read_text())
        # ID verified directly in the official Metaplex
        # Developer Hub official-links table
        # (metaplex.com/docs/official-links): the Hydra
        # row names this address, and the Hydra overview
        # page (metaplex.com/docs/smart-contracts/hydra)
        # names it as the mainnet program ID.
        # This pins deployed bytes and authority only;
        # behavior is unchecked and this is not an audit.
        self.assertEqual(r["label"],
                         "Metaplex Hydra")
        self.assertEqual(
            r["program_id"],
            "hyDQ4Nz1eYyegS6JfenyKwKzYxRsCWCriYSAjtzP4Vg")
        self.assertEqual(r["program"]["bytecode_len"],
                         1192512)
        self.assertEqual(r["elf"]["text_len"], 557416)
        self.assertEqual(r["program"]["deployed_slot"],
                         454256813)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it directly; which
        # program derives it, and any threshold, members
        # or timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        # No verified-build record under the authority;
        # absence is pinned, so one appearing stales this
        # receipt. No rebuild is run, so there is no
        # recorded deploy slot to relate to the deployed
        # slot, and source correspondence is unchecked.
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        self.assertEqual(
            r["authority"]["verified_build"]["deployed_slot"],
            454256813)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])


    def test_metaplex_inscription_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-inscription-2026-12-28.json")
        r = json.loads(path.read_text())
        # ID verified directly in the official Metaplex
        # Developer Hub official-links table
        # (metaplex.com/docs/official-links): the
        # Inscriptions row names this address. The
        # Inscription overview page
        # (metaplex.com/docs/smart-contracts/inscription)
        # carries no sunset or wind-down label.
        # This pins deployed bytes and authority only;
        # behavior is unchecked and this is not an audit.
        self.assertEqual(r["label"],
                         "Metaplex Inscription")
        self.assertEqual(
            r["program_id"],
            "1NSCRfGeyo7wPUazGbaPBUsTM49e1k2aXewHGARfzSo")
        self.assertEqual(r["program"]["bytecode_len"],
                         627408)
        self.assertEqual(r["elf"]["text_len"], 161464)
        self.assertEqual(r["program"]["deployed_slot"],
                         242222322)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it directly; which
        # program derives it, and any threshold, members
        # or timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        # No verified-build record under the authority;
        # absence is pinned, so one appearing stales this
        # receipt. No rebuild is run, so there is no
        # recorded deploy slot to relate to the deployed
        # slot, and source correspondence is unchecked.
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        self.assertEqual(
            r["authority"]["verified_build"]["deployed_slot"],
            242222322)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])


    def test_circle_cctp_token_messenger_minter_v2_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "circle-cctp-token-messenger-minter-v2"
                  "-2026-12-29.json")
        r = json.loads(path.read_text())
        # ID verified directly in Circle's official CCTP
        # docs (developers.circle.com/cctp/references/
        # solana-programs): the mainnet program addresses
        # table names TokenMessengerMinterV2 at this
        # address, domain 5. This pins deployed bytes and
        # authority only; behavior is unchecked and this
        # is not an audit.
        self.assertEqual(
            r["label"],
            "Circle CCTP TokenMessengerMinterV2")
        self.assertEqual(
            r["program_id"],
            "CCTPV2vPZJS2u2BBsUoscuikbYjnpFmbFsvVuJdgUMQe")
        self.assertEqual(r["program"]["bytecode_len"],
                         716232)
        self.assertEqual(r["elf"]["text_len"], 645064)
        self.assertEqual(r["program"]["deployed_slot"],
                         343322709)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        # Live upgrade authority is an on-curve keypair: a
        # private key can sign for it directly; hardware
        # custody and key sharing are not readable.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "HaxwvTGZFT7K8yvQKaUNZxyD593jr4gXCppu4uqQhyXK")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "on-curve keypair")
        # No verified-build record under the authority;
        # absence is pinned, so one appearing stales this
        # receipt. No rebuild is run, so source
        # correspondence is unchecked.
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        self.assertEqual(
            r["authority"]["verified_build"]["deployed_slot"],
            343322709)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_wormhole_token_bridge_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "wormhole-token-bridge-2026-12-29.json")
        r = json.loads(path.read_text())
        # ID verified directly in the official
        # wormhole-foundation/wormhole-sdk-ts repo at
        # e0b58162f2181e854a92d67d471ae4adb3cc6374:
        # core/base/src/constants/contracts/
        # tokenBridge.ts lists Mainnet Solana at this
        # address. This is the Token Bridge program,
        # distinct from Wormhole Core (receipt #25,
        # worm2ZoG2kUd4vFXhvjh93UUH596ayRfgQ2MgjNMTth,
        # listed separately in contracts/core.ts). This
        # pins deployed bytes and authority only;
        # behavior is unchecked and this is not an audit.
        self.assertEqual(r["label"],
                         "Wormhole Token Bridge")
        self.assertEqual(
            r["program_id"],
            "wormDTUJ6AWPNvk59vGQbDvGJmqbDTdgWgAqcLBCgUb")
        self.assertEqual(r["program"]["bytecode_len"],
                         1198528)
        self.assertEqual(r["elf"]["text_len"], 472504)
        self.assertEqual(r["program"]["deployed_slot"],
                         377952237)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it; which program
        # derives it, and any threshold, members or
        # timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "DHyAcRbFpRWTkcsAsfwQpbABXvtjs6bQ1dq5ScNhRDoQ")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        # No verified-build record under the authority;
        # absence is pinned, so one appearing stales this
        # receipt. No rebuild is run, so source
        # correspondence is unchecked.
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        self.assertEqual(
            r["authority"]["verified_build"]["deployed_slot"],
            377952237)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])


    def test_mpl_account_compression_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "mpl-account-compression-2026-12-29.json")
        r = json.loads(path.read_text())
        # ID verified directly in the official
        # metaplex-foundation/mpl-account-compression
        # repo at 606dc0662fcf69a7e4536949cbef7ce803015bf9:
        # programs/account-compression/src/lib.rs
        # declare_id! names this address, and Anchor.toml
        # maps mpl_account_compression to it. The README
        # states this is a modified fork of the Solana
        # Labs account-compression program, deployed
        # separately: this is MPL Account Compression,
        # distinct from SPL Account Compression
        # (receipt #44,
        # cmtDvXumGCrqC1Age74AVPhSRVXJMd8PJS91L8KbNCK)
        # and from Metaplex Bubblegum (receipt #30,
        # BGUMAp9Gq7iTEuizy4pqaxsTyUCBK68MDfK752saRPUY),
        # which uses a compression program rather than
        # being one. Primary candidate SPL Token Swap
        # was not issued: its declare_id in the archived
        # solana-labs/solana-program-library token-swap
        # source is not a deployed mainnet program
        # (empty system-owned account). This pins
        # deployed bytes and authority only; behavior
        # is unchecked and this is not an audit.
        self.assertEqual(r["label"],
                         "MPL Account Compression")
        self.assertEqual(
            r["program_id"],
            "mcmt6YrQEMKw8Mw43FmpRLmf7BqRnFMKmAcbxE3xkAW")
        self.assertEqual(r["program"]["bytecode_len"],
                         2179480)
        self.assertEqual(r["elf"]["text_len"], 2056376)
        self.assertEqual(r["program"]["deployed_slot"],
                         339792668)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it; which program
        # derives it, and any threshold, members or
        # timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        # No verified-build record under the authority;
        # absence is pinned, so one appearing stales this
        # receipt. No rebuild is run, so source
        # correspondence is unchecked.
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        self.assertEqual(
            r["authority"]["verified_build"]["deployed_slot"],
            339792668)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_metaplex_candy_machine_v3_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-candy-machine-v3-2026-12-29.json")
        r = json.loads(path.read_text())
        # ID verified directly on the official Metaplex
        # official-links page (metaplex.com/docs/
        # official-links) at issuance: its table maps
        # "Candy Machine v3" to this address. The official
        # Candy Machine docs overview states Candy
        # Machine is deprecated and no longer actively
        # maintained, and that the documentation refers
        # to Candy Machine V3, which mints Token
        # Metadata NFTs: this is the legacy program,
        # distinct from Metaplex Core Candy Machine
        # (receipt #35,
        # CMACYFENjoBMHzapRXyo1JZkVS6EtaDDzkjMrmQLvr4J)
        # and from Metaplex Core Candy Guard (receipt
        # #39,
        # CMAGAKJ67e9hRZgfC5SFTbZH8MgEmtqazKXjmkaJjWTJ).
        # This pins deployed bytes and authority only;
        # behavior is unchecked and this is not an audit.
        self.assertEqual(
            r["label"],
            "Metaplex Candy Machine v3 (legacy, deprecated)")
        self.assertEqual(
            r["program_id"],
            "CndyV3LdqHUfDLmE5naZjVN8rBZz4tqhdefbAnjHG3JR")
        self.assertEqual(r["program"]["bytecode_len"],
                         878192)
        self.assertEqual(r["elf"]["text_len"], 730224)
        self.assertEqual(r["program"]["deployed_slot"],
                         237719400)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it; which program
        # derives it, and any threshold, members or
        # timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        # No verified-build record under the authority;
        # absence is pinned, so one appearing stales this
        # receipt. No rebuild is run, so source
        # correspondence is unchecked.
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        self.assertEqual(
            r["authority"]["verified_build"]["deployed_slot"],
            237719400)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_metaplex_candy_guard_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-candy-guard-2026-12-29.json")
        r = json.loads(path.read_text())
        # ID verified directly on the official Metaplex
        # official-links page (metaplex.com/docs/
        # official-links) at issuance: its table maps
        # "Candy Guard" to this address, on a separate
        # row from "Core Candy Guard". The official
        # Candy Machine guards docs page carries the
        # banner that Candy Machine is deprecated and
        # no longer actively maintained; this guard
        # program is its legacy companion, distinct
        # from Metaplex Core Candy Guard (receipt #39,
        # CMAGAKJ67e9hRZgfC5SFTbZH8MgEmtqazKXjmkaJjWTJ)
        # and from Metaplex Candy Machine v3 (receipt
        # #55,
        # CndyV3LdqHUfDLmE5naZjVN8rBZz4tqhdefbAnjHG3JR).
        # This pins deployed bytes and authority only;
        # behavior is unchecked and this is not an audit.
        self.assertEqual(
            r["label"],
            "Metaplex Candy Guard (legacy, deprecated)")
        self.assertEqual(
            r["program_id"],
            "Guard1JwRhJkVH6XZhzoYxeBVQe872VH6QggF4BWmS9g")
        self.assertEqual(r["program"]["bytecode_len"],
                         1279664)
        self.assertEqual(r["elf"]["text_len"], 900776)
        self.assertEqual(r["program"]["deployed_slot"],
                         234564527)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it; which program
        # derives it, and any threshold, members or
        # timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        # No verified-build record under the authority;
        # absence is pinned, so one appearing stales this
        # receipt. No rebuild is run, so source
        # correspondence is unchecked.
        self.assertEqual(
            r["authority"]["verified_build"]["status"],
            "absent")
        self.assertEqual(
            r["authority"]["verified_build"]["deployed_slot"],
            234564527)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_spl_single_pool_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "spl-single-pool-2026-12-29.json")
        r = json.loads(path.read_text())
        # ID verified directly in the official
        # solana-program/single-pool repo at issuance:
        # program/src/lib.rs carries
        # solana_pubkey::declare_id!(
        # "SVSPxpvHdN29nkVg9rPapPNDddN5DipNLRUFhyjFThE"),
        # and the README table maps "Single Pool" to the
        # same address and states the deployed BPF program
        # is built with solana-verify. This pins deployed
        # bytes and authority only; behavior is unchecked
        # and this is not an audit.
        self.assertEqual(r["label"], "SPL Single Pool")
        self.assertEqual(
            r["program_id"],
            "SVSPxpvHdN29nkVg9rPapPNDddN5DipNLRUFhyjFThE")
        self.assertEqual(r["program"]["bytecode_len"],
                         254256)
        self.assertEqual(r["elf"]["text_len"], 195328)
        self.assertEqual(r["program"]["deployed_slot"],
                         462954258)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it; which program
        # derives it, and any threshold, members or
        # timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "AeLmXCbPaQHGWRLr2saFsEVfmMNuKnxRAbWCT9P5twgz")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        # Headline check: a verified-build record is
        # present under the current upgrade authority and
        # names the official repo, but its recorded deploy
        # slot predates the current deployment, so as
        # recorded it does not cover these bytes. No
        # rebuild is run, so source correspondence is
        # unchecked.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(
            vb["record"]["git_url"],
            "https://github.com/solana-program/single-pool")
        self.assertEqual(
            vb["record"]["commit"],
            "f7670b19d94fe9aa7133bbebb45ec1cc90112c6d")
        self.assertEqual(
            vb["record"]["recorded_deploy_slot"], 408388782)
        self.assertEqual(vb["deployed_slot"], 462954258)
        self.assertEqual(vb["deploy_slot_relation"],
                         "recorded-before-deployment")
        self.assertTrue(vb["signer_matches_authority"])
        self.assertTrue(vb["address_matches_program"])
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        self.assertEqual(
            [p["exists"] for p in r["metadata"]["pins"]],
            [False, False])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_metaplex_genesis_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-genesis-2026-12-29.json")
        r = json.loads(path.read_text())
        # ID verified at issuance on the official Metaplex
        # official-links page
        # (https://www.metaplex.com/docs/official-links),
        # which maps "Genesis" to
        # GNS1S5J5AspKXgpjz6SvKL66kPaKWAhaGRhCqPRxii2B.
        # Genesis is the current Metaplex token-launch
        # program, not a legacy/deprecated one. This pins
        # deployed bytes and authority only; behavior is
        # unchecked and this is not an audit.
        self.assertEqual(r["label"], "Metaplex Genesis")
        self.assertEqual(
            r["program_id"],
            "GNS1S5J5AspKXgpjz6SvKL66kPaKWAhaGRhCqPRxii2B")
        self.assertEqual(r["program"]["bytecode_len"],
                         955616)
        self.assertEqual(r["elf"]["text_len"], 900608)
        self.assertEqual(r["program"]["deployed_slot"],
                         481581875)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it; which program
        # derives it, and any threshold, members or
        # timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        # Headline check: a verified-build record is
        # present under the current upgrade authority and
        # names the official Metaplex genesis repo, but
        # its recorded deploy slot predates the current
        # deployment, so as recorded it does not cover
        # these bytes. No rebuild is run, so source
        # correspondence is unchecked.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(
            vb["record"]["git_url"],
            "https://github.com/metaplex-foundation/"
            "genesis.git")
        self.assertEqual(
            vb["record"]["commit"],
            "ad1747aebea3b57faa58ca3f9ebf0e6d951908ec")
        self.assertEqual(
            vb["record"]["recorded_deploy_slot"], 465975685)
        self.assertEqual(vb["deployed_slot"], 481581875)
        self.assertEqual(vb["deploy_slot_relation"],
                         "recorded-before-deployment")
        self.assertTrue(vb["signer_matches_authority"])
        self.assertTrue(vb["address_matches_program"])
        # Canonical IDL metadata present (mutable, metadata
        # authority none, differing from the upgrade
        # authority; contents hashed, not parsed);
        # canonical security metadata absent, absence
        # pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [True, False])
        self.assertEqual(pins[0]["seed"], "idl")
        self.assertTrue(pins[0]["mutable"])
        self.assertIsNone(pins[0]["authority"])
        self.assertFalse(
            pins[0]["authority_matches_upgrade"])
        self.assertEqual(pins[1]["seed"], "security")
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_metaplex_token_entangler_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-token-entangler-2026-12-29.json")
        r = json.loads(path.read_text())
        # ID verified at issuance from declare_id! in the
        # official Metaplex repo
        # (metaplex-foundation/metaplex-program-library,
        # token-entangler/program/src/lib.rs), which maps
        # Token Entangler to
        # qntmGodpGkrM42mN68VCZHXnKqDCT8rdY23wFcXCLPd.
        # The official Metaplex docs call Token Entangler
        # deprecated and no longer actively maintained, so
        # the label says legacy, deprecated; it is not on
        # the official-links page. This pins deployed bytes
        # and authority only; behavior is unchecked and
        # this is not an audit.
        self.assertEqual(
            r["label"],
            "Metaplex Token Entangler (legacy, deprecated)")
        self.assertEqual(
            r["program_id"],
            "qntmGodpGkrM42mN68VCZHXnKqDCT8rdY23wFcXCLPd")
        self.assertEqual(r["program"]["bytecode_len"],
                         719408)
        self.assertEqual(r["elf"]["text_len"], 337376)
        self.assertEqual(r["program"]["deployed_slot"],
                         139570442)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it; which program
        # derives it, and any threshold, members or
        # timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "off-curve PDA")
        # Headline check: no verified-build record exists
        # under the current upgrade authority; absence is
        # pinned. A record under a different signer is not
        # read, and no rebuild is run, so source
        # correspondence is unchecked.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "9u3v1FvtbsiipuaJeUjqgEzGyHVp1ii2imDM56xJWrVF")
        self.assertEqual(vb["deployed_slot"], 139570442)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_metaplex_fair_launch_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-fair-launch-2026-12-29.json")
        r = json.loads(path.read_text())
        # ID verified at issuance from declare_id! in the
        # official Metaplex repo
        # (metaplex-foundation/florida,
        # fair-launch/src/lib.rs), which maps Fair Launch
        # to faircnAB9k59Y4TXmLabBULeuTLgV7TkGMGNkjnA15j.
        # Florida is Metaplex's program graveyard: its
        # README says programs moved there are retired and
        # no longer maintained, so the label says legacy,
        # retired. This pins deployed bytes and authority
        # only; behavior is unchecked and this is not an
        # audit.
        self.assertEqual(
            r["label"],
            "Metaplex Fair Launch (legacy, retired)")
        self.assertEqual(
            r["program_id"],
            "faircnAB9k59Y4TXmLabBULeuTLgV7TkGMGNkjnA15j")
        self.assertEqual(r["program"]["bytecode_len"],
                         1105904)
        self.assertEqual(r["elf"]["text_len"], 695048)
        self.assertEqual(r["program"]["deployed_slot"],
                         99634413)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        # Live upgrade authority is an on-curve keypair: a
        # private key can sign for it directly; hardware
        # custody and key sharing are not readable.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "AqH29mZfQFgRpfwaPoTMWSKJ5kqauoc1FwVBRksZyQrt")
        self.assertEqual(
            r["authority"]["classification"]["classification"],
            "on-curve keypair")
        # Headline check: no verified-build record exists
        # under the current upgrade authority; absence is
        # pinned. A record under a different signer is not
        # read, and no rebuild is run, so source
        # correspondence is unchecked.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "CyzrWgNUjnHfMKA8qwgBMn8smdwhkP3Q4vdQtgxNRkEZ")
        self.assertEqual(vb["deployed_slot"], 99634413)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_spl_feature_proposal_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "spl-feature-proposal-2026-12-29.json")
        r = json.loads(path.read_text())
        # ID verified at issuance from declare_id! in the
        # official solana-program repo
        # (solana-program/feature-proposal,
        # program/src/lib.rs), which maps SPL Feature
        # Proposal to
        # Feat1YXHhH6t1juaWF74WLcfv4XoNocjXA6sPWHNgAse.
        # Distinct from the native feature-activation
        # mechanism and from every earlier receipt: this
        # is the stake-weighted community-vote program,
        # and no earlier checked-in receipt pins this ID.
        # This pins deployed bytes and authority only;
        # behavior is unchecked and this is not an audit.
        self.assertEqual(r["label"], "SPL Feature Proposal")
        self.assertEqual(
            r["program_id"],
            "Feat1YXHhH6t1juaWF74WLcfv4XoNocjXA6sPWHNgAse")
        self.assertEqual(r["program"]["bytecode_len"],
                         191328)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "50894773b17fe9dfae0950d11356a6fb19505338065"
            "cced404ac2e48f57b8ce9")
        self.assertEqual(r["elf"]["text_len"], 163424)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        # Immutable loader: there is no upgrade authority,
        # on-curve or off-curve, so the loader cannot
        # replace these bytes and no deployed slot is
        # recorded in a programdata account.
        self.assertEqual(r["program"]["loader"],
                         "immutable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoader2111111111111111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r["program"]["deployed_slot"])
        self.assertIsNone(
            r["program"]["upgrade_authority"])
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"], "none")
        self.assertIsNone(cls["authority"])
        self.assertIsNone(cls["on_curve"])
        # Headline check: with no upgrade authority the
        # verified-build record address is not derivable,
        # so no record is read and absence is not claimed;
        # whether a record predates deployment therefore
        # does not arise, and no rebuild is run.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "not-derivable")
        self.assertNotIn("address", vb)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["3CFikzZzA7N9V7r5e684EmtnGuQ2mCav6jg9cyjTVHbN",
             "F8DTW5Mdrpc95Tc3JmtfNyvp5j8KL1hPZumTtoosRWve"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_metaplex_fusion_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-fusion-2026-12-29.json")
        r = json.loads(path.read_text())
        # ID verified at issuance from declare_id! in the
        # official Metaplex repo
        # (metaplex-foundation/mpl-trifle,
        # programs/trifle/src/lib.rs), which maps the
        # Trifle program to
        # trifMWutwBxkSuatmpPVnEe7NoE3BJKgjVi8sSyoXWX.
        # Official Metaplex docs say Fusion is powered by
        # the Trifle Program and is deprecated and no
        # longer actively maintained, so the label says
        # deprecated. Distinct from Token Metadata (whose
        # escrow extension Trifle builds on) and from
        # every earlier receipt: no earlier checked-in
        # receipt pins this ID. This pins deployed bytes
        # and authority only; behavior is unchecked and
        # this is not an audit.
        self.assertEqual(
            r["label"],
            "Metaplex Fusion (Trifle, deprecated)")
        self.assertEqual(
            r["program_id"],
            "trifMWutwBxkSuatmpPVnEe7NoE3BJKgjVi8sSyoXWX")
        self.assertEqual(r["program"]["bytecode_len"],
                         740128)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "0306e6e3c44881bb1df276dec40d4b2582fa7f364ff13"
            "e34d9af576a27cca03b")
        self.assertEqual(r["elf"]["text_len"], 393168)
        self.assertEqual(r["program"]["deployed_slot"],
                         198339760)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it directly. Which
        # program derives it, and any threshold, members
        # or timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        # Headline check: no verified-build record exists
        # under the current upgrade authority; absence is
        # pinned. A record under a different signer is not
        # read, and no rebuild is run, so source
        # correspondence is unchecked.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "83p3KpCPFMaJb5P11UXvSeRnwh6fiX34jnzMDiZU7r8z")
        self.assertEqual(vb["deployed_slot"], 198339760)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["CqGQoU6RjKCd4t5eG3poa2CCa2Jojcai6UymRTKTFbMH",
             "FXvoQzibMcyLi2qhpDHRHb39JCpGvejMNcJ9nEoaWLAW"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_spl_record_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "spl-record-2026-12-30.json")
        r = json.loads(path.read_text())
        # ID verified at issuance from the official
        # solana-program/record repo README Deployment
        # section, which states the record program is
        # deployed on Mainnet Beta with program ID
        # recr1L3PCGKLbckBqMNcJhuuyU1zgo8nBhfLVsJNwr5.
        # Distinct from every earlier receipt: no earlier
        # checked-in receipt pins this ID. This pins
        # deployed bytes and authority only; behavior is
        # unchecked and this is not an audit.
        self.assertEqual(r["label"], "SPL Record")
        self.assertEqual(
            r["program_id"],
            "recr1L3PCGKLbckBqMNcJhuuyU1zgo8nBhfLVsJNwr5")
        self.assertEqual(r["program"]["bytecode_len"],
                         30552)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "dbc470deb72b63724a7faf7d27c3b82ac6f6f69b6d4"
            "23fa1e8c503ea34beff15")
        self.assertEqual(r["elf"]["text_len"], 24104)
        self.assertEqual(r["program"]["deployed_slot"],
                         356854496)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        # Live upgrade authority is an on-curve keypair:
        # a private key can sign for it directly;
        # hardware custody and key sharing are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "7VaWK6qq7WLBiMQ8TTAGwrFJfAekAwra4UPKr4S5UNjB")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "on-curve keypair")
        self.assertTrue(cls["on_curve"])
        # Headline check: a verified-build record exists
        # under the current upgrade authority and its
        # recorded deploy slot equals the live deployed
        # slot, so it does not predate this deployment.
        # No rebuild is run, so whether the deployed
        # bytes correspond to the recorded repo and
        # commit is unchecked.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(
            vb["address"],
            "CpQ7jGmn8FboAzNJyP8f2pvWFXpZTMkcyeaMsUmLGvFm")
        self.assertEqual(vb["deployed_slot"], 356854496)
        self.assertEqual(vb["deploy_slot_relation"],
                         "equal")
        self.assertEqual(
            vb["record"]["recorded_deploy_slot"],
            356854496)
        self.assertEqual(
            vb["record"]["git_url"],
            "https://github.com/solana-program/record")
        self.assertEqual(
            vb["record"]["commit"],
            "6dee61627718508b75ae676ffe584482e4b86c20")
        self.assertEqual(vb["record"]["version"], "0.4.2")
        self.assertTrue(vb["signer_matches_authority"])
        self.assertTrue(vb["address_matches_program"])
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["6ePRW4TA9oofZEDtkUtkBPrKWx5UZynxi9dax5bfi6Ub",
             "Bc8NPpQ75pMzbp7EtBNoUw4cmKhvdu6kyWMdxADibUvU"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_metaplex_nft_packs_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-nft-packs-2026-12-30.json")
        r = json.loads(path.read_text())
        # ID verified at issuance from declare_id! in the
        # official Metaplex repo
        # (metaplex-foundation/metaplex-program-library,
        # nft-packs/program/src/lib.rs). No official
        # Metaplex deprecated statement for NFT Packs was
        # found at issuance and it remains listed in that
        # repo, so the label carries no legacy/deprecated
        # tag. Distinct from every earlier receipt: no
        # earlier checked-in receipt pins this ID. This
        # pins deployed bytes and authority only; behavior
        # is unchecked and this is not an audit.
        self.assertEqual(r["label"], "Metaplex NFT Packs")
        self.assertEqual(
            r["program_id"],
            "packFeFNZzMfD9aVWL7QbGz1WcU7R9zpf6pvNsw2BLu")
        self.assertEqual(r["program"]["bytecode_len"],
                         854816)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "64690d0b406a4f09a4fa34d0ab97d8331ee4d96d"
            "dae56f861b70f6360b9f89c2")
        self.assertEqual(r["elf"]["text_len"], 292880)
        self.assertEqual(r["program"]["deployed_slot"],
                         145403496)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it directly; which
        # program derives it and any threshold, members
        # or timelock behind it are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        # No verified-build record under the current
        # upgrade authority; absence pinned, a record
        # under a different signer is not read, and no
        # rebuild is run.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "92Nf8q1E6zUSezZdk4mjMuRv993VMxPKBnDzXtZHHGcS")
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["4FDsdtaiw5smz4E47ZM6BV6C8d6iucvpEfECUB9pJkpf",
             "28zPaGc7EJvkWxHDWYG3u3du2geqSYaeuw6EHi7FS9LU"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_mpl_noop_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "mpl-noop-2026-12-30.json")
        r = json.loads(path.read_text())
        # Primary candidate SPL Token Lending was not
        # issued: there is no solana-program/token-lending
        # repo (the archived solana-labs
        # solana-program-library README migrated list does
        # not include token-lending), so no official
        # solana-program declare_id!/README ID exists to
        # verify against. Fallback MPL Noop: ID verified
        # at issuance from declare_id! in the official
        # Metaplex repo
        # (metaplex-foundation/mpl-account-compression at
        # 606dc0662fcf69a7e4536949cbef7ce803015bf9,
        # programs/noop/src/lib.rs), with the same address
        # as the Anchor.toml test genesis program and
        # mpl-noop listed in that repo README. Distinct
        # from SPL Account Compression, MPL Account
        # Compression and Metaplex Bubblegum, and from
        # every earlier receipt: no earlier checked-in
        # receipt pins this ID. This pins deployed bytes
        # and authority only; behavior is unchecked and
        # this is not an audit.
        self.assertEqual(r["label"], "MPL Noop")
        self.assertEqual(
            r["program_id"],
            "mnoopTCrg4p8ry25e4bcWA9XZjbNjMTfgYVGGEdRsf3")
        self.assertEqual(r["program"]["bytecode_len"],
                         19152)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "10d275edf5a3181eb4ac187c07d37efd0279c7a6"
            "fe0cb222b1ac97804bc14b8b")
        self.assertEqual(r["elf"]["text_len"], 15496)
        self.assertEqual(r["program"]["deployed_slot"],
                         339787184)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it directly; which
        # program derives it, and any threshold, members
        # or timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        # No verified-build record under the current
        # upgrade authority; absence pinned, a record
        # under a different signer is not read, and no
        # rebuild is run.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "7DmiB3oXizeJrnvZkidS8czr1yNMLffNu1V4pcrdX7jA")
        self.assertEqual(vb["deployed_slot"], 339787184)
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["5eo86EqCc33CMNtmv2P8ErPA84wY3RdQjBptGGQHkoi6",
             "AQBPjbPMsVUKiz1QArG8uSTAZpsQDhd6W9XHzpm5qynR"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])


    def test_zk_elgamal_proof_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "zk-elgamal-proof-2026-12-30.json")
        r = json.loads(path.read_text())
        # Receipt #66. ID verified at issuance from the
        # official solana-program/zk-elgamal-proof repo at
        # 6366a8acbe66f5263c41edc81c7eb43b17649e26:
        # interface/Cargo.toml [package.metadata.solana]
        # program-id, with interface/src/lib.rs calling it
        # "The native ZK ElGamal proof program" and
        # re-exporting solana_sdk_ids::zk_elgamal_proof_
        # program::{check_id, id, ID}. The candidate ID
        # was not trusted from memory. Fallback Binary
        # Option was checked and not used: its official
        # declare_id! in the archived solana-labs
        # solana-program-library (binary-option/program/
        # src/lib.rs) is
        # betw959P4WToez4DkuXwNsJszqbpe3HuY56AcG5yevx, but
        # on mainnet that account is system-owned,
        # non-executable and empty, so it is not a live
        # program to receipt. This program is native/
        # builtin with no on-chain ELF, so the receipt
        # labels it exactly and pins the 24-byte account
        # nameplate only; the hash does not pin the
        # validator implementation, validator version and
        # feature-gate state are unchecked, behavior is
        # unchecked, and this is not an audit. Distinct
        # from every earlier receipt: no earlier
        # checked-in receipt pins this ID.
        self.assertEqual(r["label"], "ZK ElGamal Proof")
        self.assertEqual(
            r["program_id"],
            "ZkE1Gama1Proof11111111111111111111111111111")
        self.assertEqual(r["program"]["loader"], "native")
        self.assertEqual(
            r["program"]["owner"],
            "NativeLoader1111111111111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        self.assertFalse(r["program"]["is_elf"])
        self.assertIsNone(r["elf"])
        self.assertEqual(
            r["program"]["native_nameplate"],
            "zk_elgamal_proof_program")
        self.assertEqual(r["program"]["bytecode_len"], 24)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "823847f35c17abb45e5a2ac63f3465cfb1a940ed4463"
            "d6c5cd511c430bd04aec")
        self.assertIsNone(r["program"]["programdata"])
        self.assertIsNone(r["program"]["deployed_slot"])
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        # No upgrade authority exists to classify on/off
        # curve; classification is none, and the program
        # is not immutable because validator software and
        # feature gates select the implementation.
        self.assertIsNone(
            r["program"]["upgrade_authority"])
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"], "none")
        self.assertIsNone(cls["authority"])
        self.assertIsNone(cls["on_curve"])
        self.assertFalse(r["inventory"]["immutable"])
        self.assertEqual(r["inventory"]["keys"], [])
        # No verified-build record is derivable without an
        # upgrade authority; absence is not claimed and no
        # rebuild is run.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "not-derivable")
        self.assertIn("native/builtin", vb["reason"])
        # Canonical IDL and security metadata both absent;
        # absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["E61EZ3CXMkfNznwiogP1wK5JkPKNnNWciaSUvaswsZoJ",
             "HbEF6DsJYvvgFrSXXHDiAECNkabUybZgYbAgEkXD7ecW"])
        self.assertIn(
            "does not pin the validator implementation",
            r["attestation"]["statement"])
        self.assertTrue(any(
            "validator software version" in item
            for item in r["unchecked"]))
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])
        self.assertEqual(
            receipt.audit_receipt(r)["status"],
            "consistent")

    def test_jito_vault_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "jito-vault-2026-12-30.json")
        r = json.loads(path.read_text())
        # Receipt #67. Official Jito docs show two
        # different vault IDs, so docs alone were not
        # trusted. ID verified at issuance from the
        # official jito-foundation/restaking repo at
        # 3ca67182bc6294edf996dc13508555a80bc1fbe1:
        # vault_program/src/lib.rs declares
        # declare_id!(env!("VAULT_PROGRAM_ID")), and
        # that variable is set to this ID in both
        # .cargo/config.toml and config/program.env,
        # with the same address in idl/jito_vault.json.
        # The deployed mainnet account lines up:
        # executable, non-empty, upgradeable loader.
        # Distinct from Jito Tip Distribution (#20)
        # and from every earlier receipt: no earlier
        # checked-in receipt pins this ID. This pins
        # deployed bytes and authority only; behavior
        # is unchecked and this is not an audit.
        self.assertEqual(r["label"], "Jito Vault")
        self.assertEqual(
            r["program_id"],
            "Vau1t6sLNxnzB7ZDsef8TLbPLfyZMYXH8WTNqUdm"
            "9g8")
        self.assertEqual(r["program"]["bytecode_len"],
                         310752)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "44033e8da94e5fc410a4e93526a1f922939dc999"
            "650b7dc3f9d2233b54208c77")
        self.assertEqual(r["elf"]["text_len"], 286344)
        self.assertEqual(r["program"]["deployed_slot"],
                         482293795)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it directly; which
        # program derives it, and any threshold, members
        # or timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "5eosrve6LktMZgVNszYzebgmmC7BjLK8NoWyRQtcmGTF")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        # No verified-build record under the current
        # upgrade authority; absence pinned, so there
        # is no record to predate the deployment slot.
        # A record under a different signer is not
        # read, and no rebuild is run.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "12P26bBexHqdscatBkp54VjXd3RCKPiY9vT42LBw2vpe")
        self.assertEqual(vb["deployed_slot"], 482293795)
        # Canonical IDL and security metadata both
        # absent; absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["9z96AsFjp4JhpzjKtuy92cwiAsvEbtjsU5xq6ST5bcGJ",
             "AEjBepvLNfXajuc3ABmt8QgtFPQ2hmdKHtEs1zGghxKM"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_mpl_agent_identity_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "mpl-agent-identity-2026-12-30.json")
        r = json.loads(path.read_text())
        # Receipt #68. ID verified at issuance from
        # the official metaplex-foundation/mpl-agent
        # repo at
        # a46fba6a13f079c0bc5d4abd983fe12a95905bd6:
        # programs/mpl-agent-identity/src/lib.rs
        # declares this ID with declare_id!, the same
        # address is in idls/mpl_agent_identity.json
        # and the repo README, and official Metaplex
        # docs list it as the mainnet Agent Identity
        # program. The deployed mainnet account lines
        # up: executable, non-empty, upgradeable
        # loader. Distinct from every earlier receipt:
        # no earlier checked-in receipt pins this ID.
        # Not a legacy program. This pins deployed
        # bytes and authority only; behavior is
        # unchecked and this is not an audit.
        self.assertEqual(r["label"],
                         "MPL Agent Identity")
        self.assertEqual(
            r["program_id"],
            "1DREGFgysWYxLnRnKQnwrxnJQeSMk2HmGaC6whw"
            "2B2p")
        self.assertEqual(r["program"]["bytecode_len"],
                         127176)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "5fd9efad22e3b4bb4af928a2d067030180314be"
            "fb66e641b07f4f54527c2c578")
        self.assertEqual(r["elf"]["text_len"], 105744)
        self.assertEqual(r["program"]["deployed_slot"],
                         409000381)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it directly; which
        # program derives it, and any threshold, members
        # or timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        # No verified-build record under the current
        # upgrade authority; absence pinned, so there
        # is no record to predate the deployment slot.
        # A record under a different signer is not
        # read, and no rebuild is run.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "CB63sPUFWf7hAjQAtvPPcbfqRwpm48V7WkvtoFggmGEp")
        self.assertEqual(vb["deployed_slot"], 409000381)
        # Canonical IDL and security metadata both
        # absent; absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["FfrTxsXWH5bbg6fSkEntvHsE9WY6qSw5WMfnVSSaWLjj",
             "E9Xgw1VVDfqPNPju2SdpLFuiCbBtvErwFPXtWuXrQDNK"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_jito_restaking_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "jito-restaking-2026-12-30.json")
        r = json.loads(path.read_text())
        # Receipt #69. ID verified at issuance from
        # the official jito-foundation/restaking
        # repo at
        # 3ca67182bc6294edf996dc13508555a80bc1fbe1:
        # restaking_program/src/lib.rs declares
        # declare_id!(env!("RESTAKING_PROGRAM_ID")),
        # and that variable is set to this ID in
        # both .cargo/config.toml and
        # config/program.env, with the same address
        # in idl/jito_restaking.json metadata.
        # Docs alone were not trusted. The deployed
        # mainnet account lines up: executable,
        # non-empty, upgradeable loader. Distinct
        # from Jito Vault (#67) and Jito Tip
        # Distribution (#20), and from every
        # earlier receipt: no earlier checked-in
        # receipt pins this ID. Not a legacy
        # program. This pins deployed bytes and
        # authority only; behavior is unchecked
        # and this is not an audit.
        self.assertEqual(r["label"],
                         "Jito Restaking")
        self.assertEqual(
            r["program_id"],
            "RestkWeAVL8fRGgzhfeoqFhsqKRchg6aa1XrcH"
            "96z4Q")
        self.assertEqual(r["program"]["bytecode_len"],
                         192944)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "6ec3a480d17c9e369904e5a41dfb229ba5229f"
            "b966083932a57b57c7123fc7ed")
        self.assertEqual(r["elf"]["text_len"], 174760)
        self.assertEqual(r["program"]["deployed_slot"],
                         482293793)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it directly; which
        # program derives it, and any threshold, members
        # or timelock behind it, are not read. It is the
        # same authority as Jito Vault (#67).
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "5eosrve6LktMZgVNszYzebgmmC7BjLK8NoWyRQtcmGTF")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        # No verified-build record under the current
        # upgrade authority; absence pinned, so there
        # is no record to predate the deployment slot.
        # A record under a different signer is not
        # read, and no rebuild is run.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "HczsRgtTXdUeipgrVsbCzjRc8dZU9nTaz71FSwRdoYFz")
        self.assertEqual(vb["deployed_slot"], 482293793)
        # Canonical IDL and security metadata both
        # absent; absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["DmMKTaA9GbNR5xTjAbz3BvKeE4ND7ve1UkEHHkdMxvzs",
             "CfctrATPiJXpNEa4TC4Q8k8KWEHfyP8mMPSAZ1qtDWmx"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])


    def test_metaplex_fixed_price_sale_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-fixed-price-sale-2026-12-30.json")
        r = json.loads(path.read_text())
        # Receipt #70. Legacy, deprecated program,
        # labelled as such. ID verified at issuance
        # from the official
        # metaplex-foundation/metaplex-program-library
        # repo at
        # 59d2fc725f2006607cba45f1077de5085b4db450:
        # fixed-price-sale/program/src/lib.rs
        # declares this ID in declare_id!. No ID was
        # taken from memory, an aggregator, or docs
        # alone. The deployed mainnet account lines
        # up: executable, non-empty, upgradeable
        # loader, so the fallback was not needed.
        # Distinct from every earlier receipt: no
        # earlier checked-in receipt pins this ID.
        # This pins deployed bytes and authority
        # only; behavior is unchecked and this is
        # not an audit.
        self.assertEqual(
            r["label"],
            "Metaplex Fixed Price Sale "
            "(legacy, deprecated)")
        self.assertEqual(
            r["program_id"],
            "SaLeTjyUa5wXHnGuewUSyJ5JWZaHwz3TxqUnt"
            "CE9czo")
        self.assertEqual(r["program"]["bytecode_len"],
                         1212016)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "fac419747434846539648dbd3966d64bdfe8e5"
            "095432911c2b477df7db9ff83f")
        self.assertEqual(r["elf"]["text_len"], 561536)
        self.assertEqual(r["program"]["deployed_slot"],
                         296141662)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it directly; which
        # program derives it, and any threshold, members
        # or timelock behind it, are not read. It is the
        # same authority as the earlier Metaplex
        # receipts.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        # No verified-build record under the current
        # upgrade authority; absence pinned, so there
        # is no record to predate the deployment slot.
        # A record under a different signer is not
        # read, and no rebuild is run.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "GRjJ4Yr4sc3xTpxRRtDRiRdTtMJ5pa16t3PFcxuuvLNW")
        self.assertEqual(vb["deployed_slot"], 296141662)
        # Canonical IDL and security metadata both
        # absent; absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["621V2KWoRNgdrHAhyKFfcqCsrfk4L9MWiT9EZRo5tH4A",
             "EWYRTdBhgm2qHYVxMQM9GUTJTXAYjYBu2HmfJUuPCMeu"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])


    def test_metaplex_candy_machine_v2_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "metaplex-candy-machine-v2-2026-12-30.json")
        r = json.loads(path.read_text())
        # Receipt #71. Legacy, deprecated program,
        # labelled as such. ID verified at issuance
        # from the official
        # metaplex-foundation/metaplex-program-library
        # repo: candy-machine/program/src/lib.rs
        # declares this ID in declare_id! (read at
        # b1a749e30b26e0f0f650cbb0165283d1fa70f2d7),
        # and candy-machine/program at master
        # 59d2fc725f2006607cba45f1077de5085b4db450 is
        # titled Metaplex Candy Machine V2. No ID was
        # taken from memory, an aggregator, or docs
        # alone. The deployed mainnet account lines
        # up: executable, non-empty, upgradeable
        # loader, so the fallback was not needed.
        # Distinct from every earlier receipt: no
        # earlier checked-in receipt pins this ID.
        # This pins deployed bytes and authority
        # only; behavior is unchecked and this is
        # not an audit.
        self.assertEqual(
            r["label"],
            "Metaplex Candy Machine v2 "
            "(legacy, deprecated)")
        self.assertEqual(
            r["program_id"],
            "cndy3Z4yapfJBmL3ShUp5exZKqR3z33thTze"
            "NMm2gRZ")
        self.assertEqual(r["program"]["bytecode_len"],
                         878160)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "194a6af24b00128953fec5a77cc080887fa586"
            "949ba96a97cb59980d4cdbeb58")
        self.assertEqual(r["elf"]["text_len"], 650256)
        self.assertEqual(r["program"]["deployed_slot"],
                         191972176)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it directly; which
        # program derives it, and any threshold, members
        # or timelock behind it, are not read. It is the
        # same authority as the earlier Metaplex
        # receipts.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        # No verified-build record under the current
        # upgrade authority; absence pinned, so there
        # is no record to predate the deployment slot.
        # A record under a different signer is not
        # read, and no rebuild is run.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "9tTzxzWGKJL3mqCcrDU1GfTVYGXrDLTWJZEznuQxkUjd")
        self.assertEqual(vb["deployed_slot"], 191972176)
        # Canonical IDL and security metadata both
        # absent; absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["GUjNJaBRa3igBbZu9bH4evoTANDh6dhewi8QW2XuHuQi",
             "ConvN6v6PsUvDmciwSoLZTDwnwuvWaPKHFuqD9SH1peW"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_solana_attestation_service_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "solana-attestation-service-2026-12-30.json")
        r = json.loads(path.read_text())
        # Receipt #72. ID verified at issuance from the
        # official solana-foundation/
        # solana-attestation-service repo only: its README
        # Program ID section at master
        # 8b900148b5ddf53ae197e6373648b28304b2c6fd lists
        # this ID and says it can be printed from source
        # with `just program-id`. A differing third-party
        # ID was not used. No ID was taken from memory or
        # an aggregator. The deployed mainnet account
        # lines up: executable, non-empty, upgradeable
        # loader, so the fallback was not needed.
        # Distinct from every earlier receipt: no
        # earlier checked-in receipt pins this ID.
        # This pins deployed bytes and authority
        # only; behavior is unchecked and this is
        # not an audit.
        self.assertEqual(
            r["label"], "Solana Attestation Service")
        self.assertEqual(
            r["program_id"],
            "22zoJMtdu4tQc2PzL74ZUT7FrwgB1Udec8"
            "DdW4yw4BdG")
        self.assertEqual(r["program"]["bytecode_len"],
                         135680)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "afacc7215d6ab6759bcf5edb958a1ad1d9"
            "de7559d53ac807c6aa4775a1a5a357")
        self.assertEqual(r["elf"]["text_len"], 122688)
        self.assertEqual(r["program"]["deployed_slot"],
                         345635788)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        # Live upgrade authority is an off-curve PDA: no
        # private key can sign for it directly; which
        # program derives it, and any threshold, members
        # or timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "8b9gfG1UTVxaANPdrC19jnmd5XFeHFYei96eEjjFfiDP")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        # Verified-build record present under the current
        # upgrade authority, naming the official repo and
        # this deployment slot exactly. The strings are
        # pinned, not fetched or run, and no rebuild
        # checks them against the deployed bytes, so
        # source correspondence is still unchecked.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(
            vb["address"],
            "2sicsxC9VWvWxe2nyu2dmdERP4ZFEBy9iphTBQ7P4foq")
        self.assertEqual(
            vb["data_sha256"],
            "517f5e572620ccb2a556c846e5a5bd7e213721eff99"
            "f7d405024c8f937857ce0")
        self.assertEqual(vb["deployed_slot"], 345635788)
        self.assertEqual(vb["deploy_slot_relation"],
                         "equal")
        self.assertTrue(vb["address_matches_program"])
        self.assertTrue(vb["signer_matches_authority"])
        self.assertEqual(
            vb["record"]["git_url"],
            "https://github.com/solana-foundation/"
            "solana-attestation-service")
        self.assertEqual(
            vb["record"]["commit"],
            "01d4bd976877072b14a7da86827b295e7347bcc4")
        self.assertEqual(
            vb["record"]["recorded_deploy_slot"],
            345635788)
        # Canonical IDL and security metadata both
        # absent; absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["C5EY8LofUWTvZ5SsEo8tXwkx7b5PonribZtAf2XjSbAS",
             "F1J1musSZCtzcFc2pvRL2fiZXF3TEKfavZ5SjLrhVBCi"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_mpl_agent_tools_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "mpl-agent-tools-2026-12-30.json")
        r = json.loads(path.read_text())
        # Receipt #73, fallback. The Bubblegum v2
        # candidate resolved officially: the
        # metaplex-foundation/mpl-bubblegum repo at
        # 5f9a94763eb2aab88d7cfdbbad326f9a24968ba0
        # declares BGUMAp9Gq7iTEuizy4pqaxsTyUCBK68
        # MDfK752saRPUY in
        # programs/bubblegum/program/src/lib.rs
        # declare_id!, and the official Metaplex
        # links page lists that same ID for
        # Bubblegum v2. But that ID is already
        # pinned by the earlier metaplex-bubblegum
        # receipt, so it is not a distinct program
        # for a new receipt and the gate failed on
        # distinctness. No ID was taken from memory
        # or an aggregator.
        # Fallback ID verified at issuance from the
        # official metaplex-foundation/mpl-agent
        # repo at
        # a46fba6a13f079c0bc5d4abd983fe12a95905bd6:
        # programs/mpl-agent-tools/src/lib.rs
        # declares this ID with declare_id!, the
        # same address is in
        # idls/mpl_agent_tools.json, and official
        # Metaplex docs list it as the mainnet
        # Agent Tools program. The deployed
        # mainnet account lines up: executable,
        # non-empty, upgradeable loader. Distinct
        # from MPL Agent Identity (#68) and from
        # every earlier receipt: no earlier
        # checked-in receipt pins this ID. Not a
        # legacy program. This pins deployed bytes
        # and authority only; behavior is
        # unchecked and this is not an audit.
        self.assertEqual(r["label"],
                         "MPL Agent Tools")
        self.assertEqual(
            r["program_id"],
            "TLREGni9ZEyGC3vnPZtqUh95xQ8oPqJSvNjv"
            "B7FGK8S")
        self.assertEqual(r["program"]["bytecode_len"],
                         115344)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "370cbea017ab775ab64764d76ffbb84b1f80c3f1"
            "f785a5707c6a49207972db70")
        self.assertEqual(r["elf"]["text_len"], 93456)
        self.assertEqual(r["program"]["deployed_slot"],
                         414746879)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        # Live upgrade authority is an off-curve PDA,
        # the same authority as the earlier Metaplex
        # receipts: no private key can sign for it
        # directly; which program derives it, and any
        # threshold, members or timelock behind it,
        # are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3mZGFubb")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        # No verified-build record under the current
        # upgrade authority; absence pinned, so there
        # is no record to predate the deployment slot.
        # A record under a different signer is not
        # read, and no rebuild is run, so source
        # correspondence is unchecked.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "DeyLiu9UynnrycUnTrf7MD3RCrsKDi8YXzCiaV6SYqQS")
        self.assertEqual(vb["deployed_slot"], 414746879)
        # Canonical IDL and security metadata both
        # absent; absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["4vozDiXjAxJ3URkbzpKUvbuCssokBHSQgkiMjQJJXngc",
             "7pPj6Uy6gYAkuV6Z7uodMjVyWvHT1F8ZAms416K518Fv"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_mpl_system_extras_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "mpl-system-extras-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #74, fallback. The MPL-Distro
        # candidate on the official Metaplex links
        # page lists D1STRoZTUiEa6r8TLg2aAbG4nSRT5
        # cDBmgG7jDqCZvU8 with no GitHub source, so
        # docs alone did not pass the official-
        # source gate. No ID was taken from memory
        # or an aggregator.
        # Fallback ID verified at issuance from the
        # official metaplex-foundation/mpl-toolbox
        # repo at
        # 8853c6ce5b35919442bc70c06853f4ab8f1cc053:
        # programs/system-extras/src/lib.rs
        # declares this ID with declare_id!, the
        # same address is in
        # idls/mpl_system_extras.json and the repo
        # README, and the official Metaplex links
        # page lists it for MPL System Extras. The
        # deployed mainnet account lines up:
        # executable, non-empty, upgradeable
        # loader. Distinct from every earlier
        # receipt: no earlier checked-in receipt
        # pins this ID. Not a legacy program. This
        # pins deployed bytes and authority only;
        # behavior is unchecked and this is not an
        # audit.
        self.assertEqual(r["label"],
                         "MPL System Extras")
        self.assertEqual(
            r["program_id"],
            "SysExL2WDyJi9aRZrXorrjHJut3JwHQ7R9bTyct"
            "bNNG")
        self.assertEqual(r["program"]["bytecode_len"],
                         150768)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "56a039d503d3578077fcc9bcba72543495d9c3"
            "c5a2ff9f8b540eb4e43538e369")
        self.assertEqual(r["elf"]["text_len"], 61968)
        self.assertEqual(r["program"]["deployed_slot"],
                         182249941)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        # No upgrade authority: the loader cannot
        # replace these bytes.
        self.assertIsNone(
            r["program"]["upgrade_authority"])
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"], "none")
        self.assertIsNone(cls["on_curve"])
        # Verified-build leg is not-derivable with
        # no upgrade authority; absence is not
        # claimed, a whitelisted signer may exist
        # and is not read, and no rebuild is run,
        # so source correspondence is unchecked.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "not-derivable")
        # Canonical IDL and security metadata both
        # absent; absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["EKHGeR1CMTFyt4y421HeDiFcDXcbruG5Zpe2uk"
             "Vw55pQ",
             "8iKcYsqV63j58cRhwX39vonrYp1fjP3qnF7zFQd"
             "GL6P7"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_mpl_token_extras_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "mpl-token-extras-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #75. ID verified at issuance from
        # the official metaplex-foundation/
        # mpl-toolbox repo at
        # 8853c6ce5b35919442bc70c06853f4ab8f1cc053:
        # the repo README lists this ID for MPL
        # Token Extras, and the official Metaplex
        # links page lists the same ID with that
        # repo as its GitHub source. No ID was
        # taken from memory or an aggregator. The
        # deployed mainnet account lines up:
        # executable, non-empty, upgradeable
        # loader. Distinct from every earlier
        # receipt: no earlier checked-in receipt
        # pins this ID. Not a legacy program. This
        # pins deployed bytes and authority only;
        # behavior is unchecked and this is not an
        # audit.
        self.assertEqual(r["label"],
                         "MPL Token Extras")
        self.assertEqual(
            r["program_id"],
            "TokExjvjJmhKaRBShsBAsbSvEWMA1AgUNK7ps4"
            "SAc2p")
        self.assertEqual(r["program"]["bytecode_len"],
                         136592)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "926e79d7e3fdef66242ff48cbb0a11f53c30f88"
            "7e89ac79c134ab0185b512730")
        self.assertEqual(r["elf"]["text_len"], 53528)
        self.assertEqual(r["program"]["deployed_slot"],
                         182249788)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        # No upgrade authority: the loader cannot
        # replace these bytes.
        self.assertIsNone(
            r["program"]["upgrade_authority"])
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"], "none")
        self.assertIsNone(cls["on_curve"])
        # Verified-build leg is not-derivable with
        # no upgrade authority; absence is not
        # claimed, a whitelisted signer may exist
        # and is not read, and no rebuild is run,
        # so source correspondence is unchecked.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "not-derivable")
        # Canonical IDL and security metadata both
        # absent; absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["FpiNQRA8VHCzJQdNyi1YqU8dKNhpUALMBntFzA"
             "2UUApg",
             "69A5be1XoqZVrLKe659nwEjMNBTju4wmrMtkyHp"
             "gYLhX"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])


    def test_mpl_distro_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "mpl-distro-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #76. ID verified at issuance from
        # the official Metaplex links page
        # (metaplex.com/docs/official-links),
        # which lists this ID for MPL-Distro.
        # No ID was taken from memory or an
        # aggregator. The deployed mainnet
        # account lines up: executable,
        # non-empty, upgradeable loader.
        # Distinct from every earlier receipt:
        # no earlier checked-in receipt pins
        # this ID. Not a legacy program. This
        # pins deployed bytes and authority
        # only; behavior is unchecked and this
        # is not an audit.
        self.assertEqual(r["label"], "MPL-Distro")
        self.assertEqual(
            r["program_id"],
            "D1STRoZTUiEa6r8TLg2aAbG4nSRT5cDBmgG7j"
            "DqCZvU8")
        self.assertEqual(r["program"]["bytecode_len"],
                         238064)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "0f8eb3059597c46ee352a12ae0d5d79b4891c"
            "217444dc48c5ada39ef393557f5")
        self.assertEqual(r["elf"]["text_len"], 162832)
        self.assertEqual(r["program"]["deployed_slot"],
                         422779875)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "bfQVv6niKVgEURYqQ1beJmiEQQN7MrvLRvk3m"
            "ZGFubb")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        # No verified-build record under the
        # current upgrade authority; absence
        # pinned. No rebuild is run, so source
        # correspondence is unchecked.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "56Qf2hteyjZrYnDWUnbiiRc33rKiTnaPhiEFw"
            "Xzo4SR6")
        # Canonical IDL and security metadata
        # both absent; absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["8cQr4LVVAtND88Sr6hcYtVgHWEgoPiLHKFVb"
             "Gzyr7p2Q",
             "AXPeo8x7HQG7CD456hMKwSYDJf6PcEWRWJwe"
             "P8z8YhXo"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])


    def test_manifest_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "manifest-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #77. ID verified at issuance from
        # the official Manifest repository README
        # (github.com/Bonasa-Tech/manifest), whose
        # Program IDs table lists this ID for
        # Manifest (core) on mainnet. No ID was
        # taken from memory or an aggregator. The
        # deployed mainnet account lines up:
        # executable, non-empty, upgradeable
        # loader. Distinct from every earlier
        # receipt: no earlier checked-in receipt
        # pins this ID. Not a legacy program. This
        # pins deployed bytes and authority only;
        # behavior is unchecked and this is not
        # an audit.
        self.assertEqual(r["label"], "Manifest")
        self.assertEqual(
            r["program_id"],
            "MNFSTqtC93rEfYHB6hF82sKdZpUDFWkViLBy"
            "Ld1k1Ms")
        self.assertEqual(r["program"]["bytecode_len"],
                         486624)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "65bc022e4e5e1a609dd37e915aa25212bdca"
            "7bc9075379b9f93fbb62bd3e10dd")
        self.assertEqual(r["elf"]["text_len"], 338744)
        self.assertEqual(r["program"]["deployed_slot"],
                         479472220)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e1111111111111111"
            "1111111")
        self.assertTrue(r["program"]["executable"])
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "CDFU8tEWsVU2ZMiek57Sgk3Huha2yBNcSHLA"
            "ts3V3Cbf")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        # Verified-build record present under the
        # current upgrade authority, naming this
        # program and the live deployed slot. No
        # rebuild is run, so source correspondence
        # is unchecked.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(
            vb["address"],
            "CpeLNfqcoS7vxuj2hZZ447aEjEgUd9wSmu2L"
            "B4Y11Kxg")
        self.assertTrue(vb["address_matches_program"])
        self.assertTrue(vb["signer_matches_authority"])
        self.assertEqual(vb["deploy_slot_relation"],
                         "equal")
        self.assertEqual(
            vb["record"]["git_url"],
            "https://github.com/Bonasa-Tech/manifest")
        self.assertEqual(
            vb["record"]["commit"],
            "c4082019dffba34e30ae4da75f9927bc8056"
            "855c")
        # Canonical IDL and security metadata
        # both absent; absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["3QWmvCZzG3fa3CQE52rXEMzyvLt4QTfccnNm"
             "axSnvauR",
             "BSAoH5rxyEDzddBfWMsiaBVNFd4PBTTUYNNE"
             "FCWQ5ipC"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_meteora_dynamic_bonding_curve_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "meteora-dynamic-bonding-curve"
                  "-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #78. ID verified at issuance from
        # the official Meteora Dynamic Bonding Curve
        # SDK repository README
        # (github.com/MeteoraAg/
        # dynamic-bonding-curve-sdk), whose Program
        # Address section lists this ID for
        # mainnet-beta. No ID was taken from memory
        # or an aggregator. The deployed mainnet
        # account lines up: executable, non-empty,
        # upgradeable loader. Distinct from every
        # earlier receipt: no earlier checked-in
        # receipt pins this ID. Not a legacy
        # program. This pins deployed bytes and
        # authority only; behavior is unchecked and
        # this is not an audit.
        self.assertEqual(
            r["label"],
            "Meteora Dynamic Bonding Curve")
        self.assertEqual(
            r["program_id"],
            "dbcij3LWUppWqq96dh6gJWwBifmcGfLSB5D4"
            "DuSMaqN")
        self.assertEqual(r["program"]["bytecode_len"],
                         2326577)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "e2bfc853c1a1778dd8ee40ea9a0f3edf5587"
            "442360c57c685e7e3024ad0cad47")
        self.assertEqual(r["elf"]["text_len"], 1550296)
        self.assertEqual(r["program"]["deployed_slot"],
                         457502600)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e1111111111111111"
            "1111111")
        self.assertTrue(r["program"]["executable"])
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "JADaUV8kvDpDbJr55wxXJHVaBS3VCj8thZZH"
            "jfeuCVLd")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        # No verified-build record under the
        # current upgrade authority; absence
        # pinned, no rebuild run, source
        # correspondence unchecked.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "CcsjN1c47SSn1vSbBWDvJw3FrbWv3gkRARzK"
            "rS76bXAZ")
        # Canonical IDL and security metadata
        # both absent; absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["GjDv9cL7q4cRCNhLe9WbVnAcHqCoa4x1XDp"
             "hiFsQu6TC",
             "CKAvZAE5Ze1eJaYRgUsPh5N7SbKWPpd3yCR"
             "vWJK9C7z7"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_squads_v3_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "squads-v3-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #79. Legacy program: Squads v3,
        # superseded by the already-receipted
        # Squads v4; distinct program, distinct ID.
        # ID verified at issuance from the official
        # Squads-Protocol/squads-mpl repo:
        # programs/squads-mpl/src/lib.rs declares
        # this ID with declare_id!, and the repo
        # README lists the same address as the
        # Squads V3 on-chain program. No ID was
        # taken from memory or an aggregator. The
        # deployed mainnet account lines up:
        # executable, non-empty, upgradeable
        # loader. Distinct from every earlier
        # receipt: no earlier checked-in receipt
        # pins this ID. This pins deployed bytes
        # and authority only; behavior is
        # unchecked and this is not an audit.
        self.assertEqual(r["label"],
                         "Squads v3 (legacy)")
        self.assertEqual(
            r["program_id"],
            "SMPLecH534NA9acpos4G6x7uf3LWbCAwZQE9e"
            "8ZekMu")
        self.assertEqual(r["program"]["bytecode_len"],
                         794016)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "757fb8ad1ebce912970d59c2022f1fd0711aa"
            "46280e59c37ca8ad56a91e685a2")
        self.assertEqual(r["elf"]["text_len"], 346048)
        self.assertEqual(r["program"]["deployed_slot"],
                         178977035)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        # No upgrade authority: the loader cannot
        # replace these bytes.
        self.assertIsNone(
            r["program"]["upgrade_authority"])
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"], "none")
        self.assertIsNone(cls["on_curve"])
        # Verified-build leg is not-derivable with
        # no upgrade authority; absence is not
        # claimed, a whitelisted signer may exist
        # and is not read, and no rebuild is run,
        # so source correspondence is unchecked.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "not-derivable")
        # Canonical IDL and security metadata both
        # absent; absences pinned.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["HNS86LBrvjM3Jdg1EKm82KwXU2CEhtahLmki"
             "2U2S6EQ",
             "HmMKkPeEQk4umz6hCuTADTo9xDJxihvyRsKT"
             "bfT4Ltte"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_meteora_damm_v1_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "meteora-damm-v1-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #80. Fallback target: the first
        # candidate, Lifinity AMM v2, passed the
        # official-SDK ID check but its mainnet
        # programdata account is gone, so there
        # are no deployed bytes to pin. Meteora
        # DAMM v1 is the legacy dynamic AMM,
        # distinct from the already-receipted
        # DAMM v2; distinct program, distinct ID.
        # ID verified at issuance from the
        # official MeteoraAg/damm-v1-sdk repo:
        # programs/dynamic-amm/src/lib.rs declares
        # this ID with declare_id! (non-staging),
        # and ts-client/src/amm/constants.ts lists
        # the same address as PROGRAM_ID. No ID
        # was taken from memory or an aggregator.
        # The deployed mainnet account lines up:
        # executable, non-empty, upgradeable
        # loader. Distinct from every earlier
        # receipt: no earlier checked-in receipt
        # pins this ID. This pins deployed bytes
        # and authority only; behavior is
        # unchecked and this is not an audit.
        self.assertEqual(r["label"],
                         "Meteora DAMM v1")
        self.assertEqual(
            r["program_id"],
            "Eo7WjKq67rjJQSZxS6z3YkapzY3eMj6Xy8X5"
            "EQVn5UaB")
        self.assertEqual(r["program"]["bytecode_len"],
                         1270496)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "14f791cb90dfe1d1328fe645a8f0c2edd38a"
            "bb70d2570635eadf1f0d0fc80ac0")
        self.assertEqual(r["elf"]["text_len"], 1226792)
        self.assertEqual(r["program"]["deployed_slot"],
                         485053726)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_meteora_damm_v1_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "meteora-damm-v1-2026-12-31.json")
        r = json.loads(path.read_text())
        # Upgrade authority is present and
        # classified off-curve PDA: no private key
        # can sign for it, only a CPI from the
        # deriving program can; which program
        # derives it, and any threshold, members
        # or timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "JADaUV8kvDpDbJr55wxXJHVaBS3VCj8thZZH"
            "jfeuCVLd")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        self.assertEqual(
            [k["pubkey"] for k in r["inventory"]["keys"]],
            ["JADaUV8kvDpDbJr55wxXJHVaBS3VCj8thZZH"
             "jfeuCVLd"])
        self.assertFalse(r["inventory"]["immutable"])
        # No verified-build record under the
        # current upgrade authority; absence is
        # pinned, a record under a different
        # signer is not read, and no rebuild is
        # run, so source correspondence is
        # unchecked.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "3SiebhNtAfpKwecZ1Ju34XMFCzK9SLRj8NG9"
            "peDUYGzv")

    def test_meteora_damm_v1_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "meteora-damm-v1-2026-12-31.json")
        r = json.loads(path.read_text())
        # Canonical IDL and security metadata both
        # absent; absences pinned, so one
        # appearing later stales this receipt.
        # Contents are hashed, not parsed, and
        # non-canonical metadata is not read.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["fJuFLrG9ucYr9usUqeosQHa3Hk93DUH3o6h"
             "Xj1wtHTA",
             "5vKpjPZ8FNyYhH8pmMoj3txcMk7A12V8DqS"
             "tLbj7yc9Z"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_meteora_damm_v1_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "meteora-damm-v1-2026-12-31.json")
        r = json.loads(path.read_text())
        # Bytecode tie: pinned on first read,
        # matched on second read. ELF census is a
        # linear sweep (unreachable bytes
        # counted); the zeroed-input run is the
        # empty-input path only, not a validator
        # run and not a real instruction.
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["tie"]["second_read"]["bytecode_sha256"],
            r["program"]["bytecode_sha256"])
        self.assertEqual(r["elf"]["sections"],
                         ["?", ".rodata", ".text",
                          ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         145816)
        self.assertEqual(census["instruction_slots"],
                         153349)
        self.assertEqual(census["distinct_opcodes"], 60)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 9)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_meteora_alpha_vault_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "meteora-alpha-vault-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #81. Meteora Alpha Vault is the
        # pre-launch allocation program for DLMM,
        # DAMM v1 and DAMM v2 launch pools,
        # distinct from the already-receipted
        # DAMM v1, DAMM v2, DLMM and Dynamic
        # Bonding Curve programs. ID verified at
        # issuance from the official Meteora docs
        # (docs.meteora.ag developer-guides/
        # alpha-vault): Program Addresses lists
        # this ID as the Alpha Vault program on
        # mainnet and devnet, distinct from the
        # localnet build. No earlier checked-in
        # receipt pins this ID. No ID was taken
        # from memory or an aggregator. The
        # deployed mainnet account lines up:
        # executable, non-empty, upgradeable
        # loader. This pins deployed bytes and
        # authority only; behavior is unchecked
        # and this is not an audit.
        self.assertEqual(r["label"],
                         "Meteora Alpha Vault")
        self.assertEqual(
            r["program_id"],
            "vaU6kP7iNEGkbmPkLmZfGwiGxd4Mob24QQCi"
            "e5R9kd2")
        self.assertEqual(r["program"]["bytecode_len"],
                         693192)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "3e61222b5825e442a5a7388719bcab9fc5f8"
            "c478e6d15663205ea98e0c6b5483")
        self.assertEqual(r["elf"]["text_len"], 667232)
        self.assertEqual(r["program"]["deployed_slot"],
                         484966146)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_meteora_alpha_vault_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "meteora-alpha-vault-2026-12-31.json")
        r = json.loads(path.read_text())
        # Upgrade authority is present and
        # classified off-curve PDA: no private key
        # can sign for it, only a CPI from the
        # deriving program can; which program
        # derives it, and any threshold, members
        # or timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "JADaUV8kvDpDbJr55wxXJHVaBS3VCj8thZZH"
            "jfeuCVLd")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        self.assertEqual(
            [k["pubkey"] for k in r["inventory"]["keys"]],
            ["JADaUV8kvDpDbJr55wxXJHVaBS3VCj8thZZH"
             "jfeuCVLd"])
        self.assertFalse(r["inventory"]["immutable"])
        # No verified-build record under the
        # current upgrade authority; absence is
        # pinned, a record under a different
        # signer is not read, and no rebuild is
        # run, so source correspondence is
        # unchecked.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "8PtwRSqz9UntQ9UNAdzNQcTwJLJ4jCzXCpo4"
            "oxQShrbR")

    def test_meteora_alpha_vault_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "meteora-alpha-vault-2026-12-31.json")
        r = json.loads(path.read_text())
        # Canonical IDL and security metadata both
        # absent; absences pinned, so one
        # appearing later stales this receipt.
        # Contents are hashed, not parsed, and
        # non-canonical metadata is not read.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["2PDfUiYFadAJ4pbuejmcsYJhrCKjfLESqVnx"
             "yfdoqnH7",
             "5YZ41y7szL89Qq22RxV1Lj2A8eaiyz7vfyBQ"
             "n2TSBVjm"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_meteora_alpha_vault_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "meteora-alpha-vault-2026-12-31.json")
        r = json.loads(path.read_text())
        # Bytecode tie: pinned on first read,
        # matched on second read. ELF census is a
        # linear sweep (unreachable bytes
        # counted); the zeroed-input run is the
        # empty-input path only, not a validator
        # run and not a real instruction.
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["tie"]["second_read"]["bytecode_sha256"],
            r["program"]["bytecode_sha256"])
        self.assertEqual(r["elf"]["sections"],
                         ["?", ".rodata", ".text",
                          ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         78358)
        self.assertEqual(census["instruction_slots"],
                         83404)
        self.assertEqual(census["distinct_opcodes"], 59)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 34)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_kamino_farms_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "kamino-farms-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #82. Kamino Farms is the farm /
        # rewards staking program, distinct from
        # the already-receipted Kamino Lend and
        # Kamino Vaults programs. ID verified at
        # issuance from the official
        # Kamino-Finance/kfarms repo declare_id in
        # programs/kfarms/src/lib.rs. No earlier
        # checked-in receipt pins this ID. No ID
        # was taken from memory or an aggregator.
        # The deployed mainnet account lines up:
        # executable, non-empty, upgradeable
        # loader. This pins deployed bytes and
        # authority only; behavior is unchecked
        # and this is not an audit.
        self.assertEqual(r["label"], "Kamino Farms")
        self.assertEqual(
            r["program_id"],
            "FarmsPZpWu9i7Kky8tPN37rs2TpmMrAZrC7S7"
            "vJa91Hr")
        self.assertEqual(r["program"]["bytecode_len"],
                         10485715)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "67c4a989342024efedf6181c1d91cf6aac2bb2"
            "bcd17f43b8848c9f3d8ba21011")
        self.assertEqual(r["elf"]["text_len"], 726888)
        self.assertEqual(r["program"]["deployed_slot"],
                         444035168)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_kamino_farms_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "kamino-farms-2026-12-31.json")
        r = json.loads(path.read_text())
        # Upgrade authority is present and
        # classified off-curve PDA: no private key
        # can sign for it, only a CPI from the
        # deriving program can; which program
        # derives it, and any threshold, members
        # or timelock behind it, are not read.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "CivjSDKgTpmkRNL4zYcmv9D9QqPJg6yTxBVxM"
            "GcXvMuY")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        self.assertEqual(
            [k["pubkey"] for k in r["inventory"]["keys"]],
            ["CivjSDKgTpmkRNL4zYcmv9D9QqPJg6yTxBVxM"
             "GcXvMuY"])
        self.assertFalse(r["inventory"]["immutable"])
        # A verified-build record is present under
        # the current upgrade authority, naming
        # the official kfarms repo, but its
        # recorded deploy slot predates the
        # current deployment, so as recorded it
        # does not cover these bytes; no rebuild
        # is run and source correspondence is
        # unchecked.
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(
            vb["address"],
            "DajJUW7yGZJyeUS2Ue3r14E8Bce1fUSSghhMJ"
            "5CFqYsL")
        self.assertEqual(
            vb["deploy_slot_relation"],
            "recorded-before-deployment")
        self.assertEqual(
            vb["record"]["git_url"],
            "https://github.com/Kamino-Finance/kfarms")
        self.assertEqual(
            vb["record"]["commit"],
            "bfa186034ba8ecd36e7faf27cae6b38ee24d0bc4")
        self.assertEqual(
            vb["record"]["recorded_deploy_slot"],
            379693642)
        self.assertTrue(vb["signer_matches_authority"])
        self.assertTrue(vb["address_matches_program"])

    def test_kamino_farms_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "kamino-farms-2026-12-31.json")
        r = json.loads(path.read_text())
        # Canonical IDL and security metadata both
        # absent; absences pinned, so one
        # appearing later stales this receipt.
        # Contents are hashed, not parsed, and
        # non-canonical metadata is not read.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["9oxbs7myWcL1ZvauyxccHi8DBPTytaHhcSCD"
             "EwncP2h",
             "Aa3x2Q7G7ALdHWByMbUNZr385vgJZSKByV8t"
             "uAtUS6uF"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_kamino_farms_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "kamino-farms-2026-12-31.json")
        r = json.loads(path.read_text())
        # Bytecode tie: pinned on first read,
        # matched on second read. ELF census is a
        # linear sweep (unreachable bytes
        # counted); the zeroed-input run is the
        # empty-input path only, not a validator
        # run and not a real instruction.
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["tie"]["second_read"]["bytecode_sha256"],
            r["program"]["bytecode_sha256"])
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".security.txt", ".dynsym",
             ".dynstr", ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         87249)
        self.assertEqual(census["instruction_slots"],
                         90861)
        self.assertEqual(census["distinct_opcodes"], 44)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 13)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)


    def test_kamino_scope_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "kamino-scope-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #83. Kamino Scope is the oracle
        # aggregator program, distinct from the
        # already-receipted Kamino Lend, Vaults,
        # and Farms programs. ID verified at
        # issuance from the official
        # Kamino-Finance/scope repo: mainnet
        # pubkey in programs/scope/src/
        # program_id.rs, declare_id!(PROGRAM_ID)
        # in programs/scope/src/lib.rs. No
        # earlier checked-in receipt pins this
        # ID. No ID was taken from memory or an
        # aggregator. The deployed mainnet
        # account lines up: executable,
        # non-empty, upgradeable loader. This
        # pins deployed bytes and authority
        # only; behavior is unchecked and this
        # is not an audit.
        self.assertEqual(r["label"], "Kamino Scope")
        self.assertEqual(
            r["program_id"],
            "HFn8GnPADiny6XqUoWE8uRPPxb29ikn4yTu"
            "Pa9MF2fWJ")
        self.assertEqual(r["program"]["bytecode_len"],
                         958064)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "f56908f5c9f44b9ae04fd0a819ebff09a59d"
            "59f90c08848b13da232498e51296")
        self.assertEqual(r["elf"]["text_len"], 871032)
        self.assertEqual(r["program"]["deployed_slot"],
                         488167110)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_kamino_scope_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "kamino-scope-2026-12-31.json")
        r = json.loads(path.read_text())
        # Upgrade authority is present and
        # classified off-curve PDA: no private
        # key can sign for it, only a CPI from
        # the deriving program can; which
        # program derives it, and any
        # threshold, members or timelock
        # behind it, are not read. The
        # verified-build record names the
        # official scope repo but its recorded
        # deploy slot predates the current
        # deployment, so as recorded it does
        # not cover these bytes; no rebuild
        # was run.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "4R33WT7isNgzALNyvpZKiZQARtZNAXarWB"
            "3prUbPkXX7")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        self.assertEqual(
            [k["pubkey"] for k in r["inventory"]["keys"]],
            ["4R33WT7isNgzALNyvpZKiZQARtZNAXarWB"
             "3prUbPkXX7"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(
            vb["record"]["git_url"],
            "https://github.com/Kamino-Finance/scope")
        self.assertEqual(
            vb["record"]["commit"],
            "eff5d61b35f21246c02c263087c57f80238"
            "f52e7")
        self.assertEqual(
            vb["record"]["recorded_deploy_slot"],
            467682419)
        self.assertEqual(vb["deployed_slot"], 488167110)
        self.assertEqual(vb["deploy_slot_relation"],
                         "recorded-before-deployment")
        self.assertTrue(vb["signer_matches_authority"])

    def test_kamino_scope_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "kamino-scope-2026-12-31.json")
        r = json.loads(path.read_text())
        # Canonical IDL metadata present, hashed
        # not parsed, mutable, authority none
        # differing from the upgrade authority;
        # canonical security metadata absent,
        # absence pinned. Non-canonical
        # metadata is not read.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [True, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["HMg25YLSAY5gfDgAvuv7vA1cbZ71FkHQ9p"
             "EkzArNQbgf",
             "HA7dCJo67w3hJEAE3pxgTPVxto2pxRoR8s"
             "nUd41FFP9u"])
        self.assertEqual(pins[0]["data_length"], 8903)
        self.assertEqual(
            pins[0]["data_sha256"],
            "36fe4b4f09cb4038ad39a16449ea7fa4aa"
            "ac259e027f0f6f0a207cb866b31ae4")
        self.assertIsNone(pins[0]["authority"])
        self.assertTrue(pins[0]["mutable"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_kamino_scope_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "kamino-scope-2026-12-31.json")
        r = json.loads(path.read_text())
        # Bytecode tie: pinned on first read,
        # matched on second read. ELF census is
        # a linear sweep (unreachable bytes
        # counted); the zeroed-input run is the
        # empty-input path only, not a
        # validator run and not a real
        # instruction.
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["tie"]["second_read"]["bytecode_sha256"],
            r["program"]["bytecode_sha256"])
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".rodata", ".text", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         102173)
        self.assertEqual(census["instruction_slots"],
                         108879)
        self.assertEqual(census["distinct_opcodes"], 62)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 75)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)



    def test_jupiter_limit_order_v2_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-limit-order-v2-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #84. Jupiter Limit Order v2 is
        # the on-chain limit-order program,
        # distinct from the already-receipted
        # Jupiter v6, Perps, and DCA programs.
        # ID verified at issuance from Jupiter's
        # Limit Order v2 program-address docs
        # (space-station docs/3-limit-order/
        # 1-limit-order.md: "LO v2 Program
        # (mainnet-beta)"). No earlier checked-in
        # receipt pins this ID. No ID was taken
        # from memory or an aggregator. The
        # deployed mainnet account lines up:
        # executable, non-empty, upgradeable
        # loader. This pins deployed bytes and
        # authority only; behavior is unchecked
        # and this is not an audit.
        self.assertEqual(r["label"],
                         "Jupiter Limit Order v2")
        self.assertEqual(
            r["program_id"],
            "j1o2qRpjcyUwEvwtcfhEQefh773Zgjxc"
            "VRry7LDqg5X")
        self.assertEqual(r["program"]["bytecode_len"],
                         522160)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "f7b83fcd33041ffaea5efb4d7be93e4cf"
            "d436cf94c17ea48319c343c3371490b")
        self.assertEqual(r["elf"]["text_len"], 419808)
        self.assertEqual(r["program"]["deployed_slot"],
                         359276352)
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_jupiter_limit_order_v2_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-limit-order-v2-2026-12-31.json")
        r = json.loads(path.read_text())
        # Upgrade authority is present and
        # classified off-curve PDA: no private
        # key can sign for it, only a CPI from
        # the deriving program can; which
        # program derives it, and any
        # threshold, members or timelock
        # behind it, are not read. No
        # verified-build record exists under
        # the current upgrade authority;
        # absence is pinned, and a record
        # under a different signer is not read.
        # No rebuild was run.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "CvQZZ23qYDWF2RUpxYJ8y9K4skmuvYEEj"
            "H7fK58jtipQ")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        self.assertEqual(
            [k["pubkey"] for k in r["inventory"]["keys"]],
            ["CvQZZ23qYDWF2RUpxYJ8y9K4skmuvYEEj"
             "H7fK58jtipQ"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "G4NAoSsG5N41TdQuhY76vZGEuGoN11GxL"
            "2N2qFTcZNQ9")
        self.assertEqual(vb["deployed_slot"], 359276352)

    def test_jupiter_limit_order_v2_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-limit-order-v2-2026-12-31.json")
        r = json.loads(path.read_text())
        # Canonical IDL and security metadata
        # are both absent; absence is pinned,
        # so either appearing stales this
        # receipt. Non-canonical metadata is
        # not read.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["CU8rU5FngENKpn37BJ9BxCUTBLuqMz4D"
             "auxsj7coTtjG",
             "76UAe2Z44ZoohWKAp1jUwC5zXsFHHHvV"
             "xTSeHbER3vYR"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_jupiter_limit_order_v2_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-limit-order-v2-2026-12-31.json")
        r = json.loads(path.read_text())
        # Bytecode tie: pinned on first read,
        # matched on second read. ELF census is
        # a linear sweep (unreachable bytes
        # counted); the zeroed-input run is the
        # empty-input path only, not a
        # validator run and not a real
        # instruction.
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["tie"]["second_read"]["bytecode_sha256"],
            r["program"]["bytecode_sha256"])
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         50205)
        self.assertEqual(census["instruction_slots"],
                         52476)
        self.assertEqual(census["distinct_opcodes"], 54)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 14)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_circle_cctp_v1_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "circle-cctp-token-messenger-"
                  "minter-v1-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #85. Circle CCTP V1 (legacy,
        # deprecation completed 2026-12-01 per
        # Circle) TokenMessengerMinter, distinct
        # from the already-receipted V2 program
        # and from MessageTransmitter. ID
        # verified at issuance from Circle's
        # official CCTP V1 Solana programs docs
        # (developers.circle.com/cctp/v1/
        # solana-programs: mainnet
        # TokenMessengerMinter). No earlier
        # checked-in receipt pins this ID. The
        # deployed mainnet account lines up:
        # executable, non-empty, upgradeable
        # loader, programdata present. This pins
        # deployed bytes and authority only;
        # behavior is unchecked and this is not
        # an audit.
        self.assertEqual(
            r["label"],
            "Circle CCTP TokenMessengerMinter V1")
        self.assertEqual(
            r["program_id"],
            "CCTPiPYPc6AsJuwueEnWgSgucamXDZwBd53"
            "dQ11YiKX3")
        self.assertEqual(r["program"]["bytecode_len"],
                         1617968)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "3de2987ea1d72128517559d712d3a9f482aa"
            "4c4e36bc3fd8011feaaa1abdf722")
        self.assertEqual(r["elf"]["text_len"], 727744)
        self.assertEqual(r["program"]["deployed_slot"],
                         262177984)
        self.assertEqual(
            r["program"]["programdata"],
            "Es2E4JZuFwA5gcCs1ubmAegekraPnUxFNpx"
            "HfWfWFcqk")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertEqual(
            r["program"]["owner"],
            "BPFLoaderUpgradeab1e11111111111111111111111")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_circle_cctp_v1_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "circle-cctp-token-messenger-"
                  "minter-v1-2026-12-31.json")
        r = json.loads(path.read_text())
        # Upgrade authority is present and
        # classified on-curve keypair: a private
        # key can sign for it directly; hardware
        # custody and key sharing are not
        # readable from chain state. No
        # verified-build record exists under the
        # current upgrade authority; absence is
        # pinned, and a record under a different
        # signer is not read. No rebuild was run.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "2GXyj7EKxhS2Ryig2Kv7f39VDvBMidHE2sh"
            "NDtYusTeB")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "on-curve keypair")
        self.assertTrue(cls["on_curve"])
        self.assertEqual(
            [k["pubkey"] for k in r["inventory"]["keys"]],
            ["2GXyj7EKxhS2Ryig2Kv7f39VDvBMidHE2sh"
             "NDtYusTeB"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "2Gj3dV4J29c4bD8Kq1ufGzjhiR2jL6XjdB7"
            "uTitXKNYv")
        self.assertEqual(vb["deployed_slot"], 262177984)

    def test_circle_cctp_v1_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "circle-cctp-token-messenger-"
                  "minter-v1-2026-12-31.json")
        r = json.loads(path.read_text())
        # Canonical IDL and security metadata
        # are both absent; absence is pinned,
        # so either appearing stales this
        # receipt. Non-canonical metadata is
        # not read.
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["4TPWoom3JxJN7i6gi3iAQXPGWAeWJoZGPj"
             "kNCoeBmkZx",
             "F9GukMVDSa2kS6iv9K9wxrukqRqVu34DrXe"
             "BJB8qxaM9"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_circle_cctp_v1_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "circle-cctp-token-messenger-"
                  "minter-v1-2026-12-31.json")
        r = json.loads(path.read_text())
        # Bytecode tie: pinned on first read,
        # matched on second read. ELF census is
        # a linear sweep (unreachable bytes
        # counted); the zeroed-input run is the
        # empty-input path only, not a
        # validator run and not a real
        # instruction.
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["tie"]["second_read"]["bytecode_sha256"],
            r["program"]["bytecode_sha256"])
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".security.txt", ".dynsym",
             ".dynstr", ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         88619)
        self.assertEqual(census["instruction_slots"],
                         90968)
        self.assertEqual(census["distinct_opcodes"], 45)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 85)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_debridge_dln_source_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "debridge-dln-source-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #86. deBridge DLN Source,
        # distinct from DLN Destination and the
        # deBridge messaging gate. ID verified
        # at issuance from official deBridge
        # docs (docs.debridge.com DLN Solana
        # client example naming the source
        # program). Behavior unchecked, not
        # an audit.
        self.assertEqual(r["label"],
                         "deBridge DLN Source")
        self.assertEqual(
            r["program_id"],
            "src5qyZHqTqecJV4aY6Cb6zDZLMDzrDKKezs"
            "22MPHr4")
        self.assertEqual(r["program"]["bytecode_len"],
                         563768)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "c7e304743029f9a0d23d933d155e16e79a9753"
            "aad4ffd25fa42e61bf217ec016")
        self.assertEqual(r["elf"]["text_len"], 538048)
        self.assertEqual(r["program"]["deployed_slot"],
                         482607415)
        self.assertEqual(
            r["program"]["programdata"],
            "J9z47KakfntxFcmmrhD3B7njSark47woAp8p9"
            "wcooXKs")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_debridge_dln_source_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "debridge-dln-source-2026-12-31.json")
        r = json.loads(path.read_text())
        # Off-curve PDA authority; which
        # program derives it is not read. No
        # verified-build record under the
        # current authority; absence pinned,
        # no rebuild run.
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "6EhmrJSgwCwRrF6aBAQ3ZJV3fWcJJbZLwQwyk"
            "96azAhj")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "7Ho9fcqrV8HW1ie7mXykkTMxbBLRppVPyipR3Q"
            "RUQLcm")
        self.assertEqual(vb["deployed_slot"], 482607415)

    def test_debridge_dln_source_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "debridge-dln-source-2026-12-31.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["HErUoGa6vhQTW35SJX1KxvXoWV9471J1nQ8g5"
             "C27NNLG",
             "7seZGDfE1JDJtFEG3q8gx6Jf8fA2wASST1ys"
             "8gp4JP9d"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_debridge_dln_source_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "debridge-dln-source-2026-12-31.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".rodata", ".text", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         63259)
        self.assertEqual(census["instruction_slots"],
                         67256)
        self.assertEqual(census["distinct_opcodes"], 58)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 21)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)


    def test_layerzero_endpoint_v2_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "layerzero-endpoint-v2-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #87. LayerZero Endpoint V2.
        # ID verified at issuance from the
        # official LayerZero-Labs/LayerZero-v2
        # repo endpoint declare_id. Behavior
        # unchecked, not an audit.
        self.assertEqual(r["label"],
                         "LayerZero Endpoint V2")
        self.assertEqual(
            r["program_id"],
            "76y77prsiCMvXMjuoZ5VRrhG5qYBrUMYTE5Wg"
            "HqgjEn6")
        self.assertEqual(r["program"]["bytecode_len"],
                         819944)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "caa868d80b000c488e60e99828e366e773dde8"
            "77ccc92b67f81df03b608639d4")
        self.assertEqual(r["elf"]["text_len"], 737360)
        self.assertEqual(r["program"]["deployed_slot"],
                         268607546)
        self.assertEqual(
            r["program"]["programdata"],
            "9RJbAS28AVA4WamkGMHBA3eymx4AsoPWAbJkN"
            "28CqJCz")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_layerzero_endpoint_v2_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "layerzero-endpoint-v2-2026-12-31.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "4QMpxbFQpupw6QzteuYnjgnfaP6BGZx4fW3PZT"
            "fBzTuY")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "J9bKyybzRMrk99SqUCxwfe5iRZ9vcb8MPGG3af"
            "Ar1S5W")
        self.assertEqual(vb["deployed_slot"], 268607546)

    def test_layerzero_endpoint_v2_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "layerzero-endpoint-v2-2026-12-31.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["BrpxrCzQdbvAYdjRzGVX3vdw2L2JgNdosLeT"
             "g9tT82L",
             "9mksGfeJsVAWS24G9RQbHgJUMWhJGemTfDpp"
             "aJQnaAzi"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_layerzero_endpoint_v2_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "layerzero-endpoint-v2-2026-12-31.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         89882)
        self.assertEqual(census["instruction_slots"],
                         92170)
        self.assertEqual(census["distinct_opcodes"], 44)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 24)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)


    def test_hyperlane_mailbox_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "hyperlane-mailbox-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #88. Hyperlane Mailbox.
        # ID verified at issuance from the
        # official hyperlane-xyz
        # hyperlane-registry solanamainnet
        # addresses.yaml mailbox. Behavior
        # unchecked, not an audit.
        self.assertEqual(r["label"],
                         "Hyperlane Mailbox")
        self.assertEqual(
            r["program_id"],
            "E588QtVUvresuXq2KoNEwAmoifCzYGpRBdH"
            "ByN9KQMbi")
        self.assertEqual(r["program"]["bytecode_len"],
                         211024)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "751c8abb466b9ca3aca48bd1ddaedfc84dd1"
            "e22e53bada18b779b2b7aa44385c")
        self.assertEqual(r["elf"]["text_len"], 151520)
        self.assertEqual(r["program"]["deployed_slot"],
                         479943291)
        self.assertEqual(
            r["program"]["programdata"],
            "FFicpnbYxbbPE9j91w7DxdybZJ4uPyRe2k7P"
            "mgQ8RaQk")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_hyperlane_mailbox_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "hyperlane-mailbox-2026-12-31.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "3oocunLfAgATEqoRyW7A5zirsQuHJh6YjD4kR"
            "eiVVKLa")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(
            vb["address"],
            "DB4aB1pxshcRG79zSBfbw8vMGWiNbycpvBVP"
            "TkmWu5it")
        self.assertEqual(vb["deployed_slot"], 479943291)
        self.assertEqual(
            vb["deploy_slot_relation"],
            "recorded-before-deployment")
        self.assertEqual(
            vb["record"]["recorded_deploy_slot"],
            287360692)

    def test_hyperlane_mailbox_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "hyperlane-mailbox-2026-12-31.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["EQfv68jxCKZJ6QdrLzyw3zWpZzHNR25mfRic"
             "4sHF69hD",
             "F7M81PBWSD1Rm4KUSBbjtBphvzk8Jki1fgHVz"
             "uiSCHM5"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_hyperlane_mailbox_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "hyperlane-mailbox-2026-12-31.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         18155)
        self.assertEqual(census["instruction_slots"],
                         18940)
        self.assertEqual(census["distinct_opcodes"], 57)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 31)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)


    def test_axelar_gateway_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "axelar-gateway-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #89. Axelar Gateway. ID
        # verified at issuance from the
        # official axelarnetwork
        # axelar-amplifier-solana gateway
        # lib.rs mainnet declare_id.
        # Behavior unchecked, not an audit.
        self.assertEqual(r["label"],
                         "Axelar Gateway")
        self.assertEqual(
            r["program_id"],
            "gtwqvLL93XK7pC2eMvfGamqokvs19AytzaV"
            "hrL2iKiz")
        self.assertEqual(r["program"]["bytecode_len"],
                         493848)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "4e15f4c3683c0ba1c2b34a1ebb4831c1966"
            "3457e29c2784c10df27d7d2aa3141")
        self.assertEqual(r["elf"]["text_len"], 428880)
        self.assertEqual(r["program"]["deployed_slot"],
                         414500148)
        self.assertEqual(
            r["program"]["programdata"],
            "6mBX5sfLLdXeUseKzcTQi5v2cuWLTGawzvs"
            "2bzBCftfL")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_axelar_gateway_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "axelar-gateway-2026-12-31.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "upasKKwjeYapRCgP98S4zmUJmPRi9qcmRyr"
            "6ji8xHQd")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "on-curve keypair")
        self.assertTrue(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(
            vb["address"],
            "3YFL6B6CtECC5z3UGmj8FvzYjYKmPWD7SPc"
            "i8F79idDa")
        self.assertEqual(vb["deployed_slot"], 414500148)
        self.assertEqual(
            vb["deploy_slot_relation"], "equal")
        self.assertEqual(
            vb["record"]["recorded_deploy_slot"],
            414500148)
        self.assertEqual(
            vb["record"]["git_url"],
            "https://github.com/axelarnetwork/"
            "axelar-amplifier-solana")

    def test_axelar_gateway_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "axelar-gateway-2026-12-31.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [True, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["8WQ2WRHGpzzqeVyCALh7otms14kdUttA3EJ"
             "vfxk8qTrD",
             "B7u2YLBrU6YftmaBr4Jqy48ogUEy7Hn2mbF"
             "fpD2WWB88"])
        self.assertIsNone(pins[0]["authority"])
        self.assertTrue(pins[0]["mutable"])
        self.assertEqual(pins[0]["data_length"], 4357)
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_axelar_gateway_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "axelar-gateway-2026-12-31.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         50827)
        self.assertEqual(census["instruction_slots"],
                         53610)
        self.assertEqual(census["distinct_opcodes"], 59)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 14)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_mayan_swift_v2_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "mayan-swift-v2-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #90. Mayan Swift v2. ID
        # verified at issuance from the
        # official Mayan docs Swift page
        # Solana source/destination program.
        # Behavior unchecked, not an audit.
        self.assertEqual(r["label"],
                         "Mayan Swift v2")
        self.assertEqual(
            r["program_id"],
            "mayan34VedncxdK2XobtvWFDXQASUTBX"
            "hUVzt2kKgny")
        self.assertEqual(r["program"]["bytecode_len"],
                         778728)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "01640d60a772f7e49b31d0f4edf5f71f"
            "47d6e6e8b2861b616bd2af37406b4815")
        self.assertEqual(r["elf"]["text_len"], 689256)
        self.assertEqual(r["program"]["deployed_slot"],
                         432030758)
        self.assertEqual(
            r["program"]["programdata"],
            "BxrqnZ1VQ42HBgcQcjxX52Rtd7iSqbQq"
            "pcU5v8Z2goPc")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_mayan_swift_v2_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "mayan-swift-v2-2026-12-31.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "CdzQ3EsNGEzu5K9w1RG9m1rPW6gbckV8"
            "23VWDJ9ghkdr")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "FwdTDeXPXjVAgcgM7Ex9gko1tTCNs1dM"
            "KcSSkfNoSXXj")
        self.assertEqual(vb["deployed_slot"], 432030758)

    def test_mayan_swift_v2_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "mayan-swift-v2-2026-12-31.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["8EdDbsFxkRith7DpJry9b93YJ5F3hr3x"
             "Ld4mnATo7anE",
             "BGLP1kC24Nqs2Tp2LvefsQckoFWWNa9J"
             "PFzYZqatRVZT"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_mayan_swift_v2_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "mayan-swift-v2-2026-12-31.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         82386)
        self.assertEqual(census["instruction_slots"],
                         86157)
        self.assertEqual(census["distinct_opcodes"], 46)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 14)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)


    def test_across_svm_spoke_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "across-svm-spoke-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #91. Across SVM Spoke. ID
        # verified at issuance from the
        # official across-protocol contracts
        # repo svm-spoke declare_id.
        # Behavior unchecked, not an audit.
        self.assertEqual(r["label"],
                         "Across SVM Spoke")
        self.assertEqual(
            r["program_id"],
            "DLv3NggMiSaef97YCkew5xKUHDh13t"
            "VGZ7tydt3ZeAru")
        self.assertEqual(r["program"]["bytecode_len"],
                         1470592)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "df48f0bcb0a416ba0b401d18db1152"
            "30d94834a5ca147ff8d08e7ff6d697a201")
        self.assertEqual(r["elf"]["text_len"], 647448)
        self.assertEqual(r["program"]["deployed_slot"],
                         422799440)
        self.assertEqual(
            r["program"]["programdata"],
            "CpeZE3BmR9wTPZMTpwqqWmW1Gybz9H"
            "ghzemVa1JAQejy")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_across_svm_spoke_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "across-svm-spoke-2026-12-31.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "DpfNVXiFJ8qKMXYqBaNVxUyS6gvwe8"
            "LYs8td7XJchKki")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(
            vb["address"],
            "8r8iWRBFWZXN5K9ELfBAvPgej5RrF3"
            "XDp2qudSmhzsGY")
        self.assertEqual(vb["deployed_slot"], 422799440)
        self.assertEqual(vb["deploy_slot_relation"],
                         "equal")
        self.assertEqual(
            vb["record"]["git_url"],
            "https://github.com/across-protocol/"
            "contracts")
        self.assertEqual(
            vb["record"]["commit"],
            "d8da3000f1aba2593e712a9942a324"
            "9bf8e8205b")

    def test_across_svm_spoke_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "across-svm-spoke-2026-12-31.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["3gyFMiVwmzrasMyQVzR2e4VRvMgRL"
             "Y1ciNf8op6hqqnp",
             "2tQJ8nEuoJssmeQHCFCMEups1FQohX"
             "6uBxpsR143BZn1"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_across_svm_spoke_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "across-svm-spoke-2026-12-31.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         77676)
        self.assertEqual(census["instruction_slots"],
                         80931)
        self.assertEqual(census["distinct_opcodes"], 52)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 14)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_allbridge_core_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "allbridge-core-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #92. Allbridge Core. ID
        # verified at issuance from the
        # official allbridge-io
        # allbridge-core-docs README Solana
        # Bridge listing.
        # Behavior unchecked, not an audit.
        self.assertEqual(r["label"],
                         "Allbridge Core")
        self.assertEqual(
            r["program_id"],
            "BrdgN2RPzEMWF96ZbnnJaUtQDQx7V"
            "RXYaHHbYCBvceWB")
        self.assertEqual(r["program"]["bytecode_len"],
                         1770736)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "bc762262bc7d78b454af62e627e33b"
            "38c53f9ba6b68f1a4d85021bc7189c2d13")
        self.assertEqual(r["elf"]["text_len"], 76984)
        self.assertEqual(r["program"]["deployed_slot"],
                         441900190)
        self.assertEqual(
            r["program"]["programdata"],
            "GMztYKwP1HktGVArjhkEQUYbteqy9Q"
            "MU8A9etUC5R4KT")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_allbridge_core_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "allbridge-core-2026-12-31.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "tempg6Y1TeRAYm5aHG43yGAtV5UYCN"
            "uHFpC17hmYAWz")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "on-curve keypair")
        self.assertTrue(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "6go63qxwu4xZo2eX3nZ6wapMCUwyEP"
            "6k5xLYhJE5y25N")
        self.assertEqual(vb["deployed_slot"], 441900190)

    def test_allbridge_core_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "allbridge-core-2026-12-31.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["JBYknXpzCrUfG577BxPjr5zcK7jto8"
             "jXgxiZfumM816k",
             "3t5dciWWdWCGGkz1i2WMEgjvkEY7J"
             "DuEHs7UWMMVTzcH"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_allbridge_core_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "allbridge-core-2026-12-31.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         9191)
        self.assertEqual(census["instruction_slots"],
                         9623)
        self.assertEqual(census["distinct_opcodes"], 54)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 14)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_jupiter_lend_earn_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lend-earn-2027-01-01.json")
        r = json.loads(path.read_text())
        # Receipt #98. Jupiter Lend Earn main
        # market program. ID from official
        # developers.jup.ag program addresses,
        # Jupiter Lend main market listing.
        # Behavior unchecked, not an audit.
        self.assertEqual(r["label"],
                         "Jupiter Lend Earn")
        self.assertEqual(
            r["program_id"],
            "jup3YeL8QhtSx1e253b2FDvsMNC87fDr"
            "gQZivbrndc9")
        self.assertEqual(r["program"]["bytecode_len"],
                         660660)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "ff22d78619055ea05ebee369cab72f07"
            "656efb209974c2bbf2ce384afd91386c")
        self.assertEqual(r["elf"]["text_len"],
                         553304)
        self.assertEqual(r["program"]["deployed_slot"],
                         453954884)
        self.assertEqual(
            r["program"]["programdata"],
            "3zB5SLYJoqDPN21s54MCkLeDPuMKQH9v"
            "NCSaZKSWTZZd")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_jupiter_lend_earn_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lend-earn-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "4MsgBB5VPoTrUSp5XnfbViV386C1UnsT"
            "difLBw33ZMSJ")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "8xCZaGPyF2N1Q51LPqAZJrjwhomHqDBz"
            "grQD3Goi16zu")
        self.assertEqual(vb["deployed_slot"],
                         453954884)

    def test_jupiter_lend_earn_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lend-earn-2027-01-01.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["2dqrzUvnqyA9NFGbvga6Fhv3bwmzGQcm"
            "sAQWwr2jQvND",
             "3kGxQU7grnkpqujV4LF7YbSZHELnGj9T"
            "77pbejmYQh9P"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_jupiter_lend_earn_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lend-earn-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         65621)
        self.assertEqual(census["instruction_slots"],
                         69163)
        self.assertEqual(census["distinct_opcodes"],
                         54)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 14)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_jupiter_lend_liquidity_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lend-liquidity-2027-01-01.json")
        r = json.loads(path.read_text())
        # Receipt #100. Jupiter Lend Liquidity
        # main market, distinct from the Earn
        # program receipted at #98. ID verified
        # at issuance from official Jupiter
        # developers.jup.ag program addresses
        # main market listing. Behavior
        # unchecked, not an audit.
        self.assertEqual(r["label"],
                         "Jupiter Lend Liquidity")
        self.assertEqual(
            r["program_id"],
            "jupeiUmn818Jg1ekPURTpr4mFo29p46vygy"
            "ykFJ3wZC")
        self.assertEqual(r["program"]["bytecode_len"],
                         791164)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "f7be679179291c719b204eb031cc134fe"
            "94a5299cd4bfdf705ba632863cffafe")
        self.assertEqual(r["elf"]["text_len"],
                         711112)
        self.assertEqual(r["program"]["deployed_slot"],
                         453953579)
        self.assertEqual(
            r["program"]["programdata"],
            "J6Ry5yuy4Vp4kNa1PTGASiHJxZ8x4pgR"
            "PaJ18SmnqtW5")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_jupiter_lend_liquidity_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lend-liquidity-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "4MsgBB5VPoTrUSp5XnfbViV386C1UnsTd"
            "ifLBw33ZMSJ")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "CGhKbKsXqPFFmf4R667ca1jbQfjxyd5et"
            "awdt4KgcJRZ")
        self.assertEqual(vb["deployed_slot"],
                         453953579)

    def test_jupiter_lend_liquidity_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lend-liquidity-2027-01-01.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["7fmNiA8BTTCx8L3HN4vGY1NTVEYx33k2"
             "Dh7Tjr2uH92n",
             "HGuo448QWd2NGGsEnkhTNfjtf2pCCPRXZ"
             "1d9CHwJdEre"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_jupiter_lend_liquidity_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lend-liquidity-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         83810)
        self.assertEqual(census["instruction_slots"],
                         88889)
        self.assertEqual(census["distinct_opcodes"],
                         54)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 14)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_meteora_dlmm_pro_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "meteora-dlmm-pro-2027-01-01.json")
        r = json.loads(path.read_text())
        # Receipt #108. Meteora DLMM Pro
        # mainnet, ID reverified at
        # issuance from the official
        # docs.meteora.ag DLMM Pro pages.
        # Behavior unchecked, not an audit.
        self.assertEqual(r["label"],
                         "Meteora DLMM Pro")
        self.assertEqual(
            r["program_id"],
            "dPro1D5wiqnGMH8vMDG23jh35btTHoWdy"
            "qXjqkqxe8n")
        self.assertEqual(r["program"]["bytecode_len"],
                         1594944)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "f5772ba1320cb9aa633c2f73081d7650"
            "656443d1f3773b5ac0e7125e97153a95")
        self.assertEqual(r["elf"]["text_len"],
                         1556392)
        self.assertEqual(r["program"]["deployed_slot"],
                         482848103)
        self.assertEqual(
            r["program"]["programdata"],
            "2DWGYwAUkcKYKNiHcoH17ZA3VcYDrwUH"
            "d6LYeDXdTcNz")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_meteora_dlmm_pro_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "meteora-dlmm-pro-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "JADaUV8kvDpDbJr55wxXJHVaBS3VCj8t"
            "hZZHjfeuCVLd")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "9Lj8vuxHJehsDMjoa9MdjkX4XKYgWicR"
            "nkQKZT7t5KF6")
        self.assertEqual(vb["deployed_slot"],
                         482848103)

    def test_meteora_dlmm_pro_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "meteora-dlmm-pro-2027-01-01.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [True, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["5YmRW29jcdEAsXTmHtvWwvN8K9znERw"
             "Yjqy7KydQMLNt",
             "DfyxZMyuzmZyY9U8NjvACRb1hbtFcQy5"
             "tackMQKyHCKC"])
        self.assertIsNone(pins[0]["authority"])
        self.assertTrue(pins[0]["mutable"])
        self.assertEqual(pins[0]["data_length"], 11464)
        self.assertEqual(
            pins[0]["data_sha256"],
            "fd173a8b76734f48b83779621ef59bf9"
            "b771a76b019683081f55828d3ea5ebde")
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_meteora_dlmm_pro_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "meteora-dlmm-pro-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".rodata", ".text", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         184284)
        self.assertEqual(census["instruction_slots"],
                         194549)
        self.assertEqual(census["distinct_opcodes"],
                         61)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 17)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 2)

    def test_exponent_core_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "exponent-core-2027-01-02.json")
        r = json.loads(path.read_text())
        # Receipt #111. Exponent Core mainnet, ID
        # reverified at issuance from the
        # official Exponent docs
        # (docs.exponent.finance Programs &
        # Security). Behavior unchecked, not
        # an audit.
        self.assertEqual(r["label"], "Exponent Core")
        self.assertEqual(
            r["program_id"],
            "ExponentnaRg3CQbW6dqQNZKXp7gtZ9D"
            "GMp1cwC4HAS7")
        self.assertEqual(r["program"]["bytecode_len"],
                         2023961)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "dd2b8426f820ef010b2a27564c89aa38"
            "a62422183ccb45197b5377d295e8d938")
        self.assertEqual(r["elf"]["text_len"],
                         1434520)
        self.assertEqual(r["program"]["deployed_slot"],
                         456483984)
        self.assertEqual(
            r["program"]["programdata"],
            "BA7Hr379x6GD59VrFtW7zaYnuY64deZE"
            "kngHK93qrK7u")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_exponent_core_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "exponent-core-2027-01-02.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "2tX7aHkV1r7am6bnTPqQJNBbEkbqDpNW"
            "HBYPahSQb9TP")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(
            vb["address"],
            "5fK1unpfoDfegYUT9eYYeLEaAVKpoGWb"
            "gNwJJnWbrUbw")
        self.assertEqual(vb["deployed_slot"],
                         456483984)
        self.assertEqual(vb["deploy_slot_relation"],
                         "recorded-before-deployment")
        self.assertEqual(
            vb["record"]["git_url"],
            "https://github.com/exponent-finance/"
            "exponent-core")
        self.assertEqual(
            vb["record"]["recorded_deploy_slot"],
            419311653)

    def test_exponent_core_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "exponent-core-2027-01-02.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["82sdqRWiKxE9C12WQLFzFM16NJPntCFk"
            "gGf5gx6QR6WN",
             "EPp2nfjp3sBmEhcJqPyrkbtxk3Dknywa"
            "ad7XhGdk2URj"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_exponent_core_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "exponent-core-2027-01-02.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".rodata", ".text", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         172650)
        self.assertEqual(census["instruction_slots"],
                         179315)
        self.assertEqual(census["distinct_opcodes"],
                         61)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 34)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_adrena_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "adrena-2027-01-01.json")
        r = json.loads(path.read_text())
        # Receipt #110. Adrena mainnet, ID
        # reverified at issuance from the
        # official AdrenaFoundation GitHub
        # org (adrena-abi declare_id and
        # ADRENA_PROGRAM_ID). Behavior
        # unchecked, not an audit.
        self.assertEqual(r["label"], "Adrena")
        self.assertEqual(
            r["program_id"],
            "13gDzEXCdocbj8iAiqrScGo47NiSuYENG"
            "sRqi3SEAwet")
        self.assertEqual(r["program"]["bytecode_len"],
                         29920)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "1fdbae05d56e889e0cfee5245ff5db35d"
            "83c71d00cd044dea76cc64fa2c84fcd")
        self.assertEqual(r["elf"]["text_len"],
                         27816)
        self.assertEqual(r["program"]["deployed_slot"],
                         484396688)
        self.assertEqual(
            r["program"]["programdata"],
            "J9oNkkVN1PTXwbaT7aNWZDREYUcXD3AZ"
            "aYTXtarsSDTr")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_adrena_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "adrena-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "7VzEXYvGmLg3tdVuFuGFQdr7GP5tutTU"
            "t8EcTGHvG8Ev")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "EyabrRxofCv2H7fdY5Di6tSTT6EG9cK7"
            "2TdGRpL4ZoVM")
        self.assertEqual(vb["deployed_slot"],
                         484396688)

    def test_adrena_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "adrena-2027-01-01.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["CBQbeETHKMbisqSv4tBqAoDR3RvKizk"
             "XTnDrWX2PGncK",
             "6k5oGsciighwgM3AbLBC9ezYUATGHKY"
             "Mxmdxit9BKU3f"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_adrena_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "adrena-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".rodata", ".text", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         3328)
        self.assertEqual(census["instruction_slots"],
                         3477)
        self.assertEqual(census["distinct_opcodes"],
                         52)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 11)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_flash_trade_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "flash-trade-2027-01-01.json")
        r = json.loads(path.read_text())
        # Receipt #109. Flash Trade mainnet,
        # ID reverified at issuance from the
        # official flash-trade GitHub org
        # (flash-sdk-rust declare_id and
        # flash-sdk-v2 mainnet-beta constant).
        # Behavior unchecked, not an audit.
        self.assertEqual(r["label"], "Flash Trade")
        self.assertEqual(
            r["program_id"],
            "FLASH6Lo6h3iasJKWDs2F8TkW2UKf3s15"
            "C8PMGuVfgBn")
        self.assertEqual(r["program"]["bytecode_len"],
                         7058195)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "4f79b70500370002a2eb1bc762dae1a1cc"
            "8850e4ef7f2c6ee59d6ea54574ef9a")
        self.assertEqual(r["elf"]["text_len"],
                         5646024)
        self.assertEqual(r["program"]["deployed_slot"],
                         447531048)
        self.assertEqual(
            r["program"]["programdata"],
            "8ta4NRHQxtYta4w1VqtW9mKDwrnS5F8wR"
            "cSJDKLTGjTi")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_flash_trade_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "flash-trade-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "dhfZwJfdesv7fNW3nngCSjeGbx9zWUusL"
            "tfPaWbVKvo")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "9ZvzpKeyKcC3xL2TeR1ftpNdDUpmCdFYi"
            "5SppP6qjwHo")
        self.assertEqual(vb["deployed_slot"],
                         447531048)

    def test_flash_trade_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "flash-trade-2027-01-01.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["22S4zNkycbHZtgvnKCuoXeChwddLJeuX"
             "QNGP7wuwbpTQ",
             "6MfZ2AcnWMGALfUQJ3hV3BF7b3MaJf8H"
             "stxYpvzx6fqP"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_flash_trade_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "flash-trade-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         674793)
        self.assertEqual(census["instruction_slots"],
                         705753)
        self.assertEqual(census["distinct_opcodes"],
                         62)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 13)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_nosana_staking_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "nosana-staking-2027-01-01.json")
        r = json.loads(path.read_text())
        # Receipt #107. Nosana Staking
        # mainnet, ID reverified at
        # issuance from the official
        # nosana-ci/nosana-programs README
        # program table. Behavior
        # unchecked, not an audit.
        self.assertEqual(r["label"],
                         "Nosana Staking")
        self.assertEqual(
            r["program_id"],
            "nosScmHY2uR24Zh751PmGj9ww9QRNHewh"
            "9H59AfrTJE")
        self.assertEqual(r["program"]["bytecode_len"],
                         706496)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "5d7f5f3c53cdb3d20dba6e5497e0b7460"
            "3d87d2c94f1b774eae4c6da8aeb66e8")
        self.assertEqual(r["elf"]["text_len"],
                         262408)
        self.assertEqual(r["program"]["deployed_slot"],
                         433074263)
        self.assertEqual(
            r["program"]["programdata"],
            "FB9Am2Zg3AgvQaAy3gwBK8h1J8ryixjex"
            "V3jhLbcP2i8")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_nosana_staking_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "nosana-staking-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "GXs53JMXbgdMDhtmjE9iNgSmC1gu8f3ad"
            "ZhXuCEq1Bx9")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(
            vb["address"],
            "CmjQRyjprpaxLX62zkjduRWY4GRWHriGB"
            "mAq7iJDc7o3")
        self.assertEqual(vb["deployed_slot"],
                         433074263)
        self.assertEqual(
            vb["deploy_slot_relation"],
            "recorded-before-deployment")
        self.assertEqual(
            vb["record"]["recorded_deploy_slot"],
            235321297)
        self.assertEqual(
            vb["record"]["git_url"],
            "https://github.com/nosana-ci/"
            "nosana-programs.git")
        self.assertEqual(vb["record"]["commit"],
                         "v2.2.8")

    def test_nosana_staking_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "nosana-staking-2027-01-01.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [True, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["7eKmvirydj1RFuNAnwgU2maEBqPwwefPJ"
             "SwUzwxjoRx9",
             "8KrBncC6gcyDN9vJrKbeQZSCPiGz93XTy"
             "g9PQmX5q4qm"])
        self.assertIsNone(pins[0]["authority"])
        self.assertTrue(pins[0]["mutable"])
        self.assertEqual(pins[0]["data_length"], 1935)
        self.assertEqual(
            pins[0]["data_sha256"],
            "e649cc74a3a55e8886bdd000ee413ee32"
            "a38b652df04f7323710bc0da4df593b")
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_nosana_staking_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "nosana-staking-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         30951)
        self.assertEqual(census["instruction_slots"],
                         32801)
        self.assertEqual(census["distinct_opcodes"],
                         58)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 37)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_jupiter_lend_referral_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lend-referral-2027-01-01.json")
        r = json.loads(path.read_text())
        # Receipt #106. Jupiter Lend
        # Referral mainnet, distinct from
        # the Lend AMM program receipted
        # at #105, the Lending Rewards
        # Rate Model at #104, the
        # Flashloan program at #103.
        # ID reverified at issuance from
        # official Jupiter developers.jup.ag
        # program addresses mainnet listing.
        # Behavior unchecked, not an audit.
        self.assertEqual(r["label"],
                         "Jupiter Lend Referral")
        self.assertEqual(
            r["program_id"],
            "LrefWFcNXGnLxnQUdKmuJ1U3fUrFBdN"
            "km6xCfVfWwQW")
        self.assertEqual(r["program"]["bytecode_len"],
                         844408)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "9cc89b941d9c6e7c9d2668c4120e0465"
            "dbe84a5bff37a12ffa7874024a890b66")
        self.assertEqual(r["elf"]["text_len"],
                         743648)
        self.assertEqual(r["program"]["deployed_slot"],
                         473047017)
        self.assertEqual(
            r["program"]["programdata"],
            "9R3DHBatSYB4gUfMM8SDqRUurf3tDUnp"
            "qvAPFDBniygS")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_jupiter_lend_referral_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lend-referral-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "HYbxGkNvEwvZ14RzJHPB9h3dWfXjxwAE"
            "hkyzJRHx1hBf")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "on-curve keypair")
        self.assertTrue(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "FNUMrAmHFJhBfMbxvg6TWCxqe3NohVTo"
            "ydFdp5dCfAA9")
        self.assertEqual(vb["deployed_slot"],
                         473047017)

    def test_jupiter_lend_referral_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lend-referral-2027-01-01.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["4zhTx7wk5suvK7xZUtFQQvhpfd8ua8pC"
             "BCsdBsXSaQVN",
             "Ar1Lxe8fm2HtJ2r763yxo2XMgiWca4FN"
             "c8DwuFNvtfBp"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_jupiter_lend_referral_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lend-referral-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         88417)
        self.assertEqual(census["instruction_slots"],
                         92956)
        self.assertEqual(census["distinct_opcodes"],
                         55)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 14)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_jupiter_lend_amm_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lend-amm-2027-01-01.json")
        r = json.loads(path.read_text())
        # Receipt #105. Jupiter Lend AMM
        # mainnet, distinct from the
        # Lending Rewards Rate Model
        # program receipted at #104, the
        # Flashloan program at #103, the
        # Oracle program at #102.
        # ID reverified at issuance from
        # official Jupiter developers.jup.ag
        # program addresses mainnet listing.
        # Behavior unchecked, not an audit.
        self.assertEqual(r["label"],
                         "Jupiter Lend AMM")
        self.assertEqual(
            r["program_id"],
            "jupZ4m2GqUCJ5iueMfzQf8khFfH31d4"
            "XAQt3RzCT9Vd")
        self.assertEqual(r["program"]["bytecode_len"],
                         1248304)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "81a37033b308eb4fcc4ec4ebfb644bc5"
            "cbc1c9f262a2063cb3f38202337e54c7")
        self.assertEqual(r["elf"]["text_len"],
                         1109024)
        self.assertEqual(r["program"]["deployed_slot"],
                         473720900)
        self.assertEqual(
            r["program"]["programdata"],
            "E4TqU7cqaKuAmpHZt2RZ6W4zPKqbC5K5"
            "muE3M2T5ZL1S")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_jupiter_lend_amm_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lend-amm-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "4MsgBB5VPoTrUSp5XnfbViV386C1UnsT"
            "difLBw33ZMSJ")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "6urotpMkke4eZwEUWzU9GXiBdx8beMzv"
            "kTXYvxJSpBKJ")
        self.assertEqual(vb["deployed_slot"],
                         473720900)

    def test_jupiter_lend_amm_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lend-amm-2027-01-01.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["GKYmwiomB85Kh6fqptDXJmooe29nRQph"
             "D7BfHBT9Y7Nb",
             "7xfxNeDBWMKMsDdzsBxxAkVzrGLZVBt4"
             "R75Xa48rAjQ6"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_jupiter_lend_amm_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lend-amm-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         131315)
        self.assertEqual(census["instruction_slots"],
                         138628)
        self.assertEqual(census["distinct_opcodes"],
                         55)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 5)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_jupiter_lending_rewards_rate_model_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lending-rewards-"
                  "rate-model-2027-01-01.json")
        r = json.loads(path.read_text())
        # Receipt #104. Jupiter Lending
        # Rewards Rate Model mainnet,
        # distinct from the Flashloan
        # program receipted at #103, the
        # Oracle program at #102, the
        # Vaults Borrow program at #101.
        # ID reverified at issuance from
        # official Jupiter developers.jup.ag
        # program addresses mainnet listing.
        # Behavior unchecked, not an audit.
        self.assertEqual(
            r["label"],
            "Jupiter Lending Rewards Rate Model")
        self.assertEqual(
            r["program_id"],
            "jup7TthsMgcR9Y3L277b8Eo9uboVSmu1"
            "utkuXHNUKar")
        self.assertEqual(r["program"]["bytecode_len"],
                         332632)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "293e359f42eb3ddee9366b8e4def1603"
            "379b1e48b59972059bb67b4306c59e66")
        self.assertEqual(r["elf"]["text_len"],
                         277568)
        self.assertEqual(r["program"]["deployed_slot"],
                         453954509)
        self.assertEqual(
            r["program"]["programdata"],
            "DagbFF3qaJhybh4S2msH2rA8FraijvUL"
            "bcAyuXCQJ4qx")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_jupiter_lending_rewards_rate_model_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lending-rewards-"
                  "rate-model-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "4MsgBB5VPoTrUSp5XnfbViV386C1UnsT"
            "difLBw33ZMSJ")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "GJAs8MMRvoegGfTdNNX2fFowLm4xzCgE"
            "moTMSDTxujpH")
        self.assertEqual(vb["deployed_slot"],
                         453954509)

    def test_jupiter_lending_rewards_rate_model_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lending-rewards-"
                  "rate-model-2027-01-01.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["GdYbJAGTjSasWDr8wGvpXdWAVM4JZTa"
             "3vRi2JrPZCuBD",
             "CPmAsTq1icRom6tPWbtf4szT6JBsAkD"
             "frsx2jvKVKAxz"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_jupiter_lending_rewards_rate_model_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-lending-rewards-"
                  "rate-model-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         32556)
        self.assertEqual(census["instruction_slots"],
                         34696)
        self.assertEqual(census["distinct_opcodes"],
                         54)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 15)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_jupiter_flashloan_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-flashloan-2027-01-01.json")
        r = json.loads(path.read_text())
        # Receipt #103. Jupiter Flashloan
        # mainnet, distinct from the
        # Oracle program receipted at #102,
        # the Vaults Borrow program at #101,
        # the Liquidity program at #100. ID
        # reverified at issuance from
        # official Jupiter developers.jup.ag
        # program addresses mainnet listing.
        # Behavior unchecked, not an audit.
        self.assertEqual(r["label"],
                         "Jupiter Flashloan")
        self.assertEqual(
            r["program_id"],
            "jupgfSgfuAXv4B6R2Uxu85Z1qdzgju79"
            "s6MfZekN6XS")
        self.assertEqual(r["program"]["bytecode_len"],
                         356732)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "b9d57b914196fe34d7ec55b732d4f78d"
            "28f54e13d329141e7e0e7dac1c2b9c09")
        self.assertEqual(r["elf"]["text_len"],
                         296224)
        self.assertEqual(r["program"]["deployed_slot"],
                         430476301)
        self.assertEqual(
            r["program"]["programdata"],
            "ESoMWjdS6i8pMgc75SN4s1gNotRDtNLo"
            "x4uCxk6udXqY")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_jupiter_flashloan_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-flashloan-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "4MsgBB5VPoTrUSp5XnfbViV386C1UnsT"
            "difLBw33ZMSJ")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "BkA5iRNHPfZcbPsUN3xM7AJKfLrgvPN5"
            "FxPHm7daM9JB")
        self.assertEqual(vb["deployed_slot"],
                         430476301)

    def test_jupiter_flashloan_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-flashloan-2027-01-01.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["EZMoWhxHoDXWdVQg5dysKCjkz6LaM7nG"
             "pFeaRRgEwjkW",
             "V9i3zy6fS5XP2yTqsRvzmCXsLLXPpYEn"
             "WWeHrgiSLAr"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_jupiter_flashloan_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-flashloan-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         35105)
        self.assertEqual(census["instruction_slots"],
                         37028)
        self.assertEqual(census["distinct_opcodes"],
                         54)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 13)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_jupiter_oracle_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-oracle-2027-01-01.json")
        r = json.loads(path.read_text())
        # Receipt #102. Jupiter Oracle
        # mainnet, distinct from the Vaults
        # Borrow program receipted at #101,
        # the Liquidity program at #100 and
        # the Earn program at #98. ID
        # reverified at issuance from
        # official Jupiter developers.jup.ag
        # program addresses mainnet listing.
        # Behavior unchecked, not an audit.
        self.assertEqual(r["label"],
                         "Jupiter Oracle")
        self.assertEqual(
            r["program_id"],
            "jupnw4B6Eqs7ft6rxpzYLJZYSnrpRgPcr"
            "589n5Kv4oc")
        self.assertEqual(r["program"]["bytecode_len"],
                         795040)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "412ff998cdd15f14cf9e397bc2c0bf931"
            "2093ecce90b3c9657128a8657d7025a")
        self.assertEqual(r["elf"]["text_len"],
                         686536)
        self.assertEqual(r["program"]["deployed_slot"],
                         466022647)
        self.assertEqual(
            r["program"]["programdata"],
            "A5jX8nt82Pj5aQyrtooMPkgrfk5myqNRj"
            "uxC6urSJKAT")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_jupiter_oracle_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-oracle-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "4MsgBB5VPoTrUSp5XnfbViV386C1UnsTd"
            "ifLBw33ZMSJ")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "HrEudXjWdZfgh2T7uH5KmPWTqe1cDJY2y"
            "YzLRg9pTu8v")
        self.assertEqual(vb["deployed_slot"],
                         466022647)

    def test_jupiter_oracle_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-oracle-2027-01-01.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["Gsm6HdoDs9tDUL2rL9hQ7J9NvPkMpib7"
             "sUDFRXrf4Yop",
             "GsUHwnwj4XdKjYgtJM2pvrQ6S4aPPsYUe"
             "DCQGzLDZnnc"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_jupiter_oracle_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-oracle-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         80585)
        self.assertEqual(census["instruction_slots"],
                         85817)
        self.assertEqual(census["distinct_opcodes"],
                         55)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 26)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_jupiter_vaults_borrow_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-vaults-borrow-2027-01-01.json")
        r = json.loads(path.read_text())
        # Receipt #101. Jupiter Vaults Borrow
        # mainnet, distinct from the Liquidity
        # program receipted at #100 and the
        # Earn program at #98. ID reverified
        # at issuance from official Jupiter
        # developers.jup.ag program addresses
        # mainnet listing. Behavior
        # unchecked, not an audit.
        self.assertEqual(r["label"],
                         "Jupiter Vaults Borrow")
        self.assertEqual(
            r["program_id"],
            "jupr81YtYssSyPt8jbnGuiWon5f6x9TcDE"
            "FxYe3Bdzi")
        self.assertEqual(r["program"]["bytecode_len"],
                         2187996)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "bea4108086e314c352dcf3440a255afbc"
            "f52a09555019cdbca89bdb6848f3a44")
        self.assertEqual(r["elf"]["text_len"],
                         1443576)
        self.assertEqual(r["program"]["deployed_slot"],
                         473721033)
        self.assertEqual(
            r["program"]["programdata"],
            "3EgkASqSXVcgD4s3BXR9dU8DGn5usNhNb"
            "kakCKYRvkAC")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_jupiter_vaults_borrow_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-vaults-borrow-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "4MsgBB5VPoTrUSp5XnfbViV386C1UnsTd"
            "ifLBw33ZMSJ")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "2Z2rVHH1GMNHGgdVUj9xdwFZSQH773hCg"
            "bjWELBVLvHs")
        self.assertEqual(vb["deployed_slot"],
                         473721033)

    def test_jupiter_vaults_borrow_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-vaults-borrow-2027-01-01.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["pEecgBa7EpozpN9ef6KS8PEBa4ETCyC9Q"
             "Q3N5qpiNnr",
             "9Xcn6Pd2pqRSgaeA4A3eJ7VSSsVSZuJ9d"
             "kY5up1zBfL9"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_jupiter_vaults_borrow_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "jupiter-vaults-borrow-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         170752)
        self.assertEqual(census["instruction_slots"],
                         180447)
        self.assertEqual(census["distinct_opcodes"],
                         56)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 5)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_circle_cctp_message_transmitter_v1_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "circle-cctp-message-transmitter-v1-2027-01-01.json")
        r = json.loads(path.read_text())
        # Receipt #99. Circle CCTP V1 (legacy)
        # MessageTransmitter, distinct from
        # the V2 transmitter receipted at #95.
        # ID verified at issuance from
        # official Circle docs, developers.
        # circle.com CCTP V1 Solana programs
        # mainnet listing, legacy labelled.
        # Behavior unchecked, not an audit.
        self.assertEqual(r["label"],
                         "Circle CCTP MessageTransmitter V1")
        self.assertEqual(
            r["program_id"],
            "CCTPmbSD7gX1bxKPAmg77w8oFzNFpaQi"
            "QUWD43TKaecd")
        self.assertEqual(r["program"]["bytecode_len"],
                         1228720)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "66b498cef31f8e81d643518ae588bedf"
            "7f6b41744904030faef2c4fa52ea6c14")
        self.assertEqual(r["elf"]["text_len"],
                         541112)
        self.assertEqual(r["program"]["deployed_slot"],
                         312515728)
        self.assertEqual(
            r["program"]["programdata"],
            "AqT6GNqtiEpTjYhAeTwA1orjryPiFFTZ"
            "9REGqE93gpnx")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_circle_cctp_message_transmitter_v1_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "circle-cctp-message-transmitter-v1-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "1379k2eqx8wEZpZzY9esCU1aRu9K5t9B"
            "pRC2tDNueErZ")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "on-curve keypair")
        self.assertTrue(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "CqcPSnp9VYEwEepMtwP4mKjjh23vKteS"
            "ZJHwoqGyRXSd")
        self.assertEqual(vb["deployed_slot"],
                         312515728)

    def test_circle_cctp_message_transmitter_v1_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "circle-cctp-message-transmitter-v1-2027-01-01.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["8uosrLdScsaTEum3yNQxa6bhHELrVp9H"
            "BJK5SMYdXprf",
             "wBkKBxcnfwXBWZgTQLXnLz9jqN2C9cDd"
             "mYgxu5haFiZ"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_circle_cctp_message_transmitter_v1_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "circle-cctp-message-transmitter-v1-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".security.txt", ".dynsym",
             ".dynstr", ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         65523)
        self.assertEqual(census["instruction_slots"],
                         67639)
        self.assertEqual(census["distinct_opcodes"],
                         45)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 85)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_streamflow_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "streamflow-2027-01-01.json")
        r = json.loads(path.read_text())
        # Receipt #97. Streamflow core program.
        # Wormhole NTT checked first: official
        # docs have each token deploy its own
        # manager program, so no canonical
        # singleton exists to receipt. Streamflow
        # ID from official docs.streamflow.finance
        # chain addresses, Solana mainnet.
        # Behavior unchecked, not an audit.
        self.assertEqual(r["label"], "Streamflow")
        self.assertEqual(
            r["program_id"],
            "strmRqUCoQUgGUan5YhzUZa6KqdzwX5L"
            "6FpUxfmKg5m")
        self.assertEqual(r["program"]["bytecode_len"],
                         1096864)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "8d84b7858e7209d390f2b6f8fcda4b1f"
            "eba30156b7763810be3b3763f46e506a")
        self.assertEqual(r["elf"]["text_len"], 715064)
        self.assertEqual(r["program"]["deployed_slot"],
                         449063805)
        self.assertEqual(
            r["program"]["programdata"],
            "796tZf2QrH1ebZTQC1mDHYP6weDqSKuq"
            "beyaXd64Prs")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_streamflow_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "streamflow-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "5u7o2WGgHckh18opTfPsqKb8E3nhDKcR"
            "eBrbzUeXg2n7")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "GW3pfA2fmSazpmyGDzEZp6RxgdChWdjC"
            "N3imHGtTjunm")
        self.assertEqual(vb["deployed_slot"], 449063805)

    def test_streamflow_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "streamflow-2027-01-01.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["HRhMQctPDgMwmRKzwhoC45fhFvNMfvo"
             "vshYoF1ivwGW5",
             "Q7Dtf8MsRk4XVShYMDzG7qguLTpVbY7"
             "bi1Swhwo428Z"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_streamflow_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "streamflow-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         86201)
        self.assertEqual(census["instruction_slots"],
                         89383)
        self.assertEqual(census["distinct_opcodes"], 56)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 14)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_nosana_jobs_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "nosana-jobs-2027-01-01.json")
        r = json.loads(path.read_text())
        # Receipt #96. Nosana Jobs. ID
        # verified at issuance from the
        # official nosana-ci/nosana-programs
        # repo program table, mainnet.
        # Behavior unchecked, not an audit.
        self.assertEqual(r["label"], "Nosana Jobs")
        self.assertEqual(
            r["program_id"],
            "nosJhNRqr2bc9g1nfGDcXXTXvYUmxD4c"
            "Vwy2pMWhrYM")
        self.assertEqual(r["program"]["bytecode_len"],
                         914080)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "610f52b957aaa51ce04b0aaa9cb3a396"
            "a7dcbfc2939e599ad4cc6474c87f3d20")
        self.assertEqual(r["elf"]["text_len"], 490888)
        self.assertEqual(r["program"]["deployed_slot"],
                         479824629)
        self.assertEqual(
            r["program"]["programdata"],
            "7MfLnSgjBq6wf6MMCn25qzPmfe5pAYn"
            "n5zicKSPLCf8v")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_nosana_jobs_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "nosana-jobs-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "GXs53JMXbgdMDhtmjE9iNgSmC1gu8f3"
            "adZhXuCEq1Bx9")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(
            vb["address"],
            "Gy4Z12yXTDZq4Ayy5iHFCMD8y8S5YEh"
            "tr9FX6nqretsw")
        self.assertEqual(
            vb["deploy_slot_relation"],
            "recorded-before-deployment")
        self.assertEqual(
            vb["record"]["recorded_deploy_slot"],
            462434394)
        self.assertEqual(vb["deployed_slot"], 479824629)
        self.assertEqual(vb["record"]["commit"],
                         "v2.2.16")

    def test_nosana_jobs_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "nosana-jobs-2027-01-01.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [True, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["2SfHeDUkwMpCiH3AUQWpRcdc3Sh3Pp"
             "6cVfTnwVCLqEqx",
             "BJpTUtriWKrYggAzGWRsHjtBLUuxag"
             "3QsjM9t9GF2XAs"])
        self.assertIsNone(pins[0]["authority"])
        self.assertTrue(pins[0]["mutable"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_nosana_jobs_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "nosana-jobs-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         57961)
        self.assertEqual(census["instruction_slots"],
                         61361)
        self.assertEqual(census["distinct_opcodes"], 60)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 34)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_circle_cctp_message_transmitter_v2_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "circle-cctp-message-transmitter-v2-2027-01-01.json")
        r = json.loads(path.read_text())
        # Receipt #95. Circle CCTP
        # MessageTransmitterV2. ID verified
        # at issuance from official Circle
        # docs, developers.circle.com CCTP
        # Solana programs mainnet listing.
        # Behavior unchecked, not an audit.
        self.assertEqual(
            r["label"],
            "Circle CCTP MessageTransmitterV2")
        self.assertEqual(
            r["program_id"],
            "CCTPV2Sm4AdWt5296sk4P66VBZ7bEhc"
            "ARwFaaS9YPbeC")
        self.assertEqual(r["program"]["bytecode_len"],
                         493512)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "abbe67181ec4edcad11f4a0773d8bf"
            "658b2e599d6f1365ebfee1ab0f85fe9bb4")
        self.assertEqual(r["elf"]["text_len"], 429216)
        self.assertEqual(r["program"]["deployed_slot"],
                         343321624)
        self.assertEqual(
            r["program"]["programdata"],
            "2w2zCf9f5iyr7qcuWQH4DFNNahBZHg"
            "YkL4UVU3p5T1iS")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_circle_cctp_message_transmitter_v2_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "circle-cctp-message-transmitter-v2-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "9SxKDZRge2ianVfwP1MxzwREMHCn28"
            "gdGbrvhTNRGWRq")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "on-curve keypair")
        self.assertTrue(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "6mNx8RVpgpQJB5XZD9eXi9Ms6wxKQ6"
            "htRdioAimrJHpm")
        self.assertEqual(vb["deployed_slot"], 343321624)

    def test_circle_cctp_message_transmitter_v2_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "circle-cctp-message-transmitter-v2-2027-01-01.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["3wCfxHZKyYGfspuZzAezy5qeCiJvB"
             "D9QyYujiMPi7Ce8",
             "AAWFCfPbHSGiKUzKw5Yna9weJED85"
             "Ehp5LMistpptz4Z"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_circle_cctp_message_transmitter_v2_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "circle-cctp-message-transmitter-v2-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".text", ".rodata", ".data.rel.ro",
             ".dynamic", ".dynsym", ".dynstr",
             ".rel.dyn", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         51072)
        self.assertEqual(census["instruction_slots"],
                         53652)
        self.assertEqual(census["distinct_opcodes"], 45)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 93)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_chainlink_ccip_router_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "chainlink-ccip-router-2027-01-01.json")
        r = json.loads(path.read_text())
        # Receipt #94. Chainlink CCIP
        # Router. ID verified at issuance
        # from official docs.chain.link
        # CCIP Directory Solana mainnet
        # Router listing.
        # Behavior unchecked, not an audit.
        self.assertEqual(r["label"],
                         "Chainlink CCIP Router")
        self.assertEqual(
            r["program_id"],
            "Ccip842gzYHhvdDkSyi2YVCoAWPbY"
            "JoApMFzSxQroE9C")
        self.assertEqual(r["program"]["bytecode_len"],
                         5242880)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "fbea9e5725e47b876905f99133b61d"
            "94ac5a84fdcf761edef636643dc8581b05")
        self.assertEqual(r["elf"]["text_len"], 1176744)
        self.assertEqual(r["program"]["deployed_slot"],
                         470542742)
        self.assertEqual(
            r["program"]["programdata"],
            "4TiMyw3HEBuKRVQEC5pkCUQknmhEM"
            "RTvMFoL5K9urvEB")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_chainlink_ccip_router_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "chainlink-ccip-router-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "GoFoFfEDgALWRTw5dSY3VZQSwbFpv"
            "BEhDv1sFAWzYpbf")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "present")
        self.assertEqual(
            vb["deploy_slot_relation"], "equal")
        self.assertEqual(
            vb["record"]["recorded_deploy_slot"],
            470542742)
        self.assertEqual(
            vb["address"],
            "4S93MJGreZYVgsUAdoQEFAvAE3FBV"
            "bUoaR1x9RyYkREm")
        self.assertEqual(vb["deployed_slot"], 470542742)

    def test_chainlink_ccip_router_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "chainlink-ccip-router-2027-01-01.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [True, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["88xvFQJuXHhKUggwCFBAad5k666K"
             "fE7icF9nKqC7uucA",
             "8apBBmoMnfS9iHr2eqZDecNR5avnm"
             "VzMi5KhCpgVtumM"])
        self.assertTrue(pins[0]["mutable"])
        self.assertIsNone(pins[0]["authority"])
        self.assertEqual(
            pins[0]["data_sha256"],
            "3df1527f00409b52e1e22c72c59a16"
            "17335dfb07b2210ed94591d667f4f7c31e")
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_chainlink_ccip_router_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "chainlink-ccip-router-2027-01-01.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".rodata", ".text", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         140708)
        self.assertEqual(census["instruction_slots"],
                         147093)
        self.assertEqual(census["distinct_opcodes"], 61)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 67)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)

    def test_debridge_dln_destination_receipt(self):
        path = (ROOT / "proof" / "receipts"
                / "debridge-dln-destination-2026-12-31.json")
        r = json.loads(path.read_text())
        # Receipt #93. deBridge DLN
        # Destination. ID verified at
        # issuance from official
        # docs.debridge.com DlnClient
        # destination listing.
        # Behavior unchecked, not an audit.
        self.assertEqual(r["label"],
                         "deBridge DLN Destination")
        self.assertEqual(
            r["program_id"],
            "dst5MGcFPoBeREFAA5E3tU5ij8m5u"
            "VYwkzkSAbsLbNo")
        self.assertEqual(r["program"]["bytecode_len"],
                         688416)
        self.assertEqual(
            r["program"]["bytecode_sha256"],
            "b0494708e9efb5ea42157e40120a805"
            "a6306ded22471daa7cb579aa66e0efdd0")
        self.assertEqual(r["elf"]["text_len"], 658408)
        self.assertEqual(r["program"]["deployed_slot"],
                         482607167)
        self.assertEqual(
            r["program"]["programdata"],
            "p5rEyDSNNnYoQ6Fge34iz2xXjdc3pe"
            "CLEQDzig6N8Hp")
        self.assertEqual(r["staleness_at_issue"]["status"],
                         "fresh")
        self.assertIsNone(r["layout_hash"])
        self.assertEqual(r["program"]["loader"],
                         "upgradeable")
        self.assertTrue(r["program"]["executable"])
        self.assertIsNone(r.get("behavior"))
        self.assertTrue(r["not_an_audit"])

    def test_debridge_dln_destination_authority_leg(self):
        path = (ROOT / "proof" / "receipts"
                / "debridge-dln-destination-2026-12-31.json")
        r = json.loads(path.read_text())
        self.assertEqual(
            r["program"]["upgrade_authority"],
            "6EhmrJSgwCwRrF6aBAQ3ZJV3fWcJJbZ"
            "LwQwyk96azAhj")
        cls = r["authority"]["classification"]
        self.assertEqual(cls["classification"],
                         "off-curve PDA")
        self.assertFalse(cls["on_curve"])
        vb = r["authority"]["verified_build"]
        self.assertEqual(vb["status"], "absent")
        self.assertEqual(
            vb["address"],
            "f8Kc3mviKemdopKB4riFrtGBvihnqxj"
            "5CQQVSUxu149")
        self.assertEqual(vb["deployed_slot"], 482607167)

    def test_debridge_dln_destination_metadata_pins(self):
        path = (ROOT / "proof" / "receipts"
                / "debridge-dln-destination-2026-12-31.json")
        r = json.loads(path.read_text())
        pins = r["metadata"]["pins"]
        self.assertEqual([p["exists"] for p in pins],
                         [False, False])
        self.assertEqual([p["seed"] for p in pins],
                         ["idl", "security"])
        self.assertEqual(
            [p["address"] for p in pins],
            ["53nfoPRpg28NrP6oEgsDofQ5iNHB79"
             "T66o7FCzHLTGzG",
             "FDs5gMvyAfD6qMRx89RwcXS14X29Pq"
             "ciLGrG847i2WDZ"])
        self.assertEqual(
            r["metadata"]["second_read"]["verdict"],
            "match")

    def test_debridge_dln_destination_elf_and_tie(self):
        path = (ROOT / "proof" / "receipts"
                / "debridge-dln-destination-2026-12-31.json")
        r = json.loads(path.read_text())
        self.assertEqual(r["tie"]["pinned"]["verdict"],
                         "pinned")
        self.assertEqual(
            r["tie"]["second_read"]["verdict"], "match")
        self.assertEqual(
            r["elf"]["sections"],
            ["?", ".rodata", ".text", ".shstrtab"])
        census = r["elf"]["census"]
        self.assertEqual(census["instructions_counted"],
                         77781)
        self.assertEqual(census["instruction_slots"],
                         82301)
        self.assertEqual(census["distinct_opcodes"], 60)
        run = r["elf"]["zeroed_input_run"]
        self.assertEqual(run["measured_steps"], 21)
        self.assertEqual(run["halt"], "exit")
        self.assertEqual(run["r0"], 0)



if __name__ == "__main__":
    unittest.main()
