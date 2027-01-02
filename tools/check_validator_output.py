#!/usr/bin/env python3
"""Assert a validator run output, per leg or as a shard union.

The per-leg assert blocks below are the ones that used to
live inline in .github/workflows/validator.yml, moved
unchanged into sections keyed by leg so a sharded CI run
asserts exactly the legs it ran -- no more, no less.
Legs without a section here (the multisig delegate-burn,
native, init-shapes, account-init, mint-init and query
pairs) never had workflow asserts; they are gated by
_run_ok inside proof/test_validator.py itself, whose
exit code the shard job already requires.

Some 2022 sections compare against the SPL section
variable (fresh accounts must differ), so SPL/2022 pairs
must run in the same shard; the workflow matrix keeps
them together and tests/test_validator_shards.py pins it.

Usage:
  check_validator_output.py --legs a,b,c receipt.json
  check_validator_output.py --union shard1.json ...

--legs asserts legs_run is exactly the requested set
(plus ATA dependencies, via parse_leg_filter) and runs
those legs' sections. --union asserts the shard outputs
partition the full LEG_NAMES registry with no leg
dropped or duplicated, then re-runs every section on
the merged output: full cumulative coverage still gates
ship, it just runs in parallel shards.
"""
import argparse
import json
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "proof"))

import test_validator  # noqa: E402

LEG_NAMES = test_validator.LEG_NAMES


def check_header(out):
    assert out["backend"] == "agave", out["backend"]
    assert out["sbpf_version"] == 3, out.get("sbpf_version")


def check_lifecycle(out):
    assert out["receipt"]["elf_hash_matches"]
    assert out["receipt"]["authority_is_deployer"]
    life = out["lifecycle"]
    assert all(s["err"] is None for s in life["steps"]), life
    assert life["receipt_stale_after_upgrade"], life
    assert life["receipt_stale_after_rotation"], life
    assert life["immutable_at_end"], life
    assert life["upgrade_after_immutable_rejected"], life
    assert life["elf_unchanged_after_rejected_upgrade"], life
    assert (
            life["receipt_verdict_sequence"] == ["fresh", "stale", "fresh", "stale",
            "fresh"]
        ), life
    assert life["final_receipt_authority"] is None, life
    assert life["refusals_all_rejected"], life
    assert life["unchanged_after_refusals"], life
    assert life["receipt_fresh_after_refusals"], life
    loader = life["loader_completion"]
    assert loader["extend"]["err"] is None, loader
    assert loader["extend_grew_space"], loader
    assert loader["close_programdata"]["err"] is None, loader
    assert loader["programdata_lamports_after_close"] == 0, loader
    assert loader["close_buffer"]["err"] is None, loader
    assert loader["buffer_lamports_after_close"] == 0, loader
    assert loader["close_buffer_wrong_authority"]["err"] is not None, loader
    evidence = life["tx_evidence"]
    for name in ("open", "settle", "upgrade",
                 "rotateAuthorityChecked", "extendProgram",
                 "closeProgramData"):
        ev = evidence[name]
        assert ev["available"] and ev["fee"] > 0, (name, ev)
        assert ev["compute_units"] > 0, (name, ev)
        assert ev["slot"] > 0 and ev["log_tail"], (name, ev)
    assert evidence["settle-over-cap"]["err"] is not None, evidence


def check_memo(out):
    memo = out["memo"]
    assert memo["fixture_matches_pin"], memo
    assert memo["sbpf_version"] == 0, memo
    assert memo["preload"] == "agave genesis --bpf-program", memo
    assert memo["all_agree"] and len(memo["cases"]) == 8, memo
    assert memo["tie_verdict"] == "match", memo
    assert memo["receipt_verdict"] == "fresh", memo
    assert memo["readback"]["bytecode_sha256"] == memo["pin_sha256"], memo
    assert memo["readback"]["upgrade_authority"] is None, memo
    for case in memo["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token(out):
    token = out["token"]
    assert token["fixture_matches_pin"], token
    assert token["sbpf_version"] == 0, token
    assert token["preload"] == "agave genesis --bpf-program", token
    assert token["all_agree"] and len(token["cases"]) == 25, token
    assert all(c["state_match"] for c in token["cases"]), token
    assert token["tie_verdict"] == "match", token
    assert token["receipt_verdict"] == "fresh", token
    assert token["readback"]["bytecode_sha256"] == token["pin_sha256"], token
    assert token["readback"]["upgrade_authority"] is None, token
    assert token["dst_closed"], token
    assert token["final_mint"]["supply"] == 1000000, token
    for case in token["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_associated_token(out):
    ata = out["associated_token"]
    assert ata["fixture_matches_pin"], ata
    assert ata["sbpf_version"] == 0, ata
    assert ata["preload"] == "agave genesis --bpf-program", ata
    assert ata["all_agree"] and len(ata["cases"]) == 3, ata
    assert ata["cases"][1]["err"] is not None, ata
    assert ata["tie_verdict"] == "match", ata
    assert ata["receipt_verdict"] == "fresh", ata
    assert ata["readback"]["bytecode_sha256"] == ata["pin_sha256"], ata
    assert ata["readback"]["upgrade_authority"] is None, ata
    assert ata["cpi_max_depth"] == 2, ata
    assert set(ata["cpi_inner_program_ids"]) == {
        "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",
        "11111111111111111111111111111111"}, ata
    assert len(ata["return_data"]) == 1, ata
    assert ata["return_data"][0]["program_id"] == \
        "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA", ata
    assert ata["account_owner"] == \
        "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA", ata
    assert ata["account_data_len"] == 165, ata
    assert ata["decoded"]["amount"] == 0, ata
    assert ata["decoded"]["state"] == 1, ata
    assert ata["unchanged_after_refusal_and_idempotent"], ata
    create_ev = ata["cases"][0]["evidence"]
    assert create_ev["available"], create_ev
    assert create_ev["compute_units"] > 0, create_ev
    assert create_ev["inner_max_stack_height"] == 2, create_ev


def check_token_2022(out):
    token_2022 = out["token_2022"]
    assert token_2022["fixture_matches_pin"], token_2022
    assert token_2022["elf_bytes"] == 1382016, token_2022
    assert token_2022["sbpf_version"] == 0, token_2022
    assert token_2022["preload"] == "agave genesis --bpf-program", token_2022
    assert token_2022["all_agree"] and len(token_2022["cases"]) == 25, token_2022
    assert all(c["state_match"] for c in token_2022["cases"]), token_2022
    assert token_2022["tie_verdict"] == "match", token_2022
    assert token_2022["receipt_verdict"] == "fresh", token_2022
    assert (
            token_2022["readback"]["bytecode_sha256"] == token_2022["pin_sha256"]
        ), token_2022
    assert token_2022["readback"]["upgrade_authority"] is None, token_2022
    assert token_2022["dst_closed"], token_2022
    assert token_2022["final_mint"]["supply"] == 1000000, token_2022
    for case in token_2022["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case
    extension = token_2022["extension"]
    assert extension["all_agree"] and len(extension["cases"]) == 7, extension
    assert all(c["state_match"] for c in extension["cases"]), extension
    assert (
            [c["actual_ok"] for c in extension["cases"]] == [True, True, False, False,
            True, False, True]
        ), extension
    assert extension["mint_closed"], extension
    assert (
            extension["destination_lamports_delta"] == extension[
            "mint_lamports_before_close"] > 0
        ), extension
    for case in extension["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_associated_token_2022(out):
    ata = out["associated_token"]
    ata_2022 = out["associated_token_2022"]
    assert ata_2022["fixture_matches_pin"], ata_2022
    assert ata_2022["preload"] == "agave genesis --bpf-program", ata_2022
    assert ata_2022["all_agree"] and len(ata_2022["cases"]) == 3, ata_2022
    assert ata_2022["cases"][1]["err"] is not None, ata_2022
    assert ata_2022["tie_verdict"] == "match", ata_2022
    assert ata_2022["receipt_verdict"] == "fresh", ata_2022
    assert ata_2022["cpi_max_depth"] == 2, ata_2022
    assert set(ata_2022["cpi_inner_program_ids"]) == {
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb",
        "11111111111111111111111111111111"}, ata_2022
    assert len(ata_2022["return_data"]) == 1, ata_2022
    assert ata_2022["return_data"][0]["program_id"] == \
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb", ata_2022
    assert ata_2022["account_owner"] == \
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb", ata_2022
    assert ata_2022["account_data_len"] == 170, ata_2022
    assert ata_2022["account_extension_tail_hex"] == "0207000000", ata_2022
    assert ata_2022["account_bytes_match"], ata_2022
    assert ata_2022["unchanged_after_refusal_and_idempotent"], ata_2022
    assert ata_2022["ata_address"] != ata["ata_address"], ata_2022


def check_associated_token_recover_nested(out):
    recover = out["associated_token_recover_nested"]
    assert recover["preload"] == "agave genesis --bpf-program", recover
    assert recover["all_agree"] and recover["pre_state_match"], recover
    assert recover["wallet_signed"] is True, recover
    assert (
            recover["token_program_id"] == "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
        ), recover
    assert (
            recover["account_data_len"] == 165 and recover["extension_tail_hex"] == ""
        ), recover
    assert (
            [c["label"] for c in recover["cases"]] == ["recover-wrong-wallet",
            "recover-wrong-destination", "recover-wrong-owner-mint",
            "recover-wrong-nested-mint", "recover-unsigned-wallet",
            "recover-wrong-token-program", "recover-nested"]
        ), recover
    assert (
            [c["actual_ok"] for c in recover["cases"]] == [False, False, False, False,
            False, False, True]
        ), recover
    assert all(c["unchanged"] for c in recover["cases"][:-1]), recover
    assert recover["nested_closed"], recover
    assert (
            recover["wallet_lamports_delta"] == recover["nested_lamports_before"] > 0
        ), recover
    assert recover["destination_bytes_match"], recover
    assert recover["destination_amount_before"] == 7, recover
    assert recover["nested_amount"] == 424242, recover
    assert recover["destination_amount_after"] == 424249, recover
    assert recover["destination_decoded"]["amount"] == 424249, recover
    assert recover["owner_ata_unchanged"], recover
    assert recover["cpi_max_depth"] == 2, recover
    assert (
            recover["cpi_inner_program_ids"] == [
            "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"]
        ), recover
    assert recover["inner_instruction_count"] == 2, recover
    for case in recover["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_associated_token_recover_nested_2022(out):
    recover = out["associated_token_recover_nested"]
    recover_2022 = out["associated_token_recover_nested_2022"]
    assert recover_2022["preload"] == "agave genesis --bpf-program", recover_2022
    assert recover_2022["all_agree"] and recover_2022["pre_state_match"], recover_2022
    assert recover_2022["wallet_signed"] is True, recover_2022
    assert (
            recover_2022["token_program_id"]
            == "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        ), recover_2022
    assert (
            recover_2022["account_data_len"] == 170 and recover_2022[
            "extension_tail_hex"] == "0207000000"
        ), recover_2022
    assert (
            [c["label"] for c in recover_2022["cases"]] == ["recover-wrong-wallet",
            "recover-wrong-destination", "recover-wrong-owner-mint",
            "recover-wrong-nested-mint", "recover-unsigned-wallet",
            "recover-wrong-token-program", "recover-nested"]
        ), recover_2022
    assert (
            [c["actual_ok"] for c in recover_2022["cases"]] == [False, False, False,
            False, False, False, True]
        ), recover_2022
    assert all(c["unchanged"] for c in recover_2022["cases"][:-1]), recover_2022
    assert recover_2022["nested_closed"], recover_2022
    assert (
            recover_2022["wallet_lamports_delta"] == recover_2022[
            "nested_lamports_before"] > 0
        ), recover_2022
    assert recover_2022["destination_bytes_match"], recover_2022
    assert recover_2022["destination_amount_before"] == 7, recover_2022
    assert recover_2022["nested_amount"] == 424242, recover_2022
    assert recover_2022["destination_amount_after"] == 424249, recover_2022
    assert recover_2022["destination_decoded"]["amount"] == 424249, recover_2022
    assert recover_2022["owner_ata_unchanged"], recover_2022
    assert recover_2022["nested_ata"] != recover["nested_ata"], recover_2022
    assert recover_2022["cpi_max_depth"] == 2, recover_2022
    assert (
            recover_2022["cpi_inner_program_ids"] == [
            "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"]
        ), recover_2022
    assert recover_2022["inner_instruction_count"] == 2, recover_2022
    for case in recover_2022["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case

def check_associated_token_recover_nested_2022_extension(out):
    recover = out[
        "associated_token_recover_nested_2022_extension"]
    assert recover["preload"] == "agave genesis --bpf-program", recover
    assert recover["all_agree"] and recover["pre_state_match"], recover
    assert recover["wallet_signed"] is True, recover
    assert (
            recover["token_program_id"]
            == "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        ), recover
    assert (
            recover["account_data_len"] == 182
            and recover["mint_len"] == 278
        ), recover
    assert (
            recover["fee_basis_points"] == 250
            and recover["fee_maximum"] == 4000
        ), recover
    assert recover["extension_authority"] != recover["wallet"], recover
    assert (
            [c["label"] for c in recover["cases"]] == ["recover-wrong-wallet",
            "recover-wrong-destination", "recover-wrong-owner-mint",
            "recover-wrong-nested-mint", "recover-unsigned-wallet",
            "recover-wrong-token-program", "recover-nested"]
        ), recover
    assert (
            [c["actual_ok"] for c in recover["cases"]] == [False, False, False,
            False, False, False, True]
        ), recover
    assert all(c["unchanged"] for c in recover["cases"][:-1]), recover
    assert recover["nested_closed"], recover
    assert (
            recover["wallet_lamports_delta"] == recover[
            "nested_lamports_before"] > 0
        ), recover
    assert recover["destination_bytes_match"], recover
    assert recover["destination_amount_before"] == 7, recover
    assert recover["nested_amount"] == 100003, recover
    assert recover["recovery_fee"] == 2501, recover
    assert recover["destination_amount_after"] == 97509, recover
    assert recover["destination_withheld_before"] == 0, recover
    assert recover["destination_withheld_after"] == 2501, recover
    assert recover["destination_decoded"]["amount"] == 97509, recover
    assert (
            recover["destination_tail_hex"] == recover[
            "expected_destination_tail_hex"]
        ), recover
    assert recover["owner_ata_unchanged"], recover
    assert recover["mints_unchanged"], recover
    assert (
            recover["mint_bytes_match"] == {"owner_mint": True,
            "nested_mint": True}
        ), recover
    assert recover["cpi_max_depth"] == 2, recover
    assert (
            recover["cpi_inner_program_ids"] == [
            "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"]
        ), recover
    assert recover["inner_instruction_count"] == 2, recover
    for case in recover["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_associated_token_recover_nested_2022_withheld(out):
    recover = out[
        "associated_token_recover_nested_2022_withheld"]
    assert recover["preload"] == "agave genesis --bpf-program", recover
    assert recover["all_agree"] and recover["pre_state_match"], recover
    assert recover["wallet_signed"] is True, recover
    assert (
            recover["token_program_id"]
            == "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        ), recover
    assert (
            recover["account_data_len"] == 182
            and recover["mint_len"] == 278
        ), recover
    assert (
            recover["fee_basis_points"] == 250
            and recover["fee_maximum"] == 4000
        ), recover
    assert (
            [s["name"] for s in recover["scenarios"]] == [
            "funded-nested-harvest",
            "zero-balance-nested-harvest",
            "funded-nested-withdraw"]
        ), recover
    assert len(recover["cases"]) == 26, recover
    assert (
            [(c["scenario"], c["label"])
             for c in recover["cases"]] == [
            ("funded-nested-harvest", "recover-wrong-wallet"),
            ("funded-nested-harvest", "recover-unsigned-wallet"),
            ("funded-nested-harvest",
             "recover-with-nested-withheld"),
            ("funded-nested-harvest",
             "withdraw-nested-wrong-authority"),
            ("funded-nested-harvest",
             "harvest-wrong-mint-source-skipped"),
            ("funded-nested-harvest", "harvest-nested-to-mint"),
            ("funded-nested-harvest",
             "recover-nested-after-harvest"),
            ("funded-nested-harvest",
             "recover-again-after-close"),
            ("funded-nested-harvest",
             "withdraw-mint-wrong-authority"),
            ("funded-nested-harvest",
             "withdraw-mint-to-destination"),
            ("funded-nested-harvest",
             "withdraw-destination-wrong-authority"),
            ("funded-nested-harvest",
             "withdraw-destination-to-funder"),
            ("funded-nested-harvest",
             "withdraw-destination-again-zero"),
            ("funded-nested-harvest",
             "harvest-destination-again-zero"),
            ("zero-balance-nested-harvest",
             "recover-zero-with-withheld"),
            ("zero-balance-nested-harvest",
             "harvest-nested-to-mint"),
            ("zero-balance-nested-harvest",
             "recover-zero-after-harvest"),
            ("zero-balance-nested-harvest",
             "recover-again-after-close"),
            ("zero-balance-nested-harvest",
             "withdraw-mint-wrong-authority"),
            ("zero-balance-nested-harvest",
             "withdraw-mint-to-destination"),
            ("funded-nested-withdraw",
             "recover-with-nested-withheld"),
            ("funded-nested-withdraw",
             "withdraw-nested-unsigned-authority"),
            ("funded-nested-withdraw",
             "withdraw-nested-wrong-authority"),
            ("funded-nested-withdraw",
             "withdraw-nested-to-destination"),
            ("funded-nested-withdraw",
             "recover-nested-after-withdraw"),
            ("funded-nested-withdraw",
             "recover-again-after-close")]
        ), recover
    assert (
            [c["actual_ok"] for c in recover["cases"]] == [
            False, False, False, False, True, True, True,
            False, False, True, False, True, True, True,
            False, True, True, False, False, True,
            False, False, False, True, True, False]
        ), recover
    # RecoverNested is refused while the nested account
    # holds a withheld fee: the close CPI's Custom 35,
    # after both CPIs ran, with every account unchanged.
    # Wrong withdraw authority is Custom 4; re-recovering
    # after the close is IllegalOwner with no CPI.
    assert (
            [c["error_kind"] for c in recover["cases"]] == [
            "InvalidSeeds", "MissingRequiredSignature",
            "Custom", "Custom", None, None, None,
            "IllegalOwner", "Custom", None, "Custom", None,
            None, None,
            "Custom", None, None, "IllegalOwner", "Custom",
            None,
            "Custom", "MissingRequiredSignature", "Custom",
            None, None, "IllegalOwner"]
        ), recover
    assert all(c["state_match"] for c in recover["cases"]), recover
    assert (
            [c["unchanged"] for c in recover["cases"]] == [
            True, True, True, True, True, False, False,
            True, True, False, True, False, True, True,
            True, False, False, True, True, False,
            True, True, True, False, False, True]
        ), recover
    assert (
            [c["inner_instruction_count"]
             for c in recover["cases"]
             if c["action"] == "recover"] == [
            2, 2, 0, 2, 2, 0, 2, 2, 0]
        ), recover
    funded, zero, withdraw = recover["scenarios"]
    assert (
            (funded["initial_model"]["nested_amount"],
             funded["initial_model"]["nested_withheld"],
             funded["initial_model"]["destination_amount"],
             funded["initial_model"]["destination_withheld"])
            == (97502, 2501, 39002, 1001)
        ), recover
    assert (
            (funded["final_model"]["destination_amount"],
             funded["final_model"]["destination_withheld"],
             funded["final_model"]["funder_amount"],
             funded["final_model"]["mint_withheld"])
            == (136567, 0, 863433, 0)
        ), recover
    assert (
            (zero["initial_model"]["nested_amount"],
             zero["initial_model"]["nested_withheld"],
             zero["final_model"]["destination_amount"])
            == (0, 1, 8)
        ), recover
    assert (
            (withdraw["final_model"]["destination_amount"],
             withdraw["final_model"]["destination_withheld"])
            == (97572, 2438)
        ), recover
    for summary in recover["scenarios"]:
        assert summary["nested_closed"], recover
        assert (
                summary["wallet_lamports_delta"]
                == summary["nested_lamports_before"] > 0
            ), recover
        assert summary["fee_authority"] != summary["wallet"], recover
    for case in recover["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def _check_recover_nested_destination(
        recover, token_program_id, account_data_len,
        extension_tail_hex, missing_kind):
    assert recover["preload"] == "agave genesis --bpf-program", recover
    assert recover["all_agree"] and recover["pre_state_match"], recover
    assert recover["wallet_signed"] is True, recover
    assert recover["token_program_id"] == token_program_id, recover
    assert (
            recover["account_data_len"] == account_data_len
            and recover["extension_tail_hex"] == extension_tail_hex
        ), recover
    assert recover["owner_amount"] == 111, recover
    assert recover["nested_amount"] == 424242, recover
    assert recover["destination_funded_lamports"] == 3000000, recover
    assert (
            [(c["scenario"], c["label"]) for c in recover["cases"]] == [
            ("funded-nested-no-destination", "recover-no-destination"),
            ("funded-nested-no-destination", "create-destination"),
            ("funded-nested-no-destination",
             "recover-into-zero-destination"),
            ("funded-nested-no-destination", "recover-again-after-close"),
            ("funded-nested-funded-destination-address",
             "recover-funded-destination-address"),
            ("funded-nested-funded-destination-address",
             "create-destination-over-funded-address"),
            ("funded-nested-funded-destination-address",
             "recover-into-created-destination"),
            ("funded-nested-zero-destination",
             "recover-into-pre-created-zero-destination"),
            ("zero-nested-no-destination", "recover-zero-no-destination"),
            ("zero-nested-no-destination", "create-destination"),
            ("zero-nested-no-destination",
             "recover-zero-into-zero-destination"),
            ("zero-nested-funded-destination",
             "recover-zero-into-funded-destination"),
            ("zero-nested-funded-destination", "recover-again-after-close")]
        ), recover
    assert (
            [c["actual_ok"] for c in recover["cases"]] == [
            False, True, True, False, False, True, True, True,
            False, True, True, True, False]
        ), recover
    # RecoverNested does not create the destination: the
    # missing-destination refusals carry the token
    # program's own error kind, zero nested balance
    # included, and re-recovering after the close is
    # IllegalOwner.
    assert (
            [c["error_kind"] for c in recover["cases"]] == [
            missing_kind, None, None, "IllegalOwner",
            missing_kind, None, None, None,
            missing_kind, None, None, None, "IllegalOwner"]
        ), recover
    assert all(c["state_match"] for c in recover["cases"]), recover
    assert (
            [c["unchanged"] for c in recover["cases"]] == [
            True, False, False, True, True, False, False, False,
            True, False, False, False, True]
        ), recover
    # One inner instruction on a missing-destination
    # refusal (the refused transfer CPI), two on every
    # successful recovery (transfer, then close, zero
    # amount included), none on a re-recovery.
    assert (
            [c["inner_instruction_count"] for c in recover["cases"]
             if c["action"] == "recover"] == [
            1, 2, 0, 1, 2, 2, 1, 2, 2, 0]
        ), recover
    scenarios = {s["name"]: s for s in recover["scenarios"]}
    assert (
            [s["name"] for s in recover["scenarios"]] == [
            "funded-nested-no-destination",
            "funded-nested-funded-destination-address",
            "funded-nested-zero-destination",
            "zero-nested-no-destination",
            "zero-nested-funded-destination"]
        ), recover
    for name, nested_amount, mode, before, after in (
            ("funded-nested-no-destination", 424242,
             "nonexistent", 0, 424242),
            ("funded-nested-funded-destination-address", 424242,
             "lamport_funded", 0, 424242),
            ("funded-nested-zero-destination", 424242,
             "pre_created", 0, 424242),
            ("zero-nested-no-destination", 0,
             "nonexistent", 0, 0),
            ("zero-nested-funded-destination", 0,
             "pre_created", 7, 7)):
        scenario = scenarios[name]
        assert scenario["nested_amount"] == nested_amount, scenario
        assert scenario["destination_mode"] == mode, scenario
        assert scenario["destination_amount_before"] == before, scenario
        assert scenario["destination_amount_after"] == after, scenario
        assert scenario["destination_decoded"]["amount"] == after, scenario
        assert scenario["destination_bytes_match"], scenario
        assert scenario["nested_closed"], scenario
        assert (
                scenario["wallet_lamports_delta"]
                == scenario["nested_lamports_before"] > 0
            ), scenario
        assert scenario["owner_ata_unchanged"], scenario
        assert scenario["mints_unchanged"], scenario
        assert scenario["pre_state_match"], scenario
        assert scenario["final_state_match"], scenario
    funded = scenarios["funded-nested-funded-destination-address"]
    assert funded["destination_lamports_before"] == 3000000, funded
    assert funded["destination_lamports_after"] == 3000000, funded
    for case in recover["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_associated_token_recover_nested_destination(out):
    _check_recover_nested_destination(
        out["associated_token_recover_nested_destination"],
        "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",
        165, "", "InvalidAccountData")


def check_associated_token_recover_nested_destination_2022(out):
    recover = out["associated_token_recover_nested_destination"]
    recover_2022 = out[
        "associated_token_recover_nested_destination_2022"]
    _check_recover_nested_destination(
        recover_2022,
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb",
        170, "0207000000", "IncorrectProgramId")
    assert (
            [s["nested_ata"] for s in recover_2022["scenarios"]]
            != [s["nested_ata"] for s in recover["scenarios"]]
        ), recover_2022


def check_token_multisig(out):
    multisig = out["token_multisig"]
    assert multisig["preload"] == "agave genesis --bpf-program", multisig
    assert multisig["all_agree"] and multisig["pre_state_match"], multisig
    assert (
            multisig["token_program_id"]
            == "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
        ), multisig
    assert (
            multisig["multisig_len"] == 355 and multisig["multisig_m"] == 2
            and multisig["multisig_n"] == 3
        ), multisig
    assert (
            multisig["over_multisig_m"] == 4 and multisig["over_multisig_n"] == 3
        ), multisig
    assert (
            multisig["over_multisig_decoded"]["m"] == 4 and multisig[
            "over_multisig_decoded"]["n"] == 3 and multisig["over_multisig_decoded"][
            "initialized"] is True
        ), multisig
    assert multisig["over_multisig_decoded"]["members"] == multisig["members"], multisig
    assert len(set(multisig["members"])) == 3, multisig
    assert (
            multisig["src_owner"] == multisig["multisig_account"] and multisig[
            "over_src_owner"] == multisig["over_multisig_account"]
        ), multisig
    assert (
            [c["label"] for c in multisig["cases"]] == [
            "initialize-multisig-threshold-zero",
            "initialize-multisig-threshold-above-members",
            "transfer-over-threshold-all-members",
            "transfer-over-threshold-duplicate-member", "initialize-multisig",
            "reinitialize-multisig", "transfer-one-member",
            "transfer-member-and-nonmember", "transfer-unsigned-second-member",
            "transfer-duplicate-member", "transfer-wrong-authority",
            "transfer-two-members", "transfer-other-two-members"]
        ), multisig
    assert (
            [c["actual_ok"] for c in multisig["cases"]] == [False, True, False, False,
            True, False, False, False, False, False, False, True, True]
        ), multisig
    assert (
            [c["error_kind"] for c in multisig["cases"]] == ["Custom", None,
            "MissingRequiredSignature", "MissingRequiredSignature", None, "Custom",
            "MissingRequiredSignature", "MissingRequiredSignature",
            "MissingRequiredSignature", "MissingRequiredSignature", "Custom", None, None
            ]
        ), multisig
    assert (
            [c["signers"] for c in multisig["cases"]] == [[], [], ["member_a",
            "member_b", "member_c"], ["member_a", "member_b", "member_c"], [], [], [
            "member_a"], ["member_a", "mallory"], ["member_a"], ["member_a"], [
            "member_a", "member_b"], ["member_a", "member_b"], ["member_b", "member_c"]]
        ), multisig
    assert all(c["state_match"] for c in multisig["cases"]), multisig
    assert (
            all(c["unchanged"] for c in multisig["cases"] if not c["actual_ok"])
        ), multisig
    assert (
            multisig["multisig_bytes_match"] and multisig["over_multisig_bytes_match"]
            and multisig["src_bytes_match"] and multisig["over_src_bytes_match"]
            and multisig["dst_bytes_match"]
        ), multisig
    assert (
            multisig["src_amount_before"] == 1000000 and multisig["over_src_amount"]
            == 555555 and multisig["dst_amount_before"] == 7
        ), multisig
    assert (
            multisig["src_amount_after"] == 641974 and multisig["dst_amount_after"]
            == 358033
        ), multisig
    assert (
            multisig["src_decoded"]["amount"] == 641974 and multisig["over_src_decoded"
            ]["amount"] == 555555 and multisig["dst_decoded"]["amount"] == 358033
        ), multisig
    for case in multisig["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_2022_multisig(out):
    multisig = out["token_multisig"]
    multisig_2022 = out["token_2022_multisig"]
    assert multisig_2022["preload"] == "agave genesis --bpf-program", multisig_2022
    assert (
            multisig_2022["all_agree"] and multisig_2022["pre_state_match"]
        ), multisig_2022
    assert (
            multisig_2022["token_program_id"]
            == "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        ), multisig_2022
    assert (
            multisig_2022["multisig_len"] == 355 and multisig_2022["multisig_m"] == 2
            and multisig_2022["multisig_n"] == 3
        ), multisig_2022
    assert (
            multisig_2022["over_multisig_m"] == 4 and multisig_2022["over_multisig_n"]
            == 3
        ), multisig_2022
    assert (
            multisig_2022["over_multisig_decoded"]["m"] == 4 and multisig_2022[
            "over_multisig_decoded"]["n"] == 3 and multisig_2022["over_multisig_decoded"
            ]["initialized"] is True
        ), multisig_2022
    assert (
            multisig_2022["over_multisig_decoded"]["members"] == multisig_2022["members"
            ]
        ), multisig_2022
    assert len(set(multisig_2022["members"])) == 3, multisig_2022
    assert (
            multisig_2022["src_owner"] == multisig_2022["multisig_account"]
            and multisig_2022["over_src_owner"] == multisig_2022["over_multisig_account"
            ]
        ), multisig_2022
    assert (
            multisig_2022["multisig_account"] != multisig["multisig_account"]
            and multisig_2022["over_multisig_account"] != multisig[
            "over_multisig_account"]
        ), multisig_2022
    assert (
            [c["label"] for c in multisig_2022["cases"]] == [
            "initialize-multisig-threshold-zero",
            "initialize-multisig-threshold-above-members",
            "transfer-over-threshold-all-members",
            "transfer-over-threshold-duplicate-member", "initialize-multisig",
            "reinitialize-multisig", "transfer-one-member",
            "transfer-member-and-nonmember", "transfer-unsigned-second-member",
            "transfer-duplicate-member", "transfer-wrong-authority",
            "transfer-two-members", "transfer-other-two-members"]
        ), multisig_2022
    assert (
            [c["actual_ok"] for c in multisig_2022["cases"]] == [False, True, False,
            False, True, False, False, False, False, False, False, True, True]
        ), multisig_2022
    assert (
            [c["error_kind"] for c in multisig_2022["cases"]] == ["Custom", None,
            "MissingRequiredSignature", "MissingRequiredSignature", None, "Custom",
            "MissingRequiredSignature", "MissingRequiredSignature",
            "MissingRequiredSignature", "MissingRequiredSignature", "Custom", None, None
            ]
        ), multisig_2022
    assert (
            [c["signers"] for c in multisig_2022["cases"]] == [[], [], ["member_a",
            "member_b", "member_c"], ["member_a", "member_b", "member_c"], [], [], [
            "member_a"], ["member_a", "mallory"], ["member_a"], ["member_a"], [
            "member_a", "member_b"], ["member_a", "member_b"], ["member_b", "member_c"]]
        ), multisig_2022
    assert all(c["state_match"] for c in multisig_2022["cases"]), multisig_2022
    assert (
            all(c["unchanged"] for c in multisig_2022["cases"] if not c["actual_ok"])
        ), multisig_2022
    assert (
            multisig_2022["multisig_bytes_match"] and multisig_2022[
            "over_multisig_bytes_match"] and multisig_2022["src_bytes_match"]
            and multisig_2022["over_src_bytes_match"] and multisig_2022[
            "dst_bytes_match"]
        ), multisig_2022
    assert (
            multisig_2022["src_amount_before"] == 1000000 and multisig_2022[
            "over_src_amount"] == 555555 and multisig_2022["dst_amount_before"] == 7
        ), multisig_2022
    assert (
            multisig_2022["src_amount_after"] == 641974 and multisig_2022[
            "dst_amount_after"] == 358033
        ), multisig_2022
    assert (
            multisig_2022["src_decoded"]["amount"] == 641974 and multisig_2022[
            "over_src_decoded"]["amount"] == 555555 and multisig_2022["dst_decoded"][
            "amount"] == 358033
        ), multisig_2022
    for case in multisig_2022["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_multisig_authority(out):
    multisig_authority = out["token_multisig_authority"]
    assert (
            multisig_authority["preload"] == "agave genesis --bpf-program"
        ), multisig_authority
    assert (
            multisig_authority["all_agree"] and multisig_authority["pre_state_match"]
        ), multisig_authority
    assert (
            multisig_authority["token_program_id"]
            == "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
        ), multisig_authority
    assert (
            multisig_authority["multisig_len"] == 355 and multisig_authority[
            "multisig_m"] == 2 and multisig_authority["multisig_n"] == 3
        ), multisig_authority
    assert len(set(multisig_authority["members"])) == 3, multisig_authority
    assert (
            multisig_authority["mint_authority_before"] == multisig_authority[
            "multisig_account"] and multisig_authority["freeze_authority"]
            == multisig_authority["multisig_account"]
        ), multisig_authority
    assert (
            multisig_authority["mint_authority_after"] == multisig_authority[
            "new_authority"] and multisig_authority["new_authority"]
            != multisig_authority["multisig_account"] and multisig_authority[
            "new_authority"] not in multisig_authority["members"]
        ), multisig_authority
    assert (
            multisig_authority["src_owner"] == multisig_authority["dst_owner"]
            and multisig_authority["src_owner"] != multisig_authority["multisig_account"
            ]
        ), multisig_authority
    assert (
            [c["label"] for c in multisig_authority["cases"]] == ["mint-one-member",
            "mint-member-and-nonmember", "mint-duplicate-member", "mint-two-members",
            "mint-other-two-members", "freeze-one-member", "freeze-two-members",
            "transfer-from-frozen", "thaw-one-member", "thaw-two-members",
            "set-mint-authority-one-member", "set-mint-authority-two-members",
            "mint-by-former-multisig", "mint-by-new-authority",
            "freeze-after-mint-rotation-two-members",
            "thaw-after-mint-rotation-two-members"]
        ), multisig_authority
    assert (
            [c["actual_ok"] for c in multisig_authority["cases"]] == [False, False,
            False, True, True, False, True, False, False, True, False, True, False,
            True, True, True]
        ), multisig_authority
    assert (
            [c["error_kind"] for c in multisig_authority["cases"]] == [
            "MissingRequiredSignature", "MissingRequiredSignature",
            "MissingRequiredSignature", None, None, "MissingRequiredSignature", None,
            "Custom", "MissingRequiredSignature", None, "MissingRequiredSignature",
            None, "Custom", None, None, None]
        ), multisig_authority
    assert (
            [c["signers"] for c in multisig_authority["cases"]] == [["member_a"], [
            "member_a", "mallory"], ["member_a"], ["member_a", "member_b"], ["member_b",
            "member_c"], ["member_a"], ["member_a", "member_c"], ["holder"], ["member_b"
            ], ["member_a", "member_b"], ["member_c"], ["member_a", "member_c"], [
            "member_a", "member_b"], ["new_authority"], ["member_b", "member_c"], [
            "member_a", "member_c"]]
        ), multisig_authority
    assert (
            all(c["state_match"] for c in multisig_authority["cases"])
        ), multisig_authority
    assert (
            all(c["unchanged"] for c in multisig_authority["cases"] if not c["actual_ok"
            ])
        ), multisig_authority
    assert (
            multisig_authority["multisig_bytes_match"] and multisig_authority[
            "mint_bytes_match"] and multisig_authority["src_bytes_match"]
            and multisig_authority["dst_bytes_match"]
        ), multisig_authority
    assert (
            multisig_authority["first_mint"] == 500000 and multisig_authority[
            "second_mint"] == 250000 and multisig_authority["rotated_mint"] == 60000
        ), multisig_authority
    assert (
            multisig_authority["supply_after"] == 810000 and multisig_authority[
            "src_amount_after"] == 810000 and multisig_authority["dst_amount_after"]
            == 0 and multisig_authority["src_state_after"] == 1
        ), multisig_authority
    assert (
            multisig_authority["mint_decoded"]["supply"] == 810000
            and multisig_authority["mint_decoded"]["mint_authority"]
            == multisig_authority["new_authority"] and multisig_authority["mint_decoded"
            ]["freeze_authority"] == multisig_authority["multisig_account"]
        ), multisig_authority
    assert (
            multisig_authority["src_decoded"]["amount"] == 810000
            and multisig_authority["src_decoded"]["state"] == 1 and multisig_authority[
            "dst_decoded"]["amount"] == 0
        ), multisig_authority
    for case in multisig_authority["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_2022_multisig_authority(out):
    multisig_authority = out["token_multisig_authority"]
    multisig_authority_2022 = out["token_2022_multisig_authority"]
    assert (
            multisig_authority_2022["preload"] == "agave genesis --bpf-program"
        ), multisig_authority_2022
    assert (
            multisig_authority_2022["all_agree"] and multisig_authority_2022[
            "pre_state_match"]
        ), multisig_authority_2022
    assert (
            multisig_authority_2022["token_program_id"]
            == "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        ), multisig_authority_2022
    assert (
            multisig_authority_2022["multisig_len"] == 355 and multisig_authority_2022[
            "multisig_m"] == 2 and multisig_authority_2022["multisig_n"] == 3
        ), multisig_authority_2022
    assert len(set(multisig_authority_2022["members"])) == 3, multisig_authority_2022
    assert (
            multisig_authority_2022["mint_authority_before"] == multisig_authority_2022[
            "multisig_account"] and multisig_authority_2022["freeze_authority"]
            == multisig_authority_2022["multisig_account"]
        ), multisig_authority_2022
    assert (
            multisig_authority_2022["mint_authority_after"] == multisig_authority_2022[
            "new_authority"] and multisig_authority_2022["new_authority"]
            != multisig_authority_2022["multisig_account"] and multisig_authority_2022[
            "new_authority"] not in multisig_authority_2022["members"]
        ), multisig_authority_2022
    assert (
            multisig_authority_2022["src_owner"] == multisig_authority_2022["dst_owner"]
            and multisig_authority_2022["src_owner"] != multisig_authority_2022[
            "multisig_account"]
        ), multisig_authority_2022
    assert (
            [c["label"] for c in multisig_authority_2022["cases"]] == [
            "mint-one-member", "mint-member-and-nonmember", "mint-duplicate-member",
            "mint-two-members", "mint-other-two-members", "freeze-one-member",
            "freeze-two-members", "transfer-from-frozen", "thaw-one-member",
            "thaw-two-members", "set-mint-authority-one-member",
            "set-mint-authority-two-members", "mint-by-former-multisig",
            "mint-by-new-authority", "freeze-after-mint-rotation-two-members",
            "thaw-after-mint-rotation-two-members"]
        ), multisig_authority_2022
    assert (
            [c["actual_ok"] for c in multisig_authority_2022["cases"]] == [False, False,
            False, True, True, False, True, False, False, True, False, True, False,
            True, True, True]
        ), multisig_authority_2022
    assert (
            [c["error_kind"] for c in multisig_authority_2022["cases"]] == [
            "MissingRequiredSignature", "MissingRequiredSignature",
            "MissingRequiredSignature", None, None, "MissingRequiredSignature", None,
            "Custom", "MissingRequiredSignature", None, "MissingRequiredSignature",
            None, "Custom", None, None, None]
        ), multisig_authority_2022
    assert (
            [c["signers"] for c in multisig_authority_2022["cases"]] == [["member_a"], [
            "member_a", "mallory"], ["member_a"], ["member_a", "member_b"], ["member_b",
            "member_c"], ["member_a"], ["member_a", "member_c"], ["holder"], ["member_b"
            ], ["member_a", "member_b"], ["member_c"], ["member_a", "member_c"], [
            "member_a", "member_b"], ["new_authority"], ["member_b", "member_c"], [
            "member_a", "member_c"]]
        ), multisig_authority_2022
    assert (
            all(c["state_match"] for c in multisig_authority_2022["cases"])
        ), multisig_authority_2022
    assert (
            all(c["unchanged"] for c in multisig_authority_2022["cases"] if not c[
            "actual_ok"])
        ), multisig_authority_2022
    assert (
            multisig_authority_2022["multisig_bytes_match"] and multisig_authority_2022[
            "mint_bytes_match"] and multisig_authority_2022["src_bytes_match"]
            and multisig_authority_2022["dst_bytes_match"]
        ), multisig_authority_2022
    assert (
            multisig_authority_2022["first_mint"] == 500000 and multisig_authority_2022[
            "second_mint"] == 250000 and multisig_authority_2022["rotated_mint"]
            == 60000
        ), multisig_authority_2022
    assert (
            multisig_authority_2022["supply_after"] == 810000
            and multisig_authority_2022["src_amount_after"] == 810000
            and multisig_authority_2022["dst_amount_after"] == 0
            and multisig_authority_2022["src_state_after"] == 1
        ), multisig_authority_2022
    assert (
            multisig_authority_2022["mint_decoded"]["supply"] == 810000
            and multisig_authority_2022["mint_decoded"]["mint_authority"]
            == multisig_authority_2022["new_authority"] and multisig_authority_2022[
            "mint_decoded"]["freeze_authority"] == multisig_authority_2022[
            "multisig_account"]
        ), multisig_authority_2022
    assert (
            multisig_authority_2022["src_decoded"]["amount"] == 810000
            and multisig_authority_2022["src_decoded"]["state"] == 1
            and multisig_authority_2022["dst_decoded"]["amount"] == 0
        ), multisig_authority_2022
    assert (
            multisig_authority_2022["multisig_account"] != multisig_authority[
            "multisig_account"] and multisig_authority_2022["mint"]
            != multisig_authority["mint"]
        ), multisig_authority_2022
    for case in multisig_authority_2022["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_multisig_delegate_close(out):
    multisig_delegate_close = out["token_multisig_delegate_close"]
    assert (
            multisig_delegate_close["preload"] == "agave genesis --bpf-program"
        ), multisig_delegate_close
    assert (
            multisig_delegate_close["all_agree"] and multisig_delegate_close[
            "pre_state_match"]
        ), multisig_delegate_close
    assert (
            multisig_delegate_close["token_program_id"]
            == "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
        ), multisig_delegate_close
    assert (
            multisig_delegate_close["multisig_len"] == 355 and multisig_delegate_close[
            "multisig_m"] == 2 and multisig_delegate_close["multisig_n"] == 3
        ), multisig_delegate_close
    assert len(set(multisig_delegate_close["members"])) == 3, multisig_delegate_close
    assert (
            multisig_delegate_close["delegate_account"] == multisig_delegate_close[
            "multisig_account"] and multisig_delegate_close["close_authority_set_to"]
            == multisig_delegate_close["multisig_account"]
        ), multisig_delegate_close
    assert (
            multisig_delegate_close["close_authority_after"] == multisig_delegate_close[
            "new_authority"] and multisig_delegate_close["new_authority"]
            != multisig_delegate_close["multisig_account"] and multisig_delegate_close[
            "new_authority"] not in multisig_delegate_close["members"]
        ), multisig_delegate_close
    assert (
            multisig_delegate_close["src_owner"] == multisig_delegate_close["dst_owner"]
            and multisig_delegate_close["src_owner"] != multisig_delegate_close[
            "multisig_account"]
        ), multisig_delegate_close
    assert (
            [c["label"] for c in multisig_delegate_close["cases"]] == [
            "approve-multisig-delegate", "delegate-transfer-one-member",
            "delegate-transfer-member-and-nonmember",
            "delegate-transfer-duplicate-member", "delegate-transfer-two-members",
            "delegate-transfer-over-delegated-amount",
            "delegate-transfer-other-two-members", "revoke-delegate-by-holder",
            "delegate-transfer-after-revoke", "transfer-all-back-by-holder",
            "set-close-authority-by-holder", "close-by-holder", "close-one-member",
            "close-member-and-nonmember", "close-duplicate-member",
            "set-close-authority-one-member", "set-close-authority-two-members",
            "close-by-former-multisig", "close-by-new-authority"]
        ), multisig_delegate_close
    assert (
            [c["actual_ok"] for c in multisig_delegate_close["cases"]] == [True, False,
            False, False, True, False, True, True, False, True, True, False, False,
            False, False, False, True, False, True]
        ), multisig_delegate_close
    assert (
            [c["error_kind"] for c in multisig_delegate_close["cases"]] == [None,
            "MissingRequiredSignature", "MissingRequiredSignature",
            "MissingRequiredSignature", None, "Custom", None, None, "Custom", None,
            None, "Custom", "MissingRequiredSignature", "MissingRequiredSignature",
            "MissingRequiredSignature", "MissingRequiredSignature", None, "Custom", None
            ]
        ), multisig_delegate_close
    assert (
            [c["signers"] for c in multisig_delegate_close["cases"]] == [["holder"], [
            "member_a"], ["member_a", "mallory"], ["member_a"], ["member_a", "member_b"
            ], ["member_b", "member_c"], ["member_b", "member_c"], ["holder"], [
            "member_a", "member_b"], ["holder"], ["holder"], ["holder"], ["member_a"], [
            "member_a", "mallory"], ["member_a"], ["member_c"], ["member_a", "member_c"
            ], ["member_a", "member_b"], ["new_authority"]]
        ), multisig_delegate_close
    assert (
            all(c["state_match"] and c["lamports_match"
            ] for c in multisig_delegate_close["cases"])
        ), multisig_delegate_close
    assert (
            all(c["unchanged"] for c in multisig_delegate_close["cases"] if not c[
            "actual_ok"])
        ), multisig_delegate_close
    assert (
            multisig_delegate_close["multisig_bytes_match"] and multisig_delegate_close[
            "mint_bytes_match"] and multisig_delegate_close["src_bytes_match"]
            and multisig_delegate_close["dst_bytes_match"]
        ), multisig_delegate_close
    assert (
            multisig_delegate_close["approved_amount"] == 400000
            and multisig_delegate_close["first_amount"] == 123457
            and multisig_delegate_close["second_amount"] == 234569
        ), multisig_delegate_close
    assert (
            multisig_delegate_close["src_amount_before"] == 1000000
            and multisig_delegate_close["dst_amount_before"] == 7
        ), multisig_delegate_close
    assert (
            multisig_delegate_close["supply_after"] == 1000007
            and multisig_delegate_close["src_amount_after"] == 0
            and multisig_delegate_close["dst_amount_after"] == 1000007
        ), multisig_delegate_close
    assert (
            multisig_delegate_close["src_closed"] is True and multisig_delegate_close[
            "src_decoded"] is None
        ), multisig_delegate_close
    assert (
            multisig_delegate_close["mint_decoded"]["supply"] == 1000007
            and multisig_delegate_close["dst_decoded"]["amount"] == 1000007
        ), multisig_delegate_close
    assert (
            multisig_delegate_close["rent_destination_lamports_before"] == 0
            and multisig_delegate_close["rent_destination_lamports_delta"]
            == multisig_delegate_close["src_lamports_before_close"] > 0
        ), multisig_delegate_close
    for case in multisig_delegate_close["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_2022_multisig_delegate_close(out):
    multisig_delegate_close = out["token_multisig_delegate_close"]
    multisig_delegate_close_2022 = out["token_2022_multisig_delegate_close"]
    assert (
            multisig_delegate_close_2022["preload"] == "agave genesis --bpf-program"
        ), multisig_delegate_close_2022
    assert (
            multisig_delegate_close_2022["all_agree"] and multisig_delegate_close_2022[
            "pre_state_match"]
        ), multisig_delegate_close_2022
    assert (
            multisig_delegate_close_2022["token_program_id"]
            == "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        ), multisig_delegate_close_2022
    assert (
            multisig_delegate_close_2022["multisig_len"] == 355
            and multisig_delegate_close_2022["multisig_m"] == 2
            and multisig_delegate_close_2022["multisig_n"] == 3
        ), multisig_delegate_close_2022
    assert (
            len(set(multisig_delegate_close_2022["members"])) == 3
        ), multisig_delegate_close_2022
    assert (
            multisig_delegate_close_2022["delegate_account"]
            == multisig_delegate_close_2022["multisig_account"]
            and multisig_delegate_close_2022["close_authority_set_to"]
            == multisig_delegate_close_2022["multisig_account"]
        ), multisig_delegate_close_2022
    assert (
            multisig_delegate_close_2022["close_authority_after"]
            == multisig_delegate_close_2022["new_authority"]
            and multisig_delegate_close_2022["new_authority"]
            != multisig_delegate_close_2022["multisig_account"]
            and multisig_delegate_close_2022["new_authority"] not
            in multisig_delegate_close_2022["members"]
        ), multisig_delegate_close_2022
    assert (
            multisig_delegate_close_2022["src_owner"] == multisig_delegate_close_2022[
            "dst_owner"] and multisig_delegate_close_2022["src_owner"]
            != multisig_delegate_close_2022["multisig_account"]
        ), multisig_delegate_close_2022
    assert (
            [c["label"] for c in multisig_delegate_close_2022["cases"]] == [
            "approve-multisig-delegate", "delegate-transfer-one-member",
            "delegate-transfer-member-and-nonmember",
            "delegate-transfer-duplicate-member", "delegate-transfer-two-members",
            "delegate-transfer-over-delegated-amount",
            "delegate-transfer-other-two-members", "revoke-delegate-by-holder",
            "delegate-transfer-after-revoke", "transfer-all-back-by-holder",
            "set-close-authority-by-holder", "close-by-holder", "close-one-member",
            "close-member-and-nonmember", "close-duplicate-member",
            "set-close-authority-one-member", "set-close-authority-two-members",
            "close-by-former-multisig", "close-by-new-authority"]
        ), multisig_delegate_close_2022
    assert (
            [c["actual_ok"] for c in multisig_delegate_close_2022["cases"]] == [True,
            False, False, False, True, False, True, True, False, True, True, False,
            False, False, False, False, True, False, True]
        ), multisig_delegate_close_2022
    assert (
            [c["error_kind"] for c in multisig_delegate_close_2022["cases"]] == [None,
            "MissingRequiredSignature", "MissingRequiredSignature",
            "MissingRequiredSignature", None, "Custom", None, None, "Custom", None,
            None, "Custom", "MissingRequiredSignature", "MissingRequiredSignature",
            "MissingRequiredSignature", "MissingRequiredSignature", None, "Custom", None
            ]
        ), multisig_delegate_close_2022
    assert (
            [c["signers"] for c in multisig_delegate_close_2022["cases"]] == [["holder"
            ], ["member_a"], ["member_a", "mallory"], ["member_a"], ["member_a",
            "member_b"], ["member_b", "member_c"], ["member_b", "member_c"], ["holder"],
            ["member_a", "member_b"], ["holder"], ["holder"], ["holder"], ["member_a"],
            ["member_a", "mallory"], ["member_a"], ["member_c"], ["member_a", "member_c"
            ], ["member_a", "member_b"], ["new_authority"]]
        ), multisig_delegate_close_2022
    assert (
            all(c["state_match"] and c["lamports_match"
            ] for c in multisig_delegate_close_2022["cases"])
        ), multisig_delegate_close_2022
    assert (
            all(c["unchanged"] for c in multisig_delegate_close_2022["cases"] if not c[
            "actual_ok"])
        ), multisig_delegate_close_2022
    assert (
            multisig_delegate_close_2022["multisig_bytes_match"]
            and multisig_delegate_close_2022["mint_bytes_match"]
            and multisig_delegate_close_2022["src_bytes_match"]
            and multisig_delegate_close_2022["dst_bytes_match"]
        ), multisig_delegate_close_2022
    assert (
            multisig_delegate_close_2022["approved_amount"] == 400000
            and multisig_delegate_close_2022["first_amount"] == 123457
            and multisig_delegate_close_2022["second_amount"] == 234569
        ), multisig_delegate_close_2022
    assert (
            multisig_delegate_close_2022["src_amount_before"] == 1000000
            and multisig_delegate_close_2022["dst_amount_before"] == 7
        ), multisig_delegate_close_2022
    assert (
            multisig_delegate_close_2022["supply_after"] == 1000007
            and multisig_delegate_close_2022["src_amount_after"] == 0
            and multisig_delegate_close_2022["dst_amount_after"] == 1000007
        ), multisig_delegate_close_2022
    assert (
            multisig_delegate_close_2022["src_closed"] is True
            and multisig_delegate_close_2022["src_decoded"] is None
        ), multisig_delegate_close_2022
    assert (
            multisig_delegate_close_2022["mint_decoded"]["supply"] == 1000007
            and multisig_delegate_close_2022["dst_decoded"]["amount"] == 1000007
        ), multisig_delegate_close_2022
    assert (
            multisig_delegate_close_2022["rent_destination_lamports_before"] == 0
            and multisig_delegate_close_2022["rent_destination_lamports_delta"]
            == multisig_delegate_close_2022["src_lamports_before_close"] > 0
        ), multisig_delegate_close_2022
    assert (
            multisig_delegate_close_2022["multisig_account"] != multisig_delegate_close[
            "multisig_account"] and multisig_delegate_close_2022["mint"]
            != multisig_delegate_close["mint"]
        ), multisig_delegate_close_2022
    for case in multisig_delegate_close_2022["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_multisig_owner_delegate(out):
    multisig_owner_delegate = out["token_multisig_owner_delegate"]
    assert (
            multisig_owner_delegate["preload"] == "agave genesis --bpf-program"
        ), multisig_owner_delegate
    assert (
            multisig_owner_delegate["all_agree"] and multisig_owner_delegate[
            "pre_state_match"]
        ), multisig_owner_delegate
    assert (
            multisig_owner_delegate["token_program_id"]
            == "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
        ), multisig_owner_delegate
    assert (
            multisig_owner_delegate["multisig_len"] == 355 and multisig_owner_delegate[
            "multisig_m"] == 2 and multisig_owner_delegate["multisig_n"] == 3
        ), multisig_owner_delegate
    assert len(set(multisig_owner_delegate["members"])) == 3, multisig_owner_delegate
    assert (
            multisig_owner_delegate["src_owner"] == multisig_owner_delegate[
            "multisig_account"] and multisig_owner_delegate["dst_owner"]
            != multisig_owner_delegate["multisig_account"]
        ), multisig_owner_delegate
    assert (
            multisig_owner_delegate["delegate_account"] != multisig_owner_delegate[
            "multisig_account"] and multisig_owner_delegate["delegate_account"] not
            in multisig_owner_delegate["members"]
        ), multisig_owner_delegate
    assert (
            [c["label"] for c in multisig_owner_delegate["cases"]] == [
            "approve-one-member", "approve-member-and-nonmember",
            "approve-duplicate-member", "approve-two-members",
            "delegate-transfer-over-delegated-amount", "delegate-transfer",
            "approve-overwrite-two-members",
            "delegate-transfer-over-overwritten-amount", "revoke-one-member",
            "revoke-member-and-nonmember", "revoke-duplicate-member",
            "revoke-two-members", "delegate-transfer-after-revoke",
            "approve-again-two-members", "delegate-transfer-full-delegated-amount",
            "owner-transfer-one-member", "owner-transfer-two-members"]
        ), multisig_owner_delegate
    assert (
            [c["actual_ok"] for c in multisig_owner_delegate["cases"]] == [False, False,
            False, True, False, True, True, False, False, False, False, True, False,
            True, True, False, True]
        ), multisig_owner_delegate
    assert (
            [c["error_kind"] for c in multisig_owner_delegate["cases"]] == [
            "MissingRequiredSignature", "MissingRequiredSignature",
            "MissingRequiredSignature", None, "Custom", None, None, "Custom",
            "MissingRequiredSignature", "MissingRequiredSignature",
            "MissingRequiredSignature", None, "Custom", None, None,
            "MissingRequiredSignature", None]
        ), multisig_owner_delegate
    assert (
            [c["signers"] for c in multisig_owner_delegate["cases"]] == [["member_a"], [
            "member_a", "mallory"], ["member_a"], ["member_a", "member_b"], ["delegate"
            ], ["delegate"], ["member_b", "member_c"], ["delegate"], ["member_a"], [
            "member_a", "mallory"], ["member_b"], ["member_b", "member_c"], ["delegate"
            ], ["member_a", "member_c"], ["delegate"], ["member_a"], ["member_a",
            "member_b"]]
        ), multisig_owner_delegate
    assert (
            all(c["state_match"] and c["lamports_match"
            ] for c in multisig_owner_delegate["cases"])
        ), multisig_owner_delegate
    assert (
            all(c["unchanged"] for c in multisig_owner_delegate["cases"] if not c[
            "actual_ok"])
        ), multisig_owner_delegate
    assert (
            multisig_owner_delegate["multisig_bytes_match"] and multisig_owner_delegate[
            "mint_bytes_match"] and multisig_owner_delegate["src_bytes_match"]
            and multisig_owner_delegate["dst_bytes_match"]
        ), multisig_owner_delegate
    assert (
            multisig_owner_delegate["approved_amount"] == 400000
            and multisig_owner_delegate["first_amount"] == 123457
            and multisig_owner_delegate["overwrite_amount"] == 200000
            and multisig_owner_delegate["reapproved_amount"] == 150001
        ), multisig_owner_delegate
    assert (
            multisig_owner_delegate["src_amount_before"] == 1000000
            and multisig_owner_delegate["dst_amount_before"] == 7
        ), multisig_owner_delegate
    assert (
            multisig_owner_delegate["supply_after"] == 1000007
            and multisig_owner_delegate["src_amount_after"] == 0
            and multisig_owner_delegate["dst_amount_after"] == 1000007
        ), multisig_owner_delegate
    assert (
            multisig_owner_delegate["mint_decoded"]["supply"] == 1000007
            and multisig_owner_delegate["dst_decoded"]["amount"] == 1000007
        ), multisig_owner_delegate
    assert (
            multisig_owner_delegate["src_decoded"]["amount"] == 0
            and multisig_owner_delegate["src_decoded"]["delegate"] is None
            and multisig_owner_delegate["src_decoded"]["delegated_amount"] == 0
            and multisig_owner_delegate["src_decoded"]["owner"]
            == multisig_owner_delegate["multisig_account"]
        ), multisig_owner_delegate
    for case in multisig_owner_delegate["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_2022_multisig_owner_delegate(out):
    multisig_owner_delegate = out["token_multisig_owner_delegate"]
    multisig_owner_delegate_2022 = out["token_2022_multisig_owner_delegate"]
    assert (
            multisig_owner_delegate_2022["preload"] == "agave genesis --bpf-program"
        ), multisig_owner_delegate_2022
    assert (
            multisig_owner_delegate_2022["all_agree"] and multisig_owner_delegate_2022[
            "pre_state_match"]
        ), multisig_owner_delegate_2022
    assert (
            multisig_owner_delegate_2022["token_program_id"]
            == "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        ), multisig_owner_delegate_2022
    assert (
            multisig_owner_delegate_2022["multisig_len"] == 355
            and multisig_owner_delegate_2022["multisig_m"] == 2
            and multisig_owner_delegate_2022["multisig_n"] == 3
        ), multisig_owner_delegate_2022
    assert (
            len(set(multisig_owner_delegate_2022["members"])) == 3
        ), multisig_owner_delegate_2022
    assert (
            multisig_owner_delegate_2022["src_owner"] == multisig_owner_delegate_2022[
            "multisig_account"] and multisig_owner_delegate_2022["dst_owner"]
            != multisig_owner_delegate_2022["multisig_account"]
        ), multisig_owner_delegate_2022
    assert (
            multisig_owner_delegate_2022["delegate_account"]
            != multisig_owner_delegate_2022["multisig_account"]
            and multisig_owner_delegate_2022["delegate_account"] not
            in multisig_owner_delegate_2022["members"]
        ), multisig_owner_delegate_2022
    assert (
            [c["label"] for c in multisig_owner_delegate_2022["cases"]] == [
            "approve-one-member", "approve-member-and-nonmember",
            "approve-duplicate-member", "approve-two-members",
            "delegate-transfer-over-delegated-amount", "delegate-transfer",
            "approve-overwrite-two-members",
            "delegate-transfer-over-overwritten-amount", "revoke-one-member",
            "revoke-member-and-nonmember", "revoke-duplicate-member",
            "revoke-two-members", "delegate-transfer-after-revoke",
            "approve-again-two-members", "delegate-transfer-full-delegated-amount",
            "owner-transfer-one-member", "owner-transfer-two-members"]
        ), multisig_owner_delegate_2022
    assert (
            [c["actual_ok"] for c in multisig_owner_delegate_2022["cases"]] == [False,
            False, False, True, False, True, True, False, False, False, False, True,
            False, True, True, False, True]
        ), multisig_owner_delegate_2022
    assert (
            [c["error_kind"] for c in multisig_owner_delegate_2022["cases"]] == [
            "MissingRequiredSignature", "MissingRequiredSignature",
            "MissingRequiredSignature", None, "Custom", None, None, "Custom",
            "MissingRequiredSignature", "MissingRequiredSignature",
            "MissingRequiredSignature", None, "Custom", None, None,
            "MissingRequiredSignature", None]
        ), multisig_owner_delegate_2022
    assert (
            [c["signers"] for c in multisig_owner_delegate_2022["cases"]] == [[
            "member_a"], ["member_a", "mallory"], ["member_a"], ["member_a", "member_b"
            ], ["delegate"], ["delegate"], ["member_b", "member_c"], ["delegate"], [
            "member_a"], ["member_a", "mallory"], ["member_b"], ["member_b", "member_c"
            ], ["delegate"], ["member_a", "member_c"], ["delegate"], ["member_a"], [
            "member_a", "member_b"]]
        ), multisig_owner_delegate_2022
    assert (
            all(c["state_match"] and c["lamports_match"
            ] for c in multisig_owner_delegate_2022["cases"])
        ), multisig_owner_delegate_2022
    assert (
            all(c["unchanged"] for c in multisig_owner_delegate_2022["cases"] if not c[
            "actual_ok"])
        ), multisig_owner_delegate_2022
    assert (
            multisig_owner_delegate_2022["multisig_bytes_match"]
            and multisig_owner_delegate_2022["mint_bytes_match"]
            and multisig_owner_delegate_2022["src_bytes_match"]
            and multisig_owner_delegate_2022["dst_bytes_match"]
        ), multisig_owner_delegate_2022
    assert (
            multisig_owner_delegate_2022["approved_amount"] == 400000
            and multisig_owner_delegate_2022["first_amount"] == 123457
            and multisig_owner_delegate_2022["overwrite_amount"] == 200000
            and multisig_owner_delegate_2022["reapproved_amount"] == 150001
        ), multisig_owner_delegate_2022
    assert (
            multisig_owner_delegate_2022["src_amount_before"] == 1000000
            and multisig_owner_delegate_2022["dst_amount_before"] == 7
        ), multisig_owner_delegate_2022
    assert (
            multisig_owner_delegate_2022["supply_after"] == 1000007
            and multisig_owner_delegate_2022["src_amount_after"] == 0
            and multisig_owner_delegate_2022["dst_amount_after"] == 1000007
        ), multisig_owner_delegate_2022
    assert (
            multisig_owner_delegate_2022["mint_decoded"]["supply"] == 1000007
            and multisig_owner_delegate_2022["dst_decoded"]["amount"] == 1000007
        ), multisig_owner_delegate_2022
    assert (
            multisig_owner_delegate_2022["src_decoded"]["amount"] == 0
            and multisig_owner_delegate_2022["src_decoded"]["delegate"] is None
            and multisig_owner_delegate_2022["src_decoded"]["delegated_amount"] == 0
            and multisig_owner_delegate_2022["src_decoded"]["owner"]
            == multisig_owner_delegate_2022["multisig_account"]
        ), multisig_owner_delegate_2022
    assert (
            multisig_owner_delegate_2022["multisig_account"] != multisig_owner_delegate[
            "multisig_account"] and multisig_owner_delegate_2022["mint"]
            != multisig_owner_delegate["mint"]
        ), multisig_owner_delegate_2022
    for case in multisig_owner_delegate_2022["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_multisig_set_authority(out):
    multisig_set_authority = out["token_multisig_set_authority"]
    assert (
            multisig_set_authority["preload"] == "agave genesis --bpf-program"
        ), multisig_set_authority
    assert (
            multisig_set_authority["all_agree"] and multisig_set_authority[
            "pre_state_match"]
        ), multisig_set_authority
    assert (
            multisig_set_authority["token_program_id"]
            == "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
        ), multisig_set_authority
    assert (
            multisig_set_authority["multisig_len"] == 355 and multisig_set_authority[
            "multisig_m"] == 2 and multisig_set_authority["multisig_n"] == 3
        ), multisig_set_authority
    assert len(set(multisig_set_authority["members"])) == 3, multisig_set_authority
    assert (
            multisig_set_authority["src_owner_before"] == multisig_set_authority[
            "multisig_account"] and multisig_set_authority["src_owner_after"]
            == multisig_set_authority["holder_account"] and multisig_set_authority[
            "src_owner_after"] != multisig_set_authority["multisig_account"]
        ), multisig_set_authority
    assert (
            multisig_set_authority["freeze_authority_account"]
            != multisig_set_authority["multisig_account"] and multisig_set_authority[
            "freeze_authority_account"] not in multisig_set_authority["members"]
            and multisig_set_authority["close_authority_account"]
            != multisig_set_authority["multisig_account"] and multisig_set_authority[
            "close_authority_account"] not in multisig_set_authority["members"]
        ), multisig_set_authority
    assert (
            [c["label"] for c in multisig_set_authority["cases"]] == [
            "set-freeze-authority-one-member",
            "set-freeze-authority-member-and-nonmember",
            "set-freeze-authority-duplicate-member", "set-freeze-authority-two-members",
            "freeze-by-former-multisig", "freeze-by-new-authority",
            "set-account-owner-while-frozen", "thaw-by-new-authority",
            "set-close-authority-one-member", "set-close-authority-two-members",
            "clear-close-authority-by-owner",
            "clear-close-authority-by-close-authority", "set-account-owner-one-member",
            "set-account-owner-duplicate-member", "set-account-owner-two-members",
            "transfer-by-former-multisig-owner", "transfer-by-new-owner",
            "clear-mint-authority-one-member", "clear-mint-authority-duplicate-member",
            "clear-mint-authority-two-members", "mint-by-former-multisig",
            "set-mint-authority-after-clear", "set-freeze-authority-back-by-single-key",
            "clear-freeze-authority-one-member", "clear-freeze-authority-two-members",
            "freeze-after-clear", "set-freeze-authority-after-clear"]
        ), multisig_set_authority
    assert (
            [c["actual_ok"] for c in multisig_set_authority["cases"]] == [False, False,
            False, True, False, True, False, True, False, True, False, True, False,
            False, True, False, True, False, False, True, False, False, True, False,
            True, False, False]
        ), multisig_set_authority
    assert (
            [c["error_kind"] for c in multisig_set_authority["cases"]] == [
            "MissingRequiredSignature", "MissingRequiredSignature",
            "MissingRequiredSignature", None, "Custom", None, "Custom", None,
            "MissingRequiredSignature", None, "Custom", None,
            "MissingRequiredSignature", "MissingRequiredSignature", None, "Custom",
            None, "MissingRequiredSignature", "MissingRequiredSignature", None,
            "Custom", "Custom", None, "MissingRequiredSignature", None, "Custom",
            "Custom"]
        ), multisig_set_authority
    assert (
            [c["signers"] for c in multisig_set_authority["cases"]] == [["member_a"], [
            "member_a", "mallory"], ["member_a"], ["member_a", "member_b"], ["member_a",
            "member_b"], ["freeze_key"], ["member_a", "member_b"], ["freeze_key"], [
            "member_c"], ["member_a", "member_c"], ["member_a", "member_b"], [
            "close_key"], ["member_a"], ["member_b"], ["member_b", "member_c"], [
            "member_a", "member_b"], ["holder"], ["member_a"], ["member_c"], [
            "member_a", "member_c"], ["member_a", "member_b"], ["member_a", "member_b"],
            ["freeze_key"], ["member_b"], ["member_b", "member_c"], ["member_a",
            "member_b"], ["member_a", "member_b"]]
        ), multisig_set_authority
    assert (
            all(c["state_match"] and c["lamports_match"
            ] for c in multisig_set_authority["cases"])
        ), multisig_set_authority
    assert (
            all(c["unchanged"] for c in multisig_set_authority["cases"] if not c[
            "actual_ok"])
        ), multisig_set_authority
    assert (
            multisig_set_authority["multisig_bytes_match"] and multisig_set_authority[
            "mint_bytes_match"] and multisig_set_authority["src_bytes_match"]
            and multisig_set_authority["dst_bytes_match"]
        ), multisig_set_authority
    assert (
            multisig_set_authority["transfer_amount"] == 123457
            and multisig_set_authority["src_amount_before"] == 1000000
            and multisig_set_authority["dst_amount_before"] == 7
        ), multisig_set_authority
    assert (
            multisig_set_authority["supply_after"] == 1000007
            and multisig_set_authority["src_amount_after"] == 876543
            and multisig_set_authority["dst_amount_after"] == 123464
        ), multisig_set_authority
    assert (
            multisig_set_authority["mint_authority_after"] is None
            and multisig_set_authority["freeze_authority_after"] is None
            and multisig_set_authority["close_authority_after"] is None
        ), multisig_set_authority
    assert (
            multisig_set_authority["mint_decoded"]["supply"] == 1000007
            and multisig_set_authority["mint_decoded"]["mint_authority"] is None
            and multisig_set_authority["mint_decoded"]["freeze_authority"] is None
        ), multisig_set_authority
    assert (
            multisig_set_authority["src_decoded"]["amount"] == 876543
            and multisig_set_authority["src_decoded"]["owner"]
            == multisig_set_authority["holder_account"] and multisig_set_authority[
            "src_decoded"]["close_authority"] is None and multisig_set_authority[
            "dst_decoded"]["amount"] == 123464
        ), multisig_set_authority
    for case in multisig_set_authority["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_2022_multisig_set_authority(out):
    multisig_set_authority = out["token_multisig_set_authority"]
    multisig_set_authority_2022 = out["token_2022_multisig_set_authority"]
    assert (
            multisig_set_authority_2022["preload"] == "agave genesis --bpf-program"
        ), multisig_set_authority_2022
    assert (
            multisig_set_authority_2022["all_agree"] and multisig_set_authority_2022[
            "pre_state_match"]
        ), multisig_set_authority_2022
    assert (
            multisig_set_authority_2022["token_program_id"]
            == "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        ), multisig_set_authority_2022
    assert (
            multisig_set_authority_2022["multisig_len"] == 355
            and multisig_set_authority_2022["multisig_m"] == 2
            and multisig_set_authority_2022["multisig_n"] == 3
        ), multisig_set_authority_2022
    assert (
            len(set(multisig_set_authority_2022["members"])) == 3
        ), multisig_set_authority_2022
    assert (
            multisig_set_authority_2022["src_owner_before"]
            == multisig_set_authority_2022["multisig_account"]
            and multisig_set_authority_2022["src_owner_after"]
            == multisig_set_authority_2022["holder_account"]
            and multisig_set_authority_2022["src_owner_after"]
            != multisig_set_authority_2022["multisig_account"]
        ), multisig_set_authority_2022
    assert (
            multisig_set_authority_2022["freeze_authority_account"]
            != multisig_set_authority_2022["multisig_account"]
            and multisig_set_authority_2022["freeze_authority_account"] not
            in multisig_set_authority_2022["members"] and multisig_set_authority_2022[
            "close_authority_account"] != multisig_set_authority_2022["multisig_account"
            ] and multisig_set_authority_2022["close_authority_account"] not
            in multisig_set_authority_2022["members"]
        ), multisig_set_authority_2022
    assert (
            [c["label"] for c in multisig_set_authority_2022["cases"]] == [
            "set-freeze-authority-one-member",
            "set-freeze-authority-member-and-nonmember",
            "set-freeze-authority-duplicate-member", "set-freeze-authority-two-members",
            "freeze-by-former-multisig", "freeze-by-new-authority",
            "set-account-owner-while-frozen", "thaw-by-new-authority",
            "set-close-authority-one-member", "set-close-authority-two-members",
            "clear-close-authority-by-owner",
            "clear-close-authority-by-close-authority", "set-account-owner-one-member",
            "set-account-owner-duplicate-member", "set-account-owner-two-members",
            "transfer-by-former-multisig-owner", "transfer-by-new-owner",
            "clear-mint-authority-one-member", "clear-mint-authority-duplicate-member",
            "clear-mint-authority-two-members", "mint-by-former-multisig",
            "set-mint-authority-after-clear", "set-freeze-authority-back-by-single-key",
            "clear-freeze-authority-one-member", "clear-freeze-authority-two-members",
            "freeze-after-clear", "set-freeze-authority-after-clear"]
        ), multisig_set_authority_2022
    assert (
            [c["actual_ok"] for c in multisig_set_authority_2022["cases"]] == [False,
            False, False, True, False, True, False, True, False, True, False, True,
            False, False, True, False, True, False, False, True, False, False, True,
            False, True, False, False]
        ), multisig_set_authority_2022
    assert (
            [c["error_kind"] for c in multisig_set_authority_2022["cases"]] == [
            "MissingRequiredSignature", "MissingRequiredSignature",
            "MissingRequiredSignature", None, "Custom", None, "Custom", None,
            "MissingRequiredSignature", None, "Custom", None,
            "MissingRequiredSignature", "MissingRequiredSignature", None, "Custom",
            None, "MissingRequiredSignature", "MissingRequiredSignature", None,
            "Custom", "Custom", None, "MissingRequiredSignature", None, "Custom",
            "Custom"]
        ), multisig_set_authority_2022
    assert (
            [c["signers"] for c in multisig_set_authority_2022["cases"]] == [["member_a"
            ], ["member_a", "mallory"], ["member_a"], ["member_a", "member_b"], [
            "member_a", "member_b"], ["freeze_key"], ["member_a", "member_b"], [
            "freeze_key"], ["member_c"], ["member_a", "member_c"], ["member_a",
            "member_b"], ["close_key"], ["member_a"], ["member_b"], ["member_b",
            "member_c"], ["member_a", "member_b"], ["holder"], ["member_a"], ["member_c"
            ], ["member_a", "member_c"], ["member_a", "member_b"], ["member_a",
            "member_b"], ["freeze_key"], ["member_b"], ["member_b", "member_c"], [
            "member_a", "member_b"], ["member_a", "member_b"]]
        ), multisig_set_authority_2022
    assert (
            all(c["state_match"] and c["lamports_match"
            ] for c in multisig_set_authority_2022["cases"])
        ), multisig_set_authority_2022
    assert (
            all(c["unchanged"] for c in multisig_set_authority_2022["cases"] if not c[
            "actual_ok"])
        ), multisig_set_authority_2022
    assert (
            multisig_set_authority_2022["multisig_bytes_match"]
            and multisig_set_authority_2022["mint_bytes_match"]
            and multisig_set_authority_2022["src_bytes_match"]
            and multisig_set_authority_2022["dst_bytes_match"]
        ), multisig_set_authority_2022
    assert (
            multisig_set_authority_2022["transfer_amount"] == 123457
            and multisig_set_authority_2022["src_amount_before"] == 1000000
            and multisig_set_authority_2022["dst_amount_before"] == 7
        ), multisig_set_authority_2022
    assert (
            multisig_set_authority_2022["supply_after"] == 1000007
            and multisig_set_authority_2022["src_amount_after"] == 876543
            and multisig_set_authority_2022["dst_amount_after"] == 123464
        ), multisig_set_authority_2022
    assert (
            multisig_set_authority_2022["mint_authority_after"] is None
            and multisig_set_authority_2022["freeze_authority_after"] is None
            and multisig_set_authority_2022["close_authority_after"] is None
        ), multisig_set_authority_2022
    assert (
            multisig_set_authority_2022["mint_decoded"]["supply"] == 1000007
            and multisig_set_authority_2022["mint_decoded"]["mint_authority"] is None
            and multisig_set_authority_2022["mint_decoded"]["freeze_authority"] is None
        ), multisig_set_authority_2022
    assert (
            multisig_set_authority_2022["src_decoded"]["amount"] == 876543
            and multisig_set_authority_2022["src_decoded"]["owner"]
            == multisig_set_authority_2022["holder_account"]
            and multisig_set_authority_2022["src_decoded"]["close_authority"] is None
            and multisig_set_authority_2022["dst_decoded"]["amount"] == 123464
        ), multisig_set_authority_2022
    assert (
            multisig_set_authority_2022["multisig_account"] != multisig_set_authority[
            "multisig_account"] and multisig_set_authority_2022["mint"]
            != multisig_set_authority["mint"]
        ), multisig_set_authority_2022
    for case in multisig_set_authority_2022["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_multisig_checked_burn(out):
    multisig_checked_burn = out["token_multisig_checked_burn"]
    assert (
            multisig_checked_burn["preload"] == "agave genesis --bpf-program"
        ), multisig_checked_burn
    assert (
            multisig_checked_burn["all_agree"] and multisig_checked_burn[
            "pre_state_match"]
        ), multisig_checked_burn
    assert (
            multisig_checked_burn["token_program_id"]
            == "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
        ), multisig_checked_burn
    assert (
            multisig_checked_burn["multisig_len"] == 355 and multisig_checked_burn[
            "multisig_m"] == 2 and multisig_checked_burn["multisig_n"] == 3
        ), multisig_checked_burn
    assert len(set(multisig_checked_burn["members"])) == 3, multisig_checked_burn
    assert (
            multisig_checked_burn["src_owner"] == multisig_checked_burn[
            "multisig_account"] and multisig_checked_burn["dst_owner"]
            == multisig_checked_burn["holder_account"] and multisig_checked_burn[
            "dst_owner"] != multisig_checked_burn["multisig_account"]
        ), multisig_checked_burn
    assert (
            multisig_checked_burn["delegate_account"] != multisig_checked_burn[
            "multisig_account"] and multisig_checked_burn["delegate_account"] not
            in multisig_checked_burn["members"]
        ), multisig_checked_burn
    assert (
            [c["label"] for c in multisig_checked_burn["cases"]] == [
            "mint-checked-one-member", "mint-checked-member-and-nonmember",
            "mint-checked-duplicate-member", "mint-checked-wrong-decimals",
            "mint-checked-two-members", "approve-checked-one-member",
            "approve-checked-duplicate-member", "approve-checked-wrong-decimals",
            "approve-checked-two-members", "burn-by-delegate-over-delegated-amount",
            "burn-by-delegate", "burn-checked-by-delegate-wrong-decimals",
            "burn-checked-by-delegate-full-delegated-amount", "burn-by-former-delegate",
            "burn-one-member", "burn-member-and-nonmember", "burn-duplicate-member",
            "burn-two-members", "burn-checked-one-member",
            "burn-checked-wrong-decimals", "burn-checked-over-balance",
            "burn-checked-two-members", "freeze-two-members", "mint-checked-to-frozen",
            "burn-checked-while-frozen", "thaw-two-members",
            "mint-checked-other-two-members"]
        ), multisig_checked_burn
    assert (
            [c["actual_ok"] for c in multisig_checked_burn["cases"]] == [False, False,
            False, False, True, False, False, False, True, False, True, False, True,
            False, False, False, False, True, False, False, False, True, True, False,
            False, True, True]
        ), multisig_checked_burn
    assert (
            [c["error_kind"] for c in multisig_checked_burn["cases"]] == [
            "MissingRequiredSignature", "MissingRequiredSignature",
            "MissingRequiredSignature", "Custom", None, "MissingRequiredSignature",
            "MissingRequiredSignature", "Custom", None, "Custom", None, "Custom", None,
            "Custom", "MissingRequiredSignature", "MissingRequiredSignature",
            "MissingRequiredSignature", None, "MissingRequiredSignature", "Custom",
            "Custom", None, None, "Custom", "Custom", None, None]
        ), multisig_checked_burn
    assert (
            [c["signers"] for c in multisig_checked_burn["cases"]] == [["member_a"], [
            "member_a", "mallory"], ["member_a"], ["member_a", "member_b"], ["member_a",
            "member_b"], ["member_a"], ["member_b"], ["member_b", "member_c"], [
            "member_a", "member_c"], ["delegate"], ["delegate"], ["delegate"], [
            "delegate"], ["delegate"], ["member_a"], ["member_a", "mallory"], [
            "member_c"], ["member_a", "member_b"], ["member_b"], ["member_b", "member_c"
            ], ["member_a", "member_c"], ["member_b", "member_c"], ["member_a",
            "member_c"], ["member_a", "member_b"], ["member_a", "member_b"], [
            "member_b", "member_c"], ["member_b", "member_c"]]
        ), multisig_checked_burn
    assert (
            all(c["state_match"] and c["lamports_match"] for c in multisig_checked_burn[
            "cases"])
        ), multisig_checked_burn
    assert (
            all(c["unchanged"] for c in multisig_checked_burn["cases"] if not c[
            "actual_ok"])
        ), multisig_checked_burn
    assert (
            multisig_checked_burn["multisig_bytes_match"] and multisig_checked_burn[
            "mint_bytes_match"] and multisig_checked_burn["src_bytes_match"]
            and multisig_checked_burn["dst_bytes_match"]
        ), multisig_checked_burn
    assert (
            multisig_checked_burn["minted_amount"] == 1000000 and multisig_checked_burn[
            "approved_amount"] == 400000 and multisig_checked_burn[
            "delegate_burn_amount"] == 123457 and multisig_checked_burn[
            "delegate_burn_checked_amount"] == 276543
        ), multisig_checked_burn
    assert (
            multisig_checked_burn["owner_burn_amount"] == 100001
            and multisig_checked_burn["owner_burn_checked_amount"] == 200003
        ), multisig_checked_burn
    assert (
            multisig_checked_burn["src_amount_before"] == 0 and multisig_checked_burn[
            "dst_amount_before"] == 7
        ), multisig_checked_burn
    assert (
            multisig_checked_burn["supply_after"] == 411114 and multisig_checked_burn[
            "src_amount_after"] == 411107 and multisig_checked_burn["dst_amount_after"]
            == 7
        ), multisig_checked_burn
    assert (
            multisig_checked_burn["delegate_after"] is None and multisig_checked_burn[
            "delegated_amount_after"] == 0
        ), multisig_checked_burn
    assert (
            multisig_checked_burn["mint_decoded"]["supply"] == 411114
            and multisig_checked_burn["mint_decoded"]["mint_authority"]
            == multisig_checked_burn["multisig_account"] and multisig_checked_burn[
            "mint_decoded"]["freeze_authority"] == multisig_checked_burn[
            "multisig_account"]
        ), multisig_checked_burn
    assert (
            multisig_checked_burn["src_decoded"]["amount"] == 411107
            and multisig_checked_burn["src_decoded"]["owner"] == multisig_checked_burn[
            "multisig_account"] and multisig_checked_burn["src_decoded"]["delegate"]
            is None and multisig_checked_burn["src_decoded"]["delegated_amount"] == 0
            and multisig_checked_burn["dst_decoded"]["amount"] == 7
        ), multisig_checked_burn
    for case in multisig_checked_burn["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_2022_multisig_checked_burn(out):
    multisig_checked_burn = out["token_multisig_checked_burn"]
    multisig_checked_burn_2022 = out["token_2022_multisig_checked_burn"]
    assert (
            multisig_checked_burn_2022["preload"] == "agave genesis --bpf-program"
        ), multisig_checked_burn_2022
    assert (
            multisig_checked_burn_2022["all_agree"] and multisig_checked_burn_2022[
            "pre_state_match"]
        ), multisig_checked_burn_2022
    assert (
            multisig_checked_burn_2022["token_program_id"]
            == "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        ), multisig_checked_burn_2022
    assert (
            multisig_checked_burn_2022["multisig_len"] == 355
            and multisig_checked_burn_2022["multisig_m"] == 2
            and multisig_checked_burn_2022["multisig_n"] == 3
        ), multisig_checked_burn_2022
    assert (
            len(set(multisig_checked_burn_2022["members"])) == 3
        ), multisig_checked_burn_2022
    assert (
            multisig_checked_burn_2022["src_owner"] == multisig_checked_burn_2022[
            "multisig_account"] and multisig_checked_burn_2022["dst_owner"]
            == multisig_checked_burn_2022["holder_account"]
            and multisig_checked_burn_2022["dst_owner"] != multisig_checked_burn_2022[
            "multisig_account"]
        ), multisig_checked_burn_2022
    assert (
            multisig_checked_burn_2022["delegate_account"]
            != multisig_checked_burn_2022["multisig_account"]
            and multisig_checked_burn_2022["delegate_account"] not
            in multisig_checked_burn_2022["members"]
        ), multisig_checked_burn_2022
    assert (
            [c["label"] for c in multisig_checked_burn_2022["cases"]] == [
            "mint-checked-one-member", "mint-checked-member-and-nonmember",
            "mint-checked-duplicate-member", "mint-checked-wrong-decimals",
            "mint-checked-two-members", "approve-checked-one-member",
            "approve-checked-duplicate-member", "approve-checked-wrong-decimals",
            "approve-checked-two-members", "burn-by-delegate-over-delegated-amount",
            "burn-by-delegate", "burn-checked-by-delegate-wrong-decimals",
            "burn-checked-by-delegate-full-delegated-amount", "burn-by-former-delegate",
            "burn-one-member", "burn-member-and-nonmember", "burn-duplicate-member",
            "burn-two-members", "burn-checked-one-member",
            "burn-checked-wrong-decimals", "burn-checked-over-balance",
            "burn-checked-two-members", "freeze-two-members", "mint-checked-to-frozen",
            "burn-checked-while-frozen", "thaw-two-members",
            "mint-checked-other-two-members"]
        ), multisig_checked_burn_2022
    assert (
            [c["actual_ok"] for c in multisig_checked_burn_2022["cases"]] == [False,
            False, False, False, True, False, False, False, True, False, True, False,
            True, False, False, False, False, True, False, False, False, True, True,
            False, False, True, True]
        ), multisig_checked_burn_2022
    assert (
            [c["error_kind"] for c in multisig_checked_burn_2022["cases"]] == [
            "MissingRequiredSignature", "MissingRequiredSignature",
            "MissingRequiredSignature", "Custom", None, "MissingRequiredSignature",
            "MissingRequiredSignature", "Custom", None, "Custom", None, "Custom", None,
            "Custom", "MissingRequiredSignature", "MissingRequiredSignature",
            "MissingRequiredSignature", None, "MissingRequiredSignature", "Custom",
            "Custom", None, None, "Custom", "Custom", None, None]
        ), multisig_checked_burn_2022
    assert (
            [c["signers"] for c in multisig_checked_burn_2022["cases"]] == [["member_a"
            ], ["member_a", "mallory"], ["member_a"], ["member_a", "member_b"], [
            "member_a", "member_b"], ["member_a"], ["member_b"], ["member_b", "member_c"
            ], ["member_a", "member_c"], ["delegate"], ["delegate"], ["delegate"], [
            "delegate"], ["delegate"], ["member_a"], ["member_a", "mallory"], [
            "member_c"], ["member_a", "member_b"], ["member_b"], ["member_b", "member_c"
            ], ["member_a", "member_c"], ["member_b", "member_c"], ["member_a",
            "member_c"], ["member_a", "member_b"], ["member_a", "member_b"], [
            "member_b", "member_c"], ["member_b", "member_c"]]
        ), multisig_checked_burn_2022
    assert (
            all(c["state_match"] and c["lamports_match"
            ] for c in multisig_checked_burn_2022["cases"])
        ), multisig_checked_burn_2022
    assert (
            all(c["unchanged"] for c in multisig_checked_burn_2022["cases"] if not c[
            "actual_ok"])
        ), multisig_checked_burn_2022
    assert (
            multisig_checked_burn_2022["multisig_bytes_match"]
            and multisig_checked_burn_2022["mint_bytes_match"]
            and multisig_checked_burn_2022["src_bytes_match"]
            and multisig_checked_burn_2022["dst_bytes_match"]
        ), multisig_checked_burn_2022
    assert (
            multisig_checked_burn_2022["minted_amount"] == 1000000
            and multisig_checked_burn_2022["approved_amount"] == 400000
            and multisig_checked_burn_2022["delegate_burn_amount"] == 123457
            and multisig_checked_burn_2022["delegate_burn_checked_amount"] == 276543
        ), multisig_checked_burn_2022
    assert (
            multisig_checked_burn_2022["owner_burn_amount"] == 100001
            and multisig_checked_burn_2022["owner_burn_checked_amount"] == 200003
        ), multisig_checked_burn_2022
    assert (
            multisig_checked_burn_2022["src_amount_before"] == 0
            and multisig_checked_burn_2022["dst_amount_before"] == 7
        ), multisig_checked_burn_2022
    assert (
            multisig_checked_burn_2022["supply_after"] == 411114
            and multisig_checked_burn_2022["src_amount_after"] == 411107
            and multisig_checked_burn_2022["dst_amount_after"] == 7
        ), multisig_checked_burn_2022
    assert (
            multisig_checked_burn_2022["delegate_after"] is None
            and multisig_checked_burn_2022["delegated_amount_after"] == 0
        ), multisig_checked_burn_2022
    assert (
            multisig_checked_burn_2022["mint_decoded"]["supply"] == 411114
            and multisig_checked_burn_2022["mint_decoded"]["mint_authority"]
            == multisig_checked_burn_2022["multisig_account"]
            and multisig_checked_burn_2022["mint_decoded"]["freeze_authority"]
            == multisig_checked_burn_2022["multisig_account"]
        ), multisig_checked_burn_2022
    assert (
            multisig_checked_burn_2022["src_decoded"]["amount"] == 411107
            and multisig_checked_burn_2022["src_decoded"]["owner"]
            == multisig_checked_burn_2022["multisig_account"]
            and multisig_checked_burn_2022["src_decoded"]["delegate"] is None
            and multisig_checked_burn_2022["src_decoded"]["delegated_amount"] == 0
            and multisig_checked_burn_2022["dst_decoded"]["amount"] == 7
        ), multisig_checked_burn_2022
    assert (
            multisig_checked_burn_2022["multisig_account"] != multisig_checked_burn[
            "multisig_account"] and multisig_checked_burn_2022["mint"]
            != multisig_checked_burn["mint"]
        ), multisig_checked_burn_2022
    for case in multisig_checked_burn_2022["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_multisig_data_shapes(out):
    multisig_data_shapes = out["token_multisig_data_shapes"]
    assert (
            multisig_data_shapes["preload"] == "agave genesis --bpf-program"
        ), multisig_data_shapes
    assert (
            multisig_data_shapes["all_agree"] and multisig_data_shapes["pre_state_match"
            ]
        ), multisig_data_shapes
    assert (
            multisig_data_shapes["token_program_id"]
            == "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
        ), multisig_data_shapes
    assert (
            multisig_data_shapes["multisig_len"] == 355 and len(set(
            multisig_data_shapes["members"])) == 3
        ), multisig_data_shapes
    assert (
            multisig_data_shapes["src_owner"] == multisig_data_shapes["multisig_account"
            ] and multisig_data_shapes["dst_owner"] != multisig_data_shapes[
            "multisig_account"]
        ), multisig_data_shapes
    assert (
            [c["label"] for c in multisig_data_shapes["cases"]] == [
            "empty-data-transfer-checked", "unknown-tag-99-transfer-checked",
            "unknown-tag-255-transfer-checked", "transfer-checked-tag-only",
            "transfer-checked-truncated-amount", "transfer-checked-missing-decimals",
            "transfer-plain-truncated-amount", "mint-to-truncated-amount",
            "approve-truncated-amount", "approve-checked-missing-decimals",
            "burn-truncated-amount", "set-authority-truncated-new-authority",
            "set-authority-invalid-type", "set-authority-invalid-coption-tag",
            "freeze-empty-data", "revoke-empty-data", "close-empty-data",
            "transfer-checked-trailing-byte", "transfer-checked-trailing-32-bytes",
            "transfer-plain-trailing-byte", "mint-to-trailing-byte",
            "mint-to-checked-trailing-byte", "approve-trailing-byte",
            "approve-checked-trailing-byte",
            "delegate-transfer-after-trailing-approves", "revoke-trailing-byte",
            "delegate-transfer-after-trailing-revoke", "freeze-trailing-byte",
            "thaw-after-trailing-freeze", "burn-trailing-byte",
            "burn-checked-trailing-byte", "set-mint-authority-trailing-byte",
            "mint-by-former-multisig-after-trailing-rotation",
            "mint-by-new-authority-after-trailing-rotation",
            "clear-mint-authority-trailing-byte", "mint-after-trailing-clear",
            "close-trailing-byte", "close-after-trailing-close"]
        ), multisig_data_shapes
    assert (
            [c["actual_ok"] for c in multisig_data_shapes["cases"]] == [False, False,
            False, False, False, False, False, False, False, False, False, False, False,
            False, False, False, False, True, True, True, True, True, True, True, True,
            True, False, True, True, True, True, True, False, True, True, False, True,
            False]
        ), multisig_data_shapes
    assert (
            [c["error_kind"] for c in multisig_data_shapes["cases"]] == ["Custom",
            "Custom", "NotEnoughAccountKeys", "Custom", "Custom", "Custom", "Custom",
            "Custom", "Custom", "Custom", "Custom", "Custom", "Custom", "Custom",
            "Custom", "Custom", "Custom", None, None, None, None, None, None, None,
            None, None, "Custom", None, None, None, None, None, "Custom", None, None,
            "Custom", None, "InvalidAccountData"]
        ), multisig_data_shapes
    assert (
            [c["signers"] for c in multisig_data_shapes["cases"]] == [["member_a",
            "member_b"], ["member_a", "member_b"], ["member_a", "member_b"], [
            "member_a", "member_b"], ["member_a", "member_b"], ["member_a", "member_b"],
            ["member_a", "member_b"], ["member_a", "member_b"], ["member_a", "member_b"
            ], ["member_a", "member_b"], ["member_a", "member_b"], ["member_a",
            "member_b"], ["member_a", "member_b"], ["member_a", "member_b"], [
            "member_a", "member_b"], ["member_a", "member_b"], ["member_a", "member_b"],
            ["member_a", "member_b"], ["member_a", "member_b"], ["member_a", "member_b"
            ], ["member_a", "member_b"], ["member_a", "member_b"], ["member_a",
            "member_b"], ["member_a", "member_b"], ["delegate"], ["member_a", "member_b"
            ], ["delegate"], ["member_a", "member_b"], ["member_a", "member_b"], [
            "member_a", "member_b"], ["member_a", "member_b"], ["member_a", "member_b"],
            ["member_a", "member_b"], ["new_authority"], ["new_authority"], [
            "new_authority"], ["member_a", "member_b"], ["member_a", "member_b"]]
        ), multisig_data_shapes
    assert (
            all(c["state_match"] and c["lamports_match"] for c in multisig_data_shapes[
            "cases"])
        ), multisig_data_shapes
    assert (
            all(c["unchanged"] for c in multisig_data_shapes["cases"] if not c[
            "actual_ok"])
        ), multisig_data_shapes
    assert (
            all(multisig_data_shapes["bytes_match"].values()) and len(
            multisig_data_shapes["bytes_match"]) == 6
        ), multisig_data_shapes
    assert (
            multisig_data_shapes["src_amount_before"] == 1000000
            and multisig_data_shapes["dst_amount_before"] == 7
        ), multisig_data_shapes
    assert (
            multisig_data_shapes["supply_after"] == 1001229 and multisig_data_shapes[
            "src_amount_after"] == 965766 and multisig_data_shapes["dst_amount_after"]
            == 35463
        ), multisig_data_shapes
    assert multisig_data_shapes["mint_authority_after"] is None, multisig_data_shapes
    assert (
            multisig_data_shapes["close_closed"] is True and multisig_data_shapes[
            "rent_destination_lamports_delta"] == multisig_data_shapes[
            "close_lamports_before_close"] > 0
        ), multisig_data_shapes
    assert (
            multisig_data_shapes["mint_decoded"]["supply"] == 1001229
            and multisig_data_shapes["mint_decoded"]["mint_authority"] is None
            and multisig_data_shapes["mint_decoded"]["freeze_authority"]
            == multisig_data_shapes["multisig_account"]
        ), multisig_data_shapes
    assert (
            multisig_data_shapes["src_decoded"]["amount"] == 965766
            and multisig_data_shapes["src_decoded"]["state"] == 1
            and multisig_data_shapes["src_decoded"]["delegate"] is None
            and multisig_data_shapes["dst_decoded"]["amount"] == 35463
        ), multisig_data_shapes
    for case in multisig_data_shapes["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_2022_multisig_data_shapes(out):
    multisig_data_shapes = out["token_multisig_data_shapes"]
    multisig_data_shapes_2022 = out["token_2022_multisig_data_shapes"]
    assert (
            multisig_data_shapes_2022["preload"] == "agave genesis --bpf-program"
        ), multisig_data_shapes_2022
    assert (
            multisig_data_shapes_2022["all_agree"] and multisig_data_shapes_2022[
            "pre_state_match"]
        ), multisig_data_shapes_2022
    assert (
            multisig_data_shapes_2022["token_program_id"]
            == "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        ), multisig_data_shapes_2022
    assert (
            multisig_data_shapes_2022["multisig_len"] == 355 and len(set(
            multisig_data_shapes_2022["members"])) == 3
        ), multisig_data_shapes_2022
    assert (
            multisig_data_shapes_2022["src_owner"] == multisig_data_shapes_2022[
            "multisig_account"] and multisig_data_shapes_2022["dst_owner"]
            != multisig_data_shapes_2022["multisig_account"]
        ), multisig_data_shapes_2022
    assert (
            [c["label"] for c in multisig_data_shapes_2022["cases"]] == [
            "empty-data-transfer-checked", "unknown-tag-99-transfer-checked",
            "unknown-tag-255-transfer-checked", "transfer-checked-tag-only",
            "transfer-checked-truncated-amount", "transfer-checked-missing-decimals",
            "transfer-plain-truncated-amount", "mint-to-truncated-amount",
            "approve-truncated-amount", "approve-checked-missing-decimals",
            "burn-truncated-amount", "set-authority-truncated-new-authority",
            "set-authority-invalid-type", "set-authority-invalid-coption-tag",
            "freeze-empty-data", "revoke-empty-data", "close-empty-data",
            "transfer-checked-trailing-byte", "transfer-checked-trailing-32-bytes",
            "transfer-plain-trailing-byte", "mint-to-trailing-byte",
            "mint-to-checked-trailing-byte", "approve-trailing-byte",
            "approve-checked-trailing-byte",
            "delegate-transfer-after-trailing-approves", "revoke-trailing-byte",
            "delegate-transfer-after-trailing-revoke", "freeze-trailing-byte",
            "thaw-after-trailing-freeze", "burn-trailing-byte",
            "burn-checked-trailing-byte", "set-mint-authority-trailing-byte",
            "mint-by-former-multisig-after-trailing-rotation",
            "mint-by-new-authority-after-trailing-rotation",
            "clear-mint-authority-trailing-byte", "mint-after-trailing-clear",
            "close-trailing-byte", "close-after-trailing-close"]
        ), multisig_data_shapes_2022
    assert (
            [c["actual_ok"] for c in multisig_data_shapes_2022["cases"]] == [False,
            False, False, False, False, False, False, False, False, False, False, False,
            False, False, False, False, False, False, False, False, False, False, False,
            False, False, True, False, True, True, False, False, True, False, True,
            True, False, True, False]
        ), multisig_data_shapes_2022
    assert (
            [c["error_kind"] for c in multisig_data_shapes_2022["cases"]] == ["Custom",
            "Custom", "NotEnoughAccountKeys", "InvalidInstructionData",
            "InvalidInstructionData", "InvalidInstructionData",
            "InvalidInstructionData", "InvalidInstructionData",
            "InvalidInstructionData", "InvalidInstructionData",
            "InvalidInstructionData", "InvalidInstructionData", "Custom",
            "InvalidInstructionData", "Custom", "Custom", "Custom",
            "InvalidInstructionData", "InvalidInstructionData",
            "InvalidInstructionData", "InvalidInstructionData",
            "InvalidInstructionData", "InvalidInstructionData",
            "InvalidInstructionData", "Custom", None, "Custom", None, None,
            "InvalidInstructionData", "InvalidInstructionData", None, "Custom", None,
            None, "Custom", None, "IncorrectProgramId"]
        ), multisig_data_shapes_2022
    assert (
            [c["signers"] for c in multisig_data_shapes_2022["cases"]] == [["member_a",
            "member_b"], ["member_a", "member_b"], ["member_a", "member_b"], [
            "member_a", "member_b"], ["member_a", "member_b"], ["member_a", "member_b"],
            ["member_a", "member_b"], ["member_a", "member_b"], ["member_a", "member_b"
            ], ["member_a", "member_b"], ["member_a", "member_b"], ["member_a",
            "member_b"], ["member_a", "member_b"], ["member_a", "member_b"], [
            "member_a", "member_b"], ["member_a", "member_b"], ["member_a", "member_b"],
            ["member_a", "member_b"], ["member_a", "member_b"], ["member_a", "member_b"
            ], ["member_a", "member_b"], ["member_a", "member_b"], ["member_a",
            "member_b"], ["member_a", "member_b"], ["delegate"], ["member_a", "member_b"
            ], ["delegate"], ["member_a", "member_b"], ["member_a", "member_b"], [
            "member_a", "member_b"], ["member_a", "member_b"], ["member_a", "member_b"],
            ["member_a", "member_b"], ["new_authority"], ["new_authority"], [
            "new_authority"], ["member_a", "member_b"], ["member_a", "member_b"]]
        ), multisig_data_shapes_2022
    assert (
            all(c["state_match"] and c["lamports_match"
            ] for c in multisig_data_shapes_2022["cases"])
        ), multisig_data_shapes_2022
    assert (
            all(c["unchanged"] for c in multisig_data_shapes_2022["cases"] if not c[
            "actual_ok"])
        ), multisig_data_shapes_2022
    assert (
            all(multisig_data_shapes_2022["bytes_match"].values()) and len(
            multisig_data_shapes_2022["bytes_match"]) == 6
        ), multisig_data_shapes_2022
    assert (
            multisig_data_shapes_2022["src_amount_before"] == 1000000
            and multisig_data_shapes_2022["dst_amount_before"] == 7
        ), multisig_data_shapes_2022
    assert (
            multisig_data_shapes_2022["supply_after"] == 1000229
            and multisig_data_shapes_2022["src_amount_after"] == 1000222
            and multisig_data_shapes_2022["dst_amount_after"] == 7
        ), multisig_data_shapes_2022
    assert (
            multisig_data_shapes_2022["mint_authority_after"] is None
        ), multisig_data_shapes_2022
    assert (
            multisig_data_shapes_2022["close_closed"] is True
            and multisig_data_shapes_2022["rent_destination_lamports_delta"]
            == multisig_data_shapes_2022["close_lamports_before_close"] > 0
        ), multisig_data_shapes_2022
    assert (
            multisig_data_shapes_2022["mint_decoded"]["supply"] == 1000229
            and multisig_data_shapes_2022["mint_decoded"]["mint_authority"] is None
            and multisig_data_shapes_2022["mint_decoded"]["freeze_authority"]
            == multisig_data_shapes_2022["multisig_account"]
        ), multisig_data_shapes_2022
    assert (
            multisig_data_shapes_2022["src_decoded"]["amount"] == 1000222
            and multisig_data_shapes_2022["src_decoded"]["state"] == 1
            and multisig_data_shapes_2022["src_decoded"]["delegate"] is None
            and multisig_data_shapes_2022["dst_decoded"]["amount"] == 7
        ), multisig_data_shapes_2022
    assert (
            multisig_data_shapes_2022["multisig_account"] != multisig_data_shapes[
            "multisig_account"] and multisig_data_shapes_2022["mint"]
            != multisig_data_shapes["mint"]
        ), multisig_data_shapes_2022
    for case in multisig_data_shapes_2022["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_2022_multisig_extensions(out):
    multisig_extensions = out["token_2022_multisig_extensions"]
    assert (
        multisig_extensions["preload"] == "agave genesis --bpf-program"
    ), multisig_extensions
    assert (
        multisig_extensions["all_agree"] and
        multisig_extensions["pre_state_match"]
    ), multisig_extensions
    assert (
        multisig_extensions["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), multisig_extensions
    assert (
        multisig_extensions["multisig_len"] == 355 and
        len(set(multisig_extensions["members"])) == 3
    ), multisig_extensions
    assert (
        multisig_extensions["mint_len"] == 314 and
        multisig_extensions["account_len"] == 178 and
        multisig_extensions["ata_len"] == 182
    ), multisig_extensions
    assert (
        multisig_extensions["fee_basis_points"] == 250 and
        multisig_extensions["fee_maximum"] == 4000
    ), multisig_extensions
    assert (
        [c["label"] for c in multisig_extensions["cases"]] ==
        ['reinitialize-transfer-fee-config', 'reinitialize-permanent-delegate',
        'plain-transfer-fee-mint', 'transfer-checked-capped-fee',
        'transfer-checked-bps-fee', 'withdraw-one-member',
        'withdraw-duplicate-member', 'withdraw-member-and-nonmember',
        'withdraw-wrong-authority', 'withdraw-two-members',
        'permanent-delegate-transfer-one-member',
        'permanent-delegate-transfer-duplicate-member',
        'permanent-delegate-transfer-member-and-nonmember',
        'permanent-delegate-transfer-two-members',
        'permanent-delegate-burn-one-member',
        'permanent-delegate-burn-two-members', 'create-ata-extension-mint',
        'transfer-checked-to-ata', 'create-ata-extension-mint-again']
    ), multisig_extensions
    assert (
        [c["actual_ok"] for c in multisig_extensions["cases"]] == [False, False,
        False, True, True, False, False, False, False, True, False, False,
        False, True, False, True, True, True, False]
    ), multisig_extensions
    assert (
        [c["error_kind"] for c in multisig_extensions["cases"]] == ['Custom',
        'Custom', 'Custom', None, None, 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature', 'Custom', None,
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', None, 'MissingRequiredSignature', None,
        None, None, 'IllegalOwner']
    ), multisig_extensions
    assert (
        [c["signers"] for c in multisig_extensions["cases"]] == [[], [],
        ['holder'], ['holder'], ['holder'], ['member_a'], ['member_a'],
        ['member_a', 'mallory'], ['mallory'], ['member_a', 'member_b'],
        ['member_a'], ['member_a'], ['member_a', 'mallory'], ['member_b',
        'member_c'], ['member_a'], ['member_a', 'member_c'], [], ['holder'], []]
    ), multisig_extensions
    assert (
        all(c["state_match"] and c["lamports_match"] for c in
        multisig_extensions["cases"])
    ), multisig_extensions
    assert (
        all(c["unchanged"] for c in multisig_extensions["cases"] if not
        c["actual_ok"])
    ), multisig_extensions
    assert (
        all(multisig_extensions["bytes_match"].values()) and
        len(multisig_extensions["bytes_match"]) == 6
    ), multisig_extensions
    assert (
        multisig_extensions["src_amount_before"] == 1000000 and
        multisig_extensions["dst_amount_before"] == 7
    ), multisig_extensions
    assert (
        multisig_extensions["supply_after"] == 990007 and
        multisig_extensions["src_amount_after"] == 610000 and
        multisig_extensions["dst_amount_after"] == 332257
    ), multisig_extensions
    assert (
        multisig_extensions["dst_withheld_after"] == 1250 and
        multisig_extensions["fee_dst_amount_after"] == 6500
    ), multisig_extensions
    assert (
        multisig_extensions["ata_amount_after"] == 39000 and
        multisig_extensions["ata_withheld_after"] == 1000
    ), multisig_extensions
    assert (
        multisig_extensions["ata_tail_hex"] ==
        multisig_extensions["expected_ata_tail_hex"]
    ), multisig_extensions
    assert (
        multisig_extensions["mint_decoded"]["supply"] == 990007 and
        multisig_extensions["mint_decoded"]["freeze_authority"] is None
    ), multisig_extensions
    assert (
        multisig_extensions["src_decoded"]["amount"] == 610000 and
        multisig_extensions["src_decoded"]["owner"] ==
        multisig_extensions["src_owner"] and
        multisig_extensions["dst_decoded"]["amount"] == 332257 and
        multisig_extensions["dst_decoded"]["owner"] ==
        multisig_extensions["dst_owner"]
    ), multisig_extensions
    assert (
        multisig_extensions["fee_dst_decoded"]["amount"] == 6500 and
        multisig_extensions["fee_dst_decoded"]["owner"] ==
        multisig_extensions["multisig_account"] and
        multisig_extensions["ata_decoded"]["amount"] == 39000 and
        multisig_extensions["ata_decoded"]["owner"] ==
        multisig_extensions["ata_owner"] and
        multisig_extensions["ata_decoded"]["mint"] ==
        multisig_extensions["mint"]
    ), multisig_extensions
    for case in multisig_extensions["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case



def check_token_2022_multisig_default_state(out):
    default_state = out["token_2022_multisig_default_state"]
    assert (
        default_state["preload"] == "agave genesis --bpf-program"
    ), default_state
    assert (
        default_state["all_agree"] and
        default_state["pre_state_match"]
    ), default_state
    assert (
        default_state["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), default_state
    assert (
        default_state["multisig_len"] == 355 and
        len(set(default_state["members"])) == 3
    ), default_state
    assert (
        default_state["mint_len"] == 319 and
        default_state["account_len"] == 178 and
        default_state["ata_len"] == 182
    ), default_state
    assert (
        default_state["fee_basis_points"] == 250 and
        default_state["fee_maximum"] == 4000
    ), default_state
    assert (
        default_state["freeze_authority"] ==
        default_state["multisig_account"] and
        default_state["default_state_before"] == 2 and
        default_state["default_state_after"] == 1
    ), default_state
    rotated = [default_state["config_authority_after"],
               default_state["withdraw_authority_after"],
               default_state["permanent_delegate_after"]]
    assert (
        len(set(rotated)) == 3 and
        default_state["multisig_account"] not in rotated and
        not set(rotated) & set(default_state["members"])
    ), default_state
    assert (
        [c["label"] for c in default_state["cases"]] ==
        ['reinitialize-default-account-state',
 'mint-to-frozen-src',
 'thaw-src-one-member',
 'thaw-src-duplicate-member',
 'thaw-src-member-and-nonmember',
 'thaw-src-wrong-authority',
 'thaw-src-two-members',
 'mint-to-thawed-src',
 'transfer-to-frozen-dst',
 'thaw-dst-two-members',
 'transfer-checked-to-thawed-dst',
 'create-ata-default-frozen',
 'transfer-to-frozen-ata',
 'thaw-ata-two-members',
 'transfer-checked-to-thawed-ata',
 'rotate-fee-config-one-member',
 'rotate-fee-config-duplicate-member',
 'rotate-fee-config-member-and-nonmember',
 'rotate-fee-config-wrong-authority',
 'rotate-fee-config-two-members',
 'rotate-fee-config-by-former-multisig',
 'rotate-withdraw-one-member',
 'rotate-withdraw-two-members',
 'rotate-permanent-delegate-one-member',
 'rotate-permanent-delegate-duplicate-member',
 'rotate-permanent-delegate-member-and-nonmember',
 'rotate-permanent-delegate-wrong-authority',
 'rotate-permanent-delegate-two-members',
 'permanent-delegate-transfer-by-former-multisig',
 'permanent-delegate-transfer-by-new-delegate',
 'update-default-state-one-member',
 'update-default-state-duplicate-member',
 'update-default-state-member-and-nonmember',
 'update-default-state-wrong-authority',
 'update-default-state-two-members',
 'create-late-ata-default-initialized',
 'transfer-checked-to-late-ata']
    ), default_state
    assert (
        [c["actual_ok"] for c in default_state["cases"]] == [False,
 False,
 False,
 False,
 False,
 False,
 True,
 True,
 False,
 True,
 True,
 True,
 False,
 True,
 True,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 False,
 False,
 False,
 False,
 True,
 True,
 True]
    ), default_state
    assert (
        [c["error_kind"] for c in default_state["cases"]] == ['Custom',
 'Custom',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 None,
 'Custom',
 None,
 None,
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'Custom',
 None,
 'Custom',
 'MissingRequiredSignature',
 None,
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'Custom',
 None,
 'Custom',
 None,
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'Custom',
 None,
 None,
 None]
    ), default_state
    assert (
        [c["signers"] for c in default_state["cases"]] == [[],
 [],
 ['member_a'],
 ['member_a'],
 ['member_a', 'mallory'],
 ['mallory'],
 ['member_a', 'member_b'],
 [],
 ['holder'],
 ['member_b', 'member_c'],
 ['holder'],
 [],
 ['holder'],
 ['member_a', 'member_c'],
 ['holder'],
 ['member_a'],
 ['member_a'],
 ['member_a', 'mallory'],
 ['mallory'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_c'],
 ['member_b', 'member_c'],
 ['member_a'],
 ['member_a'],
 ['member_a', 'mallory'],
 ['mallory'],
 ['member_a', 'member_c'],
 ['member_a', 'member_b'],
 ['new_permanent_delegate'],
 ['member_a'],
 ['member_a'],
 ['member_a', 'mallory'],
 ['mallory'],
 ['member_b', 'member_c'],
 [],
 ['holder']]
    ), default_state
    assert (
        all(c["state_match"] and c["lamports_match"] for c in
        default_state["cases"])
    ), default_state
    assert (
        all(c["unchanged"] for c in default_state["cases"] if not
        c["actual_ok"])
    ), default_state
    assert (
        all(default_state["bytes_match"].values()) and
        len(default_state["bytes_match"]) == 6
    ), default_state
    assert (
        default_state["supply_after"] == 1000000 and
        default_state["src_amount_after"] == 700000 and
        default_state["dst_amount_after"] == 244750 and
        default_state["dst_withheld_after"] == 5250
    ), default_state
    assert (
        default_state["ata_amount_after"] == 39000 and
        default_state["ata_withheld_after"] == 1000 and
        default_state["late_ata_amount_after"] == 9750 and
        default_state["late_ata_withheld_after"] == 250
    ), default_state
    assert (
        default_state["src_state_after"] == 1 and
        default_state["dst_state_after"] == 1 and
        default_state["ata_state_after"] == 1 and
        default_state["late_ata_state_after"] == 1
    ), default_state
    assert (
        default_state["mint_tail_hex"] ==
        default_state["expected_mint_tail_hex"]
    ), default_state
    assert (
        default_state["mint_decoded"]["supply"] == 1000000 and
        default_state["mint_decoded"]["freeze_authority"] ==
        default_state["multisig_account"]
    ), default_state
    assert (
        default_state["src_decoded"]["amount"] == 700000 and
        default_state["src_decoded"]["owner"] ==
        default_state["src_owner"] and
        default_state["src_decoded"]["state"] == 1 and
        default_state["dst_decoded"]["amount"] == 244750 and
        default_state["dst_decoded"]["owner"] ==
        default_state["dst_owner"] and
        default_state["dst_decoded"]["state"] == 1
    ), default_state
    assert (
        default_state["ata_decoded"]["amount"] == 39000 and
        default_state["ata_decoded"]["owner"] ==
        default_state["ata_owner"] and
        default_state["ata_decoded"]["mint"] ==
        default_state["mint"] and
        default_state["ata_decoded"]["state"] == 1 and
        default_state["late_ata_decoded"]["amount"] == 9750 and
        default_state["late_ata_decoded"]["owner"] ==
        default_state["late_ata_owner"] and
        default_state["late_ata_decoded"]["mint"] ==
        default_state["mint"] and
        default_state["late_ata_decoded"]["state"] == 1
    ), default_state
    for case in default_state["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_2022_multisig_nontransferable_interest(out):
    nti = out["token_2022_multisig_nontransferable_interest"]
    assert (
        nti["preload"] == "agave genesis --bpf-program"
    ), nti
    assert (
        nti["all_agree"] and nti["pre_state_match"]
    ), nti
    assert (
        nti["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), nti
    assert (
        nti["multisig_len"] == 355 and
        len(set(nti["members"])) == 3
    ), nti
    assert (
        nti["mint_len"] == 226 and
        nti["account_len"] == 174 and
        nti["ata_len"] == 174
    ), nti
    assert (
        nti["initial_rate"] == 500 and
        nti["updated_rate"] == 1000 and
        nti["final_rate"] == 250
    ), nti
    assert (
        nti["rate_authority_after"] is None and
        nti["new_rate_authority"] not in
        (None, nti["multisig_account"]) and
        nti["new_rate_authority"] not in nti["members"]
    ), nti
    assert (
        nti["initialization_timestamp"] <=
        nti["last_update_timestamp_after_first_update"] <=
        nti["last_update_timestamp_after"] and
        nti["pre_update_average_rate_after_first_update"]
        == 500 and
        500 <= nti["pre_update_average_rate_after"] <= 1000
    ), nti
    assert (
        [c["label"] for c in nti["cases"]] ==
        ['reinitialize-non-transferable',
 'reinitialize-interest-bearing',
 'plain-transfer-non-transferable',
 'transfer-checked-non-transferable',
 'approve-checked-delegate',
 'delegate-transfer-checked-non-transferable',
 'revoke-delegate',
 'set-authority-account-owner-immutable',
 'mint-to-dst',
 'burn-src',
 'burn-checked-dst',
 'create-ata-non-transferable',
 'mint-to-ata',
 'transfer-checked-to-ata',
 'create-ata-non-transferable-again',
 'update-rate-one-member',
 'update-rate-duplicate-member',
 'update-rate-member-and-nonmember',
 'update-rate-wrong-authority',
 'update-rate-two-members',
 'rotate-rate-authority-one-member',
 'rotate-rate-authority-duplicate-member',
 'rotate-rate-authority-member-and-nonmember',
 'rotate-rate-authority-wrong-authority',
 'rotate-rate-authority-two-members',
 'update-rate-by-former-multisig',
 'update-rate-by-new-authority',
 'clear-rate-authority',
 'update-rate-after-clear',
 'rotate-rate-authority-after-clear']
    ), nti
    assert (
        [c["actual_ok"] for c in nti["cases"]] == [False,
 False, False, False, True, False, True, False, True,
 True, True, True, True, False, False, False, False,
 False, False, True, False, False, False, False, True,
 False, True, True, False, False]
    ), nti
    assert (
        [c["error_kind"] for c in nti["cases"]] == ['Custom',
 'Custom', 'Custom', 'Custom', None, 'Custom', None,
 'Custom', None, None, None, None, None, 'Custom',
 'IllegalOwner', 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'MissingRequiredSignature', 'Custom', None,
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'MissingRequiredSignature', 'Custom', None, 'Custom',
 None, None, 'Custom', 'Custom']
    ), nti
    assert (
        [c["signers"] for c in nti["cases"]] == [[], [],
 ['holder'], ['holder'], ['holder'], ['mallory'],
 ['holder'], ['holder'], [], ['holder'], ['dst_owner'],
 [], [], ['holder'], [], ['member_a'], ['member_a'],
 ['member_a', 'mallory'], ['mallory'],
 ['member_a', 'member_b'], ['member_c'], ['member_c'],
 ['member_c', 'mallory'], ['mallory'],
 ['member_b', 'member_c'], ['member_a', 'member_b'],
 ['new_rate_authority'], ['new_rate_authority'],
 ['new_rate_authority'], ['new_rate_authority']]
    ), nti
    assert (
        all(c["state_match"] and c["lamports_match"] and
            c["interest_match"] for c in nti["cases"])
    ), nti
    assert (
        all(c["unchanged"] for c in nti["cases"] if not
        c["actual_ok"])
    ), nti
    assert (
        all(nti["bytes_match"].values()) and
        len(nti["bytes_match"]) == 5
    ), nti
    assert (
        nti["supply_after"] == 1130000 and
        nti["src_amount_after"] == 990000 and
        nti["dst_amount_after"] == 100000 and
        nti["ata_amount_after"] == 40000
    ), nti
    assert (
        nti["mint_tail_hex"] ==
        nti["expected_mint_tail_hex"] and
        nti["src_tail_hex"] == nti["expected_src_tail_hex"]
        and nti["ata_tail_hex"] ==
        nti["expected_ata_tail_hex"]
    ), nti
    assert (
        nti["mint_decoded"]["supply"] == 1130000 and
        nti["mint_decoded"]["freeze_authority"] is None and
        nti["interest_decoded"]["rate_authority"] is None
        and nti["interest_decoded"]["current_rate"] == 250
    ), nti
    assert (
        nti["src_decoded"]["amount"] == 990000 and
        nti["src_decoded"]["owner"] == nti["src_owner"] and
        nti["src_decoded"]["delegate"] is None and
        nti["dst_decoded"]["amount"] == 100000 and
        nti["dst_decoded"]["owner"] == nti["dst_owner"]
    ), nti
    assert (
        nti["ata_decoded"]["amount"] == 40000 and
        nti["ata_decoded"]["owner"] == nti["ata_owner"] and
        nti["ata_decoded"]["mint"] == nti["mint"]
    ), nti
    for case in nti["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_2022_multisig_metadata_pointer(out):
    mp = out["token_2022_multisig_metadata_pointer"]
    assert (
        mp["preload"] == "agave genesis --bpf-program"
    ), mp
    assert mp["all_agree"] and mp["pre_state_match"], mp
    assert (
        mp["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), mp
    assert (
        mp["multisig_len"] == 355 and
        len(set(mp["members"])) == 3
    ), mp
    assert (
        mp["mint_len_before_metadata"] == 234 and
        mp["mint_len_max"] == 402 and
        mp["mint_len_after"] == 369 and
        mp["mint_lamports"] > 0
    ), mp
    assert (
        mp["pointer_authority_after"] is None and
        mp["metadata_address_after"] == mp["mint"] and
        mp["metadata_update_authority_after"] ==
        mp["multisig_account"]
    ), mp
    assert (
        mp["name_after"] == "Meridian Sample Token" and
        mp["symbol_after"] == "MRDZ" and
        mp["uri_after"] == "https://example.com/m.json" and
        mp["additional_after"] == []
    ), mp
    assert (
        [c["label"] for c in mp["cases"]] ==
        ['reinitialize-metadata-pointer',
         'initialize-token-metadata-unsigned-mint-authority',
         'initialize-token-metadata-wrong-mint-authority',
         'initialize-token-metadata',
         'reinitialize-token-metadata',
         'update-field-name-unsigned-authority',
         'update-field-name-wrong-authority',
         'update-field-name',
         'update-field-symbol',
         'update-field-uri',
         'update-field-custom-key',
         'update-field-custom-key-again',
         'remove-key-missing',
         'remove-key',
         'remove-key-idempotent',
         'update-pointer-one-member',
         'update-pointer-duplicate-member',
         'update-pointer-member-and-nonmember',
         'update-pointer-wrong-authority',
         'update-pointer-two-members',
         'update-pointer-clear-address-two-members',
         'update-pointer-restore-mint-two-members',
         'rotate-pointer-authority-one-member',
         'rotate-pointer-authority-duplicate-member',
         'rotate-pointer-authority-member-and-nonmember',
         'rotate-pointer-authority-wrong-authority',
         'rotate-pointer-authority-two-members',
         'update-pointer-by-former-multisig',
         'update-pointer-by-new-authority',
         'update-pointer-back-by-new-authority',
         'clear-pointer-authority',
         'update-pointer-after-clear',
         'rotate-pointer-authority-after-clear',
         'update-metadata-authority-unsigned',
         'update-metadata-authority-wrong-authority',
         'update-metadata-authority-to-new-key',
         'update-field-by-former-authority',
         'update-field-symbol-by-new-authority',
         'update-metadata-authority-to-multisig',
         'update-field-by-multisig-two-members',
         'update-metadata-authority-by-multisig-two-members',
         'update-field-by-former-new-authority']
    ), mp
    assert (
        [c["actual_ok"] for c in mp["cases"]] ==
        [False,
         False,
         False,
         True,
         False,
         False,
         False,
         True,
         True,
         True,
         True,
         True,
         False,
         True,
         True,
         False,
         False,
         False,
         False,
         True,
         True,
         True,
         False,
         False,
         False,
         False,
         True,
         False,
         True,
         True,
         True,
         False,
         False,
         False,
         False,
         True,
         False,
         True,
         True,
         False,
         False,
         False]
    ), mp
    assert (
        [c["error_kind"] for c in mp["cases"]] ==
        ['Custom',
         'MissingRequiredSignature',
         'Custom',
         None,
         'Custom',
         'MissingRequiredSignature',
         'Custom',
         None,
         None,
         None,
         None,
         None,
         'Custom',
         None,
         None,
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom',
         None,
         None,
         None,
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom',
         None,
         'Custom',
         None,
         None,
         None,
         'Custom',
         'Custom',
         'MissingRequiredSignature',
         'Custom',
         None,
         'Custom',
         None,
         None,
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom']
    ), mp
    assert (
        [c["signers"] for c in mp["cases"]] ==
        [[],
         [],
         ['mallory'],
         [],
         [],
         [],
         ['mallory'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['member_a'],
         ['member_a'],
         ['member_a', 'mallory'],
         ['mallory'],
         ['member_a', 'member_b'],
         ['member_b', 'member_c'],
         ['member_a', 'member_c'],
         ['member_c'],
         ['member_c'],
         ['member_c', 'mallory'],
         ['mallory'],
         ['member_b', 'member_c'],
         ['member_a', 'member_b'],
         ['new_pointer_authority'],
         ['new_pointer_authority'],
         ['new_pointer_authority'],
         ['new_pointer_authority'],
         ['new_pointer_authority'],
         [],
         ['mallory'],
         ['holder'],
         ['holder'],
         ['new_metadata_authority'],
         ['new_metadata_authority'],
         ['member_a', 'member_b'],
         ['member_a', 'member_b'],
         ['new_metadata_authority']]
    ), mp
    assert (
        [c["mint_len"] for c in mp["cases"]] ==
        [234,
         234,
         234,
         364,
         364,
         364,
         364,
         370,
         371,
         369,
         402,
         395,
         395,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369,
         369]
    ), mp
    assert (
        all(c["state_match"] and c["lamports_match"]
            for c in mp["cases"])
    ), mp
    assert (
        all(c["unchanged"] for c in mp["cases"] if not
        c["actual_ok"])
    ), mp
    assert (
        all(mp["bytes_match"].values()) and
        len(mp["bytes_match"]) == 3
    ), mp
    assert (
        mp["mint_decoded"]["supply"] == 0 and
        mp["mint_decoded"]["freeze_authority"] is None
    ), mp
    assert (
        mp["metadata_decoded"]["pointer_authority"] is None
        and mp["metadata_decoded"]["metadata_address"] ==
        mp["mint"] and
        mp["metadata_decoded"]["update_authority"] ==
        mp["multisig_account"] and
        mp["metadata_decoded"]["mint"] == mp["mint"] and
        mp["metadata_decoded"]["name"] ==
        "Meridian Sample Token" and
        mp["metadata_decoded"]["symbol"] == "MRDZ" and
        mp["metadata_decoded"]["uri"] ==
        "https://example.com/m.json" and
        mp["metadata_decoded"]["additional"] == []
    ), mp
    for case in mp["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case

def check_token_2022_multisig_metadata_emit(out):
    me = out["token_2022_multisig_metadata_emit"]
    assert (
        me["preload"] == "agave genesis --bpf-program"
    ), me
    assert me["all_agree"] and me["pre_state_match"], me
    assert (
        me["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), me
    assert (
        me["multisig_len"] == 355 and
        len(set(me["members"])) == 3
    ), me
    assert (
        me["mint_len_before_metadata"] == 234 and
        me["mint_len_max"] == 370 and
        me["mint_len_after"] == 370 and
        me["mint_lamports"] > 0 and
        me["plain_mint_lamports"] > 0
    ), me
    assert (
        me["mint_authority_after"] == me["holder_address"] and
        me["pointer_authority_after"] ==
        me["multisig_account"] and
        me["metadata_address_after"] == me["mint"] and
        me["metadata_update_authority_after"] ==
        me["holder_address"]
    ), me
    assert (
        me["name_after"] == "Meridian Sample Token" and
        me["symbol_after"] == "MRD" and
        me["uri_after"] == "https://example.com/mrd.json" and
        me["additional_after"] == []
    ), me
    assert (
        me["plain_mint"] not in
        (None, me["mint"], me["multisig_account"]) and
        me["external_address"] not in
        (None, me["mint"], me["plain_mint"],
         me["multisig_account"])
    ), me
    cases = me["cases"]
    assert (
        [c["label"] for c in cases] ==
        ['emit-before-metadata',
         'initialize-metadata-one-member',
         'initialize-metadata-duplicate-member',
         'initialize-metadata-member-and-nonmember',
         'initialize-metadata-two-members-unsigned-multisig',
         'initialize-metadata-three-members-unsigned-multisig',
         'initialize-metadata-member-as-mint-authority',
         'initialize-metadata-wrong-mint-authority',
         'rotate-mint-authority-one-member',
         'rotate-mint-authority-duplicate-member',
         'rotate-mint-authority-member-and-nonmember',
         'rotate-mint-authority-two-members',
         'initialize-metadata-by-former-multisig-two-members',
         'initialize-token-metadata-by-holder',
         'emit-full',
         'emit-explicit-full-range',
         'emit-end-only',
         'emit-start-only',
         'emit-name-subrange',
         'emit-empty-range',
         'emit-start-at-end',
         'emit-reversed-range',
         'emit-end-beyond-length',
         'emit-start-beyond-length',
         'emit-extra-account-ignored',
         'emit-writable-metadata',
         'emit-external-account',
         'emit-plain-mint-no-metadata',
         'emit-multisig-account',
         'emit-missing-account',
         'emit-malformed-option-tag',
         'update-field-name-by-holder',
         'emit-full-after-update']
    ), me
    assert (
        [c["actual_ok"] for c in cases] ==
        [False, False, False, False, False, False, False,
         False, False, False, False, True, False, True,
         True, True, True, True, True, True, True, True,
         True, True, True, True, False, False, False,
         False, False, True, True]
    ), me
    missing = "MissingRequiredSignature"
    assert (
        [c["error_kind"] for c in cases] ==
        ["InvalidAccountData", missing, missing, missing,
         missing, missing, "Custom", "Custom", missing,
         missing, missing, None, missing, None, None,
         None, None, None, None, None, None, None, None,
         None, None, None, "IncorrectProgramId",
         "InvalidAccountData", "InvalidAccountData",
         "NotEnoughAccountKeys", "Custom", None, None]
    ), me
    assert (
        [c["signers"] for c in cases] ==
        [[], ['member_a'], ['member_a'],
         ['member_a', 'mallory'],
         ['member_a', 'member_b'],
         ['member_a', 'member_b', 'member_c'],
         ['member_a'], ['mallory'], ['member_c'],
         ['member_c'], ['member_c', 'mallory'],
         ['member_b', 'member_c'],
         ['member_a', 'member_b'], ['holder'], [], [],
         [], [], [], [], [], [], [], [], [], [], [], [],
         [], [], [], ['holder'], []]
    ), me
    assert (
        [c["mint_len"] for c in cases] ==
        [234] * 13 + [364] * 18 + [370] * 2
    ), me
    # Emit return data: the modeled TokenMetadata value
    # slice, byte for byte; empty and out-of-range
    # slices record none.
    assert (
        [c["return_len"] for c in cases] ==
        [None] * 14 +
        [126, 126, 64, 62, 19, None, None, None, None,
         None, 126, 126] +
        [None] * 6 + [132]
    ), me
    for case in cases:
        assert case["state_match"], case
        assert case["lamports_match"], case
        assert case["return_match"], case
        assert case["return_data_base64"] == \
            case["expected_return_data_base64"], case
        if not case["actual_ok"]:
            assert case["unchanged"], case
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case
    assert (
        all(me["bytes_match"].values()) and
        len(me["bytes_match"]) == 4
    ), me
    assert (
        me["multisig_decoded"]["m"] == 2 and
        me["multisig_decoded"]["members"] == me["members"]
    ), me
    assert (
        me["mint_decoded"]["mint_authority"] ==
        me["holder_address"] and
        me["mint_decoded"]["supply"] == 0 and
        me["mint_decoded"]["freeze_authority"] is None
    ), me
    assert (
        me["metadata_decoded"]["pointer_authority"] ==
        me["multisig_account"] and
        me["metadata_decoded"]["metadata_address"] ==
        me["mint"] and
        me["metadata_decoded"]["update_authority"] ==
        me["holder_address"] and
        me["metadata_decoded"]["mint"] == me["mint"] and
        me["metadata_decoded"]["name"] ==
        "Meridian Sample Token" and
        me["metadata_decoded"]["symbol"] == "MRD" and
        me["metadata_decoded"]["uri"] ==
        "https://example.com/mrd.json" and
        me["metadata_decoded"]["additional"] == []
    ), me



def check_token_2022_multisig_cpi_guard_freeze_close(out):
    cg = out["token_2022_multisig_cpi_guard_freeze_close"]
    assert (
        cg["preload"] == "agave genesis --bpf-program"
    ), cg
    assert cg["all_agree"] and cg["pre_state_match"], cg
    assert (
        cg["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        and cg["ata_program_id"] ==
        "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL"
    ), cg
    assert (
        cg["multisig_len"] == 355 and
        len(set(cg["members"])) == 3
    ), cg
    assert (
        cg["account_len"] == 176 and cg["dst_len"] == 165
        and cg["ata_len"] == 170
        and cg["dest_ata_len_after"] == 175
    ), cg
    assert cg["src_closed"] and cg["spare_closed"], cg
    assert (
        cg["dst_amount_after"] == 123467
        and cg["supply_after"] == 547713
        and cg["dest_ata_amount_after"] == 424246
    ), cg
    assert (
        cg["cpi_dest_after"] is False
        and cg["dest_tail_hex"] == "02070000000b00010000"
        and cg["nested_closed"]
    ), cg
    assert (
        cg["mallory_lamports_after"] ==
        2 * cg["account_rent_lamports"] > 0
        and cg["wallet_lamports_after"] ==
        cg["ata_rent_lamports"] > 0
        and cg["dest_ata_rent_lamports"] >
        cg["ata_rent_lamports"]
    ), cg
    assert (
        [c["label"] for c in cg["cases"]] ==
        ['enable-guard-one-member',
         'enable-guard-duplicate-member',
         'enable-guard-member-and-nonmember',
         'enable-guard-two-members',
         'freeze-by-mallory-under-lock',
         'freeze-under-lock',
         'freeze-again-under-lock',
         'transfer-out-frozen-locked-two-members',
         'mint-to-frozen-locked',
         'approve-frozen-locked-two-members',
         'disable-guard-while-frozen-two-members',
         'enable-guard-while-frozen-two-members',
         'thaw-by-mallory-under-lock',
         'thaw-under-lock',
         'thaw-again-under-lock',
         'transfer-out-locked-two-members',
         'rotate-owner-locked-two-members',
         'set-close-authority-locked-one-member',
         'set-close-authority-locked-two-members',
         'clear-close-authority-by-owner-locked',
         'clear-close-authority-by-close-authority-locked',
         'set-close-authority-again-locked-two-members',
         'enable-guard-spare-two-members',
         'freeze-spare-under-lock',
         'close-spare-frozen-locked-one-member',
         'close-spare-frozen-locked-two-members',
         'close-spare-again-two-members',
         'close-src-nonzero-by-close-authority',
         'burn-src-locked-two-members',
         'close-src-zero-by-owner-multisig',
         'close-src-zero-by-close-authority-locked',
         'close-src-again-by-close-authority',
         'enable-guard-nested-ata-owner-unsigned',
         'reallocate-nested-ata-owner-unsigned',
         'enable-guard-destination-ata-no-space',
         'reallocate-destination-ata-wrong-owner',
         'reallocate-destination-ata',
         'reallocate-destination-ata-again',
         'enable-guard-destination-ata-by-mallory',
         'enable-guard-destination-ata',
         'recover-nested-into-guard-locked-destination',
         'recover-nested-again',
         'transfer-out-of-guard-locked-destination-ata',
         'disable-guard-destination-ata',
         'disable-guard-destination-ata-again']
    ), cg
    assert (
        [c["actual_ok"] for c in cg["cases"]] ==
        [False,
         False,
         False,
         True,
         False,
         True,
         False,
         False,
         False,
         False,
         True,
         True,
         False,
         True,
         False,
         True,
         False,
         False,
         True,
         False,
         True,
         True,
         True,
         True,
         False,
         True,
         False,
         False,
         True,
         False,
         True,
         False,
         False,
         False,
         False,
         False,
         True,
         True,
         False,
         True,
         True,
         False,
         True,
         True,
         True]
    ), cg
    assert (
        [c["error_kind"] for c in cg["cases"]] ==
        ['MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         None,
         'Custom',
         None,
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         None,
         None,
         'Custom',
         None,
         'Custom',
         None,
         'Custom',
         'MissingRequiredSignature',
         None,
         'Custom',
         None,
         None,
         None,
         None,
         'MissingRequiredSignature',
         None,
         'IncorrectProgramId',
         'Custom',
         None,
         'Custom',
         None,
         'IncorrectProgramId',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'InvalidAccountData',
         'Custom',
         None,
         None,
         'Custom',
         None,
         None,
         'IllegalOwner',
         None,
         None,
         None]
    ), cg
    assert (
        [c["signers"] for c in cg["cases"]] ==
        [['member_a'],
         ['member_a'],
         ['member_a', 'mallory'],
         ['member_a', 'member_b'],
         ['mallory'],
         ['freeze_key'],
         ['freeze_key'],
         ['member_a', 'member_b'],
         [],
         ['member_a', 'member_b'],
         ['member_b', 'member_c'],
         ['member_a', 'member_c'],
         ['mallory'],
         ['freeze_key'],
         ['freeze_key'],
         ['member_b', 'member_c'],
         ['member_a', 'member_b'],
         ['member_c'],
         ['member_a', 'member_c'],
         ['member_b', 'member_c'],
         ['close_key'],
         ['member_a', 'member_b'],
         ['member_a', 'member_b'],
         ['freeze_key'],
         ['member_a'],
         ['member_b', 'member_c'],
         ['member_a', 'member_b'],
         ['close_key'],
         ['member_a', 'member_c'],
         ['member_a', 'member_b'],
         ['close_key'],
         ['close_key'],
         ['wallet'],
         ['wallet'],
         ['wallet'],
         ['mallory'],
         ['wallet'],
         ['wallet'],
         ['mallory'],
         ['wallet'],
         ['wallet'],
         ['wallet'],
         ['wallet'],
         ['wallet'],
         ['wallet']]
    ), cg
    assert all(
        c["state_match"] and c["lamports_match"]
        for c in cg["cases"]
    ), cg
    assert all(
        c["unchanged"] for c in cg["cases"]
        if not c["actual_ok"]
    ), cg
    assert all(cg["bytes_match"].values()), cg
    assert len(cg["bytes_match"]) == 11, cg

def check_token_2022_memo_destination(out):
    md = out["token_2022_memo_destination"]
    assert (
        md["preload"] == "agave genesis --bpf-program"
    ), md
    assert md["all_agree"] and md["pre_state_match"], md
    assert (
        md["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        and md["ata_program_id"] ==
        "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL"
        and md["memo_program_id"] ==
        "MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr"
    ), md
    assert (
        md["src_len"] == 165 and md["ata_len"] == 170
        and md["dest_ata_len_after"] == 175
    ), md
    assert (
        md["src_amount_after"] == 977658
        and md["supply_after"] == 1424249
        and md["dest_ata_amount_after"] == 446591
    ), md
    assert (
        md["memo_dest_after"] is False
        and md["dest_tail_hex"] == "02070000000800010000"
        and md["nested_closed"]
    ), md
    assert (
        md["wallet_lamports_after"] ==
        md["ata_rent_lamports"] > 0
        and md["dest_ata_rent_lamports"] >
        md["ata_rent_lamports"]
        and md["src_rent_lamports"] > 0
    ), md
    assert (
        [c["label"] for c in md["cases"]] ==
        ['enable-memo-destination-ata-no-space',
          'enable-memo-nested-ata-owner-unsigned',
          'reallocate-destination-ata-wrong-owner',
          'reallocate-destination-ata',
          'reallocate-destination-ata-again',
          'enable-memo-destination-ata-by-mallory',
          'enable-memo-destination-ata',
          'enable-memo-destination-ata-again',
          'transfer-into-memo-destination-no-memo',
          'transfer-into-memo-destination-memo-after',
          'transfer-into-memo-destination-with-memo',
          'transfer-out-of-memo-destination-no-memo',
          'recover-nested-no-memo',
          'recover-nested-memo-after',
          'recover-nested-memo-not-immediate',
          'recover-nested-with-immediate-memo',
          'disable-memo-destination-ata-by-mallory',
          'disable-memo-destination-ata',
          'recover-nested-after-disable',
          'recover-nested-again',
          'transfer-into-destination-no-memo-after-disable',
          'disable-memo-destination-ata-again']
    ), md
    assert (
        [c["actual_ok"] for c in md["cases"]] ==
        [False,
          False,
          False,
          True,
          True,
          False,
          True,
          True,
          False,
          False,
          True,
          True,
          False,
          False,
          False,
          False,
          False,
          True,
          True,
          False,
          True,
          True]
    ), md
    assert (
        [c["error_kind"] for c in md["cases"]] ==
        ['InvalidAccountData',
          'MissingRequiredSignature',
          'Custom',
          None,
          None,
          'Custom',
          None,
          None,
          'Custom',
          'Custom',
          None,
          None,
          'Custom',
          'Custom',
          'Custom',
          'Custom',
          'Custom',
          None,
          None,
          'IllegalOwner',
          None,
          None]
    ), md
    # Custom 36 is the memo-required refusal: the direct
    # no-memo transfer and every RecoverNested memo
    # placement, immediate memo included, refuse with it;
    # Custom 4 is the wrong-owner refusal.
    assert (
        [c["error_code"] for c in md["cases"]] ==
        [None,
          None,
          4,
          None,
          None,
          4,
          None,
          None,
          36,
          36,
          None,
          None,
          36,
          36,
          36,
          36,
          4,
          None,
          None,
          None,
          None,
          None]
    ), md
    assert (
        [c["signers"] for c in md["cases"]] ==
        [['wallet'],
          ['wallet'],
          ['mallory'],
          ['wallet'],
          ['wallet'],
          ['mallory'],
          ['wallet'],
          ['wallet'],
          ['holder'],
          ['holder'],
          ['holder'],
          ['wallet'],
          ['wallet'],
          ['wallet'],
          ['wallet'],
          ['wallet'],
          ['mallory'],
          ['wallet'],
          ['wallet'],
          ['wallet'],
          ['holder'],
          ['wallet']]
    ), md
    assert (
        [c["instruction_count"] for c in md["cases"]] ==
        [1,
          1,
          1,
          1,
          1,
          1,
          1,
          1,
          1,
          2,
          2,
          1,
          1,
          2,
          3,
          2,
          1,
          1,
          1,
          1,
          1,
          1]
    ), md
    assert all(
        c["state_match"] and c["lamports_match"]
        for c in md["cases"]
    ), md
    assert all(
        c["unchanged"] for c in md["cases"]
        if not c["actual_ok"]
    ), md
    assert (
        len(md["bytes_match"]) == 9
        and all(md["bytes_match"].values())
    ), md
    assert (
        md["mint_decoded"]["supply"] == 1424249
        and md["mint_decoded"]["decimals"] == 6
        and md["mint_decoded"]["freeze_authority"] is None
        and md["src_decoded"]["amount"] == 977658
        and md["dest_ata_decoded"]["amount"] == 446591
    ), md


def check_token_2022_multisig_memo_transfer_fee(out):
    mt = out["token_2022_multisig_memo_transfer_fee"]
    assert (
        mt["preload"] == "agave genesis --bpf-program"
    ), mt
    assert mt["all_agree"] and mt["pre_state_match"], mt
    assert (
        mt["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        and mt["memo_program_id"] ==
        "MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr"
    ), mt
    assert (
        mt["multisig_len"] == 355
        and len(set(mt["members"])) == 3
        and mt["mint_len"] == 278
        and mt["src_len"] == 178
        and mt["account_len"] == 183
        and mt["fee_basis_points"] == 250
        and mt["fee_maximum"] == 4000
        and mt["epoch_after"] == mt["fee_epoch"]
    ), mt
    assert (
        mt["supply_after"] == 1000520
        and mt["src_amount_after"] == 729000
        and mt["src_withheld_after"] == 0
        and mt["dst_amount_after"] == 263757
        and mt["dst_withheld_after"] == 250
        and mt["fee_dst_amount_after"] == 7513
        and mt["fee_dst_withheld_after"] == 0
        and mt["mint_withheld_after"] == 0
        and mt["mint_withheld_decoded"] == 0
    ), mt
    assert (
        mt["memo_dst_after"] is False
        and mt["memo_fee_dst_after"] is False
        and mt["dst_tail_hex"] ==
        "0202000800fa000000000000000800010000"
        and mt["fee_dst_tail_hex"] ==
        "020200080000000000000000000800010000"
        and mt["src_tail_hex"] ==
        "02020008000000000000000000"
        and mt["config_authority_after"] ==
        mt["multisig_account"]
        and mt["withdraw_authority_after"] ==
        mt["multisig_account"]
    ), mt
    assert (
        [c["label"] for c in mt["cases"]] ==
        ['enable-memo-dst-one-member',
          'enable-memo-dst-duplicate-member',
          'enable-memo-dst-member-and-nonmember',
          'enable-memo-dst-wrong-authority',
          'enable-memo-dst-two-members',
          'enable-memo-fee-dst-two-members',
          'enable-memo-dst-again-other-pair',
          'transfer-checked-into-memo-fee-dst-no-memo',
          'transfer-checked-no-memo',
          'transfer-checked-memo-after',
          'transfer-checked-memo-not-immediate',
          'transfer-checked-empty-memo-capped-fee',
          'plain-transfer-no-memo',
          'plain-transfer-with-memo',
          'transfer-checked-with-fee-no-memo',
          'transfer-checked-with-fee-wrong-fee-with-memo',
          'transfer-checked-with-fee-zero-account-memo',
          'mint-to-memo-dst-no-memo',
          'transfer-out-of-memo-dst-no-memo',
          'transfer-out-exceeds-available-withheld',
          'harvest-memo-dst-withheld-to-mint-no-memo',
          'withdraw-from-mint-one-member',
          'withdraw-from-mint-to-memo-fee-dst-no-memo',
          'withdraw-src-withheld-one-member',
          'withdraw-src-withheld-to-memo-fee-dst-no-memo',
          'harvest-again-zero',
          'disable-memo-dst-one-member',
          'disable-memo-dst-two-members',
          'transfer-checked-no-memo-after-disable',
          'disable-memo-fee-dst-two-members',
          'disable-memo-dst-again-two-members']
    ), mt
    assert (
        [c["actual_ok"] for c in mt["cases"]] ==
        [False,
          False,
          False,
          False,
          True,
          True,
          True,
          False,
          False,
          False,
          False,
          True,
          False,
          False,
          False,
          False,
          True,
          True,
          True,
          False,
          True,
          False,
          True,
          False,
          True,
          True,
          False,
          True,
          True,
          True,
          True]
    ), mt
    assert (
        [c["error_kind"] for c in mt["cases"]] ==
        ['MissingRequiredSignature',
          'MissingRequiredSignature',
          'MissingRequiredSignature',
          'Custom',
          None,
          None,
          None,
          'Custom',
          'Custom',
          'Custom',
          'Custom',
          None,
          'Custom',
          'Custom',
          'Custom',
          'Custom',
          None,
          None,
          None,
          'Custom',
          None,
          'MissingRequiredSignature',
          None,
          'MissingRequiredSignature',
          None,
          None,
          'MissingRequiredSignature',
          None,
          None,
          None,
          None]
    ), mt
    # Custom 36 is the memo-required refusal (no memo,
    # memo after, memo separated, with-fee without a
    # memo, and the fee destination's direct transfer
    # in); Custom 31 is the plain transfer on a fee
    # mint, with and without a memo; Custom 32 is the
    # wrong stated fee; Custom 1 is the spend beyond
    # the available balance; Custom 4 is the wrong
    # owner. Harvesting and both withdraws into the
    # gated fee destination land with no memo.
    assert (
        [c["error_code"] for c in mt["cases"]] ==
        [None,
          None,
          None,
          4,
          None,
          None,
          None,
          36,
          36,
          36,
          36,
          None,
          31,
          31,
          36,
          32,
          None,
          None,
          None,
          1,
          None,
          None,
          None,
          None,
          None,
          None,
          None,
          None,
          None,
          None,
          None]
    ), mt
    assert (
        [c["signers"] for c in mt["cases"]] ==
        [['member_a'],
          ['member_a'],
          ['member_a', 'mallory'],
          ['mallory'],
          ['member_a', 'member_b'],
          ['member_b', 'member_c'],
          ['member_a', 'member_c'],
          ['holder'],
          ['holder'],
          ['holder'],
          ['holder'],
          ['holder'],
          ['holder'],
          ['holder'],
          ['holder'],
          ['holder'],
          ['holder'],
          [],
          ['member_a', 'member_b'],
          ['member_a', 'member_b'],
          [],
          ['member_a'],
          ['member_a', 'member_b'],
          ['member_c'],
          ['member_b', 'member_c'],
          [],
          ['member_c'],
          ['member_a', 'member_c'],
          ['holder'],
          ['member_a', 'member_b'],
          ['member_b', 'member_c']]
    ), mt
    assert (
        [c["instruction_count"] for c in mt["cases"]] ==
        [1,
          1,
          1,
          1,
          1,
          1,
          1,
          1,
          1,
          2,
          3,
          2,
          1,
          2,
          1,
          2,
          2,
          1,
          1,
          1,
          1,
          1,
          1,
          1,
          1,
          1,
          1,
          1,
          1,
          1,
          1]
    ), mt
    assert all(
        c["state_match"] and c["lamports_match"]
        for c in mt["cases"]
    ), mt
    assert all(
        c["unchanged"] for c in mt["cases"]
        if not c["actual_ok"]
    ), mt
    assert (
        len(mt["bytes_match"]) == 7
        and all(mt["bytes_match"].values())
    ), mt
    assert (
        mt["mint_decoded"]["supply"] == 1000520
        and mt["mint_decoded"]["decimals"] == 6
        and mt["mint_decoded"]["freeze_authority"] is None
        and mt["src_decoded"]["amount"] == 729000
        and mt["dst_decoded"]["amount"] == 263757
        and mt["dst_decoded"]["owner"] ==
        mt["multisig_account"]
        and mt["fee_dst_decoded"]["amount"] == 7513
        and mt["fee_dst_decoded"]["owner"] ==
        mt["multisig_account"]
    ), mt


def check_token_2022_multisig_memo_delegate_recover_nested(out):
    md = out["token_2022_multisig_memo_delegate_recover_nested"]
    assert (
        md["preload"] == "agave genesis --bpf-program"
    ), md
    assert md["all_agree"] and md["pre_state_match"], md
    assert (
        md["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        and md["ata_program_id"] ==
        "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL"
        and md["memo_program_id"] ==
        "MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr"
    ), md
    assert (
        md["multisig_len"] == 355
        and len(set(md["members"])) == 3
        and md["mint_len"] == 278
        and md["src_len"] == 178
        and md["ata_len"] == 182
        and md["dest_ata_len_after"] == 187
        and md["owner_ata_len"] == 170
        and md["fee_basis_points"] == 250
        and md["fee_maximum"] == 4000
        and md["epoch_after"] == md["fee_epoch"]
    ), md
    assert (
        md["supply_after"] == 1100010
        and md["src_amount_after"] == 700000
        and md["src_withheld_after"] == 0
        and md["delegate_after"] is False
        and md["delegated_amount_after"] == 0
        and md["dest_amount_after"] == 400010
        and md["dest_withheld_after"] == 0
        and md["mint_withheld_after"] == 0
        and md["mint_withheld_decoded"] == 0
        and md["memo_dest_after"] is False
        and md["nested_closed"]
        and md["wallet_lamports_after"] ==
        md["ata_rent_lamports"] > 0
        and md["dest_ata_rent_lamports"] >
        md["ata_rent_lamports"]
    ), md
    assert (
        md["dest_tail_hex"] ==
        "02070000000200080000000000000000000800010000"
        and md["src_tail_hex"] ==
        "02020008000000000000000000"
        and md["config_authority_after"] ==
        md["multisig_account"]
        and md["withdraw_authority_after"] ==
        md["multisig_account"]
    ), md
    assert (
        [c["label"] for c in md["cases"]] ==
        [
          'enable-memo-destination-ata-no-space',
          'reallocate-destination-ata-wrong-owner',
          'reallocate-destination-ata',
          'enable-memo-destination-ata-by-mallory',
          'enable-memo-destination-ata',
          'approve-multisig-delegate-by-mallory',
          'approve-multisig-delegate',
          'delegate-transfer-one-member-with-memo',
          'delegate-transfer-duplicate-member-with-memo',
          'delegate-transfer-member-and-nonmember-with-memo',
          'delegate-transfer-no-memo',
          'delegate-transfer-memo-after',
          'delegate-transfer-memo-not-immediate',
          'delegate-transfer-over-delegated-amount-with-memo',
          'delegate-transfer-with-memo-capped-fee',
          'delegate-transfer-with-fee-no-memo',
          'delegate-transfer-with-fee-wrong-fee-with-memo',
          'delegate-transfer-with-fee-zero-account-memo',
          'plain-delegate-transfer-with-memo',
          'delegate-transfer-exceeds-remaining-with-memo',
          'recover-nested-no-memo',
          'recover-nested-with-immediate-memo',
          'recover-nested-memo-after',
          'recover-nested-memo-not-immediate',
          'disable-memo-destination-ata-by-mallory',
          'disable-memo-destination-ata',
          'recover-nested-after-disable',
          'recover-nested-again',
          'delegate-transfer-remaining-after-disable',
          'delegate-transfer-after-exhausted-with-memo',
          'enable-memo-destination-ata-again',
          'harvest-destination-withheld-to-mint-no-memo',
          'withdraw-from-mint-one-member',
          'withdraw-from-mint-to-gated-destination-no-memo',
          'disable-memo-destination-ata-again']
    ), md
    assert (
        [c["actual_ok"] for c in md["cases"]] ==
        [
          False,
          False,
          True,
          False,
          True,
          False,
          True,
          False,
          False,
          False,
          False,
          False,
          False,
          False,
          True,
          False,
          False,
          True,
          False,
          False,
          False,
          False,
          False,
          False,
          False,
          True,
          True,
          False,
          True,
          False,
          True,
          True,
          False,
          True,
          True]
    ), md
    assert (
        [c["error_kind"] for c in md["cases"]] ==
        [
          'InvalidAccountData',
          'Custom',
          None,
          'Custom',
          None,
          'Custom',
          None,
          'MissingRequiredSignature',
          'MissingRequiredSignature',
          'MissingRequiredSignature',
          'Custom',
          'Custom',
          'Custom',
          'Custom',
          None,
          'Custom',
          'Custom',
          None,
          'Custom',
          'Custom',
          'Custom',
          'Custom',
          'Custom',
          'Custom',
          'Custom',
          None,
          None,
          'IllegalOwner',
          None,
          'Custom',
          None,
          None,
          'MissingRequiredSignature',
          None,
          None]
    ), md
    # Custom 36 is the memo-required refusal (delegate
    # transfer with no memo, a memo after, or a memo
    # separated, the with-fee delegate transfer without
    # a memo, and every RecoverNested placement);
    # Custom 31 is the plain delegate transfer with a
    # memo, Custom 32 the wrong stated fee, Custom 1
    # spending past the delegated amount, and Custom 4
    # the wrong owner and the exhausted delegate. The
    # gated harvest and withdraw land with no memo.
    assert (
        [c["error_code"] for c in md["cases"]] ==
        [
          None,
          4,
          None,
          4,
          None,
          4,
          None,
          None,
          None,
          None,
          36,
          36,
          36,
          1,
          None,
          36,
          32,
          None,
          31,
          1,
          36,
          36,
          36,
          36,
          4,
          None,
          None,
          None,
          None,
          4,
          None,
          None,
          None,
          None,
          None]
    ), md
    assert (
        [c["signers"] for c in md["cases"]] ==
        [
          ['wallet'],
          ['mallory'],
          ['wallet'],
          ['mallory'],
          ['wallet'],
          ['mallory'],
          ['holder'],
          ['member_a'],
          ['member_a'],
          ['member_a', 'mallory'],
          ['member_a', 'member_b'],
          ['member_a', 'member_b'],
          ['member_a', 'member_b'],
          ['member_a', 'member_b'],
          ['member_a', 'member_b'],
          ['member_b', 'member_c'],
          ['member_b', 'member_c'],
          ['member_b', 'member_c'],
          ['member_a', 'member_c'],
          ['member_a', 'member_c'],
          ['wallet'],
          ['wallet'],
          ['wallet'],
          ['wallet'],
          ['mallory'],
          ['wallet'],
          ['wallet'],
          ['wallet'],
          ['member_b', 'member_c'],
          ['member_a', 'member_b'],
          ['wallet'],
          [],
          ['member_a'],
          ['member_a', 'member_b'],
          ['wallet']]
    ), md
    assert (
        [c["instruction_count"] for c in md["cases"]] ==
        [
          1,
          1,
          1,
          1,
          1,
          1,
          1,
          2,
          2,
          2,
          1,
          2,
          3,
          2,
          2,
          1,
          2,
          2,
          2,
          2,
          1,
          2,
          2,
          3,
          1,
          1,
          1,
          1,
          1,
          2,
          1,
          1,
          1,
          1,
          1]
    ), md
    assert all(
        c["state_match"] and c["lamports_match"]
        for c in md["cases"]
    ), md
    assert all(
        c["unchanged"] for c in md["cases"]
        if not c["actual_ok"]
    ), md
    assert (
        len(md["bytes_match"]) == 10
        and all(md["bytes_match"].values())
    ), md
    assert (
        md["mint_decoded"]["supply"] == 1100010
        and md["mint_decoded"]["decimals"] == 6
        and md["mint_decoded"]["freeze_authority"] is None
        and md["src_decoded"]["amount"] == 700000
        and md["src_decoded"]["delegate"] is None
        and md["src_decoded"]["delegated_amount"] == 0
        and md["dest_ata_decoded"]["amount"] == 400010
        and md["dest_ata_decoded"]["owner"] == md["wallet"]
    ), md


def check_token_2022_multisig_group_member(out):
    gm = out["token_2022_multisig_group_member"]
    assert (
        gm["preload"] == "agave genesis --bpf-program"
        ), gm
    assert gm["all_agree"] and gm["pre_state_match"], gm
    assert (
        gm["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        ), gm
    assert (
        gm["multisig_len"] == 355 and
        len(set(gm["members"])) == 3
        ), gm
    assert (
        gm["mint_len_before_group"] == 234 and
        gm["group_mint_len_after"] == 318 and
        gm["member_mint_len_after"] == 310 and
        gm["member2_mint_len_after"] == 310 and
        gm["member3_mint_len_after"] == 234 and
        gm["group_mint_lamports"] > 0 and
        gm["member_mint_lamports"] > 0
        ), gm
    assert (
        gm["group_pointer_authority_after"] is None and
        gm["group_address_after"] == gm["group_mint"] and
        gm["group_update_authority_after"] ==
        gm["multisig_account"] and
        gm["group_size_after"] == 2 and
        gm["group_max_size_after"] == 3
        ), gm
    assert (
        gm["member_pointer_authority_after"] is None and
        gm["member_address_after"] == gm["member_mint"] and
        gm["member_number_after"] == 1 and
        gm["member2_pointer_authority_after"] ==
        gm["multisig_account"] and
        gm["member2_address_after"] ==
        gm["member2_mint"] and
        gm["member2_number_after"] == 2 and
        gm["member3_pointer_authority_after"] ==
        gm["multisig_account"] and
        gm["member3_address_after"] ==
        gm["member3_mint"] and
        gm["member3_number_after"] is None
        ), gm
    assert (
        [c["label"] for c in gm["cases"]] ==
        ['reinitialize-group-pointer',
        'reinitialize-group-member-pointer',
        'initialize-group-unsigned-mint-authority',
        'initialize-group-wrong-mint-authority',
        'initialize-group',
        'reinitialize-group',
        'initialize-member-unsigned-group-authority',
        'initialize-member-wrong-group-authority',
        'initialize-member',
        'reinitialize-member',
        'initialize-member2-at-cap',
        'update-max-size-unsigned-authority',
        'update-max-size-wrong-authority',
        'update-max-size-below-size',
        'update-max-size',
        'initialize-member2',
        'rotate-group-authority-unsigned',
        'rotate-group-authority-wrong-authority',
        'rotate-group-authority',
        'update-max-size-by-former-authority',
        'update-max-size-by-new-authority',
        'rotate-group-authority-back-by-new-authority',
        'rotate-group-authority-to-multisig',
        'update-max-size-by-multisig-one-member',
        'update-max-size-by-multisig-duplicate-member',
        'update-max-size-by-multisig-member-and-nonmember',
        'update-max-size-by-multisig-two-members',
        'rotate-group-authority-by-multisig-two-members',
        'initialize-member3-by-multisig-one-member',
        'initialize-member3-by-multisig-duplicate-member',
        'initialize-member3-by-multisig-member-and-nonmember',
        'initialize-member3-by-multisig-two-members',
        'update-group-pointer-one-member',
        'update-group-pointer-duplicate-member',
        'update-group-pointer-member-and-nonmember',
        'update-group-pointer-wrong-authority',
        'update-group-pointer-two-members',
        'update-group-pointer-back-two-members',
        'rotate-group-pointer-authority-one-member',
        'rotate-group-pointer-authority-duplicate-member',
        'rotate-group-pointer-authority-member-and-nonmember',
        'rotate-group-pointer-authority-wrong-authority',
        'rotate-group-pointer-authority-two-members',
        'update-group-pointer-by-former-multisig',
        'update-group-pointer-by-new-authority',
        'update-group-pointer-back-by-new-authority',
        'clear-group-pointer-authority',
        'update-group-pointer-after-clear',
        'update-member-pointer-one-member',
        'update-member-pointer-two-members',
        'update-member-pointer-back-two-members',
        'rotate-member-pointer-authority-two-members',
        'update-member-pointer-by-former-multisig',
        'clear-member-pointer-authority',
        'update-member-pointer-after-clear',
        'update-max-size-by-former-holder']
        ), gm
    assert (
        [c["actual_ok"] for c in gm["cases"]] ==
        [False,
        False,
        False,
        False,
        True,
        False,
        False,
        False,
        True,
        False,
        False,
        False,
        False,
        False,
        True,
        True,
        False,
        False,
        True,
        False,
        True,
        True,
        True,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        True,
        True,
        False,
        False,
        False,
        False,
        True,
        False,
        True,
        True,
        True,
        False,
        False,
        True,
        True,
        True,
        False,
        True,
        False,
        False]
        ), gm
    assert (
        [c["error_kind"] for c in gm["cases"]] ==
        ['Custom',
        'Custom',
        'MissingRequiredSignature',
        'Custom',
        None,
        'Custom',
        'MissingRequiredSignature',
        'Custom',
        None,
        'Custom',
        'Custom',
        'MissingRequiredSignature',
        'Custom',
        'Custom',
        None,
        None,
        'MissingRequiredSignature',
        'Custom',
        None,
        'Custom',
        None,
        None,
        None,
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'Custom',
        None,
        None,
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'Custom',
        None,
        'Custom',
        None,
        None,
        None,
        'Custom',
        'MissingRequiredSignature',
        None,
        None,
        None,
        'Custom',
        None,
        'Custom',
        'Custom']
        ), gm
    assert (
        [c["signers"] for c in gm["cases"]] ==
        [[],
        [],
        [],
        ['mallory'],
        [],
        [],
        [],
        ['mallory'],
        ['holder'],
        ['holder'],
        ['holder'],
        [],
        ['mallory'],
        ['holder'],
        ['holder'],
        ['holder'],
        [],
        ['mallory'],
        ['holder'],
        ['holder'],
        ['new_group_authority'],
        ['new_group_authority'],
        ['holder'],
        ['member_a'],
        ['member_a'],
        ['member_a', 'mallory'],
        ['member_a', 'member_b'],
        ['member_a', 'member_b'],
        ['member_a'],
        ['member_a'],
        ['member_a', 'mallory'],
        ['member_a', 'member_b'],
        ['member_a'],
        ['member_a'],
        ['member_a', 'mallory'],
        ['mallory'],
        ['member_a', 'member_b'],
        ['member_b', 'member_c'],
        ['member_c'],
        ['member_c'],
        ['member_c', 'mallory'],
        ['mallory'],
        ['member_b', 'member_c'],
        ['member_a', 'member_b'],
        ['new_pointer_authority'],
        ['new_pointer_authority'],
        ['new_pointer_authority'],
        ['new_pointer_authority'],
        ['member_a'],
        ['member_a', 'member_b'],
        ['member_a', 'member_c'],
        ['member_b', 'member_c'],
        ['member_a', 'member_b'],
        ['new_pointer_authority'],
        ['new_pointer_authority'],
        ['holder']]
        ), gm
    assert (
        [c["group_mint_len"] for c in gm["cases"]] ==
        [234,
        234,
        234,
        234,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318]
        ), gm
    assert (
        [c["member_mint_len"] for c in gm["cases"]] ==
        [234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310]
        ), gm
    assert (
        [c["member2_mint_len"] for c in gm["cases"]] ==
        [234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310,
        310]
        ), gm
    assert (
        [c["member3_mint_len"] for c in gm["cases"]] ==
        [234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234]
        ), gm
    assert (
        all(c["state_match"] and c["lamports_match"]
            for c in gm["cases"])
        ), gm
    assert (
        all(c["unchanged"] for c in gm["cases"] if not
        c["actual_ok"])
        ), gm
    assert (
        all(gm["bytes_match"].values()) and
        len(gm["bytes_match"]) == 6
        ), gm
    assert (
        gm["group_mint_decoded"]["supply"] == 0 and
        gm["group_mint_decoded"]["freeze_authority"] is None
        ), gm
    assert (
        gm["group_decoded"]["pointer_authority"] is None and
        gm["group_decoded"]["group_address"] ==
        gm["group_mint"] and
        gm["group_decoded"]["update_authority"] ==
        gm["multisig_account"] and
        gm["group_decoded"]["mint"] == gm["group_mint"] and
        gm["group_decoded"]["size"] == 2 and
        gm["group_decoded"]["max_size"] == 3 and
        gm["member_decoded"]["pointer_authority"] is None and
        gm["member_decoded"]["member_address"] ==
        gm["member_mint"] and
        gm["member_decoded"]["mint"] == gm["member_mint"] and
        gm["member_decoded"]["group"] == gm["group_mint"] and
        gm["member_decoded"]["member_number"] == 1 and
        gm["member2_decoded"]["pointer_authority"] ==
        gm["multisig_account"] and
        gm["member2_decoded"]["member_address"] ==
        gm["member2_mint"] and
        gm["member2_decoded"]["mint"] ==
        gm["member2_mint"] and
        gm["member2_decoded"]["group"] ==
        gm["group_mint"] and
        gm["member2_decoded"]["member_number"] == 2 and
        gm["member3_decoded"]["pointer_authority"] ==
        gm["multisig_account"] and
        gm["member3_decoded"]["member_address"] ==
        gm["member3_mint"] and
        gm["member3_decoded"]["mint"] is None and
        gm["member3_decoded"]["group"] is None and
        gm["member3_decoded"]["member_number"] is None
        ), gm
    for case in gm["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case

def check_token_2022_multisig_group_member_init(out):
    gm = out["token_2022_multisig_group_member_init"]
    assert (
        gm["preload"] == "agave genesis --bpf-program"
        ), gm
    assert gm["all_agree"] and gm["pre_state_match"], gm
    assert (
        gm["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        ), gm
    assert (
        gm["multisig_len"] == 355 and
        len(set(gm["members"])) == 3
        ), gm
    assert (
        gm["mint_len_before_group"] == 234 and
        gm["group_mint_len_after"] == 318 and
        gm["member_mint_len_after"] == 310 and
        gm["group_mint_lamports"] > 0 and
        gm["member_mint_lamports"] > 0
        ), gm
    assert (
        gm["external_owner"] ==
        "11111111111111111111111111111111" and
        gm["external_lamports"] > 0 and
        gm["external_address"] not in (
            gm["group_mint"], gm["member_mint"],
            gm["multisig_account"], gm["holder_address"])
        ), gm
    assert (
        gm["group_mint_authority_after"] ==
        gm["multisig_account"] and
        gm["member_mint_authority_after"] ==
        gm["multisig_account"] and
        gm["group_pointer_authority_after"] ==
        gm["holder_address"] and
        gm["group_address_after"] == gm["group_mint"] and
        gm["group_update_authority_after"] ==
        gm["holder_address"] and
        gm["group_size_after"] == 1 and
        gm["group_max_size_after"] == 3
        ), gm
    assert (
        gm["member_pointer_authority_after"] ==
        gm["holder_address"] and
        gm["member_address_after"] == gm["member_mint"] and
        gm["member_number_after"] == 1
        ), gm
    assert (
        [c["label"] for c in gm["cases"]] ==
        ['initialize-group-one-member',
        'initialize-group-duplicate-member',
        'initialize-group-member-and-nonmember',
        'initialize-group-two-members-unsigned-multisig',
        'initialize-group-three-members-unsigned-multisig',
        'initialize-group-member-as-mint-authority',
        'initialize-group-wrong-mint-authority',
        'rotate-group-mint-authority-one-member',
        'rotate-group-mint-authority-duplicate-member',
        'rotate-group-mint-authority-member-and-nonmember',
        'rotate-group-mint-authority-two-members',
        'initialize-group-by-former-multisig-two-members',
        'update-group-pointer-to-foreign-owned',
        'initialize-group-pointer-foreign-owned',
        'update-group-pointer-back',
        'reinitialize-group-by-holder',
        'rotate-group-mint-authority-back-to-multisig',
        'initialize-member-one-member',
        'initialize-member-duplicate-member',
        'initialize-member-member-and-nonmember',
        'initialize-member-two-members-unsigned-multisig',
        'initialize-member-three-members-unsigned-multisig',
        'initialize-member-member-as-mint-authority',
        'initialize-member-wrong-mint-authority',
        'rotate-member-mint-authority-one-member',
        'rotate-member-mint-authority-duplicate-member',
        'rotate-member-mint-authority-member-and-nonmember',
        'rotate-member-mint-authority-two-members',
        'initialize-member-by-former-multisig-two-members',
        'update-member-pointer-to-foreign-owned',
        'initialize-member-pointer-foreign-owned',
        'update-member-pointer-back',
        'reinitialize-member-by-holder',
        'rotate-member-mint-authority-back-to-multisig',
        'update-group-max-size-by-holder']
        ), gm
    assert (
        [c["actual_ok"] for c in gm["cases"]] ==
        [False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        True,
        False,
        True,
        True,
        True,
        False,
        True,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        False,
        True,
        False,
        True,
        True,
        True,
        False,
        True,
        True]
        ), gm
    assert (
        [c["error_kind"] for c in gm["cases"]] ==
        ['MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'Custom',
        'Custom',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        None,
        'MissingRequiredSignature',
        None,
        None,
        None,
        'Custom',
        None,
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'Custom',
        'Custom',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        None,
        'MissingRequiredSignature',
        None,
        None,
        None,
        'Custom',
        None,
        None]
        ), gm
    assert (
        [c["signers"] for c in gm["cases"]] ==
        [['member_a'],
        ['member_a'],
        ['member_a', 'mallory'],
        ['member_a', 'member_b'],
        ['member_a', 'member_b', 'member_c'],
        ['member_a'],
        ['mallory'],
        ['member_c'],
        ['member_c'],
        ['member_c', 'mallory'],
        ['member_b', 'member_c'],
        ['member_a', 'member_b'],
        ['holder'],
        ['holder'],
        ['holder'],
        ['holder'],
        ['holder'],
        ['holder', 'member_a'],
        ['holder', 'member_a'],
        ['holder', 'member_a', 'mallory'],
        ['holder', 'member_a', 'member_b'],
        ['holder', 'member_a', 'member_b', 'member_c'],
        ['holder', 'member_a'],
        ['holder', 'mallory'],
        ['member_c'],
        ['member_c'],
        ['member_c', 'mallory'],
        ['member_a', 'member_c'],
        ['holder', 'member_a', 'member_b'],
        ['holder'],
        ['holder'],
        ['holder'],
        ['holder'],
        ['holder'],
        ['holder']]
        ), gm
    assert (
        [c["group_mint_len"] for c in gm["cases"]] ==
        [234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318,
        318]
        ), gm
    assert (
        [c["member_mint_len"] for c in gm["cases"]] ==
        [234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        234,
        310,
        310,
        310,
        310,
        310]
        ), gm
    assert (
        all(c["state_match"] and c["lamports_match"]
            for c in gm["cases"]) and
        all(c["unchanged"] for c in gm["cases"]
            if not c["actual_ok"]) and
        len(gm["bytes_match"]) == 4 and
        all(gm["bytes_match"].values())
        ), gm


def check_token_2022_multisig_memo_cpi_guard(out):
    mc = out["token_2022_multisig_memo_cpi_guard"]
    assert (
        mc["preload"] == "agave genesis --bpf-program"
    ), mc
    assert mc["all_agree"] and mc["pre_state_match"], mc
    assert (
        mc["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        and mc["memo_program_id"] ==
        "MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr"
    ), mc
    assert (
        mc["multisig_len"] == 355 and
        len(set(mc["members"])) == 3
    ), mc
    assert (
        mc["account_len"] == 176 and mc["plain_len"] == 165
        and mc["ata_len"] == 170
    ), mc
    assert (
        mc["src_amount_after"] == 767977 and
        mc["dst_amount_after"] == 232419 and
        mc["supply_after"] == 1424645
    ), mc
    assert (
        mc["memo_dst_after"] is False and
        mc["cpi_dst_after"] is False and
        mc["cpi_src_after"] is True
    ), mc
    assert (
        mc["src_owner_after"] == mc["new_holder"] and
        mc["delegated_amount_after"] == 0
    ), mc
    assert (
        mc["dst_tail_hex"] == "0208000100000b00010000" and
        mc["src_tail_hex"] == "020b000100010000000000"
    ), mc
    assert (
        mc["nested_closed"] and
        mc["dest_ata_amount_after"] == 424249 and
        mc["wallet_lamports_after"] ==
        mc["ata_rent_lamports"] > 0
    ), mc
    assert (
        [c["label"] for c in mc["cases"]] ==
        ['enable-memo-one-member',
         'enable-memo-duplicate-member',
         'enable-memo-member-and-nonmember',
         'enable-memo-wrong-authority',
         'enable-memo-invalid-subdiscriminant',
         'enable-memo-two-members',
         'enable-memo-again-other-pair',
         'enable-memo-trailing-byte-two-members',
         'transfer-checked-no-memo',
         'transfer-checked-memo-after',
         'transfer-checked-memo-not-immediate',
         'transfer-checked-empty-memo',
         'transfer-plain-no-memo',
         'transfer-plain-zero-account-memo',
         'mint-to-memo-destination-no-memo',
         'transfer-out-of-memo-destination-no-memo',
         'approve-delegate',
         'delegate-transfer-no-memo',
         'delegate-transfer-with-memo',
         'disable-memo-one-member',
         'disable-memo-two-members',
         'transfer-no-memo-after-disable',
         'disable-memo-again-two-members',
         'enable-cpi-guard-destination-one-member',
         'enable-cpi-guard-invalid-subdiscriminant',
         'enable-cpi-guard-destination-two-members',
         'enable-cpi-guard-trailing-byte-two-members',
         'transfer-into-cpi-guard-destination-direct',
         'disable-cpi-guard-destination-one-member',
         'disable-cpi-guard-destination-two-members',
         'enable-cpi-guard-source-unsigned',
         'enable-cpi-guard-source-wrong-authority',
         'enable-cpi-guard-source',
         'transfer-from-cpi-guard-source-direct',
         'approve-from-cpi-guard-source-direct',
         'delegate-transfer-from-cpi-guard-source-direct',
         'burn-from-cpi-guard-source-direct',
         'rotate-owner-while-cpi-guard-locked',
         'disable-cpi-guard-source',
         'rotate-owner-after-disable',
         'enable-cpi-guard-source-by-former-owner',
         'enable-cpi-guard-source-by-new-owner',
         'enable-memo-plain-account-no-space',
         'enable-cpi-guard-plain-account-no-space',
         'enable-memo-destination-ata-no-space',
         'enable-cpi-guard-destination-ata-no-space',
         'recover-nested-cpi',
         'recover-nested-again']
    ), mc
    assert (
        [c["actual_ok"] for c in mc["cases"]] ==
        [False,
         False,
         False,
         False,
         False,
         True,
         True,
         True,
         False,
         False,
         False,
         True,
         False,
         True,
         True,
         True,
         True,
         False,
         True,
         False,
         True,
         True,
         True,
         False,
         False,
         True,
         True,
         True,
         False,
         True,
         False,
         False,
         True,
         True,
         True,
         True,
         True,
         False,
         True,
         True,
         False,
         True,
         False,
         False,
         False,
         False,
         True,
         False]
    ), mc
    assert (
        [c["error_kind"] for c in mc["cases"]] ==
        ['MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom',
         'Custom',
         None,
         None,
         None,
         'Custom',
         'Custom',
         'Custom',
         None,
         'Custom',
         None,
         None,
         None,
         None,
         'Custom',
         None,
         'MissingRequiredSignature',
         None,
         None,
         None,
         'MissingRequiredSignature',
         'Custom',
         None,
         None,
         None,
         'MissingRequiredSignature',
         None,
         'MissingRequiredSignature',
         'Custom',
         None,
         None,
         None,
         None,
         None,
         'Custom',
         None,
         None,
         'Custom',
         None,
         'InvalidAccountData',
         'InvalidAccountData',
         'InvalidAccountData',
         'InvalidAccountData',
         None,
         'IllegalOwner']
    ), mc
    assert (
        [c["signers"] for c in mc["cases"]] ==
        [['member_a'],
         ['member_a'],
         ['member_a', 'mallory'],
         ['mallory'],
         ['member_a', 'member_b'],
         ['member_a', 'member_b'],
         ['member_b', 'member_c'],
         ['member_a', 'member_c'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         [],
         ['member_a', 'member_b'],
         ['holder'],
         ['delegate'],
         ['delegate'],
         ['member_c'],
         ['member_a', 'member_c'],
         ['holder'],
         ['member_b', 'member_c'],
         ['member_a'],
         ['member_a', 'member_b'],
         ['member_a', 'member_b'],
         ['member_b', 'member_c'],
         ['holder'],
         ['member_b'],
         ['member_a', 'member_c'],
         [],
         ['mallory'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['delegate'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['new_holder'],
         ['holder'],
         ['holder'],
         ['wallet'],
         ['wallet'],
         ['wallet'],
         ['wallet']]
    ), mc
    assert (
        [c["instruction_count"] for c in mc["cases"]] ==
        [1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         2,
         3,
         2,
         1,
         2,
         1,
         1,
         1,
         1,
         2,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1,
         1]
    ), mc
    assert (
        all(c["state_match"] and c["lamports_match"]
            for c in mc["cases"])
    ), mc
    assert (
        all(c["unchanged"] for c in mc["cases"] if not
        c["actual_ok"])
    ), mc
    assert (
        all(mc["bytes_match"].values()) and
        len(mc["bytes_match"]) == 10
    ), mc
    assert (
        mc["mint_decoded"]["supply"] == 1424645 and
        mc["mint_decoded"]["freeze_authority"] is None
    ), mc
    assert (
        mc["src_decoded"]["amount"] == 767977 and
        mc["src_decoded"]["owner"] == mc["new_holder"] and
        mc["src_decoded"]["delegate"] is None and
        mc["src_decoded"]["delegated_amount"] == 0
    ), mc
    assert (
        mc["dst_decoded"]["amount"] == 232419 and
        mc["dst_decoded"]["owner"] ==
        mc["multisig_account"]
    ), mc
    for case in mc["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case

def check_token_2022_multisig_transfer_fee_lifecycle(out):
    tf = out["token_2022_multisig_transfer_fee_lifecycle"]
    assert (
        tf["preload"] == "agave genesis --bpf-program"
        ), tf
    assert tf["all_agree"] and tf["pre_state_match"], tf
    assert (
        tf["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        ), tf
    assert (
        tf["multisig_len"] == 355 and
        len(set(tf["members"])) == 3 and
        tf["mint_len"] == 278 and tf["account_len"] == 178
        ), tf
    assert (
        tf["fee_basis_points"] == 250 and
        tf["fee_maximum"] == 4000 and
        tf["epoch_after"] == tf["fee_epoch"] and
        tf["supply"] == 1000031
        ), tf
    assert (
        tf["src_amount_after"] == 640000 and
        tf["dst_amount_after"] == 244757 and
        tf["dst_withheld_after"] == 250 and
        tf["dst2_amount_after"] == 107261 and
        tf["dst2_withheld_after"] == 0 and
        tf["fee_dst_amount_after"] == 7763 and
        tf["mint_withheld_after"] == 0
        ), tf
    assert (
        tf["other_src_amount_after"] == 60000 and
        tf["other_dst_amount_after"] == 39017 and
        tf["other_dst_withheld_after"] == 1000 and
        tf["other_mint_withheld_after"] == 0
        ), tf
    assert (
        tf["config_authority_after"] ==
        tf["multisig_account"] and
        tf["withdraw_authority_after"] ==
        tf["multisig_account"]
        ), tf
    assert (
        tf["older_fee_after"] == {
            "epoch": tf["fee_epoch"], "maximum_fee": 4000,
            "basis_points": 250} and
        tf["newer_fee_after"] == {
            "epoch": tf["fee_epoch"] + 2,
            "maximum_fee": 12345, "basis_points": 10000} and
        tf["other_older_fee_after"] ==
        tf["older_fee_after"] and
        tf["other_newer_fee_after"] ==
        tf["older_fee_after"]
        ), tf
    assert (
        [c["label"] for c in tf["cases"]] == [
            "set-transfer-fee-one-member",
            "set-transfer-fee-duplicate-member",
            "set-transfer-fee-member-and-nonmember",
            "set-transfer-fee-wrong-authority",
            "set-transfer-fee-bps-over-max",
            "set-transfer-fee-two-members",
            "set-transfer-fee-overwrite-pending",
            "transfer-checked-with-fee-wrong-fee",
            "transfer-checked-with-fee-older-fee",
            "transfer-checked-older-fee-capped",
            "transfer-checked-older-fee-bps",
            "close-dst-with-withheld",
            "transfer-exceeds-available-withheld",
            "harvest-wrong-mint-source-skipped",
            "harvest-into-wrong-mint-skipped",
            "harvest-no-sources",
            "harvest-duplicate-source",
            "harvest-second-source",
            "harvest-again-zero",
            "withdraw-from-mint-one-member",
            "withdraw-from-mint-duplicate-member",
            "withdraw-from-mint-member-and-nonmember",
            "withdraw-from-mint-wrong-authority",
            "withdraw-to-wrong-mint-account",
            "withdraw-from-wrong-mint",
            "withdraw-from-mint-two-members",
            "withdraw-from-mint-again-zero",
            "transfer-checked-after-withdraw",
            "harvest-after-withdraw",
            "withdraw-from-mint-second-cycle",
            "set-transfer-fee-bps-at-max",
            "transfer-checked-older-fee-after-max-set"]
        ), tf
    assert (
        [c["actual_ok"] for c in tf["cases"]] == [
            False, False, False, False, False, True, True,
            False, True, True, True, False, False, True,
            True, True, True, True, True, False, False,
            False, False, False, False, True, True, True,
            True, True, True, True]
        ), tf
    assert (
        [c["error_kind"] for c in tf["cases"]] == [
            "MissingRequiredSignature",
            "MissingRequiredSignature",
            "MissingRequiredSignature", "Custom", "Custom",
            None, None, "Custom", None, None, None,
            "Custom", "Custom", None, None, None, None,
            None, None, "MissingRequiredSignature",
            "MissingRequiredSignature",
            "MissingRequiredSignature", "Custom", "Custom",
            "Custom", None, None, None, None, None, None,
            None]
        ), tf
    assert (
        [c["signers"] for c in tf["cases"]] == [
            ["member_a"], ["member_a"],
            ["member_a", "mallory"], ["mallory"],
            ["member_a", "member_b"],
            ["member_a", "member_b"],
            ["member_b", "member_c"], ["holder"],
            ["holder"], ["holder"], ["holder"],
            ["dst_owner"], ["dst_owner"], [], [], [], [],
            [], [], ["member_a"], ["member_a"],
            ["member_a", "mallory"], ["mallory"],
            ["member_a", "member_b"],
            ["member_a", "member_b"],
            ["member_a", "member_b"],
            ["member_a", "member_b"], ["holder"], [],
            ["member_c", "member_a"],
            ["member_a", "member_c"], ["holder"]]
        ), tf
    assert (
        [c["model"]["mint_withheld"]
         for c in tf["cases"]] ==
        [0] * 16 + [4000] + [6750] * 8
        + [0, 0, 0, 1000, 0, 0, 0]
        ), tf
    assert (
        [c["model"]["fee_dst_amount"]
         for c in tf["cases"]] ==
        [13] * 25 + [6763] * 4 + [7763] * 3
        ), tf
    assert (
        [c["model"]["dst_withheld"]
         for c in tf["cases"]] ==
        [0] * 9 + [4000] * 7 + [0] * 11 + [1000]
        + [0] * 3 + [250]
        ), tf
    assert (
        [c["model"]["dst2_withheld"]
         for c in tf["cases"]] ==
        [0] * 8 + [250, 250] + [2750] * 7 + [0] * 15
        ), tf
    assert (
        [c["model"]["newer"] for c in tf["cases"]] ==
        [[tf["fee_epoch"], 4000, 250]] * 5
        + [[tf["fee_epoch"] + 2, 9000, 500]]
        + [[tf["fee_epoch"] + 2, 6000, 300]] * 24
        + [[tf["fee_epoch"] + 2, 12345, 10000]] * 2
        ), tf
    assert (
        [c["model"]["older"] for c in tf["cases"]] ==
        [[tf["fee_epoch"], 4000, 250]] * 32
        ), tf
    for case in tf["cases"]:
        assert case["state_match"], case
        assert case["lamports_match"], case
        if not case["actual_ok"]:
            assert case["unchanged"], case
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_2022_multisig_extension_authority_rotation(out):
    ear = out[
        "token_2022_multisig_extension_authority_rotation"]
    assert (
        ear["preload"] == "agave genesis --bpf-program"
        ), ear
    assert ear["all_agree"] and ear["pre_state_match"], ear
    assert (
        ear["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        ), ear
    assert (
        ear["multisig_len"] == 355 and
        len(set(ear["members"])) == 3 and
        len(set(ear["other_members"])) == 3 and
        not set(ear["members"]) & set(ear["other_members"]) and
        ear["mint_len"] == 511 and ear["account_len"] == 178
        ), ear
    assert (
        ear["fee_basis_points"] == 250 and
        ear["fee_maximum"] == 4000 and
        ear["epoch_after"] == ear["fee_epoch"] and
        ear["supply"] == 1000020
        ), ear
    assert (
        ear["src_amount_after"] == 850000 and
        ear["dst_amount_after"] == 146257 and
        ear["dst_withheld_after"] == 250 and
        ear["fee_dst_amount_after"] == 2513 and
        ear["mint_withheld_after"] == 1000
        ), ear
    assert (
        ear["default_state_after"] == 2 and
        ear["dst_state_after"] == 2 and
        ear["current_rate_after"] == 1000
        ), ear
    # All seven authorities clear to none, permanent
    # delegate included; both pointers end at the
    # external address the rotated authorities set.
    assert (
        ear["authorities_after"] == {
            "fee_config_authority": None,
            "withdraw_authority": None,
            "permanent_delegate": None,
            "rate_authority": None,
            "metadata_pointer_authority": None,
            "group_pointer_authority": None} and
        ear["freeze_authority_after"] is None and
        ear["metadata_address_after"] ==
        ear["external_address"] and
        ear["group_address_after"] ==
        ear["external_address"]
        ), ear
    assert (
        ear["older_fee_after"] == {
            "epoch": ear["fee_epoch"], "maximum_fee": 4000,
            "basis_points": 250} and
        ear["newer_fee_after"] == {
            "epoch": ear["fee_epoch"] + 2,
            "maximum_fee": 9000, "basis_points": 500}
        ), ear
    missing = "MissingRequiredSignature"
    labels = []
    kinds = []
    signers = []
    for slug in ("fee-config", "withdraw",
                 "permanent-delegate", "freeze",
                 "interest-rate", "metadata-pointer",
                 "group-pointer"):
        labels += [
            f"rotate-{slug}-one-member",
            f"rotate-{slug}-duplicate-member",
            f"rotate-{slug}-member-and-nonmember",
            f"rotate-{slug}-wrong-authority",
            f"rotate-{slug}-unsigned-multisig-beside-"
            "one-member"]
        kinds += [missing, missing, missing, "Custom",
                  missing]
        signers += [["member_a"], ["member_a"],
                    ["member_a", "mallory"], ["mallory"],
                    ["member_a"]]
    labels += [
        "rotate-fee-config-two-members",
        "set-transfer-fee-by-former-multisig",
        "set-transfer-fee-by-new-authority",
        "clear-fee-config-authority",
        "set-transfer-fee-after-clear",
        "rotate-fee-config-back-after-clear",
        "transfer-checked-first", "harvest-first",
        "rotate-withdraw-two-members",
        "withdraw-by-former-multisig",
        "withdraw-by-other-multisig-one-member",
        "withdraw-by-former-members-beside-unsigned-"
        "other-multisig",
        "withdraw-by-other-multisig-two-members",
        "transfer-checked-second", "harvest-second",
        "clear-withdraw-authority",
        "withdraw-after-clear",
        "rotate-withdraw-back-after-clear",
        "rotate-permanent-delegate-two-members",
        "permanent-delegate-transfer-by-former-multisig",
        "permanent-delegate-transfer-by-new-authority",
        "clear-permanent-delegate-authority",
        "permanent-delegate-transfer-after-clear",
        "rotate-permanent-delegate-back-after-clear",
        "rotate-metadata-pointer-two-members",
        "update-metadata-pointer-by-former-multisig",
        "update-metadata-pointer-by-new-authority",
        "clear-metadata-pointer-authority",
        "update-metadata-pointer-after-clear",
        "rotate-metadata-pointer-back-after-clear",
        "rotate-group-pointer-two-members",
        "update-group-pointer-by-former-multisig",
        "update-group-pointer-by-new-authority",
        "clear-group-pointer-authority",
        "update-group-pointer-after-clear",
        "rotate-group-pointer-back-after-clear",
        "rotate-interest-rate-two-members",
        "update-rate-by-former-multisig",
        "update-rate-by-new-authority",
        "clear-interest-rate-authority",
        "update-rate-after-clear",
        "rotate-interest-rate-back-after-clear",
        "rotate-freeze-two-members",
        "update-default-state-by-former-multisig",
        "update-default-state-by-new-authority",
        "freeze-dst-by-new-authority",
        "clear-freeze-authority",
        "update-default-state-after-clear",
        "thaw-dst-after-clear",
        "rotate-freeze-back-after-clear"]
    kinds += (
        [None, "Custom", None, None, "Custom", "Custom"]
        + [None, None, None, "Custom", missing, missing,
           None, None, None, None, "Custom", "Custom"]
        + [None, "Custom", None, None, "Custom",
           "Custom"] * 4
        + [None, "Custom", None, None, None, "Custom",
           "Custom", "Custom"])
    signers += [
        ["member_a", "member_b"],
        ["member_a", "member_b"],
        ["new_fee_config_authority"],
        ["new_fee_config_authority"],
        ["new_fee_config_authority"],
        ["new_fee_config_authority"],
        ["holder"], [], ["member_b", "member_c"],
        ["member_a", "member_b"], ["other_member_a"],
        ["member_a", "member_b"],
        ["other_member_a", "other_member_b"],
        ["holder"], [],
        ["other_member_b", "other_member_c"],
        ["other_member_a", "other_member_b"],
        ["other_member_a", "other_member_c"],
        ["member_a", "member_c"],
        ["member_a", "member_b"],
        ["new_permanent_delegate"],
        ["new_permanent_delegate"],
        ["new_permanent_delegate"],
        ["new_permanent_delegate"],
        ["member_a", "member_b"],
        ["member_a", "member_b"],
        ["new_metadata_pointer_authority"],
        ["new_metadata_pointer_authority"],
        ["new_metadata_pointer_authority"],
        ["new_metadata_pointer_authority"],
        ["member_a", "member_b"],
        ["member_a", "member_b"],
        ["new_group_pointer_authority"],
        ["new_group_pointer_authority"],
        ["new_group_pointer_authority"],
        ["new_group_pointer_authority"],
        ["member_b", "member_c"],
        ["member_a", "member_b"],
        ["new_rate_authority"], ["new_rate_authority"],
        ["new_rate_authority"], ["new_rate_authority"],
        ["member_a", "member_c"],
        ["member_a", "member_b"],
        ["new_freeze_authority"],
        ["new_freeze_authority"],
        ["new_freeze_authority"],
        ["new_freeze_authority"],
        ["new_freeze_authority"],
        ["new_freeze_authority"]]
    assert [c["label"] for c in ear["cases"]] == labels, ear
    assert (
        [c["actual_ok"] for c in ear["cases"]] ==
        [kind is None for kind in kinds]
        ), ear
    assert (
        [c["error_kind"] for c in ear["cases"]] == kinds
        ), ear
    assert [c["signers"] for c in ear["cases"]] == signers, ear
    final_model = ear["cases"][-1]["model"]
    for key in ("fee_config_authority",
                "withdraw_authority",
                "permanent_delegate",
                "freeze_authority",
                "rate_authority",
                "metadata_pointer_authority",
                "group_pointer_authority"):
        assert final_model[key] is None, ear
    assert final_model["metadata_address"] == "external", ear
    assert final_model["group_address"] == "external", ear
    for case in ear["cases"]:
        assert case["state_match"], case
        assert case["lamports_match"], case
        assert case["interest_match"], case
        if not case["actual_ok"]:
            assert case["unchanged"], case
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def _check_multisig_mint_authority_rotation(
        leg, token_program_id, mint_len):
    is_2022 = mint_len == 234
    assert leg["preload"] == "agave genesis --bpf-program", leg
    assert leg["all_agree"] and leg["pre_state_match"], leg
    assert leg["token_program_id"] == token_program_id, leg
    assert (
        leg["multisig_len"] == 355 and leg["multisig_m"] == 2
        and leg["multisig_n"] == 3
        and len(set(leg["members"])) == 3
        and len(set(leg["other_members"])) == 3
        and not set(leg["members"]) & set(leg["other_members"])
        and leg["multisig_account"]
            != leg["other_multisig_account"]
        and leg["mint_len"] == mint_len
        and leg["account_len"] == 165), leg
    assert leg["dst_owner"] == leg["holder_account"], leg
    assert (
        leg["plain_authority_account"]
            not in leg["members"] + leg["other_members"]
        and leg["freeze_authority_account"]
            not in leg["members"] + leg["other_members"]
        and leg["plain_authority_account"]
            != leg["freeze_authority_account"]), leg
    # The chain ends cleared with the supply capped; the
    # freeze control and, on Token-2022, the
    # MetadataPointer tail never move. The cleared slot
    # is stale under SPL Token, zeroed under Token-2022.
    assert leg["mint_authority_before"] == \
        leg["multisig_account"], leg
    assert leg["mint_authority_after"] is None, leg
    assert leg["mint_authority_stale_after"] == (
        None if is_2022 else leg["other_multisig_account"]), leg
    assert leg["freeze_authority_after"] == \
        leg["freeze_authority_account"], leg
    assert leg["extension"] == (
        "metadata-pointer" if is_2022 else None), leg
    assert leg["metadata_pointer_authority_after"] == (
        leg["multisig_account"] if is_2022 else None), leg
    assert leg["metadata_address_after"] == (
        leg["mint"] if is_2022 else None), leg
    assert (
        leg["refusal_amount"] == 111111
        and leg["first_mint"] == 500000
        and leg["other_multisig_mint"] == 250000
        and leg["plain_mint"] == 60000
        and leg["rotate_back_mint"] == 40000
        and leg["supply_after"] == 850000
        and leg["dst_amount_after"] == 850000
        and leg["dst_state_after"] == 1), leg
    missing = "MissingRequiredSignature"
    assert [c["label"] for c in leg["cases"]] == [
        "mint-one-member",
        "mint-duplicate-member",
        "mint-member-and-nonmember",
        "mint-unsigned-multisig-beside-one-member",
        "mint-two-members",
        "rotate-to-other-multisig-one-member",
        "rotate-to-other-multisig-duplicate-member",
        "rotate-to-other-multisig-member-and-nonmember",
        "rotate-to-other-multisig-unsigned-multisig-"
        "beside-one-member",
        "rotate-to-other-multisig-two-members",
        "mint-by-former-multisig",
        "rotate-back-by-former-multisig",
        "mint-by-other-multisig-one-member",
        "mint-by-former-members-beside-unsigned-"
        "other-multisig",
        "mint-by-other-multisig-unsigned-beside-one-member",
        "mint-by-other-multisig-two-members",
        "rotate-to-plain-one-member",
        "rotate-to-plain-duplicate-member",
        "rotate-to-plain-member-and-nonmember",
        "rotate-to-plain-unsigned-other-multisig-"
        "beside-one-member",
        "rotate-to-plain-two-members",
        "mint-by-former-other-multisig",
        "mint-by-plain-authority-unsigned",
        "mint-by-plain-authority",
        "freeze-by-former-mint-multisig",
        "freeze-by-freeze-authority",
        "mint-to-frozen-by-plain-authority",
        "thaw-by-freeze-authority",
        "rotate-back-by-wrong-authority",
        "rotate-back-by-plain-authority-unsigned",
        "rotate-back-to-other-multisig-by-plain-authority",
        "mint-by-former-plain-authority",
        "mint-by-other-multisig-after-rotate-back",
        "clear-mint-authority-one-member",
        "clear-mint-authority-duplicate-member",
        "clear-mint-authority-member-and-nonmember",
        "clear-mint-authority-unsigned-other-multisig-"
        "beside-one-member",
        "clear-mint-authority-two-members",
        "mint-after-clear-by-other-multisig",
        "mint-after-clear-by-plain-authority",
        "set-mint-authority-after-clear-by-other-multisig",
        "set-mint-authority-after-clear-by-plain-authority",
        "freeze-after-clear-by-freeze-authority",
        "thaw-after-clear-by-freeze-authority"], leg
    assert [c["actual_ok"] for c in leg["cases"]] == [
        False, False, False, False, True,
        False, False, False, False, True,
        False, False, False, False, False, True,
        False, False, False, False, True,
        False, False, True, False, True, False, True,
        False, False, True, False, True,
        False, False, False, False, True,
        False, False, False, False, True, True], leg
    assert [c["error_kind"] for c in leg["cases"]] == [
        missing, missing, missing, missing, None,
        missing, missing, missing, missing, None,
        "Custom", "Custom", missing, missing, missing, None,
        missing, missing, missing, missing, None,
        "Custom", missing, None, "Custom", None,
        "Custom", None, "Custom", missing, None,
        "Custom", None, missing, missing, missing, missing,
        None, "Custom", "Custom", "Custom", "Custom",
        None, None], leg
    assert [c["signers"] for c in leg["cases"]] == [
        ["member_a"], ["member_a"], ["member_a", "mallory"],
        ["member_a"], ["member_a", "member_b"],
        ["member_c"], ["member_c"], ["member_c", "mallory"],
        ["member_c"], ["member_a", "member_c"],
        ["member_a", "member_b"], ["member_a", "member_b"],
        ["other_member_a"], ["member_a", "member_b"],
        ["other_member_a"],
        ["other_member_a", "other_member_b"],
        ["other_member_c"], ["other_member_c"],
        ["other_member_c", "mallory"], ["other_member_c"],
        ["other_member_a", "other_member_c"],
        ["other_member_a", "other_member_b"], [],
        ["plain_authority"], ["member_a", "member_b"],
        ["freeze_key"], ["plain_authority"], ["freeze_key"],
        ["mallory"], [], ["plain_authority"],
        ["plain_authority"],
        ["other_member_b", "other_member_c"],
        ["other_member_a"], ["other_member_a"],
        ["other_member_a", "mallory"], ["other_member_a"],
        ["other_member_a", "other_member_b"],
        ["other_member_a", "other_member_b"],
        ["plain_authority"],
        ["other_member_a", "other_member_c"],
        ["plain_authority"], ["freeze_key"],
        ["freeze_key"]], leg
    final_model = leg["cases"][-1]["model"]
    assert final_model["mint_authority"] is None, leg
    assert final_model["mint_authority_stale"] == (
        None if is_2022 else "other_multisig"), leg
    assert final_model["supply"] == 850000, leg
    assert final_model["dst_state"] == 1, leg
    assert all(leg["bytes_match"].values()), leg
    assert len(leg["bytes_match"]) == 4, leg
    assert leg["multisig_decoded"]["m"] == 2, leg
    assert leg["multisig_decoded"]["members"] == \
        leg["members"], leg
    assert leg["other_multisig_decoded"]["m"] == 2, leg
    assert leg["other_multisig_decoded"]["members"] == \
        leg["other_members"], leg
    assert leg["mint_decoded"]["supply"] == 850000, leg
    assert leg["mint_decoded"]["mint_authority"] is None, leg
    assert leg["mint_decoded"]["freeze_authority"] == \
        leg["freeze_authority_account"], leg
    assert leg["dst_decoded"]["amount"] == 850000, leg
    assert leg["dst_decoded"]["owner"] == \
        leg["holder_account"], leg
    assert leg["dst_decoded"]["state"] == 1, leg
    for case in leg["cases"]:
        assert case["state_match"], case
        assert case["lamports_match"], case
        if not case["actual_ok"]:
            assert case["unchanged"], case
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_multisig_mint_authority_rotation(out):
    _check_multisig_mint_authority_rotation(
        out["token_multisig_mint_authority_rotation"],
        "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA", 82)


def check_token_2022_multisig_mint_authority_rotation(out):
    leg = out["token_2022_multisig_mint_authority_rotation"]
    _check_multisig_mint_authority_rotation(
        leg, "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb",
        234)
    spl = out.get("token_multisig_mint_authority_rotation")
    if spl is not None:
        # The pair runs in one shard on fresh accounts.
        assert leg["multisig_account"] != \
            spl["multisig_account"], leg
        assert leg["other_multisig_account"] != \
            spl["other_multisig_account"], leg
        assert leg["mint"] != spl["mint"], leg
        assert leg["dst"] != spl["dst"], leg


def _check_multisig_clear_owner(leg, token_program_id):
    is_2022 = token_program_id == \
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    assert leg["preload"] == "agave genesis --bpf-program", leg
    assert leg["all_agree"] and leg["pre_state_match"], leg
    assert leg["token_program_id"] == token_program_id, leg
    assert (
        leg["multisig_len"] == 355 and leg["multisig_m"] == 2
        and leg["multisig_n"] == 3
        and len(set(leg["members"])) == 3
        and leg["mint_len"] == 82
        and leg["account_len"] == 165), leg
    # The owner is never cleared: every type-2-to-none
    # form is refused, and the source closes under the
    # multisig owner with its rent recovered.
    assert leg["src_owner_before"] == \
        leg["multisig_account"], leg
    assert leg["src_owner_after"] is None, leg
    assert leg["owner_never_cleared"] is True, leg
    assert leg["dst_owner"] == leg["holder_account"], leg
    assert (
        leg["delegate_account"] not in leg["members"]
        and leg["close_authority_account"]
            not in leg["members"]
        and leg["freeze_authority_account"]
            not in leg["members"]
        and len({leg["holder_account"],
                 leg["delegate_account"],
                 leg["close_authority_account"],
                 leg["freeze_authority_account"]}) == 4), leg
    assert leg["clear_owner_error_code"] == 12, leg
    assert (
        leg["refusal_amount"] == 111111
        and leg["transfer_amount"] == 123457
        and leg["approved_amount"] == 400000
        and leg["delegate_transfer_amount"] == 100001
        and leg["holder_transfer_amount"] == 23456
        and leg["burn_amount"] == 53086
        and leg["drain_amount"] == 700000
        and leg["src_amount_before"] == 1000000
        and leg["dst_amount_before"] == 7
        and leg["supply_after"] == 946921
        and leg["src_amount_after"] == 0
        and leg["dst_amount_after"] == 946921
        and leg["src_state_after"] == 1), leg
    assert leg["src_closed"] is True, leg
    assert leg["src_decoded"] is None, leg
    assert leg["rent_destination_lamports_before"] == 0, leg
    assert leg["rent_destination_lamports_delta"] == \
        leg["src_lamports_before_close"] > 0, leg
    assert leg["rent_destination_lamports_after"] == \
        leg["src_lamports_before_close"], leg
    missing = "MissingRequiredSignature"
    assert [c["label"] for c in leg["cases"]] == [
        "clear-owner-one-member",
        "clear-owner-duplicate-member",
        "clear-owner-member-and-nonmember",
        "clear-owner-unsigned-multisig-beside-one-member",
        "clear-owner-wrong-authority",
        "clear-owner-two-members",
        "clear-owner-three-members",
        "transfer-after-clear-refusal",
        "approve-delegate-after-clear-refusal",
        "delegate-transfer-after-clear-refusal",
        "set-close-authority-after-clear-refusal",
        "clear-owner-with-delegate-and-close-authority-set",
        "revoke-delegate-after-clear-refusal",
        "delegate-transfer-after-revoke",
        "freeze-by-freeze-authority",
        "clear-owner-while-frozen",
        "rotate-owner-while-frozen",
        "thaw-by-freeze-authority",
        "clear-owner-after-thaw",
        "rotate-owner-to-holder",
        "clear-owner-by-holder",
        "clear-owner-by-former-multisig",
        "transfer-by-holder-after-clear-refusal",
        "rotate-owner-back-to-multisig",
        "clear-owner-after-rotate-back",
        "clear-close-authority-by-owner-multisig",
        "clear-close-authority-by-close-authority",
        "burn-after-clear-refusals",
        "transfer-remainder-to-destination",
        "close-after-clear-refusals"], leg
    assert [c["actual_ok"] for c in leg["cases"]] == [
        False, False, False, False, False, False, False,
        True, True, True, True, False, True, False,
        True, False, False, True, False, True, False,
        False, True, True, False, False, True, True,
        True, True], leg
    assert [c["error_kind"] for c in leg["cases"]] == [
        missing, missing, missing, missing,
        "Custom", "Custom", "Custom",
        None, None, None, None, "Custom", None, "Custom",
        None, "Custom", "Custom", None, "Custom", None,
        "Custom", "Custom", None, None, "Custom",
        "Custom", None, None, None, None], leg
    # Codes pin the check order: threshold, then frozen
    # (17) and authority (4), then the none refusal (12).
    assert [c["error_code"] for c in leg["cases"]] == [
        None, None, None, None, 4, 12, 12,
        None, None, None, None, 12, None, 4,
        None, 17, 17, None, 12, None, 12, 4,
        None, None, 12, 4, None, None, None, None], leg
    assert [c["signers"] for c in leg["cases"]] == [
        ["member_a"], ["member_a"],
        ["member_a", "mallory"], ["member_a"],
        ["member_a", "member_b"],
        ["member_a", "member_b"],
        ["member_a", "member_b", "member_c"],
        ["member_a", "member_b"],
        ["member_a", "member_c"], ["delegate"],
        ["member_b", "member_c"],
        ["member_a", "member_b"],
        ["member_a", "member_b"], ["delegate"],
        ["freeze_key"], ["member_a", "member_b"],
        ["member_a", "member_b"], ["freeze_key"],
        ["member_b", "member_c"],
        ["member_a", "member_c"], ["holder"],
        ["member_a", "member_b"], ["holder"], ["holder"],
        ["member_a", "member_b"],
        ["member_a", "member_b"], ["close_key"],
        ["member_a", "member_b"],
        ["member_b", "member_c"],
        ["member_a", "member_c"]], leg
    final_model = leg["cases"][-1]["model"]
    assert final_model["src_owner"] == "multisig", leg
    assert final_model["src_state"] == 1, leg
    assert final_model["supply"] == 946921, leg
    assert final_model["src_amount"] == 0, leg
    assert final_model["dst_amount"] == 946921, leg
    assert final_model["delegate"] is None, leg
    assert final_model["delegate_stale"] == (
        None if is_2022 else "delegate"), leg
    assert final_model["close_authority"] is None, leg
    assert final_model["close_authority_stale"] == (
        None if is_2022 else "close_key"), leg
    assert final_model["src_closed"] is True, leg
    assert all(leg["bytes_match"].values()), leg
    assert len(leg["bytes_match"]) == 5, leg
    assert leg["multisig_decoded"]["m"] == 2, leg
    assert leg["multisig_decoded"]["members"] == \
        leg["members"], leg
    assert leg["mint_decoded"]["supply"] == 946921, leg
    assert leg["mint_decoded"]["decimals"] == 6, leg
    assert leg["mint_decoded"]["mint_authority"] == \
        leg["multisig_account"], leg
    assert leg["mint_decoded"]["freeze_authority"] == \
        leg["freeze_authority_account"], leg
    assert leg["dst_decoded"]["amount"] == 946921, leg
    assert leg["dst_decoded"]["owner"] == \
        leg["holder_account"], leg
    assert leg["dst_decoded"]["state"] == 1, leg
    for case in leg["cases"]:
        assert case["state_match"], case
        assert case["lamports_match"], case
        if not case["actual_ok"]:
            assert case["unchanged"], case
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_multisig_clear_owner(out):
    _check_multisig_clear_owner(
        out["token_multisig_clear_owner"],
        "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA")


def check_token_2022_multisig_clear_owner(out):
    leg = out["token_2022_multisig_clear_owner"]
    _check_multisig_clear_owner(
        leg, "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb")
    spl = out.get("token_multisig_clear_owner")
    if spl is not None:
        # The pair runs in one shard on fresh accounts,
        # and the only divergence is the stale delegate /
        # close-authority slot bytes: every label,
        # outcome, error kind and code, signer set, and
        # model field besides the stale roles is
        # identical under both programs.
        assert leg["multisig_account"] != \
            spl["multisig_account"], leg
        assert leg["mint"] != spl["mint"], leg
        assert leg["src"] != spl["src"], leg
        assert leg["dst"] != spl["dst"], leg
        for spl_case, case in zip(
                spl["cases"], leg["cases"], strict=True):
            for field in ("label", "actual_ok",
                          "error_kind", "error_code",
                          "signers"):
                assert case[field] == spl_case[field], case
            spl_model = {
                k: v for k, v in spl_case["model"].items()
                if not k.endswith("_stale")}
            model = {
                k: v for k, v in case["model"].items()
                if not k.endswith("_stale")}
            assert model == spl_model, case


def _check_multisig_clear_freeze_close(leg,
                                       token_program_id):
    is_2022 = token_program_id == \
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    assert leg["preload"] == "agave genesis --bpf-program", leg
    assert leg["all_agree"] and leg["pre_state_match"], leg
    assert leg["token_program_id"] == token_program_id, leg
    assert (
        leg["multisig_len"] == 355 and leg["multisig_m"] == 2
        and leg["multisig_n"] == 3
        and len(set(leg["members"])) == 3
        and leg["mint_len"] == 82
        and leg["account_len"] == 165), leg
    # The multisig starts as freeze authority and is
    # set as close authority; both end cleared, the
    # destination stranded frozen, the source closed
    # by its owner with its rent recovered.
    assert leg["src_owner"] == leg["holder_account"], leg
    assert leg["dst_owner"] == leg["holder_account"], leg
    assert (
        leg["holder_account"] not in leg["members"]
        and leg["mint_authority_account"]
            not in leg["members"]
        and leg["holder_account"]
            != leg["mint_authority_account"]), leg
    assert leg["freeze_authority_before"] == \
        leg["multisig_account"], leg
    assert leg["freeze_authority_after"] is None, leg
    assert leg["close_authority_set_to"] == \
        leg["multisig_account"], leg
    assert leg["close_authority_after"] is None, leg
    assert leg["mint_cannot_freeze_error_code"] == 16, leg
    assert (
        leg["refusal_amount"] == 111111
        and leg["transfer_amount"] == 123457
        and leg["mint_amount_after_clears"] == 40000
        and leg["burn_amount"] == 916543
        and leg["src_amount_before"] == 1000000
        and leg["dst_amount_before"] == 7
        and leg["supply_after"] == 123464
        and leg["src_amount_after"] == 0
        and leg["dst_amount_after"] == 123464
        and leg["src_state_after"] == 1
        and leg["dst_state_after"] == 2), leg
    assert leg["src_closed"] is True, leg
    assert leg["src_decoded"] is None, leg
    assert leg["rent_destination_lamports_before"] == 0, leg
    assert leg["rent_destination_lamports_delta"] == \
        leg["src_lamports_before_close"] > 0, leg
    assert leg["rent_destination_lamports_after"] == \
        leg["src_lamports_before_close"], leg
    missing = "MissingRequiredSignature"
    assert [c["label"] for c in leg["cases"]] == [
        "freeze-src-one-member",
        "freeze-src-two-members",
        "transfer-from-frozen-src",
        "thaw-src-one-member",
        "thaw-src-two-members",
        "transfer-after-thaw",
        "freeze-dst-two-members",
        "transfer-to-frozen-dst",
        "clear-freeze-one-member",
        "clear-freeze-duplicate-member",
        "clear-freeze-member-and-nonmember",
        "clear-freeze-unsigned-multisig-beside-one-member",
        "clear-freeze-wrong-authority",
        "clear-freeze-three-members",
        "freeze-src-after-clear",
        "thaw-dst-after-clear",
        "set-freeze-authority-after-clear",
        "clear-freeze-again",
        "set-close-authority-by-holder",
        "clear-close-one-member",
        "clear-close-duplicate-member",
        "clear-close-member-and-nonmember",
        "clear-close-unsigned-multisig-beside-one-member",
        "clear-close-wrong-authority-by-holder",
        "clear-close-three-members",
        "set-close-authority-again-by-holder",
        "clear-close-again-two-members",
        "mint-after-clears-by-mint-authority",
        "burn-remainder-by-holder",
        "close-by-former-close-multisig",
        "close-by-owner-holder"], leg
    assert [c["actual_ok"] for c in leg["cases"]] == [
        False, True, False, False, True, True, True,
        False, False, False, False, False, False, True,
        False, False, False, False, True, False, False,
        False, False, False, True, True, True, True,
        True, False, True], leg
    assert [c["error_kind"] for c in leg["cases"]] == [
        missing, None, "Custom", missing, None, None,
        None, "Custom", missing, missing, missing,
        missing, "Custom", None, "Custom", "Custom",
        "Custom", "Custom", None, missing, missing,
        missing, missing, "Custom", None, None, None,
        None, None, "Custom", None], leg
    # Codes pin the check order: threshold, then the
    # authority (4) and frozen (17) checks, and the
    # terminal freeze clear (16) after it.
    assert [c["error_code"] for c in leg["cases"]] == [
        None, None, 17, None, None, None, None, 17,
        None, None, None, None, 4, None, 16, 16, 16,
        16, None, None, None, None, None, 4, None,
        None, None, None, None, 4, None], leg
    assert [c["signers"] for c in leg["cases"]] == [
        ["member_a"], ["member_a", "member_b"],
        ["holder"], ["member_b"],
        ["member_b", "member_c"], ["holder"],
        ["member_a", "member_c"], ["holder"],
        ["member_a"], ["member_a"],
        ["member_a", "mallory"], ["member_a"],
        ["member_a", "member_b"],
        ["member_a", "member_b", "member_c"],
        ["member_a", "member_b"],
        ["member_a", "member_b"],
        ["member_a", "member_c"],
        ["member_b", "member_c"], ["holder"],
        ["member_a"], ["member_a"],
        ["member_a", "mallory"], ["member_a"],
        ["member_a", "member_b"],
        ["member_a", "member_b", "member_c"],
        ["holder"], ["member_a", "member_b"],
        ["mint_key"], ["holder"],
        ["member_a", "member_b"], ["holder"]], leg
    final_model = leg["cases"][-1]["model"]
    assert final_model["freeze_authority"] is None, leg
    assert final_model["freeze_authority_stale"] == (
        None if is_2022 else "multisig"), leg
    assert final_model["close_authority"] is None, leg
    assert final_model["close_authority_stale"] == (
        None if is_2022 else "multisig"), leg
    assert final_model["src_state"] == 1, leg
    assert final_model["dst_state"] == 2, leg
    assert final_model["supply"] == 123464, leg
    assert final_model["src_amount"] == 0, leg
    assert final_model["dst_amount"] == 123464, leg
    assert final_model["src_closed"] is True, leg
    assert all(leg["bytes_match"].values()), leg
    assert len(leg["bytes_match"]) == 5, leg
    assert leg["multisig_decoded"]["m"] == 2, leg
    assert leg["multisig_decoded"]["members"] == \
        leg["members"], leg
    assert leg["mint_decoded"]["supply"] == 123464, leg
    assert leg["mint_decoded"]["decimals"] == 6, leg
    assert leg["mint_decoded"]["mint_authority"] == \
        leg["mint_authority_account"], leg
    assert leg["mint_decoded"]["freeze_authority"] is None, \
        leg
    assert leg["dst_decoded"]["amount"] == 123464, leg
    assert leg["dst_decoded"]["owner"] == \
        leg["holder_account"], leg
    assert leg["dst_decoded"]["state"] == 2, leg
    assert leg["dst_decoded"]["close_authority"] is None, leg
    for case in leg["cases"]:
        assert case["state_match"], case
        assert case["lamports_match"], case
        if not case["actual_ok"]:
            assert case["unchanged"], case
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_token_multisig_clear_freeze_close(out):
    _check_multisig_clear_freeze_close(
        out["token_multisig_clear_freeze_close"],
        "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA")


def check_token_2022_multisig_clear_freeze_close(out):
    leg = out["token_2022_multisig_clear_freeze_close"]
    _check_multisig_clear_freeze_close(
        leg, "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb")
    spl = out.get("token_multisig_clear_freeze_close")
    if spl is not None:
        # The pair runs in one shard on fresh accounts,
        # and the only divergence is the stale freeze /
        # close COption slot bytes: every label,
        # outcome, error kind and code, signer set, and
        # model field besides the stale roles is
        # identical under both programs.
        assert leg["multisig_account"] != \
            spl["multisig_account"], leg
        assert leg["mint"] != spl["mint"], leg
        assert leg["src"] != spl["src"], leg
        assert leg["dst"] != spl["dst"], leg
        for spl_case, case in zip(
                spl["cases"], leg["cases"], strict=True):
            for field in ("label", "actual_ok",
                          "error_kind", "error_code",
                          "signers"):
                assert case[field] == spl_case[field], case
            spl_model = {
                k: v for k, v in spl_case["model"].items()
                if not k.endswith("_stale")}
            model = {
                k: v for k, v in case["model"].items()
                if not k.endswith("_stale")}
            assert model == spl_model, case


def check_token_2022_multisig_interest_scaled_ui_amount(out):
    st = out[
        "token_2022_multisig_interest_scaled_ui_amount"]
    assert (
        st["preload"] == "agave genesis --bpf-program"
    ), st
    assert st["all_agree"] and st["pre_state_match"], st
    assert (
        st["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), st
    assert (
        st["multisig_len"] == 355 and
        len(set(st["members"])) == 3
    ), st
    assert (
        st["combo_mint_len"] == 282 and
        st["interest_mint_len"] == 222 and
        st["scaled_mint_len"] == 226 and
        st["account_len"] == 165
    ), st
    assert (
        st["combo_rate_authority_before"] ==
        st["multisig_account"] and
        st["combo_multiplier_authority_before"] ==
        st["multisig_account"] and
        st["combo_rate_authority_after"] ==
        st["new_key_account"] and
        st["combo_multiplier_authority_after"] is None and
        st["combo_rate_authority_decoded"] ==
        st["new_key_account"] and
        st["combo_multiplier_authority_decoded"] is None and
        st["combo_rate_after"] == 250 and
        st["combo_rate_decoded"] == 250 and
        st["combo_multiplier_after"] == 4.0 and
        st["combo_multiplier_decoded"] == 4.0
    ), st
    assert (
        st["rate_authority_before"] ==
        st["multisig_account"] and
        st["multiplier_authority_before"] ==
        st["multisig_account"] and
        st["rate_authority_after"] is None and
        st["multiplier_authority_after"] is None and
        st["rate_authority_decoded"] is None and
        st["multiplier_authority_decoded"] is None
    ), st
    assert (
        st["initial_rate"] == 500 and
        st["updated_rate"] == 1000 and
        st["final_rate"] == 250 and
        st["initial_multiplier"] == 2.5 and
        st["scheduled_multiplier"] == 3.3 and
        st["cleared_multiplier"] == 6.25 and
        st["first_delay_seconds"] == 20 and
        st["cleared_delay_seconds"] == 20 and
        st["multiplier_after"] == 3.3 and
        st["multiplier_decoded"] == 3.3 and
        st["new_multiplier_after"] == 6.25 and
        st["new_multiplier_decoded"] == 6.25 and
        st["effective_timestamp_after"] ==
        st["cleared_effective_timestamp"] and
        st["effective_timestamp_decoded"] ==
        st["cleared_effective_timestamp"]
    ), st
    assert (
        st["clock_at_start"] <
        st["first_effective_timestamp"] <
        st["cleared_effective_timestamp"] <=
        st["clock_at_end"]
    ), st
    assert (
        [w["label"] for w in st["waits"]] == [
            "amount-to-ui-amount-scaled-after-effective",
            "amount-to-ui-amount-scaled-cleared-"
            "after-effective"]
        and [w["target_timestamp"] for w in st["waits"]] == [
            st["first_effective_timestamp"],
            st["cleared_effective_timestamp"]]
        and all(
            w["clock_before_wait"] < w["target_timestamp"]
            <= w["clock_after_wait"] for w in st["waits"])
    ), st
    by_label = {c["label"]: c for c in st["cases"]}
    assert all(
        by_label[label]["clock_before_send"] < target
        for label, target in {
            "amount-to-ui-amount-scaled-pending":
                st["first_effective_timestamp"],
            "amount-to-ui-amount-interest-pending":
                st["first_effective_timestamp"],
            "amount-to-ui-amount-scaled-cleared-pending":
                st["cleared_effective_timestamp"],
            "amount-to-ui-amount-interest-after-clear":
                st["cleared_effective_timestamp"],
        }.items()
    ), st
    assert all(
        c["clock_before_send"] >= c["wait_until"]
        for c in st["cases"] if c["wait_until"] is not None
    ), st
    assert (
        st["invalid_combination_error_code"] == 51 and
        st["not_initialized_error_code"] == 2 and
        st["invalid_scale_error_code"] == 66 and
        st["no_authority_error_code"] == 29 and
        st["authority_not_supported_error_code"] == 15
    ), st
    assert (
        st["supply_after"] == 1000007 and
        st["interest_src_amount_after"] == 899997 and
        st["interest_dst_amount_after"] == 100010 and
        st["scaled_src_amount_after"] == 899997 and
        st["scaled_dst_amount_after"] == 100010
    ), st
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["interest_match"] and c["return_match"]
        for c in st["cases"]
    ), st
    assert all(
        c["unchanged"] for c in st["cases"]
        if not c["actual_ok"]
    ), st
    assert [c["label"] for c in st["cases"]] == ['initialize-mint-combo-interest-first',
 'initialize-mint-combo-scaled-first',
 'amount-to-ui-amount-combo',
 'ui-amount-to-amount-combo',
 'initialize-account-combo',
 'update-rate-combo-one-member',
 'update-rate-combo-wrong-authority',
 'update-rate-combo-two-members',
 'update-multiplier-combo-one-member',
 'update-multiplier-combo-invalid-one-member',
 'update-multiplier-combo-invalid-two-members',
 'update-multiplier-combo-wrong-authority',
 'rotate-rate-authority-combo-two-members',
 'rotate-multiplier-authority-combo-two-members',
 'reinitialize-interest-combo',
 'reinitialize-scaled-combo',
 'initialize-mint-combo-after-reinitialize',
 'amount-to-ui-amount-interest',
 'amount-to-ui-amount-scaled',
 'ui-amount-to-amount-interest',
 'ui-amount-to-amount-scaled',
 'amount-to-ui-amount-scaled-truncated',
 'update-rate-one-member',
 'update-rate-duplicate-member',
 'update-rate-member-and-nonmember',
 'update-rate-wrong-authority',
 'update-rate-two-members',
 'schedule-multiplier-one-member',
 'schedule-multiplier-wrong-authority',
 'update-multiplier-invalid-one-member',
 'update-multiplier-invalid-two-members',
 'schedule-multiplier-two-members',
 'amount-to-ui-amount-scaled-pending',
 'amount-to-ui-amount-interest-pending',
 'transfer-plain-interest',
 'transfer-plain-scaled',
 'amount-to-ui-amount-scaled-after-effective',
 'rotate-rate-authority-one-member',
 'rotate-rate-authority-two-members',
 'update-rate-by-former-multisig',
 'update-rate-by-new-authority',
 'rotate-multiplier-authority-one-member',
 'rotate-multiplier-authority-two-members',
 'schedule-multiplier-by-former-multisig',
 'schedule-multiplier-by-new-authority',
 'clear-rate-authority-by-new-authority',
 'update-rate-after-clear',
 'clear-multiplier-authority-by-new-authority',
 'update-multiplier-after-clear',
 'rotate-multiplier-authority-after-clear',
 'amount-to-ui-amount-scaled-cleared-pending',
 'amount-to-ui-amount-interest-after-clear',
 'amount-to-ui-amount-scaled-cleared-after-effective',
 'ui-amount-to-amount-interest-after-clear'], st
    assert [c["actual_ok"] for c in st["cases"]] == [False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 True,
 False,
 True,
 True,
 True,
 True,
 True,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 True,
 True,
 True,
 True,
 True,
 True,
 False,
 True,
 False,
 True,
 False,
 True,
 False,
 True,
 True,
 False,
 True,
 False,
 False,
 True,
 True,
 True,
 True], st
    assert [c["error_kind"] for c in st["cases"]] == ['Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'UninitializedAccount',
 'UninitializedAccount',
 'UninitializedAccount',
 'UninitializedAccount',
 'UninitializedAccount',
 'UninitializedAccount',
 'UninitializedAccount',
 'InvalidAccountData',
 'InvalidAccountData',
 None,
 None,
 'Custom',
 None,
 None,
 None,
 None,
 None,
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'Custom',
 None,
 'MissingRequiredSignature',
 'Custom',
 'MissingRequiredSignature',
 'Custom',
 None,
 None,
 None,
 None,
 None,
 None,
 'MissingRequiredSignature',
 None,
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 'Custom',
 'Custom',
 None,
 None,
 None,
 None], st
    assert [c["error_code"] for c in st["cases"]] == [51,
 51,
 2,
 2,
 2,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 51,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 4,
 None,
 None,
 4,
 None,
 66,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 4,
 None,
 None,
 None,
 4,
 None,
 None,
 29,
 None,
 29,
 15,
 None,
 None,
 None,
 None], st
    assert [c["signers"] for c in st["cases"]] == [[],
 [],
 [],
 [],
 [],
 ['member_a'],
 ['mallory'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_b', 'member_c'],
 [],
 [],
 [],
 [],
 [],
 [],
 [],
 [],
 ['member_a'],
 ['member_a'],
 ['member_a', 'mallory'],
 ['mallory'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 [],
 [],
 ['holder'],
 ['holder'],
 [],
 ['member_c'],
 ['member_b', 'member_c'],
 ['member_a', 'member_b'],
 ['new_key'],
 ['member_a'],
 ['member_a', 'member_c'],
 ['member_a', 'member_b'],
 ['new_key'],
 ['new_key'],
 ['new_key'],
 ['new_key'],
 ['new_key'],
 ['new_key'],
 [],
 [],
 [],
 []], st
    assert (
        [c["return_data_hex"] for c in st["cases"]] ==
        [None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 '31',
 '322e35',
 '40420f0000000000',
 '3f420f0000000000',
 '322e323439393932',
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 '322e35',
 '31',
 None,
 None,
 '332e33',
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 '332e33',
 '31',
 '362e3235',
 '40420f0000000000']
    ), st


def check_address_lookup_table(out):
    lookup = out["address_lookup_table"]
    assert lookup["fixture_matches_pin"], lookup
    assert lookup["elf_bytes"] == 170144, lookup
    assert lookup["sbpf_version"] == 0, lookup
    assert lookup["preload"] == "agave genesis --bpf-program", lookup
    assert lookup["all_agree"] and len(lookup["cases"]) == 27, lookup
    assert (
            all(c["agree"] and c["state_match"] and c["lamports_match"] and c[
            "owner_match"] and c["cpi_match"] for c in lookup["cases"])
        ), lookup
    assert (
            [c["actual_ok"] for c in lookup["cases"]] == [False, True, True, False,
            False, False, True, True, False, False, False, True, False, False, False,
            False, False, True, False, True, False, False, True, False, False, False,
            False]
        ), lookup
    assert lookup["tie_verdict"] == "match", lookup
    assert lookup["receipt_verdict"] == "fresh", lookup
    assert lookup["readback"]["bytecode_sha256"] == lookup["pin_sha256"], lookup
    assert lookup["readback"]["upgrade_authority"] is None, lookup
    table_a = lookup["table_a"]
    assert table_a["owner"] == "AddressLookupTab1e1111111111111111111111111", table_a
    assert (
            table_a["decoded"]["addresses"] == [lookup["addresses"][n] for n in ("x",
            "y", "x")]
        ), table_a
    assert table_a["decoded"]["last_extended_slot_start_index"] == 2, table_a
    assert table_a["decoded"]["deactivation_slot"] != 18446744073709551615, table_a
    table_b = lookup["table_b"]
    assert table_b["owner"] == "AddressLookupTab1e1111111111111111111111111", table_b
    assert table_b["decoded"]["authority"] is None, table_b
    assert (
            table_b["decoded"]["addresses"] == [lookup["addresses"][n] for n in ("x",
            "y")]
        ), table_b
    for case in lookup["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_address_lookup_table_close_cap(out):
    lookup = out["address_lookup_table_close_cap"]
    assert lookup["fixture_matches_pin"], lookup
    assert lookup["elf_bytes"] == 170144, lookup
    assert lookup["sbpf_version"] == 0, lookup
    assert lookup["preload"] == "agave genesis --bpf-program", lookup
    assert lookup["setup_at_run_start"], lookup
    assert lookup["all_agree"] and len(lookup["cases"]) == 22, lookup
    assert (
            all(c["agree"] and c["state_match"] and c["lamports_match"] and c[
            "owner_match"] and c["cpi_match"] for c in lookup["cases"])
        ), lookup
    assert (
            [c["name"] for c in lookup["cases"]] == ["create_cooldown_table",
            "extend_cooldown_table", "deactivate_cooldown_table",
            "close_cooldown_immediately", "create_cap_table", "extend_cap_to_30",
            "extend_cap_to_60", "extend_cap_to_90", "extend_cap_to_120",
            "extend_cap_to_150", "extend_cap_to_180", "extend_cap_to_210",
            "extend_cap_to_240", "extend_cap_to_255", "extend_cap_crossing_255_plus_2",
            "extend_cap_to_256", "extend_cap_past_256", "extend_cap_empty_at_256",
            "close_cooldown_wrong_authority", "close_cooldown_after_cooldown",
            "close_cooldown_again_absent", "recreate_cooldown_table_stale_recent_slot"]
        ), lookup
    assert (
            [c["actual_ok"] for c in lookup["cases"]] == [True, True, True, False, True,
            True, True, True, True, True, True, True, True, True, False, True, False,
            False, False, True, False, False]
        ), lookup
    assert (
            [c["error_kind"] for c in lookup["cases"]] == [None, None, None,
            "InvalidArgument", None, None, None, None, None, None, None, None, None,
            None, "InvalidInstructionData", None, "InvalidArgument", "InvalidArgument",
            "IncorrectAuthority", None, "InvalidAccountOwner", "InvalidInstructionData"]
        ), lookup
    assert lookup["tie_verdict"] == "match", lookup
    assert lookup["receipt_verdict"] == "fresh", lookup
    assert lookup["readback"]["bytecode_sha256"] == lookup["pin_sha256"], lookup
    assert lookup["readback"]["upgrade_authority"] is None, lookup
    assert len(lookup["cap_table"]["decoded"]["addresses"]) == 256, lookup
    assert (
            lookup["cap_table"]["decoded"]["addresses"] == lookup[
            "cap_addresses_expected"]
        ), lookup
    assert lookup["cap_table"]["data_len"] == 56 + 32 * 256, lookup
    assert (
            lookup["cap_table"]["owner"]
            == "AddressLookupTab1e1111111111111111111111111"
        ), lookup
    assert (
            lookup["cooldown_table"]["decoded"] is None and lookup["cooldown_table"][
            "lamports"] == 0
        ), lookup
    assert lookup["recipient_lamports_before_close"] == 0, lookup
    assert (
            lookup["recipient_lamports_delta"] == lookup["table_lamports_before_close"]
            > 0
        ), lookup
    assert (
            lookup["cooldown_wait"]["deactivation_in_slot_hashes_after_wait"] is False
        ), lookup
    assert lookup["cooldown_wait"]["waited_seconds"] >= 0, lookup
    close_case = lookup["cases"][19]
    assert (
            close_case["name"] == "close_cooldown_after_cooldown" and close_case[
            "deactivation_in_slot_hashes"] is False
        ), lookup
    assert close_case["execution_slot"] - lookup["deactivation_slot"] >= 512, lookup
    assert lookup["cases"][3]["deactivation_in_slot_hashes"] is True, lookup
    assert lookup["cases"][21]["recent_slot_in_slot_hashes"] is False, lookup
    for case in lookup["cases"]:
        assert case["evidence"]["available"], case
        assert case["evidence"]["compute_units"] > 0, case


def check_v0_lookup_table(out):
    lookup = out["v0_lookup_table"]
    assert lookup["all_agree"], lookup
    assert lookup["program_id"] == "AddressLookupTab1e1111111111111111111111111", lookup
    assert lookup["table_owner"] == lookup["program_id"], lookup
    assert (
            [s["step"] for s in lookup["steps"]] == ["createLookupTable",
            "extendWrongAuthority", "extendLookupTable", "freezeLookupTable",
            "v0TransferCheckedAndMemo", "extendAfterFreeze"]
        ), lookup
    assert (
            [s["err"] is None for s in lookup["steps"]] == [True, False, True, True,
            True, False]
        ), lookup
    assert lookup["steps"][1]["unchanged"] and lookup["steps"][5]["unchanged"], lookup
    assert lookup["created"]["addresses"] == [], lookup
    assert lookup["created"]["data_len"] == 56, lookup
    assert lookup["extended"]["addresses"] == lookup["expected_addresses"], lookup
    assert len(lookup["expected_addresses"]) == 3, lookup
    assert lookup["extended"]["data_len"] == 56 + 32 * 3, lookup
    assert lookup["frozen"]["authority"] is None and lookup["frozen"]["active"], lookup
    assert lookup["frozen"]["addresses"] == lookup["expected_addresses"], lookup
    assert lookup["activation_slot"] > lookup["extended"]["last_extended_slot"], lookup
    assert lookup["token_bytes_match"], lookup
    assert lookup["src_amount_before"] == lookup["minted"] == 1000000, lookup
    assert lookup["dst_amount_before"] == 0, lookup
    assert lookup["src_amount_after"] == 750000, lookup
    assert lookup["dst_amount_after"] == lookup["moved"] == 250000, lookup
    assert lookup["v0_version"] == 0, lookup
    assert lookup["loaded_match"], lookup
    assert (
            lookup["loaded_addresses"]["writable"] == [lookup["src"], lookup["dst"]]
        ), lookup
    assert lookup["loaded_addresses"]["readonly"] == [lookup["mint"]], lookup
    assert lookup["out_of_range_index"] == 9, lookup
    assert lookup["out_of_range_rejected"], lookup
    assert lookup["unchanged_after_out_of_range"], lookup
    for step in lookup["steps"]:
        assert step["evidence"]["available"], step
        assert step["evidence"]["compute_units"] > 0, step


def check_v0_lookup_table_deactivate_close(out):
    lookup = out["v0_lookup_table_deactivate_close"]
    assert lookup["all_agree"], lookup
    assert lookup["program_id"] == "AddressLookupTab1e1111111111111111111111111", lookup
    assert lookup["setup_at_run_start"], lookup
    steps = lookup["steps"]
    by_name = {s["step"]: s for s in steps}
    assert (
            [s["step"] for s in steps] == ["createLookupTable",
            "extendLookupTable", "v0TransferBeforeDeactivate",
            "deactivateWrongAuthority", "deactivateLookupTable",
            "deactivateAgain", "recreateWhileDeactivated",
            "closeBeforeCooldown", "v0TransferDuringCooldown",
            "v0TransferAfterCooldown", "closeWrongAuthority",
            "closeLookupTable", "v0TransferAfterClose"]
        ), lookup
    assert (
            [s["actual_ok"] for s in steps] == [True, True, True,
            False, True, False, True, False, True, False, False,
            True, False]
        ), lookup
    assert (
            [s["error_kind"] for s in steps] == [None, None, None,
            "IncorrectAuthority", None, "InvalidArgument", None,
            "InvalidArgument", None, None, "IncorrectAuthority",
            None, None]
        ), lookup
    for step in steps:
        assert step["agree"] and step["state_match"], step
        assert step["lamports_match"] and step["owner_match"], step
        assert step["payer_lamports_delta"] == step["payer_delta_expected"], step
        if not step["expect_ok"]:
            assert step["unchanged"], step
    # Membership evidence for the SlotHashes races: create and
    # re-create recent slots already in the sysvar, the
    # before-cooldown close's deactivation slot still in it.
    assert by_name["createLookupTable"]["recent_slot_in_slot_hashes"] is True, lookup
    assert by_name["recreateWhileDeactivated"][
        "recent_slot_in_slot_hashes"] is True, lookup
    assert by_name["closeBeforeCooldown"]["deactivation_in_slot_hashes"] is True, lookup
    assert lookup["deactivation_in_hashes_before_cooldown_v0"] is True, lookup
    assert by_name["v0TransferBeforeDeactivate"]["loaded_match"], lookup
    assert by_name["v0TransferDuringCooldown"]["loaded_match"], lookup
    assert by_name["v0TransferAfterCooldown"]["rejected"], lookup
    assert by_name["v0TransferAfterCooldown"]["payer_lamports_delta"] == 0, lookup
    assert by_name["v0TransferAfterClose"]["rejected"], lookup
    assert by_name["v0TransferAfterClose"]["payer_lamports_delta"] == 0, lookup
    assert lookup["cooldown_wait"][
        "deactivation_in_slot_hashes_after_wait"] is False, lookup
    assert lookup["close_execution_slot"] - lookup["deactivation_slot"] >= 512, lookup
    assert lookup["table_lamports_before_close"] > 0, lookup
    assert (
            lookup["authority_lamports_delta_on_close"]
            == lookup["table_lamports_before_close"] - lookup["close_fee"]
        ), lookup
    assert lookup["final_table_lamports"] == 0, lookup
    assert lookup["final_table_data_len"] is None, lookup
    assert lookup["src_amount_final"] == 650000, lookup
    assert lookup["dst_amount_final"] == 350000, lookup


def check_token_2022_multisig_pausable(out):
    pa = out["token_2022_multisig_pausable"]
    assert (
        pa["preload"] == "agave genesis --bpf-program"
    ), pa
    assert pa["all_agree"] and pa["pre_state_match"], pa
    assert (
        pa["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), pa
    assert (
        pa["multisig_len"] == 355 and
        len(set(pa["members"])) == 3
    ), pa
    assert (
        pa["mint_len"] == 203 and pa["account_len"] == 170
    ), pa
    assert (
        pa["pause_authority_before"] ==
        pa["multisig_account"] and
        pa["pause_authority_after"] is None and
        pa["paused_after"] is True
    ), pa
    assert (
        pa["mint_paused_error_code"] == 67 and
        pa["mint_required_error_code"] == 31
    ), pa
    assert (
        pa["supply_after"] == 583464 and
        pa["src_amount_after"] == 359997 and
        pa["dst_amount_after"] == 223467 and
        pa["dst_state_after"] == 1
    ), pa
    assert (
        pa["spare_closed"] and
        pa["holder_lamports_delta"] ==
        pa["spare_lamports_before_close"] > 0
    ), pa
    assert (
        pa["mint_tail_hex"] ==
        "011a002100" + "00" * 32 + "01" and
        pa["src_tail_hex"] == "021b000000"
    ), pa
    assert (
        [c["label"] for c in pa["cases"]] ==
        ['transfer-plain-before-pause',
         'transfer-checked-before-pause',
         'pause-one-member',
         'pause-duplicate-member',
         'pause-member-and-nonmember',
         'pause-unsigned-multisig-beside-one-member',
         'pause-wrong-authority',
         'pause-invalid-subdiscriminant',
         'pause-two-members',
         'pause-again-three-members',
         'transfer-checked-while-paused',
         'transfer-plain-while-paused',
         'mint-to-while-paused',
         'burn-while-paused',
         'burn-checked-while-paused',
         'approve-delegate-while-paused',
         'delegate-transfer-while-paused',
         'revoke-delegate-while-paused',
         'freeze-dst-while-paused',
         'thaw-dst-while-paused',
         'close-spare-while-paused',
         'resume-one-member',
         'resume-wrong-authority',
         'resume-two-members',
         'resume-again-two-members',
         'transfer-checked-after-resume',
         'mint-to-after-resume',
         'burn-after-resume',
         'rotate-pause-authority-one-member',
         'rotate-pause-authority-two-members',
         'pause-by-former-multisig',
         'pause-by-new-pause-key',
         'clear-pause-authority-while-paused',
         'resume-after-clear',
         'rotate-pause-authority-after-clear',
         'transfer-checked-after-clear-while-paused',
         'mint-to-after-clear-while-paused',
         'burn-after-clear-while-paused']
    ), pa
    assert (
        [c["actual_ok"] for c in pa["cases"]] ==
        [False,
         True,
         False,
         False,
         False,
         False,
         False,
         False,
         True,
         True,
         False,
         False,
         False,
         False,
         False,
         True,
         False,
         True,
         True,
         True,
         True,
         False,
         False,
         True,
         True,
         True,
         True,
         True,
         False,
         True,
         False,
         True,
         True,
         False,
         False,
         False,
         False,
         False]
    ), pa
    assert (
        [c["error_kind"] for c in pa["cases"]] ==
        ['Custom',
         None,
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom',
         'Custom',
         None,
         None,
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         None,
         'Custom',
         None,
         None,
         None,
         None,
         'MissingRequiredSignature',
         'Custom',
         None,
         None,
         None,
         None,
         None,
         'MissingRequiredSignature',
         None,
         'Custom',
         None,
         None,
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom']
    ), pa
    assert (
        [c["error_code"] for c in pa["cases"]] ==
        [31,
         None,
         None,
         None,
         None,
         None,
         4,
         12,
         None,
         None,
         67,
         31,
         67,
         67,
         67,
         None,
         67,
         None,
         None,
         None,
         None,
         None,
         4,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         4,
         None,
         None,
         15,
         15,
         67,
         67,
         67]
    ), pa
    assert (
        [c["signers"] for c in pa["cases"]] ==
        [['holder'],
         ['holder'],
         ['member_a'],
         ['member_a'],
         ['member_a', 'mallory'],
         ['member_a'],
         ['member_a', 'member_b'],
         ['member_a', 'member_b'],
         ['member_a', 'member_b'],
         ['member_a', 'member_b', 'member_c'],
         ['holder'],
         ['holder'],
         ['mint_key'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['delegate'],
         ['holder'],
         ['freeze_key'],
         ['freeze_key'],
         ['holder'],
         ['member_b'],
         ['member_b', 'member_c'],
         ['member_b', 'member_c'],
         ['member_a', 'member_c'],
         ['holder'],
         ['mint_key'],
         ['holder'],
         ['member_a'],
         ['member_a', 'member_b'],
         ['member_a', 'member_c'],
         ['new_pause_key'],
         ['new_pause_key'],
         ['new_pause_key'],
         ['new_pause_key'],
         ['holder'],
         ['mint_key'],
         ['holder']]
    ), pa
    assert all(
        c["state_match"] and c["lamports_match"]
        for c in pa["cases"]
    ), pa
    assert all(
        c["unchanged"] for c in pa["cases"]
        if not c["actual_ok"]
    ), pa


def check_token_2022_multisig_pausable_transfer_fee(out):
    pt = out["token_2022_multisig_pausable_transfer_fee"]
    assert (
        pt["preload"] == "agave genesis --bpf-program"
    ), pt
    assert pt["all_agree"] and pt["pre_state_match"], pt
    assert (
        pt["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), pt
    assert (
        pt["multisig_len"] == 355 and
        len(set(pt["members"])) == 3
    ), pt
    assert (
        pt["mint_len"] == 315 and
        pt["alt_mint_len"] == 315 and
        pt["account_len"] == 182
    ), pt
    assert (
        pt["pause_authority_before"] ==
        pt["multisig_account"] and
        pt["config_authority_before"] ==
        pt["multisig_account"] and
        pt["withdraw_authority_before"] ==
        pt["multisig_account"] and
        pt["pause_authority_after"] is None and
        pt["config_authority_after"] is None and
        pt["withdraw_authority_after"] is None and
        pt["pause_authority_decoded"] is None and
        pt["config_authority_decoded"] is None and
        pt["withdraw_authority_decoded"] is None and
        pt["alt_pause_authority_decoded"] ==
        pt["multisig_account"] and
        pt["alt_config_authority_decoded"] ==
        pt["multisig_account"] and
        pt["alt_withdraw_authority_decoded"] ==
        pt["multisig_account"] and
        pt["alt_paused_decoded"] is False and
        pt["alt_supply_after"] == 0 and
        pt["paused_after"] is True and
        pt["paused_decoded"] is True and
        pt["spare_closed_after"] is True
    ), pt
    assert (
        [s["step"] for s in pt["setup"]] ==
        ['create-multisig',
         'create-mint',
         'create-alt_mint',
         'create-src',
         'create-dst',
         'create-fee_dst',
         'create-spare',
         'initialize-multisig',
         'initialize-transfer-fee-config',
         'initialize-pausable',
         'initialize-mint',
         'initialize-alt-pausable',
         'initialize-alt-transfer-fee-config',
         'initialize-alt-mint',
         'initialize-src',
         'initialize-dst',
         'initialize-fee-dst',
         'initialize-spare',
         'mint-src-amount',
         'mint-dst-amount',
         'mint-fee-dst-amount']
        and all(s["err"] is None for s in pt["setup"])
    ), pt
    assert (
        pt["mint_paused_error_code"] == 67 and
        pt["mint_required_error_code"] == 31 and
        pt["fee_mismatch_error_code"] == 32 and
        pt["owner_mismatch_error_code"] == 4 and
        pt["no_authority_error_code"] == 29 and
        pt["authority_not_supported_error_code"] == 15
    ), pt
    assert (
        pt["fee_basis_points"] == 250 and
        pt["fee_maximum"] == 4000 and
        pt["epoch_after"] == pt["fee_epoch"] and
        pt["new_fee_basis_points"] == 500 and
        pt["new_fee_maximum"] == 9000 and
        pt["new_fee_epoch"] == pt["fee_epoch"] + 2 and
        pt["rotated_fee_basis_points"] == 400 and
        pt["rotated_fee_maximum"] == 7000 and
        pt["new_authority_fee_basis_points"] == 300 and
        pt["new_authority_fee_maximum"] == 6000 and
        pt["older_fee_decoded"] ==
        [pt["fee_epoch"], 4000, 250] and
        pt["newer_fee_decoded"] ==
        [pt["new_fee_epoch"], 6000, 300] and
        pt["alt_older_fee_decoded"] ==
        [pt["fee_epoch"], 4000, 250] and
        pt["alt_newer_fee_decoded"] ==
        [pt["fee_epoch"], 4000, 250] and
        pt["mint_withheld_decoded"] == 251
    ), pt
    assert (
        pt["supply_after"] == 1000020 and
        pt["src_amount_after"] == 749997 and
        pt["src_withheld_after"] == 0 and
        pt["dst_amount_after"] == 244759 and
        pt["dst_withheld_after"] == 0 and
        pt["fee_dst_amount_after"] == 5013 and
        pt["fee_dst_withheld_after"] == 0 and
        pt["mint_withheld_after"] == 251
    ), pt
    assert (
        pt["dst_tail_hex"] ==
        "020200080000000000000000001b000000" and
        pt["fee_dst_tail_hex"] ==
        "020200080000000000000000001b000000" and
        pt["src_tail_hex"] ==
        "020200080000000000000000001b000000" and
        pt["mint_tail_hex"] ==
        "01" + "01006c00" + "00" * 64
        + struct.pack("<Q", 251).hex()
        + struct.pack(
            "<QQH", pt["fee_epoch"], 4000, 250).hex()
        + struct.pack(
            "<QQH", pt["new_fee_epoch"], 6000, 300).hex()
        + "1a002100" + "00" * 32 + "01"
        and len(pt["alt_mint_tail_hex"]) == 300
        and pt["alt_mint_tail_hex"].startswith(
            "011a002100")
        and pt["alt_mint_tail_hex"][76:84] == "01006c00"
        and pt["alt_mint_tail_hex"].endswith("fa00")
    ), pt
    assert (
        [c["label"] for c in pt["cases"]] ==
        ['get-account-data-size',
         'transfer-plain-before-pause',
         'transfer-with-fee-wrong-fee-before-pause',
         'transfer-checked-capped-fee-before-pause',
         'pause-one-member',
         'pause-duplicate-member',
         'pause-member-and-nonmember',
         'pause-unsigned-multisig-beside-one-member',
         'pause-wrong-authority',
         'pause-two-members',
         'transfer-checked-while-paused',
         'transfer-with-fee-correct-fee-while-paused',
         'transfer-with-fee-wrong-fee-while-paused',
         'transfer-plain-while-paused',
         'mint-to-while-paused',
         'burn-checked-while-paused',
         'approve-delegate-while-paused',
         'delegate-transfer-while-paused',
         'revoke-delegate-while-paused',
         'freeze-dst-while-paused',
         'thaw-dst-while-paused',
         'close-spare-while-paused',
         'harvest-dst-withheld-while-paused',
         'withdraw-from-mint-one-member-while-paused',
         'withdraw-from-mint-while-paused',
         'set-transfer-fee-one-member-while-paused',
         'set-transfer-fee-wrong-authority-while-paused',
         'set-transfer-fee-while-paused',
         'transfer-with-fee-newer-fee-stated-while-paused',
         'resume-one-member',
         'resume-two-members',
         'transfer-with-fee-newer-fee-stated-after-resume',
         'transfer-with-fee-after-resume-older-fee',
         'rotate-pause-authority-two-members',
         'pause-by-former-multisig',
         'set-transfer-fee-by-multisig-after-pause-rotate',
         'rotate-fee-config-two-members',
         'set-transfer-fee-by-former-multisig',
         'pause-by-new-authority',
         'set-transfer-fee-by-new-authority-while-paused',
         'clear-fee-config-authority-while-paused',
         'set-transfer-fee-after-clear-while-paused',
         'rotate-withdraw-two-members-while-paused',
         'withdraw-dst-withheld-by-former-multisig-while-paused',
         'withdraw-dst-withheld-by-new-authority-while-paused',
         'clear-withdraw-authority-while-paused',
         'withdraw-dst-withheld-after-clear-while-paused',
         'resume-by-new-authority',
         'transfer-checked-after-fee-clears',
         'pause-by-new-authority-again',
         'clear-pause-authority-while-paused',
         'resume-after-clear',
         'transfer-checked-after-pause-clear-while-paused',
         'harvest-withheld-after-pause-clear-while-paused']
    ), pt
    assert (
        [c["actual_ok"] for c in pt["cases"]] ==
        [True,
         False,
         False,
         True,
         False,
         False,
         False,
         False,
         False,
         True,
         False,
         False,
         False,
         False,
         False,
         False,
         True,
         False,
         True,
         True,
         True,
         True,
         True,
         False,
         True,
         False,
         False,
         True,
         False,
         False,
         True,
         False,
         True,
         True,
         False,
         True,
         True,
         False,
         True,
         True,
         True,
         False,
         True,
         False,
         True,
         True,
         False,
         True,
         True,
         True,
         True,
         False,
         False,
         True]
    ), pt
    assert (
        [c["error_kind"] for c in pt["cases"]] ==
        [None,
         'Custom',
         'Custom',
         None,
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom',
         None,
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         None,
         'Custom',
         None,
         None,
         None,
         None,
         None,
         'MissingRequiredSignature',
         None,
         'MissingRequiredSignature',
         'Custom',
         None,
         'Custom',
         'MissingRequiredSignature',
         None,
         'Custom',
         None,
         None,
         'Custom',
         None,
         None,
         'Custom',
         None,
         None,
         None,
         'Custom',
         None,
         'Custom',
         None,
         None,
         'Custom',
         None,
         None,
         None,
         None,
         'Custom',
         'Custom',
         None]
    ), pt
    assert (
        [c["error_code"] for c in pt["cases"]] ==
        [None,
         31,
         32,
         None,
         None,
         None,
         None,
         None,
         4,
         None,
         67,
         67,
         67,
         31,
         67,
         67,
         None,
         67,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         4,
         None,
         67,
         None,
         None,
         32,
         None,
         None,
         4,
         None,
         None,
         4,
         None,
         None,
         None,
         29,
         None,
         4,
         None,
         None,
         29,
         None,
         None,
         None,
         None,
         15,
         67,
         None]
    ), pt
    assert (
        [c["signers"] for c in pt["cases"]] ==
        [[],
         ['holder'],
         ['holder'],
         ['holder'],
         ['member_a'],
         ['member_a'],
         ['member_a', 'mallory'],
         ['member_a'],
         ['member_a', 'member_b'],
         ['member_a', 'member_b'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['mint_key'],
         ['holder'],
         ['holder'],
         ['delegate'],
         ['holder'],
         ['freeze_key'],
         ['freeze_key'],
         ['holder'],
         [],
         ['member_a'],
         ['member_a', 'member_b'],
         ['member_c'],
         ['member_b', 'member_c'],
         ['member_b', 'member_c'],
         ['holder'],
         ['member_b'],
         ['member_b', 'member_c'],
         ['holder'],
         ['holder'],
         ['member_a', 'member_c'],
         ['member_a', 'member_c'],
         ['member_a', 'member_b'],
         ['member_a', 'member_c'],
         ['member_a', 'member_b'],
         ['new_key'],
         ['new_key'],
         ['new_key'],
         ['new_key'],
         ['member_b', 'member_c'],
         ['member_a', 'member_b'],
         ['new_key'],
         ['new_key'],
         ['new_key'],
         ['new_key'],
         ['holder'],
         ['new_key'],
         ['new_key'],
         ['new_key'],
         ['holder'],
         []]
    ), pt
    assert (
        [c["return_data_hex"] for c in pt["cases"]] ==
        ['b600000000000000',
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None]
    ), pt
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"] for c in pt["cases"]
    ), pt
    assert all(
        c["unchanged"] for c in pt["cases"]
        if not c["actual_ok"]
    ), pt


def check_token_2022_multisig_pausable_authority(out):
    pa = out["token_2022_multisig_pausable_authority"]
    assert (
        pa["preload"] == "agave genesis --bpf-program"
    ), pa
    assert pa["all_agree"] and pa["pre_state_match"], pa
    assert (
        pa["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), pa
    assert (
        pa["multisig_len"] == 355 and
        len(set(pa["members"])) == 3 and
        len(set(pa["new_members"])) == 3 and
        not set(pa["members"]) & set(pa["new_members"])
    ), pa
    assert (
        pa["mint_len"] == 203 and pa["account_len"] == 170
    ), pa
    assert (
        pa["pause_authority_before"] ==
        pa["multisig_account"] and
        pa["pause_authority_rotated_to"] ==
        pa["new_multisig_account"] and
        pa["new_multisig_account"] !=
        pa["multisig_account"] and
        pa["pause_authority_after"] is None and
        pa["pause_authority_decoded"] is None and
        pa["paused_after"] is False and
        pa["paused_decoded"] is False
    ), pa
    assert (
        pa["mint_paused_error_code"] == 67 and
        pa["mint_required_error_code"] == 31 and
        pa["authority_not_supported_error_code"] == 15
    ), pa
    assert (
        pa["supply_after"] == 959353 and
        pa["src_amount_after"] == 809339 and
        pa["dst_amount_after"] == 150014
    ), pa
    assert (
        pa["mint_tail_hex"] ==
        "011a002100" + "00" * 32 + "00" and
        pa["src_tail_hex"] == "021b000000"
    ), pa
    assert (
        [c["label"] for c in pa["cases"]] ==
        ['transfer-checked-before-pause',
         'pause-two-members',
         'transfer-checked-while-paused',
         'rotate-while-paused-one-member',
         'rotate-while-paused-duplicate-member',
         'rotate-while-paused-member-and-nonmember',
         'rotate-while-paused-unsigned-beside-one-member',
         'rotate-while-paused-wrong-authority',
         'rotate-while-paused-two-members',
         'transfer-checked-after-rotate-while-paused',
         'resume-by-former-multisig',
         'resume-by-new-one-member',
         'resume-by-new-duplicate-member',
         'resume-by-new-member-and-nonmember',
         'resume-by-new-unsigned-beside-one-member',
         'resume-by-new-old-members',
         'resume-by-new-two-members',
         'transfer-checked-after-resume-by-new',
         'pause-by-former-multisig',
         'pause-by-new-two-members',
         'rotate-back-while-paused-two-members',
         'resume-by-new-after-rotate-back',
         'resume-by-original-two-members',
         'clear-while-unpaused-one-member',
         'clear-while-unpaused-duplicate-member',
         'clear-while-unpaused-member-and-nonmember',
         'clear-while-unpaused-unsigned-beside-one-member',
         'clear-while-unpaused-wrong-authority',
         'clear-while-unpaused-two-members',
         'pause-after-clear-while-unpaused',
         'resume-after-clear-while-unpaused',
         'rotate-after-clear-while-unpaused',
         'clear-again-after-clear',
         'transfer-checked-after-clear-while-unpaused',
         'mint-to-after-clear-while-unpaused',
         'burn-after-clear-while-unpaused',
         'transfer-plain-after-clear-while-unpaused']
    ), pa
    assert (
        [c["actual_ok"] for c in pa["cases"]] ==
        [True,
         True,
         False,
         False,
         False,
         False,
         False,
         False,
         True,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         True,
         True,
         False,
         True,
         True,
         False,
         True,
         False,
         False,
         False,
         False,
         False,
         True,
         False,
         False,
         False,
         False,
         True,
         True,
         True,
         False]
    ), pa
    assert (
        [c["error_kind"] for c in pa["cases"]] ==
        [None,
         None,
         'Custom',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom',
         None,
         'Custom',
         'Custom',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         None,
         None,
         'Custom',
         None,
         None,
         'Custom',
         None,
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom',
         None,
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         None,
         None,
         None,
         'Custom']
    ), pa
    assert (
        [c["error_code"] for c in pa["cases"]] ==
        [None,
         None,
         67,
         None,
         None,
         None,
         None,
         4,
         None,
         67,
         4,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         4,
         None,
         None,
         4,
         None,
         None,
         None,
         None,
         None,
         4,
         None,
         15,
         15,
         15,
         15,
         None,
         None,
         None,
         31]
    ), pa
    assert (
        [c["signers"] for c in pa["cases"]] ==
        [['holder'],
         ['member_a', 'member_b'],
         ['holder'],
         ['member_a'],
         ['member_a'],
         ['member_a', 'mallory'],
         ['member_a'],
         ['member_a', 'member_b'],
         ['member_a', 'member_c'],
         ['holder'],
         ['member_a', 'member_b'],
         ['member_d'],
         ['member_d'],
         ['member_d', 'mallory'],
         ['member_d'],
         ['member_a', 'member_b'],
         ['member_d', 'member_e'],
         ['holder'],
         ['member_a', 'member_c'],
         ['member_e', 'member_f'],
         ['member_d', 'member_f'],
         ['member_d', 'member_e'],
         ['member_a', 'member_b'],
         ['member_a'],
         ['member_a'],
         ['member_a', 'mallory'],
         ['member_a'],
         ['member_a', 'member_b'],
         ['member_b', 'member_c'],
         ['member_a', 'member_b'],
         ['member_a', 'member_c'],
         ['member_a', 'member_b'],
         ['member_b', 'member_c'],
         ['holder'],
         ['mint_key'],
         ['holder'],
         ['holder']]
    ), pa
    assert all(
        c["state_match"] and c["lamports_match"]
        for c in pa["cases"]
    ), pa
    assert all(
        c["unchanged"] for c in pa["cases"]
        if not c["actual_ok"]
    ), pa


def check_token_2022_multisig_memo_default_state(out):
    md = out["token_2022_multisig_memo_default_state"]
    assert (
        md["preload"] == "agave genesis --bpf-program"
    ), md
    assert md["all_agree"] and md["pre_state_match"], md
    assert (
        md["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), md
    assert (
        md["multisig_len"] == 355 and
        len(set(md["members"])) == 3
    ), md
    assert (
        md["mint_len"] == 171 and md["account_len"] == 171
    ), md
    assert (
        md["freeze_authority_account"] ==
        md["multisig_account"] and
        md["dst_owner"] == md["multisig_account"] and
        md["late_owner"] == md["multisig_account"] and
        md["default_state_before"] == 2 and
        md["default_state_after"] == 1 and
        md["default_state_decoded"] == 1 and
        md["memo_dst_after"] is False and
        md["memo_dst_decoded"] is False and
        md["memo_late_after"] is True and
        md["memo_late_decoded"] is True and
        md["src_state_after"] == 1 and
        md["dst_state_after"] == 1 and
        md["late_state_after"] == 1
    ), md
    assert (
        md["frozen_error_code"] == 17 and
        md["memo_error_code"] == 36
    ), md
    assert (
        md["supply_after"] == 1000500 and
        md["src_amount_after"] == 876537 and
        md["dst_amount_after"] == 93960 and
        md["late_amount_after"] == 30003
    ), md
    assert (
        md["mint_tail_hex"] == "010600010001" and
        md["src_tail_hex"] == "020000000000" and
        md["dst_tail_hex"] == "020800010000" and
        md["late_tail_hex"] == "020800010001"
    ), md
    assert (
        [c["label"] for c in md["cases"]] ==
        [
         'enable-memo-dst-one-member',
         'enable-memo-dst-duplicate-member',
         'enable-memo-dst-member-and-nonmember',
         'enable-memo-dst-unsigned-multisig-beside-one-member',
         'enable-memo-dst-wrong-authority',
         'enable-memo-dst-while-frozen-two-members',
         'enable-memo-dst-again-other-pair', 'mint-to-frozen-src',
         'thaw-src-one-member', 'thaw-src-two-members',
         'mint-to-thawed-src',
         'transfer-into-frozen-gated-dst-no-memo',
         'transfer-into-frozen-gated-dst-with-memo',
         'mint-to-frozen-gated-dst-no-memo', 'thaw-dst-one-member',
         'thaw-dst-duplicate-member', 'thaw-dst-member-and-nonmember',
         'thaw-dst-unsigned-multisig-beside-one-member',
         'thaw-dst-wrong-authority', 'thaw-dst-two-members',
         'transfer-into-thawed-gated-dst-no-memo',
         'transfer-into-thawed-gated-dst-with-memo',
         'mint-to-thawed-gated-dst-no-memo',
         'transfer-out-of-gated-dst-one-member',
         'transfer-out-of-gated-dst-no-memo-two-members',
         'update-default-state-one-member',
         'update-default-state-duplicate-member',
         'update-default-state-member-and-nonmember',
         'update-default-state-unsigned-multisig-beside-one-member',
         'update-default-state-wrong-authority',
         'update-default-state-two-members',
         'create-late-account-default-initialized',
         'transfer-into-late-no-memo', 'enable-memo-late-one-member',
         'enable-memo-late-two-members',
         'transfer-into-gated-late-no-memo',
         'transfer-into-gated-late-with-memo',
         'freeze-dst-two-members',
         'transfer-into-refrozen-gated-dst-with-memo',
         'disable-memo-dst-one-member-while-frozen',
         'disable-memo-dst-unsigned-multisig-beside-one-member-while-frozen',
         'disable-memo-dst-two-members-while-frozen',
         'thaw-dst-again-two-members',
         'transfer-into-dst-no-memo-after-disable',
         'disable-memo-dst-again-two-members']
    ), md
    assert (
        [c["actual_ok"] for c in md["cases"]] ==
        [
         False, False, False, False, False, True, True, False, False,
         True, True, False, False, False, False, False, False, False,
         False, True, False, True, True, False, True, False, False,
         False, False, False, True, True, True, False, True, False,
         True, True, False, False, False, True, True, True, True]
    ), md
    assert (
        [c["error_kind"] for c in md["cases"]] ==
        [
         'MissingRequiredSignature', 'MissingRequiredSignature',
         'MissingRequiredSignature', 'MissingRequiredSignature',
         'Custom', None, None, 'Custom', 'MissingRequiredSignature',
         None, None, 'Custom', 'Custom', 'Custom',
         'MissingRequiredSignature', 'MissingRequiredSignature',
         'MissingRequiredSignature', 'MissingRequiredSignature',
         'Custom', None, 'Custom', None, None,
         'MissingRequiredSignature', None, 'MissingRequiredSignature',
         'MissingRequiredSignature', 'MissingRequiredSignature',
         'MissingRequiredSignature', 'Custom', None, None, None,
         'MissingRequiredSignature', None, 'Custom', None, None,
         'Custom', 'MissingRequiredSignature',
         'MissingRequiredSignature', None, None, None, None]
    ), md
    assert (
        [c["error_code"] for c in md["cases"]] ==
        [
         None, None, None, None, 4, None, None, 17, None, None, None,
         17, 17, 17, None, None, None, None, 4, None, 36, None, None,
         None, None, None, None, None, None, 4, None, None, None, None,
         None, 36, None, None, 17, None, None, None, None, None, None]
    ), md
    assert (
        [c["signers"] for c in md["cases"]] ==
        [
         ['member_a'], ['member_a'], ['member_a', 'mallory'],
         ['member_a'], ['mallory'], ['member_a', 'member_b'],
         ['member_b', 'member_c'], ['mint_key'], ['member_a'],
         ['member_a', 'member_c'], ['mint_key'], ['holder'],
         ['holder'], ['mint_key'], ['member_b'], ['member_b'],
         ['member_b', 'mallory'], ['member_b'], ['mallory'],
         ['member_b', 'member_c'], ['holder'], ['holder'],
         ['mint_key'], ['member_a'], ['member_a', 'member_b'],
         ['member_a'], ['member_a'], ['member_a', 'mallory'],
         ['member_a'], ['mallory'], ['member_b', 'member_c'], ['late'],
         ['holder'], ['member_c'], ['member_a', 'member_c'],
         ['holder'], ['holder'], ['member_a', 'member_b'], ['holder'],
         ['member_c'], ['member_c'], ['member_b', 'member_c'],
         ['member_a', 'member_c'], ['holder'],
         ['member_a', 'member_b']]
    ), md
    assert all(
        c["state_match"] and c["lamports_match"]
        for c in md["cases"]
    ), md
    assert all(
        c["unchanged"] for c in md["cases"]
        if not c["actual_ok"]
    ), md


def check_token_2022_multisig_pausable_default_state(out):
    pd = out["token_2022_multisig_pausable_default_state"]
    assert (
        pd["preload"] == "agave genesis --bpf-program"
    ), pd
    assert pd["all_agree"] and pd["pre_state_match"], pd
    assert (
        pd["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), pd
    assert (
        pd["multisig_len"] == 355 and
        len(set(pd["members"])) == 3
    ), pd
    assert (
        pd["mint_len"] == 208 and pd["account_len"] == 170
    ), pd
    assert (
        pd["freeze_authority_before"] ==
        pd["multisig_account"] and
        pd["freeze_authority_after"] is None and
        pd["pause_authority_before"] ==
        pd["multisig_account"] and
        pd["pause_authority_after"] is None and
        pd["pause_authority_decoded"] is None and
        pd["paused_after"] is True and
        pd["paused_decoded"] is True and
        pd["default_state_before"] == 2 and
        pd["default_state_after"] == 2 and
        pd["default_state_decoded"] == 2 and
        pd["src_state_after"] == 1 and
        pd["dst_state_after"] == 2 and
        pd["spare_state_before_close"] == 2 and
        pd["late_state_before_close"] == 1
    ), pd
    assert (
        pd["frozen_error_code"] == 17 and
        pd["mint_paused_error_code"] == 67 and
        pd["mint_required_error_code"] == 31 and
        pd["mint_cannot_freeze_error_code"] == 16 and
        pd["authority_not_supported_error_code"] == 15 and
        pd["no_authority_error_code"] == 29
    ), pd
    assert (
        pd["supply_after"] == 1000000 and
        pd["src_amount_after"] == 876543 and
        pd["dst_amount_after"] == 123457 and
        pd["late_amount_after"] == 0 and
        pd["spare_closed"] is True and
        pd["late_closed"] is True and
        pd["holder_lamports_delta"] ==
        pd["spare_lamports_before_close"] +
        pd["late_lamports_before_close"]
    ), pd
    assert (
        pd["mint_tail_hex"] ==
        "0106000100021a002100" + "00" * 32 + "01" and
        pd["src_tail_hex"] == "021b000000" and
        pd["dst_tail_hex"] == "021b000000"
    ), pd
    assert (
        [c["label"] for c in pd["cases"]] ==
        ['mint-to-frozen-src',
         'thaw-src-two-members',
         'mint-to-thawed-src',
         'transfer-into-frozen-dst',
         'mint-to-frozen-dst',
         'approve-delegate-src',
         'delegate-transfer-into-frozen-dst',
         'thaw-dst-two-members',
         'transfer-checked-before-pause',
         'freeze-dst-two-members',
         'transfer-out-of-frozen-dst',
         'burn-from-frozen-dst',
         'approve-delegate-on-frozen-dst',
         'delegate-transfer-out-of-frozen-dst',
         'revoke-delegate-dst-while-frozen',
         'pause-one-member',
         'pause-duplicate-member',
         'pause-member-and-nonmember',
         'pause-unsigned-multisig-beside-one-member',
         'pause-wrong-authority',
         'pause-two-members',
         'transfer-into-frozen-dst-while-paused',
         'transfer-out-of-frozen-dst-while-paused',
         'transfer-plain-into-frozen-dst-while-paused',
         'mint-to-frozen-dst-while-paused',
         'mint-to-live-src-while-paused',
         'burn-checked-from-frozen-dst-while-paused',
         'burn-from-live-src-while-paused',
         'delegate-transfer-into-frozen-dst-while-paused',
         'thaw-dst-one-member-while-paused',
         'thaw-dst-two-members-while-paused',
         'transfer-into-thawed-dst-while-paused',
         'freeze-dst-two-members-while-paused',
         'update-default-state-one-member-while-paused',
         'update-default-state-duplicate-member-while-paused',
         'update-default-state-member-and-nonmember-while-paused',
         'update-default-state-unsigned-multisig-beside-one-member-while-paused',
         'update-default-state-wrong-authority-while-paused',
         'update-default-state-two-members-while-paused',
         'create-late-account-while-paused',
         'transfer-into-late-while-paused',
         'mint-to-late-while-paused',
         'update-default-state-back-to-frozen-while-paused',
         'resume-one-member',
         'resume-wrong-authority',
         'resume-two-members',
         'transfer-into-frozen-dst-after-resume',
         'pause-after-resume-two-members',
         'clear-freeze-one-member-while-paused',
         'clear-freeze-duplicate-member-while-paused',
         'clear-freeze-member-and-nonmember-while-paused',
         'clear-freeze-unsigned-multisig-beside-one-member-while-paused',
         'clear-freeze-wrong-authority-while-paused',
         'clear-freeze-three-members-while-paused',
         'thaw-dst-after-freeze-clear-while-paused',
         'freeze-src-after-freeze-clear-while-paused',
         'update-default-state-after-freeze-clear-while-paused',
         'set-freeze-authority-after-clear-while-paused',
         'clear-pause-one-member-while-paused',
         'clear-pause-duplicate-member-while-paused',
         'clear-pause-member-and-nonmember-while-paused',
         'clear-pause-unsigned-multisig-beside-one-member-while-paused',
         'clear-pause-wrong-authority-while-paused',
         'clear-pause-two-members-while-paused',
         'resume-after-pause-clear',
         'rotate-pause-authority-after-clear',
         'transfer-into-frozen-dst-double-stranded',
         'transfer-out-of-frozen-dst-double-stranded',
         'mint-to-frozen-dst-double-stranded',
         'burn-from-frozen-dst-double-stranded',
         'delegate-transfer-into-frozen-dst-double-stranded',
         'approve-delegate-double-stranded',
         'revoke-delegate-double-stranded',
         'close-late-empty-double-stranded',
         'close-spare-frozen-empty-double-stranded']
    ), pd
    assert (
        [c["actual_ok"] for c in pd["cases"]] ==
        [False,
         True,
         True,
         False,
         False,
         True,
         False,
         True,
         True,
         True,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         True,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         True,
         False,
         True,
         False,
         False,
         False,
         False,
         False,
         True,
         True,
         False,
         False,
         True,
         False,
         False,
         True,
         False,
         True,
         False,
         False,
         False,
         False,
         False,
         True,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         True,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         True,
         True,
         True,
         True]
    ), pd
    assert (
        [c["error_kind"] for c in pd["cases"]] ==
        ['Custom',
         None,
         None,
         'Custom',
         'Custom',
         None,
         'Custom',
         None,
         None,
         None,
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom',
         None,
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'MissingRequiredSignature',
         None,
         'Custom',
         None,
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom',
         None,
         None,
         'Custom',
         'Custom',
         None,
         'MissingRequiredSignature',
         'Custom',
         None,
         'Custom',
         None,
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom',
         None,
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom',
         None,
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         None,
         None,
         None,
         None]
    ), pd
    assert (
        [c["error_code"] for c in pd["cases"]] ==
        [17,
         None,
         None,
         17,
         17,
         None,
         17,
         None,
         None,
         None,
         17,
         17,
         17,
         17,
         17,
         None,
         None,
         None,
         None,
         4,
         None,
         67,
         17,
         31,
         17,
         67,
         17,
         67,
         67,
         None,
         None,
         67,
         None,
         None,
         None,
         None,
         None,
         4,
         None,
         None,
         67,
         67,
         None,
         None,
         4,
         None,
         17,
         None,
         None,
         None,
         None,
         None,
         4,
         None,
         16,
         16,
         29,
         16,
         None,
         None,
         None,
         None,
         4,
         None,
         15,
         15,
         67,
         17,
         17,
         17,
         67,
         None,
         None,
         None,
         None]
    ), pd
    assert (
        [c["signers"] for c in pd["cases"]] ==
        [['mint_key'],
         ['member_a', 'member_b'],
         ['mint_key'],
         ['holder'],
         ['mint_key'],
         ['holder'],
         ['delegate'],
         ['member_b', 'member_c'],
         ['holder'],
         ['member_a', 'member_c'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['delegate'],
         ['holder'],
         ['member_a'],
         ['member_a'],
         ['member_a', 'mallory'],
         ['member_a'],
         ['member_a', 'member_b'],
         ['member_a', 'member_b'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['mint_key'],
         ['mint_key'],
         ['holder'],
         ['holder'],
         ['delegate'],
         ['member_b'],
         ['member_b', 'member_c'],
         ['holder'],
         ['member_a', 'member_c'],
         ['member_a'],
         ['member_a'],
         ['member_a', 'mallory'],
         ['member_a'],
         ['mallory'],
         ['member_b', 'member_c'],
         ['late'],
         ['holder'],
         ['mint_key'],
         ['member_a', 'member_c'],
         ['member_b'],
         ['member_b', 'member_c'],
         ['member_b', 'member_c'],
         ['holder'],
         ['member_a', 'member_c'],
         ['member_a'],
         ['member_a'],
         ['member_a', 'mallory'],
         ['member_a'],
         ['member_a', 'member_b'],
         ['member_a', 'member_b', 'member_c'],
         ['member_a', 'member_b'],
         ['member_a', 'member_c'],
         ['member_b', 'member_c'],
         ['member_a', 'member_b'],
         ['member_a'],
         ['member_a'],
         ['member_a', 'mallory'],
         ['member_a'],
         ['member_a', 'member_b'],
         ['member_a', 'member_b'],
         ['member_a', 'member_c'],
         ['member_b', 'member_c'],
         ['holder'],
         ['holder'],
         ['mint_key'],
         ['holder'],
         ['delegate'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder']]
    ), pd
    assert all(
        c["state_match"] and c["lamports_match"]
        for c in pd["cases"]
    ), pd
    assert all(
        c["unchanged"] for c in pd["cases"]
        if not c["actual_ok"]
    ), pd


def check_token_2022_multisig_cpi_guard_helper(out):
    cg = out["token_2022_multisig_cpi_guard_helper"]
    assert (
        cg["preload"] == "agave genesis --bpf-program"
    ), cg
    assert cg["all_agree"] and cg["pre_state_match"], cg
    assert (
        cg["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), cg
    assert (
        cg["helper_fixture"] ==
        "proof/cpi-helper-program/deploy/"
        "meridian_cpi_helper.so" and
        cg["helper_elf_bytes"] == 26016 and
        cg["helper_elf_sha256"] == cg["helper_pin_sha256"] and
        cg["helper_fixture_matches_pin"] is True and
        cg["helper_sbpf_version"] == 3 and
        cg["helper_program_id"] not in cg["members"]
    ), cg
    assert (
        cg["multisig_len"] == 355 and
        len(set(cg["members"])) == 3
    ), cg
    assert (
        cg["mint_len"] == 82 and cg["account_len"] == 176 and
        cg["plain_len"] == 165
    ), cg
    assert (
        cg["src_owner"] == cg["multisig_account"] and
        cg["dst_owner"] == cg["multisig_account"] and
        cg["plain_owner"] == cg["holder_account"] and
        cg["cpi_src_after"] is False and
        cg["cpi_dst_after"] is True
    ), cg
    assert cg["cpi_guard_locked_error_code"] == 42, cg
    assert (
        cg["supply_after"] == 1500007 and
        cg["src_amount_after"] == 793885 and
        cg["dst_amount_after"] == 229122 and
        cg["plain_amount_after"] == 477000 and
        cg["delegated_amount_after"] == 12777
    ), cg
    assert (
        cg["src_tail_hex"] == "020b000100000000000000" and
        cg["dst_tail_hex"] == "020b000100010000000000"
    ), cg
    assert (
        [c["label"] for c in cg["cases"]] ==
        [
        'cpi-helper-wrong-token-program',
        'cpi-helper-unknown-tag',
        'cpi-transfer-checked-before-lock',
        'enable-cpi-guard-source-one-member',
        'enable-cpi-guard-source-duplicate-member',
        'enable-cpi-guard-source-member-and-nonmember',
        'enable-cpi-guard-source-two-members',
        'enable-cpi-guard-source-again-three-members',
        'cpi-transfer-checked-from-locked-source',
        'cpi-transfer-plain-from-locked-source',
        'cpi-transfer-from-locked-source-one-member',
        'cpi-transfer-from-locked-source-duplicate-member',
        'cpi-transfer-from-locked-source-member-and-nonmember',
        'direct-transfer-from-locked-source',
        'approve-delegate-direct-while-locked',
        'cpi-transfer-by-delegate-from-locked-source',
        'direct-transfer-by-delegate-from-locked-source',
        'enable-cpi-guard-destination-two-members',
        'cpi-transfer-into-locked-destination',
        'direct-transfer-into-locked-destination',
        'disable-cpi-guard-source-one-member',
        'disable-cpi-guard-source-duplicate-member',
        'disable-cpi-guard-source-member-and-nonmember',
        'disable-cpi-guard-source-unsigned-multisig-beside-one-member',
        'cpi-transfer-from-locked-source-after-failed-disables',
        'disable-cpi-guard-source-two-members',
        'cpi-transfer-checked-from-unlocked-source',
        'cpi-transfer-plain-from-unlocked-source',
        'cpi-transfer-by-delegate-from-unlocked-source',
        'disable-cpi-guard-source-again-two-members',
        'enable-cpi-guard-source-again-two-members',
        'cpi-transfer-from-relocked-source',
        'disable-cpi-guard-source-three-members',
        'cpi-transfer-from-unlocked-source-again'
        ]
    ), cg
    assert (
        [c["actual_ok"] for c in cg["cases"]] ==
        [
        False,
        False,
        True,
        False,
        False,
        False,
        True,
        True,
        False,
        False,
        False,
        False,
        False,
        True,
        True,
        True,
        True,
        True,
        True,
        True,
        False,
        False,
        False,
        False,
        False,
        True,
        True,
        True,
        True,
        True,
        True,
        False,
        True,
        True
        ]
    ), cg
    assert (
        [c["error_kind"] for c in cg["cases"]] ==
        [
        'IncorrectProgramId',
        'InvalidInstructionData',
        None,
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        None,
        None,
        'Custom',
        'Custom',
        'Custom',
        'Custom',
        'Custom',
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'Custom',
        None,
        None,
        None,
        None,
        None,
        None,
        'Custom',
        None,
        None
        ]
    ), cg
    assert (
        [c["error_code"] for c in cg["cases"]] ==
        [
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        42,
        42,
        42,
        42,
        42,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        None,
        42,
        None,
        None,
        None,
        None,
        None,
        None,
        42,
        None,
        None
        ]
    ), cg
    assert (
        [c["via_cpi"] for c in cg["cases"]] ==
        [
        True,
        True,
        True,
        False,
        False,
        False,
        False,
        False,
        True,
        True,
        True,
        True,
        True,
        False,
        False,
        True,
        False,
        False,
        True,
        False,
        False,
        False,
        False,
        False,
        True,
        False,
        True,
        True,
        True,
        False,
        False,
        True,
        False,
        True
        ]
    ), cg
    assert (
        [c["cpi_max_depth"] for c in cg["cases"]] ==
        [
        1,
        1,
        2,
        1,
        1,
        1,
        1,
        1,
        2,
        2,
        2,
        2,
        2,
        1,
        1,
        2,
        1,
        1,
        2,
        1,
        1,
        1,
        1,
        1,
        2,
        1,
        2,
        2,
        2,
        1,
        1,
        2,
        1,
        2
        ]
    ), cg
    assert (
        [c["signers"] for c in cg["cases"]] ==
        [
        ['member_a', 'member_b'],
        ['member_a', 'member_b'],
        ['member_a', 'member_b'],
        ['member_a'],
        ['member_a'],
        ['member_a', 'mallory'],
        ['member_a', 'member_b'],
        ['member_a', 'member_b', 'member_c'],
        ['member_a', 'member_b'],
        ['member_a', 'member_b'],
        ['member_a'],
        ['member_a'],
        ['member_a', 'mallory'],
        ['member_a', 'member_b'],
        ['member_a', 'member_b'],
        ['delegate'],
        ['delegate'],
        ['member_a', 'member_b'],
        ['holder'],
        ['holder'],
        ['member_b'],
        ['member_b'],
        ['member_b', 'mallory'],
        ['member_b'],
        ['member_a', 'member_b'],
        ['member_b', 'member_c'],
        ['member_a', 'member_b'],
        ['member_a', 'member_c'],
        ['delegate'],
        ['member_a', 'member_b'],
        ['member_a', 'member_c'],
        ['member_a', 'member_c'],
        ['member_a', 'member_b', 'member_c'],
        ['member_b', 'member_c']
        ]
    ), cg
    assert all(
        c["state_match"] and c["lamports_match"]
        for c in cg["cases"]
    ), cg
    assert all(
        c["unchanged"] for c in cg["cases"]
        if not c["actual_ok"]
    ), cg




def check_token_2022_multisig_cpi_guard_ops(out):
    cg = out["token_2022_multisig_cpi_guard_ops"]
    assert (
        cg["preload"] == "agave genesis --bpf-program"
    ), cg
    assert cg["all_agree"] and cg["pre_state_match"], cg
    assert (
        cg["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), cg
    assert (
        cg["helper_fixture"] ==
        "proof/cpi-helper-program/deploy/"
        "meridian_cpi_helper.so" and
        cg["helper_elf_bytes"] == 26016 and
        cg["helper_elf_sha256"] == cg["helper_pin_sha256"] and
        cg["helper_fixture_matches_pin"] is True and
        cg["helper_sbpf_version"] == 3 and
        cg["helper_program_id"] not in cg["members"]
    ), cg
    assert (
        cg["multisig_len"] == 355 and
        len(set(cg["members"])) == 3 and
        cg["close_authority_multisig_account"] !=
        cg["multisig_account"]
    ), cg
    assert (
        cg["mint_len"] == 82 and cg["account_len"] == 176
    ), cg
    assert (
        cg["cpi_guard_locked_error_codes"] == {
            "burn": 43, "close": 44, "approve": 45,
            "set_authority": 46, "set_owner_direct": 47} and
        cg["owner_mismatch_error_code"] == 4
    ), cg
    assert (
        cg["supply_before"] == 2500000 and
        cg["supply_after"] == 1854317 and
        cg["wallet_rent_closes"] == 3 and
        cg["multisig_rent_closes"] == 2 and
        cg["wallet_lamports_after"] ==
        cg["wallet_lamports_before"] +
        3 * cg["account_rent"]
    ), cg
    assert (
        [c["label"] for c in cg["cases"]] == [
        'enable-guard-approve-one-member',
        'enable-guard-approve-duplicate-member',
        'enable-guard-approve-member-and-nonmember',
        'enable-guard-approve-unsigned-multisig-' 'beside-one-member',
        'enable-guard-approve-two-members',
        'enable-guard-burn-two-members',
        'enable-guard-close-two-members',
        'enable-guard-close-owner-two-members',
        'enable-guard-close-direct-two-members',
        'enable-guard-close-auth-two-members',
        'enable-guard-close-auth-direct-two-members',
        'enable-guard-setauth-two-members',
        'cpi-approve-from-locked-source',
        'cpi-approve-checked-from-locked-source',
        'cpi-approve-from-locked-source-one-member',
        'cpi-approve-from-locked-source-duplicate-member',
        'cpi-approve-from-locked-source-member-and-nonmember',
        'cpi-approve-from-locked-source-unsigned-' 'multisig-beside-one-member',
        'cpi-approve-from-locked-source-wrong-authority',
        'direct-approve-while-locked',
        'direct-approve-checked-while-locked',
        'disable-guard-approve-one-member',
        'disable-guard-approve-two-members',
        'cpi-approve-from-unlocked-source',
        'enable-guard-approve-again-two-members',
        'cpi-approve-from-relocked-source',
        'cpi-burn-by-owner-from-locked-source',
        'cpi-burn-checked-by-owner-from-locked-source',
        'cpi-burn-by-owner-from-locked-source-one-member',
        'cpi-burn-by-owner-from-locked-source-' 'duplicate-member',
        'cpi-burn-by-owner-from-locked-source-' 'member-and-nonmember',
        'cpi-burn-by-owner-from-locked-source-' 'unsigned-multisig-beside-one-member',
        'cpi-burn-from-locked-source-wrong-authority',
        'direct-burn-while-locked', 'direct-burn-checked-while-locked',
        'direct-approve-delegate-on-burn-source',
        'cpi-burn-by-delegate-from-locked-source',
        'cpi-burn-checked-by-delegate-from-locked-source',
        'disable-guard-burn-one-member',
        'disable-guard-burn-two-members',
        'cpi-burn-by-owner-from-unlocked-source',
        'enable-guard-burn-again-two-members',
        'cpi-burn-by-owner-from-relocked-source',
        'cpi-close-to-wallet-from-locked-source',
        'cpi-close-to-wallet-from-locked-source-one-member',
        'cpi-close-from-locked-source-wrong-authority',
        'disable-guard-close-two-members',
        'cpi-close-to-wallet-from-unlocked-source',
        'cpi-close-to-owner-from-locked-source-one-member',
        'cpi-close-to-owner-from-locked-source',
        'direct-close-to-wallet-while-locked',
        'cpi-close-by-close-authority-to-wallet-' 'from-locked-source',
        'cpi-close-by-close-authority-to-wallet-' 'from-locked-source-one-member',
        'cpi-close-by-close-authority-to-owner-' 'from-locked-source',
        'direct-close-by-close-authority-to-' 'wallet-while-locked',
        'cpi-set-close-authority-from-locked-source',
        'cpi-set-close-authority-from-locked-' 'source-one-member',
        'cpi-set-close-authority-from-locked-' 'source-duplicate-member',
        'cpi-set-close-authority-from-locked-' 'source-member-and-nonmember',
        'cpi-set-close-authority-from-locked-'
        'source-unsigned-multisig-beside-one-member',
        'cpi-set-close-authority-from-locked-' 'source-wrong-authority',
        'direct-set-close-authority-while-locked',
        'cpi-clear-close-authority-by-owner-from-' 'locked-source',
        'cpi-clear-close-authority-by-close-' 'authority-from-locked-source',
        'direct-set-close-authority-again-while-locked',
        'cpi-set-owner-from-locked-source',
        'direct-set-owner-while-locked',
        'disable-guard-setauth-one-member',
        'disable-guard-setauth-two-members',
        'cpi-set-close-authority-from-unlocked-source',
        'cpi-set-close-authority-by-former-close-authority',
        'cpi-set-owner-from-unlocked-source',
        'direct-approve-by-former-owner',
        'cpi-approve-by-former-owner', 'direct-approve-by-new-owner',
        'enable-guard-by-new-owner',
        'cpi-approve-by-new-owner-from-relocked-source',
        'disable-guard-by-new-owner',
        'cpi-approve-by-new-owner-from-unlocked-source',
        ]
    ), cg
    assert (
        [c["actual_ok"] for c in cg["cases"]] == [
        False, False, False, False, True, True, True, True, True, True,
        True, True, False, False, False, False, False, False, False,
        True, True, False, True, True, True, False, False, False,
        False, False, False, False, False, True, True, True, True,
        True, False, True, True, True, False, False, False, False,
        True, True, False, True, True, False, False, True, True, False,
        False, False, False, False, False, True, False, True, True,
        False, False, False, True, True, False, True, False, False,
        True, True, False, True, True,
        ]
    ), cg
    assert (
        [c["error_kind"] for c in cg["cases"]] == [
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature', None,
        None, None, None, None, None, None, None, 'Custom', 'Custom',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'Custom', None, None, 'MissingRequiredSignature', None, None,
        None, 'Custom', 'Custom', 'Custom', 'Custom', 'Custom',
        'Custom', 'Custom', 'Custom', None, None, None, None, None,
        'MissingRequiredSignature', None, None, None, 'Custom',
        'Custom', 'Custom', 'Custom', None, None,
        'MissingRequiredSignature', None, None, 'Custom', 'Custom',
        None, None, 'Custom', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, 'Custom', None,
        None, 'Custom', 'Custom', 'MissingRequiredSignature', None,
        None, 'Custom', None, 'Custom', 'Custom', None, None, 'Custom',
        None, None,
        ]
    ), cg
    assert (
        [c["error_code"] for c in cg["cases"]] == [
        None, None, None, None, None, None, None, None, None, None,
        None, None, 45, 45, None, None, None, None, 4, None, None,
        None, None, None, None, 45, 43, 43, 43, 43, 43, 43, 4, None,
        None, None, None, None, None, None, None, None, 43, 44, 44, 44,
        None, None, None, None, None, 44, 44, None, None, 46, None,
        None, None, None, 4, None, 4, None, None, 46, 47, None, None,
        None, 4, None, 4, 4, None, None, 45, None, None,
        ]
    ), cg
    assert (
        [c["via_cpi"] for c in cg["cases"]] == [
        False, False, False, False, False, False, False, False, False,
        False, False, False, True, True, True, True, True, True, True,
        False, False, False, False, True, False, True, True, True,
        True, True, True, True, True, False, False, False, True, True,
        False, False, True, False, True, True, True, True, False, True,
        True, True, False, True, True, True, False, True, True, True,
        True, True, True, False, True, True, False, True, False, False,
        False, True, True, True, False, True, False, False, True,
        False, True,
        ]
    ), cg
    assert (
        [c["cpi_max_depth"] for c in cg["cases"]] == [
        1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 1, 1,
        1, 1, 2, 1, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1, 1, 2, 2, 1, 1, 2, 1,
        2, 2, 2, 2, 1, 2, 2, 2, 1, 2, 2, 2, 1, 2, 2, 2, 2, 2, 2, 1, 2,
        2, 1, 2, 1, 1, 1, 2, 2, 2, 1, 2, 1, 1, 2, 1, 2,
        ]
    ), cg
    assert (
        [c["signers"] for c in cg["cases"]] == [
        ['member_a'], ['member_a'], ['member_a', 'mallory'],
        ['member_a'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a'], ['member_a'],
        ['member_a', 'mallory'], ['member_a'], ['mallory'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_b'], ['member_b', 'member_c'],
        ['member_a', 'member_b'], ['member_a', 'member_c'],
        ['member_a', 'member_c'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a'], ['member_a'],
        ['member_a', 'mallory'], ['member_a'], ['mallory'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['delegate'], ['delegate'],
        ['member_b'], ['member_b', 'member_c'],
        ['member_a', 'member_b'], ['member_a', 'member_c'],
        ['member_a', 'member_c'], ['member_a', 'member_b'],
        ['member_a'], ['mallory'], ['member_b', 'member_c'],
        ['member_a', 'member_b'], ['member_a'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a'], ['member_a'],
        ['member_a', 'mallory'], ['member_a'], ['mallory'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_b'], ['member_b', 'member_c'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['new_owner'], ['new_owner'],
        ['new_owner'], ['new_owner'], ['new_owner'],
        ]
    ), cg

def check_token_2022_multisig_cpi_guard_revoke(out):
    cg = out["token_2022_multisig_cpi_guard_revoke"]
    assert (
        cg["preload"] == "agave genesis --bpf-program"
    ), cg
    assert cg["all_agree"] and cg["pre_state_match"], cg
    assert (
        cg["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), cg
    assert (
        cg["helper_fixture"] ==
        "proof/cpi-helper-program/deploy/"
        "meridian_cpi_helper.so" and
        cg["helper_elf_bytes"] == 26016 and
        cg["helper_elf_sha256"] == cg["helper_pin_sha256"] and
        cg["helper_fixture_matches_pin"] is True and
        cg["helper_sbpf_version"] == 3 and
        cg["helper_program_id"] not in cg["members"]
    ), cg
    assert (
        cg["multisig_len"] == 355 and
        len(set(cg["members"])) == 3 and
        cg["src_owner"] == cg["multisig_account"]
    ), cg
    assert (
        cg["mint_len"] == 82 and cg["account_len"] == 176
    ), cg
    assert (
        cg["revoke_cpi_guard_blocked"] is False and
        cg["cpi_guard_locked_error_codes"] ==
        {"approve": 45} and
        cg["owner_mismatch_error_code"] == 4 and
        cg["cpi_guard_after"] is True
    ), cg
    assert (
        cg["src_amount_before"] == 1000000 and
        cg["src_amount_after"] == 1000000 and
        cg["supply_after"] == 1000000 and
        cg["delegated_amount_after"] == 0 and
        cg["src_tail_hex"] == "020b000100010000000000"
    ), cg
    assert (
        [c["label"] for c in cg["cases"]] == ['cpi-helper-revoke-wrong-token-program',
        'cpi-helper-revoke-trailing-byte', 'enable-guard-one-member',
        'enable-guard-duplicate-member',
        'enable-guard-member-and-nonmember',
        'enable-guard-unsigned-multisig-beside-one-member',
        'enable-guard-two-members',
        'direct-approve-delegate-while-locked',
        'cpi-approve-from-locked-source',
        'cpi-approve-from-locked-source-one-member',
        'cpi-revoke-from-locked-source-one-member',
        'cpi-revoke-from-locked-source-duplicate-member',
        'cpi-revoke-from-locked-source-member-and-nonmember',
        'cpi-revoke-from-locked-source-unsigned-multisig-beside-one-member',
        'cpi-revoke-from-locked-source-wrong-authority',
        'cpi-revoke-from-locked-source-two-members',
        'direct-approve-delegate-again-while-locked',
        'cpi-revoke-by-delegate-from-locked-source',
        'direct-approve-delegate-third-while-locked',
        'direct-revoke-while-locked',
        'direct-approve-delegate-fourth-while-locked',
        'disable-guard-one-member', 'disable-guard-duplicate-member',
        'disable-guard-member-and-nonmember',
        'disable-guard-unsigned-multisig-beside-one-member',
        'disable-guard-two-members',
        'cpi-revoke-from-unlocked-source',
        'direct-approve-delegate-unlocked',
        'enable-guard-again-two-members',
        'cpi-revoke-from-relocked-source',
        'cpi-revoke-with-no-delegate-from-locked-source',
        'cpi-approve-from-relocked-source']
    ), cg
    assert (
        [c["actual_ok"] for c in cg["cases"]] == [
        False, False, False, False, False, False, True, True, False,
        False, False, False, False, False, False, True, True, True,
        True, True, True, False, False, False, False, True, True,
        True, True, True, True, False]
    ), cg
    assert (
        [c["error_kind"] for c in cg["cases"]] == [
        'IncorrectProgramId', 'InvalidInstructionData',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature', None,
        None, 'Custom', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'Custom', None, None, None, None, None, None,
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature', None,
        None, None, None, None, None, 'Custom']
    ), cg
    assert (
        [c["error_code"] for c in cg["cases"]] == [
        None, None, None, None, None, None, None, None, 45, None,
        None, None, None, None, 4, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None,
        45]
    ), cg
    assert (
        [c["via_cpi"] for c in cg["cases"]] == [
        True, True, False, False, False, False, False, False, True,
        True, True, True, True, True, True, True, False, True, False,
        False, False, False, False, False, False, False, True, False,
        False, True, True, True]
    ), cg
    assert (
        [c["cpi_max_depth"] for c in cg["cases"]] == [
        1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 1, 2, 1, 1,
        1, 1, 1, 1, 1, 1, 2, 1, 1, 2, 2, 2]
    ), cg
    assert (
        [c["signers"] for c in cg["cases"]] == [
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a'], ['member_a'], ['member_a', 'mallory'],
        ['member_a'], ['member_a', 'member_b'], ['member_a',
        'member_b'], ['member_a', 'member_b'], ['member_a'],
        ['member_a'], ['member_a'], ['member_a', 'mallory'],
        ['member_a'], ['mallory'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['delegate'], ['member_a',
        'member_c'], ['member_b', 'member_c'], ['member_a',
        'member_b'], ['member_b'], ['member_b'], ['member_b',
        'mallory'], ['member_b'], ['member_b', 'member_c'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_c'], ['member_a', 'member_c'],
        ['member_b', 'member_c'], ['member_b', 'member_c']]
    ), cg
    assert all(
        c["state_match"] and c["lamports_match"]
        for c in cg["cases"]
    ), cg
    assert all(
        c["unchanged"] for c in cg["cases"]
        if not c["actual_ok"]
    ), cg


def check_token_2022_multisig_cpi_guard_permanent_delegate(
        out):
    cg = out[
        "token_2022_multisig_cpi_guard_permanent_delegate"]
    assert (
        cg["preload"] == "agave genesis --bpf-program"
    ), cg
    assert cg["all_agree"] and cg["pre_state_match"], cg
    assert (
        cg["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), cg
    assert (
        cg["helper_fixture"] ==
        "proof/cpi-helper-program/deploy/"
        "meridian_cpi_helper.so" and
        cg["helper_elf_bytes"] == 26016 and
        cg["helper_elf_sha256"] == cg["helper_pin_sha256"] and
        cg["helper_fixture_matches_pin"] is True and
        cg["helper_sbpf_version"] == 3 and
        cg["helper_program_id"] not in cg["members"]
    ), cg
    assert (
        cg["multisig_len"] == 355 and
        len(set(cg["members"])) == 3 and
        cg["src_owner"] != cg["multisig_account"] and
        cg["permanent_delegate_before"] ==
        cg["multisig_account"] and
        cg["permanent_delegate_rotated_to"] ==
        cg["new_delegate_account"] and
        cg["permanent_delegate_after"] is None
    ), cg
    assert (
        cg["mint_len"] == 202 and
        cg["account_len"] == 176 and cg["dst_len"] == 165
    ), cg
    assert (
        cg["permanent_delegate_cpi_guard_blocked"] is False and
        cg["cpi_guard_locked_error_codes"] ==
        {"transfer": 42, "burn": 43} and
        cg["owner_mismatch_error_code"] == 4 and
        cg["insufficient_funds_error_code"] == 1 and
        cg["already_in_use_error_code"] == 6 and
        cg["cpi_guard_after"] is True
    ), cg
    assert (
        cg["src_amount_before"] == 1000000 and
        cg["dst_amount_before"] == 7 and
        cg["src_amount_after"] == 626955 and
        cg["dst_amount_after"] == 279034 and
        cg["supply_after"] == 905989 and
        cg["delegated_amount_after"] == 39999 and
        cg["mint_tail_hex"] == "010c002000" + "00" * 32 and
        cg["src_tail_hex"] == "020b000100010000000000"
    ), cg
    assert (
        [c["label"] for c in cg["cases"]] == ['reinitialize-permanent-delegate',
         'enable-guard-wrong-authority',
         'enable-guard-by-permanent-delegate',
         'enable-guard-by-owner',
         'direct-approve-delegate-while-locked',
         'cpi-owner-transfer-checked-from-locked-source',
         'cpi-owner-transfer-from-locked-source',
         'cpi-owner-burn-checked-from-locked-source',
         'cpi-owner-burn-from-locked-source',
         'cpi-permanent-delegate-transfer-checked-one-member',
         'cpi-permanent-delegate-transfer-checked-duplicate-member',
         'cpi-permanent-delegate-transfer-checked-member-and-nonmember',
         'cpi-permanent-delegate-transfer-checked-unsigned-multisig-beside-one-member',
         'cpi-permanent-delegate-transfer-checked-wrong-authority',
         'cpi-permanent-delegate-transfer-checked-from-locked-source-two-members',
         'cpi-permanent-delegate-transfer-from-locked-source-two-members',
         'cpi-permanent-delegate-burn-one-member',
         'cpi-permanent-delegate-burn-duplicate-member',
         'cpi-permanent-delegate-burn-wrong-authority',
         'cpi-permanent-delegate-burn-checked-from-locked-source-two-members',
         'cpi-permanent-delegate-burn-from-locked-source-two-members',
         'cpi-delegate-transfer-from-locked-source',
         'direct-permanent-delegate-transfer-checked-while-locked',
         'direct-permanent-delegate-transfer-while-locked',
         'direct-permanent-delegate-burn-while-locked',
         'direct-owner-transfer-while-locked',
         'cpi-permanent-delegate-transfer-over-balance',
         'disable-guard-by-permanent-delegate',
         'disable-guard-by-owner',
         'cpi-owner-transfer-from-unlocked-source',
         'enable-guard-again-by-owner',
         'cpi-owner-transfer-from-relocked-source',
         'cpi-permanent-delegate-transfer-checked-from-relocked-source-two-members',
         'rotate-permanent-delegate-one-member',
         'rotate-permanent-delegate-duplicate-member',
         'rotate-permanent-delegate-member-and-nonmember',
         'rotate-permanent-delegate-unsigned-multisig-beside-one-member',
         'rotate-permanent-delegate-wrong-authority',
         'rotate-permanent-delegate-two-members',
         'cpi-former-permanent-delegate-transfer-from-locked-source',
         'cpi-new-permanent-delegate-transfer-checked-from-locked-source',
         'cpi-new-permanent-delegate-burn-checked-from-locked-source',
         'clear-permanent-delegate-by-new-delegate',
         'cpi-cleared-permanent-delegate-transfer-from-locked-source',
         'cpi-owner-transfer-still-locked']
    ), cg
    assert (
        [c["actual_ok"] for c in cg["cases"]] == [False,
         False,
         False,
         True,
         True,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         True,
         False,
         False,
         False,
         False,
         True,
         True,
         True,
         True,
         False,
         True,
         True,
         False,
         False,
         True,
         True,
         True,
         False,
         True,
         False,
         False,
         False,
         False,
         False,
         True,
         False,
         True,
         True,
         True,
         False,
         False]
    ), cg
    assert (
        [c["error_kind"] for c in cg["cases"]] == ['Custom',
         'Custom',
         'Custom',
         None,
         None,
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom',
         None,
         'Custom',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom',
         None,
         None,
         None,
         None,
         'Custom',
         None,
         None,
         'Custom',
         'Custom',
         None,
         None,
         None,
         'Custom',
         None,
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom',
         None,
         'Custom',
         None,
         None,
         None,
         'Custom',
         'Custom']
    ), cg
    assert (
        [c["error_code"] for c in cg["cases"]] == [6,
         4,
         4,
         None,
         None,
         42,
         42,
         43,
         43,
         None,
         None,
         None,
         None,
         4,
         None,
         4,
         None,
         None,
         4,
         None,
         None,
         None,
         None,
         4,
         None,
         None,
         1,
         4,
         None,
         None,
         None,
         42,
         None,
         None,
         None,
         None,
         None,
         4,
         None,
         4,
         None,
         None,
         None,
         4,
         42]
    ), cg
    assert (
        [c["via_cpi"] for c in cg["cases"]] == [False,
         False,
         False,
         False,
         False,
         True,
         True,
         True,
         True,
         True,
         True,
         True,
         True,
         True,
         True,
         True,
         True,
         True,
         True,
         True,
         True,
         True,
         False,
         False,
         False,
         False,
         True,
         False,
         False,
         True,
         False,
         True,
         True,
         False,
         False,
         False,
         False,
         False,
         False,
         True,
         True,
         True,
         False,
         True,
         True]
    ), cg
    assert (
        [c["cpi_max_depth"] for c in cg["cases"]] == [1,
         1,
         1,
         1,
         1,
         2,
         2,
         2,
         2,
         2,
         2,
         2,
         2,
         2,
         2,
         2,
         2,
         2,
         2,
         2,
         2,
         2,
         1,
         1,
         1,
         1,
         2,
         1,
         1,
         2,
         1,
         2,
         2,
         1,
         1,
         1,
         1,
         1,
         1,
         2,
         2,
         2,
         1,
         2,
         2]
    ), cg
    assert (
        [c["signers"] for c in cg["cases"]] == [[],
         ['mallory'],
         ['member_a', 'member_b'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['member_a'],
         ['member_a'],
         ['member_a', 'mallory'],
         ['member_a'],
         ['mallory'],
         ['member_a', 'member_b'],
         ['member_b', 'member_c'],
         ['member_a'],
         ['member_a'],
         ['mallory'],
         ['member_a', 'member_c'],
         ['member_a', 'member_b'],
         ['delegate'],
         ['member_a', 'member_b'],
         ['member_a', 'member_b'],
         ['member_b', 'member_c'],
         ['holder'],
         ['member_a', 'member_b'],
         ['member_a', 'member_b'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['member_a', 'member_c'],
         ['member_a'],
         ['member_a'],
         ['member_a', 'mallory'],
         ['member_a'],
         ['mallory'],
         ['member_a', 'member_b'],
         ['member_a', 'member_b'],
         ['new_delegate'],
         ['new_delegate'],
         ['new_delegate'],
         ['new_delegate'],
         ['holder']]
    ), cg
    assert all(
        c["state_match"] and c["lamports_match"]
        for c in cg["cases"]
    ), cg
    assert all(
        c["unchanged"] for c in cg["cases"]
        if not c["actual_ok"]
    ), cg


def check_token_2022_multisig_scaled_ui_amount(out):
    su = out["token_2022_multisig_scaled_ui_amount"]
    assert (
        su["preload"] == "agave genesis --bpf-program"
    ), su
    assert su["all_agree"] and su["pre_state_match"], su
    assert (
        su["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), su
    assert (
        su["multisig_len"] == 355 and
        len(set(su["members"])) == 3
    ), su
    assert (
        su["mint_len"] == 226 and su["account_len"] == 165
    ), su
    assert (
        su["multiplier_authority_before"] ==
        su["multisig_account"] and
        su["multiplier_authority_rotated_to"] !=
        su["multisig_account"] and
        su["multiplier_authority_after"] is None and
        su["multiplier_authority_decoded"] is None
    ), su
    assert (
        su["initial_multiplier"] == 2.5 and
        su["updated_multiplier"] == 4.0 and
        su["scheduled_multiplier"] == 10.0 and
        su["scheduled_effective_timestamp"] ==
        4102444800 and
        su["overwritten_multiplier"] == 5.0 and
        su["multiplier_after"] == 6.25 and
        su["multiplier_decoded"] == 6.25 and
        su["new_multiplier_after"] == 6.25 and
        su["new_multiplier_decoded"] == 6.25 and
        su["effective_timestamp_after"] == 0 and
        su["effective_timestamp_decoded"] == 0 and
        su["spare_multiplier_after"] == 3.0 and
        su["spare_authority_after"] ==
        su["multisig_account"]
    ), su
    assert (
        su["invalid_scale_error_code"] == 66 and
        su["no_authority_error_code"] == 29 and
        su["authority_not_supported_error_code"] == 15
    ), su
    assert (
        su["supply_after"] == 961353 and
        su["src_amount_after"] == 849337 and
        su["dst_amount_after"] == 112016
    ), su
    assert (
        su["mint_tail_hex"] ==
        "0119003800" + "00" * 32 +
        "0000000000001940" + "00" * 8 +
        "0000000000001940"
    ), su
    assert (
        [c["label"] for c in su["cases"]] == ['initialize-spare-zero-multiplier',
        'initialize-spare-negative-multiplier',
        'initialize-spare-nan-multiplier',
        'initialize-spare-no-authority',
        'initialize-spare-again-overwrites',
        'amount-to-ui-amount-initial',
        'ui-amount-to-amount-initial',
        'get-account-data-size', 'transfer-checked-raw',
        'amount-to-ui-amount-truncated',
        'ui-amount-to-amount-truncated', 'update-one-member',
        'update-duplicate-member',
        'update-member-and-nonmember',
        'update-unsigned-beside-one-member',
        'update-wrong-authority',
        'update-zero-multiplier-two-members',
        'update-nan-multiplier-two-members',
        'update-two-members', 'amount-to-ui-amount-updated',
        'ui-amount-to-amount-updated',
        'update-schedule-future-two-members',
        'amount-to-ui-amount-future-pending',
        'update-overwrite-scheduled-two-members',
        'amount-to-ui-amount-overwritten',
        'rotate-one-member', 'rotate-duplicate-member',
        'rotate-member-and-nonmember',
        'rotate-unsigned-beside-one-member',
        'rotate-wrong-authority',
        'rotate-two-members-to-plain-key',
        'update-by-former-multisig', 'update-by-plain-key',
        'amount-to-ui-amount-plain-key',
        'rotate-back-by-plain-key', 'clear-one-member',
        'clear-duplicate-member',
        'clear-member-and-nonmember',
        'clear-unsigned-beside-one-member',
        'clear-wrong-authority', 'clear-two-members',
        'update-after-clear-multisig',
        'update-after-clear-plain-key', 'rotate-after-clear',
        'clear-again-after-clear',
        'amount-to-ui-amount-after-clear',
        'ui-amount-to-amount-after-clear',
        'amount-to-ui-amount-one-unit-after-clear',
        'ui-amount-to-amount-one-unit-after-clear',
        'transfer-checked-after-clear', 'mint-to-after-clear',
        'burn-after-clear', 'transfer-plain-after-clear',
        'initialize-again-on-mint',
        'update-unknown-subdiscriminant']
    ), su
    assert (
        [c["actual_ok"] for c in su["cases"]] == [False,
        False, False, True, True, True, True, True, True,
        True, True, False, False, False, False, False, False,
        False, True, True, True, True, True, True, True,
        False, False, False, False, False, True, False, True,
        True, True, False, False, False, False, False, True,
        False, False, False, False, True, True, True, True,
        True, True, True, True, False, False]
    ), su
    assert (
        [c["error_kind"] for c in su["cases"]] == ['Custom',
        'Custom', 'Custom', None, None, None, None, None,
        None, None, None, 'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', 'Custom',
        'Custom', None, None, None, None, None, None, None,
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, 'Custom',
        None, None, None, 'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, 'Custom',
        'Custom', 'Custom', 'Custom', None, None, None, None,
        None, None, None, None, 'Custom', 'Custom']
    ), su
    assert (
        [c["error_code"] for c in su["cases"]] == [66, 66, 66,
        None, None, None, None, None, None, None, None, None,
        None, None, None, 4, 66, 66, None, None, None, None,
        None, None, None, None, None, None, None, 4, None, 4,
        None, None, None, None, None, None, None, 4, None, 29,
        29, 15, 15, None, None, None, None, None, None, None,
        None, 6, 12]
    ), su
    assert (
        [c["signers"] for c in su["cases"]] == [[], [], [],
        [], [], [], [], [], ['holder'], [], [], ['member_a'],
        ['member_a'], ['member_a', 'mallory'], ['member_a'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_c'], ['member_a', 'member_b'],
        [], [], ['member_b', 'member_c'], [],
        ['member_a', 'member_c'], [], ['member_a'],
        ['member_a'], ['member_a', 'mallory'], ['member_a'],
        ['member_a', 'member_b'], ['member_a', 'member_c'],
        ['member_a', 'member_b'], ['new_key'], [],
        ['new_key'], ['member_a'], ['member_a'],
        ['member_a', 'mallory'], ['member_a'],
        ['member_a', 'member_b'], ['member_b', 'member_c'],
        ['member_a', 'member_b'], ['new_key'],
        ['member_a', 'member_b'], ['member_b', 'member_c'],
        [], [], [], [], ['holder'], ['mint_key'], ['holder'],
        ['holder'], [], ['member_a', 'member_b']]
    ), su
    assert (
        [c["return_data_hex"] for c in su["cases"]] == [None,
        None, None, None, None, '322e35', '3f420f0000000000',
        'a500000000000000', None, '322e323439393932',
        '9cbb0d0000000000', None, None, None, None, None,
        None, None, None, '34', '90d0030000000000', None,
        '34', None, '35', None, None, None, None, None, None,
        None, None, '362e3235', None, None, None, None, None,
        None, None, None, None, None, None, '362e3235',
        '40420f0000000000', '302e303030303036',
        '0000000000000000', None, None, None, None, None,
        None]
    ), su
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"]
        for c in su["cases"]
    ), su
    assert all(
        c["unchanged"] for c in su["cases"]
        if not c["actual_ok"]
    ), su


def check_token_2022_multisig_confidential_transfer(out):
    cf = out["token_2022_multisig_confidential_transfer"]
    assert (
        cf["preload"] == "agave genesis --bpf-program"
    ), cf
    assert cf["all_agree"] and cf["pre_state_match"], cf
    assert test_validator \
        ._multisig_confidential_transfer_leg_ok(cf), cf
    assert (
        cf["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), cf
    assert (
        cf["multisig_len"] == 355 and
        len(set(cf["members"])) == 3
    ), cf
    assert (
        cf["mint_len"] == 235 and cf["account_len"] == 165
    ), cf
    assert (
        cf["confidential_authority_before"] ==
        cf["multisig_account"] and
        cf["confidential_authority_rotated_to"] !=
        cf["multisig_account"] and
        cf["confidential_authority_after"] is None and
        cf["confidential_authority_decoded"] is None
    ), cf
    assert (
        cf["auto_approve_after"] is True and
        cf["auto_approve_decoded"] is True and
        cf["auditor_after_hex"] ==
        cf["auditor_decoded_hex"] and
        cf["spare_authority_after"] ==
        cf["multisig_account"] and
        cf["spare_auto_approve_after"] is False
    ), cf
    assert (
        cf["authority_type"] == 9 and
        cf["no_authority_error_code"] == 29 and
        cf["authority_not_supported_error_code"] == 15
    ), cf
    assert (
        cf["supply_after"] == 963788 and
        cf["src_amount_after"] == 832766 and
        cf["dst_amount_after"] == 131022
    ), cf
    assert (
        cf["mint_tail_hex"] ==
        "0104004100" + "00" * 32 + "01" +
        cf["auditor_after_hex"]
    ), cf
    assert (
        [c["label"] for c in cf["cases"]] == ['initialize-spare-no-authority-auto',
 'initialize-spare-again-overwrites',
 'initialize-again-on-mint',
 'update-unknown-subdiscriminant',
 'update-by-multisig-one-member',
 'update-by-multisig-two-members',
 'update-by-multisig-three-members',
 'update-by-multisig-duplicate-authority',
 'update-wrong-authority-holder-signed',
 'update-wrong-authority-unsigned',
 'transfer-checked-raw',
 'transfer-plain-raw',
 'mint-to',
 'burn-checked',
 'approve-account-unconfigured-by-multisig',
 'rotate-one-member',
 'rotate-duplicate-member',
 'rotate-member-and-nonmember',
 'rotate-unsigned-beside-one-member',
 'rotate-wrong-authority',
 'rotate-two-members-to-new-key',
 'update-by-former-multisig-two-members',
 'update-by-new-key-auto-auditor-2',
 'update-by-new-key-manual-no-auditor',
 'approve-account-unconfigured-by-new-key',
 'rotate-back-by-new-key-to-multisig',
 'update-by-multisig-two-members-again',
 'rotate-two-members-to-holder',
 'update-by-holder-auto-auditor-1',
 'rotate-by-holder-to-new-key',
 'freeze-source',
 'transfer-checked-frozen',
 'mint-to-frozen-source',
 'burn-checked-frozen',
 'thaw-source',
 'transfer-checked-after-thaw',
 'rotate-by-new-key-to-multisig',
 'clear-one-member',
 'clear-duplicate-member',
 'clear-member-and-nonmember',
 'clear-unsigned-beside-one-member',
 'clear-wrong-authority',
 'clear-two-members',
 'update-after-clear-multisig',
 'update-after-clear-new-key',
 'rotate-after-clear',
 'clear-again-after-clear',
 'approve-account-after-clear',
 'transfer-checked-after-clear',
 'mint-to-after-clear',
 'burn-checked-after-clear',
 'transfer-plain-after-clear',
 'initialize-again-on-mint-after-clear',
 'update-unknown-subdiscriminant-after-clear']
    ), cf
    assert (
        [c["actual_ok"] for c in cf["cases"]] == [True,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 True,
 True,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 False,
 True,
 False,
 True,
 True,
 True,
 True,
 False,
 False,
 False,
 True,
 True,
 True,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 True,
 True,
 True,
 True,
 False,
 False]
    ), cf
    missing = "MissingRequiredSignature"
    kinds = [None,
 None,
 'Custom',
 'Custom',
 missing,
 missing,
 missing,
 missing,
 'Custom',
 missing,
 None,
 None,
 None,
 None,
 'APPROVE',
 missing,
 missing,
 missing,
 missing,
 'Custom',
 None,
 missing,
 None,
 None,
 'APPROVE',
 None,
 missing,
 None,
 None,
 None,
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 None,
 None,
 missing,
 missing,
 missing,
 missing,
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'APPROVE',
 None,
 None,
 None,
 None,
 'Custom',
 'Custom']
    codes = [None,
 None,
 6,
 12,
 None,
 None,
 None,
 None,
 4,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 4,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 17,
 17,
 17,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 4,
 None,
 29,
 29,
 15,
 15,
 None,
 None,
 None,
 None,
 None,
 6,
 12]
    assert all(
        (kind == "APPROVE"
         and c["error_kind"] is not None)
        or c["error_kind"] == kind
        for c, kind in zip(cf["cases"], kinds,
                           strict=True)), cf
    assert all(
        kind == "APPROVE" or c["error_code"] == code
        for c, kind, code in zip(
            cf["cases"], kinds, codes, strict=True)), cf


def check_token_2022_multisig_confidential_account(out):
    ca = out["token_2022_multisig_confidential_account"]
    assert (
        ca["preload"] == "agave genesis --bpf-program"
    ), ca
    assert ca["all_agree"] and ca["pre_state_match"], ca
    assert test_validator \
        ._multisig_confidential_account_leg_ok(ca), ca
    assert (
        ca["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), ca
    assert (
        ca["multisig_len"] == 355 and
        len(set(ca["members"])) == 3
    ), ca
    assert (
        ca["mint_len"] == 235 and
        ca["src_len_before"] == 165 and
        ca["src_len_after"] == 465 and
        ca["extension_type"] == 5 and
        ca["extension_len"] == 295
    ), ca
    assert (
        ca["src_owner"] == ca["multisig_account"] and
        ca["approved_after"] is False and
        ca["approved_decoded"] is None and
        ca["tail_zero_after_approved"] is None
    ), ca
    assert (
        ca["supply_after"] == 961353 and
        ca["src_amount_after"] == 849337 and
        ca["dst_amount_after"] == 112016
    ), ca
    assert (
        [c["label"] for c in ca["cases"]] == [
'reallocate-one-member',
'reallocate-duplicate-member',
'reallocate-member-and-nonmember',
'reallocate-unsigned-beside-one-member',
'reallocate-wrong-owner',
'reallocate-two-members',
'reallocate-again-two-members',
'configure-one-member-no-proof',
'configure-duplicate-member-no-proof',
'configure-member-and-nonmember-no-proof',
'configure-unsigned-beside-one-no-proof',
'configure-wrong-authority-no-proof',
'configure-two-members-no-proof',
'configure-three-members-no-proof',
'configure-offset-zero-non-context',
'configure-offset-negative-no-proof',
'deposit-one-member',
'deposit-duplicate-member',
'deposit-member-and-nonmember',
'deposit-unsigned-beside-one-member',
'deposit-wrong-authority',
'deposit-two-members-unconfigured',
'deposit-wrong-decimals-two-members',
'deposit-over-balance-two-members',
'withdraw-one-member-no-proof',
'withdraw-duplicate-member-no-proof',
'withdraw-member-and-nonmember-no-proof',
'withdraw-unsigned-beside-one-no-proof',
'withdraw-wrong-authority-no-proof',
'withdraw-two-members-no-proof',
'withdraw-wrong-decimals-no-proof',
'withdraw-offsets-zero-non-context',
'approve-wrong-authority',
'approve-unsigned-confidential-authority',
'approve-by-confidential-authority',
'approve-again-by-confidential-authority',
'approve-destination-no-tail',
'deposit-after-approve-two-members',
'configure-after-approve-two-members',
'withdraw-after-approve-two-members',
'transfer-checked-two-members',
'transfer-checked-one-member',
'transfer-plain-two-members',
'mint-to-destination',
'burn-checked-two-members',
'freeze-source',
'transfer-checked-frozen-two-members',
'deposit-frozen-two-members',
'withdraw-frozen-two-members-no-proof',
'configure-frozen-two-members-no-proof',
'thaw-source',
'transfer-checked-after-thaw-two-members',
'unknown-subdiscriminant-two-members',
'deposit-after-thaw-two-members']
    ), ca
    assert (
        [c["actual_ok"] for c in ca["cases"]] == [
False,
False,
False,
False,
False,
True,
True,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
True,
False,
True,
True,
True,
True,
False,
False,
False,
False,
True,
True,
False,
False]
    ), ca



def check_token_2022_multisig_confidential_credits(out):
    ca = out["token_2022_multisig_confidential_credits"]
    assert (
        ca["preload"] == "agave genesis --bpf-program"
    ), ca
    assert ca["all_agree"] and ca["pre_state_match"], ca
    assert test_validator \
        ._multisig_confidential_credits_leg_ok(ca), ca
    assert (
        ca["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), ca
    assert (
        ca["multisig_len"] == 355 and
        len(set(ca["members"])) == 3
    ), ca
    assert (
        ca["mint_len"] == 235 and
        ca["src_len_before"] == 165 and
        ca["src_len_after"] == 465 and
        ca["extension_type"] == 5 and
        ca["extension_len"] == 295
    ), ca
    assert (
        ca["src_owner"] == ca["multisig_account"] and
        ca["approved_after"] is False and
        ca["approved_decoded"] is None and
        ca["tail_zero_after_approved"] is None and
        ca["tail_zero_after_reallocate"] is True and
        ca["toggle_subdiscriminants"] == [9, 10, 11, 12] and
        ca["apply_pending_subdiscriminant"] == 8 and
        ca["empty_account_subdiscriminant"] == 4 and
        ca["extension_not_found_error_code"] == 48 and
        ca["allow_confidential_credits_after"] is False and
        ca["allow_non_confidential_credits_after"]
        is False and
        ca["pending_counter_after"] == 0
    ), ca
    assert (
        ca["supply_after"] == 961353 and
        ca["src_amount_after"] == 849337 and
        ca["dst_amount_after"] == 112016
    ), ca
    assert (
        [c["label"] for c in ca["cases"]] == [
'reallocate-one-member',
'reallocate-duplicate-member',
'reallocate-member-and-nonmember',
'reallocate-unsigned-beside-one-member',
'reallocate-wrong-owner',
'reallocate-two-members',
'reallocate-again-two-members',
'enable-confidential-credits-one-member',
'enable-confidential-credits-duplicate-member',
'enable-confidential-credits-member-and-nonmember',
'enable-confidential-credits-unsigned-beside-one',
'enable-confidential-credits-wrong-authority',
'enable-confidential-credits-two-members',
'enable-confidential-credits-three-members',
'disable-confidential-credits-one-member',
'disable-confidential-credits-wrong-authority',
'disable-confidential-credits-two-members',
'enable-non-confidential-credits-one-member',
'enable-non-confidential-credits-wrong-authority',
'enable-non-confidential-credits-two-members',
'disable-non-confidential-credits-one-member',
'disable-non-confidential-credits-duplicate',
'disable-non-confidential-credits-wrong-authority',
'disable-non-confidential-credits-two-members',
'disable-non-confidential-credits-three-members',
'apply-pending-one-member',
'apply-pending-duplicate-member',
'apply-pending-member-and-nonmember',
'apply-pending-unsigned-beside-one-member',
'apply-pending-wrong-authority',
'apply-pending-two-members',
'apply-pending-three-members',
'apply-pending-counter-seven-two-members',
'empty-account-one-member-no-proof',
'empty-account-duplicate-member-no-proof',
'empty-account-member-and-nonmember-no-proof',
'empty-account-unsigned-beside-one-no-proof',
'empty-account-wrong-authority-no-proof',
'empty-account-two-members-no-proof',
'empty-account-three-members-no-proof',
'empty-account-offset-zero-non-context',
'empty-account-offset-negative-no-proof',
'transfer-checked-two-members',
'transfer-checked-one-member',
'transfer-plain-two-members',
'mint-to-destination',
'burn-checked-two-members',
'freeze-source',
'transfer-checked-frozen-two-members',
'apply-pending-frozen-two-members',
'enable-confidential-credits-frozen-two-members',
'empty-account-frozen-two-members-no-proof',
'thaw-source',
'transfer-checked-after-thaw-two-members']
    ), ca
    assert (
        [c["actual_ok"] for c in ca["cases"]] == [
False,
False,
False,
False,
False,
True,
True,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
False,
True,
False,
True,
True,
True,
True,
False,
False,
False,
False,
True,
True]
    ), ca


def check_token_2022_multisig_confidential_send(out):
    ca = out["token_2022_multisig_confidential_send"]
    assert (
        ca["preload"] == "agave genesis --bpf-program"
    ), ca
    assert ca["all_agree"] and ca["pre_state_match"], ca
    assert test_validator \
        ._multisig_confidential_send_leg_ok(ca), ca
    assert (
        ca["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), ca
    assert (
        ca["multisig_len"] == 355 and
        len(set(ca["members"])) == 3
    ), ca
    assert (
        ca["mint_len"] == 235 and
        ca["src_len_before"] == 165 and
        ca["src_len_after"] == 465 and
        ca["extension_type"] == 5 and
        ca["extension_len"] == 295
    ), ca
    assert (
        ca["src_owner"] == ca["multisig_account"] and
        ca["approved_after"] is False and
        ca["approved_decoded"] is None and
        ca["tail_zero_after_approved"] is None and
        ca["tail_zero_after_reallocate"] is True and
        ca["transfer_subdiscriminant"] == 7 and
        ca["transfer_with_fee_subdiscriminant"] == 13 and
        ca["extension_not_found_error_code"] == 48 and
        ca["confidential_send_landed_after"] is False
    ), ca
    assert (
        ca["supply_after"] == 961353 and
        ca["src_amount_after"] == 849337 and
        ca["dst_amount_after"] == 112016
    ), ca
    assert (
        [c["label"] for c in ca["cases"]] == [
'reallocate-one-member',
 'reallocate-duplicate-member',
 'reallocate-member-and-nonmember',
 'reallocate-unsigned-beside-one-member',
 'reallocate-wrong-owner',
 'reallocate-two-members',
 'reallocate-again-two-members',
 'confidential-send-one-member-no-proof',
 'confidential-send-duplicate-member-no-proof',
 'confidential-send-member-and-nonmember-no-proof',
 'confidential-send-unsigned-beside-one-no-proof',
 'confidential-send-wrong-authority-no-proof',
 'confidential-send-two-members-no-proof',
 'confidential-send-three-members-no-proof',
 'confidential-send-offset-zero-sysvar-no-proof',
 'confidential-send-offset-negative-no-proof',
 'confidential-send-offsets-all-one-no-proof',
 'confidential-send-offsets-reversed-no-proof',
 'confidential-send-to-self-two-members-no-proof',
 'confidential-send-wrong-mint-two-members-no-proof',
 'confidential-send-proof-account-dst-no-proof',
 'confidential-send-with-fee-one-member-no-proof',
 'confidential-send-with-fee-duplicate-member-no-proof',
 'confidential-send-with-fee-member-and-nonmember-no-proof',
 'confidential-send-with-fee-unsigned-beside-one-no-proof',
 'confidential-send-with-fee-wrong-authority-no-proof',
 'confidential-send-with-fee-two-members-no-proof',
 'confidential-send-with-fee-three-members-no-proof',
 'confidential-send-with-fee-offset-zero-sysvar-no-proof',
 'confidential-send-with-fee-offset-negative-no-proof',
 'confidential-send-with-fee-offsets-all-one-no-proof',
 'confidential-send-with-fee-offsets-reversed-no-proof',
 'confidential-send-with-fee-to-self-two-members-no-proof',
 'confidential-send-with-fee-wrong-mint-two-members-no-proof',
 'confidential-send-with-fee-proof-account-dst-no-proof',
 'confidential-send-unknown-subdiscriminant-14',
 'confidential-send-unknown-subdiscriminant-99',
 'confidential-send-truncated-data-two-members',
 'confidential-send-with-fee-truncated-data-two-members',
 'confidential-send-trailing-byte-two-members',
 'confidential-send-with-fee-trailing-byte-two-members',
 'approve-account-unconfigured-by-confidential-authority',
 'transfer-checked-two-members',
 'transfer-checked-one-member',
 'transfer-plain-two-members',
 'mint-to-destination',
 'burn-checked-two-members',
 'freeze-source',
 'transfer-checked-frozen-two-members',
 'confidential-send-frozen-two-members-no-proof',
 'confidential-send-with-fee-frozen-two-members-no-proof',
 'thaw-source',
 'transfer-checked-after-thaw-two-members',
 'confidential-send-after-thaw-two-members-no-proof']
    ), ca
    assert (
        [c["actual_ok"] for c in ca["cases"]] == [
False,
 False,
 False,
 False,
 False,
 True,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 True,
 False,
 False,
 False,
 True,
 True,
 False]
    ), ca
    assert (
        [c["signers"] for c in ca["cases"]] == [
['member_a'],
 ['member_a'],
 ['member_a', 'mallory'],
 ['member_b'],
 ['holder'],
 ['member_a', 'member_b'],
 ['member_b', 'member_c'],
 ['member_a'],
 ['member_a'],
 ['member_a', 'mallory'],
 ['member_b'],
 ['holder'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b', 'member_c'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_b', 'member_c'],
 ['member_a', 'member_b'],
 ['member_a', 'member_c'],
 ['member_b', 'member_c'],
 ['member_a'],
 ['member_a'],
 ['member_a', 'mallory'],
 ['member_b'],
 ['holder'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b', 'member_c'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_b', 'member_c'],
 ['member_a', 'member_b'],
 ['member_a', 'member_c'],
 ['member_b', 'member_c'],
 ['member_a', 'member_b'],
 ['member_b', 'member_c'],
 ['member_a', 'member_b'],
 ['member_b', 'member_c'],
 ['member_a', 'member_c'],
 ['member_b', 'member_c'],
 ['new_key'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['member_b', 'member_c'],
 ['mint_key'],
 ['member_a', 'member_b'],
 ['freeze_key'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_b', 'member_c'],
 ['freeze_key'],
 ['member_b', 'member_c'],
 ['member_a', 'member_b']]
    ), ca


def check_token_2022_multisig_confidential_fee_mint_burn(out):
    cf = out["token_2022_multisig_confidential_fee_mint_burn"]
    assert (
        cf["preload"] == "agave genesis --bpf-program"
    ), cf
    assert cf["all_agree"] and cf["pre_state_match"], cf
    assert test_validator \
        ._multisig_confidential_fee_mint_burn_leg_ok(cf), cf
    assert (
        cf["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), cf
    assert (
        cf["multisig_len"] == 355 and
        len(set(cf["members"])) == 3
    ), cf
    assert (
        cf["mint_len"] == 680 and
        cf["spare_len"] == 499 and
        cf["account_len"] == 178
    ), cf
    assert (
        cf["fee_authority_before"] ==
        cf["multisig_account"] and
        cf["fee_authority_rotated_to"] !=
        cf["multisig_account"] and
        cf["fee_authority_after"] is None and
        cf["fee_authority_decoded"] is None
    ), cf
    assert (
        cf["harvest_enabled_after"] is True and
        cf["harvest_enabled_decoded"] is True and
        cf["fee_elgamal_after_hex"] ==
        cf["fee_elgamal_decoded_hex"] and
        cf["decryptable_after_hex"] ==
        cf["decryptable_decoded_hex"] and
        cf["spare_fee_authority_after"] ==
        cf["multisig_account"]
    ), cf
    assert (
        cf["authority_type"] == 11 and
        cf["harvest_disabled_error_code"] == 56 and
        cf["invalid_combination_error_code"] == 51 and
        cf["illegal_conversion_error_code"] == 65
    ), cf
    assert (
        cf["supply_after"] == 0 and
        cf["src_amount_after"] == 0 and
        cf["dst_amount_after"] == 0 and
        cf["fee_epoch"] == cf["epoch_after"]
    ), cf
    assert (
        [c["label"] for c in cf["cases"]] == [
'initialize-spare-fee-no-authority',
'initialize-spare-fee-again-overwrites',
'initialize-spare-mint-burn',
'initialize-spare-mint-burn-overwrites',
'initialize-mint-spare-invalid-combination',
'initialize-again-fee-on-mint',
'initialize-again-mint-burn-on-mint',
'fee-unknown-subdiscriminant',
'mint-burn-unknown-subdiscriminant',
'mint-to-plain-conversion',
'mint-to-checked-wrong-decimals-conversion',
'burn-plain-zero-conversion',
'burn-checked-wrong-decimals',
'burn-checked-zero-conversion',
'freeze-source',
'mint-to-frozen',
'burn-zero-frozen',
'thaw-source',
'harvest-enabled-source-skipped',
'disable-one-member',
'disable-duplicate-member',
'disable-member-and-nonmember',
'disable-unsigned-beside-one-member',
'disable-wrong-authority',
'disable-two-members',
'harvest-disabled-source',
'harvest-disabled-no-sources',
'enable-two-members',
'harvest-enabled-no-sources',
'update-decryptable-one-member',
'update-decryptable-duplicate-member',
'update-decryptable-member-and-nonmember',
'update-decryptable-unsigned-beside-one',
'update-decryptable-wrong-authority',
'update-decryptable-two-members',
'apply-pending-burn-one-member',
'apply-pending-burn-wrong-authority',
'apply-pending-burn-two-members',
'rotate-fee-one-member',
'rotate-fee-wrong-authority',
'rotate-fee-two-members-to-new-key',
'disable-by-former-multisig',
'disable-by-new-key',
'harvest-disabled-by-new-key',
'rotate-back-by-new-key-to-multisig',
'enable-two-members-again',
'clear-fee-one-member',
'clear-fee-wrong-authority',
'clear-fee-two-members',
'disable-after-clear',
'enable-after-clear',
'rotate-after-clear',
'clear-again-after-clear',
'harvest-after-clear']
    ), cf
    assert all(
        c["state_match"] and c["lamports_match"]
        for c in cf["cases"]
    ), cf
    assert all(
        c["unchanged"] for c in cf["cases"]
        if not c["actual_ok"]
    ), cf


def check_token_2022_multisig_scaled_ui_amount_schedule(out):
    su = out[
        "token_2022_multisig_scaled_ui_amount_schedule"]
    assert (
        su["preload"] == "agave genesis --bpf-program"
    ), su
    assert su["all_agree"] and su["pre_state_match"], su
    assert (
        su["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), su
    assert (
        su["multisig_len"] == 355 and
        len(set(su["members"])) == 3
    ), su
    assert (
        su["mint_len"] == 226 and su["account_len"] == 165
    ), su
    assert (
        su["multiplier_authority_before"] ==
        su["multisig_account"] and
        su["multiplier_authority_after"] is None and
        su["multiplier_authority_decoded"] is None
    ), su
    assert (
        su["initial_multiplier"] == 2.5 and
        su["scheduled_multiplier"] == 3.3 and
        su["overwritten_multiplier"] == 10.0 and
        su["overwrite_multiplier"] == 5.0 and
        su["cleared_multiplier"] == 6.25 and
        su["tiny_multiplier"] == 1e-06 and
        su["smallest_normal_multiplier"] ==
        2.2250738585072014e-308 and
        su["largest_subnormal_multiplier"] ==
        2.225073858507201e-308 and
        su["smallest_subnormal_multiplier"] == 5e-324 and
        su["first_delay_seconds"] == 15 and
        su["overwritten_delay_seconds"] == 15 and
        su["overwrite_delay_seconds"] == 24 and
        su["cleared_delay_seconds"] == 25 and
        su["multiplier_after"] == 5.0 and
        su["multiplier_decoded"] == 5.0 and
        su["new_multiplier_after"] == 6.25 and
        su["new_multiplier_decoded"] == 6.25 and
        su["effective_timestamp_after"] ==
        su["cleared_effective_timestamp"] and
        su["effective_timestamp_decoded"] ==
        su["cleared_effective_timestamp"]
    ), su
    assert (
        su["clock_at_start"] <
        su["first_effective_timestamp"] <
        su["overwritten_effective_timestamp"] <
        su["overwrite_effective_timestamp"] <
        su["cleared_effective_timestamp"] <=
        su["clock_at_end"]
    ), su
    assert (
        [w["label"] for w in su["waits"]] == [
            "amount-to-ui-amount-after-effective",
            "amount-to-ui-amount-after-overwritten-timestamp",
            "amount-to-ui-amount-after-overwrite-effective",
            "amount-to-ui-amount-cleared-after-effective"]
        and [w["target_timestamp"] for w in su["waits"]] == [
            su["first_effective_timestamp"],
            su["overwritten_effective_timestamp"],
            su["overwrite_effective_timestamp"],
            su["cleared_effective_timestamp"]]
        and all(
            w["clock_before_wait"] < w["target_timestamp"]
            <= w["clock_after_wait"] for w in su["waits"])
    ), su
    by_label = {c["label"]: c for c in su["cases"]}
    assert all(
        by_label[label]["clock_before_send"] < target
        for label, target in {
            "amount-to-ui-amount-pending":
                su["first_effective_timestamp"],
            "ui-amount-to-amount-pending":
                su["first_effective_timestamp"],
            "amount-to-ui-amount-overwritten-pending":
                su["overwritten_effective_timestamp"],
            "amount-to-ui-amount-overwrite-pending":
                su["overwrite_effective_timestamp"],
            "amount-to-ui-amount-after-overwritten-timestamp":
                su["overwrite_effective_timestamp"],
            "amount-to-ui-amount-cleared-pending":
                su["cleared_effective_timestamp"],
        }.items()
    ), su
    assert all(
        c["clock_before_send"] >= c["wait_until"]
        for c in su["cases"] if c["wait_until"] is not None
    ), su
    assert (
        su["invalid_scale_error_code"] == 66 and
        su["no_authority_error_code"] == 29 and
        su["authority_not_supported_error_code"] == 15
    ), su
    assert (
        su["supply_after"] == 1000007 and
        su["src_amount_after"] == 899997 and
        su["dst_amount_after"] == 100010
    ), su
    assert (
        su["mint_tail_hex"] ==
        "0119003800" + "00" * 32 + struct.pack(
            "<dqd", 5.0,
            su["cleared_effective_timestamp"], 6.25).hex()
    ), su
    assert (
        [c["label"] for c in su["cases"]] == [
        'amount-to-ui-amount-initial',
        'ui-amount-to-amount-initial',
        'schedule-one-member', 'schedule-duplicate-member',
        'schedule-member-and-nonmember',
        'schedule-unsigned-beside-one-member',
        'schedule-wrong-authority', 'schedule-two-members',
        'amount-to-ui-amount-pending',
        'ui-amount-to-amount-pending',
        'amount-to-ui-amount-after-effective',
        'amount-to-ui-amount-truncated-after-effective',
        'ui-amount-to-amount-after-effective',
        'schedule-overwritten-two-members',
        'amount-to-ui-amount-overwritten-pending',
        'schedule-overwrite-two-members',
        'amount-to-ui-amount-overwrite-pending',
        'amount-to-ui-amount-after-overwritten-timestamp',
        'amount-to-ui-amount-after-overwrite-effective',
        'ui-amount-to-amount-after-overwrite-effective',
        'update-smallest-subnormal-two-members',
        'update-largest-subnormal-two-members',
        'update-infinite-two-members',
        'update-negative-zero-two-members',
        'update-smallest-normal-two-members',
        'amount-to-ui-amount-smallest-normal',
        'ui-amount-to-amount-smallest-normal-zero',
        'ui-amount-to-amount-smallest-normal-overflow',
        'update-tiny-two-members',
        'amount-to-ui-amount-tiny',
        'amount-to-ui-amount-tiny-truncates-to-zero',
        'ui-amount-to-amount-tiny',
        'update-negative-timestamp-two-members',
        'amount-to-ui-amount-restored',
        'schedule-before-clear-two-members',
        'clear-one-member', 'clear-duplicate-member',
        'clear-member-and-nonmember',
        'clear-unsigned-beside-one-member',
        'clear-wrong-authority',
        'clear-two-members-with-pending',
        'amount-to-ui-amount-cleared-pending',
        'amount-to-ui-amount-cleared-after-effective',
        'ui-amount-to-amount-cleared-after-effective',
        'update-after-clear-two-members',
        'rotate-after-clear-two-members',
        'transfer-checked-after-effective',
        'amount-to-ui-amount-final']
    ), su
    assert (
        [c["actual_ok"] for c in su["cases"]] == [
        True, True, False, False, False, False, False,
        True, True,
        True, True, True, True, True, True, True, True,
        True, True, True, False, False, False, False, True,
        True, True, False, True, True, True, True, True,
        True, True, False, False, False, False, False, True,
        True, True, True, False, False, True, True]
    ), su
    assert (
        [c["error_kind"] for c in su["cases"]] == [
        None, None, 'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, None,
        None, None, None, None, None, None, None, None,
        None, None, None, 'Custom', 'Custom', 'Custom',
        'Custom', None, None, None, 'InvalidArgument', None,
        None, None, None, None, None, None,
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, None,
        None, None, 'Custom', 'Custom', None, None]
    ), su
    assert (
        [c["error_code"] for c in su["cases"]] == [
        None, None, None, None, None, None, 4, None,
        None, None,
        None, None, None, None, None, None, None, None,
        None, None, 66, 66, 66, 66, None, None, None, None,
        None, None, None, None, None, None, None, None,
        None, None, None, 4, None, None, None, None, 29, 15,
        None, None]
    ), su
    assert (
        [c["signers"] for c in su["cases"]] == [
        [], [], ['member_a'], ['member_a'],
        ['member_a',
        'mallory'], ['member_a'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], [], [], [], [], [],
        ['member_b', 'member_c'], [], ['member_a',
        'member_c'], [], [], [], [], ['member_a',
        'member_b'], ['member_a', 'member_c'], ['member_b',
        'member_c'], ['member_a', 'member_b'], ['member_a',
        'member_b'], [], [], [], ['member_b', 'member_c'],
        [], [], [], ['member_a', 'member_c'], [],
        ['member_a', 'member_b'], ['member_a'],
        ['member_a'], ['member_a', 'mallory'], ['member_a'],
        ['member_a', 'member_b'], ['member_b', 'member_c'],
        [], [], [], ['member_a', 'member_b'], ['member_a',
        'member_c'], ['holder'], []]
    ), su
    assert (
        [c["return_data_hex"] for c in su["cases"]]
        == [
        '322e35', '3f420f0000000000', None, None,
        None, None, None,
        None, '322e35', '3f420f0000000000', '332e33',
        '322e3936393939', '9cbb0d0000000000', None,
        '332e33', None, '332e33', '332e33', '35',
        '3f420f0000000000', None, None, None, None, None,
        '30', '0000000000000000', None, None,
        '302e303030303031', '30', '40420f0000000000', None,
        '35', None, None, None, None, None, None, None,
        '35', '362e3235', '40420f0000000000', None, None,
        None, '352e363234393831']
    ), su
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"]
        for c in su["cases"]
    ), su
    assert all(
        c["unchanged"] for c in su["cases"]
        if not c["actual_ok"]
    ), su


def check_token_2022_multisig_scaled_ui_amount_transfer_fee(out):
    st = out[
        "token_2022_multisig_scaled_ui_amount_transfer_fee"]
    assert (
        st["preload"] == "agave genesis --bpf-program"
    ), st
    assert st["all_agree"] and st["pre_state_match"], st
    assert (
        st["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), st
    assert (
        st["multisig_len"] == 355 and
        len(set(st["members"])) == 3
    ), st
    assert (
        st["mint_len"] == 338 and st["account_len"] == 178
    ), st
    assert (
        st["multiplier_authority_before"] ==
        st["multisig_account"] and
        st["config_authority_before"] ==
        st["multisig_account"] and
        st["withdraw_authority_before"] ==
        st["multisig_account"] and
        st["multiplier_authority_after"] is None and
        st["config_authority_after"] is None and
        st["withdraw_authority_after"] is None and
        st["multiplier_authority_decoded"] is None and
        st["config_authority_decoded"] is None and
        st["withdraw_authority_decoded"] is None
    ), st
    assert (
        st["initial_multiplier"] == 2.5 and
        st["scheduled_multiplier"] == 3.3 and
        st["cleared_multiplier"] == 6.25 and
        st["first_delay_seconds"] == 20 and
        st["cleared_delay_seconds"] == 20 and
        st["multiplier_after"] == 3.3 and
        st["multiplier_decoded"] == 3.3 and
        st["new_multiplier_after"] == 6.25 and
        st["new_multiplier_decoded"] == 6.25 and
        st["effective_timestamp_after"] ==
        st["cleared_effective_timestamp"] and
        st["effective_timestamp_decoded"] ==
        st["cleared_effective_timestamp"]
    ), st
    assert (
        st["clock_at_start"] <
        st["first_effective_timestamp"] <
        st["cleared_effective_timestamp"] <=
        st["clock_at_end"]
    ), st
    assert (
        [w["label"] for w in st["waits"]] == [
            "amount-to-ui-amount-after-effective",
            "amount-to-ui-amount-cleared-after-effective"]
        and [w["target_timestamp"] for w in st["waits"]] == [
            st["first_effective_timestamp"],
            st["cleared_effective_timestamp"]]
        and all(
            w["clock_before_wait"] < w["target_timestamp"]
            <= w["clock_after_wait"] for w in st["waits"])
    ), st
    by_label = {c["label"]: c for c in st["cases"]}
    assert all(
        by_label[label]["clock_before_send"] < target
        for label, target in {
            "amount-to-ui-amount-pending":
                st["first_effective_timestamp"],
            "transfer-with-fee-pending":
                st["first_effective_timestamp"],
            "transfer-with-fee-wrong-fee-pending":
                st["first_effective_timestamp"],
            "harvest-dst-withheld-before-effective":
                st["first_effective_timestamp"],
            "amount-to-ui-amount-cleared-pending":
                st["cleared_effective_timestamp"],
            "transfer-with-fee-cleared-pending":
                st["cleared_effective_timestamp"],
            "transfer-plain-cleared-pending":
                st["cleared_effective_timestamp"],
        }.items()
    ), st
    assert all(
        c["clock_before_send"] >= c["wait_until"]
        for c in st["cases"] if c["wait_until"] is not None
    ), st
    assert (
        st["mint_required_error_code"] == 31 and
        st["fee_mismatch_error_code"] == 32 and
        st["invalid_scale_error_code"] == 66 and
        st["no_authority_error_code"] == 29
    ), st
    assert (
        st["fee_basis_points"] == 250 and
        st["fee_maximum"] == 4000 and
        st["epoch_after"] == st["fee_epoch"] and
        st["new_fee_basis_points"] == 500 and
        st["new_fee_maximum"] == 9000 and
        st["rotated_fee_basis_points"] == 400 and
        st["rotated_fee_maximum"] == 7000 and
        st["new_fee_epoch"] == st["fee_epoch"] + 2 and
        st["older_fee_decoded"] ==
        [st["fee_epoch"], 4000, 250] and
        st["newer_fee_decoded"] ==
        [st["fee_epoch"] + 2, 7000, 400] and
        st["mint_withheld_decoded"] == 0
    ), st
    assert (
        st["supply_after"] == 1000020 and
        st["src_amount_after"] == 639997 and
        st["dst_amount_after"] == 352009 and
        st["dst_withheld_after"] == 0 and
        st["fee_dst_amount_after"] == 8014 and
        st["mint_withheld_after"] == 0
    ), st
    assert (
        st["mint_tail_hex"] ==
        "01" + "01006c00" + "00" * 64
        + struct.pack("<Q", 0).hex()
        + struct.pack(
            "<QQH", st["fee_epoch"], 4000, 250).hex()
        + struct.pack(
            "<QQH", st["fee_epoch"] + 2, 7000, 400).hex()
        + "19003800" + "00" * 32 + struct.pack(
            "<dqd", 3.3,
            st["cleared_effective_timestamp"], 6.25).hex()
    ), st
    assert (
        [c["label"] for c in st["cases"]] == ['amount-to-ui-amount-initial',
        'transfer-plain-initial',
        'transfer-checked-capped-fee-initial',
        'amount-to-ui-amount-dst-initial',
        'schedule-one-member', 'schedule-duplicate-member',
        'schedule-member-and-nonmember',
        'schedule-unsigned-beside-one-member',
        'schedule-wrong-authority',
        'update-invalid-multiplier-one-member',
        'update-invalid-multiplier-two-members',
        'schedule-two-members', 'amount-to-ui-amount-pending',
        'transfer-with-fee-pending',
        'transfer-with-fee-wrong-fee-pending',
        'harvest-dst-withheld-before-effective',
        'amount-to-ui-amount-after-effective',
        'transfer-with-fee-after-effective',
        'withdraw-from-mint-one-member',
        'withdraw-from-mint-duplicate-member',
        'withdraw-from-mint-member-and-nonmember',
        'withdraw-from-mint-unsigned-beside-one-member',
        'withdraw-from-mint-wrong-authority',
        'withdraw-from-mint-two-members',
        'set-transfer-fee-one-member',
        'set-transfer-fee-duplicate-member',
        'set-transfer-fee-member-and-nonmember',
        'set-transfer-fee-unsigned-beside-one-member',
        'set-transfer-fee-wrong-authority',
        'set-transfer-fee-two-members',
        'transfer-with-fee-newer-fee-stated',
        'rotate-fee-config-two-members',
        'set-transfer-fee-by-former-multisig',
        'set-transfer-fee-by-new-authority',
        'rotate-withdraw-two-members',
        'withdraw-dst-withheld-by-former-multisig',
        'withdraw-dst-withheld-by-new-authority',
        'rotate-multiplier-two-members',
        'update-by-former-multisig',
        'schedule-before-clear-by-new-authority',
        'clear-multiplier-by-new-authority',
        'amount-to-ui-amount-cleared-pending',
        'transfer-with-fee-cleared-pending',
        'transfer-plain-cleared-pending',
        'amount-to-ui-amount-cleared-after-effective',
        'transfer-with-fee-after-cleared-effective',
        'transfer-with-fee-wrong-fee-after-clear',
        'update-after-clear-two-members',
        'harvest-dst-withheld-after-cleared-effective',
        'withdraw-from-mint-by-new-authority',
        'clear-fee-config-by-new-authority',
        'set-transfer-fee-after-clear',
        'clear-withdraw-by-new-authority',
        'withdraw-from-mint-after-clear']
    ), st
    assert (
        [c["actual_ok"] for c in st["cases"]] ==
            [True, False, True, True, False, False, False, False,
        False, False, False, True, True, True, False, True,
        True, True, False, False, False, False, False, True,
        False, False, False, False, False, True, False, True,
        False, True, True, False, True, True, False, True,
        True, True, True, False, True, True, False, False,
        True, True, True, False, True, False]
    ), st
    assert (
        [c["error_kind"] for c in st["cases"]] == [None, 'Custom', None, None,
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom',
        'MissingRequiredSignature', 'Custom', None, None,
        None, 'Custom', None, None, None,
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None,
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, 'Custom',
        None, 'Custom', None, None, 'Custom', None, None,
        'Custom', None, None, None, None, 'Custom', None,
        None, 'Custom', 'Custom', None, None, None, 'Custom',
        None, 'Custom']
    ), st
    assert (
        [c["error_code"] for c in st["cases"]] ==
            [None, 31, None, None, None, None, None, None, 4,
        None, 66, None, None, None, 32, None, None, None,
        None, None, None, None, 4, None, None, None, None,
        None, 4, None, 32, None, 4, None, None, 4, None, None,
        4, None, None, None, None, 31, None, None, 32, 29,
        None, None, None, 29, None, 29]
    ), st
    assert (
        [c["signers"] for c in st["cases"]] ==
            [[], ['holder'], ['holder'], [], ['member_a'],
        ['member_a'], ['member_a', 'mallory'], ['member_a'],
        ['member_a', 'member_b'], ['member_a'], ['member_a',
        'member_b'], ['member_a', 'member_b'], [], ['holder'],
        ['holder'], [], [], ['holder'], ['member_a'],
        ['member_a'], ['member_a', 'mallory'], ['member_a'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_c'], ['member_c'], ['member_c', 'mallory'],
        ['member_c'], ['member_b', 'member_c'], ['member_b',
        'member_c'], ['holder'], ['member_a', 'member_c'],
        ['member_a', 'member_b'], ['new_key'], ['member_b',
        'member_c'], ['member_a', 'member_b'], ['new_key'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['new_key'], ['new_key'], [], ['holder'], ['holder'],
        [], ['holder'], ['holder'], ['member_a', 'member_b'],
        [], ['new_key'], ['new_key'], ['new_key'],
        ['new_key'], ['new_key']]
    ), st
    assert (
        [c["return_data_hex"] for c in st["cases"]]
        == ['322e35', None, None, '302e343930303137', None, None,
        None, None, None, None, None, None, '322e35', None,
        None, None, '332e33', None, None, None, None, None,
        None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None,
        None, '332e33', None, None, '362e3235', None, None,
        None, None, None, None, None, None, None]
    ), st
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"]
        for c in st["cases"]
    ), st
    assert all(
        c["unchanged"] for c in st["cases"]
        if not c["actual_ok"]
    ), st



def check_token_2022_multisig_pausable_scaled_ui_amount(out):
    ps = out[
        "token_2022_multisig_pausable_scaled_ui_amount"]
    assert (
        ps["preload"] == "agave genesis --bpf-program"
    ), ps
    assert ps["all_agree"] and ps["pre_state_match"], ps
    assert (
        ps["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), ps
    assert (
        ps["multisig_len"] == 355 and
        len(set(ps["members"])) == 3
    ), ps
    assert (
        ps["mint_len"] == 263 and ps["account_len"] == 170
    ), ps
    assert (
        ps["pause_authority_before"] ==
        ps["multisig_account"] and
        ps["multiplier_authority_before"] ==
        ps["multisig_account"] and
        ps["pause_authority_after"] is None and
        ps["multiplier_authority_after"] is None and
        ps["pause_authority_decoded"] is None and
        ps["multiplier_authority_decoded"] is None and
        ps["paused_after"] is True and
        ps["paused_decoded"] == 1
    ), ps
    assert (
        ps["initial_multiplier"] == 2.5 and
        ps["scheduled_multiplier"] == 3.3 and
        ps["updated_multiplier"] == 4.0 and
        ps["cleared_multiplier"] == 6.25 and
        ps["first_delay_seconds"] == 20 and
        ps["cleared_delay_seconds"] == 20 and
        ps["multiplier_after"] == 4.0 and
        ps["multiplier_decoded"] == 4.0 and
        ps["new_multiplier_after"] == 6.25 and
        ps["new_multiplier_decoded"] == 6.25 and
        ps["effective_timestamp_after"] ==
        ps["cleared_effective_timestamp"] and
        ps["effective_timestamp_decoded"] ==
        ps["cleared_effective_timestamp"]
    ), ps
    assert (
        ps["clock_at_start"] <
        ps["first_effective_timestamp"] <
        ps["cleared_effective_timestamp"] <=
        ps["clock_at_end"]
    ), ps
    assert (
        [w["label"] for w in ps["waits"]] == [
            "amount-to-ui-amount-after-effective-while-paused",
            "amount-to-ui-amount-cleared-after-effective"
            "-while-paused"]
        and [w["target_timestamp"] for w in ps["waits"]] == [
            ps["first_effective_timestamp"],
            ps["cleared_effective_timestamp"]]
        and all(
            w["clock_before_wait"] < w["target_timestamp"]
            <= w["clock_after_wait"] for w in ps["waits"])
    ), ps
    by_label = {c["label"]: c for c in ps["cases"]}
    assert all(
        by_label[label]["clock_before_send"] < target
        for label, target in {
            "amount-to-ui-amount-pending-while-paused":
                ps["first_effective_timestamp"],
            "transfer-checked-pending-while-paused":
                ps["first_effective_timestamp"],
            "pause-by-new-authority":
                ps["cleared_effective_timestamp"],
            "clear-multiplier-authority-while-paused":
                ps["cleared_effective_timestamp"],
            "amount-to-ui-amount-cleared-pending-while-paused":
                ps["cleared_effective_timestamp"],
            "transfer-checked-cleared-pending-while-paused":
                ps["cleared_effective_timestamp"],
        }.items()
    ), ps
    assert all(
        c["clock_before_send"] >= c["wait_until"]
        for c in ps["cases"] if c["wait_until"] is not None
    ), ps
    assert (
        ps["mint_paused_error_code"] == 67 and
        ps["mint_required_error_code"] == 31 and
        ps["invalid_scale_error_code"] == 66 and
        ps["no_authority_error_code"] == 29 and
        ps["authority_not_supported_error_code"] == 15
    ), ps
    assert (
        ps["supply_after"] == 1000007 and
        ps["src_amount_after"] == 889994 and
        ps["dst_amount_after"] == 110013 and
        ps["src_tail_hex"] == "021b000000" and
        ps["dst_tail_hex"] == "021b000000" and
        ps["mint_tail_hex"] ==
        "01" + "19003800" + "00" * 32 + struct.pack(
            "<dqd", 4.0,
            ps["cleared_effective_timestamp"], 6.25).hex()
        + "1a002100" + "00" * 32 + "01"
    ), ps
    assert (
        [c["label"] for c in ps["cases"]] ==
        ['amount-to-ui-amount-initial', 'ui-amount-to-amount-initial',
        'get-account-data-size', 'transfer-plain-before-pause',
        'transfer-checked-before-pause',
        'amount-to-ui-amount-truncated', 'pause-one-member',
        'pause-duplicate-member', 'pause-member-and-nonmember',
        'pause-unsigned-beside-one-member', 'pause-wrong-authority',
        'pause-two-members', 'pause-again-three-members',
        'transfer-checked-while-paused', 'transfer-plain-while-paused',
        'mint-to-while-paused', 'burn-checked-while-paused',
        'amount-to-ui-amount-while-paused',
        'ui-amount-to-amount-while-paused', 'schedule-one-member',
        'schedule-duplicate-member', 'schedule-member-and-nonmember',
        'schedule-unsigned-beside-one-member',
        'schedule-wrong-authority',
        'update-invalid-multiplier-one-member',
        'update-invalid-multiplier-two-members',
        'schedule-two-members-while-paused',
        'amount-to-ui-amount-pending-while-paused',
        'transfer-checked-pending-while-paused',
        'amount-to-ui-amount-after-effective-while-paused',
        'transfer-checked-after-effective-while-paused',
        'resume-one-member', 'resume-wrong-authority',
        'resume-two-members', 'transfer-checked-after-resume',
        'rotate-pause-authority-two-members',
        'pause-by-former-multisig',
        'update-multiplier-by-multisig-after-pause-rotate',
        'amount-to-ui-amount-updated-after-pause-rotate',
        'rotate-multiplier-authority-two-members',
        'update-by-former-multisig',
        'schedule-before-clear-by-new-authority',
        'pause-by-new-authority',
        'clear-multiplier-authority-while-paused',
        'amount-to-ui-amount-cleared-pending-while-paused',
        'transfer-checked-cleared-pending-while-paused',
        'amount-to-ui-amount-cleared-after-effective-while-paused',
        'clear-pause-authority-while-paused', 'resume-after-clear',
        'update-after-clear', 'rotate-multiplier-authority-after-clear',
        'amount-to-ui-amount-after-both-clears',
        'transfer-plain-after-both-clears',
        'transfer-checked-after-both-clears-while-paused']
    ), ps
    assert (
        [c["actual_ok"] for c in ps["cases"]] ==
            [True, True, True, False, True, True, False, False, False, False, False,
        True, True, False, False, False, False, True, True, False,
        False, False, False, False, False, False, True, True, False,
        True, False, False, False, True, True, True, False, True, True,
        True, False, True, True, True, True, False, True, True, False,
        False, False, True, False, False]
    ), ps
    assert (
        [c["error_kind"] for c in ps["cases"]] ==
        [None, None, None, 'Custom', None, None, 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, None, 'Custom',
        'Custom', 'Custom', 'Custom', None, None,
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'Custom', 'MissingRequiredSignature', 'Custom', None, None,
        'Custom', None, 'Custom', 'MissingRequiredSignature', 'Custom',
        None, None, None, 'Custom', None, None, None, 'Custom', None,
        None, None, None, 'Custom', None, None, 'Custom', 'Custom',
        'Custom', None, 'Custom', 'Custom']
    ), ps
    assert (
        [c["error_code"] for c in ps["cases"]] ==
            [None, None, None, 31, None, None, None, None, None, None, 4, None,
        None, 67, 31, 67, 67, None, None, None, None, None, None, 4,
        None, 66, None, None, 67, None, 67, None, 4, None, None, None,
        4, None, None, None, 4, None, None, None, None, 67, None, None,
        15, 29, 15, None, 31, 67]
    ), ps
    assert (
        [c["signers"] for c in ps["cases"]] ==
            [[], [], [], ['holder'], ['holder'], [], ['member_a'], ['member_a'],
        ['member_a', 'mallory'], ['member_a'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b', 'member_c'],
        ['holder'], ['holder'], ['mint_key'], ['holder'], [], [],
        ['member_a'], ['member_a'], ['member_a', 'mallory'],
        ['member_a'], ['member_a', 'member_b'], ['member_a'],
        ['member_a', 'member_b'], ['member_a', 'member_b'], [],
        ['holder'], [], ['holder'], ['member_b'], ['member_b',
        'member_c'], ['member_b', 'member_c'], ['holder'], ['member_a',
        'member_c'], ['member_a', 'member_c'], ['member_a', 'member_b'],
        [], ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['new_key'], ['new_key'], ['new_key'], [], ['holder'], [],
        ['new_key'], ['new_key'], ['new_key'], ['new_key'], [],
        ['holder'], ['holder']]
    ), ps
    assert (
        [c["return_data_hex"] for c in ps["cases"]]
        == ['322e35', '3f420f0000000000', 'aa00000000000000', None, None,
        '322e323439393932', None, None, None, None, None, None, None,
        None, None, None, None, '322e323439393932', '3f420f0000000000',
        None, None, None, None, None, None, None, None, '322e35', None,
        '332e33', None, None, None, None, None, None, None, None, '34',
        None, None, None, None, None, '34', None, '362e3235', None,
        None, None, None, '362e3235', None, None]
    ), ps
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"]
        for c in ps["cases"]
    ), ps
    assert all(
        c["unchanged"] for c in ps["cases"]
        if not c["actual_ok"]
    ), ps


def check_token_2022_multisig_nontransferable_scaled_ui_amount(out):
    ns = out[
        "token_2022_multisig_nontransferable_scaled_ui_amount"]
    assert (
        ns["preload"] == "agave genesis --bpf-program"
    ), ns
    assert ns["all_agree"] and ns["pre_state_match"], ns
    assert (
        ns["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), ns
    assert (
        ns["multisig_len"] == 355 and
        len(set(ns["members"])) == 3
    ), ns
    assert (
        ns["mint_len"] == 230 and ns["account_len"] == 174
        and ns["ata_len"] == 174
    ), ns
    assert (
        ns["multiplier_authority_before"] ==
        ns["multisig_account"] and
        ns["multiplier_authority_after"] is None and
        ns["multiplier_authority_decoded"] is None
    ), ns
    assert (
        ns["initial_multiplier"] == 2.5 and
        ns["scheduled_multiplier"] == 3.3 and
        ns["cleared_multiplier"] == 6.25 and
        ns["first_delay_seconds"] == 20 and
        ns["cleared_delay_seconds"] == 20 and
        ns["multiplier_after"] == 3.3 and
        ns["multiplier_decoded"] == 3.3 and
        ns["new_multiplier_after"] == 6.25 and
        ns["new_multiplier_decoded"] == 6.25 and
        ns["effective_timestamp_after"] ==
        ns["cleared_effective_timestamp"] and
        ns["effective_timestamp_decoded"] ==
        ns["cleared_effective_timestamp"]
    ), ns
    assert (
        ns["clock_at_start"] <
        ns["first_effective_timestamp"] <
        ns["cleared_effective_timestamp"] <=
        ns["clock_at_end"]
    ), ns
    assert (
        [w["label"] for w in ns["waits"]] == [
            "amount-to-ui-amount-after-effective",
            "amount-to-ui-amount-cleared-after-effective"]
        and [w["target_timestamp"] for w in ns["waits"]] == [
            ns["first_effective_timestamp"],
            ns["cleared_effective_timestamp"]]
        and all(
            w["clock_before_wait"] < w["target_timestamp"]
            <= w["clock_after_wait"] for w in ns["waits"])
    ), ns
    by_label = {c["label"]: c for c in ns["cases"]}
    assert all(
        by_label[label]["clock_before_send"] < target
        for label, target in {
            "amount-to-ui-amount-pending":
                ns["first_effective_timestamp"],
            "transfer-checked-pending":
                ns["first_effective_timestamp"],
            "clear-multiplier-authority":
                ns["cleared_effective_timestamp"],
            "amount-to-ui-amount-cleared-pending":
                ns["cleared_effective_timestamp"],
            "transfer-checked-cleared-pending":
                ns["cleared_effective_timestamp"],
        }.items()
    ), ns
    assert all(
        c["clock_before_send"] >= c["wait_until"]
        for c in ns["cases"] if c["wait_until"] is not None
    ), ns
    assert (
        ns["non_transferable_error_code"] == 37 and
        ns["immutable_owner_error_code"] == 34 and
        ns["already_in_use_error_code"] == 6 and
        ns["invalid_scale_error_code"] == 66 and
        ns["no_authority_error_code"] == 29 and
        ns["authority_not_supported_error_code"] == 15
    ), ns
    assert (
        ns["supply_after"] == 1128000 and
        ns["src_amount_after"] == 990000 and
        ns["dst_amount_after"] == 103000 and
        ns["ata_amount_after"] == 35000 and
        ns["src_tail_hex"] == "020d00000007000000" and
        ns["dst_tail_hex"] == "020d00000007000000" and
        ns["ata_tail_hex"] == "02070000000d000000" and
        ns["mint_tail_hex"] ==
        "01" + "09000000" + "19003800" + "00" * 32
        + struct.pack(
            "<dqd", 3.3,
            ns["cleared_effective_timestamp"], 6.25).hex()
    ), ns
    assert (
        [c["label"] for c in ns["cases"]] ==
        ['amount-to-ui-amount-initial', 'ui-amount-to-amount-initial',
        'get-account-data-size', 'reinitialize-non-transferable',
        'reinitialize-scaled-ui-amount', 'transfer-plain-non-transferable',
        'transfer-checked-non-transferable', 'approve-checked-delegate',
        'delegate-transfer-checked-non-transferable', 'revoke-delegate',
        'set-authority-account-owner-immutable', 'mint-to-dst', 'burn-src',
        'burn-checked-dst', 'create-ata-non-transferable', 'mint-to-ata',
        'transfer-checked-to-ata', 'create-ata-non-transferable-again',
        'amount-to-ui-amount-truncated', 'schedule-one-member',
        'schedule-duplicate-member', 'schedule-member-and-nonmember',
        'schedule-unsigned-beside-one-member', 'schedule-wrong-authority',
        'update-invalid-multiplier-one-member',
        'update-invalid-multiplier-two-members', 'schedule-two-members',
        'amount-to-ui-amount-pending', 'transfer-checked-pending',
        'amount-to-ui-amount-after-effective',
        'transfer-checked-after-effective',
        'transfer-plain-after-effective',
        'rotate-multiplier-authority-one-member',
        'rotate-multiplier-authority-duplicate-member',
        'rotate-multiplier-authority-member-and-nonmember',
        'rotate-multiplier-authority-wrong-authority',
        'rotate-multiplier-authority-two-members',
        'update-by-former-multisig',
        'schedule-before-clear-by-new-authority',
        'clear-multiplier-authority', 'amount-to-ui-amount-cleared-pending',
        'transfer-checked-cleared-pending',
        'amount-to-ui-amount-cleared-after-effective', 'update-after-clear',
        'rotate-multiplier-authority-after-clear',
        'clear-multiplier-authority-again',
        'amount-to-ui-amount-after-clear',
        'ui-amount-to-amount-after-clear', 'transfer-plain-after-clear',
        'transfer-checked-after-clear', 'mint-to-dst-after-clear',
        'burn-checked-ata-after-clear',
        'approve-checked-delegate-after-clear',
        'revoke-delegate-after-clear']
    ), ns
    assert (
        [c["actual_ok"] for c in ns["cases"]] ==
        [True, True, True, False, False, False, False, True, False, True,
        False, True, True, True, True, True, False, False, True, False,
        False, False, False, False, False, False, True, True, False, True,
        False, False, False, False, False, False, True, False, True, True,
        True, False, True, False, False, False, True, True, False, False,
        True, True, True, True]
    ), ns
    assert (
        [c["error_kind"] for c in ns["cases"]] ==
        [None, None, None, 'Custom', 'Custom', 'Custom', 'Custom', None,
        'Custom', None, 'Custom', None, None, None, None, None, 'Custom',
        'IllegalOwner', None, 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', 'MissingRequiredSignature',
        'Custom', None, None, 'Custom', None, 'Custom', 'Custom',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, 'Custom', None, None,
        None, 'Custom', None, 'Custom', 'Custom', 'Custom', None, None,
        'Custom', 'Custom', None, None, None, None]
    ), ns
    assert (
        [c["error_code"] for c in ns["cases"]] ==
        [None, None, None, 6, 6, 37, 37, None, 37, None, 34, None, None,
        None, None, None, 37, None, None, None, None, None, None, 4, None,
        66, None, None, 37, None, 37, 37, None, None, None, 4, None, 4,
        None, None, None, 37, None, 29, 15, 15, None, None, 37, 37, None,
        None, None, None]
    ), ns
    assert (
        [c["signers"] for c in ns["cases"]] ==
        [[], [], [], [], [], ['holder'], ['holder'], ['holder'],
        ['mallory'], ['holder'], ['holder'], ['mint_key'], ['holder'],
        ['holder'], [], ['mint_key'], ['holder'], [], [], ['member_a'],
        ['member_a'], ['member_a', 'mallory'], ['member_a'],
        ['member_a', 'member_b'], ['member_a'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], [], ['holder'], [], ['holder'],
        ['holder'], ['member_c'], ['member_c'], ['member_c', 'mallory'],
        ['member_b', 'member_c'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['new_key'], ['new_key'], [], ['holder'],
        [], ['new_key'], ['new_key'], ['new_key'], [], [], ['holder'],
        ['holder'], ['mint_key'], ['ata_owner'], ['holder'], ['holder']]
    ), ns
    assert (
        [c["return_data_hex"] for c in ns["cases"]]
        == ['322e35', '3f420f0000000000', 'ae00000000000000', None, None, None,
        None, None, None, None, None, None, None, None, 'ae00000000000000',
        None, None, None, '322e323439393932', None, None, None, None, None,
        None, None, None, '322e35', None, '332e33', None, None, None, None,
        None, None, None, None, None, None, '332e33', None, '362e3235',
        None, None, None, '362e3235', '40420f0000000000', None, None, None,
        None, None, None]
    ), ns
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"]
        for c in ns["cases"]
    ), ns
    assert all(
        c["unchanged"] for c in ns["cases"]
        if not c["actual_ok"]
    ), ns


def check_token_2022_multisig_default_state_scaled_ui_amount(out):
    ds = out[
        "token_2022_multisig_default_state_scaled_ui_amount"]
    assert (
        ds["preload"] == "agave genesis --bpf-program"
    ), ds
    assert ds["all_agree"] and ds["pre_state_match"], ds
    assert (
        ds["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), ds
    assert (
        ds["multisig_len"] == 355 and
        len(set(ds["members"])) == 3
    ), ds
    assert (
        ds["mint_len"] == 231 and ds["account_len"] == 165
    ), ds
    assert (
        ds["freeze_authority_before"] ==
        ds["multisig_account"] and
        ds["multiplier_authority_before"] ==
        ds["multisig_account"] and
        ds["freeze_authority_after"] is None and
        ds["multiplier_authority_after"] is None and
        ds["multiplier_authority_decoded"] is None and
        ds["default_state_before"] == 2 and
        ds["default_state_after"] == 1 and
        ds["default_state_decoded"] == 1 and
        ds["src_state_after"] == 1 and
        ds["dst_state_after"] == 2 and
        ds["late_state_after"] == 1
    ), ds
    assert (
        ds["initial_multiplier"] == 2.5 and
        ds["scheduled_multiplier"] == 3.3 and
        ds["updated_multiplier"] == 4.0 and
        ds["cleared_multiplier"] == 6.25 and
        ds["first_delay_seconds"] == 20 and
        ds["cleared_delay_seconds"] == 20 and
        ds["multiplier_after"] == 4.0 and
        ds["multiplier_decoded"] == 4.0 and
        ds["new_multiplier_after"] == 6.25 and
        ds["new_multiplier_decoded"] == 6.25 and
        ds["effective_timestamp_after"] ==
        ds["cleared_effective_timestamp"] and
        ds["effective_timestamp_decoded"] ==
        ds["cleared_effective_timestamp"]
    ), ds
    assert (
        ds["clock_at_start"] <
        ds["first_effective_timestamp"] <
        ds["cleared_effective_timestamp"] <=
        ds["clock_at_end"]
    ), ds
    assert (
        [w["label"] for w in ds["waits"]] == [
            "amount-to-ui-amount-after-effective-while-frozen",
            "amount-to-ui-amount-cleared-after-effective"
            "-while-frozen"]
        and [w["target_timestamp"] for w in ds["waits"]] == [
            ds["first_effective_timestamp"],
            ds["cleared_effective_timestamp"]]
        and all(
            w["clock_before_wait"] < w["target_timestamp"]
            <= w["clock_after_wait"] for w in ds["waits"])
    ), ds
    by_label = {c["label"]: c for c in ds["cases"]}
    assert all(
        by_label[label]["clock_before_send"] < target
        for label, target in {
            "amount-to-ui-amount-pending-while-frozen":
                ds["first_effective_timestamp"],
            "transfer-checked-pending-to-frozen-dst":
                ds["first_effective_timestamp"],
            "clear-multiplier-authority-while-frozen":
                ds["cleared_effective_timestamp"],
            "amount-to-ui-amount-cleared-pending-while-frozen":
                ds["cleared_effective_timestamp"],
            "update-default-to-initialized-by-new-authority":
                ds["cleared_effective_timestamp"],
            "create-late-account":
                ds["cleared_effective_timestamp"],
            "transfer-plain-to-late":
                ds["cleared_effective_timestamp"],
        }.items()
    ), ds
    assert all(
        c["clock_before_send"] >= c["wait_until"]
        for c in ds["cases"] if c["wait_until"] is not None
    ), ds
    assert (
        ds["frozen_error_code"] == 17 and
        ds["mint_cannot_freeze_error_code"] == 16 and
        ds["invalid_scale_error_code"] == 66 and
        ds["no_authority_error_code"] == 29 and
        ds["authority_not_supported_error_code"] == 15
    ), ds
    assert (
        ds["supply_after"] == 1000000 and
        ds["src_amount_after"] == 887991 and
        ds["dst_amount_after"] == 100003 and
        ds["late_amount_after"] == 12006 and
        ds["src_tail_hex"] == "" and
        ds["dst_tail_hex"] == "" and
        ds["late_tail_hex"] == "" and
        ds["mint_tail_hex"] ==
        "01" + "06000100" + "01" + "19003800" + "00" * 32
        + struct.pack(
            "<dqd", 4.0,
            ds["cleared_effective_timestamp"], 6.25).hex()
    ), ds
    assert (
        [c["label"] for c in ds["cases"]] ==
        ['amount-to-ui-amount-initial-frozen',
        'ui-amount-to-amount-initial-frozen', 'get-account-data-size',
        'mint-to-frozen-src', 'thaw-src-one-member',
        'thaw-src-duplicate-member', 'thaw-src-member-and-nonmember',
        'thaw-src-unsigned-beside-one-member', 'thaw-src-wrong-authority',
        'thaw-src-two-members', 'mint-to-src', 'transfer-plain-to-frozen-dst',
        'transfer-checked-to-frozen-dst',
        'amount-to-ui-amount-while-dst-frozen',
        'schedule-one-member-while-frozen',
        'schedule-duplicate-member-while-frozen',
        'schedule-member-and-nonmember-while-frozen',
        'schedule-unsigned-beside-one-member-while-frozen',
        'schedule-wrong-authority-while-frozen',
        'update-invalid-multiplier-one-member',
        'update-invalid-multiplier-two-members',
        'schedule-two-members-while-frozen',
        'amount-to-ui-amount-pending-while-frozen',
        'transfer-checked-pending-to-frozen-dst',
        'amount-to-ui-amount-after-effective-while-frozen',
        'transfer-checked-after-effective-to-frozen-dst',
        'thaw-dst-one-member', 'thaw-dst-wrong-authority',
        'thaw-dst-two-members', 'transfer-checked-after-thaw',
        'freeze-dst-again-two-members', 'transfer-plain-to-refrozen-dst',
        'amount-to-ui-amount-while-refrozen',
        'rotate-freeze-authority-two-members', 'thaw-dst-by-former-multisig',
        'update-default-by-former-multisig',
        'update-multiplier-by-multisig-after-freeze-rotate',
        'rotate-multiplier-authority-two-members', 'update-by-former-multisig',
        'schedule-before-clear-by-new-authority',
        'clear-multiplier-authority-while-frozen',
        'amount-to-ui-amount-cleared-pending-while-frozen',
        'update-default-to-initialized-by-new-authority',
        'create-late-account', 'transfer-plain-to-late',
        'amount-to-ui-amount-cleared-after-effective-while-frozen',
        'clear-freeze-authority-by-new-authority',
        'thaw-stranded-dst-after-clear', 'update-default-after-clear',
        'update-multiplier-after-clear',
        'rotate-multiplier-authority-after-clear',
        'amount-to-ui-amount-after-both-clears-while-frozen',
        'transfer-plain-after-clears',
        'transfer-checked-to-stranded-frozen-dst']
    ), ds
    assert (
        [c["actual_ok"] for c in ds["cases"]] ==
        [True, True, True, False, False, False, False, False, False, True,
        True, False, False, True, False, False, False, False, False, False,
        False, True, True, False, True, False, False, False, True, True, True,
        False, True, True, False, False, True, True, False, True, True, True,
        True, True, True, True, True, False, False, False, False, True, True,
        False]
    ), ds
    assert (
        [c["error_kind"] for c in ds["cases"]] ==
        [None, None, None, 'Custom', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, None, 'Custom', 'Custom',
        None, 'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature', 'Custom',
        'MissingRequiredSignature', 'Custom', None, None, 'Custom', None,
        'Custom', 'MissingRequiredSignature', 'Custom', None, None, None,
        'Custom', None, None, 'Custom', 'Custom', None, None, 'Custom', None,
        None, None, None, None, None, None, None, 'Custom', 'Custom', 'Custom',
        'Custom', None, None, 'Custom']
    ), ds
    assert (
        [c["error_code"] for c in ds["cases"]] ==
        [None, None, None, 17, None, None, None, None, 4, None, None, 17, 17,
        None, None, None, None, None, 4, None, 66, None, None, 17, None, 17,
        None, 4, None, None, None, 17, None, None, 4, 4, None, None, 4, None,
        None, None, None, None, None, None, None, 16, 29, 29, 15, None, None,
        17]
    ), ds
    assert (
        [c["signers"] for c in ds["cases"]] ==
        [[], [], [], ['mint_key'], ['member_a'], ['member_a'], ['member_a',
        'mallory'], ['member_a'], ['member_a', 'member_b'], ['member_a',
        'member_b'], ['mint_key'], ['holder'], ['holder'], [], ['member_a'],
        ['member_a'], ['member_a', 'mallory'], ['member_a'], ['member_a',
        'member_b'], ['member_a'], ['member_a', 'member_b'], ['member_a',
        'member_b'], [], ['holder'], [], ['holder'], ['member_b'], ['member_b',
        'member_c'], ['member_b', 'member_c'], ['holder'], ['member_a',
        'member_c'], ['holder'], [], ['member_a', 'member_c'], ['member_a',
        'member_c'], ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b'], ['new_key'],
        ['new_key'], [], ['new_key'], ['late'], ['holder'], [], ['new_key'],
        ['new_key'], ['new_key'], ['new_key'], ['new_key'], [], ['holder'],
        ['holder']]
    ), ds
    assert (
        [c["return_data_hex"] for c in ds["cases"]]
        ==
        ['322e35', '3f420f0000000000', 'a500000000000000', None, None, None,
        None, None, None, None, None, None, None, '322e35', None, None, None,
        None, None, None, None, None, '322e35', None, '332e33', None, None,
        None, None, None, None, None, '332e33', None, None, None, None, None,
        None, None, None, '34', None, None, None, '362e3235', None, None, None,
        None, None, '362e3235', None, None]
    ), ds
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"]
        for c in ds["cases"]
    ), ds
    assert all(
        c["unchanged"] for c in ds["cases"]
        if not c["actual_ok"]
    ), ds


def check_token_2022_multisig_memo_scaled_ui_amount(out):
    ms = out["token_2022_multisig_memo_scaled_ui_amount"]
    assert (
        ms["preload"] == "agave genesis --bpf-program"
    ), ms
    assert ms["all_agree"] and ms["pre_state_match"], ms
    assert (
        ms["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb" and
        ms["memo_program_id"] ==
        "MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr"
    ), ms
    assert (
        ms["multisig_len"] == 355 and
        len(set(ms["members"])) == 3
    ), ms
    assert (
        ms["mint_len"] == 226 and ms["account_len"] == 171
    ), ms
    assert (
        ms["dst_owner_before"] == ms["multisig_account"] and
        ms["dst_owner_after"] == ms["new_key_account"] and
        ms["multiplier_authority_before"] ==
        ms["multisig_account"] and
        ms["multiplier_authority_after"] is None and
        ms["multiplier_authority_decoded"] is None and
        ms["memo_dst_after"] is False and
        ms["memo_dst_decoded"] is False
    ), ms
    assert (
        ms["initial_multiplier"] == 2.5 and
        ms["scheduled_multiplier"] == 3.3 and
        ms["updated_multiplier"] == 4.0 and
        ms["cleared_multiplier"] == 6.25 and
        ms["first_delay_seconds"] == 20 and
        ms["cleared_delay_seconds"] == 20 and
        ms["multiplier_after"] == 4.0 and
        ms["multiplier_decoded"] == 4.0 and
        ms["new_multiplier_after"] == 6.25 and
        ms["new_multiplier_decoded"] == 6.25 and
        ms["effective_timestamp_after"] ==
        ms["cleared_effective_timestamp"] and
        ms["effective_timestamp_decoded"] ==
        ms["cleared_effective_timestamp"]
    ), ms
    assert (
        ms["clock_at_start"] <
        ms["first_effective_timestamp"] <
        ms["cleared_effective_timestamp"] <=
        ms["clock_at_end"]
    ), ms
    assert (
        [w["label"] for w in ms["waits"]] == [
            "amount-to-ui-amount-after-effective-while-gated",
            "amount-to-ui-amount-cleared-after-effective"
            "-while-gated"]
        and [w["target_timestamp"] for w in ms["waits"]] == [
            ms["first_effective_timestamp"],
            ms["cleared_effective_timestamp"]]
        and all(
            w["clock_before_wait"] < w["target_timestamp"]
            <= w["clock_after_wait"] for w in ms["waits"])
    ), ms
    by_label = {c["label"]: c for c in ms["cases"]}
    assert all(
        by_label[label]["clock_before_send"] < target
        for label, target in {
            "amount-to-ui-amount-pending-while-gated":
                ms["first_effective_timestamp"],
            "transfer-checked-no-memo-pending":
                ms["first_effective_timestamp"],
            "transfer-checked-with-memo-pending":
                ms["first_effective_timestamp"],
            "clear-multiplier-authority-while-gated":
                ms["cleared_effective_timestamp"],
            "amount-to-ui-amount-cleared-pending-while-gated":
                ms["cleared_effective_timestamp"],
            "transfer-checked-no-memo-cleared-pending":
                ms["cleared_effective_timestamp"],
            "transfer-checked-with-memo-cleared-pending":
                ms["cleared_effective_timestamp"],
        }.items()
    ), ms
    assert all(
        c["clock_before_send"] >= c["wait_until"]
        for c in ms["cases"] if c["wait_until"] is not None
    ), ms
    assert (
        ms["memo_error_code"] == 36 and
        ms["clear_owner_error_code"] == 12 and
        ms["invalid_scale_error_code"] == 66 and
        ms["no_authority_error_code"] == 29 and
        ms["authority_not_supported_error_code"] == 15
    ), ms
    assert (
        ms["supply_after"] == 1000500 and
        ms["src_amount_after"] == 856072 and
        ms["dst_amount_after"] == 144428 and
        ms["src_tail_hex"] == "02" + "00" * 5 and
        ms["dst_tail_hex"] == "02" + "08000100" + "00" and
        ms["mint_tail_hex"] ==
        "01" + "19003800" + "00" * 32
        + struct.pack(
            "<dqd", 4.0,
            ms["cleared_effective_timestamp"], 6.25).hex()
    ), ms
    assert (
        [c["label"] for c in ms["cases"]] ==
        ['amount-to-ui-amount-initial', 'ui-amount-to-amount-initial',
        'get-account-data-size', 'mint-to-src',
        'transfer-checked-ungated-no-memo', 'enable-memo-one-member',
        'enable-memo-duplicate-member',
        'enable-memo-member-and-nonmember',
        'enable-memo-unsigned-beside-one-member',
        'enable-memo-wrong-authority', 'enable-memo-two-members',
        'enable-memo-again-other-pair', 'transfer-checked-no-memo',
        'transfer-plain-no-memo', 'transfer-checked-memo-not-immediate',
        'transfer-checked-with-memo', 'transfer-plain-with-memo',
        'mint-to-gated-dst-no-memo',
        'transfer-out-of-gated-dst-one-member',
        'transfer-out-of-gated-dst-no-memo-two-members',
        'amount-to-ui-amount-while-gated',
        'schedule-one-member-while-gated',
        'schedule-duplicate-member-while-gated',
        'schedule-member-and-nonmember-while-gated',
        'schedule-unsigned-beside-one-member-while-gated',
        'schedule-wrong-authority-while-gated',
        'update-invalid-multiplier-one-member',
        'update-invalid-multiplier-two-members',
        'schedule-two-members-while-gated',
        'amount-to-ui-amount-pending-while-gated',
        'transfer-checked-no-memo-pending',
        'transfer-checked-with-memo-pending',
        'amount-to-ui-amount-after-effective-while-gated',
        'transfer-checked-no-memo-after-effective',
        'update-multiplier-immediate-two-members',
        'rotate-multiplier-authority-two-members',
        'update-by-former-multisig',
        'disable-memo-two-members-after-multiplier-rotate',
        'transfer-checked-no-memo-after-disable',
        'enable-memo-again-two-members',
        'schedule-before-clear-by-new-authority',
        'clear-multiplier-authority-while-gated',
        'amount-to-ui-amount-cleared-pending-while-gated',
        'transfer-checked-no-memo-cleared-pending',
        'transfer-checked-with-memo-cleared-pending',
        'amount-to-ui-amount-cleared-after-effective-while-gated',
        'rotate-dst-owner-two-members',
        'disable-memo-by-former-multisig',
        'clear-dst-owner-by-new-authority',
        'transfer-checked-no-memo-still-gated',
        'disable-memo-by-new-authority',
        'transfer-checked-no-memo-after-owner-disable',
        'update-multiplier-after-clear',
        'rotate-multiplier-authority-after-clear']
    ), ms
    assert (
        [c["actual_ok"] for c in ms["cases"]] ==
        [True, True, True, True, True, False, False, False, False, False,
        True, True, False, False, False, True, True, True, False, True,
        True, False, False, False, False, False, False, False, True,
        True, False, True, True, False, True, True, False, True, True,
        True, True, True, True, False, True, True, True, False, False,
        False, True, True, False, False]
    ), ms
    assert (
        [c["error_kind"] for c in ms["cases"]] ==
        [None, None, None, None, None, 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, None, 'Custom',
        'Custom', 'Custom', None, None, None,
        'MissingRequiredSignature', None, None,
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'Custom', 'MissingRequiredSignature', 'Custom', None, None,
        'Custom', None, None, 'Custom', None, None, 'Custom', None,
        None, None, None, None, None, 'Custom', None, None, None,
        'Custom', 'Custom', 'Custom', None, None, 'Custom', 'Custom']
    ), ms
    assert (
        [c["error_code"] for c in ms["cases"]] ==
        [None, None, None, None, None, None, None, None, None, 4, None,
        None, 36, 36, 36, None, None, None, None, None, None, None,
        None, None, None, 4, None, 66, None, None, 36, None, None, 36,
        None, None, 4, None, None, None, None, None, None, 36, None,
        None, None, 4, 12, 36, None, None, 29, 15]
    ), ms
    assert (
        [c["signers"] for c in ms["cases"]] ==
        [[], [], [], ['mint_key'], ['holder'], ['member_a'],
        ['member_a'], ['member_a', 'mallory'], ['member_a'],
        ['mallory'], ['member_a', 'member_b'], ['member_b', 'member_c'],
        ['holder'], ['holder'], ['holder'], ['holder'], ['holder'],
        ['mint_key'], ['member_a'], ['member_a', 'member_b'], [],
        ['member_a'], ['member_a'], ['member_a', 'mallory'],
        ['member_a'], ['member_a', 'member_b'], ['member_a'],
        ['member_a', 'member_b'], ['member_a', 'member_b'], [],
        ['holder'], ['holder'], [], ['holder'], ['member_a',
        'member_b'], ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_c'], ['holder'], ['member_b', 'member_c'],
        ['new_key'], ['new_key'], [], ['holder'], ['holder'], [],
        ['member_a', 'member_c'], ['member_a', 'member_b'], ['new_key'],
        ['holder'], ['new_key'], ['holder'], ['new_key'], ['new_key']]
    ), ms
    assert (
        [c["return_data_hex"] for c in ms["cases"]]
        ==
        ['322e35', '3f420f0000000000', 'a500000000000000', None, None,
        None, None, None, None, None, None, None, None, None, '322e35',
        None, None, None, None, None, '322e35', None, None, None, None,
        None, None, None, None, '322e35', None, None, '332e33', None,
        None, None, None, None, None, None, None, None, '34', None,
        None, '362e3235', None, None, None, None, None, None, None, None]
    ), ms
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"]
        for c in ms["cases"]
    ), ms
    assert all(
        c["unchanged"] for c in ms["cases"]
        if not c["actual_ok"]
    ), ms


def check_token_2022_multisig_interest_default_state(out):
    ids = out[
        "token_2022_multisig_interest_default_state"]
    assert (
        ids["preload"] == "agave genesis --bpf-program"
    ), ids
    assert ids["all_agree"] and ids["pre_state_match"], ids
    assert (
        ids["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), ids
    assert (
        ids["multisig_len"] == 355 and
        len(set(ids["members"])) == 3
    ), ids
    assert (
        ids["mint_len"] == 227 and ids["account_len"] == 165
    ), ids
    assert (
        ids["freeze_authority_before"] ==
        ids["multisig_account"] and
        ids["rate_authority_before"] ==
        ids["multisig_account"] and
        ids["freeze_authority_after"] is None and
        ids["rate_authority_after"] is None and
        ids["rate_authority_decoded"] is None and
        ids["default_state_before"] == 2 and
        ids["default_state_after"] == 1 and
        ids["default_state_decoded"] == 1 and
        ids["src_state_after"] == 1 and
        ids["dst_state_after"] == 2 and
        ids["late_state_after"] == 1
    ), ids
    assert (
        ids["initial_rate"] == 500 and
        ids["updated_rate"] == 1000 and
        ids["rotated_rate"] == 250 and
        ids["final_rate"] == 750 and
        ids["current_rate_after"] == 750 and
        ids["current_rate_decoded"] == 750 and
        ids["initialization_timestamp"] <=
        ids["last_update_timestamp_after_first_update"] <=
        ids["last_update_timestamp_after"] <=
        ids["clock_at_end"] and
        ids["pre_update_average_rate_after_first_update"]
        == 500 and
        250 <= ids["pre_update_average_rate_after"] <= 1000
    ), ids
    assert ids["waits"] == [], ids
    assert (
        ids["frozen_error_code"] == 17 and
        ids["mint_cannot_freeze_error_code"] == 16 and
        ids["no_authority_error_code"] == 29 and
        ids["authority_not_supported_error_code"] == 15
    ), ids
    assert (
        ids["supply_after"] == 1000000 and
        ids["src_amount_after"] == 889994 and
        ids["dst_amount_after"] == 100003 and
        ids["late_amount_after"] == 10003 and
        ids["dst_delegate_after"] ==
        ids["delegate_account"] and
        ids["dst_delegated_amount_after"] == 50000 and
        ids["src_tail_hex"] == "" and
        ids["dst_tail_hex"] == "" and
        ids["late_tail_hex"] == "" and
        ids["mint_tail_hex"] ==
        "01" + "0a003400" + "00" * 32
        + struct.pack(
            "<qhqh", ids["initialization_timestamp"],
            ids["pre_update_average_rate_after"],
            ids["last_update_timestamp_after"], 750).hex()
        + "06000100" + "01"
    ), ids
    assert (
        [c["label"] for c in ids["cases"]] ==
        ['amount-to-ui-amount-initial-frozen',
        'ui-amount-to-amount-initial-frozen',
        'get-account-data-size', 'mint-to-frozen-src',
        'thaw-src-one-member', 'thaw-src-duplicate-member',
        'thaw-src-member-and-nonmember',
        'thaw-src-unsigned-beside-one-member',
        'thaw-src-wrong-authority', 'thaw-src-two-members',
        'mint-to-src', 'transfer-plain-to-frozen-dst',
        'transfer-checked-to-frozen-dst',
        'mint-to-frozen-dst',
        'amount-to-ui-amount-while-dst-frozen',
        'update-rate-one-member-while-frozen',
        'update-rate-duplicate-member-while-frozen',
        'update-rate-member-and-nonmember-while-frozen',
        'update-rate-unsigned-beside-one-member-while-frozen',
        'update-rate-wrong-authority-while-frozen',
        'update-rate-two-members-while-frozen',
        'update-default-one-member-while-frozen',
        'update-default-wrong-authority-while-frozen',
        'thaw-dst-one-member', 'thaw-dst-wrong-authority',
        'thaw-dst-two-members',
        'amount-to-ui-amount-after-thaw',
        'transfer-checked-after-thaw', 'approve-delegate-dst',
        'freeze-dst-again-two-members',
        'transfer-plain-to-refrozen-dst',
        'burn-from-frozen-dst',
        'approve-delegate-on-frozen-dst',
        'revoke-delegate-dst-while-frozen',
        'amount-to-ui-amount-while-refrozen',
        'rotate-freeze-authority-two-members',
        'thaw-dst-by-former-multisig',
        'update-default-by-former-multisig',
        'update-rate-by-multisig-after-freeze-rotate',
        'rotate-rate-authority-two-members',
        'update-rate-by-former-multisig',
        'update-rate-by-new-authority-while-frozen',
        'clear-rate-authority-while-frozen',
        'update-rate-after-clear',
        'rotate-rate-authority-after-clear',
        'amount-to-ui-amount-after-rate-clear-while-frozen',
        'update-default-to-initialized-by-new-authority',
        'create-late-account', 'transfer-plain-to-late',
        'clear-freeze-authority-by-new-authority',
        'thaw-stranded-dst-after-clear',
        'update-default-after-clear',
        'amount-to-ui-amount-after-both-clears-while-frozen',
        'transfer-checked-to-stranded-frozen-dst']
    ), ids
    assert (
        [c["actual_ok"] for c in ids["cases"]] ==
        [True, True, True, False, False, False, False, False,
        False, True, True, False, False, False, True, False,
        False, False, False, False, True, False, False, False,
        False, True, True, True, True, True, False, False,
        False, False, True, True, False, False, True, True,
        False, True, True, False, False, True, True, True,
        True, True, False, False, True, False]
    ), ids
    assert (
        [c["error_kind"] for c in ids["cases"]] ==
        [None, None, None, 'Custom',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, None,
        'Custom', 'Custom', 'Custom', None,
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None,
        'MissingRequiredSignature', 'Custom',
        'MissingRequiredSignature', 'Custom', None, None,
        None, None, None, 'Custom', 'Custom', 'Custom',
        'Custom', None, None, 'Custom', 'Custom', None, None,
        'Custom', None, None, 'Custom', 'Custom', None, None,
        None, None, None, 'Custom', 'Custom', None, 'Custom']
    ), ids
    assert (
        [c["error_code"] for c in ids["cases"]] ==
        [None, None, None, 17, None, None, None, None, 4,
        None, None, 17, 17, 17, None, None, None, None, None,
        4, None, None, 4, None, 4, None, None, None, None,
        None, 17, 17, 17, 17, None, None, 4, 4, None, None, 4,
        None, None, 29, 15, None, None, None, None, None, 16,
        29, None, 17]
    ), ids
    assert (
        [c["signers"] for c in ids["cases"]] ==
        [[], [], [], ['mint_key'], ['member_a'], ['member_a'],
        ['member_a', 'mallory'], ['member_a'], ['member_a',
        'member_b'], ['member_a', 'member_b'], ['mint_key'],
        ['holder'], ['holder'], ['mint_key'], [],
        ['member_a'], ['member_a'], ['member_a', 'mallory'],
        ['member_a'], ['member_a', 'member_b'], ['member_a',
        'member_b'], ['member_a'], ['member_a', 'member_b'],
        ['member_b'], ['member_b', 'member_c'], ['member_b',
        'member_c'], [], ['holder'], ['holder'], ['member_a',
        'member_c'], ['holder'], ['holder'], ['holder'],
        ['holder'], [], ['member_a', 'member_c'], ['member_a',
        'member_c'], ['member_a', 'member_b'], ['member_a',
        'member_b'], ['member_a', 'member_b'], ['member_a',
        'member_b'], ['new_key'], ['new_key'], ['new_key'],
        ['new_key'], [], ['new_key'], ['late'], ['holder'],
        ['new_key'], ['new_key'], ['new_key'], [], ['holder']]
    ), ids
    assert (
        [c["return_data_hex"] for c in ids["cases"]]
        ==
        ['31', '40420f0000000000', 'a500000000000000', None,
        None, None, None, None, None, None, None, None, None,
        None, '31', None, None, None, None, None, None, None,
        None, None, None, None, '31', None, None, None, None,
        None, None, None, '31', None, None, None, None, None,
        None, None, None, None, None, '31', None, None, None,
        None, None, None, '31', None]
    ), ids
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["interest_match"] and c["return_match"]
        for c in ids["cases"]
    ), ids
    assert all(
        c["unchanged"] for c in ids["cases"]
        if not c["actual_ok"]
    ), ids



def check_token_2022_multisig_nontransferable_transfer_fee(out):
    nf = out[
        "token_2022_multisig_nontransferable_transfer_fee"]
    assert (
        nf["preload"] == "agave genesis --bpf-program"
    ), nf
    assert nf["all_agree"] and nf["pre_state_match"], nf
    assert (
        nf["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), nf
    assert (
        nf["multisig_len"] == 355 and
        len(set(nf["members"])) == 3
    ), nf
    assert (
        nf["mint_len"] == 282 and
        nf["alt_mint_len"] == 282 and
        nf["account_len"] == 186 and nf["ata_len"] == 186
    ), nf
    assert (
        nf["config_authority_before"] ==
        nf["multisig_account"] and
        nf["withdraw_authority_before"] ==
        nf["multisig_account"] and
        nf["config_authority_after"] is None and
        nf["withdraw_authority_after"] is None and
        nf["config_authority_decoded"] is None and
        nf["withdraw_authority_decoded"] is None and
        nf["alt_config_authority_decoded"] ==
        nf["multisig_account"] and
        nf["alt_withdraw_authority_decoded"] ==
        nf["multisig_account"] and
        nf["alt_supply_after"] == 0 and
        nf["alt_withheld_decoded"] == 0 and
        nf["alt_older_fee_decoded"] ==
        [nf["fee_epoch"], 4000, 250] and
        nf["alt_newer_fee_decoded"] ==
        [nf["fee_epoch"], 4000, 250]
    ), nf
    assert (
        [s["step"] for s in nf["setup"]] ==
        ['create-multisig', 'create-mint',
        'create-alt_mint', 'create-src', 'create-dst',
        'create-fee_dst', 'initialize-multisig',
        'initialize-transfer-fee-config',
        'initialize-non-transferable', 'initialize-mint',
        'initialize-alt-non-transferable',
        'initialize-alt-transfer-fee-config',
        'initialize-alt-mint', 'initialize-src',
        'initialize-dst', 'initialize-fee-dst',
        'mint-src-amount', 'mint-dst-amount',
        'mint-fee-dst-amount']
        and all(s["err"] is None for s in nf["setup"])
    ), nf
    assert (
        nf["fee_basis_points"] == 250 and
        nf["fee_maximum"] == 4000 and
        nf["epoch_after"] == nf["fee_epoch"] and
        nf["new_fee_basis_points"] == 500 and
        nf["new_fee_maximum"] == 9000 and
        nf["rotated_fee_basis_points"] == 400 and
        nf["rotated_fee_maximum"] == 7000 and
        nf["new_fee_epoch"] == nf["fee_epoch"] + 2
    ), nf
    assert (
        nf["non_transferable_error_code"] == 37 and
        nf["immutable_owner_error_code"] == 34 and
        nf["already_in_use_error_code"] == 6 and
        nf["owner_mismatch_error_code"] == 4 and
        nf["no_authority_error_code"] == 29 and
        nf["authority_not_supported_error_code"] == 15
    ), nf
    assert (
        nf["supply_after"] == 1128013 and
        nf["src_amount_after"] == 990000 and
        nf["dst_amount_after"] == 103000 and
        nf["fee_dst_amount_after"] == 13 and
        nf["ata_amount_after"] == 35000 and
        nf["src_withheld_after"] == 0 and
        nf["dst_withheld_after"] == 0 and
        nf["fee_dst_withheld_after"] == 0 and
        nf["ata_withheld_after"] == 0 and
        nf["mint_withheld_after"] == 0 and
        nf["mint_withheld_decoded"] == 0 and
        nf["older_fee_decoded"] ==
        [nf["fee_epoch"], 4000, 250] and
        nf["newer_fee_decoded"] ==
        [nf["new_fee_epoch"], 7000, 400] and
        nf["src_tail_hex"] ==
        "020200080000000000000000000d00000007000000" and
        nf["dst_tail_hex"] ==
        "020200080000000000000000000d00000007000000" and
        nf["fee_dst_tail_hex"] ==
        "020200080000000000000000000d00000007000000" and
        nf["ata_tail_hex"] ==
        "02070000000200080000000000000000000d000000" and
        nf["mint_tail_hex"] ==
        "01" + "01006c00" + "00" * 64
        + struct.pack("<Q", 0).hex()
        + struct.pack(
            "<QQH", nf["fee_epoch"], 4000, 250).hex()
        + struct.pack(
            "<QQH", nf["new_fee_epoch"], 7000, 400).hex()
        + "09000000" and
        len(nf["alt_mint_tail_hex"]) == 234 and
        nf["alt_mint_tail_hex"].startswith(
            "010900000001006c00") and
        nf["alt_mint_tail_hex"].endswith(
            struct.pack("<Q", 0).hex()
            + struct.pack(
                "<QQH", nf["fee_epoch"], 4000, 250).hex()
            + struct.pack(
                "<QQH", nf["fee_epoch"], 4000, 250).hex())
    ), nf
    assert (
        [c["label"] for c in nf["cases"]] ==
        ['get-account-data-size',
        'reinitialize-transfer-fee-config',
        'reinitialize-non-transferable',
        'transfer-plain-non-transferable',
        'transfer-checked-non-transferable',
        'transfer-with-fee-correct-fee-non-transferable',
        'transfer-with-fee-wrong-fee-non-transferable',
        'transfer-with-fee-capped-fee-non-transferable',
        'approve-checked-delegate',
        'delegate-transfer-checked-non-transferable',
        'revoke-delegate',
        'set-authority-account-owner-immutable',
        'mint-to-dst', 'burn-src', 'burn-checked-dst',
        'create-ata-non-transferable-transfer-fee',
        'mint-to-ata', 'transfer-checked-to-ata',
        'create-ata-non-transferable-transfer-fee-again',
        'harvest-withheld-zero',
        'withdraw-withheld-accounts-one-member',
        'withdraw-withheld-accounts-duplicate-member',
        'withdraw-withheld-accounts-member-and-nonmember',
        'withdraw-withheld-accounts-unsigned-beside-one-member',
        'withdraw-withheld-accounts-wrong-authority',
        'withdraw-withheld-accounts-two-members',
        'withdraw-withheld-from-mint-two-members',
        'set-transfer-fee-one-member',
        'set-transfer-fee-wrong-authority',
        'set-transfer-fee-two-members',
        'transfer-with-fee-newer-fee-stated',
        'transfer-with-fee-older-fee-stated',
        'rotate-fee-config-two-members',
        'set-transfer-fee-by-former-multisig',
        'set-transfer-fee-by-new-authority',
        'withdraw-from-mint-by-multisig-after-config-rotate',
        'rotate-withdraw-two-members',
        'withdraw-from-mint-by-former-multisig',
        'withdraw-withheld-accounts-by-new-authority',
        'set-transfer-fee-by-new-authority-after-withdraw-rotate',
        'clear-fee-config-by-new-authority',
        'set-transfer-fee-after-clear',
        'rotate-fee-config-after-clear',
        'withdraw-from-mint-after-config-clear',
        'clear-withdraw-by-new-authority',
        'withdraw-from-mint-after-clear',
        'rotate-withdraw-after-clear',
        'harvest-withheld-after-clears',
        'transfer-plain-after-clears',
        'transfer-checked-after-clears',
        'mint-to-dst-after-clears',
        'burn-checked-ata-after-clears',
        'approve-checked-delegate-after-clears',
        'revoke-delegate-after-clears']
    ), nf
    assert (
        [c["actual_ok"] for c in nf["cases"]] ==
        [True, False, False, False, False, False, False,
        False, True, False, True, False, True, True, True,
        True, True, False, False, True, False, False,
        False, False, False, True, True, False, False,
        True, False, False, True, False, True, True, True,
        False, True, True, True, False, False, True, True,
        False, False, True, False, False, True, True,
        True, True]
    ), nf
    assert (
        [c["error_kind"] for c in nf["cases"]] ==
        [None, 'Custom', 'Custom', 'Custom', 'Custom',
        'Custom', 'Custom', 'Custom', None, 'Custom', None,
        'Custom', None, None, None, None, None, 'Custom',
        'IllegalOwner', None, 'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, None,
        'MissingRequiredSignature', 'Custom', None,
        'Custom', 'Custom', None, 'Custom', None, None,
        None, 'Custom', None, None, None, 'Custom',
        'Custom', None, None, 'Custom', 'Custom', None,
        'Custom', 'Custom', None, None, None, None]
    ), nf
    assert (
        [c["error_code"] for c in nf["cases"]] ==
        [None, 6, 6, 37, 37, 37, 37, 37, None, 37, None, 34,
        None, None, None, None, None, 37, None, None, None,
        None, None, None, 4, None, None, None, 4, None, 37,
        37, None, 4, None, None, None, 4, None, None, None,
        29, 15, None, None, 29, 15, None, 37, 37, None,
        None, None, None]
    ), nf
    assert (
        [c["signers"] for c in nf["cases"]] ==
        [[], [], [], ['holder'], ['holder'], ['holder'],
        ['holder'], ['holder'], ['holder'], ['mallory'],
        ['holder'], ['holder'], ['mint_key'], ['holder'],
        ['holder'], [], ['mint_key'], ['holder'], [], [],
        ['member_a'], ['member_a'], ['member_a', 'mallory'],
        ['member_a'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_b', 'member_c'],
        ['member_c'], ['member_a', 'member_b'],
        ['member_b', 'member_c'], ['holder'], ['holder'],
        ['member_a', 'member_c'], ['member_a', 'member_b'],
        ['new_key'], ['member_a', 'member_b'],
        ['member_b', 'member_c'], ['member_a', 'member_b'],
        ['new_key'], ['new_key'], ['new_key'], ['new_key'],
        ['new_key'], ['new_key'], ['new_key'], ['new_key'],
        ['new_key'], [], ['holder'], ['holder'],
        ['mint_key'], ['ata_owner'], ['holder'], ['holder']]
    ), nf
    assert (
        [c["return_data_hex"] for c in nf["cases"]] ==
        ['ba00000000000000', None, None, None, None, None,
        None, None, None, None, None, None, None, None,
        None, 'ba00000000000000', None, None, None, None,
        None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None,
        None, None]
    ), nf
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"] for c in nf["cases"]
    ), nf
    assert all(
        c["unchanged"] for c in nf["cases"]
        if not c["actual_ok"]
    ), nf

def check_token_2022_multisig_pausable_interest(out):
    pi = out["token_2022_multisig_pausable_interest"]
    assert (
        pi["preload"] == "agave genesis --bpf-program"
    ), pi
    assert pi["all_agree"] and pi["pre_state_match"], pi
    assert (
        pi["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), pi
    assert (
        pi["multisig_len"] == 355 and
        len(set(pi["members"])) == 3
    ), pi
    assert (
        pi["mint_len"] == 259 and
        pi["alt_mint_len"] == 259 and
        pi["account_len"] == 170
    ), pi
    assert (
        pi["pause_authority_before"] ==
        pi["multisig_account"] and
        pi["rate_authority_before"] ==
        pi["multisig_account"] and
        pi["pause_authority_after"] is None and
        pi["rate_authority_after"] is None and
        pi["pause_authority_decoded"] is None and
        pi["rate_authority_decoded"] is None and
        pi["alt_pause_authority_decoded"] ==
        pi["multisig_account"] and
        pi["alt_rate_authority_decoded"] ==
        pi["multisig_account"] and
        pi["alt_paused_decoded"] == 0 and
        pi["alt_current_rate_decoded"] == 500 and
        pi["alt_supply_after"] == 0 and
        pi["paused_after"] is True and
        pi["paused_decoded"] == 1 and
        pi["dst_state_after"] == 1 and
        pi["spare_closed"] is True and
        pi["holder_lamports_before"] == 0 and
        pi["holder_lamports_delta"] ==
        pi["spare_lamports_before_close"] and
        pi["holder_lamports_after"] ==
        pi["spare_lamports_before_close"]
    ), pi
    assert (
        [s["step"] for s in pi["setup"]] ==
        ['create-multisig', 'create-mint', 'create-alt_mint',
        'create-src', 'create-dst', 'create-spare',
        'initialize-multisig', 'initialize-pausable',
        'initialize-interest-bearing', 'initialize-mint',
        'initialize-alt-interest-bearing',
        'initialize-alt-pausable', 'initialize-alt-mint',
        'initialize-src', 'initialize-dst', 'initialize-spare',
        'mint-src-amount', 'mint-dst-amount']
        and all(s["err"] is None for s in pi["setup"])
    ), pi
    assert (
        pi["initial_rate"] == 500 and
        pi["updated_rate"] == 1000 and
        pi["rotated_rate"] == 250 and
        pi["final_rate"] == 750 and
        pi["current_rate_after"] == 750 and
        pi["current_rate_decoded"] == 750 and
        pi["initialization_timestamp"] <=
        pi["last_update_timestamp_after_first_update"] <=
        pi["last_update_timestamp_after"] <=
        pi["clock_at_end"] and
        pi["pre_update_average_rate_after_first_update"]
        == 500 and
        250 <= pi["pre_update_average_rate_after"] <= 1000
    ), pi
    assert pi["waits"] == [], pi
    assert (
        pi["mint_paused_error_code"] == 67 and
        pi["mint_required_error_code"] == 31 and
        pi["already_in_use_error_code"] == 6 and
        pi["owner_mismatch_error_code"] == 4 and
        pi["no_authority_error_code"] == 29 and
        pi["authority_not_supported_error_code"] == 15
    ), pi
    assert (
        pi["supply_after"] == 1000007 and
        pi["src_amount_after"] == 889994 and
        pi["dst_amount_after"] == 110013 and
        pi["delegate_after"] is None and
        pi["delegated_amount_after"] == 0 and
        pi["src_tail_hex"] == "021b000000" and
        pi["dst_tail_hex"] == "021b000000" and
        pi["mint_tail_hex"] ==
        "01" + "1a002100" + "00" * 32 + "01"
        + "0a003400" + "00" * 32
        + struct.pack(
            "<qhqh", pi["initialization_timestamp"],
            pi["pre_update_average_rate_after"],
            pi["last_update_timestamp_after"], 750).hex()
        and len(pi["alt_mint_tail_hex"]) == 188
        and pi["alt_mint_tail_hex"].startswith("010a003400")
        and pi["alt_mint_tail_hex"][114:122] == "1a002100"
        and pi["alt_mint_tail_hex"].endswith("00")
    ), pi
    assert (
        [c["label"] for c in pi["cases"]] ==
        ['amount-to-ui-amount-initial',
        'ui-amount-to-amount-initial', 'get-account-data-size',
        'reinitialize-pausable',
        'reinitialize-interest-bearing',
        'transfer-plain-before-pause',
        'transfer-checked-before-pause', 'pause-one-member',
        'pause-duplicate-member', 'pause-member-and-nonmember',
        'pause-unsigned-beside-one-member',
        'pause-wrong-authority', 'pause-two-members',
        'pause-again-three-members',
        'transfer-checked-while-paused',
        'transfer-plain-while-paused', 'mint-to-while-paused',
        'burn-while-paused', 'amount-to-ui-amount-while-paused',
        'ui-amount-to-amount-while-paused',
        'update-rate-one-member-while-paused',
        'update-rate-duplicate-member-while-paused',
        'update-rate-member-and-nonmember-while-paused',
        'update-rate-unsigned-beside-one-member-while-paused',
        'update-rate-wrong-authority-while-paused',
        'update-rate-two-members-while-paused',
        'approve-delegate-while-paused',
        'delegate-transfer-while-paused',
        'revoke-delegate-while-paused',
        'freeze-dst-while-paused', 'thaw-dst-while-paused',
        'close-spare-while-paused', 'resume-one-member',
        'resume-wrong-authority', 'resume-two-members',
        'transfer-checked-after-resume',
        'rotate-pause-authority-two-members',
        'pause-by-former-multisig',
        'update-rate-by-multisig-after-pause-rotate',
        'rotate-rate-authority-two-members',
        'update-rate-by-former-multisig',
        'pause-by-new-authority',
        'clear-pause-authority-while-paused',
        'resume-after-clear',
        'rotate-pause-authority-after-clear',
        'update-rate-by-new-authority-while-stranded-paused',
        'amount-to-ui-amount-after-pause-clear-while-paused',
        'transfer-checked-after-pause-clear-while-paused',
        'transfer-plain-after-pause-clear-while-paused',
        'burn-checked-after-pause-clear-while-paused',
        'clear-rate-authority-while-stranded-paused',
        'update-rate-after-clear',
        'rotate-rate-authority-after-clear',
        'amount-to-ui-amount-after-both-clears-while-paused']
    ), pi
    assert (
        [c["actual_ok"] for c in pi["cases"]] ==
        [True, True, True, False, False, False, True, False,
        False, False, False, False, True, True, False, False,
        False, False, True, True, False, False, False, False,
        False, True, True, False, True, True, True, True, False,
        False, True, True, True, False, True, True, False, True,
        True, False, False, True, True, False, False, False,
        True, False, False, True]
    ), pi
    assert (
        [c["error_kind"] for c in pi["cases"]] ==
        [None, None, None, 'Custom', 'Custom', 'Custom', None,
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'Custom', None, None, 'Custom', 'Custom', 'Custom',
        'Custom', None, None, 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, None,
        'Custom', None, None, None, None,
        'MissingRequiredSignature', 'Custom', None, None, None,
        'Custom', None, None, 'Custom', None, None, 'Custom',
        'Custom', None, None, 'Custom', 'Custom', 'Custom',
        None, 'Custom', 'Custom', None]
    ), pi
    assert (
        [c["error_code"] for c in pi["cases"]] ==
        [None, None, None, 6, 6, 31, None, None, None, None,
        None, 4, None, None, 67, 31, 67, 67, None, None, None,
        None, None, None, 4, None, None, 67, None, None, None,
        None, None, 4, None, None, None, 4, None, None, 4, None,
        None, 15, 15, None, None, 67, 31, 67, None, 29, 15,
        None]
    ), pi
    assert (
        [c["signers"] for c in pi["cases"]] ==
        [[], [], [], [], [], ['holder'], ['holder'],
        ['member_a'], ['member_a'], ['member_a', 'mallory'],
        ['member_a'], ['member_a', 'member_b'], ['member_a',
        'member_b'], ['member_a', 'member_b', 'member_c'],
        ['holder'], ['holder'], ['mint_key'], ['holder'], [],
        [], ['member_a'], ['member_a'], ['member_a', 'mallory'],
        ['member_a'], ['member_a', 'member_b'], ['member_a',
        'member_b'], ['holder'], ['delegate'], ['holder'],
        ['freeze_key'], ['freeze_key'], ['holder'],
        ['member_b'], ['member_b', 'member_c'], ['member_b',
        'member_c'], ['holder'], ['member_a', 'member_c'],
        ['member_a', 'member_c'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['new_key'], ['new_key'], ['new_key'], ['new_key'],
        ['new_key'], [], ['holder'], ['holder'], ['holder'],
        ['new_key'], ['new_key'], ['new_key'], []]
    ), pi
    assert (
        [c["return_data_hex"] for c in pi["cases"]]
        ==
        ['31', '40420f0000000000', 'aa00000000000000', None,
        None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, '31', '40420f0000000000',
        None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, '31',
        None, None, None, None, None, None, '31']
    ), pi
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["interest_match"] and c["return_match"]
        for c in pi["cases"]
    ), pi
    assert all(
        c["unchanged"] for c in pi["cases"]
        if not c["actual_ok"]
    ), pi


def check_token_2022_multisig_interest_transfer_fee(out):
    itf = out["token_2022_multisig_interest_transfer_fee"]
    assert (
        itf["preload"] == "agave genesis --bpf-program"
    ), itf
    assert itf["all_agree"] and itf["pre_state_match"], itf
    assert (
        itf["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), itf
    assert (
        itf["multisig_len"] == 355 and
        len(set(itf["members"])) == 3
    ), itf
    assert (
        itf["mint_len"] == 334 and
        itf["alt_mint_len"] == 334 and
        itf["account_len"] == 178
    ), itf
    assert (
        itf["rate_authority_before"] ==
        itf["multisig_account"] and
        itf["config_authority_before"] ==
        itf["multisig_account"] and
        itf["withdraw_authority_before"] ==
        itf["multisig_account"] and
        itf["rate_authority_after"] is None and
        itf["config_authority_after"] is None and
        itf["withdraw_authority_after"] is None and
        itf["rate_authority_decoded"] is None and
        itf["config_authority_decoded"] is None and
        itf["withdraw_authority_decoded"] is None and
        itf["alt_rate_authority_decoded"] ==
        itf["multisig_account"] and
        itf["alt_config_authority_decoded"] ==
        itf["multisig_account"] and
        itf["alt_withdraw_authority_decoded"] ==
        itf["multisig_account"] and
        itf["alt_current_rate_decoded"] == 500 and
        itf["alt_supply_after"] == 0
    ), itf
    assert (
        [s["step"] for s in itf["setup"]] ==
        ['create-multisig', 'create-mint', 'create-alt_mint',
        'create-src', 'create-dst', 'create-fee_dst',
        'initialize-multisig', 'initialize-interest-bearing',
        'initialize-transfer-fee-config', 'initialize-mint',
        'initialize-alt-transfer-fee-config',
        'initialize-alt-interest-bearing',
        'initialize-alt-mint', 'initialize-src',
        'initialize-dst', 'initialize-fee-dst',
        'mint-src-amount', 'mint-dst-amount',
        'mint-fee-dst-amount']
        and all(s["err"] is None for s in itf["setup"])
    ), itf
    assert (
        itf["initial_rate"] == 500 and
        itf["updated_rate"] == 1000 and
        itf["final_rate"] == 250 and
        itf["current_rate_after"] == 250 and
        itf["current_rate_decoded"] == 250 and
        itf["initialization_timestamp"] <=
        itf["last_update_timestamp_after_first_update"] <=
        itf["last_update_timestamp_after"] <=
        itf["clock_at_end"] and
        itf["pre_update_average_rate_after_first_update"]
        == 500 and
        250 <= itf["pre_update_average_rate_after"] <= 1000
    ), itf
    assert itf["waits"] == [], itf
    assert (
        itf["mint_required_error_code"] == 31 and
        itf["fee_mismatch_error_code"] == 32 and
        itf["already_in_use_error_code"] == 6 and
        itf["owner_mismatch_error_code"] == 4 and
        itf["no_authority_error_code"] == 29 and
        itf["authority_not_supported_error_code"] == 15
    ), itf
    assert (
        itf["fee_basis_points"] == 250 and
        itf["fee_maximum"] == 4000 and
        itf["epoch_after"] == itf["fee_epoch"] and
        itf["new_fee_epoch"] == itf["fee_epoch"] + 2 and
        itf["round_trip_loss"] == 4938 and
        itf["supply_after"] == 1000020 and
        itf["src_amount_after"] == 965056 and
        itf["src_withheld_after"] == 0 and
        itf["dst_amount_after"] == 29261 and
        itf["dst_withheld_after"] == 0 and
        itf["fee_dst_amount_after"] == 5452 and
        itf["fee_dst_withheld_after"] == 0 and
        itf["mint_withheld_after"] == 251 and
        itf["mint_withheld_decoded"] == 251 and
        itf["older_fee_decoded"] ==
        [itf["fee_epoch"], 4000, 250] and
        itf["newer_fee_decoded"] ==
        [itf["new_fee_epoch"], 6000, 300] and
        itf["src_tail_hex"] ==
        "02020008000000000000000000" and
        itf["dst_tail_hex"] ==
        "02020008000000000000000000" and
        itf["fee_dst_tail_hex"] ==
        "02020008000000000000000000" and
        itf["mint_tail_hex"] ==
        "01" + "0a003400" + "00" * 32
        + struct.pack(
            "<qhqh", itf["initialization_timestamp"],
            itf["pre_update_average_rate_after"],
            itf["last_update_timestamp_after"], 250).hex()
        + "01006c00" + "00" * 64
        + struct.pack("<Q", 251).hex()
        + struct.pack(
            "<QQH", itf["fee_epoch"], 4000, 250).hex()
        + struct.pack(
            "<QQH", itf["new_fee_epoch"], 6000, 300).hex()
        and len(itf["alt_mint_tail_hex"]) == 338
        and itf["alt_mint_tail_hex"].startswith(
            "0101006c00")
        and itf["alt_mint_tail_hex"][226:234] == "0a003400"
        and itf["alt_mint_tail_hex"].endswith("f401")
    ), itf
    assert (
        [c["label"] for c in itf["cases"]] ==
        ['amount-to-ui-amount-initial',
        'ui-amount-to-amount-initial',
        'get-account-data-size',
        'reinitialize-interest-bearing',
        'reinitialize-transfer-fee-config',
        'transfer-plain-initial',
        'transfer-with-fee-wrong-fee-initial',
        'transfer-with-fee-initial',
        'amount-to-ui-amount-dst-after-fee',
        'transfer-back-round-trip',
        'amount-to-ui-amount-src-after-round-trip',
        'update-rate-one-member',
        'update-rate-duplicate-member',
        'update-rate-member-and-nonmember',
        'update-rate-unsigned-beside-one-member',
        'update-rate-wrong-authority',
        'update-rate-two-members',
        'set-transfer-fee-one-member',
        'set-transfer-fee-duplicate-member',
        'set-transfer-fee-member-and-nonmember',
        'set-transfer-fee-unsigned-beside-one-member',
        'set-transfer-fee-wrong-authority',
        'set-transfer-fee-two-members',
        'transfer-with-fee-newer-fee-stated',
        'transfer-with-fee-older-fee-stated',
        'harvest-withheld-to-mint',
        'withdraw-from-mint-one-member',
        'withdraw-from-mint-duplicate-member',
        'withdraw-from-mint-member-and-nonmember',
        'withdraw-from-mint-unsigned-beside-one-member',
        'withdraw-from-mint-wrong-authority',
        'withdraw-from-mint-two-members',
        'rotate-rate-authority-two-members',
        'update-rate-by-former-multisig',
        'update-rate-by-new-authority',
        'rotate-fee-config-two-members',
        'set-transfer-fee-by-former-multisig',
        'set-transfer-fee-by-new-authority',
        'rotate-withdraw-two-members',
        'transfer-with-fee-after-rotations',
        'withdraw-dst-withheld-by-former-multisig',
        'withdraw-dst-withheld-by-new-authority',
        'clear-rate-authority', 'update-rate-after-clear',
        'rotate-rate-authority-after-clear',
        'amount-to-ui-amount-after-rate-clear',
        'set-transfer-fee-after-rate-clear',
        'clear-fee-config-authority',
        'set-transfer-fee-after-clear',
        'transfer-with-fee-after-config-clear',
        'clear-withdraw-authority',
        'withdraw-dst-withheld-after-clear',
        'harvest-withheld-after-clears',
        'ui-amount-to-amount-after-clears']
    ), itf
    assert (
        [c["actual_ok"] for c in itf["cases"]] ==
        [True, True, True, False, False, False, False, True,
        True, True, True, False, False, False, False, False,
        True, False, False, False, False, False, True, False,
        True, True, False, False, False, False, False, True,
        True, False, True, True, False, True, True, True,
        False, True, True, False, False, True, True, True,
        False, True, True, False, True, True]
    ), itf
    assert (
        [c["error_kind"] for c in itf["cases"]] ==
        [None, None, None, 'Custom', 'Custom', 'Custom',
        'Custom', None, None, None, None,
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None,
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, 'Custom',
        None, None, 'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, None,
        'Custom', None, None, 'Custom', None, None, None,
        'Custom', None, None, 'Custom', 'Custom', None, None,
        None, 'Custom', None, None, 'Custom', None, None]
    ), itf
    assert (
        [c["error_code"] for c in itf["cases"]] ==
        [None, None, None, 6, 6, 31, 32, None, None, None,
        None, None, None, None, None, 4, None, None, None,
        None, None, 4, None, 32, None, None, None, None, None,
        None, 4, None, None, 4, None, None, 4, None, None,
        None, 4, None, None, 29, 15, None, None, None, 29,
        None, None, 29, None, None]
    ), itf
    assert (
        [c["signers"] for c in itf["cases"]] ==
        [[], [], [], [], [], ['holder'], ['holder'],
        ['holder'], [], ['holder'], [], ['member_a'],
        ['member_a'], ['member_a', 'mallory'], ['member_a'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_c'], ['member_c'], ['member_c', 'mallory'],
        ['member_c'], ['member_b', 'member_c'],
        ['member_b', 'member_c'], ['holder'], ['holder'], [],
        ['member_a'], ['member_a'], ['member_a', 'mallory'],
        ['member_a'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_c'],
        ['member_a', 'member_b'], ['new_key'],
        ['member_a', 'member_c'], ['member_a', 'member_b'],
        ['new_key'], ['member_b', 'member_c'], ['holder'],
        ['member_a', 'member_b'], ['new_key'], ['new_key'],
        ['new_key'], ['new_key'], [], ['new_key'],
        ['new_key'], ['new_key'], ['holder'], ['new_key'],
        ['new_key'], [], []]
    ), itf
    assert (
        [c["return_data_hex"] for c in itf["cases"]] ==
        ['31', '40420f0000000000', 'b200000000000000', None,
        None, None, None, None, '302e303937353037', None,
        '302e393935303632', None, None, None, None, None,
        None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None,
        None, None, '31', None, None, None, None, None, None,
        None, '40420f0000000000']
    ), itf
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["interest_match"] and c["return_match"]
        for c in itf["cases"]
    ), itf
    assert all(
        c["unchanged"] for c in itf["cases"]
        if not c["actual_ok"]
    ), itf


def check_token_2022_multisig_cpi_guard_scaled_ui_amount(out):
    cs = out[
        "token_2022_multisig_cpi_guard_scaled_ui_amount"]
    assert (
        cs["preload"] == "agave genesis --bpf-program"
    ), cs
    assert cs["all_agree"] and cs["pre_state_match"], cs
    assert (
        cs["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), cs
    assert (
        cs["helper_fixture"] ==
        "proof/cpi-helper-program/deploy/"
        "meridian_cpi_helper.so" and
        cs["helper_elf_bytes"] == 26016 and
        cs["helper_elf_sha256"] ==
        "ec599eb1ff22a665e97356d339e8643ed2a5c6c377c041f8f"
        "87b52288c9090be" and
        cs["helper_pin_sha256"] == cs["helper_elf_sha256"] and
        cs["helper_fixture_matches_pin"] is True and
        cs["helper_sbpf_version"] == 3 and
        cs["helper_program_id"] not in cs["members"]
    ), cs
    assert (
        cs["multisig_len"] == 355 and
        len(set(cs["members"])) == 3
    ), cs
    assert (
        cs["mint_len"] == 226 and cs["account_len"] == 176
    ), cs
    assert (
        cs["src_owner_before"] == cs["multisig_account"] and
        cs["src_owner_after"] == cs["new_key_account"] and
        cs["dst_owner"] == cs["holder_account"] and
        cs["multiplier_authority_before"] ==
        cs["multisig_account"] and
        cs["multiplier_authority_after"] is None and
        cs["multiplier_authority_decoded"] is None and
        cs["guard_src_after"] is True and
        cs["guard_src_decoded"] is True and
        cs["guard_dst_after"] is True and
        cs["guard_dst_decoded"] is True and
        cs["delegated_amount_after"] == 0
    ), cs
    assert (
        [st["step"] for st in cs["setup"]
         if not st["step"].startswith("deploy-helper-")] ==
        ['create-multisig', 'create-mint', 'create-src', 'create-dst',
        'initialize-multisig', 'initialize-scaled-ui-amount',
        'initialize-mint', 'initialize-src', 'initialize-dst']
        and all(st["err"] is None for st in cs["setup"])
    ), cs
    assert (
        cs["initial_multiplier"] == 2.5 and
        cs["scheduled_multiplier"] == 3.3 and
        cs["updated_multiplier"] == 4.0 and
        cs["cleared_multiplier"] == 6.25 and
        cs["first_delay_seconds"] == 20 and
        cs["cleared_delay_seconds"] == 20 and
        cs["multiplier_after"] == 4.0 and
        cs["multiplier_decoded"] == 4.0 and
        cs["new_multiplier_after"] == 6.25 and
        cs["new_multiplier_decoded"] == 6.25 and
        cs["effective_timestamp_after"] ==
        cs["cleared_effective_timestamp"] and
        cs["effective_timestamp_decoded"] ==
        cs["cleared_effective_timestamp"]
    ), cs
    assert (
        cs["clock_at_start"] <
        cs["first_effective_timestamp"] <
        cs["cleared_effective_timestamp"] <=
        cs["clock_at_end"]
    ), cs
    assert (
        [w["label"] for w in cs["waits"]] == [
            "amount-to-ui-amount-after-effective-while-locked",
            "amount-to-ui-amount-cleared-after-effective"
            "-while-locked"]
        and [w["target_timestamp"] for w in cs["waits"]] == [
            cs["first_effective_timestamp"],
            cs["cleared_effective_timestamp"]]
        and all(
            w["clock_before_wait"] < w["target_timestamp"]
            <= w["clock_after_wait"] for w in cs["waits"])
    ), cs
    by_label = {c["label"]: c for c in cs["cases"]}
    assert all(
        by_label[label]["clock_before_send"] < target
        for label, target in {
            "amount-to-ui-amount-pending-while-locked":
                cs["first_effective_timestamp"],
            "cpi-transfer-from-locked-src-pending":
                cs["first_effective_timestamp"],
            "direct-transfer-from-locked-src-pending":
                cs["first_effective_timestamp"],
            "clear-multiplier-authority-while-locked":
                cs["cleared_effective_timestamp"],
            "amount-to-ui-amount-cleared-pending-while-locked":
                cs["cleared_effective_timestamp"],
            "cpi-transfer-from-locked-src-cleared-pending":
                cs["cleared_effective_timestamp"],
            "direct-transfer-from-locked-src-cleared-pending":
                cs["cleared_effective_timestamp"],
        }.items()
    ), cs
    assert all(
        c["clock_before_send"] >= c["wait_until"]
        for c in cs["cases"] if c["wait_until"] is not None
    ), cs
    assert (
        cs["cpi_guard_locked_error_code"] == 42 and
        cs["set_owner_locked_error_code"] == 47 and
        cs["clear_owner_while_locked_error_code"] == 47 and
        cs["owner_mismatch_error_code"] == 4 and
        cs["invalid_scale_error_code"] == 66 and
        cs["no_authority_error_code"] == 29 and
        cs["authority_not_supported_error_code"] == 15
    ), cs
    assert (
        cs["supply_after"] == 1000500 and
        cs["src_amount_after"] == 820268 and
        cs["dst_amount_after"] == 180232 and
        cs["src_tail_hex"] == "020b000100010000000000" and
        cs["dst_tail_hex"] == "020b000100010000000000" and
        cs["mint_tail_hex"] ==
        "01" + "19003800" + "00" * 32
        + struct.pack(
            "<dqd", 4.0,
            cs["cleared_effective_timestamp"], 6.25).hex()
    ), cs
    assert (
        [c["label"] for c in cs["cases"]] ==
        ['amount-to-ui-amount-initial', 'ui-amount-to-amount-initial',
        'get-account-data-size', 'mint-to-src',
        'enable-cpi-guard-dst-by-holder',
        'cpi-transfer-checked-before-lock',
        'enable-cpi-guard-src-one-member',
        'enable-cpi-guard-src-duplicate-member',
        'enable-cpi-guard-src-member-and-nonmember',
        'enable-cpi-guard-src-unsigned-beside-one-member',
        'enable-cpi-guard-src-wrong-authority',
        'enable-cpi-guard-src-two-members',
        'cpi-transfer-checked-from-locked-src',
        'cpi-transfer-plain-from-locked-src',
        'cpi-transfer-from-locked-src-one-member',
        'cpi-transfer-from-locked-src-member-and-nonmember',
        'direct-transfer-checked-from-locked-src', 'mint-to-locked-src',
        'approve-delegate-direct-while-locked',
        'cpi-transfer-by-delegate-from-locked-src',
        'schedule-one-member-while-locked',
        'schedule-member-and-nonmember-while-locked',
        'schedule-unsigned-beside-one-member-while-locked',
        'schedule-wrong-authority-while-locked',
        'update-invalid-multiplier-one-member',
        'update-invalid-multiplier-two-members',
        'schedule-two-members-while-locked',
        'amount-to-ui-amount-pending-while-locked',
        'cpi-transfer-from-locked-src-pending',
        'direct-transfer-from-locked-src-pending',
        'amount-to-ui-amount-after-effective-while-locked',
        'cpi-transfer-from-locked-src-after-effective',
        'update-multiplier-immediate-two-members',
        'rotate-multiplier-authority-two-members',
        'update-by-former-multisig',
        'disable-cpi-guard-two-members-after-multiplier-rotate',
        'cpi-transfer-checked-from-unlocked-src',
        'enable-cpi-guard-again-two-members',
        'schedule-before-clear-by-new-authority',
        'clear-multiplier-authority-while-locked',
        'amount-to-ui-amount-cleared-pending-while-locked',
        'cpi-transfer-from-locked-src-cleared-pending',
        'direct-transfer-from-locked-src-cleared-pending',
        'amount-to-ui-amount-cleared-after-effective-while-locked',
        'rotate-src-owner-while-locked-two-members',
        'disable-cpi-guard-two-members-before-owner-rotate',
        'rotate-src-owner-two-members',
        'enable-cpi-guard-by-former-multisig',
        'enable-cpi-guard-by-new-authority',
        'cpi-transfer-from-locked-src-by-new-authority',
        'direct-transfer-from-locked-src-by-new-authority',
        'clear-src-owner-by-new-authority-while-locked',
        'update-multiplier-after-clear',
        'rotate-multiplier-authority-after-clear']
    ), cs
    assert (
        [c["actual_ok"] for c in cs["cases"]] ==
        [True, True, True, True, True, True, False, False, False, False,
        False, True, False, False, False, False, True, True, True, True,
        False, False, False, False, False, False, True, True, False,
        True, True, False, True, True, False, True, True, True, True,
        True, True, False, True, True, False, True, True, False, True,
        False, True, False, False, False]
    ), cs
    assert (
        [c["error_kind"] for c in cs["cases"]] ==
        [None, None, None, None, None, None, 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, 'Custom', 'Custom',
        'Custom', 'Custom', None, None, None, None,
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom',
        'MissingRequiredSignature', 'Custom', None, None, 'Custom',
        None, None, 'Custom', None, None, 'Custom', None, None, None,
        None, None, None, 'Custom', None, None, 'Custom', None, None,
        'Custom', None, 'Custom', None, 'Custom', 'Custom', 'Custom']
    ), cs
    assert (
        [c["error_code"] for c in cs["cases"]] ==
        [None, None, None, None, None, None, None, None, None, None, 4,
        None, 42, 42, 42, 42, None, None, None, None, None, None, None,
        4, None, 66, None, None, 42, None, None, 42, None, None, 4,
        None, None, None, None, None, None, 42, None, None, 47, None,
        None, 4, None, 42, None, 47, 29, 15]
    ), cs
    assert (
        [c["signers"] for c in cs["cases"]] ==
        [[], [], [], ['mint_key'], ['holder'], ['member_a', 'member_b'],
        ['member_a'], ['member_a'], ['member_a', 'mallory'],
        ['member_a'], ['mallory'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a'], ['member_a', 'mallory'], ['member_a', 'member_b'],
        ['mint_key'], ['member_a', 'member_b'], ['delegate'],
        ['member_a'], ['member_a', 'mallory'], ['member_a'],
        ['member_a', 'member_b'], ['member_a'], ['member_a',
        'member_b'], ['member_a', 'member_b'], [], ['member_a',
        'member_b'], ['member_a', 'member_b'], [], ['member_a',
        'member_b'], ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_c'], ['member_a',
        'member_b'], ['member_b', 'member_c'], ['new_key'], ['new_key'],
        [], ['member_a', 'member_b'], ['member_a', 'member_b'], [],
        ['member_a', 'member_c'], ['member_a', 'member_b'], ['member_a',
        'member_c'], ['member_a', 'member_b'], ['new_key'], ['new_key'],
        ['new_key'], ['new_key'], ['new_key'], ['new_key']]
    ), cs
    assert (
        [c["via_cpi"] for c in cs["cases"]] ==
        [False, False, False, False, False, True, False, False, False,
        False, False, False, True, True, True, True, False, False,
        False, True, False, False, False, False, False, False, False,
        False, True, False, False, True, False, False, False, False,
        True, False, False, False, False, True, False, False, False,
        False, False, False, False, True, False, False, False, False]
    ), cs
    assert (
        [c["cpi_max_depth"] for c in cs["cases"]] ==
        [1, 1, 1, 1, 1, 2, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 1, 1, 1, 2, 1,
        1, 1, 1, 1, 1, 1, 1, 2, 1, 1, 2, 1, 1, 1, 1, 2, 1, 1, 1, 1, 2,
        1, 1, 1, 1, 1, 1, 1, 2, 1, 1, 1, 1]
    ), cs
    assert (
        [c["return_data_hex"] for c in cs["cases"]]
        ==
        ['322e35', '3f420f0000000000', 'a500000000000000', None, None,
        None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None,
        None, None, '322e35', None, None, '332e33', None, None, None,
        None, None, None, None, None, None, '34', None, None,
        '362e3235', None, None, None, None, None, None, None, None,
        None, None]
    ), cs
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"]
        for c in cs["cases"]
    ), cs
    assert all(
        c["unchanged"] for c in cs["cases"]
        if not c["actual_ok"]
    ), cs


def check_token_2022_multisig_cpi_guard_transfer_fee(out):
    ct = out[
        "token_2022_multisig_cpi_guard_transfer_fee"]
    assert (
        ct["preload"] == "agave genesis --bpf-program"
    ), ct
    assert ct["all_agree"] and ct["pre_state_match"], ct
    assert (
        ct["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), ct
    assert (
        ct["helper_fixture"] ==
        "proof/cpi-helper-program/deploy/"
        "meridian_cpi_helper.so" and
        ct["helper_elf_bytes"] == 26016 and
        ct["helper_elf_sha256"] ==
        "ec599eb1ff22a665e97356d339e8643ed2a5c6c377c041f8f"
        "87b52288c9090be" and
        ct["helper_pin_sha256"] == ct["helper_elf_sha256"] and
        ct["helper_fixture_matches_pin"] is True and
        ct["helper_sbpf_version"] == 3 and
        ct["helper_program_id"] not in ct["members"]
    ), ct
    assert (
        ct["multisig_len"] == 355 and
        len(set(ct["members"])) == 3
    ), ct
    assert (
        ct["mint_len"] == 278 and
        ct["account_len"] == 183 and
        ct["required_account_len"] == 178
    ), ct
    assert (
        ct["src_owner"] == ct["multisig_account"] and
        ct["dst_owner"] == ct["holder_account"] and
        ct["fee_dst_owner"] == ct["holder_account"] and
        ct["config_authority_before"] ==
        ct["multisig_account"] and
        ct["withdraw_authority_before"] ==
        ct["multisig_account"] and
        ct["config_authority_after"] is None and
        ct["withdraw_authority_after"] is None and
        ct["config_authority_decoded"] is None and
        ct["withdraw_authority_decoded"] is None and
        ct["guard_src_after"] is True and
        ct["guard_src_decoded"] is True and
        ct["guard_dst_after"] is True and
        ct["guard_dst_decoded"] is True and
        ct["guard_fee_dst_after"] is True and
        ct["guard_fee_dst_decoded"] is True and
        ct["delegated_amount_after"] == 38889
    ), ct
    assert (
        [st["step"] for st in ct["setup"]
         if not st["step"].startswith("deploy-helper-")] ==
        ['create-multisig', 'create-mint', 'create-src',
        'create-dst', 'create-fee_dst',
        'initialize-multisig',
        'initialize-transfer-fee-config',
        'initialize-mint', 'initialize-src',
        'initialize-dst', 'initialize-fee-dst',
        'mint-src-amount', 'mint-dst-amount',
        'mint-fee-dst-amount']
        and all(st["err"] is None for st in ct["setup"])
    ), ct
    assert (
        ct["fee_basis_points"] == 250 and
        ct["fee_maximum"] == 4000 and
        ct["epoch_after"] == ct["fee_epoch"] and
        ct["new_fee_epoch"] == ct["fee_epoch"] + 2 and
        ct["new_fee_basis_points"] == 500 and
        ct["new_fee_maximum"] == 9000 and
        ct["rotated_fee_basis_points"] == 400 and
        ct["rotated_fee_maximum"] == 7000 and
        ct["older_fee_decoded"] ==
        [ct["fee_epoch"], 4000, 250] and
        ct["newer_fee_decoded"] ==
        [ct["fee_epoch"] + 2, 7000, 400]
    ), ct
    assert (
        ct["cpi_guard_locked_error_code"] == 42 and
        ct["mint_required_error_code"] == 31 and
        ct["fee_mismatch_error_code"] == 32 and
        ct["owner_mismatch_error_code"] == 4 and
        ct["no_authority_error_code"] == 29
    ), ct
    assert (
        ct["supply_after"] == 1000520 and
        ct["src_amount_after"] == 857274 and
        ct["src_withheld_after"] == 0 and
        ct["src_withheld_decoded"] == 0 and
        ct["dst_amount_after"] == 137675 and
        ct["dst_withheld_after"] == 0 and
        ct["dst_withheld_decoded"] == 0 and
        ct["fee_dst_amount_after"] == 5320 and
        ct["fee_dst_withheld_after"] == 0 and
        ct["fee_dst_withheld_decoded"] == 0 and
        ct["mint_withheld_after"] == 251 and
        ct["mint_withheld_decoded"] == 251 and
        ct["src_tail_hex"] ==
        "020200080000000000000000000b00010001" and
        ct["dst_tail_hex"] ==
        "020200080000000000000000000b00010001" and
        ct["fee_dst_tail_hex"] ==
        "020200080000000000000000000b00010001" and
        ct["mint_tail_hex"] ==
        "01" + "01006c00" + "00" * 64
        + struct.pack("<Q", 251).hex()
        + struct.pack(
            "<QQH", ct["fee_epoch"], 4000, 250).hex()
        + struct.pack(
            "<QQH", ct["fee_epoch"] + 2, 7000, 400).hex()
    ), ct
    assert (
        [c["label"] for c in ct["cases"]] ==
        ['get-account-data-size',
        'enable-cpi-guard-dst-by-holder',
        'enable-cpi-guard-fee-dst-by-holder',
        'cpi-transfer-with-fee-before-lock',
        'enable-cpi-guard-src-one-member',
        'enable-cpi-guard-src-duplicate-member',
        'enable-cpi-guard-src-member-and-nonmember',
        'enable-cpi-guard-src-unsigned-beside-one-member',
        'enable-cpi-guard-src-wrong-authority',
        'enable-cpi-guard-src-two-members',
        'cpi-transfer-with-fee-correct-fee-from-locked-src',
        'cpi-transfer-with-fee-wrong-fee-from-locked-src',
        'cpi-transfer-checked-from-locked-src',
        'cpi-transfer-plain-from-locked-src',
        'cpi-transfer-with-fee-from-locked-src-one-member',
        'direct-transfer-with-fee-wrong-fee-from-locked-src',
        'direct-transfer-plain-from-locked-src',
        'direct-transfer-with-fee-from-locked-src',
        'mint-to-locked-src',
        'approve-delegate-direct-while-locked',
        'cpi-transfer-with-fee-by-delegate-wrong-fee',
        'cpi-transfer-with-fee-by-delegate-from-locked-src',
        'cpi-transfer-plain-by-delegate-from-locked-src',
        'set-transfer-fee-one-member-while-locked',
        'set-transfer-fee-member-and-nonmember-while-locked',
        'set-transfer-fee-unsigned-beside-one-member-while-locked',
        'set-transfer-fee-wrong-authority-while-locked',
        'set-transfer-fee-two-members-while-locked',
        'direct-transfer-with-fee-newer-fee-stated-while-locked',
        'direct-transfer-with-fee-older-fee-while-locked',
        'harvest-withheld-from-locked-accounts-to-mint',
        'withdraw-from-mint-one-member-to-locked-fee-dst',
        'withdraw-from-mint-wrong-authority-to-locked-fee-dst',
        'withdraw-from-mint-two-members-to-locked-fee-dst',
        'direct-transfer-with-fee-from-locked-dst-to-locked-src',
        'withdraw-src-withheld-one-member-from-locked-src',
        'withdraw-src-withheld-two-members-to-locked-fee-dst',
        'rotate-fee-config-authority-two-members-while-locked',
        'set-transfer-fee-by-former-multisig-while-locked',
        'disable-cpi-guard-src-two-members',
        'cpi-transfer-with-fee-from-unlocked-src',
        'enable-cpi-guard-src-again-two-members',
        'cpi-transfer-with-fee-from-relocked-src',
        'set-transfer-fee-by-new-authority-while-locked',
        'rotate-withdraw-authority-two-members-while-locked',
        'withdraw-dst-withheld-by-former-multisig',
        'withdraw-dst-withheld-by-new-authority-to-locked-fee-dst',
        'clear-fee-config-authority-while-locked',
        'set-transfer-fee-after-clear-while-locked',
        'clear-withdraw-authority-while-locked',
        'direct-transfer-with-fee-after-clears-while-locked',
        'cpi-transfer-with-fee-after-clears-while-locked',
        'harvest-dst-withheld-after-clears-while-locked',
        'withdraw-from-mint-after-clear-while-locked']
    ), ct
    assert (
        [c["actual_ok"] for c in ct["cases"]] ==
        [True, True, True, True, False, False, False, False,
        False, True, False, False, False, False, False, False,
        False, True, True, True, False, True, False, False,
        False, False, False, True, False, True, True, False,
        False, True, True, False, True, True, False, True, True,
        True, False, True, True, False, True, True, False, True,
        True, False, True, False]
    ), ct
    assert (
        [c["error_kind"] for c in ct["cases"]] ==
        [None, None, None, None, 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, 'Custom',
        'Custom', 'Custom', 'Custom', 'Custom', 'Custom',
        'Custom', None, None, None, 'Custom', None, 'Custom',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, 'Custom',
        None, None, 'MissingRequiredSignature', 'Custom', None,
        None, 'MissingRequiredSignature', None, None, 'Custom',
        None, None, None, 'Custom', None, None, 'Custom', None,
        None, 'Custom', None, None, 'Custom', None, 'Custom']
    ), ct
    assert (
        [c["error_code"] for c in ct["cases"]] ==
        [None, None, None, None, None, None, None, None, 4,
        None, 42, 32, 42, 31, 42, 32, 31, None, None, None, 32,
        None, 31, None, None, None, 4, None, 32, None, None,
        None, 4, None, None, None, None, None, 4, None, None,
        None, 42, None, None, 4, None, None, 29, None, None, 42,
        None, 29]
    ), ct
    assert (
        [c["signers"] for c in ct["cases"]] ==
        [[], ['holder'], ['holder'], ['member_a', 'member_b'],
        ['member_a'], ['member_a'], ['member_a', 'mallory'],
        ['member_a'], ['mallory'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['mint_key'], ['member_a', 'member_b'], ['delegate'],
        ['delegate'], ['delegate'], ['member_c'],
        ['member_c', 'mallory'], ['member_c'],
        ['member_b', 'member_c'], ['member_b', 'member_c'],
        ['member_a', 'member_b'], ['member_a', 'member_b'], [],
        ['member_a'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['holder'], ['member_c'],
        ['member_b', 'member_c'], ['member_a', 'member_c'],
        ['member_a', 'member_b'], ['member_a', 'member_c'],
        ['member_a', 'member_b'], ['member_b', 'member_c'],
        ['member_a', 'member_b'], ['new_key'],
        ['member_b', 'member_c'], ['member_a', 'member_b'],
        ['new_key'], ['new_key'], ['new_key'], ['new_key'],
        ['member_a', 'member_b'], ['member_a', 'member_b'], [],
        ['new_key']]
    ), ct
    assert (
        [c["via_cpi"] for c in ct["cases"]] ==
        [False, False, False, True, False, False, False, False,
        False, False, True, True, True, True, True, False,
        False, False, False, False, True, True, True, False,
        False, False, False, False, False, False, False, False,
        False, False, False, False, False, False, False, False,
        True, False, True, False, False, False, False, False,
        False, False, False, True, False, False]
    ), ct
    assert (
        [c["cpi_max_depth"] for c in ct["cases"]] ==
        [1, 1, 1, 2, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 1, 1, 1,
        1, 1, 2, 2, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
        1, 1, 1, 2, 1, 2, 1, 1, 1, 1, 1, 1, 1, 1, 2, 1, 1]
    ), ct
    assert (
        [c["return_data_hex"] for c in ct["cases"]]
        ==
        ['b200000000000000', None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None,
        None, None]
    ), ct
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"]
        for c in ct["cases"]
    ), ct
    assert all(
        c["unchanged"] for c in ct["cases"]
        if not c["actual_ok"]
    ), ct


def check_token_2022_multisig_cpi_guard_pausable(out):
    cp = out[
        "token_2022_multisig_cpi_guard_pausable"]
    assert (
        cp["preload"] == "agave genesis --bpf-program"
    ), cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert (
        cp["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), cp
    assert (
        cp["helper_fixture"] ==
        "proof/cpi-helper-program/deploy/"
        "meridian_cpi_helper.so" and
        cp["helper_elf_bytes"] == 26016 and
        cp["helper_elf_sha256"] ==
        "ec599eb1ff22a665e97356d339e8643ed2a5c6c377c041f8f"
        "87b52288c9090be" and
        cp["helper_pin_sha256"] == cp["helper_elf_sha256"] and
        cp["helper_fixture_matches_pin"] is True and
        cp["helper_sbpf_version"] == 3 and
        cp["helper_program_id"] not in cp["members"]
    ), cp
    assert (
        cp["multisig_len"] == 355 and
        len(set(cp["members"])) == 3
    ), cp
    assert (
        cp["mint_len"] == 203 and
        cp["account_len"] == 175 and
        cp["required_account_len"] == 170
    ), cp
    assert (
        cp["src_owner_before"] == cp["multisig_account"] and
        cp["src_owner_after"] == cp["holder_account"] and
        cp["dst_owner"] == cp["holder_account"] and
        cp["pause_authority_before"] ==
        cp["multisig_account"] and
        cp["pause_authority_rotated_to"] ==
        cp["new_key_account"] and
        cp["pause_authority_after"] is None and
        cp["pause_authority_decoded"] is None and
        cp["paused_after"] is True and
        cp["paused_decoded"] is True and
        cp["guard_src_after"] is False and
        cp["guard_src_decoded"] is False and
        cp["guard_dst_decoded"] is None and
        cp["guard_spare_after"] is True and
        cp["delegated_amount_after"] == 0
    ), cp
    assert (
        [st["step"] for st in cp["setup"]
         if not st["step"].startswith("deploy-helper-")] ==
        ['create-multisig', 'create-mint', 'create-src',
        'create-dst', 'create-spare',
        'initialize-multisig', 'initialize-pausable',
        'initialize-mint', 'initialize-src',
        'initialize-dst', 'initialize-spare',
        'mint-src-amount', 'mint-dst-amount']
        and all(st["err"] is None for st in cp["setup"])
    ), cp
    assert (
        cp["cpi_guard_locked_error_code"] == 42 and
        cp["burn_locked_error_code"] == 43 and
        cp["close_locked_error_code"] == 44 and
        cp["approve_locked_error_code"] == 45 and
        cp["clear_owner_locked_error_code"] == 47 and
        cp["mint_paused_error_code"] == 67 and
        cp["mint_required_error_code"] == 31 and
        cp["owner_mismatch_error_code"] == 4 and
        cp["authority_not_supported_error_code"] == 15
    ), cp
    assert (
        cp["supply_after"] == 1000007 and
        cp["src_amount_after"] == 943885 and
        cp["dst_amount_after"] == 56122 and
        cp["dst_state_after"] == 1 and
        cp["spare_closed"] is True and
        cp["holder_lamports_before"] == 0 and
        cp["holder_lamports_delta"] ==
        cp["spare_lamports_before_close"] and
        cp["spare_lamports_before_close"] and
        cp["src_tail_hex"] == "021b0000000b00010000" and
        cp["dst_tail_hex"] == "021b0000000000000000" and
        cp["mint_tail_hex"] ==
        "01" + "1a002100" + "00" * 32 + "01"
    ), cp
    assert (
        [c["label"] for c in cp["cases"]] ==
        ['get-account-data-size',
        'cpi-transfer-before-lock-or-pause',
        'transfer-plain-before-lock-or-pause',
        'approve-delegate-direct-before-lock-or-pause',
        'enable-cpi-guard-src-one-member',
        'enable-cpi-guard-src-duplicate-member',
        'enable-cpi-guard-src-member-and-nonmember',
        'enable-cpi-guard-src-unsigned-beside-one-member',
        'enable-cpi-guard-src-wrong-authority',
        'enable-cpi-guard-src-two-members',
        'pause-one-member-while-locked',
        'pause-two-members-while-locked',
        'cpi-transfer-owner-while-paused-and-locked',
        'cpi-transfer-owner-while-paused-and-locked-one-member',
        'direct-transfer-owner-while-paused-and-locked',
        'cpi-transfer-delegate-while-paused-and-locked',
        'transfer-plain-while-paused-and-locked',
        'mint-to-while-paused-and-locked',
        'burn-direct-while-paused-and-locked',
        'burn-cpi-owner-while-paused-and-locked',
        'burn-cpi-delegate-while-paused-and-locked',
        'approve-cpi-while-paused-and-locked',
        'approve-direct-while-paused-and-locked',
        'revoke-cpi-while-paused-and-locked',
        'freeze-dst-while-paused-and-locked',
        'thaw-dst-while-paused-and-locked',
        'enable-cpi-guard-spare-while-paused',
        'close-spare-cpi-while-paused-and-locked',
        'close-spare-direct-while-paused-and-locked',
        'resume-two-members-while-locked',
        'cpi-transfer-owner-while-unpaused-and-locked',
        'direct-transfer-owner-while-unpaused-and-locked',
        'approve-direct-while-unpaused-and-locked',
        'direct-transfer-delegate-while-unpaused-and-locked',
        'cpi-transfer-delegate-while-unpaused-and-locked',
        'pause-again-two-members-while-locked',
        'disable-cpi-guard-src-one-member-while-paused',
        'disable-cpi-guard-src-two-members-while-paused',
        'cpi-transfer-owner-while-paused-and-unlocked',
        'enable-cpi-guard-src-again-while-paused',
        'rotate-pause-authority-one-member-while-paused-and-locked',
        'rotate-pause-authority-two-members-while-paused-and-locked',
        'resume-by-former-multisig-while-paused-and-locked',
        'clear-src-owner-while-paused-and-locked',
        'disable-cpi-guard-src-by-multisig-while-paused',
        'rotate-src-owner-while-paused-and-unlocked',
        'enable-cpi-guard-src-by-former-multisig-while-paused',
        'enable-cpi-guard-src-by-holder-while-paused',
        'clear-pause-authority-while-paused-and-locked',
        'resume-after-clear-while-locked',
        'cpi-transfer-by-holder-while-paused-and-locked-after-clear',
        'direct-transfer-by-holder-while-paused-and-locked-after-clear',
        'disable-cpi-guard-src-by-holder-after-clear',
        'direct-transfer-by-holder-after-clear-while-unlocked-and-paused']
    ), cp
    assert (
        [c["actual_ok"] for c in cp["cases"]] ==
        [True, True, False, True, False, False, False, False,
        False, True, False, True, False, False, False, False,
        False, False, False, False, False, False, True, True,
        True, True, True, False, True, True, False, True, True,
        True, True, True, False, True, False, True, False, True,
        False, False, True, True, False, True, True, False,
        False, False, True, False]
    ), cp
    assert (
        [c["error_kind"] for c in cp["cases"]] ==
        [None, None, 'Custom', None, 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None,
        'MissingRequiredSignature', None, 'Custom', 'Custom',
        'Custom', 'Custom', 'Custom', 'Custom', 'Custom',
        'Custom', 'Custom', 'Custom', None, None, None, None,
        None, 'Custom', None, None, 'Custom', None, None, None,
        None, None, 'MissingRequiredSignature', None, 'Custom',
        None, 'MissingRequiredSignature', None, 'Custom',
        'Custom', None, None, 'Custom', None, None, 'Custom',
        'Custom', 'Custom', None, 'Custom']
    ), cp
    assert (
        [c["error_code"] for c in cp["cases"]] ==
        [None, None, 31, None, None, None, None, None, 4, None,
        None, None, 67, 67, 67, 67, 31, 67, 67, 67, 67, 45,
        None, None, None, None, None, 44, None, None, 42, None,
        None, None, None, None, None, None, 67, None, None,
        None, 4, 47, None, None, 4, None, None, 15, 67, 67,
        None, 67]
    ), cp
    assert (
        [c["signers"] for c in cp["cases"]] ==
        [[], ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a'], ['member_a'],
        ['member_a', 'mallory'], ['member_a'], ['mallory'],
        ['member_a', 'member_b'], ['member_a'], ['member_a',
        'member_b'], ['member_a', 'member_b'], ['member_a'],
        ['member_a', 'member_b'], ['delegate'], ['member_a',
        'member_b'], ['mint_key'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['delegate'], ['member_a',
        'member_b'], ['member_a', 'member_b'], ['member_a',
        'member_b'], ['freeze_key'], ['freeze_key'], ['holder'],
        ['holder'], ['holder'], ['member_b', 'member_c'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['delegate'], ['delegate'],
        ['member_a', 'member_c'], ['member_a'], ['member_a',
        'member_b'], ['member_a', 'member_b'], ['member_b',
        'member_c'], ['member_a'], ['member_a', 'member_b'],
        ['member_a', 'member_c'], ['member_a', 'member_b'],
        ['member_a', 'member_c'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['holder'], ['new_key'],
        ['new_key'], ['holder'], ['holder'], ['holder'],
        ['holder']]
    ), cp
    assert (
        [c["via_cpi"] for c in cp["cases"]] ==
        [False, True, False, False, False, False, False, False,
        False, False, False, False, True, True, False, True,
        False, False, False, True, True, True, False, True,
        False, False, False, True, False, False, True, False,
        False, False, True, False, False, False, True, False,
        False, False, False, False, False, False, False, False,
        False, False, True, False, False, False]
    ), cp
    assert (
        [c["cpi_max_depth"] for c in cp["cases"]] ==
        [1, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 1, 2, 1, 1,
        1, 2, 2, 2, 1, 2, 1, 1, 1, 2, 1, 1, 2, 1, 1, 1, 2, 1, 1,
        1, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 1, 1, 1]
    ), cp
    assert (
        [c["return_data_hex"] for c in cp["cases"]] ==
        ['aa00000000000000', None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None,
        None, None]
    ), cp
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"]
        for c in cp["cases"]
    ), cp
    assert all(
        c["unchanged"] for c in cp["cases"]
        if not c["actual_ok"]
    ), cp


def check_token_2022_multisig_nontransferable_pausable(out):
    ntp = out["token_2022_multisig_nontransferable_pausable"]
    assert (
        ntp["preload"] == "agave genesis --bpf-program"
    ), ntp
    assert ntp["all_agree"] and ntp["pre_state_match"], ntp
    assert (
        ntp["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), ntp
    assert (
        ntp["multisig_len"] == 355 and
        len(set(ntp["members"])) == 3
    ), ntp
    assert (
        ntp["mint_len"] == 207 and
        ntp["alt_mint_len"] == 207 and
        ntp["account_len"] == 178 and
        ntp["ata_len"] == 178
    ), ntp
    assert (
        ntp["pause_authority_before"] ==
        ntp["multisig_account"] and
        ntp["pause_authority_after"] is None and
        ntp["pause_authority_decoded"] is None and
        ntp["alt_pause_authority_decoded"] ==
        ntp["multisig_account"] and
        ntp["alt_paused_decoded"] == 0 and
        ntp["alt_supply_after"] == 0 and
        ntp["paused_after"] is True and
        ntp["paused_decoded"] == 1 and
        ntp["dst_state_after"] == 1 and
        ntp["spare_closed"] is True and
        ntp["holder_lamports_before"] == 0 and
        ntp["holder_lamports_delta"] ==
        ntp["spare_lamports_before_close"] and
        ntp["holder_lamports_after"] ==
        ntp["spare_lamports_before_close"]
    ), ntp
    assert (
        [s["step"] for s in ntp["setup"]] ==
        ['create-multisig', 'create-mint', 'create-alt_mint', 'create-src',
        'create-dst', 'create-spare', 'initialize-multisig',
        'initialize-non-transferable', 'initialize-pausable',
        'initialize-mint', 'initialize-alt-pausable',
        'initialize-alt-non-transferable', 'initialize-alt-mint',
        'initialize-src', 'initialize-dst', 'initialize-spare',
        'mint-src-amount', 'mint-dst-amount']
        and all(s["err"] is None for s in ntp["setup"])
    ), ntp
    assert (
        ntp["non_transferable_error_code"] == 37 and
        ntp["mint_paused_error_code"] == 67 and
        ntp["immutable_owner_error_code"] == 34 and
        ntp["already_in_use_error_code"] == 6 and
        ntp["owner_mismatch_error_code"] == 4 and
        ntp["authority_not_supported_error_code"] == 15
    ), ntp
    assert (
        ntp["supply_after"] == 1133000 and
        ntp["src_amount_after"] == 993000 and
        ntp["dst_amount_after"] == 100000 and
        ntp["ata_amount_after"] == 40000 and
        ntp["delegate_after"] is None and
        ntp["delegated_amount_after"] == 0 and
        ntp["src_tail_hex"] == "020d000000070000001b000000" and
        ntp["dst_tail_hex"] == "020d000000070000001b000000" and
        ntp["ata_tail_hex"] == "02070000000d0000001b000000" and
        ntp["mint_tail_hex"] ==
        "01" + "09000000" + "1a002100" + "00" * 32 + "01"
        and len(ntp["alt_mint_tail_hex"]) == 84
        and ntp["alt_mint_tail_hex"].startswith("011a002100")
        and ntp["alt_mint_tail_hex"].endswith("0009000000")
    ), ntp
    assert (
        [c["label"] for c in ntp["cases"]] ==
        ['get-account-data-size', 'reinitialize-non-transferable',
        'reinitialize-pausable', 'transfer-plain-before-pause',
        'transfer-checked-before-pause', 'approve-checked-delegate',
        'delegate-transfer-checked-before-pause', 'revoke-delegate',
        'set-authority-account-owner-immutable', 'mint-to-dst', 'burn-src',
        'burn-checked-dst', 'create-ata-non-transferable-pausable',
        'mint-to-ata', 'transfer-checked-to-ata',
        'create-ata-non-transferable-pausable-again', 'pause-one-member',
        'pause-duplicate-member', 'pause-member-and-nonmember',
        'pause-unsigned-beside-one-member', 'pause-wrong-authority',
        'pause-two-members', 'pause-again-three-members',
        'transfer-checked-while-paused', 'transfer-plain-while-paused',
        'approve-delegate-while-paused', 'delegate-transfer-while-paused',
        'revoke-delegate-while-paused', 'mint-to-while-paused',
        'burn-while-paused', 'burn-checked-while-paused',
        'freeze-dst-while-paused', 'thaw-dst-while-paused',
        'close-spare-while-paused', 'get-account-data-size-while-paused',
        'resume-one-member', 'resume-duplicate-member',
        'resume-wrong-authority', 'resume-two-members',
        'resume-again-three-members', 'transfer-checked-after-resume',
        'mint-to-src-after-resume', 'rotate-pause-authority-two-members',
        'pause-by-former-multisig', 'pause-by-new-authority',
        'clear-pause-authority-while-paused', 'resume-after-clear',
        'rotate-pause-authority-after-clear',
        'transfer-checked-after-clear-while-paused',
        'transfer-plain-after-clear-while-paused',
        'mint-to-while-stranded-paused',
        'burn-checked-while-stranded-paused',
        'approve-delegate-while-stranded-paused',
        'revoke-delegate-while-stranded-paused']
    ), ntp
    assert (
        [c["actual_ok"] for c in ntp["cases"]] ==
        [True, False, False, False, False, True, False, True, False, True,
        True, True, True, True, False, False, False, False, False, False,
        False, True, True, False, False, True, False, True, False, False,
        False, True, True, True, True, False, False, False, True, True,
        False, True, True, False, True, True, False, False, False, False,
        False, False, True, True]
    ), ntp
    assert (
        [c["error_kind"] for c in ntp["cases"]] ==
        [None, 'Custom', 'Custom', 'Custom', 'Custom', None, 'Custom', None,
        'Custom', None, None, None, None, None, 'Custom', 'IllegalOwner',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature', 'Custom',
        None, None, 'Custom', 'Custom', None, 'Custom', None, 'Custom',
        'Custom', 'Custom', None, None, None, None,
        'MissingRequiredSignature', 'MissingRequiredSignature', 'Custom',
        None, None, 'Custom', None, None, 'Custom', None, None, 'Custom',
        'Custom', 'Custom', 'Custom', 'Custom', 'Custom', None, None]
    ), ntp
    assert (
        [c["error_code"] for c in ntp["cases"]] ==
        [None, 6, 6, 37, 37, None, 37, None, 34, None, None, None, None,
        None, 37, None, None, None, None, None, 4, None, None, 37, 37, None,
        37, None, 67, 67, 67, None, None, None, None, None, None, 4, None,
        None, 37, None, None, 4, None, None, 15, 15, 37, 37, 67, 67, None,
        None]
    ), ntp
    assert (
        [c["signers"] for c in ntp["cases"]] ==
        [[], [], [], ['holder'], ['holder'], ['holder'], ['mallory'],
        ['holder'], ['holder'], ['mint_key'], ['holder'], ['holder'], [],
        ['mint_key'], ['holder'], [], ['member_a'], ['member_a'],
        ['member_a', 'mallory'], ['member_a'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b', 'member_c'],
        ['holder'], ['holder'], ['holder'], ['mallory'], ['holder'],
        ['mint_key'], ['holder'], ['holder'], ['freeze_key'],
        ['freeze_key'], ['holder'], [], ['member_b'], ['member_b'],
        ['member_b', 'member_c'], ['member_b', 'member_c'], ['member_a',
        'member_b', 'member_c'], ['holder'], ['mint_key'], ['member_a',
        'member_c'], ['member_a', 'member_c'], ['new_key'], ['new_key'],
        ['new_key'], ['new_key'], ['holder'], ['holder'], ['mint_key'],
        ['holder'], ['holder'], ['holder']]
    ), ntp
    assert (
        [c["return_data_hex"] for c in ntp["cases"]]
        ==
        ['b200000000000000', None, None, None, None, None, None, None, None,
        None, None, None, 'b200000000000000', None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, 'b200000000000000', None, None, None,
        None, None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None]
    ), ntp
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"]
        for c in ntp["cases"]
    ), ntp
    assert all(
        c["unchanged"] for c in ntp["cases"]
        if not c["actual_ok"]
    ), ntp


def check_token_2022_multisig_nontransferable_cpi_guard(out):
    nt = out[
        "token_2022_multisig_nontransferable_cpi_guard"]
    assert (
        nt["preload"] == "agave genesis --bpf-program"
    ), nt
    assert nt["all_agree"] and nt["pre_state_match"], nt
    assert (
        nt["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), nt
    assert (
        nt["helper_fixture"] ==
        "proof/cpi-helper-program/deploy/"
        "meridian_cpi_helper.so" and
        nt["helper_elf_bytes"] == 26016 and
        nt["helper_elf_sha256"] ==
        "ec599eb1ff22a665e97356d339e8643ed2a5c6c377c041f8f"
        "87b52288c9090be" and
        nt["helper_pin_sha256"] == nt["helper_elf_sha256"] and
        nt["helper_fixture_matches_pin"] is True and
        nt["helper_sbpf_version"] == 3 and
        nt["helper_program_id"] not in nt["members"]
    ), nt
    assert (
        nt["multisig_len"] == 355 and
        len(set(nt["members"])) == 3
    ), nt
    assert (
        nt["mint_len"] == 170 and
        nt["account_len"] == 179 and
        nt["required_account_len"] == 174
    ), nt
    assert (
        nt["src_owner"] == nt["multisig_account"] and
        nt["dst_owner"] == nt["holder_account"] and
        nt["mint_authority_before"] ==
        nt["mint_authority_account"] and
        nt["mint_authority_rotated_to"] ==
        nt["new_key_account"] and
        nt["mint_authority_after"] is None and
        nt["non_transferable_decoded"] is True and
        nt["guard_src_after"] is True and
        nt["guard_src_decoded"] is True and
        nt["guard_dst_decoded"] is None and
        nt["guard_spare_after"] is True and
        nt["delegated_amount_after"] == 60000
    ), nt
    assert (
        [st["step"] for st in nt["setup"]
         if not st["step"].startswith("deploy-helper-")] ==
        ['create-multisig', 'create-mint', 'create-src',
        'create-dst', 'create-spare',
        'initialize-multisig', 'initialize-non-transferable',
        'initialize-mint', 'initialize-src',
        'initialize-dst', 'initialize-spare',
        'mint-src-amount', 'mint-dst-amount']
        and all(st["err"] is None for st in nt["setup"])
    ), nt
    assert (
        nt["non_transferable_error_code"] == 37 and
        nt["cpi_guard_locked_error_code"] == 42 and
        nt["burn_locked_error_code"] == 43 and
        nt["close_locked_error_code"] == 44 and
        nt["approve_locked_error_code"] == 45 and
        nt["immutable_owner_error_code"] == 34 and
        nt["already_in_use_error_code"] == 6 and
        nt["owner_mismatch_error_code"] == 4 and
        nt["fixed_supply_error_code"] == 5
    ), nt
    assert (
        nt["supply_after"] == 1000002 and
        nt["src_amount_after"] == 996995 and
        nt["dst_amount_after"] == 3007 and
        nt["dst_state_after"] == 1 and
        nt["spare_closed"] is True and
        nt["holder_lamports_before"] == 0 and
        nt["holder_lamports_delta"] ==
        nt["spare_lamports_before_close"] and
        nt["src_tail_hex"] ==
        "020d000000070000000b00010001" and
        nt["dst_tail_hex"] ==
        "020d000000070000000000000000" and
        nt["mint_tail_hex"] == "0109000000"
    ), nt
    assert (
        [c["label"] for c in nt["cases"]] ==
        ['get-account-data-size', 'reinitialize-non-transferable',
        'transfer-checked-before-lock', 'transfer-plain-before-lock',
        'cpi-transfer-owner-before-lock',
        'approve-delegate-direct-before-lock',
        'cpi-transfer-delegate-before-lock',
        'enable-cpi-guard-src-one-member',
        'enable-cpi-guard-src-duplicate-member',
        'enable-cpi-guard-src-member-and-nonmember',
        'enable-cpi-guard-src-unsigned-beside-one-member',
        'enable-cpi-guard-src-wrong-authority',
        'enable-cpi-guard-src-two-members',
        'cpi-transfer-owner-while-locked',
        'cpi-transfer-owner-while-locked-one-member',
        'direct-transfer-owner-while-locked', 'transfer-plain-while-locked',
        'cpi-transfer-delegate-while-locked',
        'direct-transfer-delegate-while-locked', 'approve-cpi-while-locked',
        'approve-cpi-while-locked-one-member',
        'approve-direct-while-locked', 'revoke-cpi-while-locked',
        'approve-direct-again-while-locked',
        'burn-direct-owner-while-locked', 'burn-cpi-owner-while-locked',
        'burn-cpi-owner-while-locked-one-member',
        'burn-checked-cpi-delegate-while-locked',
        'mint-to-src-while-locked', 'freeze-dst-while-locked',
        'thaw-dst-while-locked', 'enable-cpi-guard-spare',
        'close-spare-cpi-while-locked', 'clear-src-owner-while-locked',
        'rotate-src-owner-while-locked', 'disable-cpi-guard-src-one-member',
        'disable-cpi-guard-src-two-members',
        'cpi-transfer-owner-while-unlocked',
        'burn-cpi-owner-while-unlocked', 'approve-cpi-while-unlocked',
        'enable-cpi-guard-src-again', 'cpi-transfer-owner-while-relocked',
        'close-spare-direct-while-locked',
        'get-account-data-size-while-locked', 'rotate-mint-authority',
        'mint-to-by-former-mint-authority',
        'mint-to-dst-by-new-mint-authority', 'clear-mint-authority',
        'mint-to-after-clear',
        'disable-cpi-guard-src-one-member-after-clear',
        'disable-cpi-guard-src-two-members-after-clear',
        'cpi-transfer-owner-after-clear-while-unlocked',
        'enable-cpi-guard-src-again-after-clear',
        'burn-checked-direct-owner-while-relocked-after-clear']
    ), nt
    assert (
        [c["actual_ok"] for c in nt["cases"]] ==
        [True, False, False, False, False, True, False, False, False, False,
        False, False, True, False, False, False, False, False, False, False,
        False, True, True, True, True, False, False, True, True, True, True,
        True, False, False, False, False, True, False, True, True, True,
        False, True, True, True, False, True, True, False, False, True,
        False, True, True]
    ), nt
    assert (
        [c["error_kind"] for c in nt["cases"]] ==
        [None, 'Custom', 'Custom', 'Custom', 'Custom', None, 'Custom',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature', 'Custom',
        None, 'Custom', 'Custom', 'Custom', 'Custom', 'Custom', 'Custom',
        'Custom', 'MissingRequiredSignature', None, None, None, None,
        'Custom', 'Custom', None, None, None, None, None, 'Custom',
        'Custom', 'Custom', 'MissingRequiredSignature', None, 'Custom',
        None, None, None, 'Custom', None, None, None, 'Custom', None, None,
        'Custom', 'MissingRequiredSignature', None, 'Custom', None, None]
    ), nt
    assert (
        [c["error_code"] for c in nt["cases"]] ==
        [None, 6, 37, 37, 37, None, 37, None, None, None, None, 4, None, 37,
        37, 37, 37, 37, 37, 45, None, None, None, None, None, 43, 43, None,
        None, None, None, None, 44, 34, 34, None, None, 37, None, None,
        None, 37, None, None, None, 4, None, None, 5, None, None, 37, None,
        None]
    ), nt
    assert (
        [c["signers"] for c in nt["cases"]] ==
        [[], [], ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b'], ['delegate'],
        ['member_a'], ['member_a'], ['member_a', 'mallory'], ['member_a'],
        ['mallory'], ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a'], ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['delegate'], ['delegate'], ['member_a', 'member_b'], ['member_a'],
        ['member_a', 'member_b'], ['member_a', 'member_b'], ['member_a',
        'member_b'], ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a'], ['delegate'], ['mint_key'], ['freeze_key'],
        ['freeze_key'], ['holder'], ['holder'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b'], ['member_a',
        'member_b'], ['member_b', 'member_c'], ['member_b', 'member_c'],
        ['holder'], [], ['mint_key'], ['mint_key'], ['new_key'],
        ['new_key'], ['new_key'], ['member_a'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_c'], ['member_a',
        'member_b']]
    ), nt
    assert (
        [c["via_cpi"] for c in nt["cases"]] ==
        [False, False, False, False, True, False, True, False, False, False,
        False, False, False, True, True, False, False, True, False, True,
        True, False, True, False, False, True, True, True, False, False,
        False, False, True, False, False, False, False, True, True, True,
        False, True, False, False, False, False, False, False, False, False,
        False, True, False, False]
    ), nt
    assert (
        [c["cpi_max_depth"] for c in nt["cases"]] ==
        [1, 1, 1, 1, 2, 1, 2, 1, 1, 1, 1, 1, 1, 2, 2, 1, 1, 2, 1, 2, 2, 1,
        2, 1, 1, 2, 2, 2, 1, 1, 1, 1, 2, 1, 1, 1, 1, 2, 2, 2, 1, 2, 1, 1, 1,
        1, 1, 1, 1, 1, 1, 2, 1, 1]
    ), nt
    assert (
        [c["return_data_hex"] for c in nt["cases"]] ==
        ['ae00000000000000', None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None, None,
        None, 'ae00000000000000', None, None, None, None, None, None, None,
        None, None, None]
    ), nt
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"]
        for c in nt["cases"]
    ), nt
    assert all(
        c["unchanged"] for c in nt["cases"]
        if not c["actual_ok"]
    ), nt


def check_token_2022_multisig_cpi_guard_default_state(out):
    cp = out[
        "token_2022_multisig_cpi_guard_default_state"]
    assert (
        cp["preload"] == "agave genesis --bpf-program"
    ), cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert (
        cp["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), cp
    assert (
        cp["helper_fixture"] ==
        "proof/cpi-helper-program/deploy/"
        "meridian_cpi_helper.so" and
        cp["helper_elf_bytes"] == 26016 and
        cp["helper_elf_sha256"] ==
        "ec599eb1ff22a665e97356d339e8643ed2a5c6c377c041f8f"
        "87b52288c9090be" and
        cp["helper_pin_sha256"] == cp["helper_elf_sha256"] and
        cp["helper_fixture_matches_pin"] is True and
        cp["helper_sbpf_version"] == 3 and
        cp["helper_program_id"] not in cp["members"]
    ), cp
    assert (
        cp["multisig_len"] == 355 and
        len(set(cp["members"])) == 3
    ), cp
    assert (
        cp["mint_len"] == 171 and
        cp["account_len"] == 176 and
        cp["required_account_len"] == 165
    ), cp
    assert (
        cp["src_owner_before"] == cp["multisig_account"] and
        cp["src_owner_after"] == cp["holder_account"] and
        cp["dst_owner"] == cp["holder_account"] and
        cp["freeze_authority_before"] ==
        cp["multisig_account"] and
        cp["freeze_authority_rotated_to"] ==
        cp["new_key_account"] and
        cp["freeze_authority_after"] is None and
        cp["default_state_after"] == 1 and
        cp["default_state_decoded"] == 1 and
        cp["guard_src_after"] is False and
        cp["guard_src_decoded"] is False and
        cp["guard_dst_decoded"] is None and
        cp["guard_spare_after"] is True and
        cp["delegated_amount_after"] == 0
    ), cp
    assert (
        [st["step"] for st in cp["setup"]
         if not st["step"].startswith("deploy-helper-")] ==
        ['create-multisig', 'create-mint', 'create-src',
        'create-dst', 'create-spare',
        'initialize-multisig',
        'initialize-default-account-state',
        'initialize-mint', 'initialize-src',
        'initialize-dst', 'initialize-spare']
        and all(st["err"] is None for st in cp["setup"])
    ), cp
    assert (
        cp["frozen_error_code"] == 17 and
        cp["cpi_guard_locked_error_code"] == 42 and
        cp["burn_locked_error_code"] == 43 and
        cp["close_locked_error_code"] == 44 and
        cp["approve_locked_error_code"] == 45 and
        cp["clear_owner_locked_error_code"] == 47 and
        cp["owner_mismatch_error_code"] == 4 and
        cp["mint_cannot_freeze_error_code"] == 16 and
        cp["no_authority_error_code"] == 29
    ), cp
    assert (
        cp["supply_after"] == 1000000 and
        cp["src_amount_after"] == 948888 and
        cp["dst_amount_after"] == 51112 and
        cp["src_state_after"] == 2 and
        cp["dst_state_after"] == 1 and
        cp["spare_closed"] is True and
        cp["holder_lamports_before"] == 0 and
        cp["holder_lamports_delta"] ==
        cp["spare_lamports_before_close"] and
        cp["spare_lamports_before_close"] and
        cp["src_tail_hex"] == "020b000100000000000000" and
        cp["dst_tail_hex"] == "0200000000000000000000" and
        cp["mint_tail_hex"] == "010600010001"
    ), cp
    assert (
        [c["label"] for c in cp["cases"]] ==
        ['get-account-data-size', 'mint-to-frozen-src',
        'thaw-src-one-member', 'thaw-src-member-and-nonmember',
        'thaw-src-unsigned-beside-one-member',
        'thaw-src-wrong-authority', 'thaw-src-two-members',
        'mint-to-src', 'cpi-transfer-into-frozen-dst',
        'thaw-dst-two-members', 'cpi-transfer-before-lock',
        'approve-direct-before-lock', 'enable-cpi-guard-src-one-member',
        'enable-cpi-guard-src-duplicate-member',
        'enable-cpi-guard-src-member-and-nonmember',
        'enable-cpi-guard-src-unsigned-beside-one-member',
        'enable-cpi-guard-src-wrong-authority',
        'enable-cpi-guard-src-two-members', 'freeze-src-while-locked',
        'cpi-transfer-owner-while-frozen-and-locked',
        'cpi-transfer-owner-while-frozen-and-locked-one-member',
        'cpi-transfer-delegate-while-frozen-and-locked',
        'mint-to-while-frozen-and-locked',
        'burn-cpi-owner-while-frozen-and-locked',
        'approve-cpi-while-frozen-and-locked',
        'revoke-cpi-while-frozen-and-locked',
        'disable-cpi-guard-src-while-frozen',
        'enable-cpi-guard-src-again-while-frozen',
        'enable-cpi-guard-spare-while-frozen',
        'close-spare-cpi-while-frozen-and-locked',
        'close-spare-direct-while-frozen-and-locked',
        'update-default-state-wrong-authority',
        'update-default-state-two-members-while-frozen-and-locked',
        'direct-transfer-after-default-update-still-frozen',
        'thaw-src-while-locked',
        'cpi-transfer-owner-while-thawed-and-locked',
        'direct-transfer-owner-while-thawed-and-locked',
        'approve-direct-while-thawed-and-locked',
        'cpi-transfer-delegate-while-thawed-and-locked',
        'rotate-freeze-authority-two-members-while-locked',
        'freeze-src-by-former-multisig', 'clear-src-owner-while-locked',
        'disable-cpi-guard-src-by-multisig',
        'rotate-src-owner-two-members',
        'enable-cpi-guard-src-by-former-multisig',
        'enable-cpi-guard-src-by-holder',
        'freeze-src-by-new-authority-while-locked',
        'clear-freeze-authority-while-frozen-and-locked',
        'thaw-src-after-clear', 'update-default-state-after-clear',
        'cpi-transfer-by-holder-while-frozen-and-locked-after-clear',
        'direct-transfer-by-holder-while-frozen-and-locked-after-clear',
        'disable-cpi-guard-src-by-holder-after-clear',
        'direct-transfer-by-holder-after-clear-still-frozen']
    ), cp
    assert (
        [c["actual_ok"] for c in cp["cases"]] ==
        [True, False, False, False, False, False, True, True, False,
        True, True, True, False, False, False, False, False, True, True,
        False, False, False, False, False, False, False, True, True,
        True, False, True, False, True, False, True, False, True, True,
        True, True, False, False, True, True, False, True, True, True,
        False, False, False, False, True, False]
    ), cp
    assert (
        [c["error_kind"] for c in cp["cases"]] ==
        [None, 'Custom', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'Custom', None, None, 'Custom', None, None, None,
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'Custom', None, None, 'Custom', 'Custom', 'Custom', 'Custom',
        'Custom', 'Custom', 'Custom', None, None, None, 'Custom', None,
        'Custom', None, 'Custom', None, 'Custom', None, None, None,
        None, 'Custom', 'Custom', None, None, 'Custom', None, None,
        None, 'Custom', 'Custom', 'Custom', 'Custom', None, 'Custom']
    ), cp
    assert (
        [c["error_code"] for c in cp["cases"]] ==
        [None, 17, None, None, None, 4, None, None, 17, None, None,
        None, None, None, None, None, 4, None, None, 17, 17, 17, 17, 17,
        17, 17, None, None, None, 44, None, 4, None, 17, None, 42, None,
        None, None, None, 4, 47, None, None, 4, None, None, None, 16,
        29, 17, 17, None, 17]
    ), cp
    assert (
        [c["signers"] for c in cp["cases"]] ==
        [[], ['mint_key'], ['member_a'], ['member_a', 'mallory'],
        ['member_a'], ['mallory'], ['member_a', 'member_b'],
        ['mint_key'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a'], ['member_a'],
        ['member_a', 'mallory'], ['member_a'], ['mallory'],
        ['member_a', 'member_b'], ['member_a', 'member_c'],
        ['member_a', 'member_b'], ['member_a'], ['delegate'],
        ['mint_key'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_b', 'member_c'], ['member_a', 'member_c'], ['holder'],
        ['holder'], ['holder'], ['mallory'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_b', 'member_c'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['delegate'],
        ['member_a', 'member_b'], ['member_a', 'member_c'],
        ['member_a', 'member_b'], ['member_a', 'member_c'],
        ['member_a', 'member_b'], ['member_a', 'member_b'], ['holder'],
        ['new_key'], ['new_key'], ['new_key'], ['new_key'], ['holder'],
        ['holder'], ['holder'], ['holder']]
    ), cp
    assert (
        [c["via_cpi"] for c in cp["cases"]] ==
        [False, False, False, False, False, False, False, False, True,
        False, True, False, False, False, False, False, False, False,
        False, True, True, True, False, True, True, True, False, False,
        False, True, False, False, False, False, False, True, False,
        False, True, False, False, False, False, False, False, False,
        False, False, False, False, True, False, False, False]
    ), cp
    assert (
        [c["cpi_max_depth"] for c in cp["cases"]] ==
        [1, 1, 1, 1, 1, 1, 1, 1, 2, 1, 2, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2,
        2, 1, 2, 2, 2, 1, 1, 1, 2, 1, 1, 1, 1, 1, 2, 1, 1, 2, 1, 1, 1,
        1, 1, 1, 1, 1, 1, 1, 1, 2, 1, 1, 1]
    ), cp
    assert (
        [c["return_data_hex"] for c in cp["cases"]] ==
        ['a500000000000000', None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None]
    ), cp


def check_token_2022_multisig_nontransferable_default_state(out):
    nd = out[
        "token_2022_multisig_nontransferable_default_state"]
    assert (
        nd["preload"] == "agave genesis --bpf-program"
    ), nd
    assert nd["all_agree"] and nd["pre_state_match"], nd
    assert (
        nd["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), nd
    assert (
        nd["multisig_len"] == 355 and
        len(set(nd["members"])) == 3
    ), nd
    assert (
        nd["mint_len"] == 175 and
        nd["alt_mint_len"] == 175 and
        nd["account_len"] == 174 and
        nd["ata_len"] == 174
    ), nd
    assert (
        nd["src_owner"] == nd["multisig_account"] and
        nd["dst_owner"] == nd["holder_account"] and
        nd["freeze_authority_before"] ==
        nd["multisig_account"] and
        nd["freeze_authority_rotated_to"] ==
        nd["new_key_account"] and
        nd["freeze_authority_after"] is None and
        nd["default_state_after"] == 1 and
        nd["default_state_decoded"] == 1 and
        nd["non_transferable_decoded"] is True and
        nd["alt_default_state_decoded"] == 2 and
        nd["alt_non_transferable_decoded"] is True and
        nd["alt_supply_after"] == 0 and
        nd["delegated_amount_after"] == 0
    ), nd
    assert (
        [st["step"] for st in nd["setup"]] ==
        ['create-multisig', 'create-mint', 'create-alt_mint',
        'create-src', 'create-dst', 'create-spare',
        'initialize-multisig',
        'initialize-non-transferable',
        'initialize-default-account-state',
        'initialize-mint',
        'initialize-alt-default-account-state',
        'initialize-alt-non-transferable',
        'initialize-alt-mint', 'initialize-src',
        'initialize-dst', 'initialize-spare']
        and all(st["err"] is None for st in nd["setup"])
    ), nd
    assert (
        nd["frozen_error_code"] == 17 and
        nd["non_transferable_error_code"] == 37 and
        nd["already_in_use_error_code"] == 6 and
        nd["owner_mismatch_error_code"] == 4 and
        nd["mint_cannot_freeze_error_code"] == 16 and
        nd["no_authority_error_code"] == 29 and
        nd["invalid_combination_error_code"] == 51
    ), nd
    assert (
        nd["supply_after"] == 1035000 and
        nd["src_amount_after"] == 990000 and
        nd["dst_amount_after"] == 5000 and
        nd["ata_amount_after"] == 40000 and
        nd["src_state_after"] == 2 and
        nd["dst_state_after"] == 1 and
        nd["ata_state_after"] == 1 and
        nd["spare_closed"] is True and
        nd["holder_lamports_before"] == 0 and
        nd["holder_lamports_delta"] ==
        nd["spare_lamports_before_close"] and
        nd["spare_lamports_before_close"] and
        nd["src_tail_hex"] == "020d00000007000000" and
        nd["dst_tail_hex"] == "020d00000007000000" and
        nd["ata_tail_hex"] == "02070000000d000000" and
        nd["mint_tail_hex"] == "01090000000600010001" and
        nd["alt_mint_tail_hex"] == "01060001000209000000"
    ), nd
    assert (
        [c["label"] for c in nd["cases"]] ==
        ['get-account-data-size', 'reinitialize-non-transferable',
        'reinitialize-default-account-state', 'mint-to-frozen-src',
        'thaw-src-one-member', 'thaw-src-duplicate-member',
        'thaw-src-member-and-nonmember',
        'thaw-src-unsigned-beside-one-member',
        'thaw-src-wrong-authority', 'thaw-src-two-members',
        'mint-to-src', 'transfer-checked-into-frozen-dst',
        'transfer-plain-into-frozen-dst', 'mint-to-frozen-dst',
        'burn-src-thawed', 'approve-delegate-thawed-src',
        'delegate-transfer-into-frozen-dst', 'thaw-dst-two-members',
        'mint-to-dst-thawed', 'transfer-checked-thawed',
        'transfer-plain-thawed', 'delegate-transfer-thawed',
        'burn-checked-dst-thawed', 'freeze-src-one-member',
        'freeze-src-two-members', 'transfer-checked-frozen-src',
        'transfer-plain-frozen-src', 'delegate-transfer-frozen-src',
        'mint-to-frozen-src-again', 'burn-frozen-src',
        'burn-checked-frozen-src', 'approve-delegate-frozen-src',
        'revoke-delegate-frozen-src', 'close-frozen-spare',
        'create-ata-default-frozen', 'mint-to-frozen-ata',
        'update-default-state-one-member',
        'update-default-state-two-members',
        'transfer-checked-after-default-update-still-frozen-src',
        'thaw-src-again-two-members', 'transfer-checked-after-thaw',
        'revoke-delegate-thawed', 'thaw-ata-two-members', 'mint-to-ata',
        'rotate-freeze-authority-two-members',
        'freeze-src-by-former-multisig',
        'mint-to-dst-after-freeze-rotate',
        'freeze-src-by-new-authority',
        'clear-freeze-authority-while-frozen', 'thaw-src-after-clear',
        'update-default-state-after-clear', 'mint-to-dst-after-clear',
        'burn-frozen-src-after-clear',
        'transfer-checked-stranded-frozen-src']
    ), nd
    assert (
        [c["actual_ok"] for c in nd["cases"]] ==
        [True, False, False, False, False, False, False, False, False,
        True, True, False, False, False, True, True, False, True, True,
        False, False, False, True, False, True, False, False, False,
        False, False, False, False, False, True, True, False, False,
        True, False, True, False, True, True, True, True, False, True,
        True, True, False, False, True, False, False]
    ), nd
    assert (
        [c["error_kind"] for c in nd["cases"]] ==
        [None, 'Custom', 'Custom', 'Custom', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, None, 'Custom',
        'Custom', 'Custom', None, None, 'Custom', None, None, 'Custom',
        'Custom', 'Custom', None, 'MissingRequiredSignature', None,
        'Custom', 'Custom', 'Custom', 'Custom', 'Custom', 'Custom',
        'Custom', 'Custom', None, None, 'Custom',
        'MissingRequiredSignature', None, 'Custom', None, 'Custom',
        None, None, None, None, 'Custom', None, None, None, 'Custom',
        'Custom', None, 'Custom', 'Custom']
    ), nd
    assert (
        [c["error_code"] for c in nd["cases"]] ==
        [None, 6, 6, 17, None, None, None, None, 4, None, None, 37, 37,
        17, None, None, 37, None, None, 37, 37, 37, None, None, None,
        17, 17, 17, 17, 17, 17, 17, 17, None, None, 17, None, None, 17,
        None, 37, None, None, None, None, 4, None, None, None, 16, 29,
        None, 17, 17]
    ), nd
    assert (
        [c["signers"] for c in nd["cases"]] ==
        [[], [], [], ['mint_key'], ['member_a'], ['member_a'],
        ['member_a', 'mallory'], ['member_a'], ['mallory'], ['member_a',
        'member_b'], ['mint_key'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['mint_key'], ['member_a',
        'member_b'], ['member_a', 'member_b'], ['delegate'],
        ['member_b', 'member_c'], ['mint_key'], ['member_a',
        'member_b'], ['member_a', 'member_b'], ['delegate'], ['holder'],
        ['member_a'], ['member_a', 'member_c'], ['member_a',
        'member_b'], ['member_a', 'member_b'], ['delegate'],
        ['mint_key'], ['member_a', 'member_b'], ['member_a',
        'member_b'], ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['holder'], [], ['mint_key'], ['member_a'], ['member_a',
        'member_b'], ['member_a', 'member_b'], ['member_b', 'member_c'],
        ['member_a', 'member_b'], ['member_a', 'member_b'], ['member_a',
        'member_c'], ['mint_key'], ['member_a', 'member_b'],
        ['member_a', 'member_c'], ['mint_key'], ['new_key'],
        ['new_key'], ['new_key'], ['new_key'], ['mint_key'],
        ['member_a', 'member_b'], ['member_a', 'member_b']]
    ), nd
    assert (
        [c["return_data_hex"] for c in nd["cases"]] ==
        ['ae00000000000000', None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, 'ae00000000000000', None,
        None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None]
    ), nd
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"]
        for c in nd["cases"]
    ), nd
    assert all(
        c["unchanged"] for c in nd["cases"]
        if not c["actual_ok"]
    ), nd


def check_token_2022_multisig_memo_pausable(out):
    mp = out["token_2022_multisig_memo_pausable"]
    assert (
        mp["preload"] == "agave genesis --bpf-program"
    ), mp
    assert mp["all_agree"] and mp["pre_state_match"], mp
    assert (
        mp["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), mp
    assert (
        mp["multisig_len"] == 355 and
        len(set(mp["members"])) == 3
    ), mp
    assert (
        mp["mint_len"] == 203 and
        mp["account_len"] == 175 and
        mp["required_account_len"] == 170
    ), mp
    assert (
        mp["src_owner"] == mp["holder_account"] and
        mp["dst_owner_before"] == mp["multisig_account"] and
        mp["dst_owner_after"] == mp["holder_account"] and
        mp["pause_authority_before"] ==
        mp["multisig_account"] and
        mp["pause_authority_rotated_to"] ==
        mp["new_key_account"] and
        mp["pause_authority_after"] is None and
        mp["pause_authority_decoded"] is None and
        mp["paused_after"] is True and
        mp["paused_decoded"] is True and
        mp["freeze_authority_rotated_to"] ==
        mp["holder_account"] and
        mp["freeze_authority_after"] is None and
        mp["memo_dst_after"] is False and
        mp["memo_dst_decoded"] is False and
        mp["dst_state_after"] == 1 and
        mp["delegate_after"] == "delegate" and
        mp["delegated_amount_after"] == 50000
    ), mp
    assert (
        [st["step"] for st in mp["setup"]] ==
        ['create-multisig', 'create-mint', 'create-src',
        'create-dst', 'create-spare', 'initialize-multisig',
        'initialize-pausable', 'initialize-mint',
        'initialize-src', 'initialize-dst',
        'initialize-spare']
        and all(st["err"] is None for st in mp["setup"])
    ), mp
    assert (
        mp["memo_error_code"] == 36 and
        mp["mint_paused_error_code"] == 67 and
        mp["mint_required_error_code"] == 31 and
        mp["already_in_use_error_code"] == 6 and
        mp["owner_mismatch_error_code"] == 4 and
        mp["authority_not_supported_error_code"] == 15 and
        mp["mint_cannot_freeze_error_code"] == 16 and
        mp["frozen_error_code"] == 17
    ), mp
    assert (
        mp["supply_after"] == 999543 and
        mp["src_amount_after"] == 856539 and
        mp["dst_amount_after"] == 143004 and
        mp["spare_closed"] is True and
        mp["holder_lamports_before"] == 0 and
        mp["holder_lamports_delta"] ==
        mp["spare_lamports_before_close"] and
        mp["spare_lamports_before_close"] and
        mp["src_tail_hex"] == "021b0000000000000000" and
        mp["dst_tail_hex"] == "021b0000000800010000" and
        mp["mint_tail_hex"] ==
        "011a002100" + "00" * 32 + "01"
    ), mp
    assert (
        [c["label"] for c in mp["cases"]] ==
        ['get-account-data-size', 'reinitialize-pausable',
        'mint-to-src', 'enable-memo-dst-one-member',
        'enable-memo-dst-member-and-nonmember',
        'enable-memo-dst-unsigned-multisig-beside-one-member',
        'enable-memo-dst-wrong-authority',
        'enable-memo-dst-two-members',
        'transfer-checked-no-memo',
        'transfer-checked-memo-separated',
        'transfer-checked-with-memo',
        'transfer-plain-with-memo',
        'mint-to-gated-dst-no-memo',
        'burn-gated-dst-no-memo', 'approve-delegate',
        'delegate-transfer-no-memo',
        'delegate-transfer-with-memo', 'pause-one-member',
        'pause-wrong-authority', 'pause-two-members',
        'transfer-checked-no-memo-while-paused',
        'transfer-checked-with-memo-while-paused',
        'transfer-plain-no-memo-while-paused',
        'delegate-transfer-no-memo-while-paused',
        'mint-to-gated-dst-while-paused',
        'burn-src-while-paused',
        'approve-delegate-while-paused',
        'revoke-delegate-while-paused',
        'disable-memo-dst-two-members-while-paused',
        'transfer-no-memo-while-paused-after-disable',
        'enable-memo-dst-two-members-while-paused',
        'freeze-dst-while-paused',
        'transfer-with-memo-into-frozen-while-paused',
        'thaw-dst-while-paused', 'close-spare-while-paused',
        'resume-one-member', 'resume-two-members',
        'transfer-empty-memo-after-resume',
        'rotate-pause-authority-two-members',
        'pause-by-former-multisig',
        'pause-by-new-authority',
        'rotate-freeze-authority-while-paused',
        'freeze-dst-by-former-freeze-key',
        'clear-freeze-authority-while-paused',
        'freeze-dst-after-freeze-clear',
        'clear-pause-authority-while-paused',
        'resume-after-pause-clear',
        'transfer-no-memo-stranded-paused',
        'transfer-with-memo-stranded-paused',
        'rotate-dst-owner-two-members',
        'disable-memo-by-former-multisig',
        'disable-memo-by-holder',
        'transfer-no-memo-after-disable-stranded',
        'approve-delegate-stranded']
    ), mp
    assert (
        [c["actual_ok"] for c in mp["cases"]] ==
        [True, False, True, False, False, False, False,
        True, False, False, True, False, True, True, True,
        False, True, False, False, True, False, False,
        False, False, False, False, True, True, True, False,
        True, True, False, True, True, False, True, True,
        True, False, True, True, False, True, False, True,
        False, False, False, True, False, True, False, True]
    ), mp
    assert (
        [c["error_kind"] for c in mp["cases"]] ==
        [None, 'Custom', None, 'MissingRequiredSignature',
        'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None,
        'Custom', 'Custom', None, 'Custom', None, None,
        None, 'Custom', None, 'MissingRequiredSignature',
        'Custom', None, 'Custom', 'Custom', 'Custom',
        'Custom', 'Custom', 'Custom', None, None, None,
        'Custom', None, None, 'Custom', None, None,
        'MissingRequiredSignature', None, None, None,
        'Custom', None, None, 'Custom', None, 'Custom',
        None, 'Custom', 'Custom', 'Custom', None, 'Custom',
        None, 'Custom', None]
    ), mp
    assert (
        [c["error_code"] for c in mp["cases"]] ==
        [None, 6, None, None, None, None, 4, None, 36, 36,
        None, 31, None, None, None, 36, None, None, 4, None,
        67, 67, 31, 67, 67, 67, None, None, None, 67, None,
        None, 67, None, None, None, None, None, None, 4,
        None, None, 4, None, 16, None, 15, 67, 67, None, 4,
        None, 67, None]
    ), mp
    assert (
        [c["signers"] for c in mp["cases"]] ==
        [[], [], ['mint_key'], ['member_a'], ['member_a',
        'mallory'], ['member_a'], ['mallory'], ['member_a',
        'member_b'], ['holder'], ['holder'], ['holder'],
        ['holder'], ['mint_key'], ['member_a', 'member_b'],
        ['holder'], ['delegate'], ['delegate'],
        ['member_a'], ['member_a', 'member_b'], ['member_a',
        'member_b'], ['holder'], ['holder'], ['holder'],
        ['delegate'], ['mint_key'], ['holder'], ['holder'],
        ['holder'], ['member_b', 'member_c'], ['holder'],
        ['member_a', 'member_c'], ['freeze_key'],
        ['holder'], ['freeze_key'], ['holder'],
        ['member_b'], ['member_b', 'member_c'], ['holder'],
        ['member_a', 'member_b'], ['member_a', 'member_c'],
        ['new_key'], ['freeze_key'], ['freeze_key'],
        ['holder'], ['holder'], ['new_key'], ['new_key'],
        ['holder'], ['holder'], ['member_a', 'member_b'],
        ['member_a', 'member_c'], ['holder'], ['holder'],
        ['holder']]
    ), mp
    assert (
        [c["return_data_hex"] for c in mp["cases"]] ==
        ['aa00000000000000', None, None, None, None, None,
        None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None]
    ), mp
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"]
        for c in mp["cases"]
    ), mp
    assert all(
        c["unchanged"] for c in mp["cases"]
        if not c["actual_ok"]
    ), mp


def check_token_2022_multisig_memo_nontransferable(out):
    mn = out["token_2022_multisig_memo_nontransferable"]
    assert (
        mn["preload"] == "agave genesis --bpf-program"
    ), mn
    assert mn["all_agree"] and mn["pre_state_match"], mn
    assert (
        mn["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), mn
    assert (
        mn["multisig_len"] == 355 and
        len(set(mn["members"])) == 3
    ), mn
    assert (
        mn["mint_len"] == 170 and
        mn["account_len"] == 179 and
        mn["required_account_len"] == 174
    ), mn
    assert (
        mn["src_owner"] == mn["holder_account"] and
        mn["dst_owner"] == mn["multisig_account"] and
        mn["mint_authority_rotated_to"] ==
        mn["new_key_account"] and
        mn["mint_authority_after"] is None and
        mn["freeze_authority_rotated_to"] ==
        mn["holder_account"] and
        mn["freeze_authority_after"] is None and
        mn["non_transferable_decoded"] is True and
        mn["memo_dst_after"] is True and
        mn["memo_dst_decoded"] is True and
        mn["src_state_after"] == 1 and
        mn["dst_state_after"] == 2 and
        mn["delegate_after"] is None and
        mn["delegated_amount_after"] == 0
    ), mn
    assert (
        [st["step"] for st in mn["setup"]] ==
        ['create-multisig', 'create-mint', 'create-src',
        'create-dst', 'create-spare', 'initialize-multisig',
        'initialize-non-transferable', 'initialize-mint',
        'initialize-src', 'initialize-dst',
        'initialize-spare']
        and all(st["err"] is None for st in mn["setup"])
    ), mn
    assert (
        mn["memo_error_code"] == 36 and
        mn["non_transferable_error_code"] == 37 and
        mn["already_in_use_error_code"] == 6 and
        mn["owner_mismatch_error_code"] == 4 and
        mn["immutable_owner_error_code"] == 34 and
        mn["fixed_supply_error_code"] == 5 and
        mn["mint_cannot_freeze_error_code"] == 16 and
        mn["frozen_error_code"] == 17
    ), mn
    assert (
        mn["supply_after"] == 999475 and
        mn["src_amount_after"] == 987655 and
        mn["dst_amount_after"] == 11820 and
        mn["spare_closed"] is True and
        mn["holder_lamports_before"] == 0 and
        mn["holder_lamports_delta"] ==
        mn["spare_lamports_before_close"] and
        mn["spare_lamports_before_close"] and
        mn["src_tail_hex"] ==
        "020d000000070000000000000000" and
        mn["dst_tail_hex"] ==
        "020d000000070000000800010001" and
        mn["mint_tail_hex"] == "0109000000"
    ), mn
    assert (
        [c["label"] for c in mn["cases"]] ==
        ['get-account-data-size',
         'reinitialize-non-transferable',
         'mint-to-src',
         'enable-memo-dst-one-member',
         'enable-memo-dst-member-and-nonmember',
         'enable-memo-dst-unsigned-multisig-beside-one-member',
         'enable-memo-dst-wrong-authority',
         'enable-memo-dst-two-members',
         'transfer-checked-no-memo',
         'transfer-checked-memo-separated',
         'transfer-checked-with-memo',
         'transfer-plain-no-memo',
         'transfer-plain-with-memo',
         'mint-to-gated-dst-no-memo',
         'burn-gated-dst-no-memo',
         'approve-delegate',
         'delegate-transfer-no-memo',
         'delegate-transfer-with-memo',
         'revoke-delegate',
         'disable-memo-dst-two-members',
         'transfer-checked-no-memo-after-disable',
         'enable-memo-dst-two-members-again',
         'freeze-dst',
         'transfer-with-memo-into-frozen-dst',
         'transfer-no-memo-into-frozen-dst',
         'mint-to-frozen-gated-dst',
         'burn-frozen-gated-dst',
         'thaw-dst',
         'freeze-src',
         'transfer-no-memo-from-frozen-src',
         'thaw-src',
         'close-spare',
         'rotate-dst-owner-two-members',
         'rotate-src-owner',
         'disable-memo-by-holder',
         'rotate-mint-authority',
         'mint-to-src-by-former-mint-key',
         'mint-to-gated-dst-by-new-authority',
         'clear-mint-authority',
         'mint-to-gated-dst-after-mint-clear',
         'rotate-freeze-authority',
         'freeze-dst-by-former-freeze-key',
         'freeze-dst-by-holder',
         'clear-freeze-authority-while-frozen',
         'thaw-dst-after-freeze-clear',
         'transfer-with-memo-into-stranded-frozen-dst',
         'burn-stranded-frozen-dst',
         'disable-memo-dst-stranded-frozen',
         'transfer-no-memo-stranded-frozen',
         'enable-memo-dst-stranded-frozen',
         'approve-delegate-stranded',
         'delegate-transfer-with-memo-stranded',
         'revoke-delegate-stranded',
         'burn-src']
    ), mn
    assert (
        [c["actual_ok"] for c in mn["cases"]] ==
        [True,
         False,
         True,
         False,
         False,
         False,
         False,
         True,
         False,
         False,
         False,
         False,
         False,
         True,
         True,
         True,
         False,
         False,
         True,
         True,
         False,
         True,
         True,
         False,
         False,
         False,
         False,
         True,
         True,
         False,
         True,
         True,
         False,
         False,
         False,
         True,
         False,
         True,
         True,
         False,
         True,
         False,
         True,
         True,
         False,
         False,
         False,
         True,
         False,
         True,
         True,
         False,
         True,
         True]
    ), mn
    assert (
        [c["error_kind"] for c in mn["cases"]] ==
        [None,
         'Custom',
         None,
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom',
         None,
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         None,
         None,
         None,
         'Custom',
         'Custom',
         None,
         None,
         'Custom',
         None,
         None,
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         None,
         None,
         'Custom',
         None,
         None,
         'Custom',
         'Custom',
         'Custom',
         None,
         'Custom',
         None,
         None,
         'Custom',
         None,
         'Custom',
         None,
         None,
         'Custom',
         'Custom',
         'Custom',
         None,
         'Custom',
         None,
         None,
         'Custom',
         None,
         None]
    ), mn
    assert (
        [c["error_code"] for c in mn["cases"]] ==
        [None,
         6,
         None,
         None,
         None,
         None,
         4,
         None,
         37,
         37,
         37,
         37,
         37,
         None,
         None,
         None,
         37,
         37,
         None,
         None,
         37,
         None,
         None,
         37,
         37,
         17,
         17,
         None,
         None,
         17,
         None,
         None,
         34,
         34,
         4,
         None,
         4,
         None,
         None,
         5,
         None,
         4,
         None,
         None,
         16,
         37,
         17,
         None,
         37,
         None,
         None,
         37,
         None,
         None]
    ), mn
    assert (
        [c["signers"] for c in mn["cases"]] ==
        [[],
         [],
         ['mint_key'],
         ['member_a'],
         ['member_a', 'mallory'],
         ['member_a'],
         ['mallory'],
         ['member_a', 'member_b'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['mint_key'],
         ['member_a', 'member_b'],
         ['holder'],
         ['delegate'],
         ['delegate'],
         ['holder'],
         ['member_b', 'member_c'],
         ['holder'],
         ['member_a', 'member_c'],
         ['freeze_key'],
         ['holder'],
         ['holder'],
         ['mint_key'],
         ['member_a', 'member_b'],
         ['freeze_key'],
         ['freeze_key'],
         ['holder'],
         ['freeze_key'],
         ['holder'],
         ['member_a', 'member_b'],
         ['holder'],
         ['holder'],
         ['mint_key'],
         ['mint_key'],
         ['new_key'],
         ['new_key'],
         ['new_key'],
         ['freeze_key'],
         ['freeze_key'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['member_a', 'member_b'],
         ['member_b', 'member_c'],
         ['holder'],
         ['member_a', 'member_c'],
         ['holder'],
         ['delegate'],
         ['holder'],
         ['holder']]
    ), mn
    assert (
        [c["return_data_hex"] for c in mn["cases"]] ==
        ['ae00000000000000',
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None]
    ), mn
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"]
        for c in mn["cases"]
    ), mn
    assert all(
        c["unchanged"] for c in mn["cases"]
        if not c["actual_ok"]
    ), mn


def check_token_2022_multisig_memo_interest(out):
    mi = out["token_2022_multisig_memo_interest"]
    assert (
        mi["preload"] == "agave genesis --bpf-program"
    ), mi
    assert mi["all_agree"] and mi["pre_state_match"], mi
    assert (
        mi["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), mi
    assert (
        mi["multisig_len"] == 355 and
        len(set(mi["members"])) == 3
    ), mi
    assert (
        mi["mint_len"] == 222 and
        mi["account_len"] == 171 and
        mi["required_account_len"] == 165
    ), mi
    assert (
        mi["src_owner"] == mi["holder_account"] and
        mi["dst_owner_before"] == mi["multisig_account"] and
        mi["dst_owner_after"] == mi["holder_account"] and
        mi["rate_authority_before"] ==
        mi["multisig_account"] and
        mi["rate_authority_rotated_to"] ==
        mi["new_key_account"] and
        mi["rate_authority_after"] is None and
        mi["rate_authority_decoded"] is None and
        mi["initial_rate"] == 500 and
        mi["current_rate_after"] == 750 and
        mi["current_rate_decoded"] == 750 and
        mi["freeze_authority_rotated_to"] ==
        mi["holder_account"] and
        mi["freeze_authority_after"] is None and
        mi["memo_dst_after"] is False and
        mi["memo_dst_decoded"] is False and
        mi["dst_state_after"] == 1 and
        mi["delegate_after"] == "delegate" and
        mi["delegated_amount_after"] == 50000
    ), mi
    assert (
        [st["step"] for st in mi["setup"]] ==
        ['create-multisig', 'create-mint', 'create-src',
        'create-dst', 'create-spare', 'initialize-multisig',
        'initialize-interest-bearing', 'initialize-mint',
        'initialize-src', 'initialize-dst',
        'initialize-spare']
        and all(st["err"] is None for st in mi["setup"])
    ), mi
    assert (
        mi["memo_error_code"] == 36 and
        mi["already_in_use_error_code"] == 6 and
        mi["owner_mismatch_error_code"] == 4 and
        mi["no_authority_error_code"] == 29 and
        mi["authority_not_supported_error_code"] == 15 and
        mi["mint_cannot_freeze_error_code"] == 16 and
        mi["frozen_error_code"] == 17
    ), mi
    assert (
        mi["supply_after"] == 999543 and
        mi["src_amount_after"] == 824080 and
        mi["dst_amount_after"] == 175463 and
        mi["spare_closed"] is True and
        mi["holder_lamports_before"] == 0 and
        mi["holder_lamports_delta"] ==
        mi["spare_lamports_before_close"] and
        mi["spare_lamports_before_close"] and
        mi["src_tail_hex"] == "02" + "00" * 5 and
        mi["dst_tail_hex"] == "020800010000" and
        mi["mint_tail_hex"].startswith(
            "010a003400" + "00" * 32)
    ), mi
    assert (
        [c["label"] for c in mi["cases"]] ==
        ['get-account-data-size', 'reinitialize-interest-bearing', 'mint-to-src',
        'enable-memo-dst-one-member', 'enable-memo-dst-member-and-nonmember',
        'enable-memo-dst-unsigned-multisig-beside-one-member',
        'enable-memo-dst-wrong-authority', 'enable-memo-dst-two-members',
        'transfer-checked-no-memo', 'transfer-checked-memo-separated',
        'transfer-checked-with-memo', 'transfer-plain-no-memo',
        'transfer-plain-with-memo', 'mint-to-gated-dst-no-memo',
        'burn-gated-dst-no-memo', 'approve-delegate', 'delegate-transfer-no-memo',
        'delegate-transfer-with-memo', 'amount-to-ui-amount-gated',
        'ui-amount-to-amount-gated', 'update-rate-one-member',
        'update-rate-member-and-nonmember',
        'update-rate-unsigned-multisig-beside-one-member',
        'update-rate-wrong-authority', 'update-rate-two-members',
        'transfer-checked-no-memo-after-rate-update',
        'transfer-empty-memo-after-rate-update', 'freeze-dst',
        'transfer-with-memo-into-frozen-dst', 'transfer-no-memo-into-frozen-dst',
        'mint-to-frozen-gated-dst-no-memo', 'burn-frozen-gated-dst',
        'update-rate-two-members-while-dst-frozen',
        'disable-memo-dst-two-members-while-frozen',
        'enable-memo-dst-two-members-while-frozen', 'thaw-dst', 'revoke-delegate',
        'close-spare', 'rotate-rate-authority-two-members',
        'update-rate-by-former-multisig', 'update-rate-by-new-authority',
        'rotate-freeze-authority', 'freeze-dst-by-former-freeze-key',
        'clear-freeze-authority', 'freeze-dst-after-freeze-clear',
        'rotate-dst-owner-two-members', 'disable-memo-by-former-multisig',
        'disable-memo-by-holder', 'transfer-no-memo-after-disable',
        'clear-rate-authority', 'update-rate-after-clear',
        'rotate-rate-authority-after-clear', 'amount-to-ui-amount-after-clear',
        'approve-delegate-after-clear']
    ), mi
    assert (
        [c["actual_ok"] for c in mi["cases"]] ==
        [True, False, True, False, False, False, False, True, False, False, True, False,
        True, True, True, True, False, True, True, True, False, False, False, False,
        True, False, True, True, False, False, False, False, True, True, True, True,
        True, True, True, False, True, True, False, True, False, True, False, True,
        True, True, False, False, True, True]
    ), mi
    assert (
        [c["error_kind"] for c in mi["cases"]] ==
        [None, 'Custom', None, 'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, 'Custom', 'Custom', None, 'Custom',
        None, None, None, None, 'Custom', None, None, None, 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature', 'Custom', None,
        'Custom', None, None, 'Custom', 'Custom', 'Custom', 'Custom', None, None, None,
        None, None, None, None, 'Custom', None, None, 'Custom', None, 'Custom', None,
        'Custom', None, None, None, 'Custom', 'Custom', None, None]
    ), mi
    assert (
        [c["error_code"] for c in mi["cases"]] ==
        [None, 6, None, None, None, None, 4, None, 36, 36, None, 36, None, None, None,
        None, 36, None, None, None, None, None, None, 4, None, 36, None, None, 17, 17,
        17, 17, None, None, None, None, None, None, None, 4, None, None, 4, None, 16,
        None, 4, None, None, None, 29, 15, None, None]
    ), mi
    assert (
        [c["signers"] for c in mi["cases"]] ==
        [[], [], ['mint_key'], ['member_a'], ['member_a', 'mallory'], ['member_a'],
        ['mallory'], ['member_a', 'member_b'], ['holder'], ['holder'], ['holder'],
        ['holder'], ['holder'], ['mint_key'], ['member_a', 'member_b'], ['holder'],
        ['delegate'], ['delegate'], [], [], ['member_a'], ['member_a', 'mallory'],
        ['member_a'], ['member_a', 'member_b'], ['member_a', 'member_b'], ['holder'],
        ['holder'], ['freeze_key'], ['holder'], ['holder'], ['mint_key'], ['member_a',
        'member_b'], ['member_b', 'member_c'], ['member_b', 'member_c'], ['member_a',
        'member_c'], ['freeze_key'], ['holder'], ['holder'], ['member_a', 'member_b'],
        ['member_a', 'member_c'], ['new_key'], ['freeze_key'], ['freeze_key'],
        ['holder'], ['holder'], ['member_a', 'member_b'], ['member_a', 'member_c'],
        ['holder'], ['holder'], ['new_key'], ['new_key'], ['new_key'], [], ['holder']]
    ), mi
    assert (
        [c["return_data_hex"] for c in mi["cases"]] ==
        ['a500000000000000', None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, '31', '40420f0000000000', None, None,
        None, None, None, None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, '31', None]
    ), mi
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["interest_match"] and c["return_match"]
        for c in mi["cases"]
    ), mi
    assert all(
        c["unchanged"] for c in mi["cases"]
        if not c["actual_ok"]
    ), mi


def check_token_2022_multisig_interest_cpi_guard(out):
    ic = out["token_2022_multisig_interest_cpi_guard"]
    assert (
        ic["preload"] == "agave genesis --bpf-program"
    ), ic
    assert ic["all_agree"] and ic["pre_state_match"], ic
    assert (
        ic["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), ic
    assert (
        ic["helper_elf_sha256"] == ic["helper_pin_sha256"]
    ), ic
    assert (
        ic["multisig_len"] == 355 and
        len(set(ic["members"])) == 3
    ), ic
    assert (
        ic["mint_len"] == 222 and
        ic["account_len"] == 176 and
        ic["required_account_len"] == 165
    ), ic
    assert (
        ic["src_owner_before"] == ic["multisig_account"] and
        ic["src_owner_after"] == ic["holder_account"] and
        ic["dst_owner"] == ic["holder_account"] and
        ic["rate_authority_before"] ==
        ic["multisig_account"] and
        ic["rate_authority_rotated_to"] ==
        ic["new_key_account"] and
        ic["rate_authority_after"] is None and
        ic["rate_authority_decoded"] is None and
        ic["initial_rate"] == 500 and
        ic["current_rate_after"] == 750 and
        ic["current_rate_decoded"] == 750 and
        ic["freeze_authority_rotated_to"] ==
        ic["holder_account"] and
        ic["freeze_authority_after"] is None and
        ic["guard_src_after"] is False and
        ic["guard_src_decoded"] is False and
        ic["guard_dst_decoded"] is None and
        ic["dst_state_after"] == 1 and
        ic["delegate_after"] is None and
        ic["delegated_amount_after"] == 0
    ), ic
    assert (
        [st["step"] for st in ic["setup"]
         if not st["step"].startswith("deploy-helper-")] ==
        ['create-multisig', 'create-mint', 'create-src',
        'create-dst', 'create-spare', 'initialize-multisig',
        'initialize-interest-bearing', 'initialize-mint',
        'initialize-src', 'initialize-dst',
        'initialize-spare']
        and all(st["err"] is None for st in ic["setup"])
    ), ic
    assert (
        ic["guard_locked_error_code"] == 42 and
        ic["burn_locked_error_code"] == 43 and
        ic["close_locked_error_code"] == 44 and
        ic["approve_locked_error_code"] == 45 and
        ic["already_in_use_error_code"] == 6 and
        ic["owner_mismatch_error_code"] == 4 and
        ic["no_authority_error_code"] == 29 and
        ic["authority_not_supported_error_code"] == 15 and
        ic["mint_cannot_freeze_error_code"] == 16 and
        ic["frozen_error_code"] == 17 and
        ic["set_owner_locked_error_code"] == 47
    ), ic
    assert (
        ic["supply_after"] == 999889 and
        ic["src_amount_after"] == 951000 and
        ic["dst_amount_after"] == 48889 and
        ic["spare_closed"] is True and
        ic["holder_lamports_before"] == 0 and
        ic["holder_lamports_delta"] ==
        ic["spare_lamports_before_close"] and
        ic["spare_lamports_before_close"] and
        ic["src_tail_hex"] == "020b000100000000000000" and
        ic["dst_tail_hex"] == "02" + "00" * 10 and
        ic["mint_tail_hex"].startswith(
            "010a003400" + "00" * 32)
    ), ic
    assert (
        [c["label"] for c in ic["cases"]] ==
        ['get-account-data-size', 'reinitialize-interest-bearing',
        'mint-to-src', 'cpi-transfer-before-lock',
        'approve-direct-before-lock', 'enable-cpi-guard-src-one-member',
        'enable-cpi-guard-src-member-and-nonmember',
        'enable-cpi-guard-src-wrong-authority',
        'enable-cpi-guard-src-two-members',
        'cpi-transfer-owner-while-locked',
        'cpi-transfer-owner-plain-while-locked',
        'cpi-transfer-owner-while-locked-one-member',
        'direct-transfer-owner-while-locked', 'approve-cpi-while-locked',
        'approve-cpi-while-locked-one-member', 'burn-cpi-while-locked',
        'burn-cpi-while-locked-one-member',
        'enable-cpi-guard-spare-by-holder', 'close-spare-cpi-while-locked',
        'close-spare-direct-while-locked', 'approve-direct-while-locked',
        'burn-direct-while-locked', 'delegate-cpi-transfer-while-locked',
        'amount-to-ui-amount-while-locked',
        'ui-amount-to-amount-while-locked', 'update-rate-one-member',
        'update-rate-member-and-nonmember',
        'update-rate-unsigned-beside-one-member',
        'update-rate-wrong-authority',
        'update-rate-two-members-while-locked',
        'cpi-transfer-owner-after-rate-update', 'freeze-dst',
        'direct-transfer-into-frozen-dst',
        'update-rate-while-dst-frozen-and-locked',
        'disable-cpi-guard-src-while-dst-frozen',
        'enable-cpi-guard-src-while-dst-frozen', 'thaw-dst',
        'revoke-delegate', 'rotate-rate-authority-two-members',
        'update-rate-by-former-multisig', 'update-rate-by-new-authority',
        'cpi-transfer-owner-after-rate-rotation', 'rotate-freeze-authority',
        'freeze-dst-by-former-freeze-key', 'clear-freeze-authority',
        'freeze-dst-after-freeze-clear',
        'rotate-src-owner-while-locked-two-members',
        'disable-cpi-guard-two-members-before-owner-rotate',
        'rotate-src-owner-two-members', 'enable-cpi-guard-by-holder',
        'disable-cpi-guard-by-former-multisig',
        'disable-cpi-guard-by-holder',
        'cpi-transfer-by-holder-after-guard-disable', 'clear-rate-authority',
        'update-rate-after-clear', 'rotate-rate-authority-after-clear',
        'amount-to-ui-amount-after-clear']
    ), ic
    assert (
        [c["actual_ok"] for c in ic["cases"]] ==
        [True, False, True, True, True, False, False, False, True, False,
        False, False, True, False, False, False, False, True, False, True,
        True, True, True, True, True, False, False, False, False, True,
        False, True, False, True, True, True, True, True, True, False, True,
        False, True, False, True, False, False, True, True, True, False,
        True, True, True, False, False, True]
    ), ic
    assert (
        [c["error_kind"] for c in ic["cases"]] ==
        [None, 'Custom', None, None, None, 'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, 'Custom', 'Custom',
        'Custom', None, 'Custom', 'MissingRequiredSignature', 'Custom', 'Custom', None,
        'Custom', None, None, None, None, None, None,
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, 'Custom', None, 'Custom',
        None, None, None, None, None, None, 'Custom', None, 'Custom', None,
        'Custom', None, 'Custom', 'Custom', None, None, None, 'Custom',
        None, None, None, 'Custom', 'Custom', None]
    ), ic
    assert (
        [c["error_code"] for c in ic["cases"]] ==
        [None, 6, None, None, None, None, None, 4, None, 42, 42, 42, None,
        45, None, 43, 43, None, 44, None, None, None, None, None, None, None,
        None, None, 4, None, 42, None, 17, None, None, None, None, None,
        None, 4, None, 42, None, 4, None, 16, 47, None, None, None, 4, None,
        None, None, 29, 15, None]
    ), ic
    assert (
        [c["signers"] for c in ic["cases"]] ==
        [[], [], ['mint_key'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a'], ['member_a', 'mallory'],
        ['mallory'], ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a'], ['member_a', 'member_b'],
        ['member_a'], ['holder'], ['holder'], ['holder'],
        ['member_a', 'member_b'], ['member_a', 'member_b'], ['delegate'], [],
        [], ['member_a'], ['member_a', 'mallory'], ['member_a'],
        ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['freeze_key'], ['member_a', 'member_b'],
        ['member_b', 'member_c'], ['member_b', 'member_c'],
        ['member_a', 'member_c'], ['freeze_key'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_c'], ['new_key'],
        ['member_a', 'member_b'], ['freeze_key'], ['freeze_key'], ['holder'],
        ['holder'], ['member_a', 'member_b'], ['member_a', 'member_c'],
        ['member_a', 'member_b'], ['holder'], ['member_a', 'member_c'],
        ['holder'], ['holder'], ['new_key'], ['new_key'], ['new_key'], []]
    ), ic
    assert (
        [c["return_data_hex"] for c in ic["cases"]] ==
        ['a500000000000000', None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None, None,
        None, None, None, '31', '40420f0000000000', None, None, None, None,
        None, None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, '31']
    ), ic
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["interest_match"] and c["return_match"]
        for c in ic["cases"]
    ), ic
    assert all(
        c["unchanged"] for c in ic["cases"]
        if not c["actual_ok"]
    ), ic



def check_token_2022_multisig_memo_pausable_nontransferable(out):
    mpn = out[
        "token_2022_multisig_memo_pausable_nontransferable"]
    assert (
        mpn["preload"] == "agave genesis --bpf-program"
    ), mpn
    assert mpn["all_agree"] and mpn["pre_state_match"], mpn
    assert (
        mpn["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), mpn
    assert (
        mpn["multisig_len"] == 355 and
        len(set(mpn["members"])) == 3
    ), mpn
    assert (
        mpn["mint_len"] == 207 and
        mpn["alt_mint_len"] == 207 and
        mpn["account_len"] == 183 and
        mpn["required_account_len"] == 178
    ), mpn
    assert (
        mpn["src_owner"] == mpn["holder_account"] and
        mpn["dst_owner"] == mpn["multisig_account"] and
        mpn["pause_authority_before"] ==
        mpn["multisig_account"] and
        mpn["pause_authority_rotated_to"] ==
        mpn["new_key_account"] and
        mpn["pause_authority_after"] is None and
        mpn["pause_authority_decoded"] is None and
        mpn["alt_pause_authority_decoded"] ==
        mpn["multisig_account"] and
        mpn["alt_paused_decoded"] is False and
        mpn["alt_supply_after"] == 0 and
        mpn["paused_after"] is True and
        mpn["paused_decoded"] is True and
        mpn["non_transferable_decoded"] is True and
        mpn["alt_non_transferable_decoded"] is True and
        mpn["freeze_authority_rotated_to"] ==
        mpn["holder_account"] and
        mpn["freeze_authority_after"] ==
        mpn["holder_account"] and
        mpn["memo_dst_after"] is False and
        mpn["memo_dst_decoded"] is False and
        mpn["src_state_after"] == 1 and
        mpn["dst_state_after"] == 2 and
        mpn["delegate_after"] == "delegate" and
        mpn["delegated_amount_after"] == 50000
    ), mpn
    assert (
        [st["step"] for st in mpn["setup"]] ==
        ['create-multisig',
         'create-mint',
         'create-alt_mint',
         'create-src',
         'create-dst',
         'create-spare',
         'initialize-multisig',
         'initialize-non-transferable',
         'initialize-pausable',
         'initialize-mint',
         'initialize-alt-pausable',
         'initialize-alt-non-transferable',
         'initialize-alt-mint',
         'initialize-src',
         'initialize-dst',
         'initialize-spare']
        and all(st["err"] is None for st in mpn["setup"])
    ), mpn
    assert (
        mpn["memo_error_code"] == 36 and
        mpn["mint_paused_error_code"] == 67 and
        mpn["non_transferable_error_code"] == 37 and
        mpn["mint_required_error_code"] == 31 and
        mpn["already_in_use_error_code"] == 6 and
        mpn["owner_mismatch_error_code"] == 4 and
        mpn["immutable_owner_error_code"] == 34 and
        mpn["authority_not_supported_error_code"] == 15 and
        mpn["frozen_error_code"] == 17
    ), mpn
    assert (
        mpn["supply_after"] == 1004043 and
        mpn["src_amount_after"] == 1000000 and
        mpn["dst_amount_after"] == 4043 and
        mpn["spare_closed"] is True and
        mpn["holder_lamports_before"] == 0 and
        mpn["holder_lamports_delta"] ==
        mpn["spare_lamports_before_close"] and
        mpn["spare_lamports_before_close"] and
        mpn["src_tail_hex"] ==
        "020d000000070000001b0000000000000000" and
        mpn["dst_tail_hex"] ==
        "020d000000070000001b0000000800010000" and
        mpn["mint_tail_hex"] ==
        "01" + "09000000" + "1a002100" + "00" * 32 + "01" and
        len(mpn["alt_mint_tail_hex"]) == 84 and
        mpn["alt_mint_tail_hex"].startswith("011a002100") and
        mpn["alt_mint_tail_hex"].endswith("0009000000")
    ), mpn
    assert (
        [c["label"] for c in mpn["cases"]] ==
        ['get-account-data-size',
         'reinitialize-non-transferable',
         'reinitialize-pausable',
         'mint-to-src',
         'enable-memo-dst-one-member',
         'enable-memo-dst-member-and-nonmember',
         'enable-memo-dst-unsigned-multisig-beside-one-member',
         'enable-memo-dst-wrong-authority',
         'enable-memo-dst-two-members',
         'transfer-checked-no-memo',
         'transfer-checked-memo-separated',
         'transfer-checked-with-memo',
         'transfer-plain-no-memo',
         'mint-to-gated-dst-no-memo',
         'burn-gated-dst-no-memo',
         'approve-delegate',
         'delegate-transfer-no-memo',
         'delegate-transfer-with-memo',
         'rotate-dst-owner-two-members',
         'pause-one-member',
         'pause-duplicate-member',
         'pause-wrong-authority',
         'pause-two-members',
         'transfer-checked-no-memo-while-paused',
         'transfer-checked-with-memo-while-paused',
         'transfer-plain-no-memo-while-paused',
         'delegate-transfer-no-memo-while-paused',
         'mint-to-gated-dst-while-paused',
         'burn-gated-dst-while-paused',
         'disable-memo-dst-two-members-while-paused',
         'transfer-no-memo-while-paused-after-disable',
         'enable-memo-dst-two-members-while-paused',
         'freeze-dst-while-paused',
         'transfer-with-memo-into-frozen-while-paused',
         'mint-to-frozen-dst-while-paused',
         'burn-frozen-dst-while-paused',
         'thaw-dst-while-paused',
         'freeze-src-while-paused',
         'transfer-no-memo-from-frozen-src-while-paused',
         'thaw-src-while-paused',
         'close-spare-while-paused',
         'resume-one-member',
         'resume-two-members',
         'transfer-with-memo-after-resume',
         'rotate-freeze-authority',
         'freeze-dst-by-former-freeze-key',
         'freeze-dst-by-holder',
         'rotate-pause-authority-two-members',
         'pause-by-former-multisig',
         'pause-by-new-authority',
         'clear-pause-authority-while-paused',
         'resume-after-pause-clear',
         'disable-memo-dst-stranded-paused',
         'transfer-no-memo-stranded-paused-after-disable']
    ), mpn
    assert (
        [c["actual_ok"] for c in mpn["cases"]] ==
        [True,
         False,
         False,
         True,
         False,
         False,
         False,
         False,
         True,
         False,
         False,
         False,
         False,
         True,
         True,
         True,
         False,
         False,
         False,
         False,
         False,
         False,
         True,
         False,
         False,
         False,
         False,
         False,
         False,
         True,
         False,
         True,
         True,
         False,
         False,
         False,
         True,
         True,
         False,
         True,
         True,
         False,
         True,
         False,
         True,
         False,
         True,
         True,
         False,
         True,
         True,
         False,
         True,
         False]
    ), mpn
    assert (
        [c["error_kind"] for c in mpn["cases"]] ==
        [None,
         'Custom',
         'Custom',
         None,
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom',
         None,
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         None,
         None,
         None,
         'Custom',
         'Custom',
         'Custom',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom',
         None,
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         None,
         'Custom',
         None,
         None,
         'Custom',
         'Custom',
         'Custom',
         None,
         None,
         'Custom',
         None,
         None,
         'MissingRequiredSignature',
         None,
         'Custom',
         None,
         'Custom',
         None,
         None,
         'Custom',
         None,
         None,
         'Custom',
         None,
         'Custom']
    ), mpn
    assert (
        [c["error_code"] for c in mpn["cases"]] ==
        [None,
         6,
         6,
         None,
         None,
         None,
         None,
         4,
         None,
         37,
         37,
         37,
         37,
         None,
         None,
         None,
         37,
         37,
         34,
         None,
         None,
         4,
         None,
         37,
         37,
         37,
         37,
         67,
         1,
         None,
         37,
         None,
         None,
         37,
         17,
         17,
         None,
         None,
         17,
         None,
         None,
         None,
         None,
         37,
         None,
         4,
         None,
         None,
         4,
         None,
         None,
         15,
         None,
         37]
    ), mpn
    assert (
        [c["signers"] for c in mpn["cases"]] ==
        [[],
         [],
         [],
         ['mint_key'],
         ['member_a'],
         ['member_a', 'mallory'],
         ['member_a'],
         ['mallory'],
         ['member_a', 'member_b'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['mint_key'],
         ['member_a', 'member_b'],
         ['holder'],
         ['delegate'],
         ['delegate'],
         ['member_a', 'member_b'],
         ['member_a'],
         ['member_a'],
         ['member_a', 'member_b'],
         ['member_a', 'member_b'],
         ['holder'],
         ['holder'],
         ['holder'],
         ['delegate'],
         ['mint_key'],
         ['member_a', 'member_b'],
         ['member_b', 'member_c'],
         ['holder'],
         ['member_a', 'member_c'],
         ['freeze_key'],
         ['holder'],
         ['mint_key'],
         ['member_a', 'member_b'],
         ['freeze_key'],
         ['freeze_key'],
         ['holder'],
         ['freeze_key'],
         ['holder'],
         ['member_b'],
         ['member_b', 'member_c'],
         ['holder'],
         ['freeze_key'],
         ['freeze_key'],
         ['holder'],
         ['member_a', 'member_b'],
         ['member_a', 'member_c'],
         ['new_key'],
         ['new_key'],
         ['new_key'],
         ['member_b', 'member_c'],
         ['holder']]
    ), mpn
    assert (
        [c["return_data_hex"] for c in mpn["cases"]] ==
        ['b200000000000000',
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None,
         None]
    ), mpn
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"]
        for c in mpn["cases"]
    ), mpn
    assert all(
        c["unchanged"] for c in mpn["cases"]
        if not c["actual_ok"]
    ), mpn



def check_token_2022_multisig_nontransferable_pausable_cpi_guard(out):
    ntpg = out[
        "token_2022_multisig_nontransferable_pausable"
        "_cpi_guard"]
    assert (
        ntpg["preload"] == "agave genesis --bpf-program"
    ), ntpg
    assert ntpg["all_agree"] and ntpg["pre_state_match"], ntpg
    assert (
        ntpg["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), ntpg
    assert (
        ntpg["helper_fixture"] ==
        "proof/cpi-helper-program/deploy/"
        "meridian_cpi_helper.so" and
        ntpg["helper_elf_bytes"] == 26016 and
        ntpg["helper_elf_sha256"] ==
        "ec599eb1ff22a665e97356d339e8643ed2a5c6c377c041f8f"
        "87b52288c9090be" and
        ntpg["helper_pin_sha256"] == ntpg["helper_elf_sha256"] and
        ntpg["helper_fixture_matches_pin"] is True and
        ntpg["helper_sbpf_version"] == 3 and
        ntpg["helper_program_id"] not in ntpg["members"]
    ), ntpg
    assert (
        ntpg["multisig_len"] == 355 and
        len(set(ntpg["members"])) == 3
    ), ntpg
    assert (
        ntpg["mint_len"] == 207 and
        ntpg["alt_mint_len"] == 207 and
        ntpg["account_len"] == 183 and
        ntpg["required_account_len"] == 178
    ), ntpg
    assert (
        ntpg["src_owner_before"] == ntpg["multisig_account"] and
        ntpg["src_owner_after"] == ntpg["multisig_account"] and
        ntpg["dst_owner"] == ntpg["holder_account"] and
        ntpg["pause_authority_before"] ==
        ntpg["multisig_account"] and
        ntpg["pause_authority_rotated_to"] ==
        ntpg["new_key_account"] and
        ntpg["pause_authority_after"] is None and
        ntpg["pause_authority_decoded"] is None and
        ntpg["alt_pause_authority_decoded"] ==
        ntpg["multisig_account"] and
        ntpg["alt_paused_decoded"] is False and
        ntpg["alt_supply_after"] == 0 and
        ntpg["paused_after"] is True and
        ntpg["paused_decoded"] is True and
        ntpg["non_transferable_decoded"] is True and
        ntpg["alt_non_transferable_decoded"] is True and
        ntpg["guard_src_after"] is False and
        ntpg["guard_src_decoded"] is False and
        ntpg["guard_dst_decoded"] is None and
        ntpg["guard_spare_after"] is True and
        ntpg["delegate_after"] == "delegate" and
        ntpg["delegated_amount_after"] == 50000
    ), ntpg
    assert (
        [st["step"] for st in ntpg["setup"]
         if not st["step"].startswith("deploy-helper-")] ==
        ['create-multisig',
 'create-mint',
 'create-alt_mint',
 'create-src',
 'create-dst',
 'create-spare',
 'initialize-multisig',
 'initialize-non-transferable',
 'initialize-pausable',
 'initialize-mint',
 'initialize-alt-pausable',
 'initialize-alt-non-transferable',
 'initialize-alt-mint',
 'initialize-src',
 'initialize-dst',
 'initialize-spare',
 'mint-src-amount',
 'mint-dst-amount']
        and all(st["err"] is None for st in ntpg["setup"])
    ), ntpg
    assert (
        ntpg["non_transferable_error_code"] == 37 and
        ntpg["mint_paused_error_code"] == 67 and
        ntpg["cpi_guard_locked_error_code"] == 42 and
        ntpg["burn_locked_error_code"] == 43 and
        ntpg["close_locked_error_code"] == 44 and
        ntpg["approve_locked_error_code"] == 45 and
        ntpg["clear_owner_locked_error_code"] == 47 and
        ntpg["mint_required_error_code"] == 31 and
        ntpg["owner_mismatch_error_code"] == 4 and
        ntpg["immutable_owner_error_code"] == 34 and
        ntpg["authority_not_supported_error_code"] == 15
    ), ntpg
    assert (
        ntpg["supply_after"] == 1000007 and
        ntpg["src_amount_after"] == 1000000 and
        ntpg["dst_amount_after"] == 7 and
        ntpg["dst_state_after"] == 1 and
        ntpg["spare_closed"] is True and
        ntpg["holder_lamports_before"] == 0 and
        ntpg["holder_lamports_delta"] ==
        ntpg["spare_lamports_before_close"] and
        ntpg["spare_lamports_before_close"] and
        ntpg["src_tail_hex"] ==
        "020d000000070000001b0000000b00010000" and
        ntpg["dst_tail_hex"] ==
        "020d000000070000001b0000000000000000" and
        ntpg["mint_tail_hex"] ==
        "01" + "09000000" + "1a002100" + "00" * 32 + "01" and
        len(ntpg["alt_mint_tail_hex"]) == 84 and
        ntpg["alt_mint_tail_hex"].startswith("011a002100") and
        ntpg["alt_mint_tail_hex"].endswith("0009000000")
    ), ntpg
    assert (
        [c["label"] for c in ntpg["cases"]] ==
        ['get-account-data-size',
 'cpi-transfer-before-lock-or-pause',
 'transfer-plain-before-lock-or-pause',
 'approve-delegate-direct-before-lock-or-pause',
 'enable-cpi-guard-src-one-member',
 'enable-cpi-guard-src-duplicate-member',
 'enable-cpi-guard-src-member-and-nonmember',
 'enable-cpi-guard-src-unsigned-beside-one-member',
 'enable-cpi-guard-src-wrong-authority',
 'enable-cpi-guard-src-two-members',
 'pause-one-member-while-locked',
 'pause-two-members-while-locked',
 'cpi-transfer-owner-while-paused-and-locked',
 'cpi-transfer-owner-while-paused-and-locked-one-member',
 'direct-transfer-owner-while-paused-and-locked',
 'cpi-transfer-delegate-while-paused-and-locked',
 'transfer-plain-while-paused-and-locked',
 'mint-to-while-paused-and-locked',
 'burn-direct-while-paused-and-locked',
 'burn-cpi-owner-while-paused-and-locked',
 'burn-cpi-delegate-while-paused-and-locked',
 'approve-cpi-while-paused-and-locked',
 'approve-direct-while-paused-and-locked',
 'revoke-cpi-while-paused-and-locked',
 'freeze-dst-while-paused-and-locked',
 'thaw-dst-while-paused-and-locked',
 'enable-cpi-guard-spare-while-paused',
 'close-spare-cpi-while-paused-and-locked',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-locked',
 'cpi-transfer-owner-while-unpaused-and-locked',
 'direct-transfer-owner-while-unpaused-and-locked',
 'approve-direct-while-unpaused-and-locked',
 'direct-transfer-delegate-while-unpaused-and-locked',
 'cpi-transfer-delegate-while-unpaused-and-locked',
 'pause-again-two-members-while-locked',
 'disable-cpi-guard-src-one-member-while-paused',
 'disable-cpi-guard-src-two-members-while-paused',
 'cpi-transfer-owner-while-paused-and-unlocked',
 'enable-cpi-guard-src-again-while-paused',
 'rotate-pause-authority-one-member-while-paused-and-locked',
 'rotate-pause-authority-two-members-while-paused-and-locked',
 'resume-by-former-multisig-while-paused-and-locked',
 'clear-src-owner-while-paused-and-locked',
 'disable-cpi-guard-src-by-multisig-while-paused',
 'rotate-src-owner-while-paused-and-unlocked',
 'enable-cpi-guard-src-by-multisig-while-paused',
 'enable-cpi-guard-src-by-holder-while-paused',
 'clear-pause-authority-while-paused-and-locked',
 'resume-after-clear-while-locked',
 'cpi-transfer-owner-while-stranded-paused-and-locked',
 'direct-transfer-owner-while-stranded-paused-and-locked',
 'disable-cpi-guard-src-by-multisig-after-clear',
 'direct-transfer-owner-after-clear-while-unlocked-and-paused']
    ), ntpg
    assert (
        [c["actual_ok"] for c in ntpg["cases"]] ==
        [True,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 False,
 False,
 True,
 False,
 False,
 True,
 False,
 True,
 False,
 True,
 False,
 True,
 False,
 False,
 True,
 False,
 True,
 False,
 True,
 False,
 False,
 False,
 True,
 False]
    ), ntpg
    assert (
        [c["error_kind"] for c in ntpg["cases"]] ==
        [None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom']
    ), ntpg
    assert (
        [c["error_code"] for c in ntpg["cases"]] ==
        [None,
 37,
 37,
 None,
 None,
 None,
 None,
 None,
 4,
 None,
 None,
 None,
 37,
 37,
 37,
 37,
 37,
 67,
 67,
 67,
 67,
 45,
 None,
 None,
 None,
 None,
 None,
 44,
 None,
 None,
 37,
 37,
 None,
 37,
 37,
 None,
 None,
 None,
 37,
 None,
 None,
 None,
 4,
 34,
 None,
 34,
 None,
 4,
 None,
 15,
 37,
 37,
 None,
 37]
    ), ntpg
    assert (
        [c["signers"] for c in ntpg["cases"]] ==
        [[],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['member_a'],
 ['member_a', 'mallory'],
 ['member_a'],
 ['mallory'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['delegate'],
 ['member_a', 'member_b'],
 ['mint_key'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['delegate'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['freeze_key'],
 ['freeze_key'],
 ['holder'],
 ['holder'],
 ['holder'],
 ['member_b', 'member_c'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['delegate'],
 ['delegate'],
 ['member_a', 'member_c'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_b', 'member_c'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['member_a', 'member_c'],
 ['member_a', 'member_b'],
 ['member_a', 'member_c'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['holder'],
 ['new_key'],
 ['new_key'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b']]
    ), ntpg
    assert (
        [c["via_cpi"] for c in ntpg["cases"]] ==
        [False,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 True,
 False,
 True,
 False,
 False,
 False,
 True,
 True,
 True,
 False,
 True,
 False,
 False,
 False,
 True,
 False,
 False,
 True,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False]
    ), ntpg
    assert (
        [c["cpi_max_depth"] for c in ntpg["cases"]] ==
        [1,
 2,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 2,
 2,
 1,
 2,
 1,
 1,
 1,
 2,
 2,
 2,
 1,
 2,
 1,
 1,
 1,
 2,
 1,
 1,
 2,
 1,
 1,
 1,
 2,
 1,
 1,
 1,
 2,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 2,
 1,
 1,
 1]
    ), ntpg
    assert (
        [c["return_data_hex"] for c in ntpg["cases"]] ==
        ['b200000000000000',
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None]
    ), ntpg

def check_token_2022_multisig_memo_transfer_cpi_guard(out):
    cp = out[
        "token_2022_multisig_memo_transfer_cpi_guard"]
    assert (
        cp["preload"] == "agave genesis --bpf-program"
    ), cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert (
        cp["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb" and
        cp["memo_program_id"] ==
        "MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr"
    ), cp
    assert (
        cp["helper_fixture"] ==
        "proof/cpi-helper-program/deploy/"
        "meridian_cpi_helper.so" and
        cp["helper_elf_bytes"] == 26016 and
        cp["helper_elf_sha256"] ==
        "ec599eb1ff22a665e97356d339e8643ed2a5c6c377c041f8f"
        "87b52288c9090be" and
        cp["helper_pin_sha256"] == cp["helper_elf_sha256"] and
        cp["helper_fixture_matches_pin"] is True and
        cp["helper_sbpf_version"] == 3 and
        cp["helper_program_id"] not in cp["members"]
    ), cp
    assert (
        cp["multisig_len"] == 355 and
        len(set(cp["members"])) == 3
    ), cp
    assert (
        cp["mint_len"] == 82 and
        cp["account_len"] == 176 and
        cp["required_account_len"] == 165
    ), cp
    assert (
        cp["src_owner_before"] == cp["multisig_account"] and
        cp["src_owner_after"] == cp["holder_account"] and
        cp["dst_owner_before"] == cp["multisig_account"] and
        cp["dst_owner_after"] == cp["new_key_account"] and
        cp["memo_dst_after"] is False and
        cp["memo_dst_decoded"] is False and
        cp["memo_dst_type_decoded"] == 8 and
        cp["guard_src_after"] is True and
        cp["guard_src_decoded"] is True and
        cp["guard_src_type_decoded"] == 11 and
        cp["guard_spare_after"] is True and
        cp["delegated_amount_after"] == 0
    ), cp
    assert (
        [st["step"] for st in cp["setup"]
         if not st["step"].startswith("deploy-helper-")] ==
        ['create-multisig', 'create-mint', 'create-src',
        'create-dst', 'create-spare',
        'initialize-multisig', 'initialize-mint',
        'initialize-src', 'initialize-dst',
        'initialize-spare']
        and all(st["err"] is None for st in cp["setup"])
    ), cp
    assert (
        cp["memo_error_code"] == 36 and
        cp["cpi_guard_locked_error_code"] == 42 and
        cp["burn_locked_error_code"] == 43 and
        cp["close_locked_error_code"] == 44 and
        cp["approve_locked_error_code"] == 45 and
        cp["owner_mismatch_error_code"] == 4 and
        cp["clear_owner_error_code"] == 12
    ), cp
    assert (
        cp["supply_after"] == 1000389 and
        cp["src_amount_after"] == 910997 and
        cp["dst_amount_after"] == 89392 and
        cp["spare_closed"] is True and
        cp["holder_lamports_before"] == 0 and
        cp["holder_lamports_delta"] ==
        cp["spare_lamports_before_close"] and
        cp["spare_lamports_before_close"] and
        cp["src_tail_hex"] == "020b000100010000000000" and
        cp["dst_tail_hex"] == "0208000100000000000000"
    ), cp
    assert (
        [c["label"] for c in cp["cases"]] ==
        ['get-account-data-size', 'mint-to-src',
        'cpi-transfer-before-gates', 'approve-direct-before-gates',
        'enable-memo-one-member', 'enable-memo-duplicate-member',
        'enable-memo-member-and-nonmember',
        'enable-memo-unsigned-beside-one-member',
        'enable-memo-wrong-authority', 'enable-memo-two-members',
        'direct-transfer-no-memo', 'direct-transfer-no-memo-one-member',
        'direct-transfer-with-memo', 'cpi-transfer-owner-no-memo',
        'cpi-transfer-owner-top-level-memo',
        'cpi-transfer-delegate-top-level-memo',
        'direct-transfer-delegate-with-memo',
        'mint-to-gated-dst-no-memo', 'enable-cpi-guard-src-one-member',
        'enable-cpi-guard-src-member-and-nonmember',
        'enable-cpi-guard-src-wrong-authority',
        'enable-cpi-guard-src-two-members',
        'cpi-transfer-owner-while-gated-and-locked',
        'cpi-transfer-owner-top-level-memo-while-gated-and-locked',
        'cpi-transfer-owner-plain-while-gated-and-locked',
        'cpi-transfer-owner-while-gated-and-locked-one-member',
        'direct-transfer-owner-no-memo-while-gated-and-locked',
        'direct-transfer-owner-with-memo-while-gated-and-locked',
        'cpi-transfer-delegate-no-memo-while-gated-and-locked',
        'cpi-transfer-delegate-top-level-memo-while-gated-and-locked',
        'approve-cpi-while-gated-and-locked',
        'burn-cpi-while-gated-and-locked',
        'enable-cpi-guard-spare-by-holder',
        'close-spare-cpi-while-gated-and-locked',
        'close-spare-direct-while-gated-and-locked',
        'approve-direct-while-gated-and-locked',
        'burn-direct-while-gated-and-locked', 'disable-memo-one-member',
        'disable-memo-two-members-while-locked',
        'cpi-transfer-owner-after-memo-disable',
        'direct-transfer-owner-no-memo-after-memo-disable',
        'enable-memo-again-two-members-while-locked',
        'disable-cpi-guard-src-one-member',
        'disable-cpi-guard-src-two-members-while-gated',
        'cpi-transfer-owner-top-level-memo-after-guard-disable',
        'rotate-src-owner-two-members-while-gated',
        'enable-cpi-guard-src-by-former-multisig',
        'enable-cpi-guard-src-by-holder',
        'cpi-transfer-by-holder-while-gated-and-relocked',
        'rotate-dst-owner-two-members-while-locked',
        'disable-memo-by-former-multisig',
        'clear-dst-owner-by-new-authority',
        'disable-memo-by-new-authority-while-locked',
        'direct-transfer-by-holder-no-memo-after-memo-disable']
    ), cp
    assert (
        [c["actual_ok"] for c in cp["cases"]] ==
        [True, True, True, True, False, False, False, False, False,
        True, False, False, True, False, False, False, True, True,
        False, False, False, True, False, False, False, False, False,
        True, False, False, False, False, True, False, True, True, True,
        False, True, False, True, True, False, True, False, True, False,
        True, False, True, False, False, True, True]
    ), cp
    assert (
        [c["error_kind"] for c in cp["cases"]] ==
        [None, None, None, None, 'MissingRequiredSignature',
        'MissingRequiredSignature', 'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, 'Custom',
        'MissingRequiredSignature', None, 'Custom', 'Custom', 'Custom',
        None, None, 'MissingRequiredSignature',
        'MissingRequiredSignature', 'Custom', None, 'Custom', 'Custom',
        'Custom', 'Custom', 'Custom', None, 'Custom', 'Custom',
        'Custom', 'Custom', None, 'Custom', None, None, None,
        'MissingRequiredSignature', None, 'Custom', None, None,
        'MissingRequiredSignature', None, 'Custom', None, 'Custom',
        None, 'Custom', None, 'Custom', 'Custom', None, None]
    ), cp
    assert (
        [c["error_code"] for c in cp["cases"]] ==
        [None, None, None, None, None, None, None, None, 4, None, 36,
        None, None, 36, 36, 36, None, None, None, None, 4, None, 42, 42,
        42, 42, 36, None, 36, 36, 45, 43, None, 44, None, None, None,
        None, None, 42, None, None, None, None, 36, None, 4, None, 42,
        None, 4, 12, None, None]
    ), cp
    assert (
        [c["signers"] for c in cp["cases"]] ==
        [[], ['mint_key'], ['member_a', 'member_b'], ['member_a',
        'member_b'], ['member_a'], ['member_a'], ['member_a',
        'mallory'], ['member_a'], ['mallory'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a'], ['member_a',
        'member_b'], ['member_a', 'member_b'], ['member_a', 'member_b'],
        ['delegate'], ['delegate'], ['mint_key'], ['member_a'],
        ['member_a', 'mallory'], ['mallory'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['member_a', 'member_b'], ['member_a',
        'member_b'], ['member_a'], ['member_a', 'member_b'],
        ['member_a', 'member_b'], ['delegate'], ['delegate'],
        ['member_a', 'member_b'], ['member_a', 'member_b'], ['holder'],
        ['holder'], ['holder'], ['member_a', 'member_b'], ['member_a',
        'member_b'], ['member_c'], ['member_a', 'member_c'],
        ['member_a', 'member_b'], ['member_a', 'member_b'], ['member_b',
        'member_c'], ['member_b'], ['member_a', 'member_c'],
        ['member_a', 'member_b'], ['member_a', 'member_b'], ['member_a',
        'member_b'], ['holder'], ['holder'], ['member_a', 'member_c'],
        ['member_a', 'member_b'], ['new_key'], ['new_key'], ['holder']]
    ), cp
    assert (
        [c["via_cpi"] for c in cp["cases"]] ==
        [False, False, True, False, False, False, False, False, False,
        False, False, False, False, True, True, True, False, False,
        False, False, False, False, True, True, True, True, False,
        False, True, True, True, True, False, True, False, False, False,
        False, False, True, False, False, False, False, True, False,
        False, False, True, False, False, False, False, False]
    ), cp
    assert (
        [c["cpi_max_depth"] for c in cp["cases"]] ==
        [1, 1, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 1, 1, 1, 1, 1,
        1, 2, 2, 2, 2, 1, 1, 2, 2, 2, 2, 1, 2, 1, 1, 1, 1, 1, 2, 1, 1,
        1, 1, 2, 1, 1, 1, 2, 1, 1, 1, 1, 1]
    ), cp
    assert (
        [c["instruction_count"] for c in cp["cases"]] ==
        [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 1, 2, 2, 2, 1, 1, 1, 1,
        1, 1, 2, 1, 1, 1, 2, 1, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1,
        1, 1, 2, 1, 1, 1, 1, 1, 1, 1, 1, 1]
    ), cp
    assert (
        [c["return_data_hex"] for c in cp["cases"]] ==
        ['a500000000000000', None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None, None, None, None, None,
        None, None, None, None, None, None]
    ), cp
    assert all(
        c["state_match"] and c["lamports_match"] and
        c["return_match"]
        for c in cp["cases"]
    ), cp
    assert all(
        c["unchanged"] for c in cp["cases"]
        if not c["actual_ok"]
    ), cp



def check_token_2022_multisig_memo_pausable_cpi_guard(out):
    cp = out["token_2022_multisig_memo_pausable_cpi_guard"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 203, cp
    assert cp["account_len"] == 175, cp
    assert cp["required_account_len"] == 170, cp
    assert cp["paused_after"] is True, cp
    assert cp["memo_dst_after"] is False, cp
    assert cp["guard_src_after"] is False, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["mint_required_error_code"] == 31, cp
    assert cp["supply_after"] == 1000007, cp
    assert cp["src_amount_after"] == 918885, cp
    assert cp["dst_amount_after"] == 81122, cp
    assert cp["spare_closed"] is True, cp
    assert cp["src_tail_hex"] == "021b0000000b00010000", cp
    assert cp["dst_tail_hex"] == "021b0000000800010000", cp
    assert [c["label"] for c in cp["cases"]] == ['get-account-data-size',
 'cpi-transfer-before-gates',
 'transfer-plain-before-gates',
 'approve-direct-before-gates',
 'enable-memo-one-member',
 'enable-memo-duplicate-member',
 'enable-memo-member-and-nonmember',
 'enable-memo-unsigned-beside-one-member',
 'enable-memo-wrong-authority',
 'enable-memo-two-members',
 'direct-transfer-no-memo',
 'direct-transfer-with-memo',
 'cpi-transfer-owner-no-memo',
 'cpi-transfer-owner-top-level-memo',
 'delegate-transfer-with-memo',
 'enable-cpi-guard-src-one-member',
 'enable-cpi-guard-src-wrong-authority',
 'enable-cpi-guard-src-two-members',
 'cpi-transfer-owner-gated-and-locked',
 'cpi-transfer-owner-top-memo-gated-and-locked',
 'direct-transfer-no-memo-gated-and-locked',
 'direct-transfer-with-memo-gated-and-locked',
 'cpi-transfer-delegate-no-memo-gated-and-locked',
 'pause-one-member-while-gated-and-locked',
 'pause-two-members-while-gated-and-locked',
 'cpi-transfer-owner-paused-gated-and-locked',
 'cpi-transfer-owner-paused-one-member',
 'direct-transfer-with-memo-while-paused',
 'direct-transfer-no-memo-while-paused',
 'transfer-plain-while-paused-gated-and-locked',
 'cpi-transfer-delegate-while-paused',
 'mint-to-while-paused-gated-and-locked',
 'burn-direct-while-paused-gated-and-locked',
 'burn-cpi-owner-while-paused-and-locked',
 'approve-cpi-while-paused-and-locked',
 'approve-direct-while-paused-and-locked',
 'revoke-cpi-while-paused-and-locked',
 'enable-cpi-guard-spare-while-paused',
 'close-spare-cpi-while-paused-and-locked',
 'close-spare-direct-while-paused-and-locked',
 'disable-memo-while-paused-and-locked',
 'direct-transfer-no-memo-paused-after-disable',
 'enable-memo-again-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'cpi-transfer-owner-unpaused-gated-and-locked',
 'direct-transfer-with-memo-unpaused-and-locked',
 'pause-again-two-members-while-gated-and-locked',
 'disable-cpi-guard-src-one-member-while-paused',
 'disable-cpi-guard-src-two-members-while-paused',
 'cpi-transfer-owner-paused-unlocked-and-gated',
 'rotate-pause-authority-two-members-while-paused',
 'clear-pause-authority-while-paused',
 'direct-transfer-with-memo-stranded-paused',
 'disable-memo-two-members-stranded-paused'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [True,
 True,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 False,
 False,
 True,
 False,
 False,
 True,
 False,
 False,
 False,
 True,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 True,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 False,
 True,
 False,
 True,
 True,
 False,
 True], cp
    assert [c["error_kind"] for c in cp["cases"]] == [None,
 None,
 'Custom',
 None,
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'Custom',
 None,
 'Custom',
 None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 'MissingRequiredSignature',
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 'MissingRequiredSignature',
 None,
 'Custom',
 None,
 None,
 'Custom',
 None], cp
    assert [c["error_code"] for c in cp["cases"]] == [None,
 None,
 31,
 None,
 None,
 None,
 None,
 None,
 4,
 None,
 36,
 None,
 36,
 36,
 None,
 None,
 4,
 None,
 42,
 42,
 36,
 None,
 1,
 None,
 None,
 67,
 67,
 67,
 67,
 31,
 67,
 67,
 67,
 67,
 45,
 None,
 None,
 None,
 44,
 None,
 None,
 67,
 None,
 None,
 42,
 None,
 None,
 None,
 None,
 67,
 None,
 None,
 67,
 None], cp
    assert [c["signers"] for c in cp["cases"]] == [[],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['member_a'],
 ['member_a', 'mallory'],
 ['member_a'],
 ['mallory'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['delegate'],
 ['member_a'],
 ['mallory'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['delegate'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['delegate'],
 ['mint_key'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['holder'],
 ['holder'],
 ['holder'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_b', 'member_c'],
 ['member_b', 'member_c'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_c'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['new_key'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b']], cp
    assert [c["via_cpi"] for c in cp["cases"]] == [False,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 True,
 False,
 False,
 False,
 False,
 True,
 True,
 False,
 False,
 True,
 False,
 False,
 True,
 True,
 False,
 False,
 False,
 True,
 False,
 False,
 True,
 True,
 False,
 True,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False], cp
    assert [c["cpi_max_depth"] for c in cp["cases"]] == [1,
 2,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 2,
 2,
 1,
 1,
 1,
 1,
 2,
 2,
 1,
 1,
 2,
 1,
 1,
 2,
 2,
 1,
 1,
 1,
 2,
 1,
 1,
 2,
 2,
 1,
 2,
 1,
 2,
 1,
 1,
 1,
 1,
 1,
 2,
 1,
 1,
 1,
 1,
 2,
 1,
 1,
 1,
 1], cp


def check_token_2022_multisig_memo_nontransferable_cpi_guard(out):
    cp = out["token_2022_multisig_memo_nontransferable_cpi_guard"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 170, cp
    assert cp["account_len"] == 179, cp
    assert cp["required_account_len"] == 174, cp
    assert cp["memo_dst_after"] is False, cp
    assert cp["guard_src_after"] is False, cp
    assert cp["non_transferable_error_code"] == 37, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["insufficient_funds_error_code"] == 1, cp
    assert cp["supply_after"] == 988780, cp
    assert cp["src_amount_after"] == 977996, cp
    assert cp["dst_amount_after"] == 10784, cp
    assert cp["dst_state_after"] == 2, cp
    assert cp["spare_closed"] is True, cp
    assert cp["src_tail_hex"] == "020d000000070000000b00010000", cp
    assert cp["dst_tail_hex"] == "020d000000070000000800010000", cp
    assert [c["label"] for c in cp["cases"]] == [ 'get-account-data-size',
 'reinitialize-non-transferable',
 'direct-transfer-before-gates',
 'transfer-plain-before-gates',
 'cpi-transfer-owner-before-gates',
 'approve-direct-before-gates',
 'enable-memo-one-member',
 'enable-memo-member-and-nonmember',
 'enable-memo-unsigned-beside-one-member',
 'enable-memo-wrong-authority',
 'enable-memo-two-members',
 'direct-transfer-no-memo-gated',
 'direct-transfer-with-memo-gated',
 'cpi-transfer-owner-top-level-memo-gated',
 'enable-cpi-guard-src-one-member',
 'enable-cpi-guard-src-wrong-authority',
 'enable-cpi-guard-src-two-members',
 'cpi-transfer-owner-gated-and-locked',
 'cpi-transfer-owner-gated-and-locked-one-member',
 'transfer-plain-gated-and-locked',
 'cpi-transfer-delegate-gated-and-locked',
 'approve-cpi-while-locked',
 'approve-direct-while-locked',
 'burn-cpi-delegate-while-locked',
 'revoke-cpi-while-locked',
 'burn-direct-owner-while-locked',
 'burn-cpi-owner-while-locked',
 'burn-cpi-owner-insufficient-while-locked',
 'mint-to-gated-dst-while-locked',
 'freeze-dst-while-gated-and-locked',
 'transfer-with-memo-into-frozen-dst',
 'transfer-no-memo-into-frozen-dst',
 'thaw-dst-while-gated-and-locked',
 'freeze-src-while-gated-and-locked',
 'cpi-transfer-from-frozen-src-gated-and-locked',
 'thaw-src-while-gated-and-locked',
 'enable-cpi-guard-spare-while-locked',
 'close-spare-cpi-while-locked',
 'close-spare-direct-while-locked',
 'clear-src-owner-while-locked',
 'disable-cpi-guard-src-one-member',
 'disable-cpi-guard-src-two-members',
 'cpi-transfer-owner-unlocked-and-gated',
 'burn-cpi-owner-while-unlocked',
 'rotate-mint-authority',
 'mint-to-gated-dst-by-new-mint-authority',
 'clear-mint-authority',
 'mint-to-after-mint-clear',
 'rotate-freeze-authority-to-holder',
 'freeze-dst-by-holder',
 'clear-freeze-authority-while-frozen',
 'thaw-dst-after-freeze-clear',
 'transfer-with-memo-into-stranded-frozen-dst',
 'disable-memo-two-members-stranded-frozen'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [ True,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 True,
 True,
 True,
 True,
 False,
 False,
 True,
 True,
 False,
 False,
 True,
 True,
 False,
 True,
 True,
 False,
 True,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 True,
 False,
 False,
 True], cp
    assert [c["error_kind"] for c in cp["cases"]] == [ None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 'MissingRequiredSignature',
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 None,
 None,
 None,
 'Custom',
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 'Custom',
 'MissingRequiredSignature',
 None,
 'Custom',
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 None,
 'Custom',
 'Custom',
 None], cp
    assert [c["error_code"] for c in cp["cases"]] == [ None,
 6,
 37,
 37,
 37,
 None,
 None,
 None,
 None,
 4,
 None,
 37,
 37,
 37,
 None,
 4,
 None,
 37,
 37,
 37,
 37,
 45,
 None,
 None,
 None,
 None,
 43,
 1,
 None,
 None,
 37,
 37,
 None,
 None,
 17,
 None,
 None,
 44,
 None,
 34,
 None,
 None,
 37,
 None,
 None,
 None,
 None,
 5,
 None,
 None,
 None,
 16,
 37,
 None], cp
    assert [c["signers"] for c in cp["cases"]] == [ [],
 [],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['member_a', 'mallory'],
 ['member_a'],
 ['mallory'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['mallory'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['delegate'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['delegate'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['mint_key'],
 ['freeze_key'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['freeze_key'],
 ['freeze_key'],
 ['member_a', 'member_b'],
 ['freeze_key'],
 ['holder'],
 ['holder'],
 ['holder'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['mint_key'],
 ['new_key'],
 ['new_key'],
 ['new_key'],
 ['freeze_key'],
 ['holder'],
 ['holder'],
 ['holder'],
 ['member_b', 'member_c'],
 ['member_b', 'member_c']], cp
    assert [c["via_cpi"] for c in cp["cases"]] == [ False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 True,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 True,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False], cp
    assert [c["cpi_max_depth"] for c in cp["cases"]] == [ 1,
 1,
 1,
 1,
 2,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 2,
 1,
 1,
 1,
 2,
 2,
 1,
 2,
 2,
 1,
 2,
 2,
 1,
 2,
 2,
 1,
 1,
 1,
 1,
 1,
 1,
 2,
 1,
 1,
 2,
 1,
 1,
 1,
 1,
 2,
 2,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1], cp


def check_token_2022_multisig_memo_nontransferable_pausable_cpi_guard(out):
    cp = out["token_2022_multisig_memo_nontransferable_pausable_cpi_guard"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 207, cp
    assert cp["account_len"] == 183, cp
    assert cp["required_account_len"] == 178, cp
    assert cp["memo_dst_after"] is False, cp
    assert cp["paused_after"] is True, cp
    assert cp["paused_decoded"] is True, cp
    assert cp["pause_authority_after"] is None, cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["guard_src_after"] is False, cp
    assert cp["non_transferable_error_code"] == 37, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["insufficient_funds_error_code"] == 1, cp
    assert cp["supply_after"] == 988004, cp
    assert cp["src_amount_after"] == 984997, cp
    assert cp["dst_amount_after"] == 3007, cp
    assert cp["dst_state_after"] == 1, cp
    assert cp["spare_closed"] is True, cp
    assert cp["src_tail_hex"] == "020d000000070000001b0000000b00010000", cp
    assert cp["dst_tail_hex"] == "020d000000070000001b0000000800010000", cp
    assert [c["label"] for c in cp["cases"]] == ['get-account-data-size',
 'reinitialize-non-transferable',
 'reinitialize-pausable',
 'direct-transfer-before-gates',
 'transfer-plain-before-gates',
 'cpi-transfer-owner-before-gates',
 'approve-direct-before-gates',
 'enable-memo-one-member',
 'enable-memo-member-and-nonmember',
 'enable-memo-unsigned-beside-one-member',
 'enable-memo-wrong-authority',
 'enable-memo-two-members',
 'direct-transfer-no-memo-gated',
 'direct-transfer-with-memo-gated',
 'cpi-transfer-owner-top-level-memo-gated',
 'enable-cpi-guard-src-one-member',
 'enable-cpi-guard-src-wrong-authority',
 'enable-cpi-guard-src-two-members',
 'cpi-transfer-owner-gated-and-locked',
 'cpi-transfer-owner-gated-and-locked-one-member',
 'transfer-plain-gated-and-locked',
 'cpi-transfer-delegate-gated-and-locked',
 'approve-cpi-while-locked',
 'burn-cpi-delegate-while-locked',
 'revoke-cpi-while-locked',
 'burn-direct-owner-while-locked',
 'burn-cpi-owner-while-locked',
 'burn-cpi-owner-insufficient-while-locked',
 'mint-to-gated-dst-while-locked',
 'pause-one-member-while-gated-and-locked',
 'pause-wrong-authority-while-gated-and-locked',
 'pause-two-members-while-gated-and-locked',
 'direct-transfer-no-memo-paused-gated-and-locked',
 'transfer-plain-paused-gated-and-locked',
 'cpi-transfer-owner-paused-gated-and-locked',
 'mint-to-while-paused-gated-and-locked',
 'burn-direct-while-paused-gated-and-locked',
 'burn-cpi-owner-while-paused-and-locked',
 'approve-cpi-while-paused-and-locked',
 'freeze-dst-while-paused-gated-and-locked',
 'transfer-with-memo-into-frozen-dst-while-paused',
 'thaw-dst-while-paused-gated-and-locked',
 'enable-cpi-guard-spare-while-paused',
 'close-spare-cpi-while-paused-and-locked',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'clear-src-owner-while-locked',
 'disable-cpi-guard-src-two-members',
 'pause-again-two-members-while-gated',
 'rotate-pause-authority-two-members-while-paused',
 'clear-pause-authority-while-paused',
 'resume-after-pause-clear',
 'direct-transfer-no-memo-stranded-paused-gated',
 'disable-memo-two-members-stranded-paused'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [True,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 True,
 True,
 True,
 False,
 False,
 True,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 True,
 True,
 False,
 False,
 True], cp
    assert [c["error_kind"] for c in cp["cases"]] == [None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 'MissingRequiredSignature',
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 None,
 None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 None,
 None,
 'Custom',
 'Custom',
 None], cp
    assert [c["error_code"] for c in cp["cases"]] == [None,
 6,
 6,
 37,
 37,
 37,
 None,
 None,
 None,
 None,
 4,
 None,
 37,
 37,
 37,
 None,
 4,
 None,
 37,
 37,
 37,
 37,
 45,
 None,
 None,
 None,
 43,
 1,
 None,
 None,
 4,
 None,
 37,
 37,
 37,
 67,
 67,
 67,
 45,
 None,
 37,
 None,
 None,
 44,
 None,
 None,
 34,
 None,
 None,
 None,
 None,
 15,
 37,
 None], cp
    assert [c["signers"] for c in cp["cases"]] == [[],
 [],
 [],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['member_a', 'mallory'],
 ['member_a'],
 ['mallory'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['mallory'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['delegate'],
 ['member_a', 'member_b'],
 ['delegate'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['mint_key'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['mint_key'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['freeze_key'],
 ['member_a', 'member_b'],
 ['freeze_key'],
 ['holder'],
 ['holder'],
 ['holder'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_b', 'member_c'],
 ['member_a', 'member_b'],
 ['new_key'],
 ['new_key'],
 ['member_b', 'member_c'],
 ['member_b', 'member_c']], cp
    assert [c["via_cpi"] for c in cp["cases"]] == [False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 True,
 True,
 False,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 True,
 True,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False], cp
    assert [c["cpi_max_depth"] for c in cp["cases"]] == [1,
 1,
 1,
 1,
 1,
 2,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 2,
 1,
 1,
 1,
 2,
 2,
 1,
 2,
 2,
 2,
 2,
 1,
 2,
 2,
 1,
 1,
 1,
 1,
 1,
 1,
 2,
 1,
 1,
 2,
 2,
 1,
 1,
 1,
 1,
 2,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1], cp




def check_token_2022_multisig_memo_pausable_cpi_guard_transfer_fee(out):
    cp = out["token_2022_multisig_memo_pausable_cpi_guard_transfer_fee"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 315, cp
    assert cp["account_len"] == 187, cp
    assert cp["required_account_len"] == 182, cp
    assert cp["paused_after"] is True, cp
    assert cp["memo_dst_after"] is True, cp
    assert cp["guard_src_after"] is True, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["mint_required_error_code"] == 31, cp
    assert cp["fee_mismatch_error_code"] == 32, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["supply_after"] == 1000020, cp
    assert cp["src_amount_after"] == 928888, cp
    assert cp["dst_amount_after"] == 69340, cp
    assert cp["fee_dst_amount_after"] == 1792, cp
    assert cp["harvested_amount"] == 1779, cp
    assert cp["spare_closed"] is True, cp
    assert cp["src_tail_hex"] == "020200080000000000000000001b0000000b00010001", cp
    assert cp["dst_tail_hex"] == "020200080000000000000000001b0000000800010001", cp
    assert [c["label"] for c in cp["cases"]] == [
 'get-account-data-size',
 'cpi-with-fee-before-gates',
 'transfer-plain-before-gates',
 'approve-direct-before-gates',
 'enable-memo-one-member',
 'enable-memo-duplicate-member',
 'enable-memo-member-and-nonmember',
 'enable-memo-unsigned-beside-one-member',
 'enable-memo-wrong-authority',
 'enable-memo-two-members',
 'direct-wrong-fee-no-memo',
 'direct-correct-fee-no-memo',
 'direct-wrong-fee-with-memo',
 'direct-correct-fee-with-memo',
 'cpi-correct-fee-owner-no-memo',
 'delegate-correct-fee-with-memo',
 'enable-cpi-guard-src-one-member',
 'enable-cpi-guard-src-wrong-authority',
 'enable-cpi-guard-src-two-members',
 'cpi-correct-fee-gated-and-locked',
 'cpi-wrong-fee-gated-and-locked',
 'cpi-wrong-fee-one-member-gated-and-locked',
 'cpi-correct-fee-one-member-gated-and-locked',
 'direct-correct-fee-no-memo-gated-and-locked',
 'direct-correct-fee-with-memo-gated-and-locked',
 'pause-one-member-while-gated-and-locked',
 'pause-two-members-while-gated-and-locked',
 'cpi-wrong-fee-paused-gated-and-locked',
 'cpi-correct-fee-paused-one-member',
 'direct-wrong-fee-with-memo-while-paused',
 'transfer-plain-while-paused-gated-and-locked',
 'burn-cpi-owner-while-paused-and-locked',
 'approve-cpi-while-paused-and-locked',
 'enable-cpi-guard-spare-while-paused',
 'close-spare-cpi-while-paused-and-locked',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'freeze-dst-by-freeze-authority',
 'direct-wrong-fee-to-frozen-dst-with-memo',
 'direct-correct-fee-to-frozen-dst-with-memo',
 'direct-wrong-fee-to-frozen-dst-no-memo',
 'thaw-dst-by-freeze-authority',
 'freeze-src-by-freeze-authority',
 'direct-wrong-fee-from-frozen-src-with-memo',
 'direct-correct-fee-from-frozen-src-with-memo',
 'thaw-src-by-freeze-authority',
 'set-transfer-fee-one-member',
 'set-transfer-fee-two-members',
 'direct-newer-fee-stated-with-memo',
 'harvest-dst-withheld-to-mint-no-memo',
 'withdraw-from-mint-to-fee-dst-two-members',
 'pause-again-two-members-while-gated-and-locked',
 'clear-pause-authority-while-paused',
 'direct-correct-fee-with-memo-stranded-paused'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [
 True,
 True,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 True,
 False,
 True,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 False,
 False,
 False,
 True,
 True,
 False,
 False,
 True,
 False,
 True,
 False,
 True,
 True,
 True,
 True,
 False], cp
    assert [c["error_kind"] for c in cp["cases"]] == [
 None,
 None,
 'Custom',
 None,
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 'MissingRequiredSignature',
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 'Custom',
 None,
 None,
 None,
 None,
 'Custom'], cp
    assert [c["error_code"] for c in cp["cases"]] == [
 None,
 None,
 31,
 None,
 None,
 None,
 None,
 None,
 4,
 None,
 32,
 36,
 32,
 None,
 36,
 None,
 None,
 4,
 None,
 42,
 32,
 32,
 42,
 36,
 None,
 None,
 None,
 67,
 67,
 67,
 31,
 67,
 45,
 None,
 44,
 None,
 None,
 None,
 32,
 17,
 32,
 None,
 None,
 17,
 17,
 None,
 None,
 None,
 32,
 None,
 None,
 None,
 None,
 67], cp

def check_token_2022_multisig_memo_nontransferable_pausable_cpi_guard_transfer_fee(out):
    cp = out["token_2022_multisig_memo_nontransferable_pausable_cpi_guard_transfer_fee"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 319, cp
    assert cp["account_len"] == 195, cp
    assert cp["required_account_len"] == 190, cp
    assert cp["paused_after"] is True, cp
    assert cp["memo_dst_after"] is False, cp
    assert cp["guard_src_after"] is False, cp
    assert cp["non_transferable_error_code"] == 37, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["mint_required_error_code"] == 31, cp
    assert cp["fee_mismatch_error_code"] == 32, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["supply_after"] == 988017, cp
    assert cp["src_amount_after"] == 984997, cp
    assert cp["dst_amount_after"] == 3007, cp
    assert cp["fee_dst_amount_after"] == 13, cp
    assert cp["harvested_amount"] == 0, cp
    assert cp["spare_closed"] is True, cp
    assert cp["src_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000b00010000"), cp
    assert cp["dst_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000800010000"), cp
    assert [c["label"] for c in cp["cases"]] == [
 'get-account-data-size',
 'reinitialize-non-transferable',
 'reinitialize-transfer-fee-config',
 'direct-correct-fee-before-gates',
 'direct-wrong-fee-before-gates',
 'transfer-plain-before-gates',
 'cpi-with-fee-owner-before-gates',
 'approve-direct-before-gates',
 'enable-memo-one-member',
 'enable-memo-two-members',
 'direct-wrong-fee-no-memo-gated',
 'direct-correct-fee-with-memo-gated',
 'enable-cpi-guard-src-two-members',
 'cpi-wrong-fee-gated-and-locked',
 'cpi-wrong-fee-gated-and-locked-one-member',
 'cpi-correct-fee-delegate-gated-and-locked',
 'approve-cpi-while-locked',
 'burn-cpi-delegate-while-locked',
 'revoke-cpi-while-locked',
 'burn-direct-owner-while-locked',
 'burn-cpi-owner-while-locked',
 'burn-cpi-owner-insufficient-while-locked',
 'mint-to-gated-dst-while-locked',
 'pause-one-member-while-gated-and-locked',
 'pause-two-members-while-gated-and-locked',
 'direct-wrong-fee-no-memo-paused-gated-and-locked',
 'transfer-plain-paused-gated-and-locked',
 'cpi-wrong-fee-paused-gated-and-locked',
 'mint-to-while-paused-gated-and-locked',
 'burn-direct-while-paused-gated-and-locked',
 'burn-cpi-owner-while-paused-and-locked',
 'freeze-dst-while-paused-gated-and-locked',
 'direct-wrong-fee-with-memo-into-frozen-dst-while-paused',
 'thaw-dst-while-paused-gated-and-locked',
 'enable-cpi-guard-spare-while-paused',
 'close-spare-cpi-while-paused-and-locked',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'freeze-src-by-freeze-authority',
 'direct-wrong-fee-with-memo-from-frozen-src',
 'thaw-src-by-freeze-authority',
 'clear-src-owner-while-locked',
 'disable-cpi-guard-src-two-members',
 'set-transfer-fee-one-member',
 'set-transfer-fee-two-members',
 'direct-newer-fee-stated-with-memo',
 'harvest-dst-withheld-to-mint-no-memo',
 'withdraw-from-mint-to-fee-dst-two-members',
 'pause-again-two-members-while-gated',
 'rotate-pause-authority-two-members-while-paused',
 'clear-pause-authority-while-paused',
 'resume-after-pause-clear',
 'direct-wrong-fee-no-memo-stranded-paused-gated',
 'disable-memo-two-members-stranded-paused'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 True,
 True,
 True,
 False,
 False,
 True,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 True,
 False,
 True,
 False,
 True,
 False,
 True,
 False,
 True,
 True,
 True,
 True,
 True,
 False,
 False,
 True], cp
    assert [c["error_kind"] for c in cp["cases"]] == [
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 'Custom',
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 None,
 None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 None,
 'Custom',
 None,
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 'Custom',
 None,
 None,
 None,
 None,
 None,
 'Custom',
 'Custom',
 None], cp
    assert [c["error_code"] for c in cp["cases"]] == [
 None,
 6,
 6,
 37,
 37,
 37,
 37,
 None,
 None,
 None,
 37,
 37,
 None,
 37,
 37,
 37,
 45,
 None,
 None,
 None,
 43,
 1,
 None,
 None,
 None,
 37,
 37,
 37,
 67,
 67,
 67,
 None,
 37,
 None,
 None,
 44,
 None,
 None,
 None,
 17,
 None,
 34,
 None,
 None,
 None,
 37,
 None,
 None,
 None,
 None,
 None,
 15,
 37,
 None], cp

def check_token_2022_multisig_mnpcfd(
        out):
    cp = out["token_2022_multisig_memo_nontransferable"
             "_pausable_cpi_guard_transfer_fee_default_state"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 324, cp
    assert cp["account_len"] == 195, cp
    assert cp["required_account_len"] == 190, cp
    assert cp["paused_after"] is True, cp
    assert cp["default_state_after"] == 2, cp
    assert cp["freeze_authority_after"] is None, cp
    assert cp["memo_dst_after"] is True, cp
    assert cp["guard_src_after"] is True, cp
    assert cp["non_transferable_error_code"] == 37, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["mint_required_error_code"] == 31, cp
    assert cp["fee_mismatch_error_code"] == 32, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["supply_after"] == 988017, cp
    assert cp["src_amount_after"] == 984997, cp
    assert cp["dst_amount_after"] == 3007, cp
    assert cp["fee_dst_amount_after"] == 13, cp
    assert cp["harvested_amount"] == 0, cp
    assert cp["spare_closed"] is True, cp
    assert cp["src_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000b00010001"), cp
    assert cp["dst_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000800010001"), cp
    assert [c["label"] for c in cp["cases"]] == [
 'get-account-data-size',
 'reinitialize-non-transferable',
 'reinitialize-transfer-fee-config',
 'reinitialize-default-account-state',
 'direct-correct-fee-frozen-src-by-default',
 'direct-wrong-fee-frozen-src-by-default',
 'transfer-plain-frozen-src-by-default',
 'cpi-with-fee-frozen-src-by-default',
 'mint-to-frozen-dst-by-default',
 'burn-direct-frozen-src-by-default',
 'update-default-state-wrong-authority',
 'update-default-state-to-initialized',
 'direct-correct-fee-frozen-src-after-default-update',
 'thaw-src',
 'thaw-dst',
 'direct-correct-fee-thawed-before-gates',
 'direct-wrong-fee-before-gates',
 'approve-direct-thawed',
 'enable-memo-one-member',
 'enable-memo-two-members',
 'direct-wrong-fee-no-memo-gated',
 'enable-cpi-guard-src-two-members',
 'cpi-wrong-fee-gated-and-locked',
 'cpi-correct-fee-delegate-gated-and-locked',
 'approve-cpi-while-locked',
 'burn-cpi-delegate-while-locked',
 'burn-direct-owner-while-locked',
 'burn-cpi-owner-insufficient-while-locked',
 'mint-to-gated-dst-while-locked',
 'pause-two-members-while-gated-and-locked',
 'direct-wrong-fee-no-memo-paused-gated-and-locked',
 'mint-to-while-paused-gated-and-locked',
 'burn-direct-while-paused-gated-and-locked',
 'freeze-dst-while-paused-gated-and-locked',
 'direct-wrong-fee-with-memo-into-frozen-dst-while-paused',
 'update-default-state-back-to-frozen-while-paused',
 'thaw-dst-while-paused-gated-and-locked',
 'thaw-spare-while-paused',
 'enable-cpi-guard-spare-while-paused',
 'close-spare-cpi-while-paused-and-locked',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'set-transfer-fee-one-member',
 'set-transfer-fee-two-members',
 'direct-newer-fee-stated-with-memo',
 'harvest-dst-withheld-to-mint-no-memo',
 'withdraw-from-mint-to-fee-dst-two-members',
 'pause-again-two-members-while-gated',
 'clear-pause-authority-while-paused',
 'resume-after-pause-clear',
 'freeze-dst-again-stranded-paused',
 'clear-freeze-authority-while-dst-frozen',
 'thaw-dst-after-freeze-clear',
 'update-default-state-after-freeze-clear'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 False,
 False,
 True,
 False,
 True,
 False,
 True,
 False,
 False,
 False,
 True,
 True,
 False,
 True,
 True,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 False,
 True,
 False,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 False,
 False], cp
    assert [c["error_kind"] for c in cp["cases"]] == [
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 'MissingRequiredSignature',
 None,
 'Custom',
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom'], cp
    assert [c["error_code"] for c in cp["cases"]] == [
 None,
 6,
 6,
 6,
 17,
 17,
 17,
 17,
 17,
 17,
 4,
 None,
 17,
 None,
 None,
 37,
 37,
 None,
 None,
 None,
 37,
 None,
 37,
 37,
 45,
 None,
 None,
 1,
 None,
 None,
 37,
 67,
 67,
 None,
 37,
 None,
 None,
 None,
 None,
 44,
 None,
 None,
 None,
 None,
 37,
 None,
 None,
 None,
 None,
 15,
 None,
 None,
 16,
 29], cp


def check_token_2022_multisig_mnpci(out):
    cp = out["token_2022_multisig_memo_nontransferable_pausable_cpi_guard_interest"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 263, cp
    assert cp["account_len"] == 183, cp
    assert cp["required_account_len"] == 178, cp
    assert cp["memo_dst_after"] is True, cp
    assert cp["paused_after"] is True, cp
    assert cp["paused_decoded"] is True, cp
    assert cp["pause_authority_after"] is None, cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["guard_src_after"] is False, cp
    assert cp["non_transferable_error_code"] == 37, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["insufficient_funds_error_code"] == 1, cp
    assert cp["supply_after"] == 988004, cp
    assert cp["src_amount_after"] == 984997, cp
    assert cp["dst_amount_after"] == 3007, cp
    assert cp["dst_state_after"] == 1, cp
    assert cp["spare_closed"] is True, cp
    assert cp["rate_authority_before"] == cp["multisig_account"], cp
    assert cp["rate_authority_after"] is None, cp
    assert cp["rate_authority_decoded"] is None, cp
    assert cp["pause_authority_decoded"] is None, cp
    assert cp["initial_rate"] == 500, cp
    assert cp["current_rate_after"] == 1000, cp
    assert cp["current_rate_decoded"] == 1000, cp
    assert cp["no_authority_error_code"] == 29, cp
    assert all(c["interest_match"] for c in cp["cases"]), cp
    assert len(cp["interest_after_update"]) == 1, cp
    assert cp["src_tail_hex"] == "020d000000070000001b0000000b00010000", cp
    assert cp["dst_tail_hex"] == "020d000000070000001b0000000800010001", cp
    assert [c["label"] for c in cp["cases"]] == ['get-account-data-size',
 'reinitialize-non-transferable',
 'reinitialize-interest-bearing',
 'direct-transfer-before-gates',
 'transfer-plain-before-gates',
 'amount-to-ui-amount-before-gates',
 'approve-direct-before-gates',
 'enable-memo-one-member',
 'update-interest-rate-one-member',
 'update-interest-rate-wrong-authority',
 'enable-memo-wrong-authority',
 'enable-memo-two-members',
 'direct-transfer-no-memo-gated',
 'direct-transfer-with-memo-gated',
 'cpi-transfer-owner-top-level-memo-gated',
 'enable-cpi-guard-src-one-member',
 'enable-cpi-guard-src-wrong-authority',
 'enable-cpi-guard-src-two-members',
 'cpi-transfer-owner-gated-and-locked',
 'ui-amount-to-amount-gated-and-locked',
 'transfer-plain-gated-and-locked',
 'cpi-transfer-delegate-gated-and-locked',
 'approve-cpi-while-locked',
 'burn-cpi-delegate-while-locked',
 'revoke-cpi-while-locked',
 'burn-direct-owner-while-locked',
 'burn-cpi-owner-while-locked',
 'burn-cpi-owner-insufficient-while-locked',
 'mint-to-gated-dst-while-locked',
 'pause-one-member-while-gated-and-locked',
 'pause-wrong-authority-while-gated-and-locked',
 'pause-two-members-while-gated-and-locked',
 'direct-transfer-no-memo-paused-gated-and-locked',
 'transfer-plain-paused-gated-and-locked',
 'cpi-transfer-owner-paused-gated-and-locked',
 'mint-to-while-paused-gated-and-locked',
 'burn-direct-while-paused-gated-and-locked',
 'update-interest-rate-two-members-while-paused-gated-and-locked',
 'approve-cpi-while-paused-and-locked',
 'freeze-dst-while-paused-gated-and-locked',
 'transfer-with-memo-into-frozen-dst-while-paused',
 'thaw-dst-while-paused-gated-and-locked',
 'enable-cpi-guard-spare-while-paused',
 'close-spare-cpi-while-paused-and-locked',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'rotate-interest-rate-authority-two-members-while-locked',
 'disable-cpi-guard-src-two-members',
 'pause-again-two-members-while-gated',
 'rotate-pause-authority-two-members-while-paused',
 'clear-pause-authority-while-paused',
 'resume-after-pause-clear',
 'clear-interest-rate-authority-stranded-paused',
 'update-interest-rate-after-clear-stranded-paused'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [True,
 False,
 False,
 False,
 False,
 True,
 True,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 False,
 False,
 False,
 True,
 True,
 True,
 False,
 False,
 True,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 False,
 True,
 False], cp
    assert [c["error_kind"] for c in cp["cases"]] == [None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 None,
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'Custom',
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 'MissingRequiredSignature',
 'Custom',
 None,
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 None,
 None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 'Custom',
 None,
 'Custom'], cp
    assert [c["error_code"] for c in cp["cases"]] == [None,
 6,
 6,
 37,
 37,
 None,
 None,
 None,
 None,
 4,
 4,
 None,
 37,
 37,
 37,
 None,
 4,
 None,
 37,
 None,
 37,
 37,
 45,
 None,
 None,
 None,
 43,
 1,
 None,
 None,
 4,
 None,
 37,
 37,
 37,
 67,
 67,
 None,
 45,
 None,
 37,
 None,
 None,
 44,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 15,
 None,
 29], cp
    assert [c["signers"] for c in cp["cases"]] == [[],
 [],
 [],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 [],
 ['member_a', 'member_b'],
 ['member_a'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['mallory'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['mallory'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 [],
 ['member_a', 'member_b'],
 ['delegate'],
 ['member_a', 'member_b'],
 ['delegate'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['mint_key'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['mint_key'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['freeze_key'],
 ['member_a', 'member_b'],
 ['freeze_key'],
 ['holder'],
 ['holder'],
 ['holder'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_b', 'member_c'],
 ['member_a', 'member_b'],
 ['new_key'],
 ['new_key'],
 ['new_key'],
 ['new_key']], cp
    assert [c["via_cpi"] for c in cp["cases"]] == [False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 True,
 False,
 False,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False], cp
    assert [c["cpi_max_depth"] for c in cp["cases"]] == [1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 2,
 1,
 1,
 1,
 2,
 1,
 1,
 2,
 2,
 2,
 2,
 1,
 2,
 2,
 1,
 1,
 1,
 1,
 1,
 1,
 2,
 1,
 1,
 1,
 2,
 1,
 1,
 1,
 1,
 2,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1], cp


def check_token_2022_multisig_mnpcig(out):
    cp = out[
        "token_2022_multisig_memo_nontransferable"
        "_pausable_cpi_guard_interest"
        "_permanent_delegate"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 299, cp
    assert cp["account_len"] == 183, cp
    assert cp["required_account_len"] == 178, cp
    assert cp["memo_dst_after"] is False, cp
    assert cp["paused_after"] is True, cp
    assert cp["paused_decoded"] is True, cp
    assert cp["pause_authority_after"] is None, cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["guard_src_after"] is False, cp
    assert cp["non_transferable_error_code"] == 37, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["insufficient_funds_error_code"] == 1, cp
    assert cp["supply_after"] == 988004, cp
    assert cp["src_amount_after"] == 984997, cp
    assert cp["dst_amount_after"] == 3007, cp
    assert cp["dst_state_after"] == 1, cp
    assert cp["spare_closed"] is True, cp
    assert cp["rate_authority_before"] == cp["multisig_account"], cp
    assert cp["rate_authority_after"] is None, cp
    assert cp["rate_authority_decoded"] is None, cp
    assert cp["pause_authority_decoded"] is None, cp
    assert cp["initial_rate"] == 500, cp
    assert cp["current_rate_after"] == 1000, cp
    assert cp["current_rate_decoded"] == 1000, cp
    assert cp["no_authority_error_code"] == 29, cp
    assert cp["permanent_delegate_before"] == cp["holder_account"], cp
    assert cp["permanent_delegate_after"] == cp["multisig_account"], cp
    assert cp["permanent_delegate_decoded"] == cp["multisig_account"], cp
    assert all(c["interest_match"] for c in cp["cases"]), cp
    assert len(cp["interest_after_update"]) == 1, cp
    assert cp["src_tail_hex"] == "020d000000070000001b0000000b00010000", cp
    assert cp["dst_tail_hex"] == "020d000000070000001b0000000800010000", cp
    assert [c["label"] for c in cp["cases"]] == ['get-account-data-size',
 'reinitialize-non-transferable',
 'reinitialize-interest-bearing',
 'reinitialize-permanent-delegate',
 'freeze-src-before-gates',
 'permanent-delegate-transfer-frozen-src',
 'thaw-src-before-gates',
 'amount-to-ui-amount-before-gates',
 'approve-direct-before-gates',
 'enable-memo-one-member',
 'update-interest-rate-one-member',
 'update-interest-rate-wrong-authority',
 'enable-memo-two-members',
 'direct-transfer-no-memo-gated',
 'permanent-delegate-transfer-with-memo-gated',
 'enable-cpi-guard-src-one-member',
 'enable-cpi-guard-src-two-members',
 'cpi-transfer-owner-gated-and-locked',
 'permanent-delegate-cpi-transfer-gated-and-locked',
 'ui-amount-to-amount-gated-and-locked',
 'cpi-transfer-delegate-gated-and-locked',
 'approve-cpi-while-locked',
 'permanent-delegate-burn-cpi-while-locked',
 'revoke-cpi-while-locked',
 'permanent-delegate-burn-direct-while-locked',
 'burn-cpi-owner-while-locked',
 'burn-cpi-owner-insufficient-while-locked',
 'mint-to-gated-dst-while-locked',
 'pause-one-member-while-gated-and-locked',
 'pause-two-members-while-gated-and-locked',
 'direct-transfer-no-memo-paused-gated-and-locked',
 'cpi-transfer-owner-paused-gated-and-locked',
 'mint-to-while-paused-gated-and-locked',
 'permanent-delegate-burn-while-paused',
 'update-interest-rate-two-members-while-paused-gated-and-locked',
 'approve-cpi-while-paused-and-locked',
 'freeze-dst-while-paused-gated-and-locked',
 'permanent-delegate-transfer-into-frozen-dst-paused',
 'thaw-dst-while-paused-gated-and-locked',
 'enable-cpi-guard-spare-while-paused',
 'close-spare-cpi-while-paused-and-locked',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'rotate-permanent-delegate-to-multisig',
 'rotate-interest-rate-authority-two-members-while-locked',
 'disable-cpi-guard-src-two-members',
 'pause-again-two-members-while-gated',
 'rotate-pause-authority-two-members-while-paused',
 'clear-pause-authority-while-paused',
 'resume-after-pause-clear',
 'clear-interest-rate-authority-stranded-paused',
 'update-interest-rate-after-clear-stranded-paused',
 'permanent-delegate-transfer-stranded-paused',
 'disable-memo-two-members-stranded-paused'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [True,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 True,
 False,
 False,
 True,
 False,
 False,
 True,
 True,
 True,
 False,
 False,
 True,
 False,
 True,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 False,
 True,
 False,
 False,
 True], cp
    assert [c["error_kind"] for c in cp["cases"]] == [None,
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 None,
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'Custom',
 None,
 'Custom',
 'Custom',
 'MissingRequiredSignature',
 None,
 'Custom',
 'Custom',
 None,
 'Custom',
 'Custom',
 None,
 None,
 None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 'Custom',
 None,
 'Custom',
 'Custom',
 None], cp
    assert [c["error_code"] for c in cp["cases"]] == [None,
 6,
 6,
 6,
 None,
 17,
 None,
 None,
 None,
 None,
 None,
 4,
 None,
 37,
 37,
 None,
 None,
 37,
 37,
 None,
 37,
 45,
 None,
 None,
 None,
 43,
 1,
 None,
 None,
 None,
 37,
 37,
 67,
 67,
 None,
 45,
 None,
 37,
 None,
 None,
 44,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 15,
 None,
 29,
 37,
 None], cp


def check_token_2022_multisig_mnpcfdp(
        out):
    cp = out["token_2022_multisig_memo_nontransferable"
             "_pausable_cpi_guard_transfer_fee"
             "_default_state_permanent_delegate"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 360, cp
    assert cp["account_len"] == 195, cp
    assert cp["required_account_len"] == 190, cp
    assert cp["paused_after"] is True, cp
    assert cp["default_state_after"] == 2, cp
    assert cp["permanent_delegate_before"] == cp["holder_account"], cp
    assert cp["permanent_delegate_after"] == cp["multisig_account"], cp
    assert cp["permanent_delegate_decoded"] == cp["multisig_account"], cp
    assert cp["delegated_amount_after"] == 50000, cp
    assert cp["freeze_authority_after"] is None, cp
    assert cp["memo_dst_after"] is True, cp
    assert cp["guard_src_after"] is True, cp
    assert cp["non_transferable_error_code"] == 37, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["mint_required_error_code"] == 31, cp
    assert cp["fee_mismatch_error_code"] == 32, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["supply_after"] == 988017, cp
    assert cp["src_amount_after"] == 984997, cp
    assert cp["dst_amount_after"] == 3007, cp
    assert cp["fee_dst_amount_after"] == 13, cp
    assert cp["harvested_amount"] == 0, cp
    assert cp["spare_closed"] is True, cp
    assert cp["src_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000b00010001"), cp
    assert cp["dst_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000800010001"), cp
    assert [c["label"] for c in cp["cases"]] == [
 'get-account-data-size',
 'reinitialize-non-transferable',
 'reinitialize-transfer-fee-config',
 'reinitialize-permanent-delegate',
 'permanent-delegate-correct-fee-frozen-src-by-default',
 'direct-wrong-fee-frozen-src-by-default',
 'transfer-plain-frozen-src-by-default',
 'cpi-with-fee-frozen-src-by-default',
 'mint-to-frozen-dst-by-default',
 'permanent-delegate-burn-frozen-src-by-default',
 'update-default-state-wrong-authority',
 'update-default-state-to-initialized',
 'direct-correct-fee-frozen-src-after-default-update',
 'thaw-src',
 'thaw-dst',
 'permanent-delegate-correct-fee-thawed-before-gates',
 'direct-wrong-fee-before-gates',
 'approve-direct-thawed',
 'enable-memo-one-member',
 'enable-memo-two-members',
 'direct-wrong-fee-no-memo-gated',
 'enable-cpi-guard-src-two-members',
 'cpi-wrong-fee-gated-and-locked',
 'permanent-delegate-cpi-correct-fee-gated-and-locked',
 'approve-cpi-while-locked',
 'permanent-delegate-burn-cpi-while-locked',
 'permanent-delegate-burn-direct-while-locked',
 'burn-cpi-owner-insufficient-while-locked',
 'mint-to-gated-dst-while-locked',
 'pause-two-members-while-gated-and-locked',
 'direct-wrong-fee-no-memo-paused-gated-and-locked',
 'mint-to-while-paused-gated-and-locked',
 'permanent-delegate-burn-while-paused-gated-and-locked',
 'freeze-dst-while-paused-gated-and-locked',
 'permanent-delegate-wrong-fee-with-memo-into-frozen-dst-while-paused',
 'update-default-state-back-to-frozen-while-paused',
 'thaw-dst-while-paused-gated-and-locked',
 'thaw-spare-while-paused',
 'enable-cpi-guard-spare-while-paused',
 'close-spare-cpi-while-paused-and-locked',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'rotate-permanent-delegate-to-multisig',
 'set-transfer-fee-two-members',
 'permanent-delegate-newer-fee-stated-with-memo',
 'harvest-dst-withheld-to-mint-no-memo',
 'withdraw-from-mint-to-fee-dst-two-members',
 'pause-again-two-members-while-gated',
 'clear-pause-authority-while-paused',
 'resume-after-pause-clear',
 'freeze-dst-again-stranded-paused',
 'clear-freeze-authority-while-dst-frozen',
 'thaw-dst-after-freeze-clear',
 'update-default-state-after-freeze-clear'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 False,
 False,
 True,
 False,
 True,
 False,
 True,
 False,
 False,
 False,
 True,
 True,
 False,
 True,
 True,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 False,
 False], cp
    assert [c["error_kind"] for c in cp["cases"]] == [
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom'], cp
    assert [c["error_code"] for c in cp["cases"]] == [
 None,
 6,
 6,
 6,
 17,
 17,
 17,
 17,
 17,
 17,
 4,
 None,
 17,
 None,
 None,
 37,
 37,
 None,
 None,
 None,
 37,
 None,
 37,
 37,
 45,
 None,
 None,
 1,
 None,
 None,
 37,
 67,
 67,
 None,
 37,
 None,
 None,
 None,
 None,
 44,
 None,
 None,
 None,
 None,
 37,
 None,
 None,
 None,
 None,
 15,
 None,
 None,
 16,
 29], cp


def check_token_2022_multisig_mnpcfdps(
        out):
    cp = out["token_2022_multisig_memo_nontransferable"
             "_pausable_cpi_guard_transfer_fee"
             "_default_state_permanent_delegate"
             "_scaled_ui_amount"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 420, cp
    assert cp["account_len"] == 195, cp
    assert cp["required_account_len"] == 190, cp
    assert cp["paused_after"] is True, cp
    assert cp["default_state_after"] == 1, cp
    assert cp["permanent_delegate_before"] == cp["holder_account"], cp
    assert cp["permanent_delegate_after"] == cp["multisig_account"], cp
    assert cp["permanent_delegate_decoded"] == cp["multisig_account"], cp
    assert cp["delegated_amount_after"] == 50000, cp
    assert cp["freeze_authority_after"] is None, cp
    assert cp["multiplier_authority_before"] == cp["multisig_account"], cp
    assert cp["multiplier_authority_after"] is None, cp
    assert cp["multiplier_authority_decoded"] is None, cp
    assert cp["initial_multiplier"] == 2.5, cp
    assert cp["multiplier_after"] == 4.0, cp
    assert cp["multiplier_decoded"] == 4.0, cp
    assert cp["memo_dst_after"] is True, cp
    assert cp["guard_src_after"] is True, cp
    assert cp["non_transferable_error_code"] == 37, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["mint_required_error_code"] == 31, cp
    assert cp["fee_mismatch_error_code"] == 32, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["supply_after"] == 988017, cp
    assert cp["src_amount_after"] == 984997, cp
    assert cp["dst_amount_after"] == 3007, cp
    assert cp["fee_dst_amount_after"] == 13, cp
    assert cp["harvested_amount"] == 0, cp
    assert cp["spare_closed"] is True, cp
    assert cp["src_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000b00010001"), cp
    assert cp["dst_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000800010001"), cp
    assert [c["label"] for c in cp["cases"]] == [
 'get-account-data-size',
 'reinitialize-non-transferable',
 'reinitialize-transfer-fee-config',
 'reinitialize-scaled-ui-amount',
 'permanent-delegate-correct-fee-frozen-src-by-default',
 'direct-wrong-fee-frozen-src-by-default',
 'transfer-plain-frozen-src-by-default',
 'cpi-with-fee-frozen-src-by-default',
 'mint-to-frozen-dst-by-default',
 'permanent-delegate-burn-frozen-src-by-default',
 'update-default-state-wrong-authority',
 'update-default-state-to-initialized',
 'direct-correct-fee-frozen-src-after-default-update',
 'thaw-src',
 'thaw-dst',
 'permanent-delegate-correct-fee-thawed-before-gates',
 'amount-to-ui-amount-thawed-before-gates',
 'approve-direct-thawed',
 'enable-memo-one-member',
 'enable-memo-two-members',
 'update-multiplier-one-member-gated',
 'enable-cpi-guard-src-two-members',
 'ui-amount-to-amount-gated-and-locked',
 'permanent-delegate-cpi-correct-fee-gated-and-locked',
 'approve-cpi-while-locked',
 'permanent-delegate-burn-cpi-while-locked',
 'permanent-delegate-burn-direct-while-locked',
 'burn-cpi-owner-insufficient-while-locked',
 'mint-to-gated-dst-while-locked',
 'pause-two-members-while-gated-and-locked',
 'update-multiplier-wrong-authority-paused-gated-and-locked',
 'mint-to-while-paused-gated-and-locked',
 'permanent-delegate-burn-while-paused-gated-and-locked',
 'freeze-dst-while-paused-gated-and-locked',
 'permanent-delegate-wrong-fee-with-memo-into-frozen-dst-while-paused',
 'update-multiplier-two-members-while-paused-gated-and-locked',
 'thaw-dst-while-paused-gated-and-locked',
 'thaw-spare-while-paused',
 'enable-cpi-guard-spare-while-paused',
 'close-spare-cpi-while-paused-and-locked',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'rotate-permanent-delegate-to-multisig',
 'set-transfer-fee-two-members',
 'rotate-multiplier-authority-to-new-key-while-locked',
 'harvest-dst-withheld-to-mint-no-memo',
 'amount-to-ui-amount-after-update-gated-and-locked',
 'pause-again-two-members-while-gated',
 'clear-pause-authority-while-paused',
 'resume-after-pause-clear',
 'freeze-dst-again-stranded-paused',
 'clear-freeze-authority-while-dst-frozen',
 'clear-multiplier-authority-stranded-paused',
 'update-multiplier-after-clear-stranded-paused'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 False,
 True,
 False,
 True,
 True,
 False,
 False,
 True,
 True,
 False,
 True,
 True,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 True,
 False], cp
    assert [c["error_kind"] for c in cp["cases"]] == [
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 'MissingRequiredSignature',
 None,
 'MissingRequiredSignature',
 None,
 None,
 'Custom',
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 None,
 'Custom'], cp
    assert [c["error_code"] for c in cp["cases"]] == [
 None,
 6,
 6,
 6,
 17,
 17,
 17,
 17,
 17,
 17,
 4,
 None,
 17,
 None,
 None,
 37,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 37,
 45,
 None,
 None,
 1,
 None,
 None,
 4,
 67,
 67,
 None,
 37,
 None,
 None,
 None,
 None,
 44,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 15,
 None,
 None,
 None,
 29], cp


def check_token_2022_multisig_mnpcfdpsc(
        out):
    cp = out["token_2022_multisig_memo_nontransferable"
             "_pausable_cpi_guard_transfer_fee"
             "_default_state_permanent_delegate"
             "_scaled_ui_amount_mint_close_authority"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 456, cp
    assert cp["account_len"] == 195, cp
    assert cp["required_account_len"] == 190, cp
    assert cp["paused_after"] is True, cp
    assert cp["default_state_after"] == 1, cp
    assert cp["permanent_delegate_before"] == cp["holder_account"], cp
    assert cp["permanent_delegate_after"] == cp["multisig_account"], cp
    assert cp["permanent_delegate_decoded"] == cp["multisig_account"], cp
    assert cp["delegated_amount_after"] == 50000, cp
    assert cp["freeze_authority_after"] is None, cp
    assert cp["multiplier_authority_before"] == cp["multisig_account"], cp
    assert cp["multiplier_authority_after"] is None, cp
    assert cp["multiplier_authority_decoded"] is None, cp
    assert cp["mint_close_authority_before"] == cp["multisig_account"], cp
    assert cp["mint_close_authority_after"] == "holder", cp
    assert cp["mint_close_authority_decoded"] == cp["holder_account"], cp
    assert cp["mint_has_supply_error_code"] == 28, cp
    assert cp["initial_multiplier"] == 2.5, cp
    assert cp["multiplier_after"] == 4.0, cp
    assert cp["multiplier_decoded"] == 4.0, cp
    assert cp["memo_dst_after"] is True, cp
    assert cp["guard_src_after"] is True, cp
    assert cp["non_transferable_error_code"] == 37, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["mint_required_error_code"] == 31, cp
    assert cp["fee_mismatch_error_code"] == 32, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["supply_after"] == 988017, cp
    assert cp["src_amount_after"] == 984997, cp
    assert cp["dst_amount_after"] == 3007, cp
    assert cp["fee_dst_amount_after"] == 13, cp
    assert cp["harvested_amount"] == 0, cp
    assert cp["spare_closed"] is True, cp
    assert cp["src_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000b00010001"), cp
    assert cp["dst_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000800010001"), cp
    assert [c["label"] for c in cp["cases"]] == [
 'get-account-data-size',
 'reinitialize-mint-close-authority',
 'reinitialize-transfer-fee-config',
 'reinitialize-scaled-ui-amount',
 'permanent-delegate-correct-fee-frozen-src-by-default',
 'direct-wrong-fee-frozen-src-by-default',
 'transfer-plain-frozen-src-by-default',
 'cpi-with-fee-frozen-src-by-default',
 'mint-to-frozen-dst-by-default',
 'permanent-delegate-burn-frozen-src-by-default',
 'update-default-state-wrong-authority',
 'update-default-state-to-initialized',
 'direct-correct-fee-frozen-src-after-default-update',
 'thaw-src',
 'thaw-dst',
 'permanent-delegate-correct-fee-thawed-before-gates',
 'close-mint-wrong-authority',
 'approve-direct-thawed',
 'enable-memo-one-member',
 'enable-memo-two-members',
 'update-multiplier-one-member-gated',
 'enable-cpi-guard-src-two-members',
 'close-mint-one-member',
 'permanent-delegate-cpi-correct-fee-gated-and-locked',
 'approve-cpi-while-locked',
 'permanent-delegate-burn-cpi-while-locked',
 'permanent-delegate-burn-direct-while-locked',
 'burn-cpi-owner-insufficient-while-locked',
 'mint-to-gated-dst-while-locked',
 'pause-two-members-while-gated-and-locked',
 'update-multiplier-wrong-authority-paused-gated-and-locked',
 'mint-to-while-paused-gated-and-locked',
 'permanent-delegate-burn-while-paused-gated-and-locked',
 'freeze-dst-while-paused-gated-and-locked',
 'close-mint-two-members-while-paused-gated-and-locked',
 'update-multiplier-two-members-while-paused-gated-and-locked',
 'thaw-dst-while-paused-gated-and-locked',
 'thaw-spare-while-paused',
 'enable-cpi-guard-spare-while-paused',
 'close-spare-cpi-while-paused-and-locked',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'rotate-permanent-delegate-to-multisig',
 'set-transfer-fee-two-members',
 'rotate-multiplier-authority-to-new-key-while-locked',
 'rotate-mint-close-authority-to-holder',
 'close-mint-by-holder-with-supply',
 'pause-again-two-members-while-gated',
 'clear-pause-authority-while-paused',
 'resume-after-pause-clear',
 'freeze-dst-again-stranded-paused',
 'clear-freeze-authority-while-dst-frozen',
 'clear-multiplier-authority-stranded-paused',
 'update-multiplier-after-clear-stranded-paused'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 False,
 False,
 True,
 False,
 True,
 False,
 True,
 False,
 False,
 False,
 True,
 True,
 False,
 True,
 True,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 True,
 False,
 ], cp
    assert [c["error_kind"] for c in cp["cases"]] == [

 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 'MissingRequiredSignature',
 None,
 'MissingRequiredSignature',
 'Custom',
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 None,
 'Custom',
            ], cp
    assert [c["error_code"] for c in cp["cases"]] == [
 None,
 6,
 6,
 6,
 17,
 17,
 17,
 17,
 17,
 17,
 4,
 None,
 17,
 None,
 None,
 37,
 4,
 None,
 None,
 None,
 None,
 None,
 None,
 37,
 45,
 None,
 None,
 1,
 None,
 None,
 4,
 67,
 67,
 None,
 28,
 None,
 None,
 None,
 None,
 44,
 None,
 None,
 None,
 None,
 None,
 None,
 28,
 None,
 None,
 15,
 None,
 None,
 None,
 29,
 ], cp


def check_token_2022_multisig_mnpcfdpic(
        out):
    cp = out["token_2022_multisig_memo_nontransferable"
             "_pausable_cpi_guard_transfer_fee"
             "_default_state_permanent_delegate"
             "_interest_mint_close_authority"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 452, cp
    assert cp["account_len"] == 195, cp
    assert cp["required_account_len"] == 190, cp
    assert cp["paused_after"] is True, cp
    assert cp["default_state_after"] == 1, cp
    assert cp["permanent_delegate_before"] == cp["holder_account"], cp
    assert cp["permanent_delegate_after"] == cp["multisig_account"], cp
    assert cp["permanent_delegate_decoded"] == cp["multisig_account"], cp
    assert cp["delegated_amount_after"] == 50000, cp
    assert cp["freeze_authority_after"] is None, cp
    assert cp["rate_authority_before"] == cp["multisig_account"], cp
    assert cp["rate_authority_after"] is None, cp
    assert cp["rate_authority_decoded"] is None, cp
    assert cp["mint_close_authority_before"] == cp["multisig_account"], cp
    assert cp["mint_close_authority_after"] == "holder", cp
    assert cp["mint_close_authority_decoded"] == cp["holder_account"], cp
    assert cp["mint_has_supply_error_code"] == 28, cp
    assert cp["initial_rate"] == 500, cp
    assert cp["rate_after"] == 1000, cp
    assert cp["rate_decoded"] == 1000, cp
    assert cp["memo_dst_after"] is True, cp
    assert cp["guard_src_after"] is True, cp
    assert cp["non_transferable_error_code"] == 37, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["mint_required_error_code"] == 31, cp
    assert cp["fee_mismatch_error_code"] == 32, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["supply_after"] == 988017, cp
    assert cp["src_amount_after"] == 984997, cp
    assert cp["dst_amount_after"] == 3007, cp
    assert cp["fee_dst_amount_after"] == 13, cp
    assert cp["harvested_amount"] == 0, cp
    assert cp["spare_closed"] is True, cp
    assert cp["src_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000b00010001"), cp
    assert cp["dst_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000800010001"), cp
    assert [c["label"] for c in cp["cases"]] == [
 'get-account-data-size',
 'reinitialize-mint-close-authority',
 'reinitialize-transfer-fee-config',
 'reinitialize-interest-bearing',
 'permanent-delegate-correct-fee-frozen-src-by-default',
 'direct-wrong-fee-frozen-src-by-default',
 'transfer-plain-frozen-src-by-default',
 'cpi-with-fee-frozen-src-by-default',
 'mint-to-frozen-dst-by-default',
 'permanent-delegate-burn-frozen-src-by-default',
 'update-default-state-wrong-authority',
 'update-default-state-to-initialized',
 'direct-correct-fee-frozen-src-after-default-update',
 'thaw-src',
 'thaw-dst',
 'permanent-delegate-correct-fee-thawed-before-gates',
 'close-mint-wrong-authority',
 'approve-direct-thawed',
 'enable-memo-one-member',
 'enable-memo-two-members',
 'update-interest-rate-one-member-gated',
 'enable-cpi-guard-src-two-members',
 'close-mint-one-member',
 'permanent-delegate-cpi-correct-fee-gated-and-locked',
 'approve-cpi-while-locked',
 'permanent-delegate-burn-cpi-while-locked',
 'permanent-delegate-burn-direct-while-locked',
 'burn-cpi-owner-insufficient-while-locked',
 'mint-to-gated-dst-while-locked',
 'pause-two-members-while-gated-and-locked',
 'update-interest-rate-wrong-authority-paused-gated-and-locked',
 'mint-to-while-paused-gated-and-locked',
 'permanent-delegate-burn-while-paused-gated-and-locked',
 'freeze-dst-while-paused-gated-and-locked',
 'close-mint-two-members-while-paused-gated-and-locked',
 'update-interest-rate-two-members-while-paused-gated-and-locked',
 'thaw-dst-while-paused-gated-and-locked',
 'thaw-spare-while-paused',
 'enable-cpi-guard-spare-while-paused',
 'close-spare-cpi-while-paused-and-locked',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'rotate-permanent-delegate-to-multisig',
 'set-transfer-fee-two-members',
 'rotate-interest-rate-authority-to-new-key-while-locked',
 'rotate-mint-close-authority-to-holder',
 'close-mint-by-holder-with-supply',
 'pause-again-two-members-while-gated',
 'clear-pause-authority-while-paused',
 'resume-after-pause-clear',
 'freeze-dst-again-stranded-paused',
 'clear-freeze-authority-while-dst-frozen',
 'clear-interest-rate-authority-stranded-paused',
 'update-interest-rate-after-clear-stranded-paused'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 False,
 False,
 True,
 False,
 True,
 False,
 True,
 False,
 False,
 False,
 True,
 True,
 False,
 True,
 True,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 True,
 False,
 ], cp
    assert [c["error_kind"] for c in cp["cases"]] == [

 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 'MissingRequiredSignature',
 None,
 'MissingRequiredSignature',
 'Custom',
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 None,
 'Custom',
            ], cp
    assert [c["error_code"] for c in cp["cases"]] == [
 None,
 6,
 6,
 6,
 17,
 17,
 17,
 17,
 17,
 17,
 4,
 None,
 17,
 None,
 None,
 37,
 4,
 None,
 None,
 None,
 None,
 None,
 None,
 37,
 45,
 None,
 None,
 1,
 None,
 None,
 4,
 67,
 67,
 None,
 28,
 None,
 None,
 None,
 None,
 44,
 None,
 None,
 None,
 None,
 None,
 None,
 28,
 None,
 None,
 15,
 None,
 None,
 None,
 29,
 ], cp


def check_token_2022_multisig_mnpcfdpscm(
        out):
    cp = out["token_2022_multisig_memo_nontransferable"
             "_pausable_cpi_guard_transfer_fee"
             "_default_state_permanent_delegate"
             "_scaled_ui_amount_mint_close_authority"
             "_metadata_pointer_token_metadata"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 619, cp
    assert cp["account_len"] == 195, cp
    assert cp["required_account_len"] == 190, cp
    assert cp["paused_after"] is True, cp
    assert cp["default_state_after"] == 1, cp
    assert cp["permanent_delegate_before"] == cp["holder_account"], cp
    assert cp["permanent_delegate_after"] == cp["multisig_account"], cp
    assert cp["permanent_delegate_decoded"] == cp["multisig_account"], cp
    assert cp["delegated_amount_after"] == 50000, cp
    assert cp["freeze_authority_after"] is None, cp
    assert cp["multiplier_authority_before"] == cp["multisig_account"], cp
    assert cp["multiplier_authority_after"] is None, cp
    assert cp["multiplier_authority_decoded"] is None, cp
    assert cp["mint_close_authority_before"] == cp["multisig_account"], cp
    assert cp["mint_close_authority_after"] == "holder", cp
    assert cp["mint_close_authority_decoded"] == cp["holder_account"], cp
    assert cp["mint_has_supply_error_code"] == 28, cp
    assert cp["pointer_authority_decoded"] == cp["multisig_account"], cp
    assert cp["metadata_address_after"] == "holder", cp
    assert cp["metadata_address_decoded"] == cp["holder_account"], cp
    assert cp["metadata_update_authority_after"] == "multisig", cp
    assert cp["metadata_update_authority_decoded"] == cp["multisig_account"], cp
    assert cp["metadata_name_decoded"] == "Mrd97", cp
    assert cp["metadata_symbol_decoded"] == "MRX", cp
    assert cp["metadata_uri_decoded"] == "97x", cp
    assert cp["initial_multiplier"] == 2.5, cp
    assert cp["multiplier_after"] == 4.0, cp
    assert cp["multiplier_decoded"] == 4.0, cp
    assert cp["memo_dst_after"] is True, cp
    assert cp["guard_src_after"] is True, cp
    assert cp["non_transferable_error_code"] == 37, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["mint_required_error_code"] == 31, cp
    assert cp["fee_mismatch_error_code"] == 32, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["supply_after"] == 988017, cp
    assert cp["src_amount_after"] == 984997, cp
    assert cp["dst_amount_after"] == 3007, cp
    assert cp["fee_dst_amount_after"] == 13, cp
    assert cp["harvested_amount"] == 0, cp
    assert cp["spare_closed"] is True, cp
    assert cp["src_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000b00010001"), cp
    assert cp["dst_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000800010001"), cp
    assert [c["label"] for c in cp["cases"]] == [
 'get-account-data-size',
 'reinitialize-mint-close-authority',
 'reinitialize-metadata-pointer',
 'reinitialize-scaled-ui-amount',
 'permanent-delegate-correct-fee-frozen-src-by-default',
 'update-pointer-one-member',
 'transfer-plain-frozen-src-by-default',
 'update-metadata-name-wrong-authority',
 'mint-to-frozen-dst-by-default',
 'permanent-delegate-burn-frozen-src-by-default',
 'update-default-state-wrong-authority',
 'update-default-state-to-initialized',
 'direct-correct-fee-frozen-src-after-default-update',
 'thaw-src',
 'thaw-dst',
 'permanent-delegate-correct-fee-thawed-before-gates',
 'close-mint-wrong-authority',
 'approve-direct-thawed',
 'enable-memo-one-member',
 'enable-memo-two-members',
 'update-pointer-two-members-gated',
 'enable-cpi-guard-src-two-members',
 'close-mint-one-member',
 'permanent-delegate-cpi-correct-fee-gated-and-locked',
 'approve-cpi-while-locked',
 'permanent-delegate-burn-cpi-while-locked',
 'permanent-delegate-burn-direct-while-locked',
 'update-metadata-name-while-gated-and-locked',
 'mint-to-gated-dst-while-locked',
 'pause-two-members-while-gated-and-locked',
 'update-multiplier-wrong-authority-paused-gated-and-locked',
 'mint-to-while-paused-gated-and-locked',
 'permanent-delegate-burn-while-paused-gated-and-locked',
 'update-metadata-symbol-while-paused-gated-and-locked',
 'close-mint-two-members-while-paused-gated-and-locked',
 'update-multiplier-two-members-while-paused-gated-and-locked',
 'update-metadata-uri-while-paused-gated-and-locked',
 'thaw-spare-while-paused',
 'enable-cpi-guard-spare-while-paused',
 'rotate-metadata-authority-to-multisig-while-paused',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'rotate-permanent-delegate-to-multisig',
 'set-transfer-fee-two-members',
 'rotate-multiplier-authority-to-new-key-while-locked',
 'rotate-mint-close-authority-to-holder',
 'close-mint-by-holder-with-supply',
 'pause-again-two-members-while-gated',
 'clear-pause-authority-while-paused',
 'resume-after-pause-clear',
 'freeze-dst-again-stranded-paused',
 'clear-freeze-authority-while-dst-frozen',
 'clear-multiplier-authority-stranded-paused',
 'update-metadata-by-multisig-two-members-stranded-paused'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 False,
 False,
 False,
 True,
 True,
 True,
 True,
 True,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 True,
 False,], cp
    assert [c["error_kind"] for c in cp["cases"]] == [
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'MissingRequiredSignature',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 None,
 None,
 'MissingRequiredSignature',
 'Custom',
 'Custom',
 None,
 None,
 None,
 None,
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 None,
 'MissingRequiredSignature',], cp
    assert [c["error_code"] for c in cp["cases"]] == [
 None,
 6,
 6,
 6,
 17,
 None,
 17,
 901952960,
 17,
 17,
 4,
 None,
 17,
 None,
 None,
 37,
 4,
 None,
 None,
 None,
 None,
 None,
 None,
 37,
 45,
 None,
 None,
 None,
 None,
 None,
 4,
 67,
 67,
 None,
 28,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 28,
 None,
 None,
 15,
 None,
 None,
 None,
 None], cp



def check_token_2022_multisig_mnpcfdpicm(
        out):
    cp = out["token_2022_multisig_memo_nontransferable"
             "_pausable_cpi_guard_transfer_fee"
             "_default_state_permanent_delegate"
             "_interest_mint_close_authority"
             "_metadata_pointer_token_metadata"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 615, cp
    assert cp["account_len"] == 195, cp
    assert cp["required_account_len"] == 190, cp
    assert cp["paused_after"] is True, cp
    assert cp["default_state_after"] == 1, cp
    assert cp["permanent_delegate_before"] == cp["holder_account"], cp
    assert cp["permanent_delegate_after"] == cp["multisig_account"], cp
    assert cp["permanent_delegate_decoded"] == cp["multisig_account"], cp
    assert cp["delegated_amount_after"] == 50000, cp
    assert cp["freeze_authority_after"] is None, cp
    assert cp["rate_authority_before"] == cp["multisig_account"], cp
    assert cp["rate_authority_after"] is None, cp
    assert cp["rate_authority_decoded"] is None, cp
    assert cp["mint_close_authority_before"] == cp["multisig_account"], cp
    assert cp["mint_close_authority_after"] == "holder", cp
    assert cp["mint_close_authority_decoded"] == cp["holder_account"], cp
    assert cp["mint_has_supply_error_code"] == 28, cp
    assert cp["pointer_authority_decoded"] == cp["multisig_account"], cp
    assert cp["metadata_address_after"] == "holder", cp
    assert cp["metadata_address_decoded"] == cp["holder_account"], cp
    assert cp["metadata_update_authority_after"] == "multisig", cp
    assert cp["metadata_update_authority_decoded"] == cp["multisig_account"], cp
    assert cp["metadata_name_decoded"] == "Mrd98", cp
    assert cp["metadata_symbol_decoded"] == "MRX", cp
    assert cp["metadata_uri_decoded"] == "98x", cp
    assert cp["initial_rate"] == 500, cp
    assert cp["rate_after"] == 1000, cp
    assert cp["rate_decoded"] == 1000, cp
    assert cp["pre_update_average_rate_decoded"] == 500, cp
    assert cp["memo_dst_after"] is True, cp
    assert cp["guard_src_after"] is True, cp
    assert cp["non_transferable_error_code"] == 37, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["mint_required_error_code"] == 31, cp
    assert cp["fee_mismatch_error_code"] == 32, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["supply_after"] == 988017, cp
    assert cp["src_amount_after"] == 984997, cp
    assert cp["dst_amount_after"] == 3007, cp
    assert cp["fee_dst_amount_after"] == 13, cp
    assert cp["harvested_amount"] == 0, cp
    assert cp["spare_closed"] is True, cp
    assert cp["src_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000b00010001"), cp
    assert cp["dst_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000800010001"), cp
    assert [c["label"] for c in cp["cases"]] == [
 'get-account-data-size',
 'reinitialize-mint-close-authority',
 'reinitialize-metadata-pointer',
 'reinitialize-interest-bearing',
 'permanent-delegate-correct-fee-frozen-src-by-default',
 'update-pointer-one-member',
 'transfer-plain-frozen-src-by-default',
 'update-metadata-name-wrong-authority',
 'mint-to-frozen-dst-by-default',
 'permanent-delegate-burn-frozen-src-by-default',
 'update-default-state-wrong-authority',
 'update-default-state-to-initialized',
 'direct-correct-fee-frozen-src-after-default-update',
 'thaw-src',
 'thaw-dst',
 'permanent-delegate-correct-fee-thawed-before-gates',
 'close-mint-wrong-authority',
 'approve-direct-thawed',
 'enable-memo-one-member',
 'enable-memo-two-members',
 'update-pointer-two-members-gated',
 'enable-cpi-guard-src-two-members',
 'close-mint-one-member',
 'permanent-delegate-cpi-correct-fee-gated-and-locked',
 'approve-cpi-while-locked',
 'permanent-delegate-burn-cpi-while-locked',
 'permanent-delegate-burn-direct-while-locked',
 'update-metadata-name-while-gated-and-locked',
 'mint-to-gated-dst-while-locked',
 'pause-two-members-while-gated-and-locked',
 'update-interest-rate-wrong-authority-paused-gated-and-locked',
 'mint-to-while-paused-gated-and-locked',
 'permanent-delegate-burn-while-paused-gated-and-locked',
 'update-metadata-symbol-while-paused-gated-and-locked',
 'close-mint-two-members-while-paused-gated-and-locked',
 'update-interest-rate-two-members-while-paused-gated-and-locked',
 'update-metadata-uri-while-paused-gated-and-locked',
 'thaw-spare-while-paused',
 'enable-cpi-guard-spare-while-paused',
 'rotate-metadata-authority-to-multisig-while-paused',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'rotate-permanent-delegate-to-multisig',
 'set-transfer-fee-two-members',
 'rotate-interest-rate-authority-to-new-key-while-locked',
 'rotate-mint-close-authority-to-holder',
 'close-mint-by-holder-with-supply',
 'pause-again-two-members-while-gated',
 'clear-pause-authority-while-paused',
 'resume-after-pause-clear',
 'freeze-dst-again-stranded-paused',
 'clear-freeze-authority-while-dst-frozen',
 'clear-interest-rate-authority-stranded-paused',
 'update-metadata-by-multisig-two-members-stranded-paused'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 False,
 False,
 False,
 True,
 True,
 True,
 True,
 True,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 True,
 False,], cp
    assert [c["error_kind"] for c in cp["cases"]] == [
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'MissingRequiredSignature',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 None,
 None,
 'MissingRequiredSignature',
 'Custom',
 'Custom',
 None,
 None,
 None,
 None,
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 None,
 'MissingRequiredSignature',], cp
    assert [c["error_code"] for c in cp["cases"]] == [
 None,
 6,
 6,
 6,
 17,
 None,
 17,
 901952960,
 17,
 17,
 4,
 None,
 17,
 None,
 None,
 37,
 4,
 None,
 None,
 None,
 None,
 None,
 None,
 37,
 45,
 None,
 None,
 None,
 None,
 None,
 4,
 67,
 67,
 None,
 28,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 28,
 None,
 None,
 15,
 None,
 None,
 None,
 None], cp




def check_token_2022_multisig_mnpcfdpscmg(
        out):
    cp = out["token_2022_multisig_memo_nontransferable"
             "_pausable_cpi_guard_transfer_fee"
             "_default_state_permanent_delegate"
             "_scaled_ui_amount_mint_close_authority"
             "_metadata_pointer_token_metadata"
             "_group_pointer_token_group"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 771, cp
    assert cp["account_len"] == 195, cp
    assert cp["required_account_len"] == 190, cp
    assert cp["paused_after"] is True, cp
    assert cp["default_state_after"] == 1, cp
    assert cp["permanent_delegate_before"] == cp["holder_account"], cp
    assert cp["permanent_delegate_after"] == cp["multisig_account"], cp
    assert cp["permanent_delegate_decoded"] == cp["multisig_account"], cp
    assert cp["delegated_amount_after"] == 50000, cp
    assert cp["freeze_authority_after"] is None, cp
    assert cp["multiplier_authority_before"] == cp["multisig_account"], cp
    assert cp["multiplier_authority_after"] is None, cp
    assert cp["multiplier_authority_decoded"] is None, cp
    assert cp["mint_close_authority_before"] == cp["multisig_account"], cp
    assert cp["mint_close_authority_after"] == "holder", cp
    assert cp["mint_close_authority_decoded"] == cp["holder_account"], cp
    assert cp["mint_has_supply_error_code"] == 28, cp
    assert cp["pointer_authority_decoded"] == cp["multisig_account"], cp
    assert cp["metadata_address_after"] == "holder", cp
    assert cp["metadata_address_decoded"] == cp["holder_account"], cp
    assert cp["metadata_update_authority_after"] == "multisig", cp
    assert cp["metadata_update_authority_decoded"] == cp["multisig_account"], cp
    assert cp["metadata_name_decoded"] == "Mrd99", cp
    assert cp["metadata_symbol_decoded"] == "MRX", cp
    assert cp["metadata_uri_decoded"] == "99x", cp
    assert cp["group_pointer_authority_before"] == cp["multisig_account"], cp
    assert cp["group_pointer_authority_after"] == "holder", cp
    assert cp["group_pointer_authority_decoded"] == cp["holder_account"], cp
    assert cp["group_address_after"] == "holder", cp
    assert cp["group_address_decoded"] == cp["holder_account"], cp
    assert cp["group_update_authority_before"] == cp["holder_account"], cp
    assert cp["group_update_authority_after"] == "multisig", cp
    assert cp["group_update_authority_decoded"] == cp["multisig_account"], cp
    assert cp["group_mint_decoded"] == cp["mint"], cp
    assert cp["group_size_after"] == 0, cp
    assert cp["group_size_decoded"] == 0, cp
    assert cp["group_max_size_before"] == 10, cp
    assert cp["group_max_size_after"] == 11, cp
    assert cp["group_max_size_decoded"] == 11, cp
    assert cp["initial_multiplier"] == 2.5, cp
    assert cp["multiplier_after"] == 4.0, cp
    assert cp["multiplier_decoded"] == 4.0, cp
    assert cp["memo_dst_after"] is True, cp
    assert cp["guard_src_after"] is True, cp
    assert cp["non_transferable_error_code"] == 37, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["mint_required_error_code"] == 31, cp
    assert cp["fee_mismatch_error_code"] == 32, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["supply_after"] == 988017, cp
    assert cp["src_amount_after"] == 984997, cp
    assert cp["dst_amount_after"] == 3007, cp
    assert cp["fee_dst_amount_after"] == 13, cp
    assert cp["harvested_amount"] == 0, cp
    assert cp["spare_closed"] is True, cp
    assert cp["src_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000b00010001"), cp
    assert cp["dst_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000800010001"), cp
    assert [c["label"] for c in cp["cases"]] == [
 'get-account-data-size',
 'reinitialize-mint-close-authority',
 'reinitialize-metadata-pointer',
 'reinitialize-group-pointer',
 'permanent-delegate-correct-fee-frozen-src-by-default',
 'update-metadata-pointer-one-member',
 'update-group-pointer-one-member',
 'update-group-max-size-wrong-authority',
 'mint-to-frozen-dst-by-default',
 'permanent-delegate-burn-frozen-src-by-default',
 'update-default-state-wrong-authority',
 'update-default-state-to-initialized',
 'direct-correct-fee-frozen-src-after-default-update',
 'thaw-src',
 'thaw-dst',
 'permanent-delegate-correct-fee-thawed-before-gates',
 'close-mint-wrong-authority',
 'approve-direct-thawed',
 'enable-memo-one-member',
 'enable-memo-two-members',
 'update-pointers-two-members-gated',
 'enable-cpi-guard-src-two-members',
 'close-mint-one-member',
 'permanent-delegate-cpi-correct-fee-gated-and-locked',
 'approve-cpi-while-locked',
 'permanent-delegate-burn-cpi-while-locked',
 'permanent-delegate-burn-direct-while-locked',
 'update-metadata-name-and-group-max-size-while-gated-and-locked',
 'mint-to-gated-dst-while-locked',
 'pause-two-members-while-gated-and-locked',
 'update-multiplier-wrong-authority-paused-gated-and-locked',
 'mint-to-while-paused-gated-and-locked',
 'permanent-delegate-burn-while-paused-gated-and-locked',
 'update-metadata-symbol-while-paused-gated-and-locked',
 'close-mint-two-members-while-paused-gated-and-locked',
 'update-multiplier-two-members-while-paused-gated-and-locked',
 'update-metadata-uri-while-paused-gated-and-locked',
 'thaw-spare-while-paused',
 'enable-cpi-guard-spare-while-paused',
 'rotate-metadata-and-group-authorities-to-multisig-while-paused',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'rotate-permanent-delegate-to-multisig',
 'set-transfer-fee-two-members',
 'rotate-multiplier-authority-to-new-key-while-locked',
 'rotate-mint-close-and-group-pointer-authorities-to-holder',
 'close-mint-by-holder-with-supply',
 'pause-again-two-members-while-gated',
 'clear-pause-authority-while-paused',
 'resume-after-pause-clear',
 'freeze-dst-again-stranded-paused',
 'clear-freeze-and-multiplier-authorities-while-dst-frozen',
 'update-group-max-size-by-multisig-two-members-stranded-paused',
 'update-metadata-by-multisig-two-members-stranded-paused'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 False,
 False,
 False,
 True,
 True,
 True,
 True,
 True,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 False,
 False,], cp
    assert [c["error_kind"] for c in cp["cases"]] == [
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 None,
 None,
 'MissingRequiredSignature',
 'Custom',
 'Custom',
 None,
 None,
 None,
 None,
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 'MissingRequiredSignature',
 'MissingRequiredSignature',], cp
    assert [c["error_code"] for c in cp["cases"]] == [
 None,
 6,
 6,
 6,
 17,
 None,
 None,
 3406457180,
 17,
 17,
 4,
 None,
 17,
 None,
 None,
 37,
 4,
 None,
 None,
 None,
 None,
 None,
 None,
 37,
 45,
 None,
 None,
 None,
 None,
 None,
 4,
 67,
 67,
 None,
 28,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 28,
 None,
 None,
 15,
 None,
 None,
 None,
 None], cp


def check_token_2022_multisig_mnpcfdpicmg(
        out):
    cp = out["token_2022_multisig_memo_nontransferable"
             "_pausable_cpi_guard_transfer_fee"
             "_default_state_permanent_delegate"
             "_interest_mint_close_authority"
             "_metadata_pointer_token_metadata"
             "_group_pointer_token_group"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 767, cp
    assert cp["account_len"] == 195, cp
    assert cp["required_account_len"] == 190, cp
    assert cp["paused_after"] is True, cp
    assert cp["default_state_after"] == 1, cp
    assert cp["permanent_delegate_before"] == cp["holder_account"], cp
    assert cp["permanent_delegate_after"] == cp["multisig_account"], cp
    assert cp["permanent_delegate_decoded"] == cp["multisig_account"], cp
    assert cp["delegated_amount_after"] == 50000, cp
    assert cp["freeze_authority_after"] is None, cp
    assert cp["rate_authority_before"] == cp["multisig_account"], cp
    assert cp["rate_authority_after"] is None, cp
    assert cp["rate_authority_decoded"] is None, cp
    assert cp["mint_close_authority_before"] == cp["multisig_account"], cp
    assert cp["mint_close_authority_after"] == "holder", cp
    assert cp["mint_close_authority_decoded"] == cp["holder_account"], cp
    assert cp["mint_has_supply_error_code"] == 28, cp
    assert cp["pointer_authority_decoded"] == cp["multisig_account"], cp
    assert cp["metadata_address_after"] == "holder", cp
    assert cp["metadata_address_decoded"] == cp["holder_account"], cp
    assert cp["metadata_update_authority_after"] == "multisig", cp
    assert cp["metadata_update_authority_decoded"] == cp["multisig_account"], cp
    assert cp["metadata_name_decoded"] == "Mrd00", cp
    assert cp["metadata_symbol_decoded"] == "MRX", cp
    assert cp["metadata_uri_decoded"] == "00x", cp
    assert cp["group_pointer_authority_before"] == cp["multisig_account"], cp
    assert cp["group_pointer_authority_after"] == "holder", cp
    assert cp["group_pointer_authority_decoded"] == cp["holder_account"], cp
    assert cp["group_address_after"] == "holder", cp
    assert cp["group_address_decoded"] == cp["holder_account"], cp
    assert cp["group_update_authority_before"] == cp["holder_account"], cp
    assert cp["group_update_authority_after"] == "multisig", cp
    assert cp["group_update_authority_decoded"] == cp["multisig_account"], cp
    assert cp["group_mint_decoded"] == cp["mint"], cp
    assert cp["group_size_after"] == 0, cp
    assert cp["group_size_decoded"] == 0, cp
    assert cp["group_max_size_before"] == 10, cp
    assert cp["group_max_size_after"] == 11, cp
    assert cp["group_max_size_decoded"] == 11, cp
    assert cp["initial_rate"] == 500, cp
    assert cp["rate_after"] == 1000, cp
    assert cp["rate_decoded"] == 1000, cp
    assert cp["pre_update_average_rate_decoded"] == 500, cp
    assert cp["memo_dst_after"] is True, cp
    assert cp["guard_src_after"] is True, cp
    assert cp["non_transferable_error_code"] == 37, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["mint_required_error_code"] == 31, cp
    assert cp["fee_mismatch_error_code"] == 32, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["supply_after"] == 988017, cp
    assert cp["src_amount_after"] == 984997, cp
    assert cp["dst_amount_after"] == 3007, cp
    assert cp["fee_dst_amount_after"] == 13, cp
    assert cp["harvested_amount"] == 0, cp
    assert cp["spare_closed"] is True, cp
    assert cp["src_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000b00010001"), cp
    assert cp["dst_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000800010001"), cp
    assert [c["label"] for c in cp["cases"]] == [
 'get-account-data-size',
 'reinitialize-mint-close-authority',
 'reinitialize-metadata-pointer',
 'reinitialize-group-pointer',
 'permanent-delegate-correct-fee-frozen-src-by-default',
 'update-metadata-pointer-one-member',
 'update-group-pointer-one-member',
 'update-group-max-size-wrong-authority',
 'mint-to-frozen-dst-by-default',
 'permanent-delegate-burn-frozen-src-by-default',
 'update-default-state-wrong-authority',
 'update-default-state-to-initialized',
 'direct-correct-fee-frozen-src-after-default-update',
 'thaw-src',
 'thaw-dst',
 'permanent-delegate-correct-fee-thawed-before-gates',
 'close-mint-wrong-authority',
 'approve-direct-thawed',
 'enable-memo-one-member',
 'enable-memo-two-members',
 'update-pointers-two-members-gated',
 'enable-cpi-guard-src-two-members',
 'close-mint-one-member',
 'permanent-delegate-cpi-correct-fee-gated-and-locked',
 'approve-cpi-while-locked',
 'permanent-delegate-burn-cpi-while-locked',
 'permanent-delegate-burn-direct-while-locked',
 'update-metadata-name-and-group-max-size-while-gated-and-locked',
 'mint-to-gated-dst-while-locked',
 'pause-two-members-while-gated-and-locked',
 'update-interest-rate-wrong-authority-paused-gated-and-locked',
 'mint-to-while-paused-gated-and-locked',
 'permanent-delegate-burn-while-paused-gated-and-locked',
 'update-metadata-symbol-while-paused-gated-and-locked',
 'close-mint-two-members-while-paused-gated-and-locked',
 'update-interest-rate-two-members-while-paused-gated-and-locked',
 'update-metadata-uri-while-paused-gated-and-locked',
 'thaw-spare-while-paused',
 'enable-cpi-guard-spare-while-paused',
 'rotate-metadata-and-group-authorities-to-multisig-while-paused',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'rotate-permanent-delegate-to-multisig',
 'set-transfer-fee-two-members',
 'rotate-interest-rate-authority-to-new-key-while-locked',
 'rotate-mint-close-and-group-pointer-authorities-to-holder',
 'close-mint-by-holder-with-supply',
 'pause-again-two-members-while-gated',
 'clear-pause-authority-while-paused',
 'resume-after-pause-clear',
 'freeze-dst-again-stranded-paused',
 'clear-freeze-and-interest-rate-authorities-while-dst-frozen',
 'update-group-max-size-by-multisig-two-members-stranded-paused',
 'update-metadata-by-multisig-two-members-stranded-paused'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 False,
 False,
 False,
 True,
 True,
 True,
 True,
 True,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 False,
 False,], cp
    assert [c["error_kind"] for c in cp["cases"]] == [
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 None,
 None,
 'MissingRequiredSignature',
 'Custom',
 'Custom',
 None,
 None,
 None,
 None,
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 'MissingRequiredSignature',
 'MissingRequiredSignature',], cp
    assert [c["error_code"] for c in cp["cases"]] == [
 None,
 6,
 6,
 6,
 17,
 None,
 None,
 3406457180,
 17,
 17,
 4,
 None,
 17,
 None,
 None,
 37,
 4,
 None,
 None,
 None,
 None,
 None,
 None,
 37,
 45,
 None,
 None,
 None,
 None,
 None,
 4,
 67,
 67,
 None,
 28,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 28,
 None,
 None,
 15,
 None,
 None,
 None,
 None], cp


def check_token_2022_multisig_mnpcfdpscmgthgm(
        out):
    cp = out["token_2022_multisig_memo_nontransferable"
             "_pausable_cpi_guard_transfer_fee"
             "_default_state_permanent_delegate"
             "_scaled_ui_amount_mint_close_authority"
             "_metadata_pointer_token_metadata"
             "_group_pointer_token_group"
             "_transfer_hook_group_member_pointer"
             "_token_group_member"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 907, cp
    assert cp["account_len"] == 200, cp
    assert cp["required_account_len"] == 195, cp
    assert cp["paused_after"] is True, cp
    assert cp["default_state_after"] == 1, cp
    assert cp["permanent_delegate_before"] == cp["holder_account"], cp
    assert cp["permanent_delegate_after"] == cp["multisig_account"], cp
    assert cp["permanent_delegate_decoded"] == cp["multisig_account"], cp
    assert cp["delegated_amount_after"] == 50000, cp
    assert cp["freeze_authority_after"] is None, cp
    assert cp["multiplier_authority_before"] == cp["multisig_account"], cp
    assert cp["multiplier_authority_after"] is None, cp
    assert cp["multiplier_authority_decoded"] is None, cp
    assert cp["mint_close_authority_before"] == cp["multisig_account"], cp
    assert cp["mint_close_authority_after"] == "holder", cp
    assert cp["mint_close_authority_decoded"] == cp["holder_account"], cp
    assert cp["mint_has_supply_error_code"] == 28, cp
    assert cp["pointer_authority_decoded"] == cp["multisig_account"], cp
    assert cp["metadata_address_after"] == "holder", cp
    assert cp["metadata_address_decoded"] == cp["holder_account"], cp
    assert cp["metadata_update_authority_after"] == "multisig", cp
    assert cp["metadata_update_authority_decoded"] == cp["multisig_account"], cp
    assert cp["metadata_name_decoded"] == "Mrd01", cp
    assert cp["metadata_symbol_decoded"] == "MRX", cp
    assert cp["metadata_uri_decoded"] == "01x", cp
    assert cp["group_pointer_authority_before"] == cp["multisig_account"], cp
    assert cp["group_pointer_authority_after"] == "holder", cp
    assert cp["group_pointer_authority_decoded"] == cp["holder_account"], cp
    assert cp["group_address_after"] == "holder", cp
    assert cp["group_address_decoded"] == cp["holder_account"], cp
    assert cp["group_update_authority_before"] == cp["holder_account"], cp
    assert cp["group_update_authority_after"] == "multisig", cp
    assert cp["group_update_authority_decoded"] == cp["multisig_account"], cp
    assert cp["group_mint_decoded"] == cp["mint"], cp
    assert cp["group_size_after"] == 0, cp
    assert cp["group_size_decoded"] == 0, cp
    assert cp["group_max_size_before"] == 10, cp
    assert cp["group_max_size_after"] == 11, cp
    assert cp["group_max_size_decoded"] == 11, cp
    assert cp["transfer_hook_authority_before"] == cp["multisig_account"], cp
    assert cp["transfer_hook_authority_after"] == "holder", cp
    assert cp["transfer_hook_authority_decoded"] == cp["holder_account"], cp
    assert cp["transfer_hook_program_id_before"] is None, cp
    assert cp["transfer_hook_program_id_after"] is None, cp
    assert cp["transfer_hook_program_id_decoded"] is None, cp
    assert cp["group_member_pointer_authority_before"] == cp["multisig_account"], cp
    assert cp["group_member_pointer_authority_after"] == "holder", cp
    assert cp["group_member_pointer_authority_decoded"] == cp["holder_account"], cp
    assert cp["member_address_before"] == cp["mint"], cp
    assert cp["member_address_after"] == "holder", cp
    assert cp["member_address_decoded"] == cp["holder_account"], cp
    assert cp["member_mint_decoded"] is None, cp
    assert cp["member_group_decoded"] is None, cp
    assert cp["member_number_after"] == 0, cp
    assert cp["member_number_decoded"] == 0, cp
    assert cp["initial_multiplier"] == 2.5, cp
    assert cp["multiplier_after"] == 4.0, cp
    assert cp["multiplier_decoded"] == 4.0, cp
    assert cp["memo_dst_after"] is True, cp
    assert cp["guard_src_after"] is True, cp
    assert cp["non_transferable_error_code"] == 37, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["mint_required_error_code"] == 31, cp
    assert cp["fee_mismatch_error_code"] == 32, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["supply_after"] == 988017, cp
    assert cp["src_amount_after"] == 984997, cp
    assert cp["dst_amount_after"] == 3007, cp
    assert cp["fee_dst_amount_after"] == 13, cp
    assert cp["harvested_amount"] == 0, cp
    assert cp["spare_closed"] is True, cp
    assert cp["src_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000f000100000b00010001"), cp
    assert cp["dst_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000f000100000800010001"), cp
    assert [c["label"] for c in cp["cases"]] == [
 'get-account-data-size',
 'reinitialize-mint-close-authority',
 'reinitialize-metadata-and-group-member-pointers',
 'reinitialize-group-pointer-and-transfer-hook',
 'permanent-delegate-correct-fee-frozen-src-by-default',
 'update-metadata-pointer-one-member',
 'update-group-member-pointer-one-member',
 'update-group-max-size-wrong-authority',
 'mint-to-frozen-dst-by-default',
 'permanent-delegate-burn-frozen-src-by-default',
 'update-default-state-wrong-authority',
 'update-default-state-to-initialized',
 'direct-correct-fee-frozen-src-after-default-update',
 'thaw-src',
 'thaw-dst',
 'permanent-delegate-correct-fee-thawed-before-gates',
 'close-mint-wrong-authority',
 'approve-direct-thawed',
 'enable-memo-one-member',
 'enable-memo-two-members',
 'update-pointers-and-transfer-hook-two-members-gated',
 'enable-cpi-guard-src-two-members',
 'close-mint-one-member',
 'permanent-delegate-cpi-correct-fee-gated-and-locked',
 'approve-cpi-while-locked',
 'permanent-delegate-burn-cpi-while-locked',
 'permanent-delegate-burn-direct-while-locked',
 'update-metadata-name-and-group-max-size-while-gated-and-locked',
 'mint-to-gated-dst-while-locked',
 'pause-two-members-while-gated-and-locked',
 'update-multiplier-wrong-authority-paused-gated-and-locked',
 'mint-to-while-paused-gated-and-locked',
 'permanent-delegate-burn-while-paused-gated-and-locked',
 'update-metadata-symbol-while-paused-gated-and-locked',
 'close-mint-two-members-while-paused-gated-and-locked',
 'update-multiplier-two-members-while-paused-gated-and-locked',
 'update-metadata-uri-while-paused-gated-and-locked',
 'thaw-spare-while-paused',
 'enable-cpi-guard-spare-while-paused',
 'rotate-metadata-and-group-authorities-to-multisig-while-paused',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'rotate-permanent-delegate-to-multisig',
 'set-transfer-fee-two-members',
 'rotate-multiplier-authority-to-new-key-while-locked',
 'rotate-mint-close-group-pointer-group-member-and-transfer-hook-authorities-to-holder',
 'close-mint-by-holder-with-supply',
 'pause-again-two-members-while-gated',
 'clear-pause-authority-while-paused',
 'resume-after-pause-clear',
 'freeze-dst-again-stranded-paused',
 'clear-freeze-and-multiplier-authorities-while-dst-frozen',
 'update-group-max-size-by-multisig-two-members-stranded-paused',
 'update-metadata-by-multisig-two-members-stranded-paused'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 False,
 False,
 False,
 True,
 True,
 True,
 True,
 True,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 False,
 False,], cp
    assert [c["error_kind"] for c in cp["cases"]] == [
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 None,
 None,
 'MissingRequiredSignature',
 'Custom',
 'Custom',
 None,
 None,
 None,
 None,
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 'MissingRequiredSignature',
 'MissingRequiredSignature',], cp
    assert [c["error_code"] for c in cp["cases"]] == [
 None,
 6,
 6,
 6,
 17,
 None,
 None,
 3406457180,
 17,
 17,
 4,
 None,
 17,
 None,
 None,
 37,
 4,
 None,
 None,
 None,
 None,
 None,
 None,
 37,
 45,
 None,
 None,
 None,
 None,
 None,
 4,
 67,
 67,
 None,
 28,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 28,
 None,
 None,
 15,
 None,
 None,
 None,
 None], cp



def check_token_2022_multisig_mnpcfdpicmgthgm(
        out):
    cp = out["token_2022_multisig_memo_nontransferable"
             "_pausable_cpi_guard_transfer_fee"
             "_default_state_permanent_delegate"
             "_interest_mint_close_authority"
             "_metadata_pointer_token_metadata"
             "_group_pointer_token_group"
             "_transfer_hook_group_member_pointer"
             "_token_group_member"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 903, cp
    assert cp["account_len"] == 200, cp
    assert cp["required_account_len"] == 195, cp
    assert cp["paused_after"] is True, cp
    assert cp["default_state_after"] == 1, cp
    assert cp["permanent_delegate_before"] == cp["holder_account"], cp
    assert cp["permanent_delegate_after"] == cp["multisig_account"], cp
    assert cp["permanent_delegate_decoded"] == cp["multisig_account"], cp
    assert cp["delegated_amount_after"] == 50000, cp
    assert cp["freeze_authority_after"] is None, cp
    assert cp["rate_authority_before"] == cp["multisig_account"], cp
    assert cp["rate_authority_after"] is None, cp
    assert cp["rate_authority_decoded"] is None, cp
    assert cp["mint_close_authority_before"] == cp["multisig_account"], cp
    assert cp["mint_close_authority_after"] == "holder", cp
    assert cp["mint_close_authority_decoded"] == cp["holder_account"], cp
    assert cp["mint_has_supply_error_code"] == 28, cp
    assert cp["pointer_authority_decoded"] == cp["multisig_account"], cp
    assert cp["metadata_address_after"] == "holder", cp
    assert cp["metadata_address_decoded"] == cp["holder_account"], cp
    assert cp["metadata_update_authority_after"] == "multisig", cp
    assert cp["metadata_update_authority_decoded"] == cp["multisig_account"], cp
    assert cp["metadata_name_decoded"] == "Mrd02", cp
    assert cp["metadata_symbol_decoded"] == "MRX", cp
    assert cp["metadata_uri_decoded"] == "02x", cp
    assert cp["group_pointer_authority_before"] == cp["multisig_account"], cp
    assert cp["group_pointer_authority_after"] == "holder", cp
    assert cp["group_pointer_authority_decoded"] == cp["holder_account"], cp
    assert cp["group_address_after"] == "holder", cp
    assert cp["group_address_decoded"] == cp["holder_account"], cp
    assert cp["group_update_authority_before"] == cp["holder_account"], cp
    assert cp["group_update_authority_after"] == "multisig", cp
    assert cp["group_update_authority_decoded"] == cp["multisig_account"], cp
    assert cp["group_mint_decoded"] == cp["mint"], cp
    assert cp["group_size_after"] == 0, cp
    assert cp["group_size_decoded"] == 0, cp
    assert cp["group_max_size_before"] == 10, cp
    assert cp["group_max_size_after"] == 11, cp
    assert cp["group_max_size_decoded"] == 11, cp
    assert cp["transfer_hook_authority_before"] == cp["multisig_account"], cp
    assert cp["transfer_hook_authority_after"] == "holder", cp
    assert cp["transfer_hook_authority_decoded"] == cp["holder_account"], cp
    assert cp["transfer_hook_program_id_before"] is None, cp
    assert cp["transfer_hook_program_id_after"] is None, cp
    assert cp["transfer_hook_program_id_decoded"] is None, cp
    assert cp["group_member_pointer_authority_before"] == cp["multisig_account"], cp
    assert cp["group_member_pointer_authority_after"] == "holder", cp
    assert cp["group_member_pointer_authority_decoded"] == cp["holder_account"], cp
    assert cp["member_address_before"] == cp["mint"], cp
    assert cp["member_address_after"] == "holder", cp
    assert cp["member_address_decoded"] == cp["holder_account"], cp
    assert cp["member_mint_decoded"] is None, cp
    assert cp["member_group_decoded"] is None, cp
    assert cp["member_number_after"] == 0, cp
    assert cp["member_number_decoded"] == 0, cp
    assert cp["initial_rate"] == 500, cp
    assert cp["rate_after"] == 1000, cp
    assert cp["rate_decoded"] == 1000, cp
    assert cp["pre_update_average_rate_decoded"] == 500, cp
    assert cp["memo_dst_after"] is True, cp
    assert cp["guard_src_after"] is True, cp
    assert cp["non_transferable_error_code"] == 37, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["mint_required_error_code"] == 31, cp
    assert cp["fee_mismatch_error_code"] == 32, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["supply_after"] == 988017, cp
    assert cp["src_amount_after"] == 984997, cp
    assert cp["dst_amount_after"] == 3007, cp
    assert cp["fee_dst_amount_after"] == 13, cp
    assert cp["harvested_amount"] == 0, cp
    assert cp["spare_closed"] is True, cp
    assert cp["src_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000f000100000b00010001"), cp
    assert cp["dst_tail_hex"] == (
        "020200080000000000000000000d000000070000001b"
        "0000000f000100000800010001"), cp
    assert [c["label"] for c in cp["cases"]] == [
 'get-account-data-size',
 'reinitialize-mint-close-authority',
 'reinitialize-metadata-and-group-member-pointers',
 'reinitialize-group-pointer-and-transfer-hook',
 'permanent-delegate-correct-fee-frozen-src-by-default',
 'update-metadata-pointer-one-member',
 'update-group-member-pointer-one-member',
 'update-group-max-size-wrong-authority',
 'mint-to-frozen-dst-by-default',
 'permanent-delegate-burn-frozen-src-by-default',
 'update-default-state-wrong-authority',
 'update-default-state-to-initialized',
 'direct-correct-fee-frozen-src-after-default-update',
 'thaw-src',
 'thaw-dst',
 'permanent-delegate-correct-fee-thawed-before-gates',
 'close-mint-wrong-authority',
 'approve-direct-thawed',
 'enable-memo-one-member',
 'enable-memo-two-members',
 'update-pointers-and-transfer-hook-two-members-gated',
 'enable-cpi-guard-src-two-members',
 'close-mint-one-member',
 'permanent-delegate-cpi-correct-fee-gated-and-locked',
 'approve-cpi-while-locked',
 'permanent-delegate-burn-cpi-while-locked',
 'permanent-delegate-burn-direct-while-locked',
 'update-metadata-name-and-group-max-size-while-gated-and-locked',
 'mint-to-gated-dst-while-locked',
 'pause-two-members-while-gated-and-locked',
 'update-interest-rate-wrong-authority-paused-gated-and-locked',
 'mint-to-while-paused-gated-and-locked',
 'permanent-delegate-burn-while-paused-gated-and-locked',
 'update-metadata-symbol-while-paused-gated-and-locked',
 'close-mint-two-members-while-paused-gated-and-locked',
 'update-interest-rate-two-members-while-paused-gated-and-locked',
 'update-metadata-uri-while-paused-gated-and-locked',
 'thaw-spare-while-paused',
 'enable-cpi-guard-spare-while-paused',
 'rotate-metadata-and-group-authorities-to-multisig-while-paused',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'rotate-permanent-delegate-to-multisig',
 'set-transfer-fee-two-members',
 'rotate-interest-rate-authority-to-new-key-while-locked',
 'rotate-mint-close-group-pointer-group-member-and-transfer-hook-authorities-to-holder',
 'close-mint-by-holder-with-supply',
 'pause-again-two-members-while-gated',
 'clear-pause-authority-while-paused',
 'resume-after-pause-clear',
 'freeze-dst-again-stranded-paused',
 'clear-freeze-and-interest-rate-authorities-while-dst-frozen',
 'update-group-max-size-by-multisig-two-members-stranded-paused',
 'update-metadata-by-multisig-two-members-stranded-paused'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 False,
 False,
 False,
 True,
 True,
 True,
 True,
 True,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 False,
 False,], cp
    assert [c["error_kind"] for c in cp["cases"]] == [
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 None,
 None,
 'MissingRequiredSignature',
 'Custom',
 'Custom',
 None,
 None,
 None,
 None,
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 'MissingRequiredSignature',
 'MissingRequiredSignature',], cp
    assert [c["error_code"] for c in cp["cases"]] == [
 None,
 6,
 6,
 6,
 17,
 None,
 None,
 3406457180,
 17,
 17,
 4,
 None,
 17,
 None,
 None,
 37,
 4,
 None,
 None,
 None,
 None,
 None,
 None,
 37,
 45,
 None,
 None,
 None,
 None,
 None,
 4,
 67,
 67,
 None,
 28,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 28,
 None,
 None,
 15,
 None,
 None,
 None,
 None], cp


def check_token_2022_multisig_mnpcgp(out):
    cp = out["token_2022_multisig_memo_nontransferable"
             "_pausable_cpi_guard_permanent_delegate"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 243, cp
    assert cp["account_len"] == 183, cp
    assert cp["required_account_len"] == 178, cp
    assert cp["memo_dst_after"] is False, cp
    assert cp["paused_after"] is True, cp
    assert cp["paused_decoded"] is True, cp
    assert cp["pause_authority_after"] is None, cp
    assert cp["permanent_delegate_after"] == cp["multisig_account"], cp
    assert cp["permanent_delegate_decoded"] == cp["multisig_account"], cp
    assert cp["permanent_delegate_before"] == cp["holder_account"], cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["guard_src_after"] is False, cp
    assert cp["non_transferable_error_code"] == 37, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["insufficient_funds_error_code"] == 1, cp
    assert cp["supply_after"] == 988004, cp
    assert cp["src_amount_after"] == 984997, cp
    assert cp["dst_amount_after"] == 3007, cp
    assert cp["dst_state_after"] == 1, cp
    assert cp["spare_closed"] is True, cp
    assert cp["src_tail_hex"] == "020d000000070000001b0000000b00010000", cp
    assert cp["dst_tail_hex"] == "020d000000070000001b0000000800010000", cp
    assert [c["label"] for c in cp["cases"]] == [
 'get-account-data-size',
 'reinitialize-non-transferable',
 'reinitialize-permanent-delegate',
 'freeze-src-before-gates',
 'permanent-delegate-transfer-frozen-src',
 'thaw-src-before-gates',
 'approve-direct-before-gates',
 'enable-memo-one-member',
 'enable-memo-member-and-nonmember',
 'enable-memo-unsigned-beside-one-member',
 'enable-memo-wrong-authority',
 'enable-memo-two-members',
 'direct-transfer-no-memo-gated',
 'permanent-delegate-transfer-with-memo-gated',
 'cpi-transfer-owner-top-level-memo-gated',
 'enable-cpi-guard-src-one-member',
 'enable-cpi-guard-src-wrong-authority',
 'enable-cpi-guard-src-two-members',
 'permanent-delegate-cpi-transfer-gated-and-locked',
 'cpi-transfer-owner-gated-and-locked-one-member',
 'transfer-plain-gated-and-locked',
 'cpi-transfer-delegate-gated-and-locked',
 'approve-cpi-while-locked',
 'permanent-delegate-burn-cpi-while-locked',
 'revoke-cpi-while-locked',
 'permanent-delegate-burn-direct-while-locked',
 'burn-cpi-owner-while-locked',
 'burn-cpi-owner-insufficient-while-locked',
 'mint-to-gated-dst-while-locked',
 'pause-one-member-while-gated-and-locked',
 'pause-wrong-authority-while-gated-and-locked',
 'pause-two-members-while-gated-and-locked',
 'direct-transfer-no-memo-paused-gated-and-locked',
 'transfer-plain-paused-gated-and-locked',
 'cpi-transfer-owner-paused-gated-and-locked',
 'mint-to-while-paused-gated-and-locked',
 'permanent-delegate-burn-while-paused',
 'burn-cpi-owner-while-paused-and-locked',
 'approve-cpi-while-paused-and-locked',
 'freeze-dst-while-paused-gated-and-locked',
 'permanent-delegate-transfer-into-frozen-dst-paused',
 'thaw-dst-while-paused-gated-and-locked',
 'enable-cpi-guard-spare-while-paused',
 'close-spare-cpi-while-paused-and-locked',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'rotate-permanent-delegate-to-multisig',
 'disable-cpi-guard-src-two-members',
 'pause-again-two-members-while-gated',
 'rotate-pause-authority-two-members-while-paused',
 'clear-pause-authority-while-paused',
 'resume-after-pause-clear',
 'permanent-delegate-transfer-stranded-paused',
 'disable-memo-two-members-stranded-paused'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [
 True,
 False,
 False,
 True,
 False,
 True,
 True,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 True,
 True,
 True,
 False,
 False,
 True,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 False,
 True,
 True,
 True,
 True,
 True,
 True,
 True,
 False,
 False,
 True], cp
    assert [c["error_kind"] for c in cp["cases"]] == [
 None,
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'MissingRequiredSignature',
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 'MissingRequiredSignature',
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 None,
 None,
 'Custom',
 'Custom',
 None,
 'MissingRequiredSignature',
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 'Custom',
 'Custom',
 None], cp
    assert [c["error_code"] for c in cp["cases"]] == [
 None,
 6,
 6,
 None,
 17,
 None,
 None,
 None,
 None,
 None,
 4,
 None,
 37,
 37,
 37,
 None,
 4,
 None,
 37,
 37,
 37,
 37,
 45,
 None,
 None,
 None,
 43,
 1,
 None,
 None,
 4,
 None,
 37,
 37,
 37,
 67,
 67,
 67,
 45,
 None,
 37,
 None,
 None,
 44,
 None,
 None,
 None,
 None,
 None,
 None,
 None,
 15,
 37,
 None], cp
    assert [c["signers"] for c in cp["cases"]] == [[],
 [],
 [],
 ['freeze_key'],
 ['holder'],
 ['freeze_key'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['member_a', 'mallory'],
 ['member_a'],
 ['mallory'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['holder'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['mallory'],
 ['member_a', 'member_b'],
 ['holder'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['delegate'],
 ['member_a', 'member_b'],
 ['holder'],
 ['member_a', 'member_b'],
 ['holder'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['mint_key'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['mint_key'],
 ['holder'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['freeze_key'],
 ['holder'],
 ['freeze_key'],
 ['holder'],
 ['holder'],
 ['holder'],
 ['member_a', 'member_b'],
 ['holder'],
 ['member_a', 'member_b'],
 ['member_b', 'member_c'],
 ['member_a', 'member_b'],
 ['new_key'],
 ['new_key'],
 ['member_b', 'member_c'],
 ['member_b', 'member_c']], cp
    assert [c["via_cpi"] for c in cp["cases"]] == [False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 True,
 True,
 False,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 True,
 True,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False], cp
    assert [c["cpi_max_depth"] for c in cp["cases"]] == [1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 2,
 1,
 1,
 1,
 2,
 2,
 1,
 2,
 2,
 2,
 2,
 1,
 2,
 2,
 1,
 1,
 1,
 1,
 1,
 1,
 2,
 1,
 1,
 2,
 2,
 1,
 1,
 1,
 1,
 2,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1], cp




def check_token_2022_multisig_memo_nontransferable_pausable_cpi_guard_default_state(
        out):
    cp = out["token_2022_multisig_memo_nontransferable"
             "_pausable_cpi_guard_default_state"]
    assert cp["preload"] == "agave genesis --bpf-program", cp
    assert cp["all_agree"] and cp["pre_state_match"], cp
    assert cp["mint_len"] == 212, cp
    assert cp["account_len"] == 183, cp
    assert cp["required_account_len"] == 178, cp
    assert cp["memo_dst_after"] is True, cp
    assert cp["paused_after"] is True, cp
    assert cp["paused_decoded"] is True, cp
    assert cp["pause_authority_after"] is None, cp
    assert cp["mint_paused_error_code"] == 67, cp
    assert cp["guard_src_after"] is True, cp
    assert cp["non_transferable_error_code"] == 37, cp
    assert cp["memo_required_error_code"] == 36, cp
    assert cp["cpi_guard_locked_error_code"] == 42, cp
    assert cp["burn_locked_error_code"] == 43, cp
    assert cp["close_locked_error_code"] == 44, cp
    assert cp["approve_locked_error_code"] == 45, cp
    assert cp["frozen_error_code"] == 17, cp
    assert cp["insufficient_funds_error_code"] == 1, cp
    assert cp["supply_after"] == 998004, cp
    assert cp["src_amount_after"] == 994997, cp
    assert cp["dst_amount_after"] == 3007, cp
    assert cp["dst_state_after"] == 2, cp
    assert cp["spare_closed"] is True, cp
    assert cp["default_state_after"] == 2, cp
    assert cp["default_state_decoded"] == 2, cp
    assert cp["freeze_authority_after"] is None, cp
    assert cp["delegated_amount_after"] == 44997, cp
    assert cp["mint_cannot_freeze_error_code"] == 16, cp
    assert cp["no_authority_error_code"] == 29, cp
    assert cp["src_tail_hex"] == "020d000000070000001b0000000b00010001", cp
    assert cp["dst_tail_hex"] == "020d000000070000001b0000000800010001", cp
    assert [c["label"] for c in cp["cases"]] == ['get-account-data-size',
 'reinitialize-non-transferable',
 'reinitialize-pausable',
 'reinitialize-default-account-state',
 'direct-transfer-frozen-src-by-default',
 'transfer-plain-frozen-src-by-default',
 'cpi-transfer-owner-frozen-src-by-default',
 'mint-to-frozen-dst-by-default',
 'burn-direct-frozen-src-by-default',
 'update-default-state-wrong-authority',
 'update-default-state-to-initialized',
 'direct-transfer-frozen-src-after-default-update',
 'thaw-src',
 'thaw-dst',
 'direct-transfer-thawed-before-gates',
 'approve-direct-thawed',
 'enable-memo-one-member',
 'enable-memo-two-members',
 'direct-transfer-no-memo-gated',
 'enable-cpi-guard-src-two-members',
 'cpi-transfer-owner-gated-and-locked',
 'cpi-transfer-delegate-gated-and-locked',
 'approve-cpi-while-locked',
 'burn-cpi-delegate-while-locked',
 'burn-cpi-owner-while-locked',
 'burn-cpi-owner-insufficient-while-locked',
 'mint-to-gated-dst-while-locked',
 'pause-two-members-while-gated-and-locked',
 'direct-transfer-no-memo-paused-gated-and-locked',
 'mint-to-while-paused-gated-and-locked',
 'burn-direct-while-paused-gated-and-locked',
 'burn-cpi-owner-while-paused-and-locked',
 'approve-cpi-while-paused-and-locked',
 'freeze-dst-while-paused-gated-and-locked',
 'transfer-with-memo-into-frozen-dst-while-paused',
 'update-default-state-back-to-frozen-while-paused',
 'thaw-dst-while-paused-gated-and-locked',
 'thaw-spare-while-paused',
 'enable-cpi-guard-spare-while-paused',
 'close-spare-cpi-while-paused-and-locked',
 'close-spare-direct-while-paused-and-locked',
 'resume-two-members-while-gated-and-locked',
 'freeze-src-while-gated-and-locked',
 'direct-transfer-frozen-src-gated-and-locked',
 'transfer-plain-frozen-src-gated-and-locked',
 'thaw-src-again',
 'pause-again-two-members-while-gated',
 'rotate-pause-authority-two-members-while-paused',
 'clear-pause-authority-while-paused',
 'resume-after-pause-clear',
 'freeze-dst-again-stranded-paused',
 'clear-freeze-authority-while-dst-frozen',
 'thaw-dst-after-freeze-clear',
 'update-default-state-after-freeze-clear'], cp
    assert [c["actual_ok"] for c in cp["cases"]] == [True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 False,
 True,
 False,
 True,
 False,
 True,
 False,
 False,
 False,
 True,
 False,
 False,
 True,
 True,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 True,
 False,
 False,
 True,
 True,
 True,
 True,
 False,
 True,
 True,
 False,
 False], cp
    assert [c["error_kind"] for c in cp["cases"]] == [None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 'Custom',
 None,
 'MissingRequiredSignature',
 None,
 'Custom',
 None,
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 'Custom',
 None,
 None,
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 'Custom',
 None,
 'Custom',
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 None,
 'Custom',
 'Custom',
 None,
 None,
 None,
 None,
 'Custom',
 None,
 None,
 'Custom',
 'Custom'], cp
    assert [c["error_code"] for c in cp["cases"]] == [None,
 6,
 6,
 6,
 17,
 17,
 17,
 17,
 17,
 4,
 None,
 17,
 None,
 None,
 37,
 None,
 None,
 None,
 37,
 None,
 37,
 37,
 45,
 None,
 43,
 1,
 None,
 None,
 37,
 67,
 67,
 67,
 45,
 None,
 37,
 None,
 None,
 None,
 None,
 44,
 None,
 None,
 None,
 17,
 17,
 None,
 None,
 None,
 None,
 15,
 None,
 None,
 16,
 29], cp
    assert [c["signers"] for c in cp["cases"]] == [
 [],
 [],
 [],
 [],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['mint_key'],
 ['member_a', 'member_b'],
 ['mallory'],
 ['freeze_key'],
 ['member_a', 'member_b'],
 ['freeze_key'],
 ['freeze_key'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['delegate'],
 ['member_a', 'member_b'],
 ['delegate'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['mint_key'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['mint_key'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['freeze_key'],
 ['member_a', 'member_b'],
 ['freeze_key'],
 ['freeze_key'],
 ['freeze_key'],
 ['holder'],
 ['holder'],
 ['holder'],
 ['member_a', 'member_b'],
 ['freeze_key'],
 ['member_a', 'member_b'],
 ['member_a', 'member_b'],
 ['freeze_key'],
 ['member_b', 'member_c'],
 ['member_a', 'member_b'],
 ['new_key'],
 ['new_key'],
 ['freeze_key'],
 ['freeze_key'],
 ['freeze_key'],
 ['freeze_key']], cp
    assert [c["via_cpi"] for c in cp["cases"]] == [
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 True,
 True,
 True,
 True,
 True,
 False,
 False,
 False,
 False,
 False,
 True,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 True,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False,
 False], cp
    assert [c["cpi_max_depth"] for c in cp["cases"]] == [
 1,
 1,
 1,
 1,
 1,
 1,
 2,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 2,
 2,
 2,
 2,
 2,
 2,
 1,
 1,
 1,
 1,
 1,
 2,
 2,
 1,
 1,
 1,
 1,
 1,
 1,
 2,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1,
 1], cp



def check_token_2022_multisig_invalid_extension_combination(out):
    iec = out[
        "token_2022_multisig"
        "_invalid_extension_combination"]
    assert (
        iec["preload"] == "agave genesis --bpf-program"
    ), iec
    assert iec["all_agree"] and iec["pre_state_match"], iec
    assert test_validator \
        ._multisig_invalid_extension_combination_leg_ok(
            iec), iec
    assert (
        iec["token_program_id"] ==
        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
    ), iec
    assert (
        iec["multisig_len"] == 355 and
        len(set(iec["members"])) == 3
    ), iec
    assert (
        iec["mint_len"] == 82 and
        iec["account_len"] == 165 and
        iec["spare_lens"] == {
            "spare_a": 299, "spare_b": 347,
            "spare_c": 366, "spare_d": 239,
            "spare_e": 282} and
        iec["spare_types"] == {
            "spare_a": [16], "spare_b": [1, 4],
            "spare_c": [24], "spare_d": [9, 4],
            "spare_e": [10, 25]} and
        iec["invalid_combination_error_code"] == 51
    ), iec
    assert (
        iec["supply_after"] == 961353 and
        iec["src_amount_after"] == 854343 and
        iec["dst_amount_after"] == 107010 and
        iec["mint_authority_after"] == "holder"
    ), iec
    assert (
        [c["label"] for c in iec["cases"]]
        == ['spare-a-initialize-mint2-multisig',
         'spare-a-initialize-mint2-plain-no-freeze',
         'spare-a-initialize-mint-legacy-multisig',
         'spare-a-initialize-mint2-decimals-0',
         'spare-a-initialize-mint2-decimals-9',
         'spare-a-initialize-mint2-decimals-18',
         'spare-b-initialize-mint2-multisig',
         'spare-b-initialize-mint2-plain-no-freeze',
         'spare-b-initialize-mint-legacy-multisig',
         'spare-b-initialize-mint2-decimals-0',
         'spare-b-initialize-mint2-decimals-9',
         'spare-b-initialize-mint2-decimals-18',
         'spare-c-initialize-mint2-multisig',
         'spare-c-initialize-mint2-plain-no-freeze',
         'spare-c-initialize-mint-legacy-multisig',
         'spare-c-initialize-mint2-decimals-0',
         'spare-c-initialize-mint2-decimals-9',
         'spare-c-initialize-mint2-decimals-18',
         'spare-d-initialize-mint2-multisig',
         'spare-d-initialize-mint2-plain-no-freeze',
         'spare-d-initialize-mint-legacy-multisig',
         'spare-d-initialize-mint2-decimals-0',
         'spare-d-initialize-mint2-decimals-9',
         'spare-d-initialize-mint2-decimals-18',
         'spare-e-initialize-mint2-multisig',
         'spare-e-initialize-mint2-plain-no-freeze',
         'spare-e-initialize-mint-legacy-multisig',
         'spare-e-initialize-mint2-decimals-0',
         'spare-e-initialize-mint2-decimals-9',
         'spare-e-initialize-mint2-decimals-18',
         'spare-a-reinitialize-extension',
         'spare-a-initialize-mint2-after-reinitialize',
         'spare-b-reinitialize-extension',
         'spare-b-initialize-mint2-after-reinitialize',
         'spare-c-reinitialize-extension',
         'spare-c-initialize-mint2-after-reinitialize',
         'spare-d-reinitialize-extension',
         'spare-d-initialize-mint2-after-reinitialize',
         'spare-e-reinitialize-extension',
         'spare-e-initialize-mint2-after-reinitialize',
         'mint-to-one-member',
         'mint-to-duplicate-member',
         'mint-to-member-and-nonmember',
         'mint-to-unsigned-beside-one-member',
         'mint-to-wrong-authority',
         'mint-to-two-members',
         'mint-to-checked-wrong-decimals-two-members',
         'transfer-plain-holder',
         'burn-checked-holder',
         'freeze-source',
         'transfer-plain-frozen-holder',
         'thaw-source',
         'rotate-mint-authority-one-member',
         'rotate-mint-authority-two-members']
    ), iec
    assert (
        [c["actual_ok"] for c in iec["cases"]]
        == [False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         False,
         True,
         False,
         True,
         False,
         True,
         False,
         True,
         False,
         True,
         False,
         False,
         False,
         False,
         False,
         False,
         True,
         False,
         True,
         True,
         True,
         False,
         True,
         False,
         True]
    ), iec
    assert (
        [c["error_kind"] for c in iec["cases"]]
        == ['Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         'Custom',
         None,
         'Custom',
         None,
         'Custom',
         None,
         'Custom',
         None,
         'Custom',
         None,
         'Custom',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'MissingRequiredSignature',
         'Custom',
         None,
         'Custom',
         None,
         None,
         None,
         'Custom',
         None,
         'MissingRequiredSignature',
         None]
    ), iec
    assert (
        [c["error_code"] for c in iec["cases"]]
        == [51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         51,
         None,
         51,
         None,
         51,
         None,
         51,
         None,
         51,
         None,
         51,
         None,
         None,
         None,
         None,
         4,
         None,
         18,
         None,
         None,
         None,
         17,
         None,
         None,
         None]
    ), iec
    assert all(
        c["unchanged"] for c in iec["cases"]
        if not c["actual_ok"]), iec

SECTION_CHECKS = {
    "lifecycle": check_lifecycle,
    "memo": check_memo,
    "token": check_token,
    "associated_token": check_associated_token,
    "token_2022": check_token_2022,
    "associated_token_2022": check_associated_token_2022,
    "associated_token_recover_nested": check_associated_token_recover_nested,
    "associated_token_recover_nested_2022": check_associated_token_recover_nested_2022,
    "associated_token_recover_nested_2022_extension":
        check_associated_token_recover_nested_2022_extension,
    "associated_token_recover_nested_2022_withheld":
        check_associated_token_recover_nested_2022_withheld,
    "associated_token_recover_nested_destination":
        check_associated_token_recover_nested_destination,
    "associated_token_recover_nested_destination_2022":
        check_associated_token_recover_nested_destination_2022,
    "token_multisig": check_token_multisig,
    "token_2022_multisig": check_token_2022_multisig,
    "token_multisig_authority": check_token_multisig_authority,
    "token_2022_multisig_authority": check_token_2022_multisig_authority,
    "token_multisig_delegate_close": check_token_multisig_delegate_close,
    "token_2022_multisig_delegate_close": check_token_2022_multisig_delegate_close,
    "token_multisig_owner_delegate": check_token_multisig_owner_delegate,
    "token_2022_multisig_owner_delegate": check_token_2022_multisig_owner_delegate,
    "token_multisig_set_authority": check_token_multisig_set_authority,
    "token_2022_multisig_set_authority": check_token_2022_multisig_set_authority,
    "token_multisig_checked_burn": check_token_multisig_checked_burn,
    "token_2022_multisig_checked_burn": check_token_2022_multisig_checked_burn,
    "token_multisig_data_shapes": check_token_multisig_data_shapes,
    "token_2022_multisig_data_shapes": check_token_2022_multisig_data_shapes,
    "token_2022_multisig_extensions": check_token_2022_multisig_extensions,
    "token_2022_multisig_default_state":
        check_token_2022_multisig_default_state,
    "token_2022_multisig_nontransferable_interest":
        check_token_2022_multisig_nontransferable_interest,
    "token_2022_multisig_metadata_pointer":
        check_token_2022_multisig_metadata_pointer,
    "token_2022_multisig_metadata_emit":
        check_token_2022_multisig_metadata_emit,
    "token_2022_multisig_memo_cpi_guard":
        check_token_2022_multisig_memo_cpi_guard,
    "token_2022_multisig_cpi_guard_freeze_close":
        check_token_2022_multisig_cpi_guard_freeze_close,
    "token_2022_memo_destination":
        check_token_2022_memo_destination,
    "token_2022_multisig_memo_transfer_fee":
        check_token_2022_multisig_memo_transfer_fee,
    "token_2022_multisig_memo_delegate_recover_nested":
        check_token_2022_multisig_memo_delegate_recover_nested,
    "token_2022_multisig_group_member":
        check_token_2022_multisig_group_member,
    "token_2022_multisig_group_member_init":
        check_token_2022_multisig_group_member_init,
    "token_2022_multisig_transfer_fee_lifecycle":
        check_token_2022_multisig_transfer_fee_lifecycle,
    "token_2022_multisig_extension_authority_rotation":
        check_token_2022_multisig_extension_authority_rotation,
    "token_multisig_mint_authority_rotation":
        check_token_multisig_mint_authority_rotation,
    "token_2022_multisig_mint_authority_rotation":
        check_token_2022_multisig_mint_authority_rotation,
    "token_multisig_clear_owner":
        check_token_multisig_clear_owner,
    "token_2022_multisig_clear_owner":
        check_token_2022_multisig_clear_owner,
    "token_multisig_clear_freeze_close":
        check_token_multisig_clear_freeze_close,
    "token_2022_multisig_clear_freeze_close":
        check_token_2022_multisig_clear_freeze_close,
    "token_2022_multisig_pausable":
        check_token_2022_multisig_pausable,
    "token_2022_multisig_pausable_transfer_fee":
        check_token_2022_multisig_pausable_transfer_fee,
    "token_2022_multisig_memo_default_state":
        check_token_2022_multisig_memo_default_state,
    "token_2022_multisig_pausable_authority":
        check_token_2022_multisig_pausable_authority,
    "token_2022_multisig_pausable_default_state":
        check_token_2022_multisig_pausable_default_state,
    "token_2022_multisig_cpi_guard_helper":
        check_token_2022_multisig_cpi_guard_helper,
    "token_2022_multisig_cpi_guard_ops":
        check_token_2022_multisig_cpi_guard_ops,
    "token_2022_multisig_cpi_guard_revoke":
        check_token_2022_multisig_cpi_guard_revoke,
    "token_2022_multisig_cpi_guard_permanent_delegate":
        check_token_2022_multisig_cpi_guard_permanent_delegate,
    "token_2022_multisig_scaled_ui_amount":
        check_token_2022_multisig_scaled_ui_amount,
    "token_2022_multisig_confidential_transfer":
        check_token_2022_multisig_confidential_transfer,
    "token_2022_multisig_confidential_fee_mint_burn":
        check_token_2022_multisig_confidential_fee_mint_burn,
    "token_2022_multisig_confidential_account":
        check_token_2022_multisig_confidential_account,
    "token_2022_multisig_confidential_credits":
        check_token_2022_multisig_confidential_credits,
    "token_2022_multisig_confidential_send":
        check_token_2022_multisig_confidential_send,
    "token_2022_multisig_invalid_extension_combination":
        check_token_2022_multisig_invalid_extension_combination,
    "token_2022_multisig_scaled_ui_amount_schedule":
        check_token_2022_multisig_scaled_ui_amount_schedule,
    "token_2022_multisig_scaled_ui_amount_transfer_fee":
        check_token_2022_multisig_scaled_ui_amount_transfer_fee,
    "token_2022_multisig_interest_scaled_ui_amount":
        check_token_2022_multisig_interest_scaled_ui_amount,
    "token_2022_multisig_pausable_scaled_ui_amount":
        check_token_2022_multisig_pausable_scaled_ui_amount,
    "token_2022_multisig_nontransferable_scaled_ui_amount":
        check_token_2022_multisig_nontransferable_scaled_ui_amount,
    "token_2022_multisig_default_state_scaled_ui_amount":
        check_token_2022_multisig_default_state_scaled_ui_amount,
    "token_2022_multisig_memo_scaled_ui_amount":
        check_token_2022_multisig_memo_scaled_ui_amount,
    "token_2022_multisig_interest_default_state":
        check_token_2022_multisig_interest_default_state,
    "token_2022_multisig_nontransferable_transfer_fee":
        check_token_2022_multisig_nontransferable_transfer_fee,
    "token_2022_multisig_pausable_interest":
        check_token_2022_multisig_pausable_interest,
    "token_2022_multisig_interest_transfer_fee":
        check_token_2022_multisig_interest_transfer_fee,
    "token_2022_multisig_cpi_guard_scaled_ui_amount":
        check_token_2022_multisig_cpi_guard_scaled_ui_amount,
    "token_2022_multisig_cpi_guard_transfer_fee":
        check_token_2022_multisig_cpi_guard_transfer_fee,
    "token_2022_multisig_cpi_guard_pausable":
        check_token_2022_multisig_cpi_guard_pausable,
    "token_2022_multisig_memo_pausable_cpi_guard":
        check_token_2022_multisig_memo_pausable_cpi_guard,
    "token_2022_multisig_memo_nontransferable_cpi_guard":
        check_token_2022_multisig_memo_nontransferable_cpi_guard,
    "token_2022_multisig_memo_nontransferable_pausable_cpi_guard":
        check_token_2022_multisig_memo_nontransferable_pausable_cpi_guard,
    "token_2022_multisig_memo_nontransferable_pausable_cpi_guard_default_state":
        check_token_2022_multisig_memo_nontransferable_pausable_cpi_guard_default_state,
    "token_2022_multisig_memo_pausable_cpi_guard_transfer_fee":
        check_token_2022_multisig_memo_pausable_cpi_guard_transfer_fee,
    "token_2022_multisig_memo_nontransferable_pausable_cpi_guard_transfer_fee":
        check_token_2022_multisig_memo_nontransferable_pausable_cpi_guard_transfer_fee,
    "token_2022_multisig_memo_nontransferable_pausable_cpi_guard_transfer_fee_default_state":
        check_token_2022_multisig_mnpcfd,
    "token_2022_multisig_memo_nontransferable_pausable_cpi_guard_permanent_delegate":
        check_token_2022_multisig_mnpcgp,
    "token_2022_multisig_memo_nontransferable_pausable_cpi_guard_transfer_fee_default_state_permanent_delegate":
        check_token_2022_multisig_mnpcfdp,
    "token_2022_multisig_memo_nontransferable"
    "_pausable_cpi_guard_interest":
        check_token_2022_multisig_mnpci,
    "token_2022_multisig_memo_nontransferable_pausable_cpi_guard_transfer_fee_default_state_permanent_delegate_scaled_ui_amount":
        check_token_2022_multisig_mnpcfdps,
    "token_2022_multisig_memo_nontransferable_pausable_cpi_guard_interest_permanent_delegate":
        check_token_2022_multisig_mnpcig,
    "token_2022_multisig_memo_nontransferable_pausable_cpi_guard_transfer_fee_default_state_permanent_delegate_scaled_ui_amount_mint_close_authority":
        check_token_2022_multisig_mnpcfdpsc,
    "token_2022_multisig_memo_nontransferable_pausable_cpi_guard_transfer_fee_default_state_permanent_delegate_interest_mint_close_authority":
        check_token_2022_multisig_mnpcfdpic,
    "token_2022_multisig_memo_nontransferable_pausable_cpi_guard_transfer_fee_default_state_permanent_delegate_scaled_ui_amount_mint_close_authority_metadata_pointer_token_metadata":
        check_token_2022_multisig_mnpcfdpscm,
    "token_2022_multisig_memo_nontransferable_pausable_cpi_guard_transfer_fee_default_state_permanent_delegate_interest_mint_close_authority_metadata_pointer_token_metadata":
        check_token_2022_multisig_mnpcfdpicm,
    "token_2022_multisig_memo_nontransferable_pausable_cpi_guard_transfer_fee_default_state_permanent_delegate_scaled_ui_amount_mint_close_authority_metadata_pointer_token_metadata_group_pointer_token_group":
        check_token_2022_multisig_mnpcfdpscmg,
    "token_2022_multisig_memo_nontransferable_pausable_cpi_guard_transfer_fee_default_state_permanent_delegate_interest_mint_close_authority_metadata_pointer_token_metadata_group_pointer_token_group":
        check_token_2022_multisig_mnpcfdpicmg,
    "token_2022_multisig_memo_nontransferable_pausable_cpi_guard_transfer_fee_default_state_permanent_delegate_scaled_ui_amount_mint_close_authority_metadata_pointer_token_metadata_group_pointer_token_group_transfer_hook_group_member_pointer_token_group_member":
        check_token_2022_multisig_mnpcfdpscmgthgm,
    "token_2022_multisig_memo_nontransferable_pausable_cpi_guard_transfer_fee_default_state_permanent_delegate_interest_mint_close_authority_metadata_pointer_token_metadata_group_pointer_token_group_transfer_hook_group_member_pointer_token_group_member":
        check_token_2022_multisig_mnpcfdpicmgthgm,
    "token_2022_multisig_nontransferable_pausable":
        check_token_2022_multisig_nontransferable_pausable,
    "token_2022_multisig_nontransferable_cpi_guard":
        check_token_2022_multisig_nontransferable_cpi_guard,
    "token_2022_multisig_cpi_guard_default_state":
        check_token_2022_multisig_cpi_guard_default_state,
    "token_2022_multisig_memo_transfer_cpi_guard":
        check_token_2022_multisig_memo_transfer_cpi_guard,
    "token_2022_multisig_nontransferable_default_state":
        check_token_2022_multisig_nontransferable_default_state,
    "token_2022_multisig_memo_pausable":
        check_token_2022_multisig_memo_pausable,
    "token_2022_multisig_memo_nontransferable":
        check_token_2022_multisig_memo_nontransferable,
    "token_2022_multisig_memo_interest":
        check_token_2022_multisig_memo_interest,
    "token_2022_multisig_interest_cpi_guard":
        check_token_2022_multisig_interest_cpi_guard,
    "token_2022_multisig_memo_pausable_nontransferable":
        check_token_2022_multisig_memo_pausable_nontransferable,
    "token_2022_multisig_nontransferable_pausable"
    "_cpi_guard":
        check_token_2022_multisig_nontransferable_pausable_cpi_guard,
    "address_lookup_table": check_address_lookup_table,
    "address_lookup_table_close_cap": check_address_lookup_table_close_cap,
    "v0_lookup_table": check_v0_lookup_table,
    "v0_lookup_table_deactivate_close":
        check_v0_lookup_table_deactivate_close,
}


def check_legs(out, expected):
    """Header + sections for exactly `expected` legs."""
    check_header(out)
    assert list(out["legs_run"]) == list(expected), (
        out["legs_run"], list(expected))
    for leg in expected:
        check = SECTION_CHECKS.get(leg)
        if check is not None:
            check(out)


def check_union(outputs):
    """Shard outputs must partition the full registry."""
    seen = []
    merged = {}
    for out in outputs:
        check_header(out)
        legs = list(out["legs_run"])
        unknown = [leg for leg in legs if leg not in LEG_NAMES]
        assert not unknown, unknown
        seen.extend(legs)
        for leg in legs:
            assert leg in out, f"legs_run names {leg} but no result"
            merged[leg] = out[leg]
        if "lifecycle" in legs:
            merged["receipt"] = out["receipt"]
            merged["slot"] = out["slot"]
    dupes = sorted({leg for leg in seen if seen.count(leg) > 1})
    assert not dupes, f"legs run by more than one shard: {dupes}"
    missing = [leg for leg in LEG_NAMES if leg not in seen]
    assert not missing, f"legs dropped by sharding: {missing}"
    merged["backend"] = "agave"
    merged["sbpf_version"] = 3
    merged["legs_run"] = list(LEG_NAMES)
    check_legs(merged, LEG_NAMES)
    return merged


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legs",
                        help="comma list the shard was asked to run")
    parser.add_argument("--union", action="store_true",
                        help="inputs are shard outputs; assert they "
                             "partition the full leg registry")
    parser.add_argument("files", nargs="+")
    args = parser.parse_args(argv)
    outputs = [json.loads(pathlib.Path(f).read_text())
               for f in args.files]
    if args.union:
        if args.legs:
            parser.error("--legs and --union are exclusive")
        merged = check_union(outputs)
        print(f"validator union ok: {len(outputs)} shards, "
              f"{len(merged['legs_run'])} legs, "
              f"slot {merged.get('slot')}")
        return 0
    if len(outputs) != 1 or not args.legs:
        parser.error("shard mode needs --legs and one file")
    expected = test_validator.parse_leg_filter(args.legs)
    check_legs(outputs[0], expected)
    print(f"validator shard ok: {', '.join(expected)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
