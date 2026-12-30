import base64
import hashlib
import json
import os
import struct
import sys
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "proof"))
import behavior
import chain
import memo_bridge
import test_validator


class Ed25519Test(unittest.TestCase):
    def test_rfc8032_vector(self):
        seed = bytes.fromhex(
            "9d61b19deffd5a60ba844af492ec2cc4"
            "4449c5697b326919703bac031cae7f60")
        self.assertEqual(
            test_validator.ed25519_public_key(seed).hex(),
            "d75a980182b10ab7d54bfed3c964073a"
            "0ee172f3daa62325af021a68f707511a")
        self.assertEqual(
            test_validator.ed25519_sign(seed, b"").hex(),
            "e5564300c360ac729086e2cc806e828a"
            "84877f1eb8e5d974d873e06522490155"
            "5fb8821590a33bacc61e39701cf9b46b"
            "d25bf5f0595bbe24655141438e7a100b")

class TransactionShapeTest(unittest.TestCase):
    def test_legacy_tx_layout(self):
        payer = test_validator.Keypair(bytes([1]) * 32)
        channel = test_validator.Keypair(bytes([2]) * 32)
        program = bytes([7]) * 32
        tx = test_validator.build_transaction(
            payer, [payer, channel],
            [(chain.b58decode(test_validator.SYSTEM_PROGRAM),
              [(payer.pubkey, True, True),
               (channel.pubkey, True, True)],
              struct.pack("<IQQ", 0, 1000, 89) + program)],
            bytes(32))
        # compact-u16 sig count, 2 sigs, header 2/0/1
        self.assertEqual(tx[0], 2)
        self.assertEqual(tx[1 + 128:1 + 128 + 3], bytes([2, 0, 1]))
        self.assertEqual(
            test_validator.ed25519_public_key(payer.seed),
            payer.pubkey)

    def test_upgraded_variant_one_byte(self):
        elf = (Path(__file__).resolve().parent.parent / "proof"
               / "settlement-program" / "deploy"
               / "meridian_settlement.so").read_bytes()
        variant = test_validator.upgraded_variant(elf)
        self.assertEqual(len(variant), len(elf))
        self.assertEqual(
            sum(a != b for a, b in zip(elf, variant, strict=True)), 1)

    def test_set_authority_shape(self):
        program = test_validator.Keypair(bytes([3]) * 32)
        current = test_validator.Keypair(bytes([4]) * 32)
        new = test_validator.Keypair(bytes([5]) * 32)
        _pid, accounts, data = \
            test_validator.set_authority_instruction(
                program, current.pubkey, new.pubkey)
        # New authority is an account reference, data is the
        # bare variant; omitting the account is immutability.
        self.assertEqual(data, struct.pack("<I", 4))
        self.assertEqual([a[0] for a in accounts[1:]],
                         [current.pubkey, new.pubkey])
        _pid, accounts, data = \
            test_validator.set_authority_instruction(
                program, current.pubkey, None)
        self.assertEqual(len(accounts), 2)

    def test_loader_completion_shapes(self):
        program = test_validator.Keypair(bytes([3]) * 32)
        current = test_validator.Keypair(bytes([4]) * 32)
        new = test_validator.Keypair(bytes([5]) * 32)
        _pid, accounts, data = \
            test_validator.set_authority_checked_instruction(
                program, current.pubkey, new.pubkey)
        self.assertEqual(data, struct.pack("<I", 7))
        self.assertEqual(accounts[1], (current.pubkey, True,
                                       False))
        self.assertEqual(accounts[2], (new.pubkey, True, False))
        _pid, accounts, _data = \
            test_validator.set_authority_checked_instruction(
                program, current.pubkey, new.pubkey,
                new_signer=False)
        self.assertEqual(accounts[2], (new.pubkey, False,
                                       False))
        _pid, accounts, data = \
            test_validator.extend_program_instruction(
                program, current.pubkey, 10240)
        self.assertEqual(data, struct.pack("<II", 6, 10240))
        self.assertEqual(len(accounts), 4)
        self.assertEqual(accounts[3], (current.pubkey, True,
                                       True))
        buffer_acct = bytes([9]) * 32
        _pid, accounts, data = \
            test_validator.close_instruction(
                buffer_acct, current.pubkey, new.pubkey)
        self.assertEqual(data, struct.pack("<I", 5))
        self.assertEqual(len(accounts), 3)
        _pid, accounts, _data = \
            test_validator.close_instruction(
                buffer_acct, current.pubkey, new.pubkey,
                program_kp=program)
        self.assertEqual(len(accounts), 4)
        self.assertEqual(accounts[3][0], program.pubkey)

    def test_parse_tx_evidence(self):
        ev = test_validator.parse_tx_evidence({
            "slot": 123,
            "meta": {"fee": 5000, "computeUnitsConsumed": 1346,
                     "err": None,
                     "logMessages": ["a", "b", "c", "d"]}})
        self.assertTrue(ev["available"])
        self.assertEqual(ev["slot"], 123)
        self.assertEqual(ev["fee"], 5000)
        self.assertEqual(ev["compute_units"], 1346)
        self.assertEqual(ev["log_tail"], ["b", "c", "d"])
        missing = test_validator.parse_tx_evidence(None)
        self.assertFalse(missing["available"])
        self.assertIsNone(missing["compute_units"])

    def test_memo_fixture_is_pinned_deployed_bytes(self):
        elf = test_validator.MEMO_FIXTURE.read_bytes()
        self.assertEqual(len(elf), 74800)
        self.assertEqual(hashlib.sha256(elf).hexdigest(),
                         memo_bridge.MEMO_ELF_SHA256)
        # sBPF v0: why the leg preloads instead of deploying
        # through the upgradeable loader.
        self.assertEqual(elf[0x30], 0)

    def test_memo_cases_match_model_expectations(self):
        payer = test_validator.Keypair(bytes([6]) * 32)
        cases = test_validator.memo_cases(
            payer.pubkey, bytes([9]) * 32)
        self.assertEqual(
            [c[0] for c in cases],
            ["valid-signer", "valid-multibyte-signer",
             "invalid-overlong-signer",
             "invalid-surrogate-signer", "unsigned-account",
             "unsigned-second", "zero-accounts-valid",
             "zero-accounts-invalid"])
        for _label, signers, accounts, data in cases:
            # The model's signer view must be the account list
            # actually sent, or the comparison is meaningless.
            self.assertEqual(
                [a[1] for a in accounts], list(signers))
            model = memo_bridge.memo_model_full(signers, data)
            self.assertEqual(
                model["ok"],
                all(signers)
                and memo_bridge.valid_utf8(data))

    def test_instruction_error_kind(self):
        self.assertIsNone(
            test_validator.instruction_error_kind(None))
        self.assertEqual(
            test_validator.instruction_error_kind(
                {"InstructionError":
                 [0, "MissingRequiredSignature"]}),
            "MissingRequiredSignature")
        self.assertEqual(
            test_validator.instruction_error_kind(
                {"InstructionError":
                 [1, {"Custom": 42}]}),
            "Custom")
        self.assertIsNone(
            test_validator.instruction_error_code(None))
        self.assertIsNone(
            test_validator.instruction_error_code(
                {"InstructionError":
                 [0, "MissingRequiredSignature"]}))
        self.assertEqual(
            test_validator.instruction_error_code(
                {"InstructionError": [1, {"Custom": 12}]}),
            12)

    def test_token_and_ata_fixtures_are_pinned_deployed_bytes(self):
        # Pins are the hashes in the checked-in receipts
        # (spl-token-2026-12-23,
        # spl-token-2022-2026-12-26-behavior,
        # associated-token-2026-12-24); every ELF is sBPF v0,
        # which is why the legs preload instead of deploying
        # through the upgradeable loader.
        for fixture, pin, size in (
                (test_validator.TOKEN_FIXTURE,
                 test_validator.TOKEN_ELF_SHA256, 108600),
                (test_validator.TOKEN_2022_FIXTURE,
                 test_validator.TOKEN_2022_ELF_SHA256, 1382016),
                (test_validator.ATA_FIXTURE,
                 test_validator.ATA_ELF_SHA256, 105032)):
            elf = fixture.read_bytes()
            self.assertEqual(len(elf), size)
            self.assertEqual(hashlib.sha256(elf).hexdigest(), pin)
            self.assertEqual(elf[0x30], 0)
        self.assertEqual(
            [p[0] for p in test_validator.PRELOADED_PROGRAMS],
            ["memo", "spl-token", "spl-token-2022",
             "associated-token", "address-lookup-table"])
        self.assertEqual(
            [p[1] for p in test_validator.PRELOADED_PROGRAMS],
            [memo_bridge.MEMO_PROGRAM_ID,
             behavior.TOKEN_PROGRAM_ID,
             behavior.TOKEN_2022_PROGRAM_ID,
             test_validator.ATA_PROGRAM_ID,
             test_validator.LOOKUP_TABLE_PROGRAM_ID])
        self.assertEqual(test_validator.fixture_pin_mismatches(),
                         [])
        # The Token-2022 pin is the checked-in receipt's pin,
        # not a copy that can drift from it.
        receipt = json.loads((
            Path(__file__).resolve().parent.parent / "proof"
            / "receipts"
            / "spl-token-2022-2026-12-26-behavior.json"
        ).read_text())
        self.assertEqual(receipt["program_id"],
                         behavior.TOKEN_2022_PROGRAM_ID)
        self.assertEqual(
            receipt["program"]["bytecode_sha256"],
            test_validator.TOKEN_2022_ELF_SHA256)
        self.assertEqual(receipt["program"]["bytecode_len"],
                         1382016)


    def test_lookup_table_fixture_is_pinned_deployed_bytes(self):
        # Pin is the hash in the checked-in receipt
        # (address-lookup-table-2026-12-26), whose program
        # sits under the upgradeable loader with no upgrade
        # authority; the ELF is sBPF v0, which is why the
        # leg preloads instead of deploying through the
        # upgradeable loader.
        elf = test_validator.LOOKUP_TABLE_FIXTURE.read_bytes()
        self.assertEqual(len(elf), 170144)
        self.assertEqual(
            hashlib.sha256(elf).hexdigest(),
            test_validator.LOOKUP_TABLE_ELF_SHA256)
        self.assertEqual(elf[0x30], 0)
        receipt = json.loads((
            Path(__file__).resolve().parent.parent / "proof"
            / "receipts"
            / "address-lookup-table-2026-12-26.json"
        ).read_text())
        self.assertEqual(
            receipt["program_id"],
            test_validator.LOOKUP_TABLE_PROGRAM_ID)
        self.assertEqual(
            receipt["program"]["bytecode_sha256"],
            test_validator.LOOKUP_TABLE_ELF_SHA256)
        self.assertEqual(receipt["program"]["bytecode_len"],
                         170144)
        self.assertIsNone(
            receipt["program"]["upgrade_authority"])

    def test_lookup_table_address_and_layout(self):
        authority = bytes([11]) * 32
        address, bump = test_validator.lookup_table_address(
            authority, 12345)
        # chain.find_program_address is the independent
        # derivation the receipt metadata leg uses.
        expected, expected_bump = chain.find_program_address(
            [authority, struct.pack("<Q", 12345)],
            test_validator.LOOKUP_TABLE_PROGRAM_ID)
        self.assertEqual(chain.b58encode(address), expected)
        self.assertEqual(bump, expected_bump)
        self.assertFalse(chain.is_on_curve(address))
        # The recent slot is a seed: another slot, another
        # table for the same authority.
        other, _bump = test_validator.lookup_table_address(
            authority, 12346)
        self.assertNotEqual(address, other)
        x, y = bytes([21]) * 32, bytes([22]) * 32
        state = {"exists": True, "authority": authority,
                 "addresses": (x, y),
                 "deactivation_slot":
                     test_validator
                     .LOOKUP_TABLE_NEVER_DEACTIVATED,
                 "last_extended_slot": 999,
                 "last_extended_slot_start_index": 0}
        raw = test_validator.lookup_table_bytes(state)
        self.assertEqual(len(raw), 56 + 64)
        self.assertEqual(struct.unpack_from("<I", raw, 0),
                         (1,))
        self.assertEqual(
            struct.unpack_from("<Q", raw, 4),
            (test_validator.LOOKUP_TABLE_NEVER_DEACTIVATED,))
        self.assertEqual(struct.unpack_from("<Q", raw, 12),
                         (999,))
        self.assertEqual(raw[20], 0)
        self.assertEqual(raw[21], 1)
        self.assertEqual(raw[22:54], authority)
        self.assertEqual(raw[54:56], bytes(2))
        self.assertEqual(raw[56:], x + y)
        decoded = test_validator.lookup_table_decode(raw)
        self.assertEqual(decoded["authority"],
                         chain.b58encode(authority))
        self.assertEqual(decoded["addresses"],
                         [chain.b58encode(x),
                          chain.b58encode(y)])
        self.assertEqual(decoded["last_extended_slot"], 999)
        # Frozen: authority tag 0 and the authority bytes
        # zeroed, not left behind.
        frozen = test_validator.lookup_table_bytes(
            {**state, "authority": None})
        self.assertEqual(frozen[21], 0)
        self.assertEqual(frozen[22:54], bytes(32))
        self.assertIsNone(
            test_validator.lookup_table_decode(frozen)
            ["authority"])
        self.assertIsNone(test_validator.lookup_table_bytes(
            test_validator.lookup_table_absent_state()))
        with self.assertRaises(ValueError):
            test_validator.lookup_table_decode(bytes(55))
        with self.assertRaises(ValueError):
            test_validator.lookup_table_decode(
                bytes(56 + 16))

    def test_lookup_table_cases_model_sequence(self):
        payer = test_validator.Keypair(bytes([6]) * 32)
        mallory = test_validator.Keypair(bytes([7]) * 32)
        rows, tables, addresses = \
            test_validator.lookup_table_cases(
                payer.pubkey, mallory.pubkey, 1000)
        self.assertEqual(len(rows), 27)
        self.assertEqual(
            [r["name"] for r in rows],
            ["create_wrong_bump", "create", "create_again",
             "extend_wrong_authority", "extend_empty",
             "extend_without_payer_accounts", "extend_xy",
             "extend_duplicate_x", "close_before_deactivate",
             "close_wrong_authority",
             "deactivate_wrong_authority", "deactivate",
             "deactivate_again", "extend_after_deactivate",
             "freeze_after_deactivate",
             "close_immediately_after_deactivate",
             "create_future_slot",
             "create_b_unsigned_authority",
             "extend_b_unsigned_authority", "extend_b_xy",
             "freeze_b_wrong_authority",
             "freeze_b_unsigned_authority", "freeze_b",
             "freeze_b_again", "extend_frozen_b",
             "deactivate_frozen_b", "close_frozen_b"])
        # Drive the model at dummy increasing execution
        # slots; outcomes and error kinds are the model's,
        # stated here so a model edit cannot quietly move
        # the expectation the validator leg checks against.
        states = {role: test_validator
                  .lookup_table_absent_state()
                  for role in tables}
        outcomes = []
        for i, row in enumerate(rows):
            before = test_validator.lookup_table_bytes(
                states[row["table"]])
            model = test_validator.lookup_table_apply(
                states[row["table"]],
                execution_slot=1010 + 3 * i, **row["model"])
            states[row["table"]] = model["state"]
            outcomes.append((model["ok"],
                             model["error_kind"],
                             model["cpi_depth"]))
            if not model["ok"]:
                # A refusal never moves the modeled bytes.
                self.assertEqual(
                    test_validator.lookup_table_bytes(
                        model["state"]), before, row["name"])
        self.assertEqual(
            outcomes,
            [(False, "Custom", 1),
             (True, None, 2),
             (True, None, 1),
             (False, "IncorrectAuthority", 1),
             (False, "InvalidInstructionData", 1),
             (False, "NotEnoughAccountKeys", 1),
             (True, None, 2),
             (True, None, 2),
             (False, "InvalidArgument", 1),
             (False, "IncorrectAuthority", 1),
             (False, "IncorrectAuthority", 1),
             (True, None, 1),
             (False, "InvalidArgument", 1),
             (False, "InvalidArgument", 1),
             (False, "InvalidArgument", 1),
             (False, "InvalidArgument", 1),
             (False, "InvalidInstructionData", 1),
             (True, None, 2),
             (False, "MissingRequiredSignature", 1),
             (True, None, 2),
             (False, "IncorrectAuthority", 1),
             (False, "MissingRequiredSignature", 1),
             (True, None, 1),
             (False, "Immutable", 1),
             (False, "Immutable", 1),
             (False, "Immutable", 1),
             (False, "Immutable", 1)])
        # Table A ends deactivated with the duplicate x
        # appended verbatim; table B ends frozen; the
        # future-slot table never existed.
        final_a = test_validator.lookup_table_decode(
            test_validator.lookup_table_bytes(
                states["table_a"]))
        self.assertEqual(
            final_a["addresses"],
            [chain.b58encode(addresses[name])
             for name in ("x", "y", "x")])
        self.assertEqual(
            final_a["last_extended_slot_start_index"], 2)
        self.assertNotEqual(
            final_a["deactivation_slot"],
            test_validator.LOOKUP_TABLE_NEVER_DEACTIVATED)
        final_b = test_validator.lookup_table_decode(
            test_validator.lookup_table_bytes(
                states["table_b"]))
        self.assertIsNone(final_b["authority"])
        self.assertEqual(len(final_b["addresses"]), 2)
        self.assertFalse(states["table_future"]["exists"])
        # Instruction discriminators: create 0, freeze 1,
        # extend 2, deactivate 3, close 4.
        self.assertEqual(
            [struct.unpack_from("<I", r["data"], 0)[0]
             for r in rows],
            [0, 0, 0, 2, 2, 2, 2, 2, 4, 4, 3, 3, 3, 2, 1, 4,
             0, 0, 2, 2, 1, 1, 1, 1, 2, 3, 4])


    def test_lookup_table_wrong_bump_error_split(self):
        # A wrong bump is not one error: seeds hashing
        # on-curve fail derivation (the program's custom
        # error 1), seeds hashing off-curve to another
        # address fail the table-address check
        # (InvalidArgument). Both branches occur for real
        # authority/slot pairs, so the model computes the
        # candidate instead of naming one kind.
        authority = bytes([11]) * 32
        kinds = {}
        for recent_slot in range(2000, 2100):
            address, bump = \
                test_validator.lookup_table_address(
                    authority, recent_slot)
            model = test_validator.lookup_table_apply(
                test_validator.lookup_table_absent_state(),
                "create", authority, True,
                execution_slot=recent_slot + 10,
                recent_slot=recent_slot,
                bump=(bump + 1) % 256,
                table_address=address)
            self.assertFalse(model["ok"])
            self.assertFalse(model["state"]["exists"])
            kinds.setdefault(model["error_kind"], recent_slot)
            if len(kinds) == 2:
                break
        self.assertEqual(set(kinds),
                         {"Custom", "InvalidArgument"})

    def test_lookup_table_close_cap_cases_model_sequence(self):
        payer = test_validator.Keypair(bytes([6]) * 32)
        mallory = test_validator.Keypair(bytes([7]) * 32)
        setup_rows, _table, cooldown_addresses = \
            test_validator.lookup_table_cooldown_setup_cases(
                payer.pubkey, 1000)
        rows, tables, cap_addresses = \
            test_validator.lookup_table_close_cap_cases(
                payer.pubkey, mallory.pubkey, 1000, 2000)
        self.assertEqual(len(setup_rows) + len(rows), 22)
        # Same authority and recent slot would derive the
        # same PDA for both tables.
        with self.assertRaises(ValueError):
            test_validator.lookup_table_close_cap_cases(
                payer.pubkey, mallory.pubkey, 1000, 1000)
        # Extend batches: 30 is the largest a 1232-byte
        # transaction carries with these accounts.
        self.assertEqual(
            [len(r["model"]["addresses"]) for r in rows
             if r["model"]["op"] == "extend"],
            [30] * 8 + [15, 2, 1, 1, 0])
        # Drive the model with synthetic execution slots
        # and SlotHashes reads: setup/cap slots are in
        # the hashes, the close-phase hashes no longer
        # contain the deactivation slot (1006) or the
        # cooldown recent slot (1000).
        states = {
            role: test_validator.lookup_table_absent_state()
            for role in tables}
        outcomes = []
        slot = 1000
        for row in setup_rows:
            slot += 2
            before = test_validator.lookup_table_bytes(
                states[row["table"]])
            model = test_validator.lookup_table_apply(
                states[row["table"]], execution_slot=slot,
                slot_hashes=list(range(slot, slot - 512, -1)),
                **row["model"])
            states[row["table"]] = model["state"]
            outcomes.append((model["ok"],
                             model["error_kind"],
                             model["cpi_depth"]))
            if not model["ok"]:
                self.assertEqual(
                    test_validator.lookup_table_bytes(
                        model["state"]), before, row["name"])
        self.assertEqual(
            states["table_cooldown"]["deactivation_slot"],
            1006)
        slot = 2000
        for row in rows:
            slot += 2
            if row["name"].startswith(
                    ("close_cooldown", "recreate_cooldown")):
                slot = max(slot, 3000)
                hashes = list(range(3000, 3000 - 512, -1))
            else:
                hashes = list(range(slot, slot - 512, -1))
            before = test_validator.lookup_table_bytes(
                states[row["table"]])
            model = test_validator.lookup_table_apply(
                states[row["table"]], execution_slot=slot,
                slot_hashes=hashes, **row["model"])
            states[row["table"]] = model["state"]
            outcomes.append((model["ok"],
                             model["error_kind"],
                             model["cpi_depth"]))
            if not model["ok"]:
                self.assertEqual(
                    test_validator.lookup_table_bytes(
                        model["state"]), before, row["name"])
        self.assertEqual(
            outcomes,
            [(True, None, 2), (True, None, 2),
             (True, None, 1),
             (False, "InvalidArgument", 1),
             (True, None, 2)]
            + [(True, None, 2)] * 9
            + [(False, "InvalidInstructionData", 1),
               (True, None, 2),
               (False, "InvalidArgument", 1),
               (False, "InvalidArgument", 1),
               (False, "IncorrectAuthority", 1),
               (True, None, 1),
               (False, "InvalidAccountOwner", 1),
               (False, "InvalidInstructionData", 1)])
        # Cap table ends at exactly 256 addresses, the
        # first 256 deterministic ones; the cooldown
        # table is gone.
        self.assertEqual(
            states["table_cap"]["addresses"],
            cap_addresses[:256])
        self.assertEqual(
            len(test_validator.lookup_table_bytes(
                states["table_cap"])), 56 + 32 * 256)
        self.assertFalse(states["table_cooldown"]["exists"])
        self.assertEqual(len(cooldown_addresses), 3)

    def test_parse_slot_hashes(self):
        def entry(slot):
            return struct.pack("<Q", slot) + bytes(32)
        # Fixed-size account: live entries, then padding.
        data = struct.pack("<Q", 2) + entry(9) + entry(8) \
            + bytes(8 + 40 * 512 - 8 - 80)
        self.assertEqual(
            test_validator.parse_slot_hashes(data), [9, 8])
        self.assertEqual(
            test_validator.parse_slot_hashes(
                struct.pack("<Q", 0) + bytes(40 * 512)), [])
        with self.assertRaises(ValueError):
            test_validator.parse_slot_hashes(bytes(7))
        with self.assertRaises(ValueError):
            # Count past the 512-entry sysvar capacity.
            test_validator.parse_slot_hashes(
                struct.pack("<Q", 513) + bytes(40 * 513))
        with self.assertRaises(ValueError):
            # Count the data cannot hold.
            test_validator.parse_slot_hashes(
                struct.pack("<Q", 2) + entry(9))

    def test_lookup_table_recent_slot_from_slot_hashes(self):
        # The newest entry, already in the sysvar: a
        # current-slot recent slot is absent from a
        # pre-send read on Agave and enters before
        # execution, so the model predicted a stale-slot
        # refusal for an accepted create and the whole
        # close/cap leg desynced (Agave CI run
        # 52161061797).
        self.assertEqual(
            test_validator.lookup_table_recent_slot(
                [14, 13, 12]), 14)
        # Excluding the newest (the cooldown table's slot,
        # so the cap table derives a different PDA) takes
        # the next older entry, still in the sysvar.
        self.assertEqual(
            test_validator.lookup_table_recent_slot(
                [14, 13, 12], exclude=14), 13)
        self.assertEqual(
            test_validator.lookup_table_recent_slot(
                [14, 13], exclude=99), 14)
        with self.assertRaises(ValueError):
            test_validator.lookup_table_recent_slot([])
        with self.assertRaises(ValueError):
            test_validator.lookup_table_recent_slot(
                [14], exclude=14)

    def test_slot_hashes_membership_pending(self):
        # A deactivation slot newer than the sysvar's
        # newest entry has not entered it yet: absent from
        # the pre-send read, present at execution, so a
        # close model driven with that read predicts
        # success for a refused immediate close (Agave CI
        # run 52164896034). The runner waits those out.
        pending = \
            test_validator.slot_hashes_membership_pending
        self.assertTrue(pending([15, 14, 13], 16))
        self.assertTrue(pending([], 16))
        # Already present, aged out, or skipped: stable.
        self.assertFalse(pending([15, 14, 13], 14))
        self.assertFalse(pending([15, 14, 13], 10))
        self.assertFalse(pending([15, 13], 14))

    def test_token_role_seeds_derive_model_keys(self):
        # The validator leg signs for the behavior model's
        # roles itself; the seeds must derive exactly the
        # pubkeys token_cases names, or the instruction data
        # (mint authority, account owner) points elsewhere.
        for program_id in (behavior.TOKEN_PROGRAM_ID,
                           behavior.TOKEN_2022_PROGRAM_ID):
            keys, cases = behavior.token_cases(program_id)
            self.assertEqual(len(cases), 25)
            for role, pubkey in keys.items():
                derived = test_validator.Keypair(
                    behavior.token_role_seed(role, program_id))
                self.assertEqual(derived.pubkey, pubkey,
                                 (program_id, role))
        # The two programs' role keys are distinct, so the
        # legs cannot share state by accident.
        self.assertNotEqual(
            behavior.token_cases()[0]["mint"],
            behavior.token_cases(
                behavior.TOKEN_2022_PROGRAM_ID)[0]["mint"])

    def test_token_state_matches(self):
        model = {"mint": b"m" * 82, "src": b"s" * 165,
                 "dst": "closed"}
        self.assertTrue(test_validator.token_state_matches(
            model, {"mint": b"m" * 82, "src": b"s" * 165,
                    "dst": None}))
        # A closed account that still reads back bytes, and a
        # live account whose bytes drifted, both fail.
        self.assertFalse(test_validator.token_state_matches(
            model, {"mint": b"m" * 82, "src": b"s" * 165,
                    "dst": b"d" * 165}))
        self.assertFalse(test_validator.token_state_matches(
            model, {"mint": b"m" * 82, "src": b"x" * 165,
                    "dst": None}))

    def test_ata_address_matches_chain_derivation(self):
        owner = test_validator.Keypair(bytes([8]) * 32).pubkey
        mint = test_validator.Keypair(bytes([9]) * 32).pubkey
        address, bump = test_validator.ata_address(owner, mint)
        # chain.find_program_address is the independent
        # derivation the receipt metadata leg uses.
        expected, expected_bump = chain.find_program_address(
            [owner, chain.b58decode(behavior.TOKEN_PROGRAM_ID),
             mint],
            test_validator.ATA_PROGRAM_ID)
        self.assertEqual(chain.b58encode(address), expected)
        self.assertEqual(bump, expected_bump)
        self.assertFalse(chain.is_on_curve(address))

    def test_ata_address_token_2022_derivation(self):
        owner = test_validator.Keypair(bytes([8]) * 32).pubkey
        mint = test_validator.Keypair(bytes([9]) * 32).pubkey
        address, bump = test_validator.ata_address(
            owner, mint, behavior.TOKEN_2022_PROGRAM_ID)
        expected, expected_bump = chain.find_program_address(
            [owner,
             chain.b58decode(behavior.TOKEN_2022_PROGRAM_ID),
             mint],
            test_validator.ATA_PROGRAM_ID)
        self.assertEqual(chain.b58encode(address), expected)
        self.assertEqual(bump, expected_bump)
        # Same owner and mint under SPL Token is a different
        # ATA: the token program seed separates them.
        spl_address, _bump = test_validator.ata_address(
            owner, mint)
        self.assertNotEqual(address, spl_address)

    def test_recover_nested_case_shapes(self):
        # Distinct stand-in pubkeys per role; the shapes are
        # what is asserted here, the validator leg asserts
        # the program's answers to them.
        addresses = {
            role: bytes([n]) * 32 for n, role in enumerate((
                "nested", "nested_mint", "destination",
                "owner_ata", "owner_mint", "wallet",
                "mallory"), start=21)}
        cases = test_validator.recover_nested_cases(addresses)
        self.assertEqual(
            [label for label, _ix, _ok, _r, _s in cases],
            ["recover-wrong-wallet",
             "recover-wrong-destination",
             "recover-wrong-owner-mint",
             "recover-wrong-nested-mint",
             "recover-unsigned-wallet",
             "recover-wrong-token-program",
             "recover-nested"])
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s in cases],
            [False, False, False, False, False, False, True])
        pid, accounts, data = cases[-1][1]
        self.assertEqual(
            pid, chain.b58decode(test_validator.ATA_PROGRAM_ID))
        self.assertEqual(data, b"\x02")
        self.assertEqual(accounts, [
            (addresses["nested"], False, True),
            (addresses["nested_mint"], False, False),
            (addresses["destination"], False, True),
            (addresses["owner_ata"], False, False),
            (addresses["owner_mint"], False, False),
            # The wallet signs and receives the rent.
            (addresses["wallet"], True, True),
            (chain.b58decode(behavior.TOKEN_PROGRAM_ID),
             False, False)])
        # Each derivation refusal changes exactly one
        # account from the correct instruction, so a refusal
        # on the validator is attributable to that one
        # derivation mismatch; the unsigned case changes
        # none and differs only in who signs.
        for _label, ix, _ok, _reason, _signer in cases[:4]:
            changed = [a != b for a, b in
                       zip(ix[1], accounts, strict=True)]
            self.assertEqual(sum(changed), 1)
            self.assertEqual(ix[0], pid)
            self.assertEqual(ix[2], b"\x02")
        # The unsigned case is the correct instruction with
        # only the wallet's signer flag dropped.
        unsigned = cases[4][1][1]
        self.assertEqual(
            unsigned,
            [*accounts[:5],
             (addresses["wallet"], False, True),
             *accounts[6:]])
        # The wrong-token-program case is the correct
        # instruction with only the token program account
        # swapped to the other pinned token program, under
        # which none of the ATA addresses derive.
        wrong_program = cases[5][1][1]
        self.assertEqual(
            wrong_program,
            [*accounts[:6],
             (chain.b58decode(
                 behavior.TOKEN_2022_PROGRAM_ID),
              False, False)])
        # Each case is signed by the wallet it names, so a
        # refusal is the derivation mismatch alone.
        self.assertEqual(
            [signer for _l, _ix, _ok, _r, signer in cases],
            ["mallory", "wallet", "wallet", "wallet",
             "none", "wallet", "wallet"])
        # The Token-2022 variant names Token-2022 in the
        # correct instruction and SPL Token in the
        # wrong-token-program refusal, nothing else moving.
        cases_2022 = test_validator.recover_nested_cases(
            addresses, behavior.TOKEN_2022_PROGRAM_ID)
        self.assertEqual(
            [label for label, _ix, _ok, _r, _s
             in cases_2022],
            [label for label, _ix, _ok, _r, _s in cases])
        self.assertEqual(
            cases_2022[-1][1][1],
            [*accounts[:6],
             (chain.b58decode(
                 behavior.TOKEN_2022_PROGRAM_ID),
              False, False)])
        self.assertEqual(cases_2022[5][1][1], accounts)
        # The modeled amounts prove addition onto the
        # destination, not an overwrite of it.
        self.assertGreater(test_validator.RECOVER_NESTED_AMOUNT,
                           0)
        self.assertGreater(
            test_validator.RECOVER_DESTINATION_AMOUNT, 0)
        self.assertGreater(test_validator.RECOVER_OWNER_AMOUNT,
                           0)

    def test_recover_nested_leg_gate(self):
        labels = ["recover-wrong-wallet",
                  "recover-wrong-destination",
                  "recover-wrong-owner-mint",
                  "recover-wrong-nested-mint",
                  "recover-unsigned-wallet",
                  "recover-wrong-token-program",
                  "recover-nested"]
        leg = {
            "all_agree": True, "pre_state_match": True,
            "wallet_signed": True,
            "token_program_id": behavior.TOKEN_PROGRAM_ID,
            "account_data_len": behavior.ACCOUNT_LEN,
            "extension_tail_hex": "",
            "cases": [{"label": label,
                       "actual_ok": label == "recover-nested",
                       "unchanged": label != "recover-nested"}
                      for label in labels],
            "nested_closed": True,
            "nested_lamports_before": 2039280,
            "wallet_lamports_delta": 2039280,
            "destination_bytes_match": True,
            "destination_amount_before":
                test_validator.RECOVER_DESTINATION_AMOUNT,
            "nested_amount":
                test_validator.RECOVER_NESTED_AMOUNT,
            "destination_amount_after":
                test_validator.RECOVER_DESTINATION_AMOUNT
                + test_validator.RECOVER_NESTED_AMOUNT,
            "owner_ata_unchanged": True,
            "cpi_max_depth": 2,
            "cpi_inner_program_ids":
                [behavior.TOKEN_PROGRAM_ID],
            "inner_instruction_count": 2}
        self.assertTrue(
            test_validator._recover_nested_leg_ok(leg))
        # An unsigned wallet, a refusal that moved state, rent
        # that did not reach the wallet, a destination that
        # lost the pre-existing balance, or a missing close
        # CPI each fail the gate.
        self.assertFalse(test_validator._recover_nested_leg_ok(
            {**leg, "wallet_signed": False}))
        self.assertFalse(test_validator._recover_nested_leg_ok(
            {**leg, "cases": [
                {**leg["cases"][0], "unchanged": False},
                *leg["cases"][1:]]}))
        self.assertFalse(test_validator._recover_nested_leg_ok(
            {**leg, "wallet_lamports_delta": 0}))
        self.assertFalse(test_validator._recover_nested_leg_ok(
            {**leg, "destination_amount_after":
             test_validator.RECOVER_NESTED_AMOUNT}))
        self.assertFalse(test_validator._recover_nested_leg_ok(
            {**leg, "inner_instruction_count": 1}))
        # The Token-2022 gate wants the 170-byte account
        # with the ImmutableOwner tail and Token-2022 CPI
        # evidence; the SPL leg does not pass it, and a
        # Token-2022 leg modeled at 165 bytes fails too.
        leg_2022 = {
            **leg,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "account_data_len": behavior.ACCOUNT_LEN + 5,
            "extension_tail_hex": "0207000000",
            "cpi_inner_program_ids":
                [behavior.TOKEN_2022_PROGRAM_ID]}
        self.assertTrue(test_validator._recover_nested_leg_ok(
            leg_2022, behavior.TOKEN_2022_PROGRAM_ID))
        self.assertFalse(test_validator._recover_nested_leg_ok(
            leg, behavior.TOKEN_2022_PROGRAM_ID))
        self.assertFalse(test_validator._recover_nested_leg_ok(
            {**leg_2022,
             "account_data_len": behavior.ACCOUNT_LEN,
             "extension_tail_hex": ""},
            behavior.TOKEN_2022_PROGRAM_ID))

    def test_recover_nested_extension_model_layout(self):
        payer = bytes([31]) * 32
        fee_authority = bytes([32]) * 32
        mint = test_validator.transfer_fee_mint_bytes(
            payer, fee_authority, 100010, 7)
        self.assertEqual(
            len(mint), test_validator.RECOVER_EXT_MINT_LEN)
        self.assertEqual(test_validator.RECOVER_EXT_MINT_LEN,
                         278)
        self.assertEqual(mint[82:165], bytes(83))
        self.assertEqual(mint[165], 1)
        # One TLV only: TransferFeeConfig, both authorities
        # the fee authority, nothing withheld on the mint,
        # older and newer fees stamped with the epoch. No
        # PermanentDelegate tail follows it.
        self.assertEqual(
            struct.unpack_from("<HH", mint, 166), (1, 108))
        self.assertEqual(mint[170:202], fee_authority)
        self.assertEqual(mint[202:234], fee_authority)
        self.assertEqual(
            struct.unpack_from("<Q", mint, 234), (0,))
        self.assertEqual(mint[242:260], mint[260:278])
        self.assertEqual(
            struct.unpack_from("<QQH", mint, 242),
            (7, test_validator.EXT_FEE_MAXIMUM,
             test_validator.EXT_FEE_BASIS_POINTS))
        decoded = behavior.decode_mint(mint[:82])
        self.assertEqual(decoded["supply"], 100010)
        self.assertEqual(decoded["mint_authority"],
                         chain.b58encode(payer))
        # The sampled nested amount prices the fee at the
        # basis points rounded up, under the cap, so the
        # destination lands at 7 + 100003 - 2501 with the
        # fee withheld in its tail.
        self.assertEqual(
            test_validator.RECOVER_EXT_NESTED_AMOUNT, 100003)
        self.assertEqual(
            test_validator.extension_fee(
                test_validator.RECOVER_EXT_NESTED_AMOUNT),
            2501)
        destination = test_validator.extension_ata_bytes(
            bytes([33]) * 32, bytes([34]) * 32, 97509, 2501)
        self.assertEqual(len(destination),
                         test_validator.EXT_ATA_LEN)
        self.assertEqual(
            struct.unpack_from("<Q", destination, 174),
            (2501,))

    def _recover_nested_extension_leg(self):
        labels = ["recover-wrong-wallet",
                  "recover-wrong-destination",
                  "recover-wrong-owner-mint",
                  "recover-wrong-nested-mint",
                  "recover-unsigned-wallet",
                  "recover-wrong-token-program",
                  "recover-nested"]
        fee = test_validator.extension_fee(
            test_validator.RECOVER_EXT_NESTED_AMOUNT)
        tail = (
            bytes([2]) + struct.pack("<HH", 7, 0)
            + struct.pack("<HH", 2, 8)
            + struct.pack("<Q", fee)).hex()
        nested_tail = (
            bytes([2]) + struct.pack("<HH", 7, 0)
            + struct.pack("<HH", 2, 8)
            + struct.pack("<Q", 0)).hex()
        return {
            "all_agree": True, "pre_state_match": True,
            "wallet_signed": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "account_data_len": test_validator.EXT_ATA_LEN,
            "mint_len": test_validator.RECOVER_EXT_MINT_LEN,
            "fee_basis_points":
                test_validator.EXT_FEE_BASIS_POINTS,
            "fee_maximum": test_validator.EXT_FEE_MAXIMUM,
            "extension_authority": "fee-authority",
            "wallet": "wallet",
            "cases": [{"label": label,
                       "actual_ok": label == "recover-nested",
                       "unchanged": label != "recover-nested"}
                      for label in labels],
            "nested_closed": True,
            "nested_lamports_before": 2129280,
            "wallet_lamports_delta": 2129280,
            "destination_bytes_match": True,
            "owner_amount":
                test_validator.RECOVER_OWNER_AMOUNT,
            "nested_amount":
                test_validator.RECOVER_EXT_NESTED_AMOUNT,
            "destination_amount_before":
                test_validator.RECOVER_DESTINATION_AMOUNT,
            "recovery_fee": fee,
            "destination_amount_after":
                test_validator.RECOVER_DESTINATION_AMOUNT
                + test_validator.RECOVER_EXT_NESTED_AMOUNT
                - fee,
            "destination_withheld_before": 0,
            "destination_withheld_after": fee,
            "nested_tail_hex_before": nested_tail,
            "destination_tail_hex": tail,
            "expected_destination_tail_hex": tail,
            "owner_ata_unchanged": True,
            "mints_unchanged": True,
            "mint_bytes_match": {"owner_mint": True,
                                 "nested_mint": True},
            "cpi_max_depth": 2,
            "cpi_inner_program_ids":
                [behavior.TOKEN_2022_PROGRAM_ID],
            "inner_instruction_count": 2}

    def test_recover_nested_extension_leg_gate(self):
        leg = self._recover_nested_extension_leg()
        self.assertTrue(
            test_validator
            ._recover_nested_extension_leg_ok(leg))
        # The extension-free 2022 leg shape (170-byte
        # accounts, full balance landing) does not pass:
        # the fee must come out of the recovered amount
        # and sit withheld in the destination.
        self.assertFalse(
            test_validator
            ._recover_nested_extension_leg_ok(
                {**leg, "account_data_len":
                 behavior.ACCOUNT_LEN + 5}))
        self.assertFalse(
            test_validator
            ._recover_nested_extension_leg_ok(
                {**leg, "recovery_fee": 0,
                 "destination_amount_after":
                 leg["destination_amount_before"]
                 + leg["nested_amount"],
                 "destination_withheld_after": 0}))
        # A 314-byte mint claims a PermanentDelegate the
        # leg does not carry; the fee authority being the
        # wallet, a refusal that moved state, a mint that
        # changed, or a missing close CPI each fail too.
        self.assertFalse(
            test_validator
            ._recover_nested_extension_leg_ok(
                {**leg, "mint_len":
                 test_validator.EXT_MINT_LEN}))
        self.assertFalse(
            test_validator
            ._recover_nested_extension_leg_ok(
                {**leg, "extension_authority": "wallet"}))
        self.assertFalse(
            test_validator
            ._recover_nested_extension_leg_ok(
                {**leg, "cases": [
                    {**leg["cases"][0], "unchanged": False},
                    *leg["cases"][1:]]}))
        self.assertFalse(
            test_validator
            ._recover_nested_extension_leg_ok(
                {**leg, "mints_unchanged": False}))
        self.assertFalse(
            test_validator
            ._recover_nested_extension_leg_ok(
                {**leg, "inner_instruction_count": 1}))

    def test_recover_nested_withheld_scenario_shapes(self):
        scenarios = (
            test_validator
            .recover_nested_withheld_scenarios())
        self.assertEqual(
            [s["name"] for s in scenarios],
            ["funded-nested-harvest",
             "zero-balance-nested-harvest",
             "funded-nested-withdraw"])
        steps = [step for s in scenarios
                 for step in s["steps"]]
        self.assertEqual(len(steps), 26)
        # Every scenario starts with a withheld fee sitting
        # in the nested account -- the funded shapes on a
        # spendable balance, the zero shape with the whole
        # 1-unit transfer withheld -- and exactly one
        # recovery succeeds, only in a step whose model
        # has the nested withheld fee already cleared.
        for scenario in scenarios:
            initial = (
                test_validator
                .recover_nested_withheld_initial_model(
                    scenario))
            models = (
                test_validator
                .recover_nested_withheld_models(scenario))
            self.assertGreater(initial["nested_withheld"], 0)
            recoveries = [
                (step, model) for step, model in zip(
                    scenario["steps"], models, strict=True)
                if step["action"] == "recover"
                and step["expect_ok"]]
            self.assertEqual(len(recoveries), 1, scenario)
            self.assertEqual(
                recoveries[0][1]["nested_withheld"], 0)
            self.assertTrue(
                recoveries[0][1]["nested_closed"])
            # Refusals never move the model: the
            # withheld-close recovery rolls its transfer
            # back with the transaction.
            previous = initial
            for step, model in zip(
                    scenario["steps"], models, strict=True):
                if not step["expect_ok"]:
                    self.assertEqual(model, previous, step)
                previous = model
        funded, zero, withdraw = scenarios
        funded_initial = (
            test_validator
            .recover_nested_withheld_initial_model(funded))
        # 100003 in, 2501 withheld in the nested account;
        # 40003 in, 1001 withheld in the destination.
        self.assertEqual(
            (funded_initial["nested_amount"],
             funded_initial["nested_withheld"],
             funded_initial["destination_amount"],
             funded_initial["destination_withheld"],
             funded_initial["funder_amount"]),
            (97502, 2501, 39002, 1001, 859994))
        funded_final = (
            test_validator
            .recover_nested_withheld_models(funded)[-1])
        # Recovery charges a second fee (2438 on 97502,
        # withheld on top of the destination's 1001); the
        # harvested 2501 and the accumulated 3439 then
        # withdraw in turn, leaving nothing withheld
        # anywhere sampled.
        self.assertEqual(
            (funded_final["destination_amount"],
             funded_final["destination_withheld"],
             funded_final["funder_amount"],
             funded_final["mint_withheld"]),
            (136567, 0, 863433, 0))
        zero_initial = (
            test_validator
            .recover_nested_withheld_initial_model(zero))
        self.assertEqual(
            (zero_initial["nested_amount"],
             zero_initial["nested_withheld"]),
            (0, 1))
        self.assertEqual(
            test_validator
            .recover_nested_withheld_models(zero)[-1]
            ["destination_amount"], 8)
        withdraw_final = (
            test_validator
            .recover_nested_withheld_models(withdraw)[-1])
        # Direct withdraw lands the 2501 in the
        # destination amount; the recovery fee is then
        # the only withheld total left.
        self.assertEqual(
            (withdraw_final["destination_amount"],
             withdraw_final["destination_withheld"]),
            (97572, 2438))
        # The refusal surface is pinned: withheld close
        # Custom 35, wrong withdraw authority Custom 4.
        self.assertEqual(
            [(step["label"], step["error_code"])
             for step in steps if step["error_code"]],
            [("recover-with-nested-withheld", 35),
             ("withdraw-nested-wrong-authority", 4),
             ("withdraw-mint-wrong-authority", 4),
             ("withdraw-destination-wrong-authority", 4),
             ("recover-zero-with-withheld", 35),
             ("withdraw-mint-wrong-authority", 4),
             ("recover-with-nested-withheld", 35),
             ("withdraw-nested-wrong-authority", 4)])

    def _recover_nested_withheld_leg(self):
        cases = []
        summaries = []
        for scenario in (
                test_validator
                .recover_nested_withheld_scenarios()):
            initial = (
                test_validator
                .recover_nested_withheld_initial_model(
                    scenario))
            models = (
                test_validator
                .recover_nested_withheld_models(scenario))
            previous = initial
            for step, model in zip(
                    scenario["steps"], models, strict=True):
                cases.append({
                    "scenario": scenario["name"],
                    "label": step["label"],
                    "action": step["action"],
                    "expect_ok": step["expect_ok"],
                    "actual_ok": step["expect_ok"],
                    "error_kind": step["error_kind"],
                    "err": (
                        {"InstructionError": [
                            0, {"Custom":
                                step["error_code"]}]}
                        if step["error_code"] else None),
                    "state_match": True,
                    "model": model,
                    "unchanged": model == previous,
                    "expect_unchanged": model == previous,
                    "cpi_max_depth": 2,
                    "cpi_inner_program_ids": [
                        behavior.TOKEN_2022_PROGRAM_ID],
                    "inner_instruction_count": 2})
                previous = model
            summaries.append({
                "name": scenario["name"],
                "initial_model": initial,
                "final_model": models[-1],
                "pre_state_match": True,
                "nested_closed": True,
                "nested_lamports_before": 798250,
                "wallet_lamports_delta": 798250,
                "fee_authority": "fee-authority",
                "wallet": "wallet"})
        return {
            "all_agree": True, "pre_state_match": True,
            "wallet_signed": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "account_data_len": test_validator.EXT_ATA_LEN,
            "mint_len": test_validator.RECOVER_EXT_MINT_LEN,
            "fee_basis_points":
                test_validator.EXT_FEE_BASIS_POINTS,
            "fee_maximum": test_validator.EXT_FEE_MAXIMUM,
            "funder_amount":
                test_validator
                .RECOVER_WITHHELD_FUNDER_AMOUNT,
            "destination_transfer":
                test_validator
                .RECOVER_WITHHELD_DESTINATION_TRANSFER,
            "nested_transfer":
                test_validator
                .RECOVER_WITHHELD_NESTED_TRANSFER,
            "tiny_transfer":
                test_validator.RECOVER_WITHHELD_TINY_TRANSFER,
            "scenarios": summaries, "cases": cases}

    def test_recover_nested_withheld_leg_gate(self):
        leg = self._recover_nested_withheld_leg()
        self.assertTrue(
            test_validator
            ._recover_nested_withheld_leg_ok(leg))
        # A recovery that lands while the nested account
        # still holds its withheld fee -- the first
        # withheld refusal flipped to success -- fails,
        # as do a moved refusal, a wrong Custom code, a
        # missing close CPI on the withheld refusal, and
        # a final model that leaves a withheld fee behind.
        cases = [dict(c) for c in leg["cases"]]
        cases[2]["actual_ok"] = True
        self.assertFalse(
            test_validator
            ._recover_nested_withheld_leg_ok(
                {**leg, "cases": cases}))
        cases = [dict(c) for c in leg["cases"]]
        cases[2]["unchanged"] = False
        self.assertFalse(
            test_validator
            ._recover_nested_withheld_leg_ok(
                {**leg, "cases": cases}))
        cases = [dict(c) for c in leg["cases"]]
        cases[2]["err"] = {"InstructionError": [
            0, {"Custom": 4}]}
        self.assertFalse(
            test_validator
            ._recover_nested_withheld_leg_ok(
                {**leg, "cases": cases}))
        cases = [dict(c) for c in leg["cases"]]
        cases[2]["inner_instruction_count"] = 1
        self.assertFalse(
            test_validator
            ._recover_nested_withheld_leg_ok(
                {**leg, "cases": cases}))
        summaries = [dict(s) for s in leg["scenarios"]]
        summaries[0]["final_model"] = {
            **summaries[0]["final_model"],
            "destination_withheld": 3439}
        self.assertFalse(
            test_validator
            ._recover_nested_withheld_leg_ok(
                {**leg, "scenarios": summaries}))
        self.assertFalse(
            test_validator
            ._recover_nested_withheld_leg_ok(
                {**leg, "account_data_len":
                 behavior.ACCOUNT_LEN + 5}))

    def test_recover_nested_destination_scenario_shapes(self):
        scenarios = (
            test_validator
            .recover_nested_destination_scenarios())
        self.assertEqual(
            [s["name"] for s in scenarios],
            ["funded-nested-no-destination",
             "funded-nested-funded-destination-address",
             "funded-nested-zero-destination",
             "zero-nested-no-destination",
             "zero-nested-funded-destination"])
        self.assertEqual(
            [(s["nested_amount"], s["destination_mode"],
              s["destination_amount"]) for s in scenarios],
            [(test_validator.RECOVER_NESTED_AMOUNT,
              "nonexistent", 0),
             (test_validator.RECOVER_NESTED_AMOUNT,
              "lamport_funded", 0),
             (test_validator.RECOVER_NESTED_AMOUNT,
              "pre_created", 0),
             (0, "nonexistent", 0),
             (0, "pre_created",
              test_validator.RECOVER_DESTINATION_AMOUNT)])
        steps = [step for s in scenarios
                 for step in s["steps"]]
        self.assertEqual(len(steps), 13)
        # Exactly one recovery succeeds per scenario, and
        # it is the step that closes the nested account;
        # a Create only ever precedes it, in the
        # scenarios whose destination starts missing.
        for scenario in scenarios:
            recoveries = [
                step for step in scenario["steps"]
                if step["action"] == "recover"]
            self.assertEqual(
                sum(step["expect_ok"]
                    for step in recoveries), 1, scenario)
            creates = [
                step for step in scenario["steps"]
                if step["action"] == "create_destination"]
            self.assertEqual(
                len(creates),
                0 if scenario["destination_mode"]
                == "pre_created" else 1, scenario)
        # The missing-destination refusal is the token
        # program's own error kind, one inner instruction
        # (the refused transfer CPI) even at zero nested
        # balance; a successful recovery is two (transfer,
        # then close); re-recovering after the close is
        # IllegalOwner with no CPI.
        self.assertEqual(
            [(step["label"], step["error_kind"],
              step["inner_instructions"])
             for step in steps
             if step["action"] == "recover"],
            [("recover-no-destination",
              "InvalidAccountData", 1),
             ("recover-into-zero-destination", None, 2),
             ("recover-again-after-close",
              "IllegalOwner", 0),
             ("recover-funded-destination-address",
              "InvalidAccountData", 1),
             ("recover-into-created-destination", None, 2),
             ("recover-into-pre-created-zero-destination",
              None, 2),
             ("recover-zero-no-destination",
              "InvalidAccountData", 1),
             ("recover-zero-into-zero-destination",
              None, 2),
             ("recover-zero-into-funded-destination",
              None, 2),
             ("recover-again-after-close",
              "IllegalOwner", 0)])
        # Token-2022 names its own missing-destination
        # kind and nothing else moves.
        scenarios_2022 = (
            test_validator
            .recover_nested_destination_scenarios(
                behavior.TOKEN_2022_PROGRAM_ID))
        self.assertEqual(
            [s["name"] for s in scenarios_2022],
            [s["name"] for s in scenarios])
        self.assertEqual(
            [step["error_kind"] for s in scenarios_2022
             for step in s["steps"]
             if step["error_kind"] not in (None,
                                           "IllegalOwner")],
            ["IncorrectProgramId"] * 3)
        self.assertGreater(
            test_validator
            .RECOVER_DESTINATION_FUNDED_LAMPORTS, 0)

    def _recover_nested_destination_leg(
            self, token_program_id=
            behavior.TOKEN_PROGRAM_ID):
        is_2022 = token_program_id == \
            behavior.TOKEN_2022_PROGRAM_ID
        rent = 767350 if is_2022 else 754475
        specs = (
            test_validator
            .recover_nested_destination_scenarios(
                token_program_id))
        cases = []
        summaries = []
        for index, spec in enumerate(specs):
            for step in spec["steps"]:
                cases.append({
                    "scenario": spec["name"],
                    "label": step["label"],
                    "action": step["action"],
                    "expect_ok": step["expect_ok"],
                    "actual_ok": step["expect_ok"],
                    "error_kind": step["error_kind"],
                    "state_match": True,
                    "unchanged": not step["expect_ok"],
                    "inner_instruction_count":
                        step["inner_instructions"]
                        if step["inner_instructions"]
                        is not None else 4,
                    "cpi_max_depth": 2,
                    "cpi_inner_program_ids":
                        [token_program_id]})
            summaries.append({
                "name": spec["name"],
                "wallet": f"wallet-{index}",
                "nested_ata": f"nested-{index}",
                "nested_amount": spec["nested_amount"],
                "destination_mode":
                    spec["destination_mode"],
                "destination_amount_before":
                    spec["destination_amount"],
                "destination_amount_after":
                    spec["destination_amount"]
                    + spec["nested_amount"],
                "destination_decoded": {
                    "amount": spec["destination_amount"]
                    + spec["nested_amount"]},
                "destination_bytes_match": True,
                "destination_lamports_before": (
                    test_validator
                    .RECOVER_DESTINATION_FUNDED_LAMPORTS
                    if spec["destination_mode"]
                    == "lamport_funded"
                    else rent if spec["destination_mode"]
                    == "pre_created" else 0),
                "destination_lamports_after": (
                    test_validator
                    .RECOVER_DESTINATION_FUNDED_LAMPORTS
                    if spec["destination_mode"]
                    == "lamport_funded" else rent),
                "nested_closed": True,
                "nested_lamports_before": rent,
                "wallet_lamports_delta": rent,
                "owner_ata_unchanged": True,
                "mints_unchanged": True,
                "pre_state_match": True,
                "final_state_match": True})
        return {
            "all_agree": True, "pre_state_match": True,
            "wallet_signed": True,
            "token_program_id": token_program_id,
            "account_data_len": behavior.ACCOUNT_LEN
            + (5 if is_2022 else 0),
            "extension_tail_hex":
                "0207000000" if is_2022 else "",
            "owner_amount":
                test_validator.RECOVER_OWNER_AMOUNT,
            "nested_amount":
                test_validator.RECOVER_NESTED_AMOUNT,
            "destination_funded_lamports":
                test_validator
                .RECOVER_DESTINATION_FUNDED_LAMPORTS,
            "scenarios": summaries,
            "cases": cases}

    def test_recover_nested_destination_leg_gate(self):
        leg = self._recover_nested_destination_leg()
        self.assertTrue(
            test_validator
            ._recover_nested_destination_leg_ok(leg))
        leg_2022 = self._recover_nested_destination_leg(
            behavior.TOKEN_2022_PROGRAM_ID)
        self.assertTrue(
            test_validator
            ._recover_nested_destination_leg_ok(
                leg_2022, behavior.TOKEN_2022_PROGRAM_ID))
        # The SPL leg does not pass the Token-2022 gate:
        # account length, tail, CPI program, and the
        # missing-destination error kind all differ.
        self.assertFalse(
            test_validator
            ._recover_nested_destination_leg_ok(
                leg, behavior.TOKEN_2022_PROGRAM_ID))
        # A destination the recovery created itself --
        # the first refusal succeeding -- fails, as do a
        # refusal that moved state, a swapped error kind,
        # and a missing close CPI on the zero recovery.
        self.assertFalse(
            test_validator
            ._recover_nested_destination_leg_ok(
                {**leg, "cases": [
                    {**leg["cases"][0], "actual_ok": True,
                     "error_kind": None,
                     "unchanged": False},
                    *leg["cases"][1:]]}))
        self.assertFalse(
            test_validator
            ._recover_nested_destination_leg_ok(
                {**leg, "cases": [
                    {**leg["cases"][0],
                     "unchanged": False},
                    *leg["cases"][1:]]}))
        self.assertFalse(
            test_validator
            ._recover_nested_destination_leg_ok(
                {**leg, "cases": [
                    {**leg["cases"][0],
                     "error_kind": "IncorrectProgramId"},
                    *leg["cases"][1:]]}))
        zero_recovery = next(
            i for i, case in enumerate(leg["cases"])
            if case["label"]
            == "recover-zero-into-funded-destination")
        self.assertFalse(
            test_validator
            ._recover_nested_destination_leg_ok(
                {**leg, "cases": [
                    *leg["cases"][:zero_recovery],
                    {**leg["cases"][zero_recovery],
                     "inner_instruction_count": 1},
                    *leg["cases"][zero_recovery + 1:]]}))
        # Rent that did not reach the wallet, a
        # zero-balance recovery that overwrote the
        # destination's balance, funded lamports lost
        # in the Create, and a scenario reusing another
        # scenario's wallet each fail too.
        summaries = leg["scenarios"]
        self.assertFalse(
            test_validator
            ._recover_nested_destination_leg_ok(
                {**leg, "scenarios": [
                    {**summaries[0],
                     "wallet_lamports_delta": 0},
                    *summaries[1:]]}))
        self.assertFalse(
            test_validator
            ._recover_nested_destination_leg_ok(
                {**leg, "scenarios": [
                    *summaries[:4],
                    {**summaries[4],
                     "destination_amount_after": 0,
                     "destination_decoded":
                         {"amount": 0}}]}))
        self.assertFalse(
            test_validator
            ._recover_nested_destination_leg_ok(
                {**leg, "scenarios": [
                    summaries[0],
                    {**summaries[1],
                     "destination_lamports_after":
                         summaries[1][
                             "nested_lamports_before"]},
                    *summaries[2:]]}))
        self.assertFalse(
            test_validator
            ._recover_nested_destination_leg_ok(
                {**leg, "scenarios": [
                    summaries[0],
                    {**summaries[1],
                     "wallet": summaries[0]["wallet"]},
                    *summaries[2:]]}))

    def test_multisig_model_layout(self):
        members = [bytes([n]) * 32 for n in (41, 42, 43)]
        raw = test_validator.multisig_bytes(2, members)
        self.assertEqual(len(raw), test_validator.MULTISIG_LEN)
        self.assertEqual(test_validator.MULTISIG_LEN, 355)
        # m, n, initialized, then the member slots in
        # order and zeroed unused slots up to eleven.
        self.assertEqual(raw[:3], bytes([2, 3, 1]))
        self.assertEqual(raw[3:3 + 96], b"".join(members))
        self.assertEqual(raw[3 + 96:], bytes(32 * 8))
        self.assertEqual(
            test_validator.multisig_bytes(
                2, members, initialized=False),
            bytes(355))
        # A threshold above the member count models as
        # written: m=4 over the same three members, which
        # is what the pinned bytes store.
        over = test_validator.multisig_bytes(
            test_validator.MULTISIG_OVER_M, members)
        self.assertEqual(over[:3], bytes([4, 3, 1]))
        decoded = test_validator.multisig_decode(over)
        self.assertEqual(decoded["m"], 4)
        self.assertEqual(decoded["n"], 3)
        self.assertTrue(decoded["initialized"])
        self.assertEqual(
            decoded["members"],
            [chain.b58encode(m) for m in members])
        self.assertIsNone(test_validator.multisig_decode(None))
        self.assertIsNone(
            test_validator.multisig_decode(bytes(165)))

    def test_multisig_case_shapes(self):
        addresses = {
            role: bytes([n]) * 32 for n, role in enumerate((
                "multisig", "over_multisig", "mint", "src",
                "over_src", "dst", "member_a", "member_b",
                "member_c", "mallory"), start=51)}
        cases = test_validator.multisig_cases(addresses)
        self.assertEqual(
            [label for label, *_ in cases],
            ["initialize-multisig-threshold-zero",
             "initialize-multisig-threshold-above-members",
             "transfer-over-threshold-all-members",
             "transfer-over-threshold-duplicate-member",
             "initialize-multisig",
             "reinitialize-multisig",
             "transfer-one-member",
             "transfer-member-and-nonmember",
             "transfer-unsigned-second-member",
             "transfer-duplicate-member",
             "transfer-wrong-authority",
             "transfer-two-members",
             "transfer-other-two-members"])
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [False, True, False, False, True, False, False,
             False, False, False, False, True, True])
        self.assertEqual(
            [signers for *_x, signers, _m in cases],
            [(), (),
             ("member_a", "member_b", "member_c"),
             ("member_a", "member_b", "member_c"),
             (), (), ("member_a",),
             ("member_a", "mallory"), ("member_a",),
             ("member_a",), ("member_a", "member_b"),
             ("member_a", "member_b"),
             ("member_b", "member_c")])
        token_key = chain.b58decode(behavior.TOKEN_PROGRAM_ID)
        # InitializeMultisig2: data [19, m], the multisig
        # writable, members listed as readonly non-signers.
        pid, accounts, data = cases[4][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(data, bytes([19, 2]))
        self.assertEqual(accounts, [
            (addresses["multisig"], False, True),
            (addresses["member_a"], False, False),
            (addresses["member_b"], False, False),
            (addresses["member_c"], False, False)])
        # The zero-threshold refusal is the same
        # instruction with only m dropped to zero; the
        # above-members case is the same shape on the
        # second multisig with m raised to four, and is
        # expected to succeed on the pinned bytes.
        self.assertEqual(cases[0][1][1], accounts)
        self.assertEqual(cases[0][1][2], bytes([19, 0]))
        self.assertEqual(
            cases[1][1][1],
            [(addresses["over_multisig"], False, True),
             *accounts[1:]])
        self.assertEqual(cases[1][1][2], bytes([19, 4]))
        # TransferChecked under the multisig authority:
        # src/mint/dst/authority, then the member signers.
        pid, accounts, data = cases[11][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(
            data, bytes([12]) + struct.pack(
                "<Q", test_validator.MULTISIG_FIRST_AMOUNT)
            + bytes([behavior.DECIMALS]))
        self.assertEqual(accounts, [
            (addresses["src"], False, True),
            (addresses["mint"], False, False),
            (addresses["dst"], False, True),
            (addresses["multisig"], False, False),
            (addresses["member_a"], True, False),
            (addresses["member_b"], True, False)])
        # The over-threshold transfers name the second
        # source and multisig, with all three members
        # signing -- the duplicate case lists member_a
        # twice to pad the signer entries to four.
        self.assertEqual(
            cases[2][1][1],
            [(addresses["over_src"], False, True),
             (addresses["mint"], False, False),
             (addresses["dst"], False, True),
             (addresses["over_multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False),
             (addresses["member_c"], True, False)])
        self.assertEqual(
            cases[3][1][1],
            [*cases[2][1][1][:5],
             (addresses["member_a"], True, False),
             *cases[2][1][1][5:]])
        # The unsigned-second-member case lists member_b
        # with the signer flag dropped, nothing else moving.
        self.assertEqual(
            cases[8][1][1],
            [*accounts[:5],
             (addresses["member_b"], False, False)])
        # The duplicate case lists member_a twice, both
        # flagged signer; only one distinct member signs.
        self.assertEqual(
            cases[9][1][1],
            [*accounts[:5],
             (addresses["member_a"], True, False)])
        # The wrong-authority case swaps only the authority
        # account for the nonmember, two members signing.
        self.assertEqual(
            cases[10][1][1],
            [*accounts[:3],
             (addresses["mallory"], False, False),
             *accounts[4:]])
        # Modeled balances: refusals and initializations
        # move nothing, the over-threshold source never
        # moves, and each success adds its amount onto
        # the destination's pre-existing balance.
        models = [model for *_x, model in cases]
        self.assertEqual(
            [m["multisig_initialized"] for m in models],
            [False] * 4 + [True] * 9)
        self.assertEqual(
            [m["over_multisig_initialized"] for m in models],
            [False] + [True] * 12)
        self.assertEqual(
            [(m["src_amount"], m["dst_amount"])
             for m in models[:11]],
            [(test_validator.MULTISIG_SRC_AMOUNT,
              test_validator.MULTISIG_DST_AMOUNT_BEFORE)] * 11)
        self.assertEqual(
            {m["over_src_amount"] for m in models},
            {test_validator.MULTISIG_OVER_SRC_AMOUNT})
        self.assertGreater(
            test_validator.MULTISIG_DST_AMOUNT_BEFORE, 0)
        self.assertEqual(
            models[-1]["dst_amount"],
            test_validator.MULTISIG_DST_AMOUNT_BEFORE
            + test_validator.MULTISIG_FIRST_AMOUNT
            + test_validator.MULTISIG_SECOND_AMOUNT)
        self.assertEqual(
            models[-1]["src_amount"]
            + models[-1]["dst_amount"],
            test_validator.MULTISIG_SRC_AMOUNT
            + test_validator.MULTISIG_DST_AMOUNT_BEFORE)
        # The Token-2022 variant names Token-2022 as the
        # program of every instruction, nothing else moving.
        cases_2022 = test_validator.multisig_cases(
            addresses, behavior.TOKEN_2022_PROGRAM_ID)
        self.assertEqual(
            [label for label, *_ in cases_2022],
            [label for label, *_ in cases])
        for (_l, ix, *_rest), (_l2, ix_2022, *_rest2) in \
                zip(cases, cases_2022, strict=True):
            self.assertEqual(
                ix_2022[0],
                chain.b58decode(
                    behavior.TOKEN_2022_PROGRAM_ID))
            self.assertEqual(ix_2022[1:], ix[1:])

    def test_multisig_leg_gate(self):
        labels = [
            "initialize-multisig-threshold-zero",
            "initialize-multisig-threshold-above-members",
            "transfer-over-threshold-all-members",
            "transfer-over-threshold-duplicate-member",
            "initialize-multisig",
            "reinitialize-multisig",
            "transfer-one-member",
            "transfer-member-and-nonmember",
            "transfer-unsigned-second-member",
            "transfer-duplicate-member",
            "transfer-wrong-authority",
            "transfer-two-members",
            "transfer-other-two-members"]
        oks = [False, True, False, False, True, False,
               False, False, False, False, False, True, True]
        kinds = ["Custom", None, "MissingRequiredSignature",
                 "MissingRequiredSignature", None, "Custom",
                 "MissingRequiredSignature",
                 "MissingRequiredSignature",
                 "MissingRequiredSignature",
                 "MissingRequiredSignature", "Custom",
                 None, None]
        signers = [[], [],
                   ["member_a", "member_b", "member_c"],
                   ["member_a", "member_b", "member_c"],
                   [], [], ["member_a"],
                   ["member_a", "mallory"], ["member_a"],
                   ["member_a"], ["member_a", "member_b"],
                   ["member_a", "member_b"],
                   ["member_b", "member_c"]]
        src_after = (test_validator.MULTISIG_SRC_AMOUNT
                     - test_validator.MULTISIG_FIRST_AMOUNT
                     - test_validator.MULTISIG_SECOND_AMOUNT)
        dst_after = (test_validator.MULTISIG_DST_AMOUNT_BEFORE
                     + test_validator.MULTISIG_FIRST_AMOUNT
                     + test_validator.MULTISIG_SECOND_AMOUNT)
        leg = {
            "all_agree": True, "pre_state_match": True,
            "token_program_id": behavior.TOKEN_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": test_validator.MULTISIG_M,
            "multisig_n": 3,
            "over_multisig_m":
                test_validator.MULTISIG_OVER_M,
            "over_multisig_n": 3,
            "over_multisig_decoded": {
                "m": test_validator.MULTISIG_OVER_M, "n": 3,
                "initialized": True,
                "members": ["member-a", "member-b",
                            "member-c"]},
            "members": ["member-a", "member-b", "member-c"],
            "multisig_account": "multisig",
            "over_multisig_account": "over-multisig",
            "src_owner": "multisig",
            "over_src_owner": "over-multisig",
            "cases": [{"label": label, "actual_ok": ok,
                       "error_kind": kind,
                       "signers": case_signers,
                       "unchanged": not ok,
                       "state_match": True}
                      for label, ok, kind, case_signers in
                      zip(labels, oks, kinds, signers,
                          strict=True)],
            "multisig_bytes_match": True,
            "over_multisig_bytes_match": True,
            "src_bytes_match": True,
            "over_src_bytes_match": True,
            "dst_bytes_match": True,
            "src_amount_before":
                test_validator.MULTISIG_SRC_AMOUNT,
            "over_src_amount":
                test_validator.MULTISIG_OVER_SRC_AMOUNT,
            "dst_amount_before":
                test_validator.MULTISIG_DST_AMOUNT_BEFORE,
            "src_amount_after": src_after,
            "dst_amount_after": dst_after,
            "src_decoded": {"amount": src_after},
            "over_src_decoded": {
                "amount":
                    test_validator.MULTISIG_OVER_SRC_AMOUNT},
            "dst_decoded": {"amount": dst_after}}
        self.assertTrue(test_validator._multisig_leg_ok(leg))
        # A refusal that moved state, a case signed by the
        # wrong set, an over-threshold multisig decoded at
        # the member count, a destination that lost its
        # pre-existing balance, a wrong multisig length, or
        # a duplicated member each fail the gate.
        self.assertFalse(test_validator._multisig_leg_ok(
            {**leg, "cases": [
                {**leg["cases"][6], "unchanged": False}
                if i == 6 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(test_validator._multisig_leg_ok(
            {**leg, "cases": [
                {**leg["cases"][11],
                 "signers": ["member_a", "mallory"]}
                if i == 11 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(test_validator._multisig_leg_ok(
            {**leg, "over_multisig_decoded": {
                **leg["over_multisig_decoded"], "m": 3}}))
        self.assertFalse(test_validator._multisig_leg_ok(
            {**leg, "dst_amount_after":
             test_validator.MULTISIG_FIRST_AMOUNT
             + test_validator.MULTISIG_SECOND_AMOUNT}))
        self.assertFalse(test_validator._multisig_leg_ok(
            {**leg, "multisig_len": 165}))
        self.assertFalse(test_validator._multisig_leg_ok(
            {**leg, "members":
             ["member-a", "member-a", "member-c"]}))
        # The Token-2022 gate wants Token-2022 named as
        # the token program; the SPL leg does not pass it.
        leg_2022 = {
            **leg,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID}
        self.assertTrue(test_validator._multisig_leg_ok(
            leg_2022, behavior.TOKEN_2022_PROGRAM_ID))
        self.assertFalse(test_validator._multisig_leg_ok(
            leg, behavior.TOKEN_2022_PROGRAM_ID))

    def test_multisig_authority_case_shapes(self):
        addresses = {
            role: bytes([n]) * 32 for n, role in enumerate((
                "multisig", "mint", "src", "dst", "member_a",
                "member_b", "member_c", "mallory", "holder",
                "new_authority"), start=71)}
        cases = test_validator.multisig_authority_cases(
            addresses)
        labels = [
            "mint-one-member", "mint-member-and-nonmember",
            "mint-duplicate-member", "mint-two-members",
            "mint-other-two-members", "freeze-one-member",
            "freeze-two-members", "transfer-from-frozen",
            "thaw-one-member", "thaw-two-members",
            "set-mint-authority-one-member",
            "set-mint-authority-two-members",
            "mint-by-former-multisig",
            "mint-by-new-authority",
            "freeze-after-mint-rotation-two-members",
            "thaw-after-mint-rotation-two-members"]
        self.assertEqual([label for label, *_ in cases],
                         labels)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [False, False, False, True, True, False, True,
             False, False, True, False, True, False, True,
             True, True])
        self.assertEqual(
            [signers for *_x, signers, _m in cases],
            [("member_a",), ("member_a", "mallory"),
             ("member_a",), ("member_a", "member_b"),
             ("member_b", "member_c"), ("member_a",),
             ("member_a", "member_c"), ("holder",),
             ("member_b",), ("member_a", "member_b"),
             ("member_c",), ("member_a", "member_c"),
             ("member_a", "member_b"), ("new_authority",),
             ("member_b", "member_c"),
             ("member_a", "member_c")])
        token_key = chain.b58decode(behavior.TOKEN_PROGRAM_ID)
        # MintTo under the multisig authority:
        # mint/dst/authority, then the member signers.
        pid, accounts, data = cases[3][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(
            data, bytes([7]) + struct.pack(
                "<Q",
                test_validator.MULTISIG_AUTHORITY_FIRST_MINT))
        self.assertEqual(accounts, [
            (addresses["mint"], False, True),
            (addresses["src"], False, True),
            (addresses["multisig"], False, False),
            (addresses["member_a"], True, False),
            (addresses["member_b"], True, False)])
        # The duplicate case lists member_a twice, both
        # flagged signer; only one distinct member signs.
        self.assertEqual(
            cases[2][1][1],
            [*accounts[:4],
             (addresses["member_a"], True, False)])
        # FreezeAccount and ThawAccount differ only in
        # the discriminant byte and the signer pair.
        pid, accounts, data = cases[6][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(data, bytes([10]))
        self.assertEqual(accounts, [
            (addresses["src"], False, True),
            (addresses["mint"], False, False),
            (addresses["multisig"], False, False),
            (addresses["member_a"], True, False),
            (addresses["member_c"], True, False)])
        self.assertEqual(cases[9][1][2], bytes([11]))
        self.assertEqual(
            cases[9][1][1],
            [*accounts[:4],
             (addresses["member_b"], True, False)])
        # The frozen transfer names the holder as
        # authority and signer, so its refusal is the
        # frozen state, not a missing signature.
        pid, accounts, data = cases[7][1]
        self.assertEqual(
            data, bytes([12]) + struct.pack("<Q", 1)
            + bytes([behavior.DECIMALS]))
        self.assertEqual(accounts, [
            (addresses["src"], False, True),
            (addresses["mint"], False, False),
            (addresses["dst"], False, True),
            (addresses["holder"], False, False),
            (addresses["holder"], True, False)])
        # SetAuthority (mint tokens) to the new single
        # authority: one-byte COption tag plus pubkey.
        pid, accounts, data = cases[11][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(
            data, bytes([6, 0, 1])
            + addresses["new_authority"])
        self.assertEqual(accounts, [
            (addresses["mint"], False, True),
            (addresses["multisig"], False, False),
            (addresses["member_a"], True, False),
            (addresses["member_c"], True, False)])
        # After the rotation the former multisig mints
        # with the same shape as the succeeding
        # two-member mint, and the new authority mints
        # as a single signer with no member accounts.
        self.assertEqual(cases[12][1][1], cases[3][1][1])
        pid, accounts, data = cases[13][1]
        self.assertEqual(
            data, bytes([7]) + struct.pack(
                "<Q",
                test_validator
                .MULTISIG_AUTHORITY_ROTATED_MINT))
        self.assertEqual(accounts, [
            (addresses["mint"], False, True),
            (addresses["src"], False, True),
            (addresses["new_authority"], True, False)])
        # Modeled state: refusals move nothing, supply
        # is the source balance throughout (the
        # destination never receives), the source is
        # frozen only between a freeze and its thaw,
        # and the mint authority moves exactly at the
        # rotation while the freeze authority never
        # leaves the multisig.
        models = [model for *_x, model in cases]
        for model in models:
            self.assertEqual(model["supply"],
                             model["src_amount"])
            self.assertEqual(model["dst_amount"], 0)
            self.assertEqual(model["freeze_authority"],
                             "multisig")
        self.assertEqual(
            [m["supply"] for m in models],
            [0, 0, 0,
             test_validator.MULTISIG_AUTHORITY_FIRST_MINT]
            + [test_validator.MULTISIG_AUTHORITY_FIRST_MINT
               + test_validator
               .MULTISIG_AUTHORITY_SECOND_MINT] * 9
            + [test_validator.MULTISIG_AUTHORITY_FIRST_MINT
               + test_validator
               .MULTISIG_AUTHORITY_SECOND_MINT
               + test_validator
               .MULTISIG_AUTHORITY_ROTATED_MINT] * 3)
        self.assertEqual(
            [m["src_state"] for m in models],
            [1] * 6 + [2] * 3 + [1] * 5 + [2, 1])
        self.assertEqual(
            [m["mint_authority"] for m in models],
            ["multisig"] * 11 + ["new_authority"] * 5)
        # The Token-2022 variant names Token-2022 as the
        # program of every instruction, nothing else
        # moving.
        cases_2022 = \
            test_validator.multisig_authority_cases(
                addresses, behavior.TOKEN_2022_PROGRAM_ID)
        self.assertEqual(
            [label for label, *_ in cases_2022], labels)
        for (_l, ix, *_rest), (_l2, ix_2022, *_rest2) in \
                zip(cases, cases_2022, strict=True):
            self.assertEqual(
                ix_2022[0],
                chain.b58decode(
                    behavior.TOKEN_2022_PROGRAM_ID))
            self.assertEqual(ix_2022[1:], ix[1:])

    def test_multisig_authority_leg_gate(self):
        labels = [
            "mint-one-member", "mint-member-and-nonmember",
            "mint-duplicate-member", "mint-two-members",
            "mint-other-two-members", "freeze-one-member",
            "freeze-two-members", "transfer-from-frozen",
            "thaw-one-member", "thaw-two-members",
            "set-mint-authority-one-member",
            "set-mint-authority-two-members",
            "mint-by-former-multisig",
            "mint-by-new-authority",
            "freeze-after-mint-rotation-two-members",
            "thaw-after-mint-rotation-two-members"]
        oks = [False, False, False, True, True, False,
               True, False, False, True, False, True, False,
               True, True, True]
        kinds = ["MissingRequiredSignature",
                 "MissingRequiredSignature",
                 "MissingRequiredSignature", None, None,
                 "MissingRequiredSignature", None, "Custom",
                 "MissingRequiredSignature", None,
                 "MissingRequiredSignature", None, "Custom",
                 None, None, None]
        signers = [["member_a"], ["member_a", "mallory"],
                   ["member_a"], ["member_a", "member_b"],
                   ["member_b", "member_c"], ["member_a"],
                   ["member_a", "member_c"], ["holder"],
                   ["member_b"], ["member_a", "member_b"],
                   ["member_c"], ["member_a", "member_c"],
                   ["member_a", "member_b"],
                   ["new_authority"],
                   ["member_b", "member_c"],
                   ["member_a", "member_c"]]
        supply_after = (
            test_validator.MULTISIG_AUTHORITY_FIRST_MINT
            + test_validator.MULTISIG_AUTHORITY_SECOND_MINT
            + test_validator
            .MULTISIG_AUTHORITY_ROTATED_MINT)
        leg = {
            "all_agree": True, "pre_state_match": True,
            "token_program_id": behavior.TOKEN_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": test_validator.MULTISIG_M,
            "multisig_n": 3,
            "members": ["member-a", "member-b",
                        "member-c"],
            "multisig_account": "multisig",
            "src_owner": "holder", "dst_owner": "holder",
            "new_authority": "new-authority",
            "mint_authority_before": "multisig",
            "mint_authority_after": "new-authority",
            "freeze_authority": "multisig",
            "cases": [{"label": label, "actual_ok": ok,
                       "error_kind": kind,
                       "signers": case_signers,
                       "unchanged": not ok,
                       "state_match": True}
                      for label, ok, kind, case_signers in
                      zip(labels, oks, kinds, signers,
                          strict=True)],
            "multisig_bytes_match": True,
            "mint_bytes_match": True,
            "src_bytes_match": True,
            "dst_bytes_match": True,
            "first_mint":
                test_validator
                .MULTISIG_AUTHORITY_FIRST_MINT,
            "second_mint":
                test_validator
                .MULTISIG_AUTHORITY_SECOND_MINT,
            "rotated_mint":
                test_validator
                .MULTISIG_AUTHORITY_ROTATED_MINT,
            "supply_after": supply_after,
            "src_amount_after": supply_after,
            "dst_amount_after": 0,
            "src_state_after": 1,
            "mint_decoded": {
                "supply": supply_after,
                "mint_authority": "new-authority",
                "freeze_authority": "multisig"},
            "src_decoded": {"amount": supply_after,
                            "state": 1},
            "dst_decoded": {"amount": 0}}
        self.assertTrue(
            test_validator._multisig_authority_leg_ok(leg))
        # A threshold refusal that moved state, the
        # former multisig minting after the rotation, a
        # freeze authority that moved with the mint
        # authority, a new authority who is also a
        # member, a source left frozen, or supply that
        # is not the source balance each fail the gate.
        self.assertFalse(
            test_validator._multisig_authority_leg_ok(
                {**leg, "cases": [
                    {**leg["cases"][0], "unchanged": False}
                    if i == 0 else case
                    for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(
            test_validator._multisig_authority_leg_ok(
                {**leg, "cases": [
                    {**leg["cases"][12],
                     "actual_ok": True, "error_kind": None,
                     "unchanged": False}
                    if i == 12 else case
                    for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(
            test_validator._multisig_authority_leg_ok(
                {**leg, "mint_decoded": {
                    **leg["mint_decoded"],
                    "freeze_authority": "new-authority"}}))
        self.assertFalse(
            test_validator._multisig_authority_leg_ok(
                {**leg, "new_authority": "member-a",
                 "mint_authority_after": "member-a",
                 "mint_decoded": {
                     **leg["mint_decoded"],
                     "mint_authority": "member-a"}}))
        self.assertFalse(
            test_validator._multisig_authority_leg_ok(
                {**leg, "src_state_after": 2,
                 "src_decoded": {
                     **leg["src_decoded"], "state": 2}}))
        self.assertFalse(
            test_validator._multisig_authority_leg_ok(
                {**leg, "supply_after": supply_after + 1}))
        # The Token-2022 gate wants Token-2022 named as
        # the token program; the SPL leg does not pass
        # it.
        leg_2022 = {
            **leg,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID}
        self.assertTrue(
            test_validator._multisig_authority_leg_ok(
                leg_2022, behavior.TOKEN_2022_PROGRAM_ID))
        self.assertFalse(
            test_validator._multisig_authority_leg_ok(
                leg, behavior.TOKEN_2022_PROGRAM_ID))

    def test_multisig_delegate_close_case_shapes(self):
        addresses = {
            role: bytes([n]) * 32 for n, role in enumerate((
                "multisig", "mint", "src", "dst",
                "rent_destination", "member_a", "member_b",
                "member_c", "mallory", "holder",
                "new_authority"), start=91)}
        cases = test_validator.multisig_delegate_close_cases(
            addresses)
        labels = [
            "approve-multisig-delegate",
            "delegate-transfer-one-member",
            "delegate-transfer-member-and-nonmember",
            "delegate-transfer-duplicate-member",
            "delegate-transfer-two-members",
            "delegate-transfer-over-delegated-amount",
            "delegate-transfer-other-two-members",
            "revoke-delegate-by-holder",
            "delegate-transfer-after-revoke",
            "transfer-all-back-by-holder",
            "set-close-authority-by-holder",
            "close-by-holder",
            "close-one-member",
            "close-member-and-nonmember",
            "close-duplicate-member",
            "set-close-authority-one-member",
            "set-close-authority-two-members",
            "close-by-former-multisig",
            "close-by-new-authority"]
        self.assertEqual([label for label, *_ in cases],
                         labels)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [True, False, False, False, True, False, True,
             True, False, True, True, False, False, False,
             False, False, True, False, True])
        self.assertEqual(
            [signers for *_x, signers, _m in cases],
            [("holder",), ("member_a",),
             ("member_a", "mallory"), ("member_a",),
             ("member_a", "member_b"),
             ("member_b", "member_c"),
             ("member_b", "member_c"), ("holder",),
             ("member_a", "member_b"), ("holder",),
             ("holder",), ("holder",), ("member_a",),
             ("member_a", "mallory"), ("member_a",),
             ("member_c",), ("member_a", "member_c"),
             ("member_a", "member_b"), ("new_authority",)])
        token_key = chain.b58decode(behavior.TOKEN_PROGRAM_ID)
        # Approve: source, delegate (readonly, unsigned),
        # holder signer; the multisig is the delegate.
        pid, accounts, data = cases[0][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(
            data, bytes([4]) + struct.pack(
                "<Q",
                test_validator
                .MULTISIG_DELEGATE_APPROVED_AMOUNT))
        self.assertEqual(accounts, [
            (addresses["src"], False, True),
            (addresses["multisig"], False, False),
            (addresses["holder"], True, False)])
        # Delegate TransferChecked names the multisig as
        # authority, then the member signers; the
        # over-delegated case asks one more than the
        # remaining delegated amount.
        pid, accounts, data = cases[4][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(
            data, bytes([12]) + struct.pack(
                "<Q",
                test_validator
                .MULTISIG_DELEGATE_FIRST_AMOUNT)
            + bytes([behavior.DECIMALS]))
        self.assertEqual(accounts, [
            (addresses["src"], False, True),
            (addresses["mint"], False, False),
            (addresses["dst"], False, True),
            (addresses["multisig"], False, False),
            (addresses["member_a"], True, False),
            (addresses["member_b"], True, False)])
        remaining = (
            test_validator.MULTISIG_DELEGATE_APPROVED_AMOUNT
            - test_validator.MULTISIG_DELEGATE_FIRST_AMOUNT)
        self.assertEqual(
            cases[5][1][2],
            bytes([12]) + struct.pack("<Q", remaining + 1)
            + bytes([behavior.DECIMALS]))
        self.assertLess(
            remaining + 1,
            test_validator.MULTISIG_DELEGATE_SRC_AMOUNT
            - test_validator.MULTISIG_DELEGATE_FIRST_AMOUNT)
        # Revoke is the holder alone.
        self.assertEqual(cases[7][1][2], bytes([5]))
        self.assertEqual(cases[7][1][1], [
            (addresses["src"], False, True),
            (addresses["holder"], True, False)])
        # SetAuthority type 3 by the holder to the
        # multisig, then by two members to the new
        # authority: one-byte COption tag plus pubkey.
        pid, accounts, data = cases[10][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(
            data, bytes([6, 3, 1]) + addresses["multisig"])
        self.assertEqual(accounts, [
            (addresses["src"], False, True),
            (addresses["holder"], True, False)])
        pid, accounts, data = cases[16][1]
        self.assertEqual(
            data,
            bytes([6, 3, 1]) + addresses["new_authority"])
        self.assertEqual(accounts, [
            (addresses["src"], False, True),
            (addresses["multisig"], False, False),
            (addresses["member_a"], True, False),
            (addresses["member_c"], True, False)])
        # CloseAccount: source, rent destination,
        # authority, then member signers; the final
        # close is the new authority as single signer.
        pid, accounts, data = cases[12][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(data, bytes([9]))
        self.assertEqual(accounts, [
            (addresses["src"], False, True),
            (addresses["rent_destination"], False, True),
            (addresses["multisig"], False, False),
            (addresses["member_a"], True, False)])
        self.assertEqual(cases[18][1][1], [
            (addresses["src"], False, True),
            (addresses["rent_destination"], False, True),
            (addresses["new_authority"], True, False)])
        # Modeled state: supply is conserved in
        # source plus destination throughout, the
        # delegate holds exactly the approved amount
        # less the two spends until Revoke clears it,
        # the close authority moves holder-set
        # multisig then new authority, and only the
        # final case closes the source.
        models = [model for *_x, model in cases]
        supply = (
            test_validator.MULTISIG_DELEGATE_SRC_AMOUNT
            + test_validator
            .MULTISIG_DELEGATE_DST_AMOUNT_BEFORE)
        for model in models:
            self.assertEqual(model["supply"], supply)
            self.assertEqual(
                model["src_amount"] + model["dst_amount"],
                supply)
        self.assertEqual(
            [m["delegate"] for m in models],
            ["multisig"] * 7 + [None] * 12)
        self.assertEqual(
            [m["delegated_amount"] for m in models],
            [test_validator
             .MULTISIG_DELEGATE_APPROVED_AMOUNT] * 4
            + [remaining] * 2
            + [remaining
               - test_validator
               .MULTISIG_DELEGATE_SECOND_AMOUNT]
            + [0] * 12)
        self.assertEqual(
            [m["close_authority"] for m in models],
            [None] * 10 + ["multisig"] * 6
            + ["new_authority"] * 3)
        self.assertEqual(
            [m["src_closed"] for m in models],
            [False] * 18 + [True])
        self.assertEqual(models[-1]["src_amount"], 0)
        self.assertEqual(models[-1]["dst_amount"], supply)
        # The stale delegate slot after Revoke is the
        # one modeled difference between the pinned
        # programs; every instruction is otherwise the
        # same shape naming Token-2022.
        self.assertEqual(
            [m["delegate_stale"] for m in models],
            [None] * 7 + ["multisig"] * 12)
        cases_2022 = \
            test_validator.multisig_delegate_close_cases(
                addresses, behavior.TOKEN_2022_PROGRAM_ID)
        self.assertEqual(
            [label for label, *_ in cases_2022], labels)
        for (_l, ix, *_rest, model), \
                (_l2, ix_2022, *_rest2, model_2022) in \
                zip(cases, cases_2022, strict=True):
            self.assertEqual(
                ix_2022[0],
                chain.b58decode(
                    behavior.TOKEN_2022_PROGRAM_ID))
            self.assertEqual(ix_2022[1:], ix[1:])
            self.assertEqual(
                {**model_2022, "delegate_stale":
                    model["delegate_stale"]},
                model)
            self.assertIsNone(model_2022["delegate_stale"])

    def test_multisig_delegate_close_leg_gate(self):
        labels = [
            "approve-multisig-delegate",
            "delegate-transfer-one-member",
            "delegate-transfer-member-and-nonmember",
            "delegate-transfer-duplicate-member",
            "delegate-transfer-two-members",
            "delegate-transfer-over-delegated-amount",
            "delegate-transfer-other-two-members",
            "revoke-delegate-by-holder",
            "delegate-transfer-after-revoke",
            "transfer-all-back-by-holder",
            "set-close-authority-by-holder",
            "close-by-holder",
            "close-one-member",
            "close-member-and-nonmember",
            "close-duplicate-member",
            "set-close-authority-one-member",
            "set-close-authority-two-members",
            "close-by-former-multisig",
            "close-by-new-authority"]
        oks = [True, False, False, False, True, False,
               True, True, False, True, True, False,
               False, False, False, False, True, False,
               True]
        kinds = [None, "MissingRequiredSignature",
                 "MissingRequiredSignature",
                 "MissingRequiredSignature", None, "Custom",
                 None, None, "Custom", None, None, "Custom",
                 "MissingRequiredSignature",
                 "MissingRequiredSignature",
                 "MissingRequiredSignature",
                 "MissingRequiredSignature", None, "Custom",
                 None]
        signers = [["holder"], ["member_a"],
                   ["member_a", "mallory"], ["member_a"],
                   ["member_a", "member_b"],
                   ["member_b", "member_c"],
                   ["member_b", "member_c"], ["holder"],
                   ["member_a", "member_b"], ["holder"],
                   ["holder"], ["holder"], ["member_a"],
                   ["member_a", "mallory"], ["member_a"],
                   ["member_c"], ["member_a", "member_c"],
                   ["member_a", "member_b"],
                   ["new_authority"]]
        supply = (
            test_validator.MULTISIG_DELEGATE_SRC_AMOUNT
            + test_validator
            .MULTISIG_DELEGATE_DST_AMOUNT_BEFORE)
        leg = {
            "all_agree": True, "pre_state_match": True,
            "token_program_id": behavior.TOKEN_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": test_validator.MULTISIG_M,
            "multisig_n": 3,
            "members": ["member-a", "member-b",
                        "member-c"],
            "multisig_account": "multisig",
            "src": "src", "dst": "dst",
            "src_owner": "holder", "dst_owner": "holder",
            "delegate_account": "multisig",
            "close_authority_set_to": "multisig",
            "close_authority_after": "new-authority",
            "new_authority": "new-authority",
            "rent_destination": "rent-destination",
            "cases": [{"label": label, "actual_ok": ok,
                       "error_kind": kind,
                       "signers": case_signers,
                       "unchanged": not ok,
                       "state_match": True,
                       "lamports_match": True}
                      for label, ok, kind, case_signers in
                      zip(labels, oks, kinds, signers,
                          strict=True)],
            "multisig_bytes_match": True,
            "mint_bytes_match": True,
            "src_bytes_match": True,
            "dst_bytes_match": True,
            "approved_amount":
                test_validator
                .MULTISIG_DELEGATE_APPROVED_AMOUNT,
            "first_amount":
                test_validator
                .MULTISIG_DELEGATE_FIRST_AMOUNT,
            "second_amount":
                test_validator
                .MULTISIG_DELEGATE_SECOND_AMOUNT,
            "src_amount_before":
                test_validator.MULTISIG_DELEGATE_SRC_AMOUNT,
            "dst_amount_before":
                test_validator
                .MULTISIG_DELEGATE_DST_AMOUNT_BEFORE,
            "supply_after": supply,
            "src_amount_after": 0,
            "dst_amount_after": supply,
            "src_closed": True,
            "src_decoded": None,
            "mint_decoded": {"supply": supply},
            "dst_decoded": {"amount": supply},
            "src_lamports_before_close": 2_039_280,
            "rent_destination_lamports_before": 0,
            "rent_destination_lamports_after": 2_039_280,
            "rent_destination_lamports_delta": 2_039_280}
        self.assertTrue(
            test_validator
            ._multisig_delegate_close_leg_ok(leg))
        # A threshold refusal that moved state, the
        # over-delegated transfer succeeding, the
        # holder closing after setting the close
        # authority, the former multisig closing after
        # rotation, a new authority who is also a
        # member, rent landing short, or the source
        # left open each fail the gate.
        for index in (1, 5, 11, 17):
            self.assertFalse(
                test_validator
                ._multisig_delegate_close_leg_ok(
                    {**leg, "cases": [
                        {**leg["cases"][index],
                         "actual_ok": True,
                         "error_kind": None,
                         "unchanged": False}
                        if i == index else case
                        for i, case in
                        enumerate(leg["cases"])]}))
        self.assertFalse(
            test_validator._multisig_delegate_close_leg_ok(
                {**leg, "new_authority": "member-a",
                 "close_authority_after": "member-a"}))
        self.assertFalse(
            test_validator._multisig_delegate_close_leg_ok(
                {**leg,
                 "rent_destination_lamports_delta":
                     leg["src_lamports_before_close"] - 1}))
        self.assertFalse(
            test_validator._multisig_delegate_close_leg_ok(
                {**leg, "src_closed": False}))
        # The Token-2022 gate wants Token-2022 named as
        # the token program; the SPL leg does not pass
        # it.
        leg_2022 = {
            **leg,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID}
        self.assertTrue(
            test_validator._multisig_delegate_close_leg_ok(
                leg_2022, behavior.TOKEN_2022_PROGRAM_ID))
        self.assertFalse(
            test_validator._multisig_delegate_close_leg_ok(
                leg, behavior.TOKEN_2022_PROGRAM_ID))

    def test_multisig_owner_delegate_case_shapes(self):
        addresses = {
            role: bytes([n]) * 32 for n, role in enumerate((
                "multisig", "mint", "src", "dst",
                "member_a", "member_b", "member_c",
                "mallory", "delegate"), start=111)}
        cases = test_validator.multisig_owner_delegate_cases(
            addresses)
        labels = [
            "approve-one-member",
            "approve-member-and-nonmember",
            "approve-duplicate-member",
            "approve-two-members",
            "delegate-transfer-over-delegated-amount",
            "delegate-transfer",
            "approve-overwrite-two-members",
            "delegate-transfer-over-overwritten-amount",
            "revoke-one-member",
            "revoke-member-and-nonmember",
            "revoke-duplicate-member",
            "revoke-two-members",
            "delegate-transfer-after-revoke",
            "approve-again-two-members",
            "delegate-transfer-full-delegated-amount",
            "owner-transfer-one-member",
            "owner-transfer-two-members"]
        self.assertEqual([label for label, *_ in cases],
                         labels)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [False, False, False, True, False, True, True,
             False, False, False, False, True, False, True,
             True, False, True])
        self.assertEqual(
            [signers for *_x, signers, _m in cases],
            [("member_a",), ("member_a", "mallory"),
             ("member_a",), ("member_a", "member_b"),
             ("delegate",), ("delegate",),
             ("member_b", "member_c"), ("delegate",),
             ("member_a",), ("member_a", "mallory"),
             ("member_b",), ("member_b", "member_c"),
             ("delegate",), ("member_a", "member_c"),
             ("delegate",), ("member_a",),
             ("member_a", "member_b")])
        token_key = chain.b58decode(behavior.TOKEN_PROGRAM_ID)
        # Approve under a multisig owner: source,
        # delegate (readonly, unsigned), the multisig
        # account unsigned, then the member signers.
        pid, accounts, data = cases[3][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(
            data, bytes([4]) + struct.pack(
                "<Q",
                test_validator
                .MULTISIG_OWNER_DELEGATE_APPROVED_AMOUNT))
        self.assertEqual(accounts, [
            (addresses["src"], False, True),
            (addresses["delegate"], False, False),
            (addresses["multisig"], False, False),
            (addresses["member_a"], True, False),
            (addresses["member_b"], True, False)])
        # The delegate spends alone: TransferChecked
        # names the delegate as authority and again as
        # the signer; the over-delegated case asks one
        # more than the approved amount, which the
        # balance still covers.
        pid, accounts, data = cases[5][1]
        self.assertEqual(
            data, bytes([12]) + struct.pack(
                "<Q",
                test_validator
                .MULTISIG_OWNER_DELEGATE_FIRST_AMOUNT)
            + bytes([behavior.DECIMALS]))
        self.assertEqual(accounts, [
            (addresses["src"], False, True),
            (addresses["mint"], False, False),
            (addresses["dst"], False, True),
            (addresses["delegate"], False, False),
            (addresses["delegate"], True, False)])
        self.assertEqual(
            cases[4][1][2],
            bytes([12]) + struct.pack(
                "<Q",
                test_validator
                .MULTISIG_OWNER_DELEGATE_APPROVED_AMOUNT + 1)
            + bytes([behavior.DECIMALS]))
        self.assertLess(
            test_validator
            .MULTISIG_OWNER_DELEGATE_APPROVED_AMOUNT + 1,
            test_validator
            .MULTISIG_OWNER_DELEGATE_SRC_AMOUNT)
        # The overwrite Approve is below the remaining
        # delegated amount, so the refusal after it
        # separates replace from add; Revoke lists the
        # multisig unsigned, then the member signers.
        remaining = (
            test_validator
            .MULTISIG_OWNER_DELEGATE_APPROVED_AMOUNT
            - test_validator
            .MULTISIG_OWNER_DELEGATE_FIRST_AMOUNT)
        self.assertLess(
            test_validator
            .MULTISIG_OWNER_DELEGATE_OVERWRITE_AMOUNT,
            remaining)
        self.assertEqual(
            cases[7][1][2],
            bytes([12]) + struct.pack(
                "<Q",
                test_validator
                .MULTISIG_OWNER_DELEGATE_OVERWRITE_AMOUNT + 1)
            + bytes([behavior.DECIMALS]))
        self.assertEqual(cases[11][1][2], bytes([5]))
        self.assertEqual(cases[11][1][1], [
            (addresses["src"], False, True),
            (addresses["multisig"], False, False),
            (addresses["member_b"], True, False),
            (addresses["member_c"], True, False)])
        # Modeled state: supply is conserved in source
        # plus destination throughout, the delegated
        # amount is replaced (not added to) by the
        # overwrite, Revoke and the full re-approved
        # spend each clear the delegate, and the owner
        # transfer drains the source.
        models = [model for *_x, model in cases]
        supply = (
            test_validator
            .MULTISIG_OWNER_DELEGATE_SRC_AMOUNT
            + test_validator
            .MULTISIG_OWNER_DELEGATE_DST_AMOUNT_BEFORE)
        for model in models:
            self.assertEqual(model["supply"], supply)
            self.assertEqual(
                model["src_amount"] + model["dst_amount"],
                supply)
        self.assertEqual(
            [m["delegate"] for m in models],
            [None] * 3 + ["delegate"] * 8 + [None] * 2
            + ["delegate"] + [None] * 3)
        self.assertEqual(
            [m["delegated_amount"] for m in models],
            [0] * 3
            + [test_validator
               .MULTISIG_OWNER_DELEGATE_APPROVED_AMOUNT] * 2
            + [remaining]
            + [test_validator
               .MULTISIG_OWNER_DELEGATE_OVERWRITE_AMOUNT] * 5
            + [0] * 2
            + [test_validator
               .MULTISIG_OWNER_DELEGATE_REAPPROVED_AMOUNT]
            + [0] * 3)
        self.assertEqual(models[-1]["src_amount"], 0)
        self.assertEqual(models[-1]["dst_amount"], supply)
        # The stale delegate slot after a clear is the
        # one modeled difference between the pinned
        # programs; every instruction is otherwise the
        # same shape naming Token-2022.
        self.assertEqual(
            [m["delegate_stale"] for m in models],
            [None] * 11 + ["delegate"] * 2 + [None]
            + ["delegate"] * 3)
        cases_2022 = \
            test_validator.multisig_owner_delegate_cases(
                addresses, behavior.TOKEN_2022_PROGRAM_ID)
        self.assertEqual(
            [label for label, *_ in cases_2022], labels)
        for (_l, ix, *_rest, model), \
                (_l2, ix_2022, *_rest2, model_2022) in \
                zip(cases, cases_2022, strict=True):
            self.assertEqual(
                ix_2022[0],
                chain.b58decode(
                    behavior.TOKEN_2022_PROGRAM_ID))
            self.assertEqual(ix_2022[1:], ix[1:])
            self.assertEqual(
                {**model_2022, "delegate_stale":
                    model["delegate_stale"]},
                model)
            self.assertIsNone(model_2022["delegate_stale"])

    def test_multisig_owner_delegate_leg_gate(self):
        labels = [
            "approve-one-member",
            "approve-member-and-nonmember",
            "approve-duplicate-member",
            "approve-two-members",
            "delegate-transfer-over-delegated-amount",
            "delegate-transfer",
            "approve-overwrite-two-members",
            "delegate-transfer-over-overwritten-amount",
            "revoke-one-member",
            "revoke-member-and-nonmember",
            "revoke-duplicate-member",
            "revoke-two-members",
            "delegate-transfer-after-revoke",
            "approve-again-two-members",
            "delegate-transfer-full-delegated-amount",
            "owner-transfer-one-member",
            "owner-transfer-two-members"]
        oks = [False, False, False, True, False, True,
               True, False, False, False, False, True,
               False, True, True, False, True]
        kinds = ["MissingRequiredSignature",
                 "MissingRequiredSignature",
                 "MissingRequiredSignature", None, "Custom",
                 None, None, "Custom",
                 "MissingRequiredSignature",
                 "MissingRequiredSignature",
                 "MissingRequiredSignature", None, "Custom",
                 None, None, "MissingRequiredSignature",
                 None]
        signers = [["member_a"], ["member_a", "mallory"],
                   ["member_a"], ["member_a", "member_b"],
                   ["delegate"], ["delegate"],
                   ["member_b", "member_c"], ["delegate"],
                   ["member_a"], ["member_a", "mallory"],
                   ["member_b"], ["member_b", "member_c"],
                   ["delegate"], ["member_a", "member_c"],
                   ["delegate"], ["member_a"],
                   ["member_a", "member_b"]]
        supply = (
            test_validator
            .MULTISIG_OWNER_DELEGATE_SRC_AMOUNT
            + test_validator
            .MULTISIG_OWNER_DELEGATE_DST_AMOUNT_BEFORE)
        leg = {
            "all_agree": True, "pre_state_match": True,
            "token_program_id": behavior.TOKEN_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": test_validator.MULTISIG_M,
            "multisig_n": 3,
            "members": ["member-a", "member-b",
                        "member-c"],
            "multisig_account": "multisig",
            "src": "src", "dst": "dst",
            "src_owner": "multisig", "dst_owner": "holder",
            "delegate_account": "delegate",
            "cases": [{"label": label, "actual_ok": ok,
                       "error_kind": kind,
                       "signers": case_signers,
                       "unchanged": not ok,
                       "state_match": True,
                       "lamports_match": True}
                      for label, ok, kind, case_signers in
                      zip(labels, oks, kinds, signers,
                          strict=True)],
            "multisig_bytes_match": True,
            "mint_bytes_match": True,
            "src_bytes_match": True,
            "dst_bytes_match": True,
            "approved_amount":
                test_validator
                .MULTISIG_OWNER_DELEGATE_APPROVED_AMOUNT,
            "first_amount":
                test_validator
                .MULTISIG_OWNER_DELEGATE_FIRST_AMOUNT,
            "overwrite_amount":
                test_validator
                .MULTISIG_OWNER_DELEGATE_OVERWRITE_AMOUNT,
            "reapproved_amount":
                test_validator
                .MULTISIG_OWNER_DELEGATE_REAPPROVED_AMOUNT,
            "src_amount_before":
                test_validator
                .MULTISIG_OWNER_DELEGATE_SRC_AMOUNT,
            "dst_amount_before":
                test_validator
                .MULTISIG_OWNER_DELEGATE_DST_AMOUNT_BEFORE,
            "supply_after": supply,
            "src_amount_after": 0,
            "dst_amount_after": supply,
            "mint_decoded": {"supply": supply},
            "src_decoded": {"amount": 0, "delegate": None,
                            "delegated_amount": 0,
                            "owner": "multisig"},
            "dst_decoded": {"amount": supply}}
        self.assertTrue(
            test_validator
            ._multisig_owner_delegate_leg_ok(leg))
        # A threshold refusal that moved state, the
        # over-overwritten transfer succeeding, the
        # delegate spending after Revoke, a delegate
        # who is also a member, the delegate left set
        # after the full spend, or the source left
        # undrained each fail the gate.
        for index in (0, 7, 12):
            self.assertFalse(
                test_validator
                ._multisig_owner_delegate_leg_ok(
                    {**leg, "cases": [
                        {**leg["cases"][index],
                         "actual_ok": True,
                         "error_kind": None,
                         "unchanged": False}
                        if i == index else case
                        for i, case in
                        enumerate(leg["cases"])]}))
        self.assertFalse(
            test_validator._multisig_owner_delegate_leg_ok(
                {**leg, "delegate_account": "member-a"}))
        self.assertFalse(
            test_validator._multisig_owner_delegate_leg_ok(
                {**leg, "src_decoded": {
                    **leg["src_decoded"],
                    "delegate": "delegate"}}))
        self.assertFalse(
            test_validator._multisig_owner_delegate_leg_ok(
                {**leg, "src_amount_after": 1}))
        # The Token-2022 gate wants Token-2022 named as
        # the token program; the SPL leg does not pass
        # it.
        leg_2022 = {
            **leg,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID}
        self.assertTrue(
            test_validator._multisig_owner_delegate_leg_ok(
                leg_2022, behavior.TOKEN_2022_PROGRAM_ID))
        self.assertFalse(
            test_validator._multisig_owner_delegate_leg_ok(
                leg, behavior.TOKEN_2022_PROGRAM_ID))

    def test_multisig_set_authority_case_shapes(self):
        addresses = {
            role: bytes([n]) * 32 for n, role in enumerate((
                "multisig", "mint", "src", "dst",
                "member_a", "member_b", "member_c",
                "mallory", "holder", "freeze_key",
                "close_key"), start=121)}
        cases = test_validator.multisig_set_authority_cases(
            addresses)
        labels = [
            "set-freeze-authority-one-member",
            "set-freeze-authority-member-and-nonmember",
            "set-freeze-authority-duplicate-member",
            "set-freeze-authority-two-members",
            "freeze-by-former-multisig",
            "freeze-by-new-authority",
            "set-account-owner-while-frozen",
            "thaw-by-new-authority",
            "set-close-authority-one-member",
            "set-close-authority-two-members",
            "clear-close-authority-by-owner",
            "clear-close-authority-by-close-authority",
            "set-account-owner-one-member",
            "set-account-owner-duplicate-member",
            "set-account-owner-two-members",
            "transfer-by-former-multisig-owner",
            "transfer-by-new-owner",
            "clear-mint-authority-one-member",
            "clear-mint-authority-duplicate-member",
            "clear-mint-authority-two-members",
            "mint-by-former-multisig",
            "set-mint-authority-after-clear",
            "set-freeze-authority-back-by-single-key",
            "clear-freeze-authority-one-member",
            "clear-freeze-authority-two-members",
            "freeze-after-clear",
            "set-freeze-authority-after-clear"]
        self.assertEqual([label for label, *_ in cases],
                         labels)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [False, False, False, True, False, True, False,
             True, False, True, False, True, False, False,
             True, False, True, False, False, True, False,
             False, True, False, True, False, False])
        self.assertEqual(
            [signers for *_x, signers, _m in cases],
            [("member_a",), ("member_a", "mallory"),
             ("member_a",), ("member_a", "member_b"),
             ("member_a", "member_b"), ("freeze_key",),
             ("member_a", "member_b"), ("freeze_key",),
             ("member_c",), ("member_a", "member_c"),
             ("member_a", "member_b"), ("close_key",),
             ("member_a",), ("member_b",),
             ("member_b", "member_c"),
             ("member_a", "member_b"), ("holder",),
             ("member_a",), ("member_c",),
             ("member_a", "member_c"),
             ("member_a", "member_b"),
             ("member_a", "member_b"), ("freeze_key",),
             ("member_b",), ("member_b", "member_c"),
             ("member_a", "member_b"),
             ("member_a", "member_b")])
        token_key = chain.b58decode(behavior.TOKEN_PROGRAM_ID)
        # SetAuthority type 1 under the multisig freeze
        # authority: mint, the multisig account
        # unsigned, then the member signers; data is
        # [6, type, COption tag] plus the new pubkey.
        pid, accounts, data = cases[3][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(
            data, bytes([6, 1, 1]) + addresses["freeze_key"])
        self.assertEqual(accounts, [
            (addresses["mint"], False, True),
            (addresses["multisig"], False, False),
            (addresses["member_a"], True, False),
            (addresses["member_b"], True, False)])
        # Clearing is the same instruction with a zero
        # COption tag and no pubkey; the account-owner
        # rotation is type 2 on the source account.
        self.assertEqual(cases[19][1][2], bytes([6, 0, 0]))
        self.assertEqual(cases[24][1][2], bytes([6, 1, 0]))
        self.assertEqual(cases[11][1][2], bytes([6, 3, 0]))
        self.assertEqual(
            cases[14][1][2],
            bytes([6, 2, 1]) + addresses["holder"])
        self.assertEqual(cases[14][1][1][0],
                         (addresses["src"], False, True))
        # The single-key clear lists the close
        # authority itself as signer, no member
        # signers after it.
        self.assertEqual(cases[11][1][1], [
            (addresses["src"], False, True),
            (addresses["close_key"], True, False)])
        # Modeled state: supply is conserved in source
        # plus destination throughout, each authority
        # field moves exactly where the cases say, and
        # the mint and freeze authorities end cleared.
        models = [model for *_x, model in cases]
        supply = (
            test_validator
            .MULTISIG_SET_AUTHORITY_SRC_AMOUNT
            + test_validator
            .MULTISIG_SET_AUTHORITY_DST_AMOUNT_BEFORE)
        for model in models:
            self.assertEqual(model["supply"], supply)
            self.assertEqual(
                model["src_amount"] + model["dst_amount"],
                supply)
        self.assertEqual(
            [m["freeze_authority"] for m in models],
            ["multisig"] * 3 + ["freeze_key"] * 19
            + ["multisig"] * 2 + [None] * 3)
        self.assertEqual(
            [m["mint_authority"] for m in models],
            ["multisig"] * 19 + [None] * 8)
        self.assertEqual(
            [m["src_owner"] for m in models],
            ["multisig"] * 14 + ["holder"] * 13)
        self.assertEqual(
            [m["close_authority"] for m in models],
            [None] * 9 + ["close_key"] * 2 + [None] * 16)
        self.assertEqual(
            [m["src_state"] for m in models],
            [1] * 5 + [2] * 2 + [1] * 20)
        # The stale cleared-slot bytes are the one
        # modeled difference between the pinned
        # programs; every instruction is otherwise the
        # same shape naming Token-2022.
        self.assertEqual(
            [m["close_authority_stale"] for m in models],
            [None] * 11 + ["close_key"] * 16)
        self.assertEqual(
            [m["mint_authority_stale"] for m in models],
            [None] * 19 + ["multisig"] * 8)
        self.assertEqual(
            [m["freeze_authority_stale"] for m in models],
            [None] * 24 + ["multisig"] * 3)
        cases_2022 = \
            test_validator.multisig_set_authority_cases(
                addresses, behavior.TOKEN_2022_PROGRAM_ID)
        self.assertEqual(
            [label for label, *_ in cases_2022], labels)
        stale_fields = ("mint_authority_stale",
                        "freeze_authority_stale",
                        "close_authority_stale")
        for (_l, ix, *_rest, model), \
                (_l2, ix_2022, *_rest2, model_2022) in \
                zip(cases, cases_2022, strict=True):
            self.assertEqual(
                ix_2022[0],
                chain.b58decode(
                    behavior.TOKEN_2022_PROGRAM_ID))
            self.assertEqual(ix_2022[1:], ix[1:])
            self.assertEqual(
                {**model_2022,
                 **{field: model[field]
                    for field in stale_fields}},
                model)
            for field in stale_fields:
                self.assertIsNone(model_2022[field])

    def test_multisig_set_authority_leg_gate(self):
        labels = [
            "set-freeze-authority-one-member",
            "set-freeze-authority-member-and-nonmember",
            "set-freeze-authority-duplicate-member",
            "set-freeze-authority-two-members",
            "freeze-by-former-multisig",
            "freeze-by-new-authority",
            "set-account-owner-while-frozen",
            "thaw-by-new-authority",
            "set-close-authority-one-member",
            "set-close-authority-two-members",
            "clear-close-authority-by-owner",
            "clear-close-authority-by-close-authority",
            "set-account-owner-one-member",
            "set-account-owner-duplicate-member",
            "set-account-owner-two-members",
            "transfer-by-former-multisig-owner",
            "transfer-by-new-owner",
            "clear-mint-authority-one-member",
            "clear-mint-authority-duplicate-member",
            "clear-mint-authority-two-members",
            "mint-by-former-multisig",
            "set-mint-authority-after-clear",
            "set-freeze-authority-back-by-single-key",
            "clear-freeze-authority-one-member",
            "clear-freeze-authority-two-members",
            "freeze-after-clear",
            "set-freeze-authority-after-clear"]
        oks = [False, False, False, True, False, True,
               False, True, False, True, False, True,
               False, False, True, False, True, False,
               False, True, False, False, True, False,
               True, False, False]
        kinds = ["MissingRequiredSignature",
                 "MissingRequiredSignature",
                 "MissingRequiredSignature", None,
                 "Custom", None, "Custom", None,
                 "MissingRequiredSignature", None,
                 "Custom", None,
                 "MissingRequiredSignature",
                 "MissingRequiredSignature", None,
                 "Custom", None,
                 "MissingRequiredSignature",
                 "MissingRequiredSignature", None,
                 "Custom", "Custom", None,
                 "MissingRequiredSignature", None,
                 "Custom", "Custom"]
        signers = [["member_a"], ["member_a", "mallory"],
                   ["member_a"], ["member_a", "member_b"],
                   ["member_a", "member_b"], ["freeze_key"],
                   ["member_a", "member_b"], ["freeze_key"],
                   ["member_c"], ["member_a", "member_c"],
                   ["member_a", "member_b"], ["close_key"],
                   ["member_a"], ["member_b"],
                   ["member_b", "member_c"],
                   ["member_a", "member_b"], ["holder"],
                   ["member_a"], ["member_c"],
                   ["member_a", "member_c"],
                   ["member_a", "member_b"],
                   ["member_a", "member_b"], ["freeze_key"],
                   ["member_b"], ["member_b", "member_c"],
                   ["member_a", "member_b"],
                   ["member_a", "member_b"]]
        supply = (
            test_validator
            .MULTISIG_SET_AUTHORITY_SRC_AMOUNT
            + test_validator
            .MULTISIG_SET_AUTHORITY_DST_AMOUNT_BEFORE)
        src_after = (
            test_validator
            .MULTISIG_SET_AUTHORITY_SRC_AMOUNT
            - test_validator
            .MULTISIG_SET_AUTHORITY_TRANSFER_AMOUNT)
        dst_after = (
            test_validator
            .MULTISIG_SET_AUTHORITY_DST_AMOUNT_BEFORE
            + test_validator
            .MULTISIG_SET_AUTHORITY_TRANSFER_AMOUNT)
        leg = {
            "all_agree": True, "pre_state_match": True,
            "token_program_id": behavior.TOKEN_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": test_validator.MULTISIG_M,
            "multisig_n": 3,
            "members": ["member-a", "member-b",
                        "member-c"],
            "multisig_account": "multisig",
            "mint": "mint", "src": "src", "dst": "dst",
            "src_owner_before": "multisig",
            "src_owner_after": "holder",
            "dst_owner": "holder",
            "holder_account": "holder",
            "freeze_authority_account": "freeze-key",
            "close_authority_account": "close-key",
            "cases": [{"label": label, "actual_ok": ok,
                       "error_kind": kind,
                       "signers": case_signers,
                       "unchanged": not ok,
                       "state_match": True,
                       "lamports_match": True}
                      for label, ok, kind, case_signers in
                      zip(labels, oks, kinds, signers,
                          strict=True)],
            "multisig_bytes_match": True,
            "mint_bytes_match": True,
            "src_bytes_match": True,
            "dst_bytes_match": True,
            "transfer_amount":
                test_validator
                .MULTISIG_SET_AUTHORITY_TRANSFER_AMOUNT,
            "src_amount_before":
                test_validator
                .MULTISIG_SET_AUTHORITY_SRC_AMOUNT,
            "dst_amount_before":
                test_validator
                .MULTISIG_SET_AUTHORITY_DST_AMOUNT_BEFORE,
            "supply_after": supply,
            "src_amount_after": src_after,
            "dst_amount_after": dst_after,
            "mint_authority_after": None,
            "freeze_authority_after": None,
            "close_authority_after": None,
            "mint_decoded": {"supply": supply,
                             "mint_authority": None,
                             "freeze_authority": None},
            "src_decoded": {"amount": src_after,
                            "owner": "holder",
                            "close_authority": None},
            "dst_decoded": {"amount": dst_after}}
        self.assertTrue(
            test_validator
            ._multisig_set_authority_leg_ok(leg))
        # A threshold refusal that moved state, the
        # frozen owner rotation succeeding, the owner
        # clearing a set close authority, minting or
        # re-setting an authority after it was
        # cleared, a freeze key who is also a member,
        # or an authority left set at the end each
        # fail the gate.
        for index in (0, 6, 10, 20, 21, 26):
            self.assertFalse(
                test_validator
                ._multisig_set_authority_leg_ok(
                    {**leg, "cases": [
                        {**leg["cases"][index],
                         "actual_ok": True,
                         "error_kind": None,
                         "unchanged": False}
                        if i == index else case
                        for i, case in
                        enumerate(leg["cases"])]}))
        self.assertFalse(
            test_validator._multisig_set_authority_leg_ok(
                {**leg,
                 "freeze_authority_account": "member-a"}))
        self.assertFalse(
            test_validator._multisig_set_authority_leg_ok(
                {**leg, "mint_authority_after": "multisig"}))
        self.assertFalse(
            test_validator._multisig_set_authority_leg_ok(
                {**leg, "src_owner_after": "multisig"}))
        # The Token-2022 gate wants Token-2022 named as
        # the token program; the SPL leg does not pass
        # it.
        leg_2022 = {
            **leg,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID}
        self.assertTrue(
            test_validator._multisig_set_authority_leg_ok(
                leg_2022, behavior.TOKEN_2022_PROGRAM_ID))
        self.assertFalse(
            test_validator._multisig_set_authority_leg_ok(
                leg, behavior.TOKEN_2022_PROGRAM_ID))

    def test_multisig_checked_burn_case_shapes(self):
        addresses = {
            role: bytes([n]) * 32 for n, role in enumerate((
                "multisig", "mint", "src", "dst",
                "member_a", "member_b", "member_c",
                "mallory", "delegate"), start=141)}
        cases = test_validator.multisig_checked_burn_cases(
            addresses)
        labels = [
            "mint-checked-one-member",
            "mint-checked-member-and-nonmember",
            "mint-checked-duplicate-member",
            "mint-checked-wrong-decimals",
            "mint-checked-two-members",
            "approve-checked-one-member",
            "approve-checked-duplicate-member",
            "approve-checked-wrong-decimals",
            "approve-checked-two-members",
            "burn-by-delegate-over-delegated-amount",
            "burn-by-delegate",
            "burn-checked-by-delegate-wrong-decimals",
            "burn-checked-by-delegate-full-delegated-amount",
            "burn-by-former-delegate",
            "burn-one-member",
            "burn-member-and-nonmember",
            "burn-duplicate-member",
            "burn-two-members",
            "burn-checked-one-member",
            "burn-checked-wrong-decimals",
            "burn-checked-over-balance",
            "burn-checked-two-members",
            "freeze-two-members",
            "mint-checked-to-frozen",
            "burn-checked-while-frozen",
            "thaw-two-members",
            "mint-checked-other-two-members"]
        self.assertEqual([label for label, *_ in cases],
                         labels)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [False, False, False, False, True, False,
             False, False, True, False, True, False,
             True, False, False, False, False, True,
             False, False, False, True, True, False,
             False, True, True])
        self.assertEqual(
            [signers for *_x, signers, _m in cases],
            [("member_a",), ("member_a", "mallory"),
             ("member_a",), ("member_a", "member_b"),
             ("member_a", "member_b"), ("member_a",),
             ("member_b",), ("member_b", "member_c"),
             ("member_a", "member_c"), ("delegate",),
             ("delegate",), ("delegate",), ("delegate",),
             ("delegate",), ("member_a",),
             ("member_a", "mallory"), ("member_c",),
             ("member_a", "member_b"), ("member_b",),
             ("member_b", "member_c"),
             ("member_a", "member_c"),
             ("member_b", "member_c"),
             ("member_a", "member_c"),
             ("member_a", "member_b"),
             ("member_a", "member_b"),
             ("member_b", "member_c"),
             ("member_b", "member_c")])
        token_key = chain.b58decode(behavior.TOKEN_PROGRAM_ID)
        minted = test_validator.MULTISIG_CHECKED_BURN_MINTED_AMOUNT
        approved = \
            test_validator.MULTISIG_CHECKED_BURN_APPROVED_AMOUNT
        # MintToChecked under the multisig mint
        # authority: mint, source, the multisig
        # account unsigned, then the member signers;
        # data is [14, amount, decimals], and the
        # wrong-decimals case differs only in the
        # last byte.
        pid, accounts, data = cases[4][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(
            data, bytes([14]) + struct.pack("<Q", minted)
            + bytes([behavior.DECIMALS]))
        self.assertEqual(accounts, [
            (addresses["mint"], False, True),
            (addresses["src"], False, True),
            (addresses["multisig"], False, False),
            (addresses["member_a"], True, False),
            (addresses["member_b"], True, False)])
        self.assertEqual(
            cases[3][1][2],
            bytes([14]) + struct.pack("<Q", minted)
            + bytes([behavior.DECIMALS - 1]))
        self.assertEqual(cases[3][1][1], accounts)
        # ApproveChecked lists the mint readonly
        # between source and delegate; data is
        # [13, amount, decimals].
        pid, accounts, data = cases[8][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(
            data, bytes([13]) + struct.pack("<Q", approved)
            + bytes([behavior.DECIMALS]))
        self.assertEqual(accounts, [
            (addresses["src"], False, True),
            (addresses["mint"], False, False),
            (addresses["delegate"], False, False),
            (addresses["multisig"], False, False),
            (addresses["member_a"], True, False),
            (addresses["member_c"], True, False)])
        # Burn by the delegate: source, mint writable
        # (supply falls), the delegate itself signing;
        # data is [8, amount]. BurnChecked is [15,
        # amount, decimals] on the same accounts.
        delegate_burn = (
            test_validator
            .MULTISIG_CHECKED_BURN_DELEGATE_BURN_AMOUNT)
        pid, accounts, data = cases[10][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(
            data, bytes([8])
            + struct.pack("<Q", delegate_burn))
        self.assertEqual(accounts, [
            (addresses["src"], False, True),
            (addresses["mint"], False, True),
            (addresses["delegate"], True, False)])
        remaining = (
            test_validator
            .MULTISIG_CHECKED_BURN_DELEGATE_BURN_CHECKED_AMOUNT)
        self.assertEqual(
            cases[12][1][2],
            bytes([15]) + struct.pack("<Q", remaining)
            + bytes([behavior.DECIMALS]))
        self.assertEqual(cases[12][1][1], accounts)
        self.assertEqual(
            delegate_burn + remaining, approved)
        # Owner BurnChecked lists the multisig
        # unsigned with the member signers after it.
        owner_burn_checked = (
            test_validator
            .MULTISIG_CHECKED_BURN_OWNER_BURN_CHECKED_AMOUNT)
        self.assertEqual(
            cases[21][1][2],
            bytes([15])
            + struct.pack("<Q", owner_burn_checked)
            + bytes([behavior.DECIMALS]))
        self.assertEqual(cases[21][1][1], [
            (addresses["src"], False, True),
            (addresses["mint"], False, True),
            (addresses["multisig"], False, False),
            (addresses["member_b"], True, False),
            (addresses["member_c"], True, False)])
        # Modeled state: supply is source plus
        # destination throughout (burns drop both),
        # the delegate is set only between the
        # ApproveChecked and its clearing burn, and
        # the source is frozen only for the two
        # frozen refusals.
        models = [model for *_x, model in cases]
        for model in models:
            self.assertEqual(
                model["supply"],
                model["src_amount"] + model["dst_amount"])
            self.assertEqual(
                model["dst_amount"],
                test_validator
                .MULTISIG_CHECKED_BURN_DST_AMOUNT_BEFORE)
        self.assertEqual(
            [m["delegate"] for m in models],
            [None] * 8 + ["delegate"] * 4 + [None] * 15)
        self.assertEqual(
            [m["delegated_amount"] for m in models],
            [0] * 8 + [approved] * 2 + [remaining]
            + [remaining] + [0] * 15)
        self.assertEqual(
            [m["src_state"] for m in models],
            [1] * 22 + [2] * 3 + [1] * 2)
        self.assertEqual(models[-1]["src_amount"], 411107)
        self.assertEqual(models[-1]["supply"], 411114)
        # The stale cleared-delegate slot bytes are
        # the one modeled difference between the
        # pinned programs; every instruction is
        # otherwise the same shape naming Token-2022.
        self.assertEqual(
            [m["delegate_stale"] for m in models],
            [None] * 12 + ["delegate"] * 15)
        cases_2022 = \
            test_validator.multisig_checked_burn_cases(
                addresses, behavior.TOKEN_2022_PROGRAM_ID)
        self.assertEqual(
            [label for label, *_ in cases_2022], labels)
        for (_l, ix, *_rest, model), \
                (_l2, ix_2022, *_rest2, model_2022) in \
                zip(cases, cases_2022, strict=True):
            self.assertEqual(
                ix_2022[0],
                chain.b58decode(
                    behavior.TOKEN_2022_PROGRAM_ID))
            self.assertEqual(ix_2022[1:], ix[1:])
            self.assertEqual(
                {**model_2022,
                 "delegate_stale": model["delegate_stale"]},
                model)
            self.assertIsNone(model_2022["delegate_stale"])

    def test_multisig_checked_burn_leg_gate(self):
        labels = [
            "mint-checked-one-member",
            "mint-checked-member-and-nonmember",
            "mint-checked-duplicate-member",
            "mint-checked-wrong-decimals",
            "mint-checked-two-members",
            "approve-checked-one-member",
            "approve-checked-duplicate-member",
            "approve-checked-wrong-decimals",
            "approve-checked-two-members",
            "burn-by-delegate-over-delegated-amount",
            "burn-by-delegate",
            "burn-checked-by-delegate-wrong-decimals",
            "burn-checked-by-delegate-full-delegated-amount",
            "burn-by-former-delegate",
            "burn-one-member",
            "burn-member-and-nonmember",
            "burn-duplicate-member",
            "burn-two-members",
            "burn-checked-one-member",
            "burn-checked-wrong-decimals",
            "burn-checked-over-balance",
            "burn-checked-two-members",
            "freeze-two-members",
            "mint-checked-to-frozen",
            "burn-checked-while-frozen",
            "thaw-two-members",
            "mint-checked-other-two-members"]
        oks = [False, False, False, False, True, False,
               False, False, True, False, True, False,
               True, False, False, False, False, True,
               False, False, False, True, True, False,
               False, True, True]
        kinds = ["MissingRequiredSignature",
                 "MissingRequiredSignature",
                 "MissingRequiredSignature", "Custom",
                 None, "MissingRequiredSignature",
                 "MissingRequiredSignature", "Custom",
                 None, "Custom", None, "Custom", None,
                 "Custom", "MissingRequiredSignature",
                 "MissingRequiredSignature",
                 "MissingRequiredSignature", None,
                 "MissingRequiredSignature", "Custom",
                 "Custom", None, None, "Custom",
                 "Custom", None, None]
        signers = [["member_a"], ["member_a", "mallory"],
                   ["member_a"], ["member_a", "member_b"],
                   ["member_a", "member_b"], ["member_a"],
                   ["member_b"], ["member_b", "member_c"],
                   ["member_a", "member_c"], ["delegate"],
                   ["delegate"], ["delegate"], ["delegate"],
                   ["delegate"], ["member_a"],
                   ["member_a", "mallory"], ["member_c"],
                   ["member_a", "member_b"], ["member_b"],
                   ["member_b", "member_c"],
                   ["member_a", "member_c"],
                   ["member_b", "member_c"],
                   ["member_a", "member_c"],
                   ["member_a", "member_b"],
                   ["member_a", "member_b"],
                   ["member_b", "member_c"],
                   ["member_b", "member_c"]]
        src_after = 411107
        supply = 411114
        leg = {
            "all_agree": True, "pre_state_match": True,
            "token_program_id": behavior.TOKEN_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": test_validator.MULTISIG_M,
            "multisig_n": 3,
            "members": ["member-a", "member-b",
                        "member-c"],
            "multisig_account": "multisig",
            "mint": "mint", "src": "src", "dst": "dst",
            "src_owner": "multisig",
            "dst_owner": "holder",
            "holder_account": "holder",
            "delegate_account": "delegate",
            "cases": [{"label": label, "actual_ok": ok,
                       "error_kind": kind,
                       "signers": case_signers,
                       "unchanged": not ok,
                       "state_match": True,
                       "lamports_match": True}
                      for label, ok, kind, case_signers in
                      zip(labels, oks, kinds, signers,
                          strict=True)],
            "multisig_bytes_match": True,
            "mint_bytes_match": True,
            "src_bytes_match": True,
            "dst_bytes_match": True,
            "minted_amount":
                test_validator
                .MULTISIG_CHECKED_BURN_MINTED_AMOUNT,
            "approved_amount":
                test_validator
                .MULTISIG_CHECKED_BURN_APPROVED_AMOUNT,
            "delegate_burn_amount":
                test_validator
                .MULTISIG_CHECKED_BURN_DELEGATE_BURN_AMOUNT,
            "delegate_burn_checked_amount":
                test_validator
                .MULTISIG_CHECKED_BURN_DELEGATE_BURN_CHECKED_AMOUNT,
            "owner_burn_amount":
                test_validator
                .MULTISIG_CHECKED_BURN_OWNER_BURN_AMOUNT,
            "owner_burn_checked_amount":
                test_validator
                .MULTISIG_CHECKED_BURN_OWNER_BURN_CHECKED_AMOUNT,
            "src_amount_before": 0,
            "dst_amount_before":
                test_validator
                .MULTISIG_CHECKED_BURN_DST_AMOUNT_BEFORE,
            "supply_after": supply,
            "src_amount_after": src_after,
            "dst_amount_after":
                test_validator
                .MULTISIG_CHECKED_BURN_DST_AMOUNT_BEFORE,
            "delegate_after": None,
            "delegated_amount_after": 0,
            "mint_decoded": {"supply": supply,
                             "mint_authority": "multisig",
                             "freeze_authority": "multisig"},
            "src_decoded": {"amount": src_after,
                            "owner": "multisig",
                            "delegate": None,
                            "delegated_amount": 0},
            "dst_decoded": {"amount": 7}}
        self.assertTrue(
            test_validator
            ._multisig_checked_burn_leg_ok(leg))
        # A threshold refusal that moved state, a
        # wrong-decimals case succeeding, the delegate
        # burning past its cap or after clearing, an
        # over-balance or frozen burn succeeding, a
        # delegate who is also a member, or a delegate
        # left set at the end each fail the gate.
        for index in (0, 3, 7, 9, 13, 20, 24):
            self.assertFalse(
                test_validator
                ._multisig_checked_burn_leg_ok(
                    {**leg, "cases": [
                        {**leg["cases"][index],
                         "actual_ok": True,
                         "error_kind": None,
                         "unchanged": False}
                        if i == index else case
                        for i, case in
                        enumerate(leg["cases"])]}))
        self.assertFalse(
            test_validator._multisig_checked_burn_leg_ok(
                {**leg, "delegate_account": "member-a"}))
        self.assertFalse(
            test_validator._multisig_checked_burn_leg_ok(
                {**leg, "delegate_after": "delegate"}))
        self.assertFalse(
            test_validator._multisig_checked_burn_leg_ok(
                {**leg, "supply_after": supply + 1}))
        # The Token-2022 gate wants Token-2022 named as
        # the token program; the SPL leg does not pass
        # it.
        leg_2022 = {
            **leg,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID}
        self.assertTrue(
            test_validator._multisig_checked_burn_leg_ok(
                leg_2022, behavior.TOKEN_2022_PROGRAM_ID))
        self.assertFalse(
            test_validator._multisig_checked_burn_leg_ok(
                leg, behavior.TOKEN_2022_PROGRAM_ID))

    def test_multisig_delegate_burn_case_shapes(self):
        addresses = {
            role: bytes([n]) * 32 for n, role in enumerate((
                "multisig", "mint", "src", "dst",
                "member_a", "member_b", "member_c",
                "mallory", "holder", "first_delegate"),
                start=161)}
        cases = test_validator.multisig_delegate_burn_cases(
            addresses)
        labels = [
            "approve-first-delegate",
            "burn-by-first-delegate",
            "approve-multisig-delegate-replaces-first",
            "burn-by-former-first-delegate",
            "transfer-by-former-first-delegate",
            "burn-one-member",
            "burn-member-and-nonmember",
            "burn-duplicate-member",
            "burn-over-delegated-amount",
            "burn-two-members",
            "burn-checked-one-member",
            "burn-checked-wrong-decimals",
            "burn-checked-two-members",
            "freeze-by-holder",
            "burn-while-frozen",
            "burn-checked-while-frozen",
            "thaw-by-holder",
            "burn-full-delegated-amount-two-members",
            "burn-by-former-multisig-delegate",
            "approve-multisig-delegate-again",
            "burn-checked-full-delegated-amount-two-members"]
        self.assertEqual([label for label, *_ in cases],
                         labels)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [True, True, True, False, False, False,
             False, False, False, True, False, False,
             True, True, False, False, True, True,
             False, True, True])
        self.assertEqual(
            [signers for *_x, signers, _m in cases],
            [("holder",), ("first_delegate",), ("holder",),
             ("first_delegate",), ("first_delegate",),
             ("member_a",), ("member_a", "mallory"),
             ("member_b",), ("member_a", "member_b"),
             ("member_a", "member_b"), ("member_c",),
             ("member_b", "member_c"),
             ("member_b", "member_c"), ("holder",),
             ("member_a", "member_c"),
             ("member_a", "member_b"), ("holder",),
             ("member_a", "member_c"),
             ("member_a", "member_b"), ("holder",),
             ("member_a", "member_b")])
        token_key = chain.b58decode(behavior.TOKEN_PROGRAM_ID)
        approved = (
            test_validator
            .MULTISIG_DELEGATE_BURN_APPROVED_AMOUNT)
        # Approving the multisig over the set
        # single-key delegate: source, the multisig
        # delegate readonly, the holder owner
        # signing; data is [4, amount], and the
        # amount replaces the former delegate's
        # remaining amount rather than adding to it.
        pid, accounts, data = cases[2][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(
            data, bytes([4]) + struct.pack("<Q", approved))
        self.assertEqual(accounts, [
            (addresses["src"], False, True),
            (addresses["multisig"], False, False),
            (addresses["holder"], True, False)])
        # Burn under the multisig delegate lists the
        # multisig unsigned with the member signers
        # after it; BurnChecked appends the decimals
        # byte on the same account shape.
        burn = test_validator.MULTISIG_DELEGATE_BURN_BURN_AMOUNT
        pid, accounts, data = cases[9][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(
            data, bytes([8]) + struct.pack("<Q", burn))
        self.assertEqual(accounts, [
            (addresses["src"], False, True),
            (addresses["mint"], False, True),
            (addresses["multisig"], False, False),
            (addresses["member_a"], True, False),
            (addresses["member_b"], True, False)])
        burn_checked = (
            test_validator
            .MULTISIG_DELEGATE_BURN_BURN_CHECKED_AMOUNT)
        self.assertEqual(
            cases[12][1][2],
            bytes([15]) + struct.pack("<Q", burn_checked)
            + bytes([behavior.DECIMALS]))
        self.assertEqual(
            cases[11][1][2],
            bytes([15]) + struct.pack("<Q", burn_checked)
            + bytes([behavior.DECIMALS - 1]))
        remaining = (
            test_validator
            .MULTISIG_DELEGATE_BURN_REMAINING_AMOUNT)
        self.assertEqual(
            burn + burn_checked + remaining, approved)
        # Modeled state: supply is source plus
        # destination throughout (burns drop both),
        # the delegate passes from the single-key
        # delegate to the multisig at the replacement
        # and clears on each full-amount burn, and
        # the source is frozen only for the two
        # frozen refusals.
        models = [model for *_x, model in cases]
        for model in models:
            self.assertEqual(
                model["supply"],
                model["src_amount"] + model["dst_amount"])
            self.assertEqual(
                model["dst_amount"],
                test_validator
                .MULTISIG_DELEGATE_BURN_DST_AMOUNT_BEFORE)
        self.assertEqual(
            [m["delegate"] for m in models],
            ["first_delegate"] * 2 + ["multisig"] * 15
            + [None] * 2 + ["multisig", None])
        self.assertEqual(
            [m["delegated_amount"] for m in models],
            [test_validator
             .MULTISIG_DELEGATE_BURN_FIRST_APPROVED_AMOUNT,
             test_validator
             .MULTISIG_DELEGATE_BURN_FIRST_APPROVED_AMOUNT
             - test_validator
             .MULTISIG_DELEGATE_BURN_FIRST_BURN_AMOUNT]
            + [approved] * 7
            + [approved - burn] * 3
            + [remaining] * 5
            + [0] * 2
            + [test_validator
               .MULTISIG_DELEGATE_BURN_SECOND_APPROVED_AMOUNT,
               0])
        self.assertEqual(
            [m["src_state"] for m in models],
            [1] * 13 + [2] * 3 + [1] * 5)
        self.assertEqual(models[-1]["src_amount"], 539999)
        self.assertEqual(models[-1]["supply"], 540006)
        # The stale cleared-delegate slot bytes are
        # the one modeled difference between the
        # pinned programs; every instruction is
        # otherwise the same shape naming Token-2022.
        self.assertEqual(
            [m["delegate_stale"] for m in models],
            [None] * 17 + ["multisig"] * 2 + [None,
                                              "multisig"])
        cases_2022 = \
            test_validator.multisig_delegate_burn_cases(
                addresses, behavior.TOKEN_2022_PROGRAM_ID)
        self.assertEqual(
            [label for label, *_ in cases_2022], labels)
        for (_l, ix, *_rest, model), \
                (_l2, ix_2022, *_rest2, model_2022) in \
                zip(cases, cases_2022, strict=True):
            self.assertEqual(
                ix_2022[0],
                chain.b58decode(
                    behavior.TOKEN_2022_PROGRAM_ID))
            self.assertEqual(ix_2022[1:], ix[1:])
            self.assertEqual(
                {**model_2022,
                 "delegate_stale": model["delegate_stale"]},
                model)
            self.assertIsNone(model_2022["delegate_stale"])

    def test_multisig_delegate_burn_leg_gate(self):
        labels = [
            "approve-first-delegate",
            "burn-by-first-delegate",
            "approve-multisig-delegate-replaces-first",
            "burn-by-former-first-delegate",
            "transfer-by-former-first-delegate",
            "burn-one-member",
            "burn-member-and-nonmember",
            "burn-duplicate-member",
            "burn-over-delegated-amount",
            "burn-two-members",
            "burn-checked-one-member",
            "burn-checked-wrong-decimals",
            "burn-checked-two-members",
            "freeze-by-holder",
            "burn-while-frozen",
            "burn-checked-while-frozen",
            "thaw-by-holder",
            "burn-full-delegated-amount-two-members",
            "burn-by-former-multisig-delegate",
            "approve-multisig-delegate-again",
            "burn-checked-full-delegated-amount-two-members"]
        oks = [True, True, True, False, False, False,
               False, False, False, True, False, False,
               True, True, False, False, True, True,
               False, True, True]
        kinds = [None, None, None, "Custom", "Custom",
                 "MissingRequiredSignature",
                 "MissingRequiredSignature",
                 "MissingRequiredSignature", "Custom",
                 None, "MissingRequiredSignature",
                 "Custom", None, None, "Custom", "Custom",
                 None, None, "Custom", None, None]
        signers = [["holder"], ["first_delegate"],
                   ["holder"], ["first_delegate"],
                   ["first_delegate"], ["member_a"],
                   ["member_a", "mallory"], ["member_b"],
                   ["member_a", "member_b"],
                   ["member_a", "member_b"], ["member_c"],
                   ["member_b", "member_c"],
                   ["member_b", "member_c"], ["holder"],
                   ["member_a", "member_c"],
                   ["member_a", "member_b"], ["holder"],
                   ["member_a", "member_c"],
                   ["member_a", "member_b"], ["holder"],
                   ["member_a", "member_b"]]
        src_after = 539999
        supply = 540006
        leg = {
            "all_agree": True, "pre_state_match": True,
            "token_program_id": behavior.TOKEN_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": test_validator.MULTISIG_M,
            "multisig_n": 3,
            "members": ["member-a", "member-b",
                        "member-c"],
            "multisig_account": "multisig",
            "mint": "mint", "src": "src", "dst": "dst",
            "src_owner": "holder",
            "dst_owner": "holder",
            "holder_account": "holder",
            "first_delegate_account": "first-delegate",
            "multisig_delegate_account": "multisig",
            "cases": [{"label": label, "actual_ok": ok,
                       "error_kind": kind,
                       "signers": case_signers,
                       "unchanged": not ok,
                       "state_match": True,
                       "lamports_match": True}
                      for label, ok, kind, case_signers in
                      zip(labels, oks, kinds, signers,
                          strict=True)],
            "multisig_bytes_match": True,
            "mint_bytes_match": True,
            "src_bytes_match": True,
            "dst_bytes_match": True,
            "first_approved_amount":
                test_validator
                .MULTISIG_DELEGATE_BURN_FIRST_APPROVED_AMOUNT,
            "first_burn_amount":
                test_validator
                .MULTISIG_DELEGATE_BURN_FIRST_BURN_AMOUNT,
            "approved_amount":
                test_validator
                .MULTISIG_DELEGATE_BURN_APPROVED_AMOUNT,
            "burn_amount":
                test_validator
                .MULTISIG_DELEGATE_BURN_BURN_AMOUNT,
            "burn_checked_amount":
                test_validator
                .MULTISIG_DELEGATE_BURN_BURN_CHECKED_AMOUNT,
            "second_approved_amount":
                test_validator
                .MULTISIG_DELEGATE_BURN_SECOND_APPROVED_AMOUNT,
            "src_amount_before":
                test_validator
                .MULTISIG_DELEGATE_BURN_SRC_AMOUNT,
            "dst_amount_before":
                test_validator
                .MULTISIG_DELEGATE_BURN_DST_AMOUNT_BEFORE,
            "supply_after": supply,
            "src_amount_after": src_after,
            "dst_amount_after":
                test_validator
                .MULTISIG_DELEGATE_BURN_DST_AMOUNT_BEFORE,
            "delegate_after": None,
            "delegated_amount_after": 0,
            "mint_decoded": {"supply": supply,
                             "mint_authority": "holder",
                             "freeze_authority": "holder"},
            "src_decoded": {"amount": src_after,
                            "owner": "holder",
                            "delegate": None,
                            "delegated_amount": 0},
            "dst_decoded": {"amount": 7}}
        self.assertTrue(
            test_validator
            ._multisig_delegate_burn_leg_ok(leg))
        # A replaced or cleared delegate burning, a
        # threshold, over-delegated, wrong-decimals,
        # or frozen refusal succeeding, a first
        # delegate who is also a member, or a delegate
        # left set at the end each fail the gate.
        for index in (3, 4, 5, 8, 11, 14, 18):
            self.assertFalse(
                test_validator
                ._multisig_delegate_burn_leg_ok(
                    {**leg, "cases": [
                        {**leg["cases"][index],
                         "actual_ok": True,
                         "error_kind": None,
                         "unchanged": False}
                        if i == index else case
                        for i, case in
                        enumerate(leg["cases"])]}))
        self.assertFalse(
            test_validator._multisig_delegate_burn_leg_ok(
                {**leg,
                 "first_delegate_account": "member-a"}))
        self.assertFalse(
            test_validator._multisig_delegate_burn_leg_ok(
                {**leg, "delegate_after": "multisig"}))
        self.assertFalse(
            test_validator._multisig_delegate_burn_leg_ok(
                {**leg, "supply_after": supply + 1}))
        # The Token-2022 gate wants Token-2022 named as
        # the token program; the SPL leg does not pass
        # it.
        leg_2022 = {
            **leg,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID}
        self.assertTrue(
            test_validator._multisig_delegate_burn_leg_ok(
                leg_2022, behavior.TOKEN_2022_PROGRAM_ID))
        self.assertFalse(
            test_validator._multisig_delegate_burn_leg_ok(
                leg, behavior.TOKEN_2022_PROGRAM_ID))

    def test_multisig_native_case_shapes(self):
        addresses = {
            role: bytes([n]) * 32 for n, role in enumerate((
                "multisig", "src", "dst", "other",
                "rent_destination", "member_a", "member_b",
                "member_c", "mallory", "holder"),
                start=181)}
        cases = test_validator.multisig_native_cases(
            addresses)
        labels = [
            "initialize-multisig",
            "initialize-src-native-owner-multisig",
            "initialize-dst-native-owner-holder",
            "sync-non-native-account",
            "topup-src-lamports-by-holder",
            "sync-src-without-member-signature",
            "transfer-plain-one-member",
            "transfer-plain-member-and-nonmember",
            "transfer-plain-duplicate-member",
            "transfer-plain-over-balance-two-members",
            "transfer-plain-two-members",
            "topup-dst-lamports-by-holder",
            "sync-dst-without-owner-signature",
            "close-one-member",
            "close-two-members-with-balance"]
        self.assertEqual([label for label, *_ in cases],
                         labels)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [True, True, True, False, True, True, False,
             False, False, False, True, True, True,
             False, True])
        self.assertEqual(
            [signers for *_x, signers, _m in cases],
            [(), (), (), (), ("holder",), (),
             ("member_a",), ("member_a", "mallory"),
             ("member_b",), ("member_a", "member_b"),
             ("member_b", "member_c"), ("holder",), (),
             ("member_a",), ("member_a", "member_c")])
        token_key = chain.b58decode(behavior.TOKEN_PROGRAM_ID)
        native_key = chain.b58decode(
            test_validator.NATIVE_MINT_ID)
        # InitializeAccount3 against the native mint:
        # source writable, native mint readonly, data
        # is [18] plus the owner -- the multisig for
        # the source, the holder for the destination.
        pid, accounts, data = cases[1][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(data, bytes([18])
                         + addresses["multisig"])
        self.assertEqual(accounts, [
            (addresses["src"], False, True),
            (native_key, False, False)])
        self.assertEqual(cases[2][1][2], bytes([18])
                         + addresses["holder"])
        # SyncNative lists the account alone, writable,
        # data [17]: no authority or signer accounts,
        # on the non-native account and the native
        # source and destination alike.
        for index, role in ((3, "other"), (5, "src"),
                            (12, "dst")):
            pid, accounts, data = cases[index][1]
            self.assertEqual(pid, token_key)
            self.assertEqual(data, bytes([17]))
            self.assertEqual(
                accounts, [(addresses[role], False, True)])
        # The top-ups are system transfers from the
        # holder, data [2, amount] as u32 then u64.
        pid, accounts, data = cases[4][1]
        self.assertEqual(
            pid, chain.b58decode(test_validator.SYSTEM_PROGRAM))
        self.assertEqual(
            data, struct.pack(
                "<IQ", 2,
                test_validator.MULTISIG_NATIVE_SRC_TOPUP))
        self.assertEqual(accounts, [
            (addresses["holder"], True, True),
            (addresses["src"], False, True)])
        # Plain Transfer lists no mint account: source,
        # destination, the multisig unsigned, then the
        # member signers; data is [3, amount] with no
        # decimals byte.
        transfer = (
            test_validator.MULTISIG_NATIVE_TRANSFER_AMOUNT)
        pid, accounts, data = cases[10][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(
            data, bytes([3]) + struct.pack("<Q", transfer))
        self.assertEqual(accounts, [
            (addresses["src"], False, True),
            (addresses["dst"], False, True),
            (addresses["multisig"], False, False),
            (addresses["member_b"], True, False),
            (addresses["member_c"], True, False)])
        # The over-balance refusal differs from the
        # synced balance by one lamport.
        self.assertEqual(
            cases[9][1][2],
            bytes([3]) + struct.pack(
                "<Q",
                test_validator.MULTISIG_NATIVE_SRC_AMOUNT
                + test_validator.MULTISIG_NATIVE_SRC_TOPUP
                + 1))
        # Modeled state: the amount lags the lamports
        # above rent between a top-up and its sync,
        # the plain transfer moves both together, and
        # the close leaves the destination synced.
        models = [model for *_x, model in cases]
        self.assertEqual(
            [m["src_amount"] for m in models],
            [0, 1000000, 1000000, 1000000, 1000000]
            + [1250000] * 5 + [1126543] * 5)
        self.assertEqual(
            [m["src_lamports_above_rent"] for m in models],
            [1000000] * 4 + [1250000] * 6
            + [1126543] * 5)
        self.assertEqual(
            [m["dst_amount"] for m in models],
            [0, 0] + [7] * 8 + [123464] * 2 + [173465] * 3)
        self.assertEqual(
            [m["dst_lamports_above_rent"] for m in models],
            [7] * 10 + [123464] + [173465] * 4)
        self.assertEqual(
            [m["holder_lamports_spent"] for m in models],
            [0] * 4 + [250000] * 7 + [300001] * 4)
        self.assertEqual(
            [m["src_closed"] for m in models],
            [False] * 14 + [True])
        # Token-2022: the same instructions naming that
        # program, but native initialization is refused
        # and the source and destination never
        # initialize; only the top-ups move lamports.
        cases_2022 = test_validator.multisig_native_cases(
            addresses, behavior.TOKEN_2022_PROGRAM_ID)
        self.assertEqual(
            [label for label, *_ in cases_2022], labels)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases_2022],
            [True, False, False, False, True, False,
             False, False, False, False, False, True,
             False, False, False])
        for (_l, ix, *_rest), (_l2, ix_2022, *_rest2) in \
                zip(cases, cases_2022, strict=True):
            # Token instructions name Token-2022; the
            # system top-ups are the same either way.
            if ix[0] == token_key:
                self.assertEqual(
                    ix_2022[0],
                    chain.b58decode(
                        behavior.TOKEN_2022_PROGRAM_ID))
            else:
                self.assertEqual(ix_2022[0], ix[0])
            self.assertEqual(ix_2022[1:], ix[1:])
        models_2022 = [model for *_x, model in cases_2022]
        for model in models_2022:
            self.assertFalse(model["src_initialized"])
            self.assertFalse(model["dst_initialized"])
            self.assertEqual(model["src_amount"], 0)
            self.assertEqual(model["dst_amount"], 0)
            self.assertFalse(model["src_closed"])
        self.assertEqual(
            [m["src_lamports_above_rent"]
             for m in models_2022],
            [1000000] * 4 + [1250000] * 11)
        self.assertEqual(
            [m["dst_lamports_above_rent"]
             for m in models_2022],
            [7] * 11 + [50008] * 4)
        self.assertEqual(
            [m["holder_lamports_spent"]
             for m in models_2022],
            [m["holder_lamports_spent"] for m in models])

    def test_multisig_native_leg_gate(self):
        labels = [
            "initialize-multisig",
            "initialize-src-native-owner-multisig",
            "initialize-dst-native-owner-holder",
            "sync-non-native-account",
            "topup-src-lamports-by-holder",
            "sync-src-without-member-signature",
            "transfer-plain-one-member",
            "transfer-plain-member-and-nonmember",
            "transfer-plain-duplicate-member",
            "transfer-plain-over-balance-two-members",
            "transfer-plain-two-members",
            "topup-dst-lamports-by-holder",
            "sync-dst-without-owner-signature",
            "close-one-member",
            "close-two-members-with-balance"]
        signers = [[], [], [], [], ["holder"], [],
                   ["member_a"], ["member_a", "mallory"],
                   ["member_b"], ["member_a", "member_b"],
                   ["member_b", "member_c"], ["holder"], [],
                   ["member_a"], ["member_a", "member_c"]]
        rent = 754475

        def leg(program_id, oks, kinds, **overrides):
            base = {
                "all_agree": True, "pre_state_match": True,
                "token_program_id": program_id,
                "native_mint": test_validator.NATIVE_MINT_ID,
                "multisig_len": test_validator.MULTISIG_LEN,
                "multisig_m": test_validator.MULTISIG_M,
                "multisig_n": 3,
                "members": ["member-a", "member-b",
                            "member-c"],
                "multisig_account": "multisig",
                "mint": "mint", "src": "src", "dst": "dst",
                "other": "other",
                "src_owner": "multisig",
                "dst_owner": "holder",
                "holder_account": "holder",
                "rent_destination": "rent-destination",
                "cases": [
                    {"label": label, "actual_ok": ok,
                     "error_kind": kind,
                     "signers": case_signers,
                     "unchanged": not ok,
                     "state_match": True,
                     "lamports_match": True}
                    for label, ok, kind, case_signers in
                    zip(labels, oks, kinds, signers,
                        strict=True)],
                "multisig_bytes_match": True,
                "mint_bytes_match": True,
                "src_bytes_match": True,
                "dst_bytes_match": True,
                "other_bytes_match": True,
                "src_amount_before":
                    test_validator.MULTISIG_NATIVE_SRC_AMOUNT,
                "dst_amount_before": test_validator
                    .MULTISIG_NATIVE_DST_AMOUNT_BEFORE,
                "other_amount":
                    test_validator.MULTISIG_NATIVE_OTHER_AMOUNT,
                "src_topup":
                    test_validator.MULTISIG_NATIVE_SRC_TOPUP,
                "dst_topup":
                    test_validator.MULTISIG_NATIVE_DST_TOPUP,
                "transfer_amount": test_validator
                    .MULTISIG_NATIVE_TRANSFER_AMOUNT,
                "holder_lamports_before": test_validator
                    .MULTISIG_NATIVE_HOLDER_LAMPORTS,
                "holder_lamports_after": 1699999,
                "src_rent_lamports": rent,
                "rent_destination_lamports_before": 0,
                "other_decoded": {"amount": 500}}
            base.update(overrides)
            return base

        spl = leg(
            behavior.TOKEN_PROGRAM_ID,
            [True, True, True, False, True, True, False,
             False, False, False, True, True, True,
             False, True],
            [None, None, None, "Custom", None, None,
             "MissingRequiredSignature",
             "MissingRequiredSignature",
             "MissingRequiredSignature", "Custom",
             None, None, None,
             "MissingRequiredSignature", None],
            src_initialized_after=True,
            dst_initialized_after=True,
            src_amount_after=1126543,
            dst_amount_after=173465,
            src_lamports_above_rent_after=1126543,
            dst_lamports_above_rent_after=173465,
            src_closed=True,
            rent_destination_lamports_after=rent + 1126543,
            src_decoded_before_close={
                "amount": 1126543, "owner": "multisig",
                "mint": test_validator.NATIVE_MINT_ID,
                "is_native_tag": 1,
                "is_native_reserve": rent},
            dst_decoded={"amount": 173465,
                         "owner": "holder"})
        self.assertTrue(
            test_validator._multisig_native_leg_ok(spl))
        leg_2022 = leg(
            behavior.TOKEN_2022_PROGRAM_ID,
            [True, False, False, False, True, False,
             False, False, False, False, False, True,
             False, False, False],
            [None, "IncorrectProgramId",
             "IncorrectProgramId", "Custom", None,
             "UninitializedAccount",
             "UninitializedAccount",
             "UninitializedAccount",
             "UninitializedAccount",
             "UninitializedAccount",
             "UninitializedAccount", None,
             "UninitializedAccount",
             "UninitializedAccount",
             "UninitializedAccount"],
            src_initialized_after=False,
            dst_initialized_after=False,
            src_amount_after=0, dst_amount_after=0,
            src_lamports_above_rent_after=1250000,
            dst_lamports_above_rent_after=50008,
            src_closed=False,
            rent_destination_lamports_after=0,
            src_decoded_before_close=None,
            dst_decoded=None)
        self.assertTrue(
            test_validator._multisig_native_leg_ok(
                leg_2022, behavior.TOKEN_2022_PROGRAM_ID))
        # Each program's leg fails the other's gate:
        # the divergence at native initialization is
        # the finding, not a shape either gate waves
        # through.
        self.assertFalse(
            test_validator._multisig_native_leg_ok(
                spl, behavior.TOKEN_2022_PROGRAM_ID))
        self.assertFalse(
            test_validator._multisig_native_leg_ok(leg_2022))
        # A non-native sync, a threshold or
        # over-balance plain transfer, or a
        # one-member close succeeding, a rent
        # destination short by the rent, a reserve
        # that is not the rent, or a Token-2022 native
        # initialization succeeding each fail the gate.
        for index in (3, 6, 9, 13):
            self.assertFalse(
                test_validator._multisig_native_leg_ok(
                    {**spl, "cases": [
                        {**spl["cases"][index],
                         "actual_ok": True,
                         "error_kind": None,
                         "unchanged": False}
                        if i == index else case
                        for i, case in
                        enumerate(spl["cases"])]}))
        self.assertFalse(
            test_validator._multisig_native_leg_ok(
                {**spl,
                 "rent_destination_lamports_after": 1126543}))
        self.assertFalse(
            test_validator._multisig_native_leg_ok(
                {**spl, "src_decoded_before_close": {
                    **spl["src_decoded_before_close"],
                    "is_native_reserve": rent + 1}}))
        self.assertFalse(
            test_validator._multisig_native_leg_ok(
                {**leg_2022, "cases": [
                    {**leg_2022["cases"][1],
                     "actual_ok": True, "error_kind": None,
                     "unchanged": False}
                    if i == 1 else case
                    for i, case in
                    enumerate(leg_2022["cases"])]},
                behavior.TOKEN_2022_PROGRAM_ID))

    def test_multisig_init_shapes_case_shapes(self):
        roles = ("mint", "dst", "holder", "mallory",
                 *(f"member_{i}" for i in range(1, 13)),
                 *(f"ms_{shape}" for shape in (
                     "legacy", "duplicate", "duplicate3",
                     "single", "full", "max")),
                 "ms_rejected", "ms_wrong_length",
                 "ms_system_owned",
                 *(f"src_{shape}" for shape in (
                     "legacy", "duplicate", "duplicate3",
                     "single", "full", "max")))
        addresses = {
            role: bytes([n]) * 32
            for n, role in enumerate(roles, start=41)}
        cases = test_validator.multisig_init_shapes_cases(
            addresses)
        labels = [
            "initialize-legacy-wrong-rent-account",
            "initialize-legacy-rent-sysvar",
            "transfer-legacy-one-member",
            "transfer-legacy-two-members",
            "reinitialize-legacy-form",
            "initialize-duplicate-members",
            "transfer-duplicate-single-slot-member-alone",
            "transfer-duplicate-two-slot-member-alone",
            "initialize-duplicate-members-m3",
            "transfer-duplicate-m3-two-slot-member-alone",
            "transfer-duplicate-m3-two-distinct-keys",
            "initialize-single-member",
            "transfer-single-nonmember",
            "transfer-single-member",
            "initialize-full-threshold",
            "transfer-full-two-members",
            "transfer-full-three-members",
            "initialize-zero-members",
            "initialize-twelve-members",
            "initialize-twelve-members-legacy",
            "initialize-wrong-length-account",
            "initialize-system-owned-account",
            "initialize-max-members",
            "transfer-max-five-members",
            "transfer-max-six-members"]
        self.assertEqual([label for label, *_ in cases],
                         labels)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [False, True, False, True, False,
             True, False, True, True, False,
             True, True, False, True, True,
             False, True, False, False, False,
             False, False, True, False, True])
        self.assertEqual(
            [signers for *_x, signers, _m in cases],
            [(), (), ("member_1",),
             ("member_1", "member_2"), (),
             (), ("member_2",), ("member_1",), (),
             ("member_1",),
             ("member_1", "member_2"), (), ("mallory",),
             ("member_1",), (),
             ("member_1", "member_2"),
             ("member_1", "member_2", "member_3"), (),
             (), (),
             (), (), (),
             tuple(f"member_{i}" for i in range(1, 6)),
             tuple(f"member_{i}" for i in range(6, 12))])
        token_key = chain.b58decode(behavior.TOKEN_PROGRAM_ID)
        rent_key = chain.b58decode(
            test_validator.RENT_SYSVAR_ID)
        members = [addresses[f"member_{i}"]
                   for i in range(1, 13)]
        # Legacy InitializeMultisig: data [2, m], the
        # multisig writable, the rent slot readonly,
        # then the members readonly non-signers. The
        # wrong-rent refusal differs only in that slot.
        pid, accounts, data = cases[1][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(data, bytes([2, 2]))
        self.assertEqual(accounts, [
            (addresses["ms_legacy"], False, True),
            (rent_key, False, False)]
            + [(m, False, False) for m in members[:3]])
        self.assertEqual(cases[0][1][2], data)
        self.assertEqual(cases[0][1][1][1],
                         (addresses["mallory"], False, False))
        self.assertEqual(cases[0][1][1][2:],
                         accounts[2:])
        # Duplicate slots are listed verbatim in the
        # InitializeMultisig2 member accounts, at both
        # thresholds, and the transfer that succeeds
        # under one distinct key lists that key once.
        for index, m in ((5, 2), (8, 3)):
            pid, accounts, data = cases[index][1]
            self.assertEqual(data, bytes([19, m]))
            self.assertEqual(
                [a[0] for a in accounts[1:]],
                [members[0], members[0], members[1]])
        pid, accounts, data = cases[7][1]
        self.assertEqual(
            [a for a in accounts if a[1]],
            [(members[0], True, False)])
        # Member-count edges: zero members lists no
        # member accounts, twelve lists all twelve in
        # both forms, and the max shape lists eleven.
        self.assertEqual(cases[17][1][1],
                         [(addresses["ms_rejected"],
                           False, True)])
        self.assertEqual(cases[17][1][2], bytes([19, 1]))
        self.assertEqual(
            [a[0] for a in cases[18][1][1][1:]], members)
        self.assertEqual(cases[19][1][2], bytes([2, 2]))
        self.assertEqual(cases[19][1][1][1],
                         (rent_key, False, False))
        self.assertEqual(
            [a[0] for a in cases[19][1][1][2:]], members)
        self.assertEqual(
            [a[0] for a in cases[22][1][1][1:]],
            members[:11])
        self.assertEqual(cases[22][1][2], bytes([19, 6]))
        # Modeled state: each source falls only on its
        # shape's successful transfer, the destination
        # accumulates every successful amount, and the
        # rejected shapes never initialize.
        models = [model for *_x, model in cases]
        self.assertEqual(
            [m["src_legacy_amount"] for m in models],
            [1000000] * 3 + [876543] * 22)
        self.assertEqual(
            [m["src_duplicate_amount"] for m in models],
            [900000] * 7 + [788889] * 18)
        self.assertEqual(
            [m["src_duplicate3_amount"] for m in models],
            [800000] * 10 + [577778] * 15)
        self.assertEqual(
            [m["src_max_amount"] for m in models],
            [500000] * 24 + [444445])
        self.assertEqual(models[-1]["dst_amount"], 590129)
        self.assertEqual(
            [m["legacy_initialized"] for m in models],
            [False] + [True] * 24)
        self.assertEqual(
            [m["max_initialized"] for m in models],
            [False] * 22 + [True] * 3)
        # Token-2022: the same instructions naming that
        # program, with the same expectations and
        # models -- the two pinned programs agree on
        # every initialization shape here.
        cases_2022 = \
            test_validator.multisig_init_shapes_cases(
                addresses, behavior.TOKEN_2022_PROGRAM_ID)
        self.assertEqual(
            [label for label, *_ in cases_2022], labels)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases_2022],
            [ok for _l, _ix, ok, _r, _s, _m in cases])
        for (_l, ix, *_rest), (_l2, ix_2022, *_rest2) in \
                zip(cases, cases_2022, strict=True):
            self.assertEqual(
                ix_2022[0],
                chain.b58decode(
                    behavior.TOKEN_2022_PROGRAM_ID))
            self.assertEqual(ix_2022[1:], ix[1:])
        self.assertEqual(
            [model for *_x, model in cases_2022], models)

    def test_multisig_init_shapes_leg_gate(self):
        labels = [
            "initialize-legacy-wrong-rent-account",
            "initialize-legacy-rent-sysvar",
            "transfer-legacy-one-member",
            "transfer-legacy-two-members",
            "reinitialize-legacy-form",
            "initialize-duplicate-members",
            "transfer-duplicate-single-slot-member-alone",
            "transfer-duplicate-two-slot-member-alone",
            "initialize-duplicate-members-m3",
            "transfer-duplicate-m3-two-slot-member-alone",
            "transfer-duplicate-m3-two-distinct-keys",
            "initialize-single-member",
            "transfer-single-nonmember",
            "transfer-single-member",
            "initialize-full-threshold",
            "transfer-full-two-members",
            "transfer-full-three-members",
            "initialize-zero-members",
            "initialize-twelve-members",
            "initialize-twelve-members-legacy",
            "initialize-wrong-length-account",
            "initialize-system-owned-account",
            "initialize-max-members",
            "transfer-max-five-members",
            "transfer-max-six-members"]
        oks = [False, True, False, True, False,
               True, False, True, True, False,
               True, True, False, True, True,
               False, True, False, False, False,
               False, False, True, False, True]
        # The wrong-length and system-owned error
        # kinds are the one place the pinned programs
        # diverge; the gate states each program's own.
        def kinds_for(program_id):
            is_2022 = program_id == \
                behavior.TOKEN_2022_PROGRAM_ID
            return ["InvalidArgument", None,
                    "MissingRequiredSignature", None,
                    "Custom",
                    None, "MissingRequiredSignature",
                    None, None, "MissingRequiredSignature",
                    None, None, "MissingRequiredSignature",
                    None, None,
                    "MissingRequiredSignature", None,
                    "Custom", "Custom", "Custom",
                    "InvalidArgument" if is_2022
                    else "InvalidAccountData",
                    "IncorrectProgramId" if is_2022
                    else "ExternalAccountDataModified",
                    None, "MissingRequiredSignature",
                    None]
        signers = [[], [], ["member_1"],
                   ["member_1", "member_2"], [],
                   [], ["member_2"], ["member_1"], [],
                   ["member_1"],
                   ["member_1", "member_2"], [],
                   ["mallory"], ["member_1"], [],
                   ["member_1", "member_2"],
                   ["member_1", "member_2", "member_3"],
                   [], [], [],
                   [], [], [],
                   [f"member_{i}" for i in range(1, 6)],
                   [f"member_{i}" for i in range(6, 12)]]
        members = [f"member-{i}" for i in range(1, 13)]

        def shape(m, member_list):
            return {"m": m, "n": len(member_list),
                    "initialized": True,
                    "members": member_list}

        def leg(program_id, **overrides):
            base = {
                "all_agree": True, "pre_state_match": True,
                "token_program_id": program_id,
                "rent_sysvar":
                    test_validator.RENT_SYSVAR_ID,
                "multisig_len": test_validator.MULTISIG_LEN,
                "max_signers":
                    test_validator.MULTISIG_MAX_SIGNERS,
                "members": members,
                "dst_owner": "holder",
                "wrong_length":
                    test_validator.MULTISIG_INIT_WRONG_LENGTH,
                "cases": [
                    {"label": label, "actual_ok": ok,
                     "error_kind": kind,
                     "signers": case_signers,
                     "unchanged": not ok,
                     "state_match": True,
                     "lamports_match": True}
                    for label, ok, kind, case_signers in
                    zip(labels, oks, kinds_for(program_id),
                        signers, strict=True)],
                "bytes_match": {f"role-{i}": True
                                for i in range(17)},
                "src_amounts_before":
                    test_validator.MULTISIG_INIT_SRC_AMOUNTS,
                "transfer_amounts":
                    test_validator
                    .MULTISIG_INIT_TRANSFER_AMOUNTS,
                "src_amounts_after": {
                    shape_name:
                    test_validator
                    .MULTISIG_INIT_SRC_AMOUNTS[shape_name]
                    - test_validator
                    .MULTISIG_INIT_TRANSFER_AMOUNTS[
                        shape_name]
                    for shape_name in
                    test_validator.MULTISIG_INIT_SRC_AMOUNTS},
                "dst_amount_before":
                    test_validator
                    .MULTISIG_INIT_DST_AMOUNT_BEFORE,
                "dst_amount_after": 590129,
                "shapes_decoded": {
                    "legacy": shape(2, members[:3]),
                    "duplicate": shape(
                        2, [members[0], members[0],
                            members[1]]),
                    "duplicate3": shape(
                        3, [members[0], members[0],
                            members[1]]),
                    "single": shape(1, members[:1]),
                    "full": shape(3, members[:3]),
                    "max": shape(6, members[:11])},
                "rejected_decoded": {
                    "m": 0, "n": 0, "initialized": False,
                    "members": []},
                "system_owned_decoded": {
                    "m": 0, "n": 0, "initialized": False,
                    "members": []},
                "dst_decoded": {"amount": 590129,
                                "owner": "holder"}}
            base.update(overrides)
            return base

        spl = leg(behavior.TOKEN_PROGRAM_ID)
        self.assertTrue(
            test_validator._multisig_init_shapes_leg_ok(spl))
        leg_2022 = leg(behavior.TOKEN_2022_PROGRAM_ID)
        self.assertTrue(
            test_validator._multisig_init_shapes_leg_ok(
                leg_2022, behavior.TOKEN_2022_PROGRAM_ID))
        # The same outcomes pass either program's gate
        # only under that program's id.
        self.assertFalse(
            test_validator._multisig_init_shapes_leg_ok(
                spl, behavior.TOKEN_2022_PROGRAM_ID))
        self.assertFalse(
            test_validator._multisig_init_shapes_leg_ok(
                leg_2022))
        # A wrong-rent initialization, a single-slot
        # member moving alone, a two-slot member
        # satisfying m=3 alone, a twelve-member or
        # wrong-length or system-owned initialization,
        # or five members satisfying 6-of-11 each fail
        # the gate, as does a duplicate shape decoded
        # with distinct members.
        for index in (0, 6, 9, 18, 20, 21, 23):
            self.assertFalse(
                test_validator._multisig_init_shapes_leg_ok(
                    {**spl, "cases": [
                        {**spl["cases"][index],
                         "actual_ok": True,
                         "error_kind": None,
                         "unchanged": False}
                        if i == index else case
                        for i, case in
                        enumerate(spl["cases"])]}))
        self.assertFalse(
            test_validator._multisig_init_shapes_leg_ok(
                {**spl, "shapes_decoded": {
                    **spl["shapes_decoded"],
                    "duplicate": shape(2, members[:3])}}))
        self.assertFalse(
            test_validator._multisig_init_shapes_leg_ok(
                {**spl, "dst_amount_after": 590128}))

    def _multisig_account_init_addresses(self):
        roles = ("mint", "mint_uninitialized", "dst",
                 "holder", "mallory", "member_a",
                 "member_b", "member_c", "multisig",
                 "multisig_late", "src_legacy",
                 "src_account2", "src_account3",
                 "src_immutable165", "src_immutable170",
                 "src_late", "src_excess", "src_rejected",
                 "src_wrong_length", "src_system_owned")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=61)}

    def test_multisig_account_init_case_shapes(self):
        addresses = self._multisig_account_init_addresses()
        cases = test_validator.multisig_account_init_cases(
            addresses)
        labels = [
            "initialize-account-legacy-wrong-rent",
            "initialize-account-legacy",
            "reinitialize-account-legacy",
            "initialize-account2-wrong-rent",
            "initialize-account2",
            "initialize-account3",
            "mint-to-legacy",
            "mint-to-account2",
            "mint-to-account3",
            "transfer-legacy-one-member",
            "transfer-legacy-two-members",
            "transfer-account2-two-members",
            "transfer-account3-two-members",
            "initialize-immutable-owner-165",
            "initialize-account3-immutable-165",
            "mint-to-immutable-165",
            "set-owner-immutable-165-two-members",
            "transfer-immutable-165-new-owner",
            "initialize-immutable-owner-170",
            "initialize-account3-immutable-170",
            "mint-to-immutable-170",
            "set-owner-immutable-170-two-members",
            "transfer-immutable-170-two-members",
            "initialize-account-owner-uninitialized-multisig",
            "mint-to-late",
            "transfer-late-before-multisig-init",
            "initialize-multisig-late",
            "transfer-late-two-members",
            "initialize-account-uninitialized-mint",
            "initialize-account-wrong-length",
            "initialize-account-system-owned",
            "initialize-account-excess-lamports",
            "initialize-immutable-owner-after-init"]
        self.assertEqual([label for label, *_ in cases],
                         labels)
        # SPL Token outcomes: the 165-byte immutable-owner
        # request succeeds, the whole 170-byte segment
        # is refused.
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [False, True, False, False, True,
             True, True, True, True, False,
             True, True, True, True, True,
             True, True, True, False, False,
             False, False, False, True, True,
             False, True, True, False, False,
             False, True, False])
        # No member signs any initialization; the holder
        # signs only minting and the post-rotation
        # transfer.
        self.assertEqual(
            [signers for *_x, signers, _m in cases],
            [(), (), (), (), (),
             (), ("holder",), ("holder",), ("holder",),
             ("member_a",),
             ("member_a", "member_b"),
             ("member_b", "member_c"),
             ("member_a", "member_c"), (), (),
             ("holder",), ("member_a", "member_b"),
             ("holder",), (), (),
             ("holder",), ("member_a", "member_b"),
             ("member_a", "member_b"), (), ("holder",),
             ("member_a", "member_b"), (),
             ("member_a", "member_b"), (), (),
             (), (), ()])
        token_key = chain.b58decode(behavior.TOKEN_PROGRAM_ID)
        rent_key = chain.b58decode(
            test_validator.RENT_SYSVAR_ID)
        mint = addresses["mint"]
        multisig = addresses["multisig"]
        # Legacy InitializeAccount: data [1], the owner
        # an account reference, rent last; the
        # wrong-rent refusal differs only in that slot.
        pid, accounts, data = cases[1][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(data, bytes([1]))
        self.assertEqual(accounts, [
            (addresses["src_legacy"], False, True),
            (mint, False, False),
            (multisig, False, False),
            (rent_key, False, False)])
        self.assertEqual(cases[0][1][2], data)
        self.assertEqual(cases[0][1][1][:3], accounts[:3])
        self.assertEqual(cases[0][1][1][3],
                         (addresses["mallory"], False, False))
        # InitializeAccount2: data [16] plus the owner,
        # rent listed; InitializeAccount3: data [18]
        # plus the owner, no rent account.
        pid, accounts, data = cases[4][1]
        self.assertEqual(data, bytes([16]) + multisig)
        self.assertEqual(accounts, [
            (addresses["src_account2"], False, True),
            (mint, False, False),
            (rent_key, False, False)])
        self.assertEqual(cases[3][1][1][2],
                         (addresses["mallory"], False, False))
        pid, accounts, data = cases[5][1]
        self.assertEqual(data, bytes([18]) + multisig)
        self.assertEqual(accounts, [
            (addresses["src_account3"], False, True),
            (mint, False, False)])
        # InitializeImmutableOwner: data [22], the
        # account alone, at both lengths and after
        # initialization.
        for index, role in ((13, "src_immutable165"),
                            (18, "src_immutable170"),
                            (32, "src_account3")):
            pid, accounts, data = cases[index][1]
            self.assertEqual(data, bytes([22]))
            self.assertEqual(
                accounts, [(addresses[role], False, True)])
        # The late segment names the uninitialized
        # multisig as owner and authority before it
        # initializes, then initializes it 2-of-3.
        self.assertEqual(
            cases[23][1][2],
            bytes([18]) + addresses["multisig_late"])
        self.assertEqual(cases[25][1][1][3],
                         (addresses["multisig_late"],
                          False, False))
        self.assertEqual(cases[26][1][2], bytes([19, 2]))
        self.assertEqual(
            [a[0] for a in cases[26][1][1][1:]],
            [addresses[role] for role in
             ("member_a", "member_b", "member_c")])
        # Modeled state: amounts fall only on each
        # shape's successful transfer, the destination
        # and supply accumulate exactly, the SPL
        # 170-byte source never initializes or funds,
        # and the excess source initializes empty.
        models = [model for *_x, model in cases]
        self.assertEqual(
            [m["src_legacy_amount"] for m in models],
            [0] * 6 + [1000000] * 4 + [876543] * 23)
        self.assertEqual(
            [m["src_immutable170_amount"] for m in models],
            [0] * 33)
        self.assertEqual(
            [m["immutable170_initialized"] for m in models],
            [False] * 33)
        self.assertEqual(
            [m["multisig_late_initialized"]
             for m in models],
            [False] * 26 + [True] * 7)
        self.assertEqual(models[-1]["dst_amount"], 490128)
        self.assertEqual(models[-1]["supply"], 3900007)
        self.assertEqual(models[-1]["src_excess_amount"], 0)
        self.assertTrue(models[-1]["excess_initialized"])

    def test_multisig_account_init_2022_divergence(self):
        addresses = self._multisig_account_init_addresses()
        spl = test_validator.multisig_account_init_cases(
            addresses)
        cases_2022 = \
            test_validator.multisig_account_init_cases(
                addresses, behavior.TOKEN_2022_PROGRAM_ID)
        self.assertEqual(
            [label for label, *_ in cases_2022],
            [label for label, *_ in spl])
        # Same instructions naming the other program,
        # same signers; expectations diverge exactly at
        # the immutable-owner segment (indices 13 and
        # 18-22), where Token-2022 refuses the 165-byte
        # request and accepts the 170-byte account.
        for (_l, ix, *_rest), (_l2, ix_2022, *_rest2) in \
                zip(spl, cases_2022, strict=True):
            self.assertEqual(
                ix_2022[0],
                chain.b58decode(
                    behavior.TOKEN_2022_PROGRAM_ID))
            self.assertEqual(ix_2022[1:], ix[1:])
        self.assertEqual(
            [signers for *_x, signers, _m in cases_2022],
            [signers for *_x, signers, _m in spl])
        self.assertEqual(
            [i for i, (a, b) in enumerate(
                zip(spl, cases_2022, strict=True))
             if a[2] != b[2]],
            [13, 18, 19, 20, 22])
        self.assertFalse(cases_2022[13][2])
        self.assertTrue(all(cases_2022[i][2]
                            for i in (18, 19, 20, 22)))
        # The owner rotation is refused under both, for
        # different modeled reasons.
        self.assertFalse(spl[21][2])
        self.assertFalse(cases_2022[21][2])
        models = [model for *_x, model in cases_2022]
        self.assertEqual(
            [m["immutable170_extension"] for m in models],
            [False] * 18 + [True] * 15)
        self.assertEqual(
            [m["immutable170_initialized"] for m in models],
            [False] * 19 + [True] * 14)
        self.assertEqual(
            models[-1]["src_immutable170_amount"], 522223)
        self.assertEqual(models[-1]["dst_amount"], 567905)
        self.assertEqual(models[-1]["supply"], 4500007)
        # Outside the immutable segment the models
        # agree case for case.
        spl_models = [model for *_x, model in spl]
        for index in range(18):
            self.assertEqual(models[index],
                             spl_models[index])

    def _multisig_account_init_leg(self, program_id):
        is_2022 = program_id == \
            behavior.TOKEN_2022_PROGRAM_ID
        labels = [
            "initialize-account-legacy-wrong-rent",
            "initialize-account-legacy",
            "reinitialize-account-legacy",
            "initialize-account2-wrong-rent",
            "initialize-account2",
            "initialize-account3",
            "mint-to-legacy",
            "mint-to-account2",
            "mint-to-account3",
            "transfer-legacy-one-member",
            "transfer-legacy-two-members",
            "transfer-account2-two-members",
            "transfer-account3-two-members",
            "initialize-immutable-owner-165",
            "initialize-account3-immutable-165",
            "mint-to-immutable-165",
            "set-owner-immutable-165-two-members",
            "transfer-immutable-165-new-owner",
            "initialize-immutable-owner-170",
            "initialize-account3-immutable-170",
            "mint-to-immutable-170",
            "set-owner-immutable-170-two-members",
            "transfer-immutable-170-two-members",
            "initialize-account-owner-uninitialized-multisig",
            "mint-to-late",
            "transfer-late-before-multisig-init",
            "initialize-multisig-late",
            "transfer-late-two-members",
            "initialize-account-uninitialized-mint",
            "initialize-account-wrong-length",
            "initialize-account-system-owned",
            "initialize-account-excess-lamports",
            "initialize-immutable-owner-after-init"]
        oks = [False, True, False, False, True,
               True, True, True, True, False,
               True, True, True, not is_2022, True,
               True, True, True, is_2022, is_2022,
               is_2022, False, is_2022, True, True,
               False, True, True, False, False,
               False, True, False]
        kinds = ["InvalidArgument", None, "Custom",
                 "InvalidArgument", None,
                 None, None, None, None,
                 "MissingRequiredSignature",
                 None, None, None,
                 "InvalidAccountData" if is_2022 else None,
                 None,
                 None, None, None,
                 None if is_2022 else "InvalidAccountData",
                 None if is_2022 else "InvalidAccountData",
                 None if is_2022 else "InvalidAccountData",
                 "Custom" if is_2022 else "InvalidArgument",
                 None if is_2022 else "InvalidAccountData",
                 None, None,
                 "UninitializedAccount", None, None,
                 "Custom", "InvalidAccountData",
                 "IncorrectProgramId" if is_2022
                 else "ExternalAccountDataModified",
                 None, "Custom"]
        signers = [[], [], [], [], [],
                   [], ["holder"], ["holder"], ["holder"],
                   ["member_a"],
                   ["member_a", "member_b"],
                   ["member_b", "member_c"],
                   ["member_a", "member_c"], [], [],
                   ["holder"], ["member_a", "member_b"],
                   ["holder"], [], [],
                   ["holder"], ["member_a", "member_b"],
                   ["member_a", "member_b"], [], ["holder"],
                   ["member_a", "member_b"], [],
                   ["member_a", "member_b"], [], [],
                   [], [], []]
        members = ["member-a", "member-b", "member-c"]
        dst_after = 567905 if is_2022 else 490128
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id": program_id,
            "rent_sysvar": test_validator.RENT_SYSVAR_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "members": members,
            "dst_owner": "holder",
            "multisig_account": "multisig",
            "immutable_len": test_validator
            .MULTISIG_ACCOUNT_INIT_IMMUTABLE_LEN,
            "wrong_length": test_validator
            .MULTISIG_ACCOUNT_INIT_WRONG_LENGTH,
            "excess_lamports": test_validator
            .MULTISIG_ACCOUNT_INIT_EXCESS_LAMPORTS,
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind,
                 "signers": case_signers,
                 "unchanged": not ok or index == 13,
                 "state_match": True,
                 "lamports_match": True}
                for index, (label, ok, kind, case_signers)
                in enumerate(zip(labels, oks, kinds,
                                 signers, strict=True))],
            "bytes_match": {f"role-{i}": True
                            for i in range(15)},
            "mint_amounts": test_validator
            .MULTISIG_ACCOUNT_INIT_MINT_AMOUNTS,
            "transfer_amounts": test_validator
            .MULTISIG_ACCOUNT_INIT_TRANSFER_AMOUNTS,
            "dst_amount_before": test_validator
            .MULTISIG_ACCOUNT_INIT_DST_AMOUNT_BEFORE,
            "dst_amount_after": dst_after,
            "src_amounts_after": {
                "legacy": 876543, "account2": 788889,
                "account3": 700001,
                "immutable165": 611112,
                "immutable170": 522223 if is_2022 else 0,
                "late": 433334, "excess": 0},
            "supply_after": 4500007 if is_2022 else 3900007,
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "late_multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "dst_decoded": {"amount": dst_after,
                            "owner": "holder"},
            "immutable165_decoded": {
                "amount": 611112, "owner": "holder",
                "state": 1},
            "immutable170_decoded": {
                "amount": 522223 if is_2022 else 0,
                "owner": "multisig" if is_2022 else
                "11111111111111111111111111111111",
                "state": 1 if is_2022 else 0},
            "immutable170_tail_hex":
                "0207000000" if is_2022 else "0000000000"}

    def test_multisig_account_init_leg_gate(self):
        spl = self._multisig_account_init_leg(
            behavior.TOKEN_PROGRAM_ID)
        self.assertTrue(
            test_validator._multisig_account_init_leg_ok(
                spl))
        leg_2022 = self._multisig_account_init_leg(
            behavior.TOKEN_2022_PROGRAM_ID)
        self.assertTrue(
            test_validator._multisig_account_init_leg_ok(
                leg_2022, behavior.TOKEN_2022_PROGRAM_ID))
        # Each program's outcomes pass only under that
        # program's id: the immutable-owner segment is
        # not interchangeable.
        self.assertFalse(
            test_validator._multisig_account_init_leg_ok(
                spl, behavior.TOKEN_2022_PROGRAM_ID))
        self.assertFalse(
            test_validator._multisig_account_init_leg_ok(
                leg_2022))

    def test_multisig_account_init_leg_gate_mutations(self):
        spl = self._multisig_account_init_leg(
            behavior.TOKEN_PROGRAM_ID)
        leg_2022 = self._multisig_account_init_leg(
            behavior.TOKEN_2022_PROGRAM_ID)
        # A wrong-rent initialization landing, a
        # one-member transfer, the late transfer landing
        # before its multisig initializes, or an
        # uninitialized-mint initialization each fail
        # the gate.
        for index in (0, 3, 9, 25, 28, 29, 30):
            self.assertFalse(
                test_validator
                ._multisig_account_init_leg_ok(
                    {**spl, "cases": [
                        {**spl["cases"][index],
                         "actual_ok": True,
                         "error_kind": None,
                         "unchanged": False}
                        if i == index else case
                        for i, case in
                        enumerate(spl["cases"])]}))
        # The SPL immutable-owner no-op must succeed
        # unchanged; a state change there, or the
        # 170-byte account initializing under SPL, fails.
        self.assertFalse(
            test_validator._multisig_account_init_leg_ok(
                {**spl, "cases": [
                    {**case, "unchanged": False}
                    if i == 13 else case
                    for i, case in enumerate(spl["cases"])]}))
        self.assertFalse(
            test_validator._multisig_account_init_leg_ok(
                {**spl,
                 "immutable170_tail_hex": "0207000000"}))
        # Under Token-2022 the locked owner rotating,
        # the 165-byte request landing, or a missing
        # extension tail each fail the gate.
        for index in (13, 21):
            self.assertFalse(
                test_validator
                ._multisig_account_init_leg_ok(
                    {**leg_2022, "cases": [
                        {**leg_2022["cases"][index],
                         "actual_ok": True,
                         "error_kind": None,
                         "unchanged": False}
                        if i == index else case
                        for i, case in
                        enumerate(leg_2022["cases"])]},
                    behavior.TOKEN_2022_PROGRAM_ID))
        self.assertFalse(
            test_validator._multisig_account_init_leg_ok(
                {**leg_2022,
                 "immutable170_tail_hex": "0000000000"},
                behavior.TOKEN_2022_PROGRAM_ID))
        self.assertFalse(
            test_validator._multisig_account_init_leg_ok(
                {**leg_2022, "dst_amount_after": 567904},
                behavior.TOKEN_2022_PROGRAM_ID))

    def _multisig_mint_init_addresses(self):
        roles = ("holder", "mallory", "member_a",
                 "member_b", "member_c", "multisig",
                 "multisig_late", "mint_legacy",
                 "mint_mint2", "mint_nofreeze", "mint_dec0",
                 "mint_dec255", "mint_late", "mint_excess",
                 "acct_legacy", "acct_mint2",
                 "acct_nofreeze", "acct_dec255",
                 "acct_late", "mint_wrong_length",
                 "mint_system_owned")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=101)}

    def test_multisig_mint_init_case_shapes(self):
        addresses = self._multisig_mint_init_addresses()
        cases = test_validator.multisig_mint_init_cases(
            addresses)
        labels = [
            "initialize-mint-legacy-wrong-rent",
            "initialize-mint-legacy",
            "reinitialize-mint-legacy",
            "reinitialize-mint2-on-legacy",
            "initialize-account-legacy",
            "mint-legacy-one-member",
            "mint-legacy-two-members",
            "freeze-legacy-one-member",
            "freeze-legacy-two-members",
            "thaw-legacy-one-member",
            "thaw-legacy-two-members",
            "initialize-mint2",
            "initialize-account-mint2",
            "mint-mint2-two-members",
            "initialize-mint2-no-freeze-authority",
            "initialize-account-nofreeze",
            "mint-nofreeze-two-members",
            "freeze-nofreeze-two-members",
            "initialize-mint2-decimals-zero",
            "initialize-mint2-decimals-255",
            "initialize-account-dec255",
            "mint-checked-dec255-wrong-decimals",
            "mint-checked-dec255-two-members",
            "initialize-mint2-late-multisig-authority",
            "initialize-account-late",
            "mint-late-before-multisig-init",
            "freeze-late-before-multisig-init",
            "initialize-multisig-late",
            "mint-late-two-members",
            "initialize-mint-wrong-length",
            "initialize-mint-system-owned",
            "initialize-mint2-excess-lamports"]
        self.assertEqual([label for label, *_ in cases],
                         labels)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [False, True, False, False, True,
             False, True, False, True, False,
             True, True, True, True, True,
             True, True, False, True, True,
             True, False, True, True, True,
             False, False, True, True, False,
             False, True])
        # No member signs any initialization; minting
        # and freeze/thaw sign at threshold, and the
        # one-member refusals sign below it.
        self.assertEqual(
            [signers for *_x, signers, _m in cases],
            [(), (), (), (), (),
             ("member_a",), ("member_a", "member_b"),
             ("member_a",), ("member_b", "member_c"),
             ("member_a",), ("member_a", "member_c"),
             (), (), ("member_b", "member_c"), (),
             (), ("member_a", "member_b"),
             ("member_a", "member_b"), (), (),
             (), ("member_a", "member_b"),
             ("member_a", "member_c"), (), (),
             ("member_a", "member_b"),
             ("member_a", "member_b"), (),
             ("member_b", "member_c"), (), (),
             ()])
        token_key = chain.b58decode(behavior.TOKEN_PROGRAM_ID)
        rent_key = chain.b58decode(
            test_validator.RENT_SYSVAR_ID)
        multisig = addresses["multisig"]
        # Legacy InitializeMint: data [0, decimals]
        # plus both authorities, rent last; the
        # wrong-rent refusal differs only in that slot.
        pid, accounts, data = cases[1][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(
            data, bytes([0, behavior.DECIMALS]) + multisig
            + b"\x01" + multisig)
        self.assertEqual(accounts, [
            (addresses["mint_legacy"], False, True),
            (rent_key, False, False)])
        self.assertEqual(cases[0][1][2], data)
        self.assertEqual(cases[0][1][1][0], accounts[0])
        self.assertEqual(cases[0][1][1][1],
                         (addresses["mallory"], False, False))
        # InitializeMint2: data [20, decimals] plus the
        # authorities, the mint alone; re-initializing
        # the legacy mint through it names that mint.
        pid, accounts, data = cases[11][1]
        self.assertEqual(
            data, bytes([20, behavior.DECIMALS]) + multisig
            + b"\x01" + multisig)
        self.assertEqual(accounts, [
            (addresses["mint_mint2"], False, True)])
        self.assertEqual(cases[3][1][2], data)
        self.assertEqual(cases[3][1][1], [
            (addresses["mint_legacy"], False, True)])
        # No freeze authority is a bare zero COption
        # tag, 32 bytes shorter than a present one.
        self.assertEqual(
            cases[14][1][2],
            bytes([20, behavior.DECIMALS]) + multisig
            + b"\x00")
        self.assertEqual(
            cases[31][1][2],
            bytes([20, behavior.DECIMALS]) + multisig
            + b"\x00")
        # The decimals edges ride in the data verbatim,
        # and the checked mints claim decimals 6 and
        # 255 respectively in their trailing byte.
        self.assertEqual(cases[18][1][2][:2], bytes([20, 0]))
        self.assertEqual(cases[19][1][2][:2],
                         bytes([20, 255]))
        self.assertEqual(cases[21][1][2][-1],
                         behavior.DECIMALS)
        self.assertEqual(cases[22][1][2][-1], 255)
        self.assertEqual(cases[21][1][2][0], 14)
        self.assertEqual(cases[22][1][2][0], 14)
        self.assertEqual(
            struct.unpack_from("<Q", cases[21][1][2], 1)[0],
            test_validator.MULTISIG_MINT_INIT_REFUSAL_AMOUNT)
        self.assertEqual(
            struct.unpack_from("<Q", cases[22][1][2], 1)[0],
            test_validator
            .MULTISIG_MINT_INIT_MINT_AMOUNTS["dec255"])
        # The late mint names the uninitialized
        # multisig as both authorities before it
        # initializes 2-of-3.
        late = addresses["multisig_late"]
        self.assertEqual(
            cases[23][1][2],
            bytes([20, behavior.DECIMALS]) + late
            + b"\x01" + late)
        self.assertEqual(cases[25][1][1][2],
                         (late, False, False))
        self.assertEqual(cases[27][1][2], bytes([19, 2]))
        self.assertEqual(
            [a[0] for a in cases[27][1][1][1:]],
            [addresses[role] for role in
             ("member_a", "member_b", "member_c")])
        # The rejected mints are the wrong-length and
        # system-owned accounts, nothing else changed.
        self.assertEqual(cases[29][1][1], [
            (addresses["mint_wrong_length"], False, True)])
        self.assertEqual(cases[30][1][1], [
            (addresses["mint_system_owned"], False, True)])
        # Modeled state: supplies rise only on each
        # shape's successful mint, the legacy account
        # freezes and thaws, and the late multisig
        # initializes only at its own case.
        models = [model for *_x, model in cases]
        self.assertEqual(
            [m["supply_legacy"] for m in models],
            [0] * 6 + [1000000] * 26)
        self.assertEqual(
            [m["acct_legacy_state"] for m in models],
            [1] * 8 + [2, 2] + [1] * 22)
        self.assertEqual(
            [m["multisig_late_initialized"]
             for m in models],
            [False] * 27 + [True] * 5)
        self.assertEqual(
            {shape: models[-1][f"supply_{shape}"]
             for shape in
             test_validator.MULTISIG_MINT_INIT_MINT_AMOUNTS},
            test_validator.MULTISIG_MINT_INIT_MINT_AMOUNTS)
        self.assertTrue(models[-1]["mint_dec0_initialized"])
        self.assertTrue(models[-1]["mint_excess_initialized"])

    def test_multisig_mint_init_2022_agreement(self):
        addresses = self._multisig_mint_init_addresses()
        spl = test_validator.multisig_mint_init_cases(
            addresses)
        cases_2022 = \
            test_validator.multisig_mint_init_cases(
                addresses, behavior.TOKEN_2022_PROGRAM_ID)
        # Same labels, outcomes, signers, and models;
        # the instructions differ only in the program
        # they name. The one divergence between the
        # pinned programs in this leg -- the
        # system-owned refusal's error kind -- is a
        # runtime outcome, stated in the gate, not in
        # the pure cases.
        self.assertEqual(
            [label for label, *_ in cases_2022],
            [label for label, *_ in spl])
        for (_l, ix, ok, _r, signers, model), \
                (_l2, ix_2022, ok_2022, _r2, signers_2022,
                 model_2022) in zip(spl, cases_2022,
                                    strict=True):
            self.assertEqual(
                ix_2022[0],
                chain.b58decode(
                    behavior.TOKEN_2022_PROGRAM_ID))
            self.assertEqual(ix_2022[1:], ix[1:])
            self.assertEqual(ok_2022, ok)
            self.assertEqual(signers_2022, signers)
            self.assertEqual(model_2022, model)

    def _multisig_mint_init_leg(self, program_id):
        is_2022 = program_id == \
            behavior.TOKEN_2022_PROGRAM_ID
        labels = [
            "initialize-mint-legacy-wrong-rent",
            "initialize-mint-legacy",
            "reinitialize-mint-legacy",
            "reinitialize-mint2-on-legacy",
            "initialize-account-legacy",
            "mint-legacy-one-member",
            "mint-legacy-two-members",
            "freeze-legacy-one-member",
            "freeze-legacy-two-members",
            "thaw-legacy-one-member",
            "thaw-legacy-two-members",
            "initialize-mint2",
            "initialize-account-mint2",
            "mint-mint2-two-members",
            "initialize-mint2-no-freeze-authority",
            "initialize-account-nofreeze",
            "mint-nofreeze-two-members",
            "freeze-nofreeze-two-members",
            "initialize-mint2-decimals-zero",
            "initialize-mint2-decimals-255",
            "initialize-account-dec255",
            "mint-checked-dec255-wrong-decimals",
            "mint-checked-dec255-two-members",
            "initialize-mint2-late-multisig-authority",
            "initialize-account-late",
            "mint-late-before-multisig-init",
            "freeze-late-before-multisig-init",
            "initialize-multisig-late",
            "mint-late-two-members",
            "initialize-mint-wrong-length",
            "initialize-mint-system-owned",
            "initialize-mint2-excess-lamports"]
        oks = [False, True, False, False, True,
               False, True, False, True, False,
               True, True, True, True, True,
               True, True, False, True, True,
               True, False, True, True, True,
               False, False, True, True, False,
               False, True]
        kinds = ["InvalidArgument", None, "Custom",
                 "Custom", None,
                 "MissingRequiredSignature", None,
                 "MissingRequiredSignature", None,
                 "MissingRequiredSignature", None, None,
                 None, None, None,
                 None, None, "Custom", None, None,
                 None, "Custom", None, None, None,
                 "UninitializedAccount",
                 "UninitializedAccount", None, None,
                 "InvalidAccountData",
                 "IncorrectProgramId" if is_2022
                 else "ExternalAccountDataModified",
                 None]
        signers = [[], [], [], [], [],
                   ["member_a"], ["member_a", "member_b"],
                   ["member_a"], ["member_b", "member_c"],
                   ["member_a"], ["member_a", "member_c"],
                   [], [], ["member_b", "member_c"], [],
                   [], ["member_a", "member_b"],
                   ["member_a", "member_b"], [], [],
                   [], ["member_a", "member_b"],
                   ["member_a", "member_c"], [], [],
                   ["member_a", "member_b"],
                   ["member_a", "member_b"], [],
                   ["member_b", "member_c"], [], [],
                   []]
        members = ["member-a", "member-b", "member-c"]
        amounts = test_validator \
            .MULTISIG_MINT_INIT_MINT_AMOUNTS
        decimals = test_validator \
            .MULTISIG_MINT_INIT_DECIMALS

        def authority(shape):
            return "multisig-late" if shape == "late" \
                else "multisig"

        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id": program_id,
            "rent_sysvar": test_validator.RENT_SYSVAR_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "members": members,
            "holder": "holder",
            "multisig_account": "multisig",
            "late_multisig_account": "multisig-late",
            "decimals": dict(decimals),
            "mint_amounts": dict(amounts),
            "wrong_length": test_validator
            .MULTISIG_MINT_INIT_WRONG_LENGTH,
            "excess_lamports": test_validator
            .MULTISIG_MINT_INIT_EXCESS_LAMPORTS,
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind,
                 "signers": case_signers,
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True}
                for label, ok, kind, case_signers
                in zip(labels, oks, kinds, signers,
                       strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(16)},
            "supplies_after": dict(amounts),
            "acct_amounts_after": dict(amounts),
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "late_multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mints_decoded": {
                shape: {
                    "initialized": True,
                    "decimals": shape_decimals,
                    "supply": amounts.get(shape, 0),
                    "mint_authority": authority(shape),
                    "freeze_authority": None
                    if shape in ("nofreeze", "excess")
                    else authority(shape)}
                for shape, shape_decimals
                in decimals.items()},
            "accts_decoded": {
                shape: {"amount": amount, "state": 1,
                        "owner": "holder"}
                for shape, amount in amounts.items()}}

    def test_multisig_mint_init_leg_gate(self):
        spl = self._multisig_mint_init_leg(
            behavior.TOKEN_PROGRAM_ID)
        self.assertTrue(
            test_validator._multisig_mint_init_leg_ok(
                spl))
        leg_2022 = self._multisig_mint_init_leg(
            behavior.TOKEN_2022_PROGRAM_ID)
        self.assertTrue(
            test_validator._multisig_mint_init_leg_ok(
                leg_2022, behavior.TOKEN_2022_PROGRAM_ID))
        # Each program's leg passes only under its own
        # id, and the system-owned error kind is not
        # interchangeable between them.
        self.assertFalse(
            test_validator._multisig_mint_init_leg_ok(
                spl, behavior.TOKEN_2022_PROGRAM_ID))
        self.assertFalse(
            test_validator._multisig_mint_init_leg_ok(
                leg_2022))
        self.assertFalse(
            test_validator._multisig_mint_init_leg_ok(
                {**leg_2022, "cases": [
                    {**case, "error_kind":
                     "ExternalAccountDataModified"}
                    if i == 30 else case
                    for i, case in
                    enumerate(leg_2022["cases"])]},
                behavior.TOKEN_2022_PROGRAM_ID))

    def test_multisig_mint_init_leg_gate_mutations(self):
        spl = self._multisig_mint_init_leg(
            behavior.TOKEN_PROGRAM_ID)
        # A wrong-rent initialization landing, a
        # re-initialization, a one-member mint or
        # freeze, the no-freeze mint freezing, a
        # wrong-decimals checked mint, a late mint or
        # freeze before its multisig initializes, or
        # a wrong-length / system-owned initialization
        # each fail the gate.
        for index in (0, 2, 3, 5, 7, 9, 17, 21, 25, 26,
                      29, 30):
            self.assertFalse(
                test_validator
                ._multisig_mint_init_leg_ok(
                    {**spl, "cases": [
                        {**spl["cases"][index],
                         "actual_ok": True,
                         "error_kind": None,
                         "unchanged": False}
                        if i == index else case
                        for i, case in
                        enumerate(spl["cases"])]}))
        # A refusal that changed state, a decimals
        # byte stored as 6 instead of 255, a freeze
        # authority appearing on the no-freeze mint,
        # or a supply off by one each fail the gate.
        self.assertFalse(
            test_validator._multisig_mint_init_leg_ok(
                {**spl, "cases": [
                    {**case, "unchanged": False}
                    if i == 17 else case
                    for i, case in enumerate(spl["cases"])]}))
        self.assertFalse(
            test_validator._multisig_mint_init_leg_ok(
                {**spl, "mints_decoded": {
                    **spl["mints_decoded"],
                    "dec255": {
                        **spl["mints_decoded"]["dec255"],
                        "decimals": 6}}}))
        self.assertFalse(
            test_validator._multisig_mint_init_leg_ok(
                {**spl, "mints_decoded": {
                    **spl["mints_decoded"],
                    "nofreeze": {
                        **spl["mints_decoded"]["nofreeze"],
                        "freeze_authority": "multisig"}}}))
        self.assertFalse(
            test_validator._multisig_mint_init_leg_ok(
                {**spl, "supplies_after": {
                    **spl["supplies_after"],
                    "legacy": 999999}}))

    def _multisig_query_addresses(self):
        roles = ("mallory", "member_a", "member_b",
                 "member_c", "multisig", "mint_dec6",
                 "mint_dec0", "mint_dec255",
                 "mint_uninitialized", "mint_system_owned",
                 "acct")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=141)}

    def test_multisig_query_case_shapes(self):
        addresses = self._multisig_query_addresses()
        cases = test_validator.multisig_query_cases(addresses)
        self.assertEqual(len(cases), 39)
        # No query needs a member: only the nonmember
        # and one-member signer cases sign at all, and
        # both succeed like the unsigned reads.
        self.assertEqual(
            [signers for *_x, signers, _m, _r in cases],
            [()] * 10 + [("mallory",), (), (), ("member_a",)]
            + [()] * 25)
        # The model never moves: queries write nothing.
        self.assertTrue(all(
            model == {"supply_dec6": 1234567,
                      "acct_amount": 1234567}
            for *_x, model, _r in cases))
        token_key = chain.b58decode(behavior.TOKEN_PROGRAM_ID)
        mint = addresses["mint_dec6"]
        # GetAccountDataSize: data [21], the mint alone
        # readonly; the refusals differ in one slot --
        # mint account, account count, program named,
        # or a trailing byte the SPL bytes ignore.
        pid, accounts, data = cases[0][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(data, bytes([21]))
        self.assertEqual(accounts, [(mint, False, False)])
        self.assertEqual(cases[3][1][1], [
            (addresses["mint_uninitialized"], False, False)])
        self.assertEqual(cases[5][1][1], [
            (addresses["acct"], False, False)])
        self.assertEqual(cases[6][1][1], [
            (addresses["multisig"], False, False)])
        self.assertEqual(cases[7][1][1], [])
        self.assertEqual(
            cases[8][1][0],
            chain.b58decode(behavior.TOKEN_2022_PROGRAM_ID))
        self.assertEqual(cases[8][1][1:], cases[0][1][1:])
        self.assertEqual(cases[9][1][2], bytes([21, 0]))
        self.assertTrue(cases[9][2])
        # AmountToUiAmount: data [23] plus the u64; the
        # truncated case keeps two amount bytes, the
        # trailing case appends one byte the SPL bytes
        # ignore.
        pid, accounts, data = cases[13][1]
        self.assertEqual(pid, token_key)
        self.assertEqual(
            data, bytes([23]) + struct.pack("<Q", 1234567))
        self.assertEqual(accounts, [(mint, False, False)])
        self.assertEqual(cases[19][1][2],
                         bytes([23]) + struct.pack("<Q", 5)[:2])
        self.assertEqual(
            cases[20][1][2],
            bytes([23]) + struct.pack("<Q", 5) + b"\x00")
        self.assertTrue(cases[20][2])
        # UiAmountToAmount: data [24] plus the string
        # verbatim, invalid UTF-8 included.
        self.assertEqual(cases[22][1][2], bytes([24]) + b"1.234567")
        self.assertEqual(cases[26][1][2], bytes([24]) + b"+")
        self.assertEqual(cases[29][1][2], bytes([24]))
        self.assertEqual(cases[37][1][2], bytes([24, 0xFF]))
        # Expected return bytes: 165 as a u64 for the
        # size, exact strings for the formatting, u64s
        # for the parsing, None for every refusal.
        returns = [expected for *_x, expected in cases]
        self.assertEqual(returns[0], struct.pack("<Q", 165))
        self.assertEqual(returns[13], b"1.234567")
        self.assertEqual(returns[15], b"18446744073709.551615")
        self.assertEqual(returns[17], b"0." + b"0" * 254 + b"1")
        self.assertEqual(len(returns[17]), 257)
        self.assertEqual(returns[22], struct.pack("<Q", 1234567))
        self.assertEqual(returns[26], struct.pack("<Q", 0))
        self.assertEqual(returns[32],
                         struct.pack("<Q", 2 ** 64 - 1))
        self.assertEqual(
            [expected is None for expected in returns],
            [not ok for _l, _ix, ok, *_x in cases])

    def test_multisig_query_2022_agreement(self):
        addresses = self._multisig_query_addresses()
        spl = test_validator.multisig_query_cases(addresses)
        cases_2022 = test_validator.multisig_query_cases(
            addresses, behavior.TOKEN_2022_PROGRAM_ID)
        # Same labels, signers, and models. Outcomes
        # diverge only on the two trailing-byte cases
        # (indices 9 and 20), which the SPL bytes answer
        # and the Token-2022 bytes refuse; instructions
        # differ only in the program named, except the
        # cross-program case, which names the other
        # program in each leg.
        self.assertEqual(
            [label for label, *_ in cases_2022],
            [label for label, *_ in spl])
        for index, ((ix, ok, signers, model, expected),
                    (ix_2022, ok_2022, signers_2022,
                     model_2022, expected_2022)) in enumerate(
                        zip([(c[1], c[2], c[4], c[5], c[6])
                             for c in spl],
                            [(c[1], c[2], c[4], c[5], c[6])
                             for c in cases_2022],
                            strict=True)):
            named = behavior.TOKEN_PROGRAM_ID \
                if index == 8 else \
                behavior.TOKEN_2022_PROGRAM_ID
            self.assertEqual(ix_2022[0], chain.b58decode(named))
            self.assertEqual(ix_2022[1:], ix[1:])
            self.assertEqual(signers_2022, signers)
            self.assertEqual(model_2022, model)
            if index in (9, 20):
                self.assertTrue(ok)
                self.assertFalse(ok_2022)
                self.assertIsNone(expected_2022)
            else:
                self.assertEqual(ok_2022, ok)
                self.assertEqual(expected_2022, expected)

    def _multisig_query_leg(self, program_id):
        is_2022 = program_id == \
            behavior.TOKEN_2022_PROGRAM_ID
        addresses = self._multisig_query_addresses()
        cases = test_validator.multisig_query_cases(
            addresses, program_id)
        kinds = [None, None, None, "Custom",
                 "IncorrectProgramId", "Custom", "Custom",
                 "NotEnoughAccountKeys",
                 "IncorrectProgramId",
                 "InvalidAccountData" if is_2022 else None,
                 None, None, None, None, None,
                 None, None, None, "Custom",
                 "InvalidInstructionData" if is_2022
                 else "Custom",
                 "InvalidInstructionData" if is_2022
                 else None,
                 None, None, None, "InvalidArgument",
                 None, None, None, None, "InvalidArgument",
                 "InvalidArgument", "InvalidArgument", None,
                 "InvalidArgument", "InvalidArgument", None,
                 "InvalidArgument", "Custom", "Custom"]
        members = ["member-a", "member-b", "member-c"]
        decimals = test_validator.MULTISIG_QUERY_DECIMALS
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id": program_id,
            "multisig_len": test_validator.MULTISIG_LEN,
            "members": members,
            "multisig_account": "multisig",
            "decimals": dict(decimals),
            "minted_amount": test_validator
            .MULTISIG_QUERY_MINTED_AMOUNT,
            "account_size": test_validator
            .MULTISIG_QUERY_ACCOUNT_SIZE,
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind,
                 "signers": list(signers),
                 "unchanged": True,
                 "state_match": True,
                 "lamports_match": True,
                 "return_data_base64":
                     base64.b64encode(expected).decode()
                     if expected is not None else None,
                 "return_program_id":
                     program_id if ok else None,
                 "return_match": True}
                for (label, _ix, ok, _r, signers, _m,
                     expected), kind
                in zip(cases, kinds, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(7)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mints_decoded": {
                shape: {
                    "initialized": True,
                    "decimals": shape_decimals,
                    "supply": 1234567 if shape == "dec6"
                              else 0,
                    "mint_authority": "multisig",
                    "freeze_authority": "multisig"}
                for shape, shape_decimals
                in decimals.items()},
            "acct_decoded": {"amount": 1234567, "state": 1,
                             "owner": "multisig"}}

    def test_multisig_query_leg_gate(self):
        spl = self._multisig_query_leg(
            behavior.TOKEN_PROGRAM_ID)
        self.assertTrue(
            test_validator._multisig_query_leg_ok(spl))
        leg_2022 = self._multisig_query_leg(
            behavior.TOKEN_2022_PROGRAM_ID)
        self.assertTrue(
            test_validator._multisig_query_leg_ok(
                leg_2022, behavior.TOKEN_2022_PROGRAM_ID))
        # Each program's leg passes only under its own
        # id: the trailing-byte outcomes and the
        # truncated amount's error kind are not
        # interchangeable between them.
        self.assertFalse(
            test_validator._multisig_query_leg_ok(
                spl, behavior.TOKEN_2022_PROGRAM_ID))
        self.assertFalse(
            test_validator._multisig_query_leg_ok(leg_2022))
        self.assertFalse(
            test_validator._multisig_query_leg_ok(
                {**leg_2022, "cases": [
                    {**case, "error_kind": "Custom"}
                    if i == 19 else case
                    for i, case in
                    enumerate(leg_2022["cases"])]},
                behavior.TOKEN_2022_PROGRAM_ID))

    def test_multisig_query_leg_gate_mutations(self):
        spl = self._multisig_query_leg(
            behavior.TOKEN_PROGRAM_ID)
        # An uninitialized/system-owned/cross-program
        # size answer, an excess-precision or overflow
        # parse, a whole unit at decimals 255, or an
        # invalid-UTF-8 parse each fail the gate.
        for index in (3, 4, 8, 24, 33, 36, 37):
            self.assertFalse(
                test_validator._multisig_query_leg_ok(
                    {**spl, "cases": [
                        {**spl["cases"][index],
                         "actual_ok": True,
                         "error_kind": None}
                        if i == index else case
                        for i, case in
                        enumerate(spl["cases"])]}))
        # A success that changed state (queries write
        # nothing), a wrong return string, a size
        # answer other than 165, or the account amount
        # off by one each fail the gate.
        self.assertFalse(
            test_validator._multisig_query_leg_ok(
                {**spl, "cases": [
                    {**case, "unchanged": False}
                    if i == 13 else case
                    for i, case in enumerate(spl["cases"])]}))
        self.assertFalse(
            test_validator._multisig_query_leg_ok(
                {**spl, "cases": [
                    {**case, "return_data_base64":
                     base64.b64encode(b"1.234568").decode()}
                    if i == 13 else case
                    for i, case in enumerate(spl["cases"])]}))
        self.assertFalse(
            test_validator._multisig_query_leg_ok(
                {**spl, "cases": [
                    {**case, "return_data_base64":
                     base64.b64encode(
                         struct.pack("<Q", 170)).decode()}
                    if i == 0 else case
                    for i, case in enumerate(spl["cases"])]}))
        self.assertFalse(
            test_validator._multisig_query_leg_ok(
                {**spl, "acct_decoded": {
                    **spl["acct_decoded"],
                    "amount": 1234566}}))

    def _multisig_data_shapes_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "multisig", "mint", "src", "dst",
                 "close_acct", "rent_destination",
                 "delegate", "new_authority")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=181)}

    def test_multisig_data_shapes_case_shapes(self):
        addresses = self._multisig_data_shapes_addresses()
        cases = test_validator.multisig_data_shapes_cases(
            addresses)
        self.assertEqual(len(cases), 38)
        # The first seventeen are refused by both
        # programs; the trailing-byte forms then succeed
        # under SPL, follow-ups included, except the
        # delegate spend after the trailing revoke, the
        # mint by the former multisig, the mint after
        # the trailing clear, and the second close.
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [False] * 17 + [True] * 9 + [False]
            + [True] * 5 + [False, True, True, False,
                            True, False])
        token_key = chain.b58decode(
            behavior.TOKEN_PROGRAM_ID)
        # Empty and unknown-tag data keep the succeeding
        # transfer-checked account list untouched: only
        # the data bytes differ.
        self.assertEqual(cases[0][1][0], token_key)
        self.assertEqual(cases[0][1][2], b"")
        self.assertEqual(cases[0][1][1], cases[17][1][1])
        self.assertEqual(cases[1][1][2][0], 99)
        self.assertEqual(cases[2][1][2][0], 255)
        self.assertEqual(cases[1][1][2][1:],
                         cases[17][1][2][1:-1])
        # Truncated forms keep a prefix of the exact
        # data; the missing-decimals form drops exactly
        # the last byte.
        self.assertEqual(cases[3][1][2], bytes([12]))
        self.assertEqual(
            cases[5][1][2],
            bytes([12]) + struct.pack("<Q", 1000))
        self.assertEqual(
            cases[17][1][2],
            bytes([12]) + struct.pack("<Q", 1000)
            + bytes([behavior.DECIMALS, 0]))
        self.assertEqual(
            cases[18][1][2],
            bytes([12]) + struct.pack("<Q", 2000)
            + bytes([behavior.DECIMALS]) + bytes(32))
        # Invalid authority type and COption tag are
        # single-byte faults in otherwise exact data.
        self.assertEqual(cases[12][1][2], bytes([6, 99, 0]))
        self.assertEqual(
            cases[13][1][2],
            bytes([6, 0, 2]) + addresses["new_authority"])
        # The model ends with the mint authority cleared
        # by the trailing clear and the close account
        # closed by the trailing close.
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1001229)
        self.assertEqual(final["src_amount"], 965766)
        self.assertEqual(final["dst_amount"], 35463)
        self.assertIsNone(final["mint_authority"])
        self.assertTrue(final["mint_authority_stale"])
        self.assertTrue(final["close_closed"])
        self.assertFalse(final["delegate"])
        self.assertTrue(final["delegate_stale"])

    def test_multisig_data_shapes_2022_divergence(self):
        addresses = self._multisig_data_shapes_addresses()
        spl = test_validator.multisig_data_shapes_cases(
            addresses)
        cases_2022 = \
            test_validator.multisig_data_shapes_cases(
                addresses, behavior.TOKEN_2022_PROGRAM_ID)
        self.assertEqual(
            [label for label, *_x in cases_2022],
            [label for label, *_x in spl])
        # Same account lists and data shapes; trailing
        # bytes after the amount-carrying instructions
        # are refused, after the tag-only and authority
        # instructions (revoke, freeze, thaw follow-up,
        # set and clear mint authority, close) they
        # execute as under SPL.
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases_2022],
            [False] * 25 + [True, False, True, True,
                            False, False, True, False, True,
                            True, False, True, False])
        for (_l, ix_spl, *_x), (_l2, ix_2022, *_y) in zip(
                spl, cases_2022, strict=True):
            self.assertEqual(ix_spl[1], ix_2022[1])
            self.assertEqual(ix_spl[2], ix_2022[2])
        final = cases_2022[-1][5]
        self.assertEqual(final["supply"], 1000229)
        self.assertEqual(final["src_amount"], 1000222)
        self.assertEqual(final["dst_amount"], 7)
        self.assertIsNone(final["mint_authority"])
        self.assertFalse(final["mint_authority_stale"])
        self.assertTrue(final["close_closed"])
        self.assertFalse(final["delegate_stale"])

    def _multisig_data_shapes_leg(self, program_id):
        addresses = self._multisig_data_shapes_addresses()
        is_2022 = program_id == \
            behavior.TOKEN_2022_PROGRAM_ID
        cases = test_validator.multisig_data_shapes_cases(
            addresses, program_id)
        iid = "InvalidInstructionData"
        trail_kind = iid if is_2022 else None
        malformed = iid if is_2022 else "Custom"
        kinds = (["Custom", "Custom",
                  "NotEnoughAccountKeys"]
                 + [malformed] * 9
                 + ["Custom", malformed]
                 + ["Custom"] * 3
                 + [trail_kind] * 7
                 + ["Custom" if is_2022 else None, None,
                    "Custom", None, None, trail_kind,
                    trail_kind, None, "Custom", None, None,
                    "Custom", None,
                    "IncorrectProgramId" if is_2022
                    else "InvalidAccountData"])
        members = ["member-a", "member-b", "member-c"]
        final = cases[-1][5]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id": program_id,
            "multisig_len": test_validator.MULTISIG_LEN,
            "members": members,
            "multisig_account": "multisig",
            "src_owner": "multisig",
            "dst_owner": "holder",
            "src_amount_before": 1000000,
            "dst_amount_before": 7,
            "supply_after": final["supply"],
            "src_amount_after": final["src_amount"],
            "dst_amount_after": final["dst_amount"],
            "mint_authority_after": None,
            "close_closed": True,
            "rent_destination_lamports_delta": 2039280,
            "close_lamports_before_close": 2039280,
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True}
                for (label, _ix, ok, _r, signers, _m), kind
                in zip(cases, kinds, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(6)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mint_decoded": {
                "supply": final["supply"],
                "mint_authority": None,
                "freeze_authority": "multisig"},
            "src_decoded": {
                "amount": final["src_amount"], "state": 1,
                "owner": "multisig", "delegate": None,
                "delegated_amount": 0},
            "dst_decoded": {
                "amount": final["dst_amount"],
                "owner": "holder"}}

    def test_multisig_data_shapes_leg_gate(self):
        spl = self._multisig_data_shapes_leg(
            behavior.TOKEN_PROGRAM_ID)
        self.assertTrue(
            test_validator._multisig_data_shapes_leg_ok(spl))
        leg_2022 = self._multisig_data_shapes_leg(
            behavior.TOKEN_2022_PROGRAM_ID)
        self.assertTrue(
            test_validator._multisig_data_shapes_leg_ok(
                leg_2022, behavior.TOKEN_2022_PROGRAM_ID))
        # Each program's leg passes only under its own
        # id: the trailing-byte outcomes are opposite.
        self.assertFalse(
            test_validator._multisig_data_shapes_leg_ok(
                spl, behavior.TOKEN_2022_PROGRAM_ID))
        self.assertFalse(
            test_validator._multisig_data_shapes_leg_ok(
                leg_2022))

    def test_multisig_data_shapes_leg_gate_mutations(self):
        spl = self._multisig_data_shapes_leg(
            behavior.TOKEN_PROGRAM_ID)
        # An unknown tag executing, a truncated amount
        # executing, a trailing approve refused, the
        # delegate spending after the trailing revoke,
        # or the second close succeeding each fail.
        for index in (1, 4, 22, 26, 37):
            flipped = not spl["cases"][index]["actual_ok"]
            self.assertFalse(
                test_validator._multisig_data_shapes_leg_ok(
                    {**spl, "cases": [
                        {**case, "actual_ok": flipped,
                         "error_kind": None if flipped
                         else "Custom"}
                        if i == index else case
                        for i, case in
                        enumerate(spl["cases"])]}))
        # A refusal that moved state, a wrong final
        # supply, or the rent not landing each fail.
        self.assertFalse(
            test_validator._multisig_data_shapes_leg_ok(
                {**spl, "cases": [
                    {**case, "unchanged": False}
                    if i == 0 else case
                    for i, case in enumerate(spl["cases"])]}))
        self.assertFalse(
            test_validator._multisig_data_shapes_leg_ok(
                {**spl, "supply_after": 1001230}))
        self.assertFalse(
            test_validator._multisig_data_shapes_leg_ok(
                {**spl,
                 "rent_destination_lamports_delta": 0}))

    def _multisig_extension_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "payer", "ata_owner",
                 "multisig", "mint", "src", "dst", "fee_dst",
                 "ata")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=201)}

    def test_multisig_extension_case_shapes(self):
        addresses = self._multisig_extension_addresses()
        cases = test_validator.multisig_extension_cases(
            addresses)
        self.assertEqual(len(cases), 19)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [False, False, False, True, True,
             False, False, False, False, True,
             False, False, False, True, False,
             True, True, True, False])
        # Discriminants: [26, 0] fee config, [35] permanent
        # delegate, [3] plain transfer, [12] transfer
        # checked, [26, 3, 1] withdraw from one account,
        # [15] burn checked, [0] ATA create.
        self.assertEqual(cases[0][1][2][:2], bytes([26, 0]))
        self.assertEqual(cases[1][1][2][0], 35)
        self.assertEqual(cases[2][1][2][0], 3)
        self.assertEqual(cases[3][1][2][0], 12)
        self.assertEqual(cases[9][1][2], bytes([26, 3, 1]))
        self.assertEqual(cases[15][1][2][0], 15)
        self.assertEqual(cases[16][1][2], b"\x00")
        # Withdraw account order: mint, fee destination,
        # authority, the multisig signer accounts, then
        # the source accounts.
        self.assertEqual(
            [account for account, _s, _w in cases[9][1][1]],
            [addresses["mint"], addresses["fee_dst"],
             addresses["multisig"], addresses["member_a"],
             addresses["member_b"], addresses["dst"]])
        # The fee is basis points rounded up, capped at
        # the maximum: the first transfer hits the cap.
        self.assertEqual(
            [test_validator.extension_fee(amount)
             for amount in (200000, 100000, 50000, 40000)],
            [4000, 2500, 1250, 1000])
        # Refusals leave the model untouched; the sequence
        # ends with the delegate burn's supply and the
        # ATA holding its transfer minus its fee.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        final = cases[-1][5]
        self.assertEqual(final["supply"], 990007)
        self.assertEqual(final["src_amount"], 610000)
        self.assertEqual(final["dst_amount"], 332257)
        self.assertEqual(final["dst_withheld"], 1250)
        self.assertEqual(final["fee_dst_amount"], 6500)
        self.assertEqual(final["ata_amount"], 39000)
        self.assertEqual(final["ata_withheld"], 1000)

    def test_multisig_extension_model_layout(self):
        addresses = self._multisig_extension_addresses()
        mint = test_validator.extension_mint_bytes(
            addresses["payer"], addresses["multisig"],
            1000007, 0)
        self.assertEqual(len(mint),
                         test_validator.EXT_MINT_LEN)
        self.assertEqual(mint[82:165], bytes(83))
        self.assertEqual(mint[165], 1)
        # TransferFeeConfig TLV: type 1, 108 bytes, both
        # authorities the multisig, nothing withheld, the
        # older and newer fees identical.
        self.assertEqual(
            struct.unpack_from("<HH", mint, 166), (1, 108))
        self.assertEqual(mint[170:202], addresses["multisig"])
        self.assertEqual(mint[202:234], addresses["multisig"])
        self.assertEqual(
            struct.unpack_from("<Q", mint, 234), (0,))
        self.assertEqual(mint[242:260], mint[260:278])
        self.assertEqual(
            struct.unpack_from("<QQH", mint, 242),
            (0, test_validator.EXT_FEE_MAXIMUM,
             test_validator.EXT_FEE_BASIS_POINTS))
        # PermanentDelegate TLV: type 12, the multisig.
        self.assertEqual(
            struct.unpack_from("<HH", mint, 278), (12, 32))
        self.assertEqual(mint[282:], addresses["multisig"])
        account = test_validator.extension_account_bytes(
            addresses["mint"], addresses["holder"], 5, 9)
        self.assertEqual(len(account),
                         test_validator.EXT_ACCOUNT_LEN)
        self.assertEqual(account[165], 2)
        self.assertEqual(
            struct.unpack_from("<HH", account, 166), (2, 8))
        self.assertEqual(
            struct.unpack_from("<Q", account, 170), (9,))
        ata = test_validator.extension_ata_bytes(
            addresses["mint"], addresses["ata_owner"], 5, 9)
        self.assertEqual(len(ata), test_validator.EXT_ATA_LEN)
        self.assertEqual(ata[165], 2)
        # ImmutableOwner first, then TransferFeeAmount:
        # the order the ATA program initializes them.
        self.assertEqual(
            struct.unpack_from("<HH", ata, 166), (7, 0))
        self.assertEqual(
            struct.unpack_from("<HH", ata, 170), (2, 8))
        self.assertEqual(
            struct.unpack_from("<Q", ata, 174), (9,))

    def _multisig_extension_leg(self):
        cases = test_validator.multisig_extension_cases(
            self._multisig_extension_addresses())
        missing = "MissingRequiredSignature"
        kinds = ["Custom", "Custom", "Custom", None, None,
                 missing, missing, missing, "Custom", None,
                 missing, missing, missing, None, missing,
                 None, None, None, "IllegalOwner"]
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint",
            "mint_len": test_validator.EXT_MINT_LEN,
            "account_len": test_validator.EXT_ACCOUNT_LEN,
            "ata_len": test_validator.EXT_ATA_LEN,
            "fee_basis_points":
                test_validator.EXT_FEE_BASIS_POINTS,
            "fee_maximum": test_validator.EXT_FEE_MAXIMUM,
            "src_owner": "holder", "dst_owner": "dst-owner",
            "ata_owner": "ata-owner",
            "src_amount_before": 1000000,
            "dst_amount_before": 7,
            "supply_after": 990007,
            "src_amount_after": 610000,
            "dst_amount_after": 332257,
            "dst_withheld_after": 1250,
            "fee_dst_amount_after": 6500,
            "ata_amount_after": 39000,
            "ata_withheld_after": 1000,
            "ata_tail_hex": "02070000",
            "expected_ata_tail_hex": "02070000",
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True}
                for (label, _ix, ok, _r, signers, _m), kind
                in zip(cases, kinds, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(6)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mint_decoded": {
                "supply": 990007, "decimals": 6,
                "freeze_authority": None},
            "src_decoded": {"amount": 610000,
                            "owner": "holder"},
            "dst_decoded": {"amount": 332257,
                            "owner": "dst-owner"},
            "fee_dst_decoded": {"amount": 6500,
                                "owner": "multisig"},
            "ata_decoded": {"amount": 39000,
                            "owner": "ata-owner",
                            "mint": "mint"}}

    def test_multisig_extension_leg_gate(self):
        leg = self._multisig_extension_leg()
        self.assertTrue(
            test_validator._multisig_extension_leg_ok(leg))
        # The leg is Token-2022 only and the fee figures
        # are pinned: claiming SPL Token or a different
        # maximum fee fails.
        self.assertFalse(
            test_validator._multisig_extension_leg_ok(
                {**leg, "token_program_id":
                 behavior.TOKEN_PROGRAM_ID}))
        self.assertFalse(
            test_validator._multisig_extension_leg_ok(
                {**leg, "fee_maximum": 4001}))

    def test_multisig_extension_leg_gate_mutations(self):
        leg = self._multisig_extension_leg()
        # A below-threshold withdraw or delegate burn
        # succeeding, or the second ATA create succeeding,
        # each fail.
        for index in (5, 14, 18):
            self.assertFalse(
                test_validator._multisig_extension_leg_ok(
                    {**leg, "cases": [
                        {**case, "actual_ok": True,
                         "error_kind": None}
                        if i == index else case
                        for i, case in
                        enumerate(leg["cases"])]}))
        # A refusal that moved state, a withheld fee
        # vanishing, or an ATA tail drift each fail.
        self.assertFalse(
            test_validator._multisig_extension_leg_ok(
                {**leg, "cases": [
                    {**case, "unchanged": False}
                    if i == 0 else case
                    for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(
            test_validator._multisig_extension_leg_ok(
                {**leg, "dst_withheld_after": 0}))
        self.assertFalse(
            test_validator._multisig_extension_leg_ok(
                {**leg, "ata_tail_hex": "02020008"}))

    def _multisig_default_state_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "payer", "ata_owner",
                 "late_ata_owner", "multisig", "mint", "src",
                 "dst", "ata", "late_ata",
                 "new_config_authority",
                 "new_withdraw_authority",
                 "new_permanent_delegate")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=221)}

    def test_multisig_default_state_case_shapes(self):
        addresses = self._multisig_default_state_addresses()
        cases = test_validator.multisig_default_state_cases(
            addresses)
        self.assertEqual(len(cases), 37)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [False, False, False, False, False,
             False, True, True, False, True,
             True, True, False, True, True,
             False, False, False, False, True,
             False, False, True, False, False,
             False, False, True, False, True,
             False, False, False, False, True,
             True, True])
        # Discriminants: [28, 0, 2] initialize default
        # state frozen, [11] thaw, [6, 4/5/8] SetAuthority
        # for the fee config, withdraw, and permanent
        # delegate authorities, [28, 1, 1] update default
        # state to initialized.
        self.assertEqual(cases[0][1][2], bytes([28, 0, 2]))
        self.assertEqual(cases[6][1][2], bytes([11]))
        self.assertEqual(cases[19][1][2][:2], bytes([6, 4]))
        self.assertEqual(cases[22][1][2][:2], bytes([6, 5]))
        self.assertEqual(cases[27][1][2][:2], bytes([6, 8]))
        self.assertEqual(cases[34][1][2], bytes([28, 1, 1]))
        # The rotated authorities ride in the SetAuthority
        # data as COptions naming the three distinct
        # targets, never the multisig.
        for index, role in (
                (19, "new_config_authority"),
                (22, "new_withdraw_authority"),
                (27, "new_permanent_delegate")):
            self.assertEqual(cases[index][1][2][2], 1)
            self.assertEqual(cases[index][1][2][3:],
                             addresses[role])
        # Update account order: mint writable, the freeze
        # authority, then the multisig signer accounts.
        self.assertEqual(
            [account for account, _s, _w in cases[34][1][1]],
            [addresses["mint"], addresses["multisig"],
             addresses["member_b"], addresses["member_c"]])
        # Thaw account order: account, mint, freeze
        # authority, signer accounts.
        self.assertEqual(
            [account for account, _s, _w in cases[6][1][1]],
            [addresses["src"], addresses["mint"],
             addresses["multisig"], addresses["member_a"],
             addresses["member_b"]])
        # Refusals leave the model untouched; the
        # sequence ends with all three authorities
        # rotated, the default initialized, and the late
        # ATA holding its transfer minus its fee.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1000000)
        self.assertEqual(final["src_amount"], 700000)
        self.assertEqual(final["dst_amount"], 244750)
        self.assertEqual(final["dst_withheld"], 5250)
        self.assertEqual(final["ata_amount"], 39000)
        self.assertEqual(final["late_ata_amount"], 9750)
        self.assertEqual(final["config_authority"],
                         "new_config_authority")
        self.assertEqual(final["withdraw_authority"],
                         "new_withdraw_authority")
        self.assertEqual(final["permanent_delegate"],
                         "new_permanent_delegate")
        self.assertEqual(final["default_state"], 1)
        # Every account starts frozen in the model and
        # the late ATA, created after the update, is the
        # only one modeled initialized from birth.
        self.assertEqual(cases[0][5]["src_state"], 2)
        self.assertEqual(cases[0][5]["dst_state"], 2)
        self.assertEqual(cases[0][5]["ata_state"], 2)
        self.assertEqual(final["late_ata_state"], 1)

    def test_multisig_default_state_model_layout(self):
        addresses = self._multisig_default_state_addresses()
        mint = test_validator.default_state_mint_bytes(
            addresses["payer"], addresses["multisig"],
            addresses["new_config_authority"],
            addresses["new_withdraw_authority"],
            addresses["new_permanent_delegate"], 2, 1000000,
            0)
        self.assertEqual(
            len(mint), test_validator.DEFAULT_STATE_MINT_LEN)
        self.assertEqual(mint[82:165], bytes(83))
        self.assertEqual(mint[165], 1)
        # TransferFeeConfig TLV with the two authority
        # slots modeled separately, so rotating one does
        # not move the other.
        self.assertEqual(
            struct.unpack_from("<HH", mint, 166), (1, 108))
        self.assertEqual(mint[170:202],
                         addresses["new_config_authority"])
        self.assertEqual(mint[202:234],
                         addresses["new_withdraw_authority"])
        # PermanentDelegate TLV, then DefaultAccountState
        # TLV type 6 with the one-byte frozen state.
        self.assertEqual(
            struct.unpack_from("<HH", mint, 278), (12, 32))
        self.assertEqual(mint[282:314],
                         addresses["new_permanent_delegate"])
        self.assertEqual(
            struct.unpack_from("<HH", mint, 314), (6, 1))
        self.assertEqual(mint[318], 2)
        # Frozen is the base account state byte (offset
        # 108), on plain accounts and ATAs alike; the
        # tails are the extension leg's.
        account = test_validator.extension_account_bytes(
            addresses["mint"], addresses["holder"], 0, 0,
            state=2)
        self.assertEqual(account[108], 2)
        ata = test_validator.extension_ata_bytes(
            addresses["mint"], addresses["ata_owner"], 0, 0,
            state=2)
        self.assertEqual(ata[108], 2)
        self.assertEqual(
            struct.unpack_from("<HH", ata, 166), (7, 0))

    def _multisig_default_state_leg(self):
        cases = test_validator.multisig_default_state_cases(
            self._multisig_default_state_addresses())
        missing = "MissingRequiredSignature"
        kinds = ["Custom", "Custom", missing, missing,
                 missing, "Custom", None, None, "Custom",
                 None, None, None, "Custom", None, None,
                 missing, missing, missing, "Custom", None,
                 "Custom", missing, None, missing, missing,
                 missing, "Custom", None, "Custom", None,
                 missing, missing, missing, "Custom", None,
                 None, None]
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint",
            "mint_len":
                test_validator.DEFAULT_STATE_MINT_LEN,
            "account_len": test_validator.EXT_ACCOUNT_LEN,
            "ata_len": test_validator.EXT_ATA_LEN,
            "fee_basis_points":
                test_validator.EXT_FEE_BASIS_POINTS,
            "fee_maximum": test_validator.EXT_FEE_MAXIMUM,
            "src_owner": "holder", "dst_owner": "dst-owner",
            "ata_owner": "ata-owner",
            "late_ata_owner": "late-ata-owner",
            "freeze_authority": "multisig",
            "config_authority_after": "new-config",
            "withdraw_authority_after": "new-withdraw",
            "permanent_delegate_after": "new-delegate",
            "default_state_before": 2,
            "default_state_after": 1,
            "supply_after": 1000000,
            "src_amount_after": 700000,
            "src_state_after": 1,
            "dst_amount_after": 244750,
            "dst_withheld_after": 5250,
            "dst_state_after": 1,
            "ata_amount_after": 39000,
            "ata_withheld_after": 1000,
            "ata_state_after": 1,
            "late_ata_amount_after": 9750,
            "late_ata_withheld_after": 250,
            "late_ata_state_after": 1,
            "mint_tail_hex": "06010002",
            "expected_mint_tail_hex": "06010002",
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True}
                for (label, _ix, ok, _r, signers, _m), kind
                in zip(cases, kinds, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(6)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mint_decoded": {
                "supply": 1000000, "decimals": 6,
                "freeze_authority": "multisig"},
            "src_decoded": {"amount": 700000,
                            "owner": "holder", "state": 1},
            "dst_decoded": {"amount": 244750,
                            "owner": "dst-owner",
                            "state": 1},
            "ata_decoded": {"amount": 39000,
                            "owner": "ata-owner",
                            "mint": "mint", "state": 1},
            "late_ata_decoded": {"amount": 9750,
                                 "owner": "late-ata-owner",
                                 "mint": "mint", "state": 1}}

    def test_multisig_default_state_leg_gate(self):
        leg = self._multisig_default_state_leg()
        self.assertTrue(
            test_validator._multisig_default_state_leg_ok(leg))
        # The leg is Token-2022 only and the default must
        # actually move: claiming SPL Token or a default
        # still frozen at the end fails.
        self.assertFalse(
            test_validator._multisig_default_state_leg_ok(
                {**leg, "token_program_id":
                 behavior.TOKEN_PROGRAM_ID}))
        self.assertFalse(
            test_validator._multisig_default_state_leg_ok(
                {**leg, "default_state_after": 2}))

    def test_multisig_default_state_leg_gate_mutations(self):
        leg = self._multisig_default_state_leg()
        # A below-threshold thaw, fee-config rotation, or
        # default update succeeding, or the former
        # multisig still moving funds as delegate, each
        # fail.
        for index in (2, 15, 28, 30):
            self.assertFalse(
                test_validator._multisig_default_state_leg_ok(
                    {**leg, "cases": [
                        {**case, "actual_ok": True,
                         "error_kind": None}
                        if i == index else case
                        for i, case in
                        enumerate(leg["cases"])]}))
        # A refusal that moved state, a rotation landing
        # back on the multisig or on a member, two
        # rotations landing on one key, or a mint tail
        # drift each fail.
        self.assertFalse(
            test_validator._multisig_default_state_leg_ok(
                {**leg, "cases": [
                    {**case, "unchanged": False}
                    if i == 0 else case
                    for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(
            test_validator._multisig_default_state_leg_ok(
                {**leg, "config_authority_after":
                 "multisig"}))
        self.assertFalse(
            test_validator._multisig_default_state_leg_ok(
                {**leg, "permanent_delegate_after":
                 "member-a"}))
        self.assertFalse(
            test_validator._multisig_default_state_leg_ok(
                {**leg, "withdraw_authority_after":
                 "new-config"}))
        self.assertFalse(
            test_validator._multisig_default_state_leg_ok(
                {**leg, "mint_tail_hex": "06010001"}))

    def _multisig_nontransferable_interest_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "dst_owner", "payer",
                 "ata_owner", "new_rate_authority",
                 "multisig", "mint", "src", "dst", "ata")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=241)}

    def test_multisig_nontransferable_interest_case_shapes(
            self):
        addresses = \
            self._multisig_nontransferable_interest_addresses()
        cases = test_validator \
            .multisig_nontransferable_interest_cases(addresses)
        self.assertEqual(len(cases), 30)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [False, False, False, False, True,
             False, True, False, True, True,
             True, True, True, False, False,
             False, False, False, False, True,
             False, False, False, False, True,
             False, True, True, False, False])
        # Discriminants: [32] initialize non-transferable,
        # [33, 0] initialize interest-bearing with the
        # rate authority as a plain 32-byte
        # OptionalNonZeroPubkey (no COption tag) and the
        # rate i16, [33, 1] update rate, [6, 7]
        # SetAuthority for the interest-rate authority.
        self.assertEqual(cases[0][1][2], bytes([32]))
        self.assertEqual(
            cases[1][1][2],
            bytes([33, 0]) + addresses["multisig"]
            + struct.pack("<h", 500))
        self.assertEqual(
            cases[19][1][2],
            bytes([33, 1]) + struct.pack("<h", 1000))
        self.assertEqual(cases[24][1][2][:2], bytes([6, 7]))
        self.assertEqual(cases[24][1][2][2], 1)
        self.assertEqual(cases[24][1][2][3:],
                         addresses["new_rate_authority"])
        # Clearing the rate authority is the COption
        # none form of the same SetAuthority.
        self.assertEqual(cases[27][1][2], bytes([6, 7, 0]))
        # Update-rate account order: mint writable, the
        # rate authority, then the multisig signer
        # accounts.
        self.assertEqual(
            [account for account, _s, _w in cases[19][1][1]],
            [addresses["mint"], addresses["multisig"],
             addresses["member_a"], addresses["member_b"]])
        self.assertTrue(cases[19][1][1][0][2])
        # Refusals leave the model untouched; the
        # sequence ends with the authority cleared, the
        # final rate, and mint/burn-only balance moves.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1130000)
        self.assertEqual(final["src_amount"], 990000)
        self.assertEqual(final["dst_amount"], 100000)
        self.assertEqual(final["ata_amount"], 40000)
        self.assertIsNone(final["rate_authority"])
        self.assertEqual(final["current_rate"], 250)
        self.assertEqual(final["rate_stage"], 2)
        self.assertIsNone(final["src_delegate"])

    def test_multisig_nontransferable_interest_model_layout(
            self):
        addresses = \
            self._multisig_nontransferable_interest_addresses()
        mint = test_validator \
            .nontransferable_interest_mint_bytes(
                addresses["payer"], addresses["multisig"],
                1130000, 1000, 500, 1043, 250)
        self.assertEqual(
            len(mint), test_validator.NTI_MINT_LEN)
        self.assertEqual(mint[82:165], bytes(83))
        self.assertEqual(mint[165], 1)
        # NonTransferable TLV type 9 empty, then
        # InterestBearingConfig type 10, 52 bytes:
        # authority, timestamps, and rates in order.
        self.assertEqual(
            struct.unpack_from("<HH", mint, 166), (9, 0))
        self.assertEqual(
            struct.unpack_from("<HH", mint, 170), (10, 52))
        self.assertEqual(mint[174:206],
                         addresses["multisig"])
        self.assertEqual(
            struct.unpack_from("<qhqh", mint, 206),
            (1000, 500, 1043, 250))
        decoded = test_validator.interest_config_decode(mint)
        self.assertEqual(decoded["rate_authority"],
                         addresses["multisig"])
        self.assertEqual(decoded["current_rate"], 250)
        # A cleared authority is the zero slot and
        # decodes as None; a foreign tail decodes as
        # None overall.
        cleared = test_validator \
            .nontransferable_interest_mint_bytes(
                addresses["payer"], None, 0, 1000, 500,
                1043, 250)
        self.assertEqual(cleared[174:206], bytes(32))
        self.assertIsNone(test_validator
                          .interest_config_decode(
                              cleared)["rate_authority"])
        self.assertIsNone(test_validator
                          .interest_config_decode(
                              bytes(226)))
        # Plain accounts carry NonTransferableAccount
        # (13) then ImmutableOwner (7); the ATA tail is
        # the reverse order.
        account = test_validator \
            .nontransferable_account_bytes(
                addresses["mint"], addresses["holder"], 5)
        self.assertEqual(
            len(account), test_validator.NTI_ACCOUNT_LEN)
        self.assertEqual(account[165], 2)
        self.assertEqual(
            struct.unpack_from("<HH", account, 166),
            (13, 0))
        self.assertEqual(
            struct.unpack_from("<HH", account, 170), (7, 0))
        ata = test_validator.nontransferable_account_bytes(
            addresses["mint"], addresses["ata_owner"], 5,
            ata=True)
        self.assertEqual(
            struct.unpack_from("<HH", ata, 166), (7, 0))
        self.assertEqual(
            struct.unpack_from("<HH", ata, 170), (13, 0))

    def test_time_weighted_average_rate(self):
        average = test_validator.time_weighted_average_rate
        # First update: pre and current are both the
        # initial rate, so the average stays exact.
        self.assertEqual(average(1000, 500, 1000, 500, 1034),
                         500)
        # Second update folds 500 over 34s and 1000
        # over 9s: 26000/43 floors to 604.
        self.assertEqual(average(1000, 500, 1034, 1000, 1043),
                         604)
        # Zero-length span keeps the current rate.
        self.assertEqual(average(1000, 500, 1000, 1000, 1000),
                         1000)

    def _multisig_nontransferable_interest_leg(self):
        cases = test_validator \
            .multisig_nontransferable_interest_cases(
                self
                ._multisig_nontransferable_interest_addresses())
        missing = "MissingRequiredSignature"
        kinds = ["Custom", "Custom", "Custom", "Custom",
                 None, "Custom", None, "Custom", None,
                 None, None, None, None, "Custom",
                 "IllegalOwner", missing, missing, missing,
                 "Custom", None, missing, missing, missing,
                 "Custom", None, "Custom", None, None,
                 "Custom", "Custom"]
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint",
            "mint_len": test_validator.NTI_MINT_LEN,
            "account_len": test_validator.NTI_ACCOUNT_LEN,
            "ata_len": test_validator.NTI_ATA_LEN,
            "ata_owner": "ata-owner",
            "src_owner": "holder", "dst_owner": "dst-owner",
            "initial_rate": 500, "updated_rate": 1000,
            "final_rate": 250,
            "rate_authority_after": None,
            "new_rate_authority": "new-rate-authority",
            "initialization_timestamp": 1000,
            "last_update_timestamp_after_first_update": 1034,
            "pre_update_average_rate_after_first_update": 500,
            "last_update_timestamp_after": 1043,
            "pre_update_average_rate_after": 604,
            "src_amount_before": 1000000,
            "dst_amount_before": 7,
            "supply_after": 1130000,
            "src_amount_after": 990000,
            "dst_amount_after": 100000,
            "ata_amount_after": 40000,
            "mint_tail_hex": "090000000a0034",
            "expected_mint_tail_hex": "090000000a0034",
            "src_tail_hex": "020d00000007000000",
            "expected_src_tail_hex": "020d00000007000000",
            "ata_tail_hex": "02070000000d000000",
            "expected_ata_tail_hex": "02070000000d000000",
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "interest_match": True}
                for (label, _ix, ok, _r, signers, _m), kind
                in zip(cases, kinds, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(5)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mint_decoded": {
                "supply": 1130000, "decimals": 6,
                "freeze_authority": None},
            "interest_decoded": {
                "rate_authority": None,
                "initialization_timestamp": 1000,
                "pre_update_average_rate": 604,
                "last_update_timestamp": 1043,
                "current_rate": 250},
            "src_decoded": {"amount": 990000,
                            "owner": "holder",
                            "delegate": None},
            "dst_decoded": {"amount": 100000,
                            "owner": "dst-owner"},
            "ata_decoded": {"amount": 40000,
                            "owner": "ata-owner",
                            "mint": "mint"}}

    def test_multisig_nontransferable_interest_leg_gate(self):
        leg = self._multisig_nontransferable_interest_leg()
        gate = test_validator \
            ._multisig_nontransferable_interest_leg_ok
        self.assertTrue(gate(leg))
        # Token-2022 only, the authority must end
        # cleared, and timestamps must not run backwards.
        self.assertFalse(gate(
            {**leg, "token_program_id":
             behavior.TOKEN_PROGRAM_ID}))
        self.assertFalse(gate(
            {**leg, "rate_authority_after": "multisig"}))
        self.assertFalse(gate(
            {**leg, "last_update_timestamp_after": 999}))

    def test_multisig_nontransferable_interest_gate_mutations(
            self):
        leg = self._multisig_nontransferable_interest_leg()
        gate = test_validator \
            ._multisig_nontransferable_interest_leg_ok
        # A transfer, a below-threshold update or
        # rotation, the former multisig updating, or an
        # update after the clear succeeding each fail.
        for index in (3, 5, 15, 20, 25, 28):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None}
                    if i == index else case
                    for i, case in
                    enumerate(leg["cases"])]}))
        # A refusal that moved state, a rotation landing
        # back on the multisig or a member, a first
        # average off the initial rate, a final average
        # outside the folded range, or a tail drift
        # each fail.
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 0 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg, "new_rate_authority": "multisig"}))
        self.assertFalse(gate(
            {**leg, "new_rate_authority": "member-a"}))
        self.assertFalse(gate(
            {**leg,
             "pre_update_average_rate_after_first_update":
             501}))
        self.assertFalse(gate(
            {**leg, "pre_update_average_rate_after": 1001}))
        self.assertFalse(gate(
            {**leg, "ata_tail_hex": "020d00000007000000"}))

    def _multisig_metadata_pointer_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder",
                 "new_pointer_authority",
                 "new_metadata_authority", "multisig",
                 "mint", "external", "payer")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=101)}

    def test_multisig_metadata_pointer_case_shapes(self):
        addresses = \
            self._multisig_metadata_pointer_addresses()
        cases = test_validator \
            .multisig_metadata_pointer_cases(addresses)
        self.assertEqual(len(cases), 42)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [False, False, False, True, False, False,
             False, True, True, True, True, True, False,
             True, True, False, False, False, False, True,
             True, True, False, False, False, False, True,
             False, True, True, True, False, False, False,
             False, True, False, True, True, False, False,
             False])
        # Pointer discriminants: [39, 0] initialize and
        # [39, 1] update, both authorities/addresses as
        # plain 32-byte OptionalNonZeroPubkeys (zero for
        # none, no COption tag); [6, 12] SetAuthority
        # rotates the pointer authority, COption none
        # clears it.
        self.assertEqual(
            cases[0][1][2],
            bytes([39, 0]) + addresses["mallory"]
            + addresses["external"])
        self.assertEqual(
            cases[19][1][2],
            bytes([39, 1]) + addresses["external"])
        self.assertEqual(
            cases[20][1][2], bytes([39, 1]) + bytes(32))
        self.assertEqual(cases[26][1][2][:2], bytes([6, 12]))
        self.assertEqual(cases[26][1][2][2], 1)
        self.assertEqual(
            cases[26][1][2][3:],
            addresses["new_pointer_authority"])
        self.assertEqual(cases[30][1][2], bytes([6, 12, 0]))
        # Token-metadata discriminators are the first
        # eight bytes of sha256 of the interface names.
        for index, name in (
                (3, "initialize_account"),
                (7, "updating_field"),
                (13, "remove_key_ix"),
                (35, "update_the_authority")):
            self.assertEqual(
                cases[index][1][2][:8],
                hashlib.sha256(
                    f"spl_token_metadata_interface:{name}"
                    .encode()).digest()[:8])
        # Initialize data is the three borsh strings;
        # account order is metadata, update authority,
        # mint, mint authority.
        self.assertEqual(
            cases[3][1][2][8:],
            test_validator._borsh_string("Meridian Sample")
            + test_validator._borsh_string("MRD")
            + test_validator._borsh_string(
                "https://example.com/mrd.json"))
        self.assertEqual(
            [account for account, _s, _w in cases[3][1][1]],
            [addresses["mint"], addresses["holder"],
             addresses["mint"], addresses["payer"]])
        # UpdateField: Field tag 0/1/2 for name/symbol/
        # uri, 3 plus a borsh key for a custom field,
        # then the borsh value.
        self.assertEqual(cases[7][1][2][8], 0)
        self.assertEqual(cases[8][1][2][8], 1)
        self.assertEqual(cases[9][1][2][8], 2)
        self.assertEqual(
            cases[10][1][2][8:],
            bytes([3])
            + test_validator._borsh_string("description")
            + test_validator._borsh_string("pointer sample"))
        # RemoveKey: idempotent bool then the borsh key.
        self.assertEqual(
            cases[13][1][2][8:],
            bytes([0])
            + test_validator._borsh_string("description"))
        self.assertEqual(cases[14][1][2][8], 1)
        # Pointer update account order: mint writable,
        # the multisig authority, then the member signer
        # accounts.
        self.assertEqual(
            [account for account, _s, _w in cases[19][1][1]],
            [addresses["mint"], addresses["multisig"],
             addresses["member_a"], addresses["member_b"]])
        self.assertTrue(cases[19][1][1][0][2])
        # The multisig metadata cases list the unsigned
        # multisig as authority with two members after
        # it; the model still refuses them, which is
        # the finding the leg pins.
        self.assertEqual(
            [(account, signer)
             for account, signer, _w in cases[39][1][1]],
            [(addresses["mint"], False),
             (addresses["multisig"], False),
             (addresses["member_a"], True),
             (addresses["member_b"], True)])
        # Refusals leave the model untouched; the
        # sequence ends with the pointer authority
        # cleared, the pointer on the mint, and the
        # metadata update authority the multisig.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        final = cases[-1][5]
        self.assertIsNone(final["pointer_authority"])
        self.assertEqual(final["metadata_address"], "mint")
        self.assertEqual(
            final["metadata"]["update_authority"],
            "multisig")
        self.assertEqual(
            final["metadata"]["name"],
            "Meridian Sample Token")
        self.assertEqual(final["metadata"]["symbol"], "MRDZ")
        self.assertEqual(final["metadata"]["additional"], [])

    def test_multisig_metadata_pointer_model_layout(self):
        addresses = \
            self._multisig_metadata_pointer_addresses()
        before = test_validator.metadata_pointer_mint_bytes(
            addresses["payer"], addresses["mint"],
            addresses["multisig"], addresses["mint"], None)
        self.assertEqual(
            len(before),
            test_validator.MP_MINT_LEN_BEFORE_METADATA)
        self.assertEqual(before[82:165], bytes(83))
        self.assertEqual(before[165], 1)
        # MetadataPointer TLV type 18, 64 bytes: the
        # authority, then the metadata address.
        self.assertEqual(
            struct.unpack_from("<HH", before, 166), (18, 64))
        self.assertEqual(before[170:202],
                         addresses["multisig"])
        self.assertEqual(before[202:234], addresses["mint"])
        live = test_validator.metadata_pointer_mint_bytes(
            addresses["payer"], addresses["mint"],
            addresses["multisig"], addresses["mint"],
            {"update_authority": addresses["holder"],
             "name": "Meridian Sample", "symbol": "MRD",
             "uri": "https://example.com/mrd.json",
             "additional": [["description",
                             "pointer sample"]]})
        # TokenMetadata TLV type 19 follows the pointer;
        # its value is the update authority, the mint,
        # the three borsh strings, and the additional
        # vector.
        self.assertEqual(
            struct.unpack_from("<HH", live, 234)[0], 19)
        self.assertEqual(
            struct.unpack_from("<H", live, 236)[0],
            len(live) - 238)
        self.assertEqual(live[238:270], addresses["holder"])
        self.assertEqual(live[270:302], addresses["mint"])
        decoded = test_validator.metadata_pointer_decode(live)
        self.assertEqual(
            decoded["pointer_authority"],
            addresses["multisig"])
        self.assertEqual(
            decoded["metadata"]["additional"],
            [["description", "pointer sample"]])
        # Cleared slots are zero bytes and decode as
        # None; a foreign tail decodes as None overall.
        cleared = test_validator.metadata_pointer_mint_bytes(
            addresses["payer"], addresses["mint"], None,
            None, None)
        self.assertEqual(cleared[170:234], bytes(64))
        decoded = test_validator.metadata_pointer_decode(
            cleared)
        self.assertIsNone(decoded["pointer_authority"])
        self.assertIsNone(decoded["metadata_address"])
        self.assertIsNone(decoded["metadata"])
        self.assertIsNone(
            test_validator.metadata_pointer_decode(
                bytes(234)))

    def _multisig_metadata_pointer_leg(self):
        cases = test_validator \
            .multisig_metadata_pointer_cases(
                self._multisig_metadata_pointer_addresses())
        missing = "MissingRequiredSignature"
        kinds = ["Custom", missing, "Custom", None,
                 "Custom", missing, "Custom", None, None,
                 None, None, None, "Custom", None, None,
                 missing, missing, missing, "Custom", None,
                 None, None, missing, missing, missing,
                 "Custom", None, "Custom", None, None,
                 None, "Custom", "Custom", missing,
                 "Custom", None, "Custom", None, None,
                 missing, missing, "Custom"]
        lens = [234, 234, 234, 364, 364, 364, 364, 370,
                371, 369, 402, 395, 395] + [369] * 29
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint",
            "mint_len_before_metadata": 234,
            "mint_len_max": 402, "mint_len_after": 369,
            "mint_lamports": 1364750,
            "external_address": "external",
            "pointer_authority_after": None,
            "metadata_address_after": "mint",
            "metadata_update_authority_after": "multisig",
            "name_after": "Meridian Sample Token",
            "symbol_after": "MRDZ",
            "uri_after": "https://example.com/m.json",
            "additional_after": [],
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "mint_len": mint_len}
                for (label, _ix, ok, _r, signers, _m),
                kind, mint_len
                in zip(cases, kinds, lens, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(3)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mint_decoded": {
                "supply": 0, "decimals": 6,
                "freeze_authority": None},
            "metadata_decoded": {
                "pointer_authority": None,
                "metadata_address": "mint",
                "update_authority": "multisig",
                "mint": "mint",
                "name": "Meridian Sample Token",
                "symbol": "MRDZ",
                "uri": "https://example.com/m.json",
                "additional": []}}

    def test_multisig_metadata_pointer_leg_gate(self):
        leg = self._multisig_metadata_pointer_leg()
        gate = test_validator \
            ._multisig_metadata_pointer_leg_ok
        self.assertTrue(gate(leg))
        # Token-2022 only, the pointer authority must
        # end cleared, and the metadata update authority
        # must end as the multisig.
        self.assertFalse(gate(
            {**leg, "token_program_id":
             behavior.TOKEN_PROGRAM_ID}))
        self.assertFalse(gate(
            {**leg, "pointer_authority_after": "multisig"}))
        self.assertFalse(gate(
            {**leg,
             "metadata_update_authority_after": "holder"}))

    def test_multisig_metadata_pointer_gate_mutations(self):
        leg = self._multisig_metadata_pointer_leg()
        gate = test_validator \
            ._multisig_metadata_pointer_leg_ok
        # A below-threshold pointer update or rotation,
        # the former multisig updating, an update after
        # the clear, or the multisig metadata cases
        # succeeding each fail.
        for index in (15, 22, 27, 31, 39, 40):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None}
                    if i == index else case
                    for i, case in
                    enumerate(leg["cases"])]}))
        # A refusal that moved state, a mint length
        # drift, or a final field drift each fail.
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 0 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "mint_len": 355}
                if i == 10 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg, "symbol_after": "MRDX"}))


    def _multisig_metadata_emit_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "multisig", "mint",
                 "plain_mint", "external", "payer")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=101)}

    def test_multisig_metadata_emit_case_shapes(self):
        addresses = self._multisig_metadata_emit_addresses()
        cases = test_validator \
            .multisig_metadata_emit_cases(addresses)
        self.assertEqual(len(cases), 33)
        self.assertEqual(
            [ok for _l, _i, ok, _r, _s, _m, _e in cases],
            [False, False, False, False, False, False,
             False, False, False, False, False, True,
             False, True, True, True, True, True, True,
             True, True, True, True, True, True, True,
             False, False, False, False, False, True,
             True])
        # Emit data is the emitter discriminator plus
        # borsh Option<u64> start and end; the metadata
        # account alone, readonly.
        self.assertEqual(
            cases[14][1][2],
            hashlib.sha256(
                b"spl_token_metadata_interface:emitter")
            .digest()[:8] + bytes([0, 0]))
        self.assertEqual(
            cases[18][1][2][8:],
            bytes([1]) + struct.pack("<Q", 64)
            + bytes([1]) + struct.pack("<Q", 83))
        self.assertEqual(
            cases[14][1][1],
            [(addresses["mint"], False, False)])
        self.assertEqual(cases[29][1][1], [])
        self.assertEqual(
            cases[30][1][2][8:], bytes([2, 0]))
        # The threshold initialize lists the unsigned
        # multisig as mint authority with two members
        # after it; the model still refuses it, which is
        # the finding the leg pins. SetAuthority type 0
        # is the rotation that does move at threshold.
        self.assertEqual(
            [(account, signer)
             for account, signer, _w in cases[4][1][1]],
            [(addresses["mint"], False),
             (addresses["holder"], False),
             (addresses["mint"], False),
             (addresses["multisig"], False),
             (addresses["member_a"], True),
             (addresses["member_b"], True)])
        self.assertEqual(cases[11][1][2][:2], bytes([6, 0]))
        self.assertEqual(
            cases[11][1][2][3:], addresses["holder"])
        # Modeled Emit return data is the TokenMetadata
        # TLV value slice: full, prefix, suffix, and the
        # name field; empty and out-of-range slices
        # record none.
        value = cases[14][6]
        self.assertEqual(len(value), 126)
        self.assertEqual(value[:32], addresses["holder"])
        self.assertEqual(value[32:64], addresses["mint"])
        self.assertEqual(cases[16][6], value[:64])
        self.assertEqual(cases[17][6], value[64:])
        self.assertEqual(
            cases[18][6],
            test_validator._borsh_string("Meridian Sample"))
        for index in (19, 20, 21, 22, 23):
            self.assertIsNone(cases[index][6])
        self.assertEqual(len(cases[32][6]), 132)
        # Refusals leave the model untouched; the
        # sequence ends with the holder as mint and
        # metadata update authority.
        for (_l, _i, ok, _r, _s, model, _e), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        final = cases[-1][5]
        self.assertEqual(final["mint_authority"], "holder")
        self.assertEqual(
            final["metadata"]["update_authority"], "holder")
        self.assertEqual(
            final["metadata"]["name"],
            "Meridian Sample Token")

    def test_observed_return_data_shapes(self):
        # Meta returnData wins, empty base64 is empty
        # return data, the "Program return:" log line is
        # the fallback, and absent reads as None.
        ev = test_validator.parse_tx_evidence({
            "slot": 9,
            "meta": {"fee": 5000, "computeUnitsConsumed": 1,
                     "err": None, "logMessages": [],
                     "returnData": {
                         "programId": "Prog",
                         "data": ["AAE=", "base64"]}}})
        self.assertEqual(
            ev["return_data"],
            {"program_id": "Prog", "data_base64": "AAE=",
             "data_len": 2})
        self.assertEqual(
            test_validator.observed_return_data(ev),
            b"\x00\x01")
        self.assertEqual(
            test_validator.observed_return_data(
                {"return_data": {"data_base64": ""}}), b"")
        self.assertEqual(
            test_validator.observed_return_data(
                {"return_data": None,
                 "cpi": {"return_data": [
                     {"data_base64": "AAE="}]}}), b"\x00\x01")
        self.assertIsNone(
            test_validator.observed_return_data(
                {"return_data": None,
                 "cpi": {"return_data": []}}))
        self.assertIsNone(
            test_validator.parse_tx_evidence(None)
            ["return_data"])

    def _multisig_metadata_emit_leg(self):
        cases = test_validator \
            .multisig_metadata_emit_cases(
                self._multisig_metadata_emit_addresses())
        missing = "MissingRequiredSignature"
        kinds = ["InvalidAccountData", missing, missing,
                 missing, missing, missing, "Custom",
                 "Custom", missing, missing, missing, None,
                 missing, None, None, None, None, None,
                 None, None, None, None, None, None, None,
                 None, "IncorrectProgramId",
                 "InvalidAccountData", "InvalidAccountData",
                 "NotEnoughAccountKeys", "Custom", None,
                 None]
        lens = [234] * 13 + [364] * 18 + [370] * 2
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "plain_mint": "plain-mint",
            "mint_len_before_metadata": 234,
            "mint_len_max": 370, "mint_len_after": 370,
            "mint_lamports": 1364750,
            "plain_mint_lamports": 1000000,
            "external_address": "external",
            "mint_authority_after": "holder",
            "holder_address": "holder",
            "pointer_authority_after": "multisig",
            "metadata_address_after": "mint",
            "metadata_update_authority_after": "holder",
            "name_after": "Meridian Sample Token",
            "symbol_after": "MRD",
            "uri_after": "https://example.com/mrd.json",
            "additional_after": [],
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "return_match": True,
                 "return_len": (None if expected is None
                                else len(expected)),
                 "expected_return_len": (
                     None if expected is None
                     else len(expected)),
                 "mint_len": mint_len}
                for (label, _ix, ok, _r, signers, _m,
                     expected), kind, mint_len
                in zip(cases, kinds, lens, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(4)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mint_decoded": {
                "mint_authority": "holder", "supply": 0,
                "decimals": 6, "freeze_authority": None},
            "metadata_decoded": {
                "pointer_authority": "multisig",
                "metadata_address": "mint",
                "update_authority": "holder",
                "mint": "mint",
                "name": "Meridian Sample Token",
                "symbol": "MRD",
                "uri": "https://example.com/mrd.json",
                "additional": []}}

    def test_multisig_metadata_emit_leg_gate(self):
        leg = self._multisig_metadata_emit_leg()
        gate = test_validator._multisig_metadata_emit_leg_ok
        self.assertTrue(gate(leg))
        # Token-2022 only, the mint authority must end
        # with the holder, and the pointer authority
        # must stay the multisig.
        self.assertFalse(gate(
            {**leg, "token_program_id":
             behavior.TOKEN_PROGRAM_ID}))
        self.assertFalse(gate(
            {**leg, "mint_authority_after": "multisig"}))
        self.assertFalse(gate(
            {**leg, "pointer_authority_after": None}))

    def test_multisig_metadata_emit_gate_mutations(self):
        leg = self._multisig_metadata_emit_leg()
        gate = test_validator._multisig_metadata_emit_leg_ok
        # A threshold initialize succeeding, a
        # below-threshold rotation succeeding, or an
        # Emit refusal succeeding each fail.
        for index in (4, 5, 8, 26, 29):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None}
                    if i == index else case
                    for i, case in
                    enumerate(leg["cases"])]}))
        # A refusal that moved state, a return-data
        # length drift, a silent range recording return
        # data, or a final field drift each fail.
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 0 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_len": 125,
                 "expected_return_len": 125}
                if i == 14 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_len": 0,
                 "expected_return_len": 0}
                if i == 21 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg, "name_after": "Meridian Sample"}))

    def _multisig_group_member_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder",
                 "new_pointer_authority",
                 "new_group_authority", "multisig",
                 "group_mint", "member_mint",
                 "member2_mint", "member3_mint",
                 "external", "payer")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=101)}

    def test_multisig_group_member_case_shapes(self):
        addresses = \
            self._multisig_group_member_addresses()
        cases = test_validator \
            .multisig_group_member_cases(addresses)
        self.assertEqual(len(cases), 56)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [False, False, False, False, True, False,
             False, False, True, False, False, False,
             False, False, True, True, False, False,
             True, False, True, True, True, False,
             False, False, False, False, False, False,
             False, False, False, False, False, False,
             True, True, False, False, False, False,
             True, False, True, True, True, False,
             False, True, True, True, False, True,
             False, False])
        # Pointer discriminants: [40, 0] / [41, 0]
        # initialize and [40, 1] / [41, 1] update, both
        # authorities/addresses as plain 32-byte
        # OptionalNonZeroPubkeys (zero for none, no
        # COption tag); [6, 13] and [6, 14] SetAuthority
        # rotate the pointer authorities, COption none
        # clears them.
        self.assertEqual(
            cases[0][1][2],
            bytes([40, 0]) + addresses["mallory"]
            + addresses["external"])
        self.assertEqual(
            cases[1][1][2],
            bytes([41, 0]) + addresses["mallory"]
            + addresses["external"])
        self.assertEqual(
            cases[36][1][2],
            bytes([40, 1]) + addresses["external"])
        self.assertEqual(
            cases[49][1][2],
            bytes([41, 1]) + addresses["external"])
        self.assertEqual(cases[42][1][2][:2],
                         bytes([6, 13]))
        self.assertEqual(cases[42][1][2][2], 1)
        self.assertEqual(
            cases[42][1][2][3:],
            addresses["new_pointer_authority"])
        self.assertEqual(cases[46][1][2],
                         bytes([6, 13, 0]))
        self.assertEqual(cases[51][1][2][:2],
                         bytes([6, 14]))
        self.assertEqual(cases[53][1][2],
                         bytes([6, 14, 0]))
        # Token-group discriminators are the first eight
        # bytes of sha256 of the interface names, which
        # are asymmetric as written in the interface.
        for index, name in (
                (4, "initialize_token_group"),
                (14, "update_group_max_size"),
                (18, "update_authority"),
                (8, "initialize_member")):
            self.assertEqual(
                cases[index][1][2][:8],
                hashlib.sha256(
                    f"spl_token_group_interface:{name}"
                    .encode()).digest()[:8])
        # InitializeGroup data is the update authority
        # plus max_size as u64; account order is group,
        # mint, mint authority.
        self.assertEqual(
            cases[4][1][2][8:],
            addresses["holder"] + struct.pack("<Q", 1))
        self.assertEqual(
            [account for account, _s, _w in cases[4][1][1]],
            [addresses["group_mint"],
             addresses["group_mint"], addresses["payer"]])
        # UpdateGroupMaxSize data is max_size as u64;
        # UpdateGroupAuthority data is the new authority
        # as a plain OptionalNonZeroPubkey.
        self.assertEqual(cases[14][1][2][8:],
                         struct.pack("<Q", 2))
        self.assertEqual(
            cases[18][1][2][8:],
            addresses["new_group_authority"])
        # InitializeMember is the discriminator alone;
        # account order is member, member mint, member
        # mint authority, group, group update authority.
        self.assertEqual(len(cases[8][1][2]), 8)
        self.assertEqual(
            [account for account, _s, _w in cases[8][1][1]],
            [addresses["member_mint"],
             addresses["member_mint"], addresses["payer"],
             addresses["group_mint"], addresses["holder"]])
        # Pointer update account order: mint writable,
        # the multisig authority, then the member signer
        # accounts.
        self.assertEqual(
            [account for account, _s, _w in cases[36][1][1]],
            [addresses["group_mint"], addresses["multisig"],
             addresses["member_a"], addresses["member_b"]])
        self.assertTrue(cases[36][1][1][0][2])
        # The multisig group cases list the unsigned
        # multisig as group update authority with two
        # members after it; the model still refuses
        # them, which is the finding the leg pins.
        self.assertEqual(
            [(account, signer)
             for account, signer, _w in cases[31][1][1]],
            [(addresses["member3_mint"], False),
             (addresses["member3_mint"], False),
             (addresses["payer"], True),
             (addresses["group_mint"], False),
             (addresses["multisig"], False),
             (addresses["member_a"], True),
             (addresses["member_b"], True)])
        # Refusals leave the model untouched; the
        # sequence ends with both exercised pointer
        # authorities cleared, each pointer on its own
        # mint, and the group update authority the
        # multisig at size 2 of max_size 3.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        final = cases[-1][5]
        self.assertIsNone(final["group_pointer_authority"])
        self.assertEqual(final["group_address"],
                         "group_mint")
        self.assertEqual(
            final["group"],
            {"update_authority": "multisig", "size": 2,
             "max_size": 3})
        self.assertIsNone(
            final["member_pointer_authority"])
        self.assertEqual(final["member"],
                         {"member_number": 1})
        self.assertEqual(final["member2"],
                         {"member_number": 2})
        self.assertIsNone(final["member3"])

    def test_multisig_group_member_model_layout(self):
        addresses = \
            self._multisig_group_member_addresses()
        before = test_validator.group_mint_bytes(
            addresses["payer"], addresses["group_mint"],
            addresses["multisig"], addresses["group_mint"],
            None)
        self.assertEqual(
            len(before),
            test_validator.GM_MINT_LEN_BEFORE_GROUP)
        self.assertEqual(before[82:165], bytes(83))
        self.assertEqual(before[165], 1)
        # GroupPointer TLV type 20, 64 bytes: the
        # authority, then the group address.
        self.assertEqual(
            struct.unpack_from("<HH", before, 166),
            (20, 64))
        self.assertEqual(before[170:202],
                         addresses["multisig"])
        self.assertEqual(before[202:234],
                         addresses["group_mint"])
        live = test_validator.group_mint_bytes(
            addresses["payer"], addresses["group_mint"],
            addresses["multisig"], addresses["group_mint"],
            {"update_authority": addresses["holder"],
             "size": 2, "max_size": 3})
        self.assertEqual(
            len(live),
            test_validator.GM_GROUP_MINT_LEN_AFTER)
        # TokenGroup TLV type 21, 80 bytes, follows the
        # pointer: update authority, mint, size and
        # max_size as u64.
        self.assertEqual(
            struct.unpack_from("<HH", live, 234), (21, 80))
        self.assertEqual(live[238:270],
                         addresses["holder"])
        self.assertEqual(live[270:302],
                         addresses["group_mint"])
        self.assertEqual(
            struct.unpack_from("<QQ", live, 302), (2, 3))
        decoded = test_validator.group_mint_decode(live)
        self.assertEqual(decoded["pointer_authority"],
                         addresses["multisig"])
        self.assertEqual(decoded["group"]["size"], 2)
        self.assertEqual(decoded["group"]["max_size"], 3)
        member = test_validator.member_mint_bytes(
            addresses["payer"], addresses["member_mint"],
            addresses["group_mint"], addresses["multisig"],
            addresses["member_mint"],
            {"member_number": 1})
        self.assertEqual(
            len(member),
            test_validator.GM_MEMBER_MINT_LEN_AFTER)
        # GroupMemberPointer TLV type 22, then
        # TokenGroupMember type 23, 72 bytes: member
        # mint, group mint, member_number as u64.
        self.assertEqual(
            struct.unpack_from("<HH", member, 166),
            (22, 64))
        self.assertEqual(
            struct.unpack_from("<HH", member, 234),
            (23, 72))
        self.assertEqual(member[238:270],
                         addresses["member_mint"])
        self.assertEqual(member[270:302],
                         addresses["group_mint"])
        self.assertEqual(
            struct.unpack_from("<Q", member, 302)[0], 1)
        decoded = test_validator.member_mint_decode(member)
        self.assertEqual(
            decoded["member"]["member_number"], 1)
        # Cleared slots are zero bytes and decode as
        # None; a foreign tail decodes as None overall.
        cleared = test_validator.group_mint_bytes(
            addresses["payer"], addresses["group_mint"],
            None, None, None)
        self.assertEqual(cleared[170:234], bytes(64))
        decoded = test_validator.group_mint_decode(cleared)
        self.assertIsNone(decoded["pointer_authority"])
        self.assertIsNone(decoded["group_address"])
        self.assertIsNone(decoded["group"])
        self.assertIsNone(
            test_validator.group_mint_decode(bytes(234)))
        self.assertIsNone(
            test_validator.member_mint_decode(bytes(234)))

    def _multisig_group_member_leg(self):
        cases = test_validator \
            .multisig_group_member_cases(
                self._multisig_group_member_addresses())
        missing = "MissingRequiredSignature"
        kinds = ['Custom', 'Custom', missing, 'Custom',
                 None, 'Custom', missing, 'Custom',
                 None, 'Custom', 'Custom', missing,
                 'Custom', 'Custom', None, None,
                 missing, 'Custom', None, 'Custom',
                 None, None, None, missing,
                 missing, missing, missing, missing,
                 missing, missing, missing, missing,
                 missing, missing, missing, 'Custom',
                 None, None, missing, missing,
                 missing, 'Custom', None, 'Custom',
                 None, None, None, 'Custom',
                 missing, None, None, None,
                 'Custom', None, 'Custom', 'Custom']
        group_lens = [234] * 4 + [318] * 52
        member_lens = [234] * 8 + [310] * 48
        member2_lens = [234] * 15 + [310] * 41
        member3_lens = [234] * 56
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "members": members,
            "multisig_account": "multisig",
            "group_mint": "group-mint",
            "member_mint": "member-mint",
            "member2_mint": "member2-mint",
            "member3_mint": "member3-mint",
            "mint_len_before_group": 234,
            "group_mint_len_after": 318,
            "member_mint_len_after": 310,
            "member2_mint_len_after": 310,
            "member3_mint_len_after": 234,
            "group_mint_lamports": 1148450,
            "member_mint_lamports": 1127850,
            "external_address": "external",
            "group_pointer_authority_after": None,
            "group_address_after": "group-mint",
            "group_update_authority_after": "multisig",
            "group_size_after": 2,
            "group_max_size_after": 3,
            "member_pointer_authority_after": None,
            "member_address_after": "member-mint",
            "member_number_after": 1,
            "member2_pointer_authority_after": "multisig",
            "member2_address_after": "member2-mint",
            "member2_number_after": 2,
            "member3_pointer_authority_after": "multisig",
            "member3_address_after": "member3-mint",
            "member3_number_after": None,
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "group_mint_len": group_len,
                 "member_mint_len": member_len,
                 "member2_mint_len": member2_len,
                 "member3_mint_len": member3_len}
                for (label, _ix, ok, _r, signers, _m),
                kind, group_len, member_len, member2_len,
                member3_len
                in zip(cases, kinds, group_lens,
                       member_lens, member2_lens,
                       member3_lens, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(6)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "group_mint_decoded": {
                "supply": 0, "decimals": 6,
                "freeze_authority": None},
            "group_decoded": {
                "pointer_authority": None,
                "group_address": "group-mint",
                "update_authority": "multisig",
                "mint": "group-mint", "size": 2,
                "max_size": 3},
            "member_decoded": {
                "pointer_authority": None,
                "member_address": "member-mint",
                "mint": "member-mint",
                "group": "group-mint",
                "member_number": 1},
            "member2_decoded": {
                "pointer_authority": "multisig",
                "member_address": "member2-mint",
                "mint": "member2-mint",
                "group": "group-mint",
                "member_number": 2},
            "member3_decoded": {
                "pointer_authority": "multisig",
                "member_address": "member3-mint",
                "mint": None, "group": None,
                "member_number": None}}

    def test_multisig_group_member_leg_gate(self):
        leg = self._multisig_group_member_leg()
        gate = test_validator \
            ._multisig_group_member_leg_ok
        self.assertTrue(gate(leg))
        # Token-2022 only, the group update authority
        # must end as the multisig, and the third member
        # must stay uninitialized.
        self.assertFalse(gate(
            {**leg, "token_program_id":
             behavior.TOKEN_PROGRAM_ID}))
        self.assertFalse(gate(
            {**leg,
             "group_update_authority_after": "holder"}))
        self.assertFalse(gate(
            {**leg, "member3_number_after": 3}))

    def test_multisig_group_member_gate_mutations(self):
        leg = self._multisig_group_member_leg()
        gate = test_validator \
            ._multisig_group_member_leg_ok
        # A member at the cap, a max_size below the
        # size, a below-threshold pointer update, or
        # any multisig group case succeeding each fail.
        for index in (10, 13, 26, 27, 31, 32):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None}
                    if i == index else case
                    for i, case in
                    enumerate(leg["cases"])]}))
        # A refusal that moved state, a mint length
        # drift, or a final field drift each fail.
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 0 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "group_mint_len": 234}
                if i == 10 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg, "group_size_after": 3}))

    def _multisig_group_member_init_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "multisig",
                 "group_mint", "member_mint", "external")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=161)}

    def test_multisig_group_member_init_case_shapes(self):
        addresses = \
            self._multisig_group_member_init_addresses()
        cases = test_validator \
            .multisig_group_member_init_cases(addresses)
        self.assertEqual(len(cases), 35)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [False, False, False, False, False, False,
             False, False, False, False, True, False,
             True, True, True, False, True, False,
             False, False, False, False, False, False,
             False, False, False, True, False, True,
             True, True, False, True, True])
        # InitializeGroup account order is group, mint,
        # mint authority, then the member signer accounts
        # beside the unsigned multisig; data is the
        # initialize_token_group discriminator, the holder
        # update authority, and max_size as u64.
        self.assertEqual(
            [(account, signer)
             for account, signer, _w in cases[3][1][1]],
            [(addresses["group_mint"], False),
             (addresses["group_mint"], False),
             (addresses["multisig"], False),
             (addresses["member_a"], True),
             (addresses["member_b"], True)])
        self.assertEqual(
            cases[3][1][2][:8],
            hashlib.sha256(
                b"spl_token_group_interface:"
                b"initialize_token_group").digest()[:8])
        self.assertEqual(
            cases[3][1][2][8:],
            addresses["holder"] + struct.pack("<Q", 2))
        # InitializeMember account order is member, member
        # mint, member mint authority, group, group update
        # authority (the holder, signing), then the member
        # signer accounts; data is the initialize_member
        # discriminator alone.
        self.assertEqual(
            [(account, signer)
             for account, signer, _w in cases[20][1][1]],
            [(addresses["member_mint"], False),
             (addresses["member_mint"], False),
             (addresses["multisig"], False),
             (addresses["group_mint"], False),
             (addresses["holder"], True),
             (addresses["member_a"], True),
             (addresses["member_b"], True)])
        self.assertEqual(
            cases[20][1][2],
            hashlib.sha256(
                b"spl_token_group_interface:"
                b"initialize_member").digest()[:8])
        # The escape hatch is SetAuthority type 0 on each
        # mint, the multisig authority with two member
        # signers rotating to the holder, and the holder
        # signing alone rotating back.
        self.assertEqual(cases[10][1][2][:2],
                         bytes([6, 0]))
        self.assertEqual(cases[10][1][2][2], 1)
        self.assertEqual(cases[10][1][2][3:],
                         addresses["holder"])
        self.assertEqual(
            [(account, signer)
             for account, signer, _w in cases[16][1][1]],
            [(addresses["group_mint"], False),
             (addresses["holder"], True)])
        self.assertEqual(cases[16][1][2][3:],
                         addresses["multisig"])
        self.assertEqual(cases[27][1][2][:2],
                         bytes([6, 0]))
        self.assertEqual(cases[33][1][2][3:],
                         addresses["multisig"])
        # Pointer updates aim at the foreign-owned
        # external account and back, holder signing.
        self.assertEqual(
            cases[12][1][2],
            bytes([40, 1]) + addresses["external"])
        self.assertEqual(
            cases[29][1][2],
            bytes([41, 1]) + addresses["external"])
        # Refusals leave the model untouched; the
        # sequence ends with both mint authorities back
        # on the multisig, each pointer back on its own
        # mint, and the group size 1 of max_size 3 with
        # member number 1. The foreign-owned detour is in
        # the model: each initialization lands while its
        # pointer aims at the external account.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        self.assertEqual(cases[13][5]["group_address"],
                         "external")
        self.assertIsNotNone(cases[13][5]["group"])
        self.assertEqual(cases[30][5]["member_address"],
                         "external")
        self.assertEqual(cases[30][5]["member"],
                         {"member_number": 1})
        final = cases[-1][5]
        self.assertEqual(final["group_mint_authority"],
                         "multisig")
        self.assertEqual(final["member_mint_authority"],
                         "multisig")
        self.assertEqual(final["group_address"],
                         "group_mint")
        self.assertEqual(final["member_address"],
                         "member_mint")
        self.assertEqual(
            final["group"],
            {"update_authority": "holder", "size": 1,
             "max_size": 3})
        self.assertEqual(final["member"],
                         {"member_number": 1})

    def _multisig_group_member_init_leg(self):
        cases = test_validator \
            .multisig_group_member_init_cases(
                self._multisig_group_member_init_addresses())
        missing = "MissingRequiredSignature"
        kinds = [missing] * 5 + ["Custom"] * 2 \
            + [missing] * 3 \
            + [None, missing, None, None, None, "Custom",
               None] \
            + [missing] * 5 + ["Custom"] * 2 \
            + [missing] * 3 \
            + [None, missing, None, None, None, "Custom",
               None, None]
        group_lens = [234] * 13 + [318] * 22
        member_lens = [234] * 30 + [310] * 5
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "members": members,
            "multisig_account": "multisig",
            "group_mint": "group-mint",
            "member_mint": "member-mint",
            "holder_address": "holder",
            "mint_len_before_group": 234,
            "group_mint_len_after": 318,
            "member_mint_len_after": 310,
            "group_mint_lamports": 1148450,
            "member_mint_lamports": 1127850,
            "external_address": "external",
            "external_owner":
                "11111111111111111111111111111111",
            "external_lamports": 890880,
            "group_mint_authority_after": "multisig",
            "member_mint_authority_after": "multisig",
            "group_pointer_authority_after": "holder",
            "group_address_after": "group-mint",
            "group_update_authority_after": "holder",
            "group_size_after": 1,
            "group_max_size_after": 3,
            "member_pointer_authority_after": "holder",
            "member_address_after": "member-mint",
            "member_number_after": 1,
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "group_mint_len": group_len,
                 "member_mint_len": member_len}
                for (label, _ix, ok, _r, signers, _m),
                kind, group_len, member_len
                in zip(cases, kinds, group_lens,
                       member_lens, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(4)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "group_mint_decoded": {
                "mint_authority": "multisig", "supply": 0,
                "decimals": 6, "freeze_authority": None},
            "member_mint_decoded": {
                "mint_authority": "multisig", "supply": 0,
                "decimals": 6, "freeze_authority": None},
            "group_decoded": {
                "pointer_authority": "holder",
                "group_address": "group-mint",
                "update_authority": "holder",
                "mint": "group-mint", "size": 1,
                "max_size": 3},
            "member_decoded": {
                "pointer_authority": "holder",
                "member_address": "member-mint",
                "mint": "member-mint",
                "group": "group-mint",
                "member_number": 1}}

    def test_multisig_group_member_init_leg_gate(self):
        leg = self._multisig_group_member_init_leg()
        gate = test_validator \
            ._multisig_group_member_init_leg_ok
        self.assertTrue(gate(leg))
        # Token-2022 only, both mint authorities must end
        # back on the multisig, the external account must
        # stay system-owned, and a threshold-form
        # initialization succeeding fails the gate.
        self.assertFalse(gate(
            {**leg, "token_program_id":
             behavior.TOKEN_PROGRAM_ID}))
        self.assertFalse(gate(
            {**leg,
             "group_mint_authority_after": "holder"}))
        self.assertFalse(gate(
            {**leg,
             "member_mint_authority_after": "holder"}))
        self.assertFalse(gate(
            {**leg, "external_owner": "group-mint"}))
        for index in (3, 4, 20, 21):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None}
                    if i == index else case
                    for i, case in
                    enumerate(leg["cases"])]}))
        # A refusal that moved state or a final field
        # drift fails.
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 0 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg, "member_number_after": 2}))

    def _multisig_transfer_fee_lifecycle_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "dst_owner",
                 "multisig", "mint", "other_mint", "src",
                 "dst", "dst2", "fee_dst", "other_dst",
                 "payer")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=141)}

    def test_multisig_transfer_fee_lifecycle_case_shapes(
            self):
        addresses = self \
            ._multisig_transfer_fee_lifecycle_addresses()
        cases = test_validator \
            .multisig_transfer_fee_lifecycle_cases(
                addresses, 7)
        self.assertEqual(len(cases), 32)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [False, False, False, False, False, True,
             True, False, True, True, True, False,
             False, True, True, True, True, True, True,
             False, False, False, False, False, False,
             True, True, True, True, True, True, True])
        # Transfer-fee sub-discriminants under prefix 26:
        # SetTransferFee 5 with basis points u16 and
        # maximum fee u64, TransferCheckedWithFee 1 with
        # amount, decimals, and the stated fee,
        # HarvestWithheldTokensToMint 4 with no count or
        # authority, WithdrawWithheldTokensFromMint 2
        # with no amount.
        self.assertEqual(
            cases[5][1][2],
            bytes([26, 5]) + struct.pack("<HQ", 500, 9000))
        self.assertEqual(
            cases[4][1][2],
            bytes([26, 5]) + struct.pack("<HQ", 10001, 9000))
        self.assertEqual(
            cases[30][1][2],
            bytes([26, 5])
            + struct.pack("<HQ", 10000, 12345))
        self.assertEqual(
            cases[8][1][2],
            bytes([26, 1]) + struct.pack("<Q", 10000)
            + bytes([behavior.DECIMALS])
            + struct.pack("<Q", 250))
        self.assertEqual(cases[13][1][2], bytes([26, 4]))
        self.assertEqual(cases[15][1][2], bytes([26, 4]))
        self.assertEqual(cases[25][1][2], bytes([26, 2]))
        # Account order: SetTransferFee is mint writable,
        # the multisig authority, then the members;
        # harvest is mint writable then the sources, with
        # no signer account; withdraw is mint and fee
        # destination writable, authority, members.
        self.assertEqual(
            [account for account, _s, _w in cases[5][1][1]],
            [addresses["mint"], addresses["multisig"],
             addresses["member_a"], addresses["member_b"]])
        self.assertTrue(cases[5][1][1][0][2])
        self.assertEqual(
            cases[16][1][1],
            [(addresses["mint"], False, True),
             (addresses["dst"], False, True),
             (addresses["dst"], False, True)])
        self.assertEqual(
            cases[15][1][1],
            [(addresses["mint"], False, True)])
        self.assertEqual(
            [account for account, _s, _w in cases[25][1][1]],
            [addresses["mint"], addresses["fee_dst"],
             addresses["multisig"], addresses["member_a"],
             addresses["member_b"]])
        self.assertEqual(
            [writable for _a, _s, writable
             in cases[25][1][1]],
            [True, True, False, False, False])
        # The wrong-mint harvests name the other mint's
        # account and the other mint in turn; the model
        # still succeeds with nothing moved, which is
        # the finding the leg pins.
        self.assertEqual(
            [account for account, _s, _w in cases[13][1][1]],
            [addresses["mint"], addresses["other_dst"]])
        self.assertEqual(
            [account for account, _s, _w in cases[14][1][1]],
            [addresses["other_mint"], addresses["dst"]])
        self.assertEqual(cases[13][5], cases[12][5])
        self.assertEqual(cases[14][5], cases[12][5])
        # Refusals leave the model untouched; the newer
        # fee is stamped two epochs ahead, overwritten
        # in place while pending, and the older fee never
        # moves inside the leg.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        self.assertEqual(cases[5][5]["newer"],
                         (9, 9000, 500))
        self.assertEqual(cases[6][5]["newer"],
                         (9, 6000, 300))
        self.assertEqual(cases[-1][5]["newer"],
                         (9, 12345, 10000))
        for _l, _ix, _ok, _r, _s, model in cases:
            self.assertEqual(model["older"], (7, 4000, 250))
        final = cases[-1][5]
        self.assertEqual(final["src_amount"], 640000)
        self.assertEqual(final["dst_amount"], 244757)
        self.assertEqual(final["dst_withheld"], 250)
        self.assertEqual(final["fee_dst_amount"], 7763)
        self.assertEqual(final["mint_withheld"], 0)

    def test_multisig_transfer_fee_lifecycle_model_layout(
            self):
        addresses = self \
            ._multisig_transfer_fee_lifecycle_addresses()
        mint = test_validator \
            .transfer_fee_lifecycle_mint_bytes(
                addresses["payer"], addresses["multisig"],
                1000031, 6750, (7, 4000, 250),
                (9, 6000, 300))
        self.assertEqual(
            len(mint),
            test_validator.TF_LIFE_MINT_LEN)
        self.assertEqual(mint[82:165], bytes(83))
        self.assertEqual(mint[165], 1)
        # TransferFeeConfig TLV type 1, 108 bytes: both
        # authorities, the withheld total, then the
        # older and newer fee triples.
        self.assertEqual(
            struct.unpack_from("<HH", mint, 166), (1, 108))
        self.assertEqual(mint[170:202],
                         addresses["multisig"])
        self.assertEqual(mint[202:234],
                         addresses["multisig"])
        self.assertEqual(
            struct.unpack_from("<Q", mint, 234)[0], 6750)
        self.assertEqual(
            struct.unpack_from("<QQH", mint, 242),
            (7, 4000, 250))
        self.assertEqual(
            struct.unpack_from("<QQH", mint, 260),
            (9, 6000, 300))
        decoded = test_validator \
            .transfer_fee_config_decode(mint)
        self.assertEqual(decoded["config_authority"],
                         addresses["multisig"])
        self.assertEqual(decoded["withdraw_authority"],
                         addresses["multisig"])
        self.assertEqual(decoded["withheld"], 6750)
        self.assertEqual(decoded["older"], (7, 4000, 250))
        self.assertEqual(decoded["newer"], (9, 6000, 300))
        # A foreign tail decodes as None overall.
        self.assertIsNone(
            test_validator.transfer_fee_config_decode(
                bytes(278)))
        self.assertIsNone(
            test_validator.transfer_fee_config_decode(
                mint[:277]))

    def _multisig_transfer_fee_lifecycle_leg(self):
        cases = test_validator \
            .multisig_transfer_fee_lifecycle_cases(
                self
                ._multisig_transfer_fee_lifecycle_addresses(),
                0)
        missing = "MissingRequiredSignature"
        kinds = [missing, missing, missing, "Custom",
                 "Custom", None, None, "Custom", None,
                 None, None, "Custom", "Custom", None,
                 None, None, None, None, None, missing,
                 missing, missing, "Custom", "Custom",
                 "Custom", None, None, None, None, None,
                 None, None]
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "other_mint": "other-mint",
            "mint_len": 278, "account_len": 178,
            "fee_basis_points": 250, "fee_maximum": 4000,
            "fee_epoch": 0, "epoch_after": 0,
            "supply": 1000031,
            "src_amount_after": 640000,
            "dst_amount_after": 244757,
            "dst_withheld_after": 250,
            "dst2_amount_after": 107261,
            "dst2_withheld_after": 0,
            "fee_dst_amount_after": 7763,
            "mint_withheld_after": 0,
            "other_src_amount_after": 60000,
            "other_dst_amount_after": 39017,
            "other_dst_withheld_after": 1000,
            "config_authority_after": "multisig",
            "withdraw_authority_after": "multisig",
            "older_fee_after": {
                "epoch": 0, "maximum_fee": 4000,
                "basis_points": 250},
            "newer_fee_after": {
                "epoch": 2, "maximum_fee": 12345,
                "basis_points": 10000},
            "other_mint_withheld_after": 0,
            "other_older_fee_after": {
                "epoch": 0, "maximum_fee": 4000,
                "basis_points": 250},
            "other_newer_fee_after": {
                "epoch": 0, "maximum_fee": 4000,
                "basis_points": 250},
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "model": model}
                for (label, _ix, ok, _r, signers, model),
                kind in zip(cases, kinds, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(9)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mint_decoded": {
                "supply": 1000031, "decimals": 6},
            "other_mint_decoded": {"supply": 100017},
            "dst_decoded": {"amount": 244757},
            "fee_dst_decoded": {
                "amount": 7763, "owner": "multisig"},
            "other_dst_decoded": {"amount": 39017}}

    def test_multisig_transfer_fee_lifecycle_leg_gate(self):
        leg = self._multisig_transfer_fee_lifecycle_leg()
        gate = test_validator \
            ._multisig_transfer_fee_lifecycle_leg_ok
        self.assertTrue(gate(leg))
        # Token-2022 only, the epoch must not cross, and
        # the newer fee must end stamped two epochs
        # ahead at the maximum basis points.
        self.assertFalse(gate(
            {**leg, "token_program_id":
             behavior.TOKEN_PROGRAM_ID}))
        self.assertFalse(gate({**leg, "epoch_after": 1}))
        self.assertFalse(gate(
            {**leg, "newer_fee_after": {
                "epoch": 2, "maximum_fee": 12345,
                "basis_points": 300}}))

    def test_multisig_transfer_fee_lifecycle_gate_mutations(
            self):
        leg = self._multisig_transfer_fee_lifecycle_leg()
        gate = test_validator \
            ._multisig_transfer_fee_lifecycle_leg_ok
        # Basis points over the maximum, a below-
        # threshold set or withdraw, the pending-rate
        # transfer, or a wrong-mint withdraw each
        # succeeding fails.
        for index in (0, 4, 7, 19, 23, 24):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None}
                    if i == index else case
                    for i, case in
                    enumerate(leg["cases"])]}))
        # A refusal that moved state, a harvested total
        # drift, or a final field drift each fail.
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 0 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "model": {
                    **case["model"], "mint_withheld": 1}}
                if i == 16 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg, "fee_dst_amount_after": 7764}))

    def _multisig_extension_authority_rotation_addresses(
            self):
        roles = ("member_a", "member_b", "member_c",
                 "other_member_a", "other_member_b",
                 "other_member_c", "mallory", "holder",
                 "dst_owner", "external",
                 "new_fee_config_authority",
                 "new_permanent_delegate",
                 "new_freeze_authority",
                 "new_rate_authority",
                 "new_metadata_pointer_authority",
                 "new_group_pointer_authority",
                 "multisig", "other_multisig", "mint",
                 "src", "dst", "fee_dst", "payer")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=171)}

    def test_multisig_extension_authority_rotation_shapes(
            self):
        addresses = self \
            ._multisig_extension_authority_rotation_addresses()
        cases = test_validator \
            .multisig_extension_authority_rotation_cases(
                addresses, 7)
        self.assertEqual(len(cases), 85)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m in cases),
            26)
        # The refusal battery is five shapes per authority
        # in EAR_AUTHORITIES order, all refused with the
        # model untouched; the unsigned multisig beside
        # one member lists the multisig account itself
        # unsigned among the signer accounts.
        for index, (slug, authority_type, _key, target) \
                in enumerate(
                    test_validator.EAR_AUTHORITIES):
            battery = cases[index * 5:(index + 1) * 5]
            self.assertEqual(
                [label for label, *_rest in battery],
                [f"rotate-{slug}-one-member",
                 f"rotate-{slug}-duplicate-member",
                 f"rotate-{slug}-member-and-nonmember",
                 f"rotate-{slug}-wrong-authority",
                 f"rotate-{slug}-unsigned-multisig-"
                 "beside-one-member"])
            self.assertTrue(
                all(not ok for _l, _ix, ok, _r, _s, _m
                    in battery))
            # SetAuthority data: tag 6, the authority
            # type, a COption tag, and the target.
            self.assertEqual(
                battery[0][1][2],
                bytes([6, authority_type, 1])
                + addresses[target])
            self.assertEqual(
                battery[4][1][1],
                [(addresses["mint"], False, True),
                 (addresses["multisig"], False, False),
                 (addresses["multisig"], False, False),
                 (addresses["member_a"], True, False)])
        # Refusals leave the model untouched throughout.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        # Every authority ends cleared, both pointers at
        # the external address, the default and the
        # destination frozen.
        final = cases[-1][5]
        for _slug, _type, key, _target in \
                test_validator.EAR_AUTHORITIES:
            self.assertIsNone(final[key])
        self.assertEqual(final["metadata_address"],
                         "external")
        self.assertEqual(final["group_address"], "external")
        self.assertEqual(final["default_state"], 2)
        self.assertEqual(final["dst_state"], 2)
        self.assertEqual(final["newer"], (9, 9000, 500))
        self.assertEqual(final["current_rate"], 1000)
        self.assertEqual(final["src_amount"], 850000)
        self.assertEqual(final["dst_amount"], 146257)
        self.assertEqual(final["dst_withheld"], 250)
        self.assertEqual(final["fee_dst_amount"], 2513)
        self.assertEqual(final["mint_withheld"], 1000)
        # Clearing is the COption none form for every
        # authority type, permanent delegate included.
        clears = [case for case in cases
                  if case[0].startswith("clear-")]
        self.assertEqual(len(clears), 7)
        self.assertEqual(
            [case[1][2] for case in clears],
            [bytes([6, 4, 0]), bytes([6, 5, 0]),
             bytes([6, 8, 0]), bytes([6, 12, 0]),
             bytes([6, 13, 0]), bytes([6, 7, 0]),
             bytes([6, 1, 0])])

    def test_multisig_extension_authority_rotation_layout(
            self):
        addresses = self \
            ._multisig_extension_authority_rotation_addresses()
        cases = test_validator \
            .multisig_extension_authority_rotation_cases(
                addresses, 7)
        pubkeys = {
            "multisig": addresses["multisig"],
            "other_multisig": addresses["other_multisig"],
            "mint": addresses["mint"],
            "external": addresses["external"],
            None: None,
            **{role: addresses[role] for role in (
                "new_fee_config_authority",
                "new_permanent_delegate",
                "new_freeze_authority",
                "new_rate_authority",
                "new_metadata_pointer_authority",
                "new_group_pointer_authority")}}
        interest = {
            "initialization_timestamp": 100,
            "pre_update_average_rate": 500,
            "last_update_timestamp": 100,
            "current_rate": 500}
        mint = test_validator \
            .extension_authority_rotation_mint_bytes(
                addresses["payer"], 1000020, 7,
                cases[0][5], interest, pubkeys)
        self.assertEqual(
            len(mint), test_validator.EAR_MINT_LEN)
        self.assertEqual(mint[82:165], bytes(83))
        self.assertEqual(mint[165], 1)
        # Six TLVs in initialization order.
        for offset, kind, size in (
                (166, 1, 108), (278, 6, 1), (283, 10, 52),
                (339, 18, 64), (407, 20, 64),
                (475, 12, 32)):
            self.assertEqual(
                struct.unpack_from("<HH", mint, offset),
                (kind, size))
        decoded = test_validator \
            .extension_authority_rotation_decode(mint)
        self.assertEqual(decoded["fee_config_authority"],
                         addresses["multisig"])
        self.assertEqual(decoded["withdraw_authority"],
                         addresses["multisig"])
        self.assertEqual(decoded["permanent_delegate"],
                         addresses["multisig"])
        self.assertEqual(decoded["rate_authority"],
                         addresses["multisig"])
        self.assertEqual(
            decoded["metadata_pointer_authority"],
            addresses["multisig"])
        self.assertEqual(decoded["metadata_address"],
                         addresses["mint"])
        self.assertEqual(
            decoded["group_pointer_authority"],
            addresses["multisig"])
        self.assertEqual(decoded["group_address"],
                         addresses["mint"])
        self.assertEqual(decoded["default_state"], 1)
        self.assertEqual(decoded["older"], (7, 4000, 250))
        self.assertEqual(decoded["newer"], (7, 4000, 250))
        # The final model decodes with every authority
        # slot zeroed and both pointers external.
        final_mint = test_validator \
            .extension_authority_rotation_mint_bytes(
                addresses["payer"], 1000020, 7,
                cases[-1][5],
                {**interest, "current_rate": 1000},
                pubkeys)
        final = test_validator \
            .extension_authority_rotation_decode(final_mint)
        for key in ("fee_config_authority",
                    "withdraw_authority",
                    "permanent_delegate", "rate_authority",
                    "metadata_pointer_authority",
                    "group_pointer_authority"):
            self.assertIsNone(final[key])
        self.assertEqual(final["metadata_address"],
                         addresses["external"])
        self.assertEqual(final["group_address"],
                         addresses["external"])
        self.assertEqual(final["default_state"], 2)
        self.assertEqual(final["mint_withheld"], 1000)
        self.assertEqual(final["newer"], (9, 9000, 500))
        self.assertIsNone(
            test_validator
            .extension_authority_rotation_decode(
                bytes(511)))
        self.assertIsNone(
            test_validator
            .extension_authority_rotation_decode(
                mint[:510]))

    def _multisig_extension_authority_rotation_leg(self):
        cases = test_validator \
            .multisig_extension_authority_rotation_cases(
                self
                ._multisig_extension_authority_rotation_addresses(),
                0)
        missing = "MissingRequiredSignature"
        kinds = (
            [missing, missing, missing, "Custom",
             missing] * 7
            + [None, "Custom", None, None, "Custom",
               "Custom"]
            + [None, None, None, "Custom", missing,
               missing, None, None, None, None, "Custom",
               "Custom"]
            + [None, "Custom", None, None, "Custom",
               "Custom"] * 4
            + [None, "Custom", None, None, None, "Custom",
               "Custom", "Custom"])
        members = ["member-a", "member-b", "member-c"]
        other_members = ["other-a", "other-b", "other-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "members": members,
            "other_members": other_members,
            "multisig_account": "multisig",
            "other_multisig_account": "other-multisig",
            "mint": "mint", "mint_len": 511,
            "account_len": 178,
            "fee_basis_points": 250, "fee_maximum": 4000,
            "fee_epoch": 0, "epoch_after": 0,
            "supply": 1000020,
            "external_address": "external",
            "src_amount_after": 850000,
            "dst_amount_after": 146257,
            "dst_withheld_after": 250,
            "fee_dst_amount_after": 2513,
            "mint_withheld_after": 1000,
            "default_state_after": 2,
            "dst_state_after": 2,
            "current_rate_after": 1000,
            "authorities_after": {
                "fee_config_authority": None,
                "withdraw_authority": None,
                "permanent_delegate": None,
                "rate_authority": None,
                "metadata_pointer_authority": None,
                "group_pointer_authority": None},
            "freeze_authority_after": None,
            "metadata_address_after": "external",
            "group_address_after": "external",
            "older_fee_after": {
                "epoch": 0, "maximum_fee": 4000,
                "basis_points": 250},
            "newer_fee_after": {
                "epoch": 2, "maximum_fee": 9000,
                "basis_points": 500},
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "interest_match": True,
                 "model": model}
                for (label, _ix, ok, _r, signers, model),
                kind in zip(cases, kinds, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(6)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "other_multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": other_members},
            "mint_decoded": {
                "supply": 1000020, "decimals": 6,
                "freeze_authority": None},
            "dst_decoded": {"amount": 146257},
            "fee_dst_decoded": {"amount": 2513}}

    def test_multisig_extension_authority_rotation_gate(
            self):
        leg = self \
            ._multisig_extension_authority_rotation_leg()
        gate = test_validator \
            ._multisig_extension_authority_rotation_leg_ok
        self.assertTrue(gate(leg))
        # Token-2022 only, the epoch must not cross, and
        # no authority may survive the clear.
        self.assertFalse(gate(
            {**leg, "token_program_id":
             behavior.TOKEN_PROGRAM_ID}))
        self.assertFalse(gate({**leg, "epoch_after": 1}))
        self.assertFalse(gate(
            {**leg, "authorities_after": {
                **leg["authorities_after"],
                "permanent_delegate": "multisig"}}))
        self.assertFalse(gate(
            {**leg, "freeze_authority_after": "multisig"}))
        self.assertFalse(gate(
            {**leg, "default_state_after": 1}))

    def test_multisig_extension_authority_rotation_mutations(
            self):
        leg = self \
            ._multisig_extension_authority_rotation_leg()
        gate = test_validator \
            ._multisig_extension_authority_rotation_leg_ok
        # A below-threshold or unsigned-multisig rotation,
        # a former-multisig act, an after-clear act, or
        # a rotate-back each succeeding fails.
        for index in (0, 4, 36, 39, 40, 45, 51, 84):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None}
                    if i == index else case
                    for i, case in
                    enumerate(leg["cases"])]}))
        # A refusal that moved state or a final amount
        # drift each fail.
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 0 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg, "mint_withheld_after": 0}))

    def _multisig_mint_authority_rotation_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "other_member_a", "other_member_b",
                 "other_member_c", "mallory", "holder",
                 "plain_authority", "freeze_key",
                 "multisig", "other_multisig", "mint", "dst")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=201)}

    def test_multisig_mint_authority_rotation_shapes(self):
        addresses = self \
            ._multisig_mint_authority_rotation_addresses()
        for program_id, stale in (
                (behavior.TOKEN_PROGRAM_ID, "other_multisig"),
                (behavior.TOKEN_2022_PROGRAM_ID, None)):
            cases = test_validator \
                .multisig_mint_authority_rotation_cases(
                    addresses, program_id)
            self.assertEqual(len(cases), 44)
            self.assertEqual(
                sum(ok for _l, _ix, ok, _r, _s, _m in cases),
                12)
            # Every instruction targets the leg's program.
            self.assertTrue(all(
                ix[0] == chain.b58decode(program_id)
                for _l, ix, _ok, _r, _s, _m in cases))
            # Refusals leave the model untouched throughout.
            for (_l, _ix, ok, _r, _s, model), prev in zip(
                    cases[1:], cases, strict=False):
                if not ok:
                    self.assertEqual(model, prev[5])
            # The authority chain: first multisig, second
            # multisig, plain key, back to the second
            # multisig, then cleared for good.
            self.assertEqual(
                [cases[i][5]["mint_authority"]
                 for i in (4, 9, 15, 20, 30, 32, 37)],
                ["multisig", "other_multisig",
                 "other_multisig", "plain_authority",
                 "other_multisig", "other_multisig", None])
            final = cases[-1][5]
            self.assertEqual(final["supply"], 850000)
            self.assertEqual(final["dst_state"], 1)
            self.assertIsNone(final["mint_authority"])
            self.assertEqual(
                final["mint_authority_stale"], stale)
            # MintTo data is [7] plus the u64 amount;
            # SetAuthority type 0 is [6, 0] plus the COption
            # new authority (tag and pubkey, or the bare
            # zero tag to clear); freeze/thaw are [10]/[11].
            self.assertEqual(
                cases[4][1][2],
                bytes([7]) + struct.pack("<Q", 500000))
            self.assertEqual(
                cases[9][1][2],
                bytes([6, 0, 1]) + addresses["other_multisig"])
            self.assertEqual(
                cases[20][1][2],
                bytes([6, 0, 1])
                + addresses["plain_authority"])
            self.assertEqual(
                cases[30][1][2],
                bytes([6, 0, 1]) + addresses["other_multisig"])
            self.assertEqual(cases[37][1][2], bytes([6, 0, 0]))
            self.assertEqual(cases[25][1][2], bytes([10]))
            self.assertEqual(cases[27][1][2], bytes([11]))
            # The unsigned-multisig shapes list the
            # multisig account itself unsigned among the
            # signer accounts, beside one member.
            self.assertEqual(
                cases[3][1][1],
                [(addresses["mint"], False, True),
                 (addresses["dst"], False, True),
                 (addresses["multisig"], False, False),
                 (addresses["multisig"], False, False),
                 (addresses["member_a"], True, False)])
            self.assertEqual(
                cases[36][1][1],
                [(addresses["mint"], False, True),
                 (addresses["other_multisig"], False, False),
                 (addresses["other_multisig"], False, False),
                 (addresses["other_member_a"], True, False)])
            # After the clear, both former authorities are
            # refused minting and setting, in that order.
            self.assertEqual(
                [label for label, *_rest in cases[38:42]],
                ["mint-after-clear-by-other-multisig",
                 "mint-after-clear-by-plain-authority",
                 "set-mint-authority-after-clear-by-"
                 "other-multisig",
                 "set-mint-authority-after-clear-by-"
                 "plain-authority"])

    def test_multisig_mint_authority_rotation_layout(self):
        addresses = self \
            ._multisig_mint_authority_rotation_addresses()
        pubkeys = {
            role: addresses[role] for role in (
                "multisig", "other_multisig", "mint",
                "plain_authority", "freeze_key")}
        for program_id, mint_len in (
                (behavior.TOKEN_PROGRAM_ID, 82),
                (behavior.TOKEN_2022_PROGRAM_ID, 234)):
            cases = test_validator \
                .multisig_mint_authority_rotation_cases(
                    addresses, program_id)
            before = test_validator \
                .mint_authority_rotation_mint_bytes(
                    cases[0][5], pubkeys, program_id)
            after = test_validator \
                .mint_authority_rotation_mint_bytes(
                    cases[-1][5], pubkeys, program_id)
            self.assertEqual(len(before), mint_len)
            self.assertEqual(len(after), mint_len)
            # The freeze field never moves; the cleared
            # mint-authority slot is stale under SPL Token
            # and zeroed under Token-2022.
            self.assertEqual(before[46:82], after[46:82])
            self.assertEqual(after[0:4], bytes(4))
            self.assertEqual(
                after[4:36],
                addresses["other_multisig"]
                if program_id == behavior.TOKEN_PROGRAM_ID
                else bytes(32))
            self.assertEqual(
                struct.unpack_from("<Q", after, 36)[0],
                850000)
            decoded = behavior.decode_mint(after)
            self.assertIsNone(decoded["mint_authority"])
            self.assertEqual(decoded["supply"], 850000)
            if program_id == behavior.TOKEN_2022_PROGRAM_ID:
                # Padding, account type, and the
                # MetadataPointer TLV tail are identical
                # before and after the whole chain.
                self.assertEqual(before[82:], after[82:])
                self.assertEqual(after[82:165], bytes(83))
                self.assertEqual(after[165], 1)
                self.assertEqual(
                    struct.unpack_from("<HH", after, 166),
                    (18, 64))
                pointer = test_validator \
                    .metadata_pointer_decode(after)
                self.assertEqual(
                    pointer["pointer_authority"],
                    addresses["multisig"])
                self.assertEqual(
                    pointer["metadata_address"],
                    addresses["mint"])
                self.assertIsNone(pointer["metadata"])

    def _multisig_mint_authority_rotation_leg(
            self, program_id):
        cases = test_validator \
            .multisig_mint_authority_rotation_cases(
                self
                ._multisig_mint_authority_rotation_addresses(),
                program_id)
        missing = "MissingRequiredSignature"
        kinds = (
            [missing] * 4 + [None] + [missing] * 4 + [None]
            + ["Custom", "Custom", missing, missing, missing,
               None]
            + [missing] * 4 + [None]
            + ["Custom", missing, None, "Custom", None,
               "Custom", None, "Custom", missing, None,
               "Custom", None]
            + [missing] * 4 + [None]
            + ["Custom"] * 4 + [None, None])
        is_2022 = program_id == behavior.TOKEN_2022_PROGRAM_ID
        members = ["member-a", "member-b", "member-c"]
        other_members = ["other-a", "other-b", "other-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id": program_id,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "other_members": other_members,
            "multisig_account": "multisig",
            "other_multisig_account": "other-multisig",
            "mint": "mint",
            "mint_len": 234 if is_2022 else 82,
            "account_len": 165,
            "dst": "dst", "dst_owner": "holder",
            "holder_account": "holder",
            "plain_authority_account": "plain",
            "freeze_authority_account": "freeze-key",
            "mint_authority_before": "multisig",
            "mint_authority_after": None,
            "mint_authority_stale_after":
                None if is_2022 else "other-multisig",
            "freeze_authority_after": "freeze-key",
            "extension":
                "metadata-pointer" if is_2022 else None,
            "metadata_pointer_authority_after":
                "multisig" if is_2022 else None,
            "metadata_address_after":
                "mint" if is_2022 else None,
            "refusal_amount": 111111,
            "first_mint": 500000,
            "other_multisig_mint": 250000,
            "plain_mint": 60000,
            "rotate_back_mint": 40000,
            "supply_after": 850000,
            "dst_amount_after": 850000,
            "dst_state_after": 1,
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "model": model}
                for (label, _ix, ok, _r, signers, model),
                kind in zip(cases, kinds, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(4)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "other_multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": other_members},
            "mint_decoded": {
                "supply": 850000, "decimals": 6,
                "mint_authority": None,
                "freeze_authority": "freeze-key"},
            "dst_decoded": {
                "amount": 850000, "owner": "holder",
                "state": 1}}

    def test_multisig_mint_authority_rotation_gate(self):
        gate = test_validator \
            ._multisig_mint_authority_rotation_leg_ok
        for program_id in (behavior.TOKEN_PROGRAM_ID,
                           behavior.TOKEN_2022_PROGRAM_ID):
            leg = self._multisig_mint_authority_rotation_leg(
                program_id)
            self.assertTrue(gate(leg, program_id))
            # The other program's shape does not pass:
            # mint length, extension tail, and the stale
            # slot all differ by program.
            other = (behavior.TOKEN_2022_PROGRAM_ID
                     if program_id
                     == behavior.TOKEN_PROGRAM_ID
                     else behavior.TOKEN_PROGRAM_ID)
            self.assertFalse(gate(leg, other))
            self.assertFalse(gate(
                {**leg, "supply_after": 850001}, program_id))
            self.assertFalse(gate(
                {**leg, "mint_authority_after": "multisig"},
                program_id))
            self.assertFalse(gate(
                {**leg, "freeze_authority_after": "multisig"},
                program_id))

    def test_multisig_mint_authority_rotation_mutations(
            self):
        gate = test_validator \
            ._multisig_mint_authority_rotation_leg_ok
        leg = self._multisig_mint_authority_rotation_leg(
            behavior.TOKEN_2022_PROGRAM_ID)
        program_id = behavior.TOKEN_2022_PROGRAM_ID
        # A below-threshold or unsigned-multisig mint, a
        # former-authority mint or rotate-back, the
        # former members beside the unsigned second
        # multisig, minting into the frozen destination,
        # or minting/setting after the clear each
        # succeeding fails.
        for index in (0, 3, 10, 11, 13, 26, 38, 40):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]},
                program_id))
        # A refusal that moved state, a moved pointer
        # tail, or a stale slot appearing under
        # Token-2022 each fail.
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 0 else case
                for i, case in enumerate(leg["cases"])]},
            program_id))
        self.assertFalse(gate(
            {**leg,
             "metadata_pointer_authority_after":
                 "other-multisig"}, program_id))
        self.assertFalse(gate(
            {**leg,
             "mint_authority_stale_after": "other-multisig"},
            program_id))
        self.assertFalse(gate(
            {**leg, "bytes_match": {"mint": False}},
            program_id))

    def _multisig_clear_owner_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "delegate",
                 "close_key", "freeze_key", "multisig",
                 "mint", "src", "dst", "rent_destination")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=211)}

    def test_multisig_clear_owner_shapes(self):
        addresses = self._multisig_clear_owner_addresses()
        for program_id, stale in (
                (behavior.TOKEN_PROGRAM_ID, True),
                (behavior.TOKEN_2022_PROGRAM_ID, False)):
            cases = test_validator \
                .multisig_clear_owner_cases(
                    addresses, program_id)
            self.assertEqual(len(cases), 30)
            self.assertEqual(
                sum(ok for _l, _ix, ok, _r, _s, _m in cases),
                14)
            # Every instruction targets the leg's program.
            self.assertTrue(all(
                ix[0] == chain.b58decode(program_id)
                for _l, ix, _ok, _r, _s, _m in cases))
            # Refusals leave the model untouched, and the
            # owner is never cleared in any model.
            for (_l, _ix, ok, _r, _s, model), prev in zip(
                    cases[1:], cases, strict=False):
                if not ok:
                    self.assertEqual(model, prev[5])
            self.assertTrue(all(
                model["src_owner"] is not None
                for _l, _ix, _ok, _r, _s, model in cases))
            self.assertEqual(
                [cases[i][5]["src_owner"]
                 for i in (5, 11, 18, 19, 20, 23, 29)],
                ["multisig", "multisig", "multisig",
                 "holder", "holder", "multisig",
                 "multisig"])
            final = cases[-1][5]
            self.assertEqual(final["supply"], 946921)
            self.assertEqual(final["src_amount"], 0)
            self.assertEqual(final["dst_amount"], 946921)
            self.assertTrue(final["src_closed"])
            self.assertEqual(
                final["delegate_stale"],
                "delegate" if stale else None)
            self.assertEqual(
                final["close_authority_stale"],
                "close_key" if stale else None)
            # SetAuthority type 2 to none is [6, 2, 0] in
            # every clear form; rotating is [6, 2, 1] plus
            # the pubkey; clearing the close authority is
            # [6, 3, 0]; approve/burn/close keep their
            # discriminants.
            for index in (0, 5, 6, 11, 15, 18, 20, 24):
                self.assertEqual(cases[index][1][2],
                                 bytes([6, 2, 0]))
            self.assertEqual(
                cases[19][1][2],
                bytes([6, 2, 1]) + addresses["holder"])
            self.assertEqual(
                cases[23][1][2],
                bytes([6, 2, 1]) + addresses["multisig"])
            self.assertEqual(cases[26][1][2],
                             bytes([6, 3, 0]))
            self.assertEqual(
                cases[8][1][2],
                bytes([4]) + struct.pack("<Q", 400000))
            self.assertEqual(
                cases[27][1][2],
                bytes([8]) + struct.pack("<Q", 53086))
            self.assertEqual(cases[29][1][2], bytes([9]))
            # The unsigned-multisig shape lists the
            # multisig account itself unsigned among the
            # signer accounts, beside one member.
            self.assertEqual(
                cases[3][1][1],
                [(addresses["src"], False, True),
                 (addresses["multisig"], False, False),
                 (addresses["multisig"], False, False),
                 (addresses["member_a"], True, False)])
            # The single-key clear lists the holder as a
            # signing authority with no signer accounts.
            self.assertEqual(
                cases[20][1][1],
                [(addresses["src"], False, True),
                 (addresses["holder"], True, False)])

    def test_multisig_clear_owner_layout(self):
        addresses = self._multisig_clear_owner_addresses()
        pubkeys = {
            role: addresses[role] for role in (
                "multisig", "mint", "holder", "delegate",
                "close_key")}
        for program_id in (behavior.TOKEN_PROGRAM_ID,
                           behavior.TOKEN_2022_PROGRAM_ID):
            cases = test_validator \
                .multisig_clear_owner_cases(
                    addresses, program_id)
            before = test_validator.clear_owner_src_bytes(
                cases[0][5], pubkeys)
            # After the delegate and close authority
            # clear (case 26), before the close.
            cleared = test_validator.clear_owner_src_bytes(
                cases[26][5], pubkeys)
            self.assertEqual(len(before), 165)
            self.assertEqual(len(cleared), 165)
            # The owner slot holds the multisig before
            # and after every refused clear.
            self.assertEqual(before[32:64],
                             addresses["multisig"])
            self.assertEqual(cleared[32:64],
                             addresses["multisig"])
            # Cleared COption tags are zero; the stale
            # pubkey slots (delegate at 76, close
            # authority at 133) keep the cleared pubkey
            # under SPL Token and are zeroed under
            # Token-2022.
            self.assertEqual(cleared[72:76], bytes(4))
            self.assertEqual(cleared[129:133], bytes(4))
            is_spl = program_id == behavior.TOKEN_PROGRAM_ID
            self.assertEqual(
                cleared[76:108],
                addresses["delegate"] if is_spl
                else bytes(32))
            self.assertEqual(
                cleared[133:165],
                addresses["close_key"] if is_spl
                else bytes(32))
            decoded = behavior.decode_account(cleared)
            self.assertEqual(
                decoded["owner"],
                chain.b58encode(addresses["multisig"]))
            self.assertIsNone(decoded["delegate"])
            self.assertIsNone(decoded["close_authority"])
            # Closed is absence, not zeroed bytes.
            self.assertIsNone(
                test_validator.clear_owner_src_bytes(
                    cases[-1][5], pubkeys))

    def _multisig_clear_owner_leg(self, program_id):
        cases = test_validator.multisig_clear_owner_cases(
            self._multisig_clear_owner_addresses(),
            program_id)
        missing = "MissingRequiredSignature"
        kinds = (
            [missing] * 4 + ["Custom"] * 3
            + [None] * 4 + ["Custom", None, "Custom", None]
            + ["Custom", "Custom", None, "Custom", None]
            + ["Custom", "Custom", None, None, "Custom"]
            + ["Custom", None, None, None, None])
        codes = (
            [None] * 4 + [4, 12, 12] + [None] * 4
            + [12, None, 4, None] + [17, 17, None, 12, None]
            + [12, 4, None, None, 12]
            + [4, None, None, None, None])
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id": program_id,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "mint_len": 82,
            "account_len": 165,
            "src": "src", "dst": "dst",
            "src_owner_before": "multisig",
            "src_owner_after": None,
            "owner_never_cleared": True,
            "dst_owner": "holder",
            "holder_account": "holder",
            "delegate_account": "delegate",
            "close_authority_account": "close-key",
            "freeze_authority_account": "freeze-key",
            "rent_destination": "rent-destination",
            "clear_owner_error_code": 12,
            "refusal_amount": 111111,
            "transfer_amount": 123457,
            "approved_amount": 400000,
            "delegate_transfer_amount": 100001,
            "holder_transfer_amount": 23456,
            "burn_amount": 53086,
            "drain_amount": 700000,
            "src_amount_before": 1000000,
            "dst_amount_before": 7,
            "supply_after": 946921,
            "src_amount_after": 0,
            "dst_amount_after": 946921,
            "src_state_after": 1,
            "src_closed": True, "src_decoded": None,
            "src_lamports_before_close": 754475,
            "rent_destination_lamports_before": 0,
            "rent_destination_lamports_after": 754475,
            "rent_destination_lamports_delta": 754475,
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "model": model}
                for (label, _ix, ok, _r, signers, model),
                kind, code in zip(
                    cases, kinds, codes, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(5)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mint_decoded": {
                "supply": 946921, "decimals": 6,
                "mint_authority": "multisig",
                "freeze_authority": "freeze-key"},
            "dst_decoded": {
                "amount": 946921, "owner": "holder",
                "state": 1}}

    def test_multisig_clear_owner_gate(self):
        gate = test_validator._multisig_clear_owner_leg_ok
        for program_id in (behavior.TOKEN_PROGRAM_ID,
                           behavior.TOKEN_2022_PROGRAM_ID):
            leg = self._multisig_clear_owner_leg(program_id)
            self.assertTrue(gate(leg, program_id))
            # The other program's shape does not pass:
            # the stale slots differ by program.
            other = (behavior.TOKEN_2022_PROGRAM_ID
                     if program_id
                     == behavior.TOKEN_PROGRAM_ID
                     else behavior.TOKEN_PROGRAM_ID)
            self.assertFalse(gate(leg, other))
            self.assertFalse(gate(
                {**leg, "supply_after": 946922}, program_id))
            self.assertFalse(gate(
                {**leg, "owner_never_cleared": False},
                program_id))
            self.assertFalse(gate(
                {**leg, "clear_owner_error_code": 4},
                program_id))
            self.assertFalse(gate(
                {**leg, "src_closed": False}, program_id))

    def test_multisig_clear_owner_mutations(self):
        gate = test_validator._multisig_clear_owner_leg_ok
        leg = self._multisig_clear_owner_leg(
            behavior.TOKEN_2022_PROGRAM_ID)
        program_id = behavior.TOKEN_2022_PROGRAM_ID
        # A clear succeeding at threshold, above
        # threshold, with delegate and close authority
        # preset, while frozen, after thaw, in the
        # single-key form, or after rotating back each
        # fails; so does the owner clearing the close
        # authority.
        for index in (5, 6, 11, 15, 18, 20, 24, 25):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]},
                program_id))
        # The none refusal reading as an authority or
        # frozen refusal (wrong code), a refusal that
        # moved state, or a stale slot appearing under
        # Token-2022 each fail.
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "error_code": 4}
                if i == 5 else case
                for i, case in enumerate(leg["cases"])]},
            program_id))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 5 else case
                for i, case in enumerate(leg["cases"])]},
            program_id))
        self.assertFalse(gate(
            {**leg, "bytes_match": {"src": False}},
            program_id))

    def _multisig_clear_freeze_close_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "mint_key",
                 "multisig", "mint", "src", "dst",
                 "rent_destination")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=241)}

    def test_multisig_clear_freeze_close_shapes(self):
        addresses = \
            self._multisig_clear_freeze_close_addresses()
        for program_id, stale in (
                (behavior.TOKEN_PROGRAM_ID, True),
                (behavior.TOKEN_2022_PROGRAM_ID, False)):
            cases = test_validator \
                .multisig_clear_freeze_close_cases(
                    addresses, program_id)
            self.assertEqual(len(cases), 31)
            self.assertEqual(
                sum(ok for _l, _ix, ok, _r, _s, _m in cases),
                12)
            # Every instruction targets the leg's program.
            self.assertTrue(all(
                ix[0] == chain.b58decode(program_id)
                for _l, ix, _ok, _r, _s, _m in cases))
            # Refusals leave the model untouched.
            for (_l, _ix, ok, _r, _s, model), prev in zip(
                    cases[1:], cases, strict=False):
                if not ok:
                    self.assertEqual(model, prev[5])
            # The freeze authority clears at case 13 and
            # never returns; the close authority is set,
            # cleared, re-set, and cleared again.
            self.assertEqual(
                [cases[i][5]["freeze_authority"]
                 for i in (0, 12, 13, 17, 30)],
                ["multisig", "multisig", None, None, None])
            self.assertEqual(
                [cases[i][5]["close_authority"]
                 for i in (17, 18, 23, 24, 25, 26, 30)],
                [None, "multisig", "multisig", None,
                 "multisig", None, None])
            final = cases[-1][5]
            self.assertEqual(final["supply"], 123464)
            self.assertEqual(final["src_amount"], 0)
            self.assertEqual(final["dst_amount"], 123464)
            self.assertEqual(final["src_state"], 1)
            self.assertEqual(final["dst_state"], 2)
            self.assertTrue(final["src_closed"])
            self.assertEqual(
                final["freeze_authority_stale"],
                "multisig" if stale else None)
            self.assertEqual(
                final["close_authority_stale"],
                "multisig" if stale else None)
            # SetAuthority type 1 to none is [6, 1, 0] on
            # the mint and type 3 to none is [6, 3, 0] on
            # the source; setting is [6, type, 1] plus
            # the pubkey; freeze/thaw/mint/burn/close
            # keep their discriminants.
            for index in (8, 13, 17):
                self.assertEqual(cases[index][1][2],
                                 bytes([6, 1, 0]))
            self.assertEqual(
                cases[16][1][2],
                bytes([6, 1, 1]) + addresses["holder"])
            for index in (19, 24, 26):
                self.assertEqual(cases[index][1][2],
                                 bytes([6, 3, 0]))
            for index in (18, 25):
                self.assertEqual(
                    cases[index][1][2],
                    bytes([6, 3, 1])
                    + addresses["multisig"])
            self.assertEqual(cases[1][1][2], bytes([10]))
            self.assertEqual(cases[4][1][2], bytes([11]))
            self.assertEqual(
                cases[27][1][2],
                bytes([7]) + struct.pack("<Q", 40000))
            self.assertEqual(
                cases[28][1][2],
                bytes([8]) + struct.pack("<Q", 916543))
            self.assertEqual(cases[30][1][2], bytes([9]))
            # The unsigned-multisig shapes list the
            # multisig account itself unsigned among the
            # signer accounts, beside one member, on
            # the mint for type 1 and the source for
            # type 3.
            self.assertEqual(
                cases[11][1][1],
                [(addresses["mint"], False, True),
                 (addresses["multisig"], False, False),
                 (addresses["multisig"], False, False),
                 (addresses["member_a"], True, False)])
            self.assertEqual(
                cases[22][1][1],
                [(addresses["src"], False, True),
                 (addresses["multisig"], False, False),
                 (addresses["multisig"], False, False),
                 (addresses["member_a"], True, False)])
            # The holder setting the close authority
            # signs as the authority with no signer
            # accounts; the wrong-authority clears list
            # the holder unsigned beside two members.
            self.assertEqual(
                cases[18][1][1],
                [(addresses["src"], False, True),
                 (addresses["holder"], True, False)])
            self.assertEqual(
                cases[23][1][1][1],
                (addresses["holder"], False, False))

    def test_multisig_clear_freeze_close_layout(self):
        addresses = \
            self._multisig_clear_freeze_close_addresses()
        pubkeys = {
            role: addresses[role] for role in (
                "multisig", "mint", "holder", "mint_key")}
        for program_id in (behavior.TOKEN_PROGRAM_ID,
                           behavior.TOKEN_2022_PROGRAM_ID):
            cases = test_validator \
                .multisig_clear_freeze_close_cases(
                    addresses, program_id)
            is_spl = program_id == behavior.TOKEN_PROGRAM_ID
            # Mint before and after the freeze clear
            # (case 13): the freeze COption tag at 46
            # zeroes and the slot at 50 keeps the
            # cleared multisig under SPL Token and is
            # zeroed under Token-2022; the mint
            # authority slot never moves.
            mint_before = test_validator \
                .clear_freeze_close_mint_bytes(
                    cases[0][5], pubkeys)
            mint_cleared = test_validator \
                .clear_freeze_close_mint_bytes(
                    cases[13][5], pubkeys)
            self.assertEqual(len(mint_before), 82)
            self.assertEqual(len(mint_cleared), 82)
            self.assertEqual(mint_before[4:36],
                             addresses["mint_key"])
            self.assertEqual(mint_cleared[4:36],
                             addresses["mint_key"])
            self.assertEqual(mint_cleared[46:50], bytes(4))
            self.assertEqual(
                mint_cleared[50:82],
                addresses["multisig"] if is_spl
                else bytes(32))
            decoded_mint = behavior.decode_mint(mint_cleared)
            self.assertEqual(
                decoded_mint["mint_authority"],
                chain.b58encode(addresses["mint_key"]))
            self.assertIsNone(decoded_mint["freeze_authority"])
            # Source after the close clear (case 24),
            # the re-set (25), and the second clear
            # (26): the close COption tag at 129 and
            # the slot at 133 follow the same stale
            # rule, and the re-set restores the slot.
            src_cleared = test_validator \
                .clear_freeze_close_src_bytes(
                    cases[24][5], pubkeys)
            src_reset = test_validator \
                .clear_freeze_close_src_bytes(
                    cases[25][5], pubkeys)
            src_recleared = test_validator \
                .clear_freeze_close_src_bytes(
                    cases[26][5], pubkeys)
            self.assertEqual(len(src_cleared), 165)
            self.assertEqual(src_cleared[129:133], bytes(4))
            self.assertEqual(
                src_cleared[133:165],
                addresses["multisig"] if is_spl
                else bytes(32))
            self.assertEqual(
                src_reset[133:165], addresses["multisig"])
            self.assertEqual(src_recleared, src_cleared)
            decoded_src = behavior.decode_account(src_cleared)
            self.assertEqual(
                decoded_src["owner"],
                chain.b58encode(addresses["holder"]))
            self.assertIsNone(decoded_src["close_authority"])
            # Closed is absence, not zeroed bytes.
            self.assertIsNone(
                test_validator.clear_freeze_close_src_bytes(
                    cases[-1][5], pubkeys))

    def _multisig_clear_freeze_close_leg(self, program_id):
        cases = test_validator \
            .multisig_clear_freeze_close_cases(
                self._multisig_clear_freeze_close_addresses(),
                program_id)
        missing = "MissingRequiredSignature"
        kinds = (
            [missing, None, "Custom", missing, None, None,
             None, "Custom"]
            + [missing] * 4 + ["Custom", None]
            + ["Custom"] * 4 + [None] + [missing] * 4
            + ["Custom", None, None, None, None, None,
               "Custom", None])
        codes = (
            [None, None, 17, None, None, None, None, 17]
            + [None] * 4 + [4, None] + [16] * 4 + [None]
            + [None] * 4
            + [4, None, None, None, None, None, 4, None])
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id": program_id,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "mint_len": 82,
            "account_len": 165,
            "src": "src", "dst": "dst",
            "src_owner": "holder", "dst_owner": "holder",
            "holder_account": "holder",
            "mint_authority_account": "mint-key",
            "freeze_authority_before": "multisig",
            "freeze_authority_after": None,
            "close_authority_set_to": "multisig",
            "close_authority_after": None,
            "rent_destination": "rent-destination",
            "mint_cannot_freeze_error_code": 16,
            "refusal_amount": 111111,
            "transfer_amount": 123457,
            "mint_amount_after_clears": 40000,
            "burn_amount": 916543,
            "src_amount_before": 1000000,
            "dst_amount_before": 7,
            "supply_after": 123464,
            "src_amount_after": 0,
            "dst_amount_after": 123464,
            "src_state_after": 1, "dst_state_after": 2,
            "src_closed": True, "src_decoded": None,
            "src_lamports_before_close": 754475,
            "rent_destination_lamports_before": 0,
            "rent_destination_lamports_after": 754475,
            "rent_destination_lamports_delta": 754475,
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "model": model}
                for (label, _ix, ok, _r, signers, model),
                kind, code in zip(
                    cases, kinds, codes, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(5)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mint_decoded": {
                "supply": 123464, "decimals": 6,
                "mint_authority": "mint-key",
                "freeze_authority": None},
            "dst_decoded": {
                "amount": 123464, "owner": "holder",
                "state": 2, "close_authority": None}}

    def test_multisig_clear_freeze_close_gate(self):
        gate = test_validator \
            ._multisig_clear_freeze_close_leg_ok
        for program_id in (behavior.TOKEN_PROGRAM_ID,
                           behavior.TOKEN_2022_PROGRAM_ID):
            leg = self._multisig_clear_freeze_close_leg(
                program_id)
            self.assertTrue(gate(leg, program_id))
            # The other program's shape does not pass:
            # the stale slots differ by program.
            other = (behavior.TOKEN_2022_PROGRAM_ID
                     if program_id
                     == behavior.TOKEN_PROGRAM_ID
                     else behavior.TOKEN_PROGRAM_ID)
            self.assertFalse(gate(leg, other))
            self.assertFalse(gate(
                {**leg, "supply_after": 123465}, program_id))
            self.assertFalse(gate(
                {**leg, "dst_state_after": 1}, program_id))
            self.assertFalse(gate(
                {**leg, "mint_cannot_freeze_error_code": 4},
                program_id))
            self.assertFalse(gate(
                {**leg, "src_closed": False}, program_id))

    def test_multisig_clear_freeze_close_mutations(self):
        gate = test_validator \
            ._multisig_clear_freeze_close_leg_ok
        leg = self._multisig_clear_freeze_close_leg(
            behavior.TOKEN_2022_PROGRAM_ID)
        program_id = behavior.TOKEN_2022_PROGRAM_ID
        # A clear succeeding below threshold or by the
        # wrong authority, a freeze/thaw/re-set/re-clear
        # succeeding after the freeze clear, or the
        # former close multisig closing each fails.
        for index in (8, 12, 14, 15, 16, 17, 19, 23, 29):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]},
                program_id))
        # The terminal freeze refusal reading as an
        # authority refusal (wrong code), a refusal
        # that moved state, or a stale slot appearing
        # under Token-2022 each fail.
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "error_code": 4}
                if i == 14 else case
                for i, case in enumerate(leg["cases"])]},
            program_id))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 8 else case
                for i, case in enumerate(leg["cases"])]},
            program_id))
        self.assertFalse(gate(
            {**leg, "bytes_match": {"mint": False}},
            program_id))

    def _multisig_pausable_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "mint_key",
                 "freeze_key", "delegate", "new_pause_key",
                 "multisig", "mint", "src", "dst", "spare")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=201)}

    def test_multisig_pausable_shapes(self):
        addresses = self._multisig_pausable_addresses()
        cases = test_validator.multisig_pausable_cases(
            addresses)
        self.assertEqual(len(cases), 38)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m in cases),
            16)
        # Every instruction targets Token-2022.
        self.assertTrue(all(
            ix[0] == chain.b58decode(
                behavior.TOKEN_2022_PROGRAM_ID)
            for _l, ix, _ok, _r, _s, _m in cases))
        # Refusals leave the model untouched.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        # The mint pauses at case 8, resumes at 23,
        # pauses again under the rotated key at 31, and
        # ends paused with the authority cleared at 32.
        self.assertEqual(
            [cases[i][5]["paused"]
             for i in (0, 8, 22, 23, 30, 31, 37)],
            [False, True, True, False, False, True, True])
        self.assertEqual(
            [cases[i][5]["pause_authority"]
             for i in (0, 28, 29, 31, 32, 37)],
            ["multisig", "multisig", "new_pause_key",
             "new_pause_key", None, None])
        final = cases[-1][5]
        self.assertEqual(final["supply"], 583464)
        self.assertEqual(final["src_amount"], 359997)
        self.assertEqual(final["dst_amount"], 223467)
        self.assertEqual(final["dst_state"], 1)
        self.assertIsNone(final["delegate"])
        self.assertEqual(final["delegated_amount"], 0)
        self.assertTrue(final["spare_closed"])
        # Pause is [44, 1], Resume [44, 2], the unknown
        # sub-discriminant [44, 3], and rotating or
        # clearing the pause authority is SetAuthority
        # type 16.
        for index in (2, 8, 9, 30, 31):
            self.assertEqual(cases[index][1][2],
                             bytes([44, 1]))
        for index in (21, 23, 24, 33):
            self.assertEqual(cases[index][1][2],
                             bytes([44, 2]))
        self.assertEqual(cases[7][1][2], bytes([44, 3]))
        self.assertEqual(
            cases[29][1][2],
            bytes([6, 16, 1]) + addresses["new_pause_key"])
        self.assertEqual(cases[32][1][2], bytes([6, 16, 0]))
        self.assertEqual(
            cases[34][1][2],
            bytes([6, 16, 1]) + addresses["multisig"])
        # The unsigned-multisig pause lists the
        # multisig account itself unsigned among the
        # signer accounts, beside one member.
        self.assertEqual(
            cases[5][1][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False)])
        # The new pause key pauses and clears signing
        # as the authority with no signer accounts.
        for index in (31, 32):
            self.assertEqual(
                cases[index][1][1][1],
                (addresses["new_pause_key"], True, False))
            self.assertEqual(len(cases[index][1][1]), 2)

    def test_multisig_pausable_layout(self):
        addresses = self._multisig_pausable_addresses()
        pubkeys = {
            role: addresses[role] for role in (
                "multisig", "mint", "holder", "mint_key",
                "freeze_key", "delegate", "new_pause_key")}
        cases = test_validator.multisig_pausable_cases(
            addresses)
        # Mint before the pause (case 0), paused under
        # the multisig (8), rotated and paused under
        # the new key (31), and cleared while paused
        # (32): 203 bytes, zero padding from the end of
        # the base mint to the account-type byte at
        # 165, then the Pausable TLV (type 26, length
        # 33), the authority slot, and the flag.
        mint_before = test_validator.pausable_mint_bytes(
            cases[0][5], pubkeys)
        mint_paused = test_validator.pausable_mint_bytes(
            cases[8][5], pubkeys)
        mint_rotated = test_validator.pausable_mint_bytes(
            cases[31][5], pubkeys)
        mint_cleared = test_validator.pausable_mint_bytes(
            cases[32][5], pubkeys)
        for mint_bytes in (mint_before, mint_paused,
                           mint_rotated, mint_cleared):
            self.assertEqual(len(mint_bytes), 203)
            self.assertEqual(mint_bytes[82:165], bytes(83))
            self.assertEqual(mint_bytes[165], 1)
            self.assertEqual(
                mint_bytes[166:170],
                struct.pack("<HH", 26, 33))
        self.assertEqual(mint_before[170:202],
                         addresses["multisig"])
        self.assertEqual(mint_before[202], 0)
        self.assertEqual(mint_paused[170:202],
                         addresses["multisig"])
        self.assertEqual(mint_paused[202], 1)
        self.assertEqual(mint_rotated[170:202],
                         addresses["new_pause_key"])
        self.assertEqual(mint_rotated[202], 1)
        self.assertEqual(mint_cleared[170:202], bytes(32))
        self.assertEqual(mint_cleared[202], 1)
        decoded_mint = behavior.decode_mint(mint_cleared)
        self.assertEqual(
            decoded_mint["mint_authority"],
            chain.b58encode(addresses["mint_key"]))
        self.assertEqual(
            decoded_mint["freeze_authority"],
            chain.b58encode(addresses["freeze_key"]))
        # Accounts are 170 bytes with the zero-length
        # PausableAccount TLV (type 27) after the
        # account-type byte; the delegate slot fills
        # while approved (case 15) and zeroes on revoke
        # (17) under Token-2022.
        src_approved = test_validator \
            .pausable_account_bytes(
                addresses["mint"], addresses["holder"],
                cases[15][5]["src_amount"], 1,
                delegate=addresses["delegate"],
                delegated_amount=50000)
        src_revoked = test_validator \
            .pausable_account_bytes(
                addresses["mint"], addresses["holder"],
                cases[17][5]["src_amount"], 1)
        for account_bytes in (src_approved, src_revoked):
            self.assertEqual(len(account_bytes), 170)
            self.assertEqual(account_bytes[165], 2)
            self.assertEqual(
                account_bytes[166:170],
                struct.pack("<HH", 27, 0))
        decoded_src = behavior.decode_account(src_approved)
        self.assertEqual(
            decoded_src["delegate"],
            chain.b58encode(addresses["delegate"]))
        self.assertEqual(decoded_src["delegated_amount"],
                         50000)
        self.assertIsNone(
            behavior.decode_account(src_revoked)["delegate"])
        # InitializePausable is [44, 0] plus the
        # authority on the mint alone.
        init = test_validator \
            .initialize_pausable_instruction(
                addresses["mint"], addresses["multisig"])
        self.assertEqual(
            init[1], [(addresses["mint"], False, True)])
        self.assertEqual(
            init[2], bytes([44, 0]) + addresses["multisig"])

    def _multisig_pausable_leg(self):
        cases = test_validator.multisig_pausable_cases(
            self._multisig_pausable_addresses())
        missing = "MissingRequiredSignature"
        kinds = (
            ["Custom", None] + [missing] * 4
            + ["Custom", "Custom", None, None]
            + ["Custom"] * 5 + [None, "Custom"]
            + [None] * 4 + [missing, "Custom"]
            + [None] * 5 + [missing, None, "Custom"]
            + [None, None] + ["Custom"] * 5)
        codes = (
            [31, None] + [None] * 4 + [4, 12, None, None]
            + [67, 31, 67, 67, 67, None, 67]
            + [None] * 4 + [None, 4] + [None] * 5
            + [None, None, 4, None, None]
            + [15, 15, 67, 67, 67])
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "mint_len": 203,
            "account_len": 170,
            "src": "src", "dst": "dst", "spare": "spare",
            "src_owner": "holder", "dst_owner": "holder",
            "holder_account": "holder",
            "mint_authority_account": "mint-key",
            "freeze_authority_account": "freeze-key",
            "pause_authority_before": "multisig",
            "pause_authority_rotated_to": "new-pause-key",
            "pause_authority_after": None,
            "paused_after": True,
            "mint_paused_error_code": 67,
            "mint_required_error_code": 31,
            "refusal_amount": 111111,
            "transfer_amount": 123457,
            "approved_amount": 50000,
            "after_resume_transfer_amount": 100003,
            "mint_amount": 40000,
            "burn_amount": 456543,
            "src_amount_before": 1000000,
            "dst_amount_before": 7,
            "supply_after": 583464,
            "src_amount_after": 359997,
            "dst_amount_after": 223467,
            "dst_state_after": 1,
            "spare_closed": True,
            "spare_lamports_before_close": 2039280,
            "holder_lamports_before": 0,
            "holder_lamports_after": 2039280,
            "holder_lamports_delta": 2039280,
            "mint_tail_hex":
                "011a002100" + "00" * 32 + "01",
            "src_tail_hex": "021b000000",
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "model": model}
                for (label, _ix, ok, _r, signers, model),
                kind, code in zip(
                    cases, kinds, codes, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(6)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mint_decoded": {
                "supply": 583464, "decimals": 6,
                "mint_authority": "mint-key",
                "freeze_authority": "freeze-key"},
            "src_decoded": {
                "amount": 359997, "owner": "holder",
                "state": 1, "close_authority": None},
            "dst_decoded": {
                "amount": 223467, "owner": "holder",
                "state": 1, "close_authority": None}}

    def test_multisig_pausable_gate(self):
        gate = test_validator._multisig_pausable_leg_ok
        leg = self._multisig_pausable_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "paused_after": False}))
        self.assertFalse(gate(
            {**leg, "pause_authority_after": "multisig"}))
        self.assertFalse(gate(
            {**leg, "supply_after": 583465}))
        self.assertFalse(gate(
            {**leg, "mint_paused_error_code": 31}))
        self.assertFalse(gate(
            {**leg, "mint_len": 120}))
        self.assertFalse(gate(
            {**leg, "spare_closed": False}))

    def test_multisig_pausable_mutations(self):
        gate = test_validator._multisig_pausable_leg_ok
        leg = self._multisig_pausable_leg()
        # A pause or resume succeeding below threshold
        # or by the wrong authority, movement succeeding
        # while paused or after the clear, resuming or
        # rotating after the clear, or the plain
        # transfer succeeding each fails.
        for index in (0, 2, 6, 10, 12, 16, 21, 30, 33,
                      34, 35):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The paused refusal reading as the
        # missing-mint refusal (wrong code), a refusal
        # that moved state, or a cleared authority slot
        # keeping the old key in the tail each fail.
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "error_code": 31}
                if i == 10 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 10 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "mint_tail_hex":
                "011a002100" + "11" * 32 + "01"}))

    def _multisig_pausable_transfer_fee_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "mint_key",
                 "multisig", "mint", "src", "dst",
                 "fee_dst")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=241)}

    def test_multisig_pausable_transfer_fee_shapes(self):
        addresses = \
            self._multisig_pausable_transfer_fee_addresses()
        cases = test_validator \
            .multisig_pausable_transfer_fee_cases(
                addresses, 7)
        self.assertEqual(len(cases), 33)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m in cases),
            14)
        # Every instruction targets Token-2022.
        self.assertTrue(all(
            ix[0] == chain.b58decode(
                behavior.TOKEN_2022_PROGRAM_ID)
            for _l, ix, _ok, _r, _s, _m in cases))
        # Refusals leave the model untouched.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        # The mint pauses at case 8, resumes at 23,
        # pauses again at 28, and ends unpaused; the
        # fee set while paused (20) is stamped two
        # epochs out and never replaces the older fee
        # in the model.
        self.assertEqual(
            [cases[i][5]["paused"]
             for i in (0, 8, 22, 23, 27, 28, 32)],
            [False, True, True, False, False, True,
             False])
        self.assertEqual(cases[19][5]["newer"],
                         (7, 4000, 250))
        self.assertEqual(cases[20][5]["newer"],
                         (9, 9000, 500))
        self.assertEqual(cases[32][5]["newer"],
                         (9, 9000, 500))
        # Withheld fees move only on the capped
        # transfer (2), the harvest (16), the
        # after-resume transfer (24), the direct
        # withdrawal (30), and the final transfer (32).
        self.assertEqual(
            [cases[i][5]["dst_withheld"]
             for i in (0, 2, 15, 16, 23, 24, 29, 30, 32)],
            [0, 4000, 4000, 0, 0, 1000, 1000, 0, 251])
        self.assertEqual(
            [cases[i][5]["mint_withheld"]
             for i in (15, 16, 17, 18, 32)],
            [0, 4000, 4000, 0, 0])
        final = cases[-1][5]
        self.assertEqual(final["supply"], 990020)
        self.assertEqual(final["src_amount"], 739997)
        self.assertEqual(final["dst_amount"], 244759)
        self.assertEqual(final["fee_dst_amount"], 5013)
        # Pause is [44, 1] and Resume [44, 2]; the
        # with-fee form is [26, 1] plus amount,
        # decimals, and the stated fee, so the wrong
        # fee before the pause (1) and while paused
        # (12) differ from the correct fee (11) only
        # in the stated fee bytes.
        for index in (8, 9, 28):
            self.assertEqual(cases[index][1][2],
                             bytes([44, 1]))
        for index in (23, 31):
            self.assertEqual(cases[index][1][2],
                             bytes([44, 2]))
        self.assertEqual(
            cases[11][1][2],
            bytes([26, 1]) + struct.pack("<Q", 100000)
            + bytes([behavior.DECIMALS])
            + struct.pack("<Q", 2500))
        self.assertEqual(
            cases[1][1][2], cases[12][1][2])
        self.assertEqual(
            cases[12][1][2],
            bytes([26, 1]) + struct.pack("<Q", 100000)
            + bytes([behavior.DECIMALS])
            + struct.pack("<Q", 3000))
        # SetTransferFee is [26, 5] plus basis points
        # and maximum fee; harvesting names no
        # authority account.
        self.assertEqual(
            cases[20][1][2],
            bytes([26, 5]) + struct.pack("<HQ", 500, 9000))
        self.assertEqual(cases[16][1][2], bytes([26, 4]))
        self.assertEqual(
            cases[16][1][1],
            [(addresses["mint"], False, True),
             (addresses["dst"], False, True)])
        # The unsigned-multisig pause lists the
        # multisig account itself unsigned among the
        # signer accounts, beside one member.
        self.assertEqual(
            cases[6][1][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False)])

    def test_multisig_pausable_transfer_fee_layout(self):
        addresses = \
            self._multisig_pausable_transfer_fee_addresses()
        cases = test_validator \
            .multisig_pausable_transfer_fee_cases(
                addresses, 7)
        # Mint before the pause (case 0), paused with
        # the capped fee harvested (16), the newer fee
        # set while paused (20), and final (32): 315
        # bytes, zero padding to the account-type byte
        # at 165, the TransferFeeConfig TLV (type 1,
        # length 108), then the Pausable TLV (type 26,
        # length 33) naming the multisig.
        def mint_bytes(index):
            return test_validator \
                .pausable_transfer_fee_mint_bytes(
                    addresses["mint_key"],
                    addresses["multisig"], 7,
                    cases[index][5])

        for index in (0, 16, 20, 32):
            data = mint_bytes(index)
            self.assertEqual(len(data), 315)
            self.assertEqual(data[82:165], bytes(83))
            self.assertEqual(data[165], 1)
            self.assertEqual(
                data[166:170], struct.pack("<HH", 1, 108))
            self.assertEqual(
                data[278:282], struct.pack("<HH", 26, 33))
            self.assertEqual(data[282:314],
                             addresses["multisig"])
        self.assertEqual(mint_bytes(0)[314], 0)
        self.assertEqual(mint_bytes(16)[314], 1)
        self.assertEqual(mint_bytes(32)[314], 0)
        decoded = test_validator \
            .pausable_transfer_fee_mint_decode(
                mint_bytes(32))
        self.assertEqual(decoded["config_authority"],
                         addresses["multisig"])
        self.assertEqual(decoded["withdraw_authority"],
                         addresses["multisig"])
        self.assertEqual(decoded["pause_authority"],
                         addresses["multisig"])
        self.assertEqual(decoded["withheld"], 0)
        self.assertEqual(decoded["older"], (7, 4000, 250))
        self.assertEqual(decoded["newer"], (9, 9000, 500))
        self.assertFalse(decoded["paused"])
        harvested = test_validator \
            .pausable_transfer_fee_mint_decode(
                mint_bytes(16))
        self.assertEqual(harvested["withheld"], 4000)
        self.assertTrue(harvested["paused"])
        # A swapped TLV order or a truncated mint does
        # not decode.
        data = bytearray(mint_bytes(32))
        data[166:168] = struct.pack("<H", 26)
        self.assertIsNone(test_validator
                          .pausable_transfer_fee_mint_decode(
                              bytes(data)))
        self.assertIsNone(test_validator
                          .pausable_transfer_fee_mint_decode(
                              mint_bytes(32)[:314]))
        decoded_mint = behavior.decode_mint(mint_bytes(32))
        self.assertEqual(
            decoded_mint["mint_authority"],
            chain.b58encode(addresses["mint_key"]))
        self.assertIsNone(decoded_mint["freeze_authority"])
        # Accounts are 182 bytes: account type 2, the
        # TransferFeeAmount TLV (type 2, length 8), then
        # the zero-length PausableAccount TLV (type 27).
        dst_final = test_validator \
            .pausable_transfer_fee_account_bytes(
                addresses["mint"], addresses["holder"],
                cases[32][5]["dst_amount"],
                cases[32][5]["dst_withheld"])
        self.assertEqual(len(dst_final), 182)
        self.assertEqual(dst_final[165], 2)
        self.assertEqual(
            dst_final[166:170], struct.pack("<HH", 2, 8))
        self.assertEqual(
            struct.unpack_from("<Q", dst_final, 170)[0],
            251)
        self.assertEqual(
            dst_final[178:182], struct.pack("<HH", 27, 0))
        self.assertEqual(
            dst_final[165:].hex(),
            "0202000800fb000000000000001b000000")

    def _multisig_pausable_transfer_fee_leg(self):
        cases = test_validator \
            .multisig_pausable_transfer_fee_cases(
                self._multisig_pausable_transfer_fee_addresses(),
                7)
        missing = "MissingRequiredSignature"
        kinds = (
            ["Custom", "Custom", None] + [missing] * 4
            + ["Custom", None, None] + ["Custom"] * 6
            + [None, missing, None, missing, None,
               missing, "Custom", None, None, "Custom"]
            + [None] * 3 + [missing, None, None, None])
        codes = (
            [31, 32, None] + [None] * 4
            + [4, None, None, 67, 67, 67, 31, 67, 67]
            + [None] * 5 + [None, 4, None, None, 32]
            + [None] * 7)
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "mint_len": 315,
            "account_len": 182,
            "src": "src", "dst": "dst",
            "fee_dst": "fee-dst",
            "src_owner": "holder", "dst_owner": "holder",
            "fee_dst_owner": "holder",
            "holder_account": "holder",
            "mint_authority_account": "mint-key",
            "pause_authority_account": "multisig",
            "config_authority_after": "multisig",
            "withdraw_authority_after": "multisig",
            "pause_authority_decoded": "multisig",
            "paused_after": False, "paused_decoded": False,
            "mint_paused_error_code": 67,
            "mint_required_error_code": 31,
            "fee_mismatch_error_code": 32,
            "fee_basis_points": 250, "fee_maximum": 4000,
            "fee_epoch": 7, "epoch_after": 7,
            "new_fee_basis_points": 500,
            "new_fee_maximum": 9000, "new_fee_epoch": 9,
            "older_fee_decoded": [7, 4000, 250],
            "newer_fee_decoded": [9, 9000, 500],
            "mint_withheld_decoded": 0,
            "refusal_amount": 111111,
            "capped_transfer_amount": 200000,
            "capped_fee": 4000,
            "with_fee_transfer_amount": 100000,
            "with_fee_fee": 2500,
            "with_fee_wrong_fee": 3000,
            "after_resume_transfer_amount": 40000,
            "after_resume_fee": 1000,
            "new_fee_stated": 2000,
            "mint_amount": 500, "burn_amount": 10500,
            "final_transfer_amount": 10003,
            "final_fee": 251,
            "src_amount_before": 1000000,
            "dst_amount_before": 7,
            "fee_dst_amount_before": 13,
            "supply_after": 990020,
            "src_amount_after": 739997,
            "src_withheld_after": 0,
            "dst_amount_after": 244759,
            "dst_withheld_after": 251,
            "fee_dst_amount_after": 5013,
            "fee_dst_withheld_after": 0,
            "mint_withheld_after": 0,
            "dst_tail_hex":
                "0202000800fb000000000000001b000000",
            "fee_dst_tail_hex":
                "020200080000000000000000001b000000",
            "src_tail_hex":
                "020200080000000000000000001b000000",
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "model": model}
                for (label, _ix, ok, _r, signers, model),
                kind, code in zip(
                    cases, kinds, codes, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(7)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mint_decoded": {
                "supply": 990020, "decimals": 6,
                "mint_authority": "mint-key",
                "freeze_authority": None},
            "src_decoded": {
                "amount": 739997, "owner": "holder",
                "state": 1, "close_authority": None},
            "dst_decoded": {
                "amount": 244759, "owner": "holder",
                "state": 1, "close_authority": None},
            "fee_dst_decoded": {
                "amount": 5013, "owner": "holder",
                "state": 1, "close_authority": None}}

    def test_multisig_pausable_transfer_fee_gate(self):
        gate = test_validator \
            ._multisig_pausable_transfer_fee_leg_ok
        leg = self._multisig_pausable_transfer_fee_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "paused_after": True}))
        self.assertFalse(gate(
            {**leg, "pause_authority_decoded": "holder"}))
        self.assertFalse(gate(
            {**leg, "supply_after": 990021}))
        self.assertFalse(gate(
            {**leg, "fee_mismatch_error_code": 67}))
        self.assertFalse(gate(
            {**leg, "mint_len": 203}))
        self.assertFalse(gate(
            {**leg, "newer_fee_decoded": [7, 9000, 500]}))
        self.assertFalse(gate(
            {**leg, "epoch_after": 8}))

    def test_multisig_pausable_transfer_fee_mutations(self):
        gate = test_validator \
            ._multisig_pausable_transfer_fee_leg_ok
        leg = self._multisig_pausable_transfer_fee_leg()
        # A pause or resume succeeding below threshold
        # or by the wrong authority, movement or
        # minting or burning succeeding while paused,
        # the plain or wrong-fee transfer succeeding,
        # or fee administration failing under the pause
        # each fails.
        for index in (0, 1, 3, 7, 10, 12, 13, 14, 15,
                      21, 25):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        for index in (16, 18, 20, 30):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 67}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The paused-plus-wrong-fee refusal reading as
        # the fee mismatch (Custom 32) instead of
        # paused (Custom 67), a refusal that moved
        # state, or the destination tail losing its
        # PausableAccount TLV each fail.
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "error_code": 32}
                if i == 12 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 12 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "dst_tail_hex":
                "0202000800fb00000000000000"}))

    def _multisig_memo_default_state_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "mint_key", "payer",
                 "multisig", "mint", "src", "dst", "late")
        addresses = {role: bytes([n]) * 32
                     for n, role in enumerate(roles,
                                              start=221)}
        addresses["late_rent"] = 2081040
        return addresses

    def test_multisig_memo_default_state_shapes(self):
        addresses = \
            self._multisig_memo_default_state_addresses()
        cases = test_validator \
            .multisig_memo_default_state_cases(addresses)
        self.assertEqual(len(cases), 45)
        self.assertEqual(
            sum(ok for _l, _ixs, ok, _r, _s, _m in cases),
            18)
        # Every instruction targets Token-2022, the
        # pinned Memo program (the preceding memo in
        # cases 12, 21, 36, and 38), or the system
        # program (creating the late account, case 31).
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        memo = chain.b58decode(memo_bridge.MEMO_PROGRAM_ID)
        system = chain.b58decode(
            test_validator.SYSTEM_PROGRAM)
        self.assertTrue(all(
            ix[0] in (token_2022, memo, system)
            for _l, ixs, _ok, _r, _s, _m in cases
            for ix in ixs))
        for index in (12, 21, 36, 38):
            self.assertEqual(cases[index][1][0][0], memo)
            self.assertEqual(cases[index][1][1][0],
                             token_2022)
        self.assertEqual(cases[31][1][0][0], system)
        self.assertEqual(cases[31][1][1][0], token_2022)
        # Refusals leave the model untouched.
        for (_l, _ixs, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        # The gate is written on the frozen destination
        # at case 5, the destination thaws at 19, the
        # default updates at 30, the late account is
        # created initialized at 31 and gated at 34,
        # and the destination gate disables while
        # re-frozen at 41.
        self.assertEqual(
            [cases[i][5]["memo_dst"]
             for i in (0, 4, 5, 40, 41, 44)],
            [None, None, True, True, False, False])
        self.assertEqual(
            [cases[i][5]["dst_state"]
             for i in (0, 18, 19, 37, 42)],
            [2, 2, 1, 2, 1])
        self.assertEqual(
            [cases[i][5]["default_state"]
             for i in (0, 29, 30, 44)],
            [2, 2, 1, 1])
        self.assertEqual(
            [cases[i][5]["late_exists"]
             for i in (30, 31)],
            [False, True])
        self.assertEqual(cases[31][5]["late_state"], 1)
        self.assertEqual(
            [cases[i][5]["memo_late"]
             for i in (31, 33, 34)],
            [None, None, True])
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1000500)
        self.assertEqual(final["src_amount"], 876537)
        self.assertEqual(final["dst_amount"], 93960)
        self.assertEqual(final["late_amount"], 30003)
        # Enable is [30, 0] and disable [30, 1] on the
        # account writable, the multisig owner unsigned,
        # then the member signer accounts; the unsigned
        # form lists the multisig itself unsigned among
        # the signer accounts beside one member.
        self.assertEqual(cases[5][1][0][2], bytes([30, 0]))
        self.assertEqual(
            cases[5][1][0][1],
            [(addresses["dst"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        self.assertEqual(
            cases[3][1][0][1],
            [(addresses["dst"], False, True),
             (addresses["multisig"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False)])
        self.assertEqual(cases[41][1][0][2], bytes([30, 1]))
        # Thaw is [11] and freeze [10], accounts the
        # token account writable, the mint, the freeze
        # authority unsigned, then the members;
        # UpdateDefaultAccountState is [28, 1, 1] on the
        # mint writable, the freeze authority, then the
        # members.
        self.assertEqual(cases[19][1][0][2], bytes([11]))
        self.assertEqual(cases[37][1][0][2], bytes([10]))
        self.assertEqual(
            cases[19][1][0][1],
            [(addresses["dst"], False, True),
             (addresses["mint"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_b"], True, False),
             (addresses["member_c"], True, False)])
        self.assertEqual(cases[30][1][0][2],
                         bytes([28, 1, 1]))
        self.assertEqual(
            cases[30][1][0][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_b"], True, False),
             (addresses["member_c"], True, False)])
        # The frozen no-memo and with-memo transfers
        # (11, 12) and the thawed no-memo transfer (20)
        # are the same checked transfer, so only the
        # account state and the preceding memo differ.
        self.assertEqual(cases[11][1][0], cases[12][1][1])
        self.assertEqual(cases[11][1][0], cases[20][1][0])
        self.assertEqual(
            cases[11][1][0][2],
            bytes([12]) + struct.pack("<Q", 111111)
            + bytes([behavior.DECIMALS]))
        # The late account is created at 171 bytes for
        # the modeled rent, owned by Token-2022, then
        # InitializeAccount3 names the multisig owner.
        self.assertEqual(
            cases[31][1][0][2],
            struct.pack("<IQQ", 0, 2081040, 171)
            + token_2022)
        self.assertEqual(
            cases[31][1][1][2],
            bytes([18]) + addresses["multisig"])

    def test_multisig_memo_default_state_layout(self):
        addresses = \
            self._multisig_memo_default_state_addresses()
        cases = test_validator \
            .multisig_memo_default_state_cases(addresses)
        # Mint before the update (case 0) and final
        # (44): 171 bytes, zero padding to the
        # account-type byte at 165, then the
        # DefaultAccountState TLV (type 6, length 1).
        def mint_bytes(index):
            model = cases[index][5]
            return test_validator \
                .memo_default_state_mint_bytes(
                    addresses["mint_key"],
                    addresses["multisig"],
                    model["supply"],
                    model["default_state"])

        for index in (0, 44):
            data = mint_bytes(index)
            self.assertEqual(len(data), 171)
            self.assertEqual(data[82:165], bytes(83))
            self.assertEqual(data[165], 1)
            self.assertEqual(
                data[166:170], struct.pack("<HH", 6, 1))
        self.assertEqual(mint_bytes(0)[170], 2)
        self.assertEqual(mint_bytes(44)[170], 1)
        self.assertEqual(
            test_validator
            .memo_default_state_mint_decode(mint_bytes(0)),
            {"default_state": 2})
        self.assertEqual(
            test_validator
            .memo_default_state_mint_decode(mint_bytes(44)),
            {"default_state": 1})
        # A swapped TLV type or a truncated mint does
        # not decode.
        data = bytearray(mint_bytes(44))
        data[166:168] = struct.pack("<H", 8)
        self.assertIsNone(test_validator
                          .memo_default_state_mint_decode(
                              bytes(data)))
        self.assertIsNone(test_validator
                          .memo_default_state_mint_decode(
                              mint_bytes(44)[:170]))
        decoded_mint = behavior.decode_mint(mint_bytes(44))
        self.assertEqual(
            decoded_mint["mint_authority"],
            chain.b58encode(addresses["mint_key"]))
        self.assertEqual(
            decoded_mint["freeze_authority"],
            chain.b58encode(addresses["multisig"]))
        # Accounts are 171 bytes: account type 2, then
        # zero padding before the first enable or the
        # MemoTransfer TLV (type 8, length 1) after it,
        # in the modeled base state.
        def account_bytes(amount, state, memo):
            return test_validator \
                .memo_default_state_account_bytes(
                    addresses["mint"],
                    addresses["multisig"], amount, state,
                    memo)

        before = account_bytes(0, 2, None)
        gated = account_bytes(0, 2, True)
        disabled = account_bytes(93960, 1, False)
        for data in (before, gated, disabled):
            self.assertEqual(len(data), 171)
            self.assertEqual(data[165], 2)
        self.assertEqual(before[165:].hex(),
                         "020000000000")
        self.assertEqual(gated[165:].hex(),
                         "020800010001")
        self.assertEqual(disabled[165:].hex(),
                         "020800010000")
        self.assertEqual(
            test_validator
            .memo_default_state_account_decode(before),
            {"memo": None})
        self.assertEqual(
            test_validator
            .memo_default_state_account_decode(gated),
            {"memo": True})
        self.assertEqual(
            test_validator
            .memo_default_state_account_decode(disabled),
            {"memo": False})
        data = bytearray(gated)
        data[166:168] = struct.pack("<H", 6)
        self.assertIsNone(test_validator
                          .memo_default_state_account_decode(
                              bytes(data)))

    def _multisig_memo_default_state_leg(self):
        cases = test_validator \
            .multisig_memo_default_state_cases(
                self._multisig_memo_default_state_addresses())
        missing = "MissingRequiredSignature"
        kinds = [
            missing, missing, missing, missing, "Custom", None, None,
            "Custom", missing, None, None, "Custom", "Custom",
            "Custom", missing, missing, missing, missing, "Custom",
            None, "Custom", None, None, missing, None, missing,
            missing, missing, missing, "Custom", None, None, None,
            missing, None, "Custom", None, None, "Custom", missing,
            missing, None, None, None, None]
        codes = [
            None, None, None, None, 4, None, None, 17, None, None,
            None, 17, 17, 17, None, None, None, None, 4, None, 36,
            None, None, None, None, None, None, None, None, 4, None,
            None, None, None, None, 36, None, None, 17, None, None,
            None, None, None, None]
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "memo_program_id": memo_bridge.MEMO_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "src": "src", "dst": "dst",
            "late": "late",
            "mint_len": 171, "account_len": 171,
            "src_owner": "holder", "dst_owner": "multisig",
            "late_owner": "multisig",
            "holder_account": "holder",
            "mint_authority_account": "mint-key",
            "freeze_authority_account": "multisig",
            "default_state_before": 2,
            "default_state_after": 1,
            "default_state_decoded": 1,
            "memo_dst_after": False,
            "memo_dst_decoded": False,
            "memo_late_after": True,
            "memo_late_decoded": True,
            "src_state_after": 1, "dst_state_after": 1,
            "late_state_after": 1,
            "frozen_error_code": 17, "memo_error_code": 36,
            "refusal_amount": 111111,
            "src_amount_before": 1000000,
            "in_with_memo_amount": 123457,
            "mint_to_amount": 500,
            "transfer_out_amount": 40000,
            "late_transfer_amount": 10000,
            "late_gated_amount": 20003,
            "after_disable_amount": 10003,
            "supply_after": 1000500,
            "src_amount_after": 876537,
            "dst_amount_after": 93960,
            "late_amount_after": 30003,
            "mint_tail_hex": "010600010001",
            "src_tail_hex": "020000000000",
            "dst_tail_hex": "020800010000",
            "late_tail_hex": "020800010001",
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "model": model}
                for (label, _ixs, ok, _r, signers, model),
                kind, code in zip(
                    cases, kinds, codes, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(7)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mint_decoded": {
                "supply": 1000500, "decimals": 6,
                "mint_authority": "mint-key",
                "freeze_authority": "multisig"},
            "src_decoded": {
                "amount": 876537, "owner": "holder",
                "state": 1, "close_authority": None},
            "dst_decoded": {
                "amount": 93960, "owner": "multisig",
                "state": 1, "close_authority": None},
            "late_decoded": {
                "amount": 30003, "owner": "multisig",
                "state": 1, "close_authority": None}}

    def test_multisig_memo_default_state_gate(self):
        gate = test_validator \
            ._multisig_memo_default_state_leg_ok
        leg = self._multisig_memo_default_state_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "default_state_after": 2}))
        self.assertFalse(gate(
            {**leg, "memo_late_after": False}))
        self.assertFalse(gate(
            {**leg, "supply_after": 1000501}))
        self.assertFalse(gate(
            {**leg, "frozen_error_code": 36}))
        self.assertFalse(gate(
            {**leg, "mint_len": 172}))
        self.assertFalse(gate(
            {**leg, "dst_tail_hex": "020800010001"}))

    def test_multisig_memo_default_state_mutations(self):
        gate = test_validator \
            ._multisig_memo_default_state_leg_ok
        leg = self._multisig_memo_default_state_leg()
        # Enabling, thawing, updating the default, or
        # disabling below threshold or by the wrong
        # authority, or a transfer into the frozen or
        # gated destination succeeding, each fails.
        for index in (0, 4, 11, 12, 13, 18, 20, 23, 25,
                      29, 35, 38, 39):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # Enabling on the frozen destination, thawing,
        # updating the default, creating the late
        # account initialized, or disabling while
        # frozen failing each fails.
        for index in (5, 19, 30, 31, 41):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 17}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The frozen no-memo refusal reading as the
        # memo gate (Custom 36) instead of frozen
        # (Custom 17), the thawed no-memo refusal
        # reading as frozen, or a refusal that moved
        # state each fail.
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "error_code": 36}
                if i == 11 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "error_code": 17}
                if i == 20 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 11 else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_pausable_authority_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "member_d", "member_e", "member_f",
                 "mallory", "holder", "mint_key",
                 "freeze_key", "multisig", "new_multisig",
                 "mint", "src", "dst")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=241)}

    def test_multisig_pausable_authority_shapes(self):
        addresses = \
            self._multisig_pausable_authority_addresses()
        cases = test_validator \
            .multisig_pausable_authority_cases(addresses)
        self.assertEqual(len(cases), 37)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m in cases),
            12)
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        self.assertTrue(all(
            ix[0] == token_2022
            for _l, ix, _ok, _r, _s, _m in cases))
        # Refusals leave the model untouched.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        # The mint pauses at case 1, is still paused
        # after rotating at 8 and rotating back at 20,
        # resumes under each authority at 16 and 22,
        # and ends unpaused after the clear at 28.
        self.assertEqual(
            [cases[i][5]["paused"]
             for i in (0, 1, 8, 16, 19, 20, 22, 28, 36)],
            [False, True, True, False, True, True,
             False, False, False])
        self.assertEqual(
            [cases[i][5]["pause_authority"]
             for i in (0, 7, 8, 19, 20, 27, 28, 36)],
            ["multisig", "multisig", "new_multisig",
             "new_multisig", "multisig", "multisig",
             None, None])
        final = cases[-1][5]
        self.assertEqual(final["supply"], 959353)
        self.assertEqual(final["src_amount"], 809339)
        self.assertEqual(final["dst_amount"], 150014)
        # Pause is [44, 1] and Resume [44, 2] on the
        # mint writable, the pause authority unsigned,
        # then the member signer accounts; the resume
        # by the former members names the new multisig
        # as authority with the old members signing.
        self.assertEqual(cases[1][1][2], bytes([44, 1]))
        self.assertEqual(cases[16][1][2], bytes([44, 2]))
        self.assertEqual(
            cases[16][1][1],
            [(addresses["mint"], False, True),
             (addresses["new_multisig"], False, False),
             (addresses["member_d"], True, False),
             (addresses["member_e"], True, False)])
        self.assertEqual(
            cases[15][1][1],
            [(addresses["mint"], False, True),
             (addresses["new_multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        # Rotating is SetAuthority type 16 naming the
        # new authority; clearing is the same type with
        # the COption tag alone. The unsigned form
        # lists the multisig itself unsigned among the
        # signer accounts beside one member.
        self.assertEqual(
            cases[8][1][2],
            bytes([6, 16, 1]) + addresses["new_multisig"])
        self.assertEqual(
            cases[8][1][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_c"], True, False)])
        self.assertEqual(cases[28][1][2], bytes([6, 16, 0]))
        self.assertEqual(
            cases[6][1][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False)])
        # The paused transfer before the rotation (2)
        # and after it (9) is the same checked
        # transfer, so only the authority differs; the
        # final plain transfer names no mint.
        self.assertEqual(cases[2][1], cases[9][1])
        self.assertEqual(
            cases[36][1][2],
            bytes([3]) + struct.pack("<Q", 111111))

    def test_multisig_pausable_authority_layout(self):
        addresses = \
            self._multisig_pausable_authority_addresses()
        cases = test_validator \
            .multisig_pausable_authority_cases(addresses)
        pubkeys = {role: addresses[role] for role in
                   ("multisig", "new_multisig", "mint_key",
                    "freeze_key")}
        # Mint paused under the first multisig (case
        # 1), paused under the second (8), and cleared
        # unpaused (36): 203 bytes, zero padding to the
        # account-type byte at 165, then the Pausable
        # TLV (type 26, length 33).
        def mint_bytes(index):
            return test_validator.pausable_mint_bytes(
                cases[index][5], pubkeys)

        for index in (1, 8, 36):
            data = mint_bytes(index)
            self.assertEqual(len(data), 203)
            self.assertEqual(data[82:165], bytes(83))
            self.assertEqual(data[165], 1)
            self.assertEqual(
                data[166:170], struct.pack("<HH", 26, 33))
        self.assertEqual(
            test_validator.pausable_mint_decode(
                mint_bytes(1)),
            {"pause_authority": addresses["multisig"],
             "paused": True})
        self.assertEqual(
            test_validator.pausable_mint_decode(
                mint_bytes(8)),
            {"pause_authority": addresses["new_multisig"],
             "paused": True})
        self.assertEqual(
            test_validator.pausable_mint_decode(
                mint_bytes(36)),
            {"pause_authority": None, "paused": False})
        self.assertEqual(mint_bytes(36)[165:].hex(),
                         "011a002100" + "00" * 33)
        # A swapped TLV type or a truncated mint does
        # not decode.
        data = bytearray(mint_bytes(36))
        data[166:168] = struct.pack("<H", 27)
        self.assertIsNone(test_validator
                          .pausable_mint_decode(bytes(data)))
        self.assertIsNone(test_validator
                          .pausable_mint_decode(
                              mint_bytes(36)[:202]))
        decoded_mint = behavior.decode_mint(mint_bytes(36))
        self.assertEqual(decoded_mint["supply"], 959353)
        self.assertEqual(
            decoded_mint["mint_authority"],
            chain.b58encode(addresses["mint_key"]))
        # Accounts are 170 bytes: account type 2, then
        # the zero-length PausableAccount TLV.
        account = test_validator.pausable_account_bytes(
            addresses["mint"], addresses["holder"],
            809339, 1)
        self.assertEqual(len(account), 170)
        self.assertEqual(account[165:].hex(), "021b000000")
        self.assertEqual(
            behavior.decode_account(account)["amount"],
            809339)

    def _multisig_pausable_authority_leg(self):
        cases = test_validator \
            .multisig_pausable_authority_cases(
                self._multisig_pausable_authority_addresses())
        missing = "MissingRequiredSignature"
        kinds = [
            None, None, "Custom", missing, missing,
            missing, missing, "Custom", None, "Custom",
            "Custom", missing, missing, missing, missing,
            missing, None, None, "Custom", None, None,
            "Custom", None, missing, missing, missing,
            missing, "Custom", None, "Custom", "Custom",
            "Custom", "Custom", None, None, None, "Custom"]
        codes = [
            None, None, 67, None, None, None, None, 4,
            None, 67, 4, None, None, None, None, None,
            None, None, 4, None, None, 4, None, None,
            None, None, None, 4, None, 15, 15, 15, 15,
            None, None, None, 31]
        members = ["member-a", "member-b", "member-c"]
        new_members = ["member-d", "member-e", "member-f"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members, "new_members": new_members,
            "multisig_account": "multisig",
            "new_multisig_account": "new-multisig",
            "mint": "mint", "src": "src", "dst": "dst",
            "mint_len": 203, "account_len": 170,
            "src_owner": "holder", "dst_owner": "holder",
            "holder_account": "holder",
            "mint_authority_account": "mint-key",
            "freeze_authority_account": "freeze-key",
            "pause_authority_before": "multisig",
            "pause_authority_rotated_to": "new-multisig",
            "pause_authority_after": None,
            "pause_authority_decoded": None,
            "paused_after": False, "paused_decoded": False,
            "mint_paused_error_code": 67,
            "mint_required_error_code": 31,
            "authority_not_supported_error_code": 15,
            "refusal_amount": 111111,
            "before_pause_transfer_amount": 100003,
            "after_resume_transfer_amount": 40001,
            "after_clear_transfer_amount": 10003,
            "mint_amount": 5000, "burn_amount": 45654,
            "src_amount_before": 1000000,
            "dst_amount_before": 7,
            "supply_after": 959353,
            "src_amount_after": 809339,
            "dst_amount_after": 150014,
            "mint_tail_hex": "011a002100" + "00" * 33,
            "src_tail_hex": "021b000000",
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "model": model}
                for (label, _ix, ok, _r, signers, model),
                kind, code in zip(
                    cases, kinds, codes, strict=True)]}

    def test_multisig_pausable_authority_gate(self):
        gate = test_validator \
            ._multisig_pausable_authority_leg_ok
        leg = self._multisig_pausable_authority_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "paused_after": True}))
        self.assertFalse(gate(
            {**leg, "pause_authority_decoded": "multisig"}))
        self.assertFalse(gate(
            {**leg, "new_members": leg["members"]}))
        self.assertFalse(gate(
            {**leg, "supply_after": 959354}))
        self.assertFalse(gate(
            {**leg,
             "authority_not_supported_error_code": 4}))
        self.assertFalse(gate(
            {**leg, "mint_len": 204}))
        self.assertFalse(gate(
            {**leg, "mint_tail_hex":
                "011a002100" + "00" * 32 + "01"}))

    def test_multisig_pausable_authority_mutations(self):
        gate = test_validator \
            ._multisig_pausable_authority_leg_ok
        leg = self._multisig_pausable_authority_leg()
        # Rotating or clearing below threshold or by
        # the wrong authority, resuming by the former
        # multisig or its members, or pausing after
        # the clear succeeding each fails.
        for index in (3, 6, 7, 10, 15, 18, 21, 23, 27,
                      29, 30, 31, 32, 36):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # Rotating while paused, resuming under the
        # new authority, rotating back, clearing while
        # unpaused, or moving after the clear failing
        # each fails.
        for index in (8, 16, 20, 22, 28, 33, 34, 35):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 67}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The wrong-authority rotation reading as the
        # cleared-authority refusal (Custom 15), the
        # pause after the clear reading as a wrong
        # authority (Custom 4), the plain transfer
        # reading as paused (Custom 67), or a refusal
        # that moved state each fail.
        for index, code in ((7, 15), (29, 4), (36, 67)):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 29 else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_scaled_ui_amount_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "mint_key",
                 "freeze_key", "new_key", "multisig",
                 "mint", "spare", "src", "dst")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=201)}

    def test_multisig_scaled_ui_amount_shapes(self):
        addresses = \
            self._multisig_scaled_ui_amount_addresses()
        cases = test_validator \
            .multisig_scaled_ui_amount_cases(addresses)
        self.assertEqual(len(cases), 55)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m, _e
                in cases), 28)
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        self.assertTrue(all(
            ix[0] == token_2022
            for _l, ix, _ok, _r, _s, _m, _e in cases))
        # Refusals leave the model untouched and answer
        # no return data.
        for (_l, _ix, ok, _r, _s, model, ret), prev in \
                zip(cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
                self.assertIsNone(ret)
        # The multiplier starts at 2.5, updates to 4,
        # schedules 10 in the future without moving the
        # current value, is overwritten to 5, moves to
        # 6.25 under the plain key, and stays there
        # after the clear at case 40.
        self.assertEqual(
            [cases[i][5]["multiplier"]
             for i in (0, 18, 21, 23, 32, 40, 54)],
            [2.5, 4.0, 4.0, 5.0, 6.25, 6.25, 6.25])
        self.assertEqual(
            [cases[i][5]["new_multiplier"]
             for i in (18, 21, 23)],
            [4.0, 10.0, 5.0])
        self.assertEqual(
            cases[21][5][
                "new_multiplier_effective_timestamp"],
            4102444800)
        self.assertEqual(
            [cases[i][5]["multiplier_authority"]
             for i in (0, 29, 30, 33, 34, 39, 40, 54)],
            ["multisig", "multisig", "new_key", "new_key",
             "multisig", "multisig", None, None])
        # The spare mint initializes with no authority,
        # then overwrites to the multisig at 3.
        self.assertEqual(
            [(cases[i][5]["spare_authority"],
              cases[i][5]["spare_multiplier"])
             for i in (0, 3, 4)],
            [(None, None), (None, 1.5),
             ("multisig", 3.0)])
        final = cases[-1][5]
        self.assertEqual(final["supply"], 961353)
        self.assertEqual(final["src_amount"], 849337)
        self.assertEqual(final["dst_amount"], 112016)
        # Initialize is [43, 0] plus the authority (zero
        # for none) and the f64 multiplier, on the mint
        # alone; UpdateMultiplier is [43, 1] plus the
        # f64 and the i64 timestamp, accounts the mint
        # writable, the authority unsigned, then the
        # member signer accounts.
        self.assertEqual(
            cases[3][1][2],
            bytes([43, 0]) + bytes(32)
            + struct.pack("<d", 1.5))
        self.assertEqual(
            cases[3][1][1],
            [(addresses["spare"], False, True)])
        self.assertEqual(
            cases[21][1][2],
            bytes([43, 1])
            + struct.pack("<dq", 10.0, 4102444800))
        self.assertEqual(
            cases[21][1][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_b"], True, False),
             (addresses["member_c"], True, False)])
        # The plain-key update flags the authority
        # itself as signer and lists no member accounts.
        self.assertEqual(
            cases[32][1][1],
            [(addresses["mint"], False, True),
             (addresses["new_key"], True, False)])
        # Rotating is SetAuthority type 15 naming the
        # new authority; clearing is the same type with
        # the COption tag alone. The unsigned form lists
        # the multisig itself unsigned among the signer
        # accounts beside one member.
        self.assertEqual(
            cases[30][1][2],
            bytes([6, 15, 1]) + addresses["new_key"])
        self.assertEqual(cases[40][1][2],
                         bytes([6, 15, 0]))
        self.assertEqual(
            cases[14][1][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False)])
        # Conversions answer exact return bytes,
        # truncation included: "2.5" converts back one
        # raw unit short, and the account size is the
        # plain 165.
        self.assertEqual(cases[5][6], b"2.5")
        self.assertEqual(cases[6][6],
                         struct.pack("<Q", 999999))
        self.assertEqual(cases[7][6],
                         struct.pack("<Q", 165))
        self.assertEqual(cases[9][6], b"2.249992")
        self.assertEqual(cases[10][6],
                         struct.pack("<Q", 899996))
        self.assertEqual(cases[47][6], b"0.000006")
        self.assertEqual(cases[48][6],
                         struct.pack("<Q", 0))
        # The final plain transfer names no mint.
        self.assertEqual(
            cases[52][1][2],
            bytes([3]) + struct.pack("<Q", 2003))
        self.assertNotIn(
            addresses["mint"],
            [meta[0] for meta in cases[52][1][1]])

    def test_multisig_scaled_ui_amount_layout(self):
        addresses = \
            self._multisig_scaled_ui_amount_addresses()
        cases = test_validator \
            .multisig_scaled_ui_amount_cases(addresses)
        pubkeys = {role: addresses[role] for role in
                   ("multisig", "new_key", "mint_key",
                    "freeze_key")}
        # Mint at the initial multiplier (case 0),
        # scheduled (21), and cleared (54): 226 bytes,
        # zero padding to the account-type byte at 165,
        # then the ScaledUiAmount TLV (type 25, length
        # 56: authority, multiplier f64, effective
        # timestamp i64, new multiplier f64).
        def mint_bytes(index):
            return test_validator \
                .scaled_ui_amount_mint_bytes(
                    cases[index][5], pubkeys)

        for index in (0, 21, 54):
            data = mint_bytes(index)
            self.assertEqual(len(data), 226)
            self.assertEqual(data[82:165], bytes(83))
            self.assertEqual(data[165], 1)
            self.assertEqual(
                data[166:170],
                struct.pack("<HH", 25, 56))
        self.assertEqual(
            test_validator.scaled_ui_amount_mint_decode(
                mint_bytes(0)),
            {"multiplier_authority":
              addresses["multisig"],
             "multiplier": 2.5,
             "new_multiplier_effective_timestamp": 0,
             "new_multiplier": 2.5})
        self.assertEqual(
            test_validator.scaled_ui_amount_mint_decode(
                mint_bytes(21)),
            {"multiplier_authority":
              addresses["multisig"],
             "multiplier": 4.0,
             "new_multiplier_effective_timestamp":
             4102444800,
             "new_multiplier": 10.0})
        self.assertEqual(
            test_validator.scaled_ui_amount_mint_decode(
                mint_bytes(54)),
            {"multiplier_authority": None,
             "multiplier": 6.25,
             "new_multiplier_effective_timestamp": 0,
             "new_multiplier": 6.25})
        self.assertEqual(
            mint_bytes(54)[165:].hex(),
            "0119003800" + "00" * 32
            + "0000000000001940" + "00" * 8
            + "0000000000001940")
        # A swapped TLV type (23 is TokenGroupMember)
        # or a truncated mint does not decode.
        data = bytearray(mint_bytes(54))
        data[166:168] = struct.pack("<H", 23)
        self.assertIsNone(
            test_validator.scaled_ui_amount_mint_decode(
                bytes(data)))
        self.assertIsNone(
            test_validator.scaled_ui_amount_mint_decode(
                mint_bytes(54)[:225]))
        decoded_mint = behavior.decode_mint(
            mint_bytes(54))
        self.assertEqual(decoded_mint["supply"], 961353)
        self.assertEqual(
            decoded_mint["mint_authority"],
            chain.b58encode(addresses["mint_key"]))
        # The spare mint is blank, then carries the
        # extension under account type 0: the base mint
        # never initializes.
        blank = test_validator \
            .scaled_ui_amount_spare_bytes(
                cases[0][5], pubkeys)
        self.assertEqual(blank, bytes(226))
        spare = test_validator \
            .scaled_ui_amount_spare_bytes(
                cases[4][5], pubkeys)
        self.assertEqual(len(spare), 226)
        self.assertEqual(spare[:165], bytes(165))
        self.assertEqual(spare[165], 0)
        self.assertEqual(
            spare[166:170], struct.pack("<HH", 25, 56))
        self.assertEqual(spare[170:202],
                         addresses["multisig"])
        self.assertEqual(
            struct.unpack_from("<dqd", spare, 202),
            (3.0, 0, 3.0))

    def _multisig_scaled_ui_amount_leg(self):
        cases = test_validator \
            .multisig_scaled_ui_amount_cases(
                self._multisig_scaled_ui_amount_addresses())
        missing = "MissingRequiredSignature"
        kinds = ['Custom', 'Custom', 'Custom', None, None,
            None, None, None, None, None, None, missing,
            missing, missing, missing, 'Custom', 'Custom',
            'Custom', None, None, None, None, None, None,
            None, missing, missing, missing, missing,
            'Custom', None, 'Custom', None, None, None,
            missing, missing, missing, missing, 'Custom',
            None, 'Custom', 'Custom', 'Custom', 'Custom',
            None, None, None, None, None, None, None, None,
            'Custom', 'Custom']
        codes = [66, 66, 66, None, None, None, None, None,
            None, None, None, None, None, None, None, 4, 66,
            66, None, None, None, None, None, None, None,
            None, None, None, None, 4, None, 4, None, None,
            None, None, None, None, None, 4, None, 29, 29, 15,
            15, None, None, None, None, None, None, None,
            None, 6, 12]
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "spare_mint": "spare",
            "src": "src", "dst": "dst",
            "mint_len": 226, "account_len": 165,
            "src_owner": "holder", "dst_owner": "holder",
            "holder_account": "holder",
            "mint_authority_account": "mint-key",
            "freeze_authority_account": "freeze-key",
            "multiplier_authority_before": "multisig",
            "multiplier_authority_rotated_to": "new-key",
            "multiplier_authority_after": None,
            "multiplier_authority_decoded": None,
            "initial_multiplier": 2.5,
            "updated_multiplier": 4.0,
            "scheduled_multiplier": 10.0,
            "scheduled_effective_timestamp": 4102444800,
            "overwritten_multiplier": 5.0,
            "multiplier_after": 6.25,
            "multiplier_decoded": 6.25,
            "new_multiplier_after": 6.25,
            "new_multiplier_decoded": 6.25,
            "effective_timestamp_after": 0,
            "effective_timestamp_decoded": 0,
            "spare_multiplier_after": 3.0,
            "spare_authority_after": "multisig",
            "invalid_scale_error_code": 66,
            "no_authority_error_code": 29,
            "authority_not_supported_error_code": 15,
            "transfer_amount": 100003,
            "after_clear_transfer_amount": 10003,
            "mint_amount": 7000,
            "burn_amount": 45654,
            "plain_transfer_amount": 2003,
            "src_amount_before": 1000000,
            "dst_amount_before": 7,
            "supply_after": 961353,
            "src_amount_after": 849337,
            "dst_amount_after": 112016,
            "mint_tail_hex":
                "0119003800" + "00" * 32
                + "0000000000001940" + "00" * 8
                + "0000000000001940",
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "return_data_hex": (
                     ret.hex() if ret is not None
                     else None),
                 "return_match": True,
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "model": model}
                for (label, _ix, ok, _r, signers, model,
                     ret), kind, code in zip(
                    cases, kinds, codes, strict=True)]}

    def test_multisig_scaled_ui_amount_gate(self):
        gate = test_validator \
            ._multisig_scaled_ui_amount_leg_ok
        leg = self._multisig_scaled_ui_amount_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "multiplier_after": 6.5}))
        self.assertFalse(gate(
            {**leg,
             "multiplier_authority_decoded": "multisig"}))
        self.assertFalse(gate(
            {**leg, "supply_after": 961354}))
        self.assertFalse(gate(
            {**leg, "invalid_scale_error_code": 65}))
        self.assertFalse(gate(
            {**leg, "no_authority_error_code": 15}))
        self.assertFalse(gate(
            {**leg, "mint_len": 227}))
        self.assertFalse(gate(
            {**leg, "spare_multiplier_after": 1.5}))

    def test_multisig_scaled_ui_amount_mutations(self):
        gate = test_validator \
            ._multisig_scaled_ui_amount_leg_ok
        leg = self._multisig_scaled_ui_amount_leg()
        # An invalid-multiplier initialize or update, a
        # below-threshold or wrong-authority update,
        # rotate, or clear, an update by the former
        # multisig or after the clear, and a
        # re-initialize of the live mint succeeding each
        # fails.
        for index in (0, 2, 11, 14, 15, 16, 25, 28, 29,
                      31, 35, 38, 39, 41, 42, 43, 44, 53,
                      54):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The spare overwrite, a conversion, the
        # threshold update, the schedule, the rotation,
        # the plain-key update, the clear, or raw
        # movement after the clear failing each fails.
        for index in (4, 5, 6, 18, 21, 23, 30, 32, 34,
                      40, 45, 49, 50, 51, 52):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 66}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The wrong-authority update reading as the
        # cleared-authority refusal (Custom 29), the
        # update after the clear reading as a wrong
        # authority (Custom 4), an invalid multiplier
        # reading as already-in-use (Custom 6), a
        # conversion answering the round-trip value, or
        # a refusal that moved state each fail.
        for index, code in ((15, 29), (41, 4), (16, 6)):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case,
                 "return_data_hex": "40420f0000000000"}
                if i == 6 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 41 else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_scaled_ui_amount_schedule_addresses(
            self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "mint_key",
                 "freeze_key", "multisig", "mint", "src",
                 "dst")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=201)}

    def _multisig_scaled_ui_amount_schedule_cases(self):
        # The stub clock answers at the four schedule
        # points only, so the effective timestamps are
        # the stub values plus each schedule's delay:
        # 1015, 2015, 3024, and 4025.
        times = iter([1000, 2000, 3000, 4000])
        addresses = \
            self._multisig_scaled_ui_amount_schedule_addresses()
        return list(test_validator
                    .multisig_scaled_ui_amount_schedule_cases(
                        addresses, lambda: next(times)))

    def test_multisig_scaled_ui_amount_schedule_shapes(
            self):
        addresses = \
            self._multisig_scaled_ui_amount_schedule_addresses()
        cases = \
            self._multisig_scaled_ui_amount_schedule_cases()
        self.assertEqual(len(cases), 48)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m, _e, _w
                in cases), 31)
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        self.assertTrue(all(
            ix[0] == token_2022
            for _l, ix, _ok, _r, _s, _m, _e, _w in cases))
        # Refusals leave the model untouched and answer
        # no return data.
        for (_l, _ix, ok, _r, _s, model, ret, _w), prev \
                in zip(cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
                self.assertIsNone(ret)
        # The stored multiplier starts at 2.5, stays 2.5
        # while 3.3 is pending and after it takes
        # effect, folds to 3.3 when 10.0 is scheduled,
        # stays 3.3 through the 5.0 overwrite and its
        # boundary, then moves through the smallest
        # normal and the tiny multiplier back to 5.0,
        # where clearing with 6.25 pending leaves it.
        self.assertEqual(
            [cases[i][5]["multiplier"]
             for i in (0, 7, 10, 13, 15, 18, 24, 28, 32,
                       40, 47)],
            [2.5, 2.5, 2.5, 3.3, 3.3, 3.3,
             2.2250738585072014e-308, 1e-06, 5.0, 5.0,
             5.0])
        self.assertEqual(
            [cases[i][5]["new_multiplier"]
             for i in (7, 13, 15, 34, 47)],
            [3.3, 10.0, 5.0, 6.25, 6.25])
        self.assertEqual(
            [cases[i][5][
                "new_multiplier_effective_timestamp"]
             for i in (7, 13, 15, 24, 32, 34, 47)],
            [1015, 2015, 3024, 0, 0, 4025, 4025])
        self.assertEqual(
            [cases[i][5]["multiplier_authority"]
             for i in (0, 34, 39, 40, 47)],
            ["multisig", "multisig", "multisig", None,
             None])
        # The waits poll the clock past each boundary
        # before the after-effective conversions, and
        # no other case waits.
        self.assertEqual(
            [(i, cases[i][7]) for i in range(len(cases))
             if cases[i][7] is not None],
            [(10, 1015), (17, 2015), (18, 3024),
             (42, 4025)])
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1000007)
        self.assertEqual(final["src_amount"], 899997)
        self.assertEqual(final["dst_amount"], 100010)
        # Scheduling is UpdateMultiplier [43, 1] plus
        # the f64 and the i64 effective timestamp,
        # accounts the mint writable, the multisig
        # authority unsigned, then the member signer
        # accounts; the refusal shapes name the
        # far-future timestamp instead.
        self.assertEqual(
            cases[7][1][2],
            bytes([43, 1]) + struct.pack("<dq", 3.3, 1015))
        self.assertEqual(
            cases[7][1][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        self.assertEqual(
            cases[2][1][2],
            bytes([43, 1])
            + struct.pack("<dq", 3.3, 4102444800))
        self.assertEqual(
            cases[5][1][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False)])
        # The subnormal updates carry the exact f64
        # bit patterns either side of the smallest
        # normal, and the negative-timestamp update
        # carries -1.
        self.assertEqual(
            cases[20][1][2],
            bytes([43, 1])
            + struct.pack("<dq", 5e-324, 0))
        self.assertEqual(
            cases[21][1][2][2:10].hex(),
            "ffffffffffff0f00")
        self.assertEqual(
            cases[24][1][2][2:10].hex(),
            "0000000000001000")
        self.assertEqual(
            cases[32][1][2],
            bytes([43, 1]) + struct.pack("<dq", 5.0, -1))
        # Clearing is SetAuthority type 15 with the
        # COption tag alone, even with a schedule
        # pending.
        self.assertEqual(cases[40][1][2],
                         bytes([6, 15, 0]))
        # Conversions answer exact return bytes before
        # and after each boundary, truncation included.
        self.assertEqual(cases[8][6], b"2.5")
        self.assertEqual(cases[10][6], b"3.3")
        self.assertEqual(cases[11][6], b"2.96999")
        self.assertEqual(cases[12][6],
                         struct.pack("<Q", 899996))
        self.assertEqual(cases[17][6], b"3.3")
        self.assertEqual(cases[18][6], b"5")
        self.assertEqual(cases[25][6], b"0")
        self.assertEqual(cases[29][6], b"0.000001")
        self.assertEqual(cases[30][6], b"0")
        self.assertEqual(cases[41][6], b"5")
        self.assertEqual(cases[42][6], b"6.25")
        self.assertEqual(cases[47][6], b"5.624981")

    def test_multisig_scaled_ui_amount_schedule_layout(
            self):
        addresses = \
            self._multisig_scaled_ui_amount_schedule_addresses()
        cases = \
            self._multisig_scaled_ui_amount_schedule_cases()
        pubkeys = {role: addresses[role] for role in
                   ("multisig", "mint_key", "freeze_key")}

        def mint_bytes(index):
            return test_validator \
                .scaled_ui_amount_mint_bytes(
                    cases[index][5], pubkeys)

        # Mint scheduled (7), overwritten (15), and
        # cleared with the schedule pending (47): 226
        # bytes, zero padding to the account-type byte
        # at 165, then the ScaledUiAmount TLV.
        for index in (7, 15, 47):
            data = mint_bytes(index)
            self.assertEqual(len(data), 226)
            self.assertEqual(data[82:165], bytes(83))
            self.assertEqual(data[165], 1)
            self.assertEqual(
                data[166:170],
                struct.pack("<HH", 25, 56))
        self.assertEqual(
            test_validator.scaled_ui_amount_mint_decode(
                mint_bytes(7)),
            {"multiplier_authority":
              addresses["multisig"],
             "multiplier": 2.5,
             "new_multiplier_effective_timestamp": 1015,
             "new_multiplier": 3.3})
        self.assertEqual(
            test_validator.scaled_ui_amount_mint_decode(
                mint_bytes(15)),
            {"multiplier_authority":
              addresses["multisig"],
             "multiplier": 3.3,
             "new_multiplier_effective_timestamp": 3024,
             "new_multiplier": 5.0})
        self.assertEqual(
            test_validator.scaled_ui_amount_mint_decode(
                mint_bytes(47)),
            {"multiplier_authority": None,
             "multiplier": 5.0,
             "new_multiplier_effective_timestamp": 4025,
             "new_multiplier": 6.25})
        self.assertEqual(
            mint_bytes(47)[165:].hex(),
            "0119003800" + "00" * 32
            + struct.pack("<dqd", 5.0, 4025, 6.25).hex())
        decoded_mint = behavior.decode_mint(
            mint_bytes(47))
        self.assertEqual(decoded_mint["supply"], 1000007)
        self.assertEqual(
            decoded_mint["mint_authority"],
            chain.b58encode(addresses["mint_key"]))

    def _multisig_scaled_ui_amount_schedule_leg(self):
        cases = \
            self._multisig_scaled_ui_amount_schedule_cases()
        missing = "MissingRequiredSignature"
        kinds = [None] * 48
        codes = [None] * 48
        for i in (2, 3, 4, 5, 35, 36, 37, 38):
            kinds[i] = missing
        for i, code in ((6, 4), (20, 66), (21, 66),
                        (22, 66), (23, 66), (39, 4),
                        (44, 29), (45, 15)):
            kinds[i] = "Custom"
            codes[i] = code
        kinds[27] = "InvalidArgument"
        pending = {
            "amount-to-ui-amount-pending": 1015,
            "ui-amount-to-amount-pending": 1015,
            "amount-to-ui-amount-overwritten-pending":
                2015,
            "amount-to-ui-amount-overwrite-pending":
                3024,
            "amount-to-ui-amount-after-overwritten-timestamp":
                3024,
            "amount-to-ui-amount-cleared-pending": 4025,
        }
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "src": "src", "dst": "dst",
            "mint_len": 226, "account_len": 165,
            "src_owner": "holder", "dst_owner": "holder",
            "holder_account": "holder",
            "mint_authority_account": "mint-key",
            "freeze_authority_account": "freeze-key",
            "multiplier_authority_before": "multisig",
            "multiplier_authority_after": None,
            "multiplier_authority_decoded": None,
            "initial_multiplier": 2.5,
            "scheduled_multiplier": 3.3,
            "overwritten_multiplier": 10.0,
            "overwrite_multiplier": 5.0,
            "cleared_multiplier": 6.25,
            "tiny_multiplier": 1e-06,
            "smallest_normal_multiplier":
                2.2250738585072014e-308,
            "largest_subnormal_multiplier":
                2.225073858507201e-308,
            "smallest_subnormal_multiplier": 5e-324,
            "first_delay_seconds": 15,
            "overwritten_delay_seconds": 15,
            "overwrite_delay_seconds": 24,
            "cleared_delay_seconds": 25,
            "first_effective_timestamp": 1015,
            "overwritten_effective_timestamp": 2015,
            "overwrite_effective_timestamp": 3024,
            "cleared_effective_timestamp": 4025,
            "clock_at_start": 1000,
            "clock_at_end": 4025,
            "waits": [
                {"label": label,
                 "target_timestamp": target,
                 "clock_before_wait": target - 1,
                 "clock_after_wait": target}
                for label, target in (
                    ("amount-to-ui-amount-after-effective",
                     1015),
                    ("amount-to-ui-amount-after-overwritten-timestamp",
                     2015),
                    ("amount-to-ui-amount-after-overwrite-effective",
                     3024),
                    ("amount-to-ui-amount-cleared-after-effective",
                     4025))],
            "multiplier_after": 5.0,
            "multiplier_decoded": 5.0,
            "new_multiplier_after": 6.25,
            "new_multiplier_decoded": 6.25,
            "effective_timestamp_after": 4025,
            "effective_timestamp_decoded": 4025,
            "invalid_scale_error_code": 66,
            "no_authority_error_code": 29,
            "authority_not_supported_error_code": 15,
            "transfer_amount": 100003,
            "src_amount_before": 1000000,
            "dst_amount_before": 7,
            "supply_after": 1000007,
            "src_amount_after": 899997,
            "dst_amount_after": 100010,
            "mint_tail_hex":
                "0119003800" + "00" * 32
                + struct.pack("<dqd", 5.0, 4025,
                              6.25).hex(),
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "return_data_hex": (
                     ret.hex() if ret is not None
                     else None),
                 "return_match": True,
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "clock_before_send": (
                     wait if wait is not None
                     else pending[label] - 1
                     if label in pending else 0),
                 "wait_until": wait,
                 "model": model}
                for (label, _ix, ok, _r, signers, model,
                     ret, wait), kind, code in zip(
                    cases, kinds, codes, strict=True)]}

    def test_multisig_scaled_ui_amount_schedule_gate(
            self):
        gate = test_validator \
            ._multisig_scaled_ui_amount_schedule_leg_ok
        leg = self._multisig_scaled_ui_amount_schedule_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "multiplier_after": 6.25}))
        self.assertFalse(gate(
            {**leg, "new_multiplier_after": 5.0}))
        self.assertFalse(gate(
            {**leg, "supply_after": 1000008}))
        self.assertFalse(gate(
            {**leg, "invalid_scale_error_code": 65}))
        self.assertFalse(gate(
            {**leg, "no_authority_error_code": 15}))
        self.assertFalse(gate(
            {**leg, "mint_len": 227}))
        self.assertFalse(gate(
            {**leg,
             "overwrite_effective_timestamp": 2015}))
        self.assertFalse(gate(
            {**leg, "waits": leg["waits"][:3]}))

    def test_multisig_scaled_ui_amount_schedule_mutations(
            self):
        gate = test_validator \
            ._multisig_scaled_ui_amount_schedule_leg_ok
        leg = self._multisig_scaled_ui_amount_schedule_leg()
        # A below-threshold, wrong-authority, or
        # invalid-multiplier schedule, update, or
        # clear, the overflow conversion, and an update
        # or rotate after the clear succeeding each
        # fails.
        for index in (2, 4, 6, 20, 21, 22, 23, 27, 35,
                      37, 39, 44, 45):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # A conversion before or after a boundary, a
        # threshold schedule, the smallest-normal or
        # tiny update, the clear with a schedule
        # pending, or the raw transfer failing each
        # fails.
        for index in (0, 7, 8, 10, 13, 15, 17, 18, 24,
                      28, 32, 34, 40, 42, 46, 47):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 66}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The wrong-authority schedule reading as the
        # cleared-authority refusal (Custom 29), the
        # update after the clear reading as a wrong
        # authority (Custom 4), a subnormal reading as
        # already-in-use (Custom 6), a pending
        # conversion answering at the scheduled
        # multiplier, an after-effective conversion
        # answering at the old one, a wait that starts
        # past its boundary, a pending conversion sent
        # at its boundary, or a refusal that moved
        # state each fail.
        for index, code in ((6, 29), (44, 4), (20, 6)):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "332e33"}
                if i == 8 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "322e35"}
                if i == 10 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "waits": [
                {**wait,
                 "clock_before_wait":
                     wait["target_timestamp"]}
                if i == 0 else wait
                for i, wait in enumerate(leg["waits"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "clock_before_send": 1015}
                if i == 8 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 44 else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_scaled_transfer_fee_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "mint_key",
                 "new_key", "multisig", "mint", "src",
                 "dst", "fee_dst")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=201)}

    def _multisig_scaled_transfer_fee_cases(self):
        # The stub clock answers at the two schedule
        # points only, so the effective timestamps are
        # the stub values plus each schedule's delay:
        # 1020 and 2020. Epoch 7 stamps the older fee.
        times = iter([1000, 2000])
        addresses = \
            self._multisig_scaled_transfer_fee_addresses()
        return list(test_validator
                    .multisig_scaled_transfer_fee_cases(
                        addresses, 7,
                        lambda: next(times)))

    def test_multisig_scaled_transfer_fee_shapes(self):
        addresses = \
            self._multisig_scaled_transfer_fee_addresses()
        cases = self._multisig_scaled_transfer_fee_cases()
        self.assertEqual(len(cases), 54)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m, _e, _w
                in cases), 26)
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        self.assertTrue(all(
            ix[0] == token_2022
            for _l, ix, _ok, _r, _s, _m, _e, _w in cases))
        # Refusals leave the model untouched and answer
        # no return data.
        for (_l, _ix, ok, _r, _s, model, ret, _w), prev \
                in zip(cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
                self.assertIsNone(ret)
        # The stored multiplier stays 2.5 while 3.3 is
        # pending and after it takes effect, folds to
        # 3.3 when 6.25 is scheduled before the clear,
        # and stays there after 6.25 fires.
        self.assertEqual(
            [cases[i][5]["multiplier"]
             for i in (0, 11, 16, 39, 44, 53)],
            [2.5, 2.5, 2.5, 3.3, 3.3, 3.3])
        self.assertEqual(
            [cases[i][5]["new_multiplier"]
             for i in (11, 39, 53)],
            [3.3, 6.25, 6.25])
        self.assertEqual(
            [cases[i][5][
                "new_multiplier_effective_timestamp"]
             for i in (11, 39, 53)],
            [1020, 2020, 2020])
        # Each authority rotates to the plain key and
        # clears independently, multiplier first.
        self.assertEqual(
            [cases[i][5]["multiplier_authority"]
             for i in (0, 37, 40, 53)],
            ["multisig", "new_key", None, None])
        self.assertEqual(
            [cases[i][5]["config_authority"]
             for i in (0, 31, 50, 53)],
            ["multisig", "new_key", None, None])
        self.assertEqual(
            [cases[i][5]["withdraw_authority"]
             for i in (0, 34, 52, 53)],
            ["multisig", "new_key", None, None])
        # The newer fee is stamped two epochs out by
        # the multisig, then overwritten by the
        # rotated-in key; the older fee charges
        # throughout.
        self.assertEqual(
            [cases[i][5]["newer"]
             for i in (0, 29, 33, 53)],
            [(7, 4000, 250), (9, 9000, 500),
             (9, 7000, 400), (9, 7000, 400)])
        # Withheld fees accrue on raw units across both
        # schedule boundaries and harvest and withdraw
        # on both sides of them.
        self.assertEqual(
            [cases[i][5]["dst_withheld"]
             for i in (2, 13, 15, 17, 36, 42, 45, 48)],
            [4000, 6500, 0, 1000, 0, 250, 501, 0])
        self.assertEqual(
            [cases[i][5]["mint_withheld"]
             for i in (15, 23, 48, 49)],
            [6500, 0, 501, 0])
        self.assertEqual(
            [cases[i][5]["fee_dst_amount"]
             for i in (23, 36, 49)],
            [6513, 7513, 8014])
        # The waits poll the clock past each boundary
        # before the after-effective conversions, and
        # no other case waits.
        self.assertEqual(
            [(i, cases[i][7]) for i in range(len(cases))
             if cases[i][7] is not None],
            [(16, 1020), (44, 2020)])
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1000020)
        self.assertEqual(final["src_amount"], 639997)
        self.assertEqual(final["dst_amount"], 352009)
        self.assertEqual(final["fee_dst_amount"], 8014)
        # Scheduling is UpdateMultiplier [43, 1] plus
        # the f64 and the i64 effective timestamp,
        # accounts the mint writable, the multisig
        # authority unsigned, then the member signer
        # accounts; the refusal shapes name the
        # far-future timestamp instead.
        self.assertEqual(
            cases[11][1][2],
            bytes([43, 1]) + struct.pack("<dq", 3.3, 1020))
        self.assertEqual(
            cases[11][1][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        self.assertEqual(
            cases[4][1][2],
            bytes([43, 1])
            + struct.pack("<dq", 3.3, 4102444800))
        self.assertEqual(
            cases[10][1][2],
            bytes([43, 1]) + struct.pack("<dq", 0.0, 0))
        # The plain transfer names no mint; the
        # with-fee transfer is [26, 1] plus amount,
        # decimals, and the stated fee.
        self.assertEqual(
            cases[1][1][1],
            [(addresses["src"], False, True),
             (addresses["dst"], False, True),
             (addresses["holder"], True, False)])
        self.assertEqual(
            cases[13][1][2],
            bytes([26, 1]) + struct.pack("<Q", 100000)
            + bytes([behavior.DECIMALS])
            + struct.pack("<Q", 2500))
        self.assertEqual(
            cases[14][1][2],
            bytes([26, 1]) + struct.pack("<Q", 100000)
            + bytes([behavior.DECIMALS])
            + struct.pack("<Q", 3000))
        # SetTransferFee is [26, 5] plus basis points
        # and maximum fee; withdrawing from the mint
        # is [26, 2]; harvesting is [26, 4].
        self.assertEqual(
            cases[29][1][2],
            bytes([26, 5]) + struct.pack("<HQ", 500, 9000))
        self.assertEqual(cases[23][1][2], bytes([26, 2]))
        self.assertEqual(cases[15][1][2], bytes([26, 4]))
        # Rotations and clears are SetAuthority types
        # 4 (fee config), 5 (withdraw), and 15
        # (multiplier), the clear carrying the COption
        # tag alone.
        self.assertEqual(
            cases[31][1][2],
            bytes([6, 4, 1]) + addresses["new_key"])
        self.assertEqual(
            cases[34][1][2],
            bytes([6, 5, 1]) + addresses["new_key"])
        self.assertEqual(
            cases[37][1][2],
            bytes([6, 15, 1]) + addresses["new_key"])
        self.assertEqual(cases[40][1][2], bytes([6, 15, 0]))
        self.assertEqual(cases[50][1][2], bytes([6, 4, 0]))
        self.assertEqual(cases[52][1][2], bytes([6, 5, 0]))
        # Conversions answer exact return bytes before
        # and after each boundary, truncation included.
        self.assertEqual(cases[0][6], b"2.5")
        self.assertEqual(cases[3][6], b"0.490017")
        self.assertEqual(cases[12][6], b"2.5")
        self.assertEqual(cases[16][6], b"3.3")
        self.assertEqual(cases[41][6], b"3.3")
        self.assertEqual(cases[44][6], b"6.25")

    def test_multisig_scaled_transfer_fee_layout(self):
        addresses = \
            self._multisig_scaled_transfer_fee_addresses()
        cases = self._multisig_scaled_transfer_fee_cases()
        pubkeys = {role: addresses[role] for role in
                   ("multisig", "new_key")}

        def mint_bytes(index):
            return test_validator \
                .scaled_transfer_fee_mint_bytes(
                    addresses["mint_key"], 7,
                    cases[index][5], pubkeys)

        # Mint initial (0), scheduled (11), and final
        # (53): 338 bytes, zero padding to the
        # account-type byte at 165, then the
        # TransferFeeConfig TLV and the ScaledUiAmount
        # TLV in initialization order.
        for index in (0, 11, 53):
            data = mint_bytes(index)
            self.assertEqual(len(data), 338)
            self.assertEqual(data[82:165], bytes(83))
            self.assertEqual(data[165], 1)
            self.assertEqual(
                data[166:170],
                struct.pack("<HH", 1, 108))
            self.assertEqual(
                data[278:282],
                struct.pack("<HH", 25, 56))
        self.assertEqual(
            test_validator.scaled_transfer_fee_mint_decode(
                mint_bytes(0)),
            {"config_authority": addresses["multisig"],
             "withdraw_authority": addresses["multisig"],
             "withheld": 0,
             "older": (7, 4000, 250),
             "newer": (7, 4000, 250),
             "multiplier_authority": addresses["multisig"],
             "multiplier": 2.5,
             "new_multiplier_effective_timestamp": 0,
             "new_multiplier": 2.5})
        self.assertEqual(
            test_validator.scaled_transfer_fee_mint_decode(
                mint_bytes(11)),
            {"config_authority": addresses["multisig"],
             "withdraw_authority": addresses["multisig"],
             "withheld": 0,
             "older": (7, 4000, 250),
             "newer": (7, 4000, 250),
             "multiplier_authority": addresses["multisig"],
             "multiplier": 2.5,
             "new_multiplier_effective_timestamp": 1020,
             "new_multiplier": 3.3})
        self.assertEqual(
            test_validator.scaled_transfer_fee_mint_decode(
                mint_bytes(53)),
            {"config_authority": None,
             "withdraw_authority": None,
             "withheld": 0,
             "older": (7, 4000, 250),
             "newer": (9, 7000, 400),
             "multiplier_authority": None,
             "multiplier": 3.3,
             "new_multiplier_effective_timestamp": 2020,
             "new_multiplier": 6.25})
        self.assertEqual(
            mint_bytes(53)[165:].hex(),
            "01" + "01006c00" + "00" * 64
            + struct.pack("<Q", 0).hex()
            + struct.pack("<QQH", 7, 4000, 250).hex()
            + struct.pack("<QQH", 9, 7000, 400).hex()
            + "19003800" + "00" * 32
            + struct.pack("<dqd", 3.3, 2020, 6.25).hex())
        # A truncated or mistyped tail decodes as None.
        self.assertIsNone(
            test_validator.scaled_transfer_fee_mint_decode(
                mint_bytes(53)[:-1]))
        self.assertIsNone(
            test_validator.scaled_transfer_fee_mint_decode(
                mint_bytes(53)[:278]
                + struct.pack("<HH", 26, 56)
                + mint_bytes(53)[282:]))
        decoded_mint = behavior.decode_mint(mint_bytes(53))
        self.assertEqual(decoded_mint["supply"], 1000020)
        self.assertEqual(
            decoded_mint["mint_authority"],
            chain.b58encode(addresses["mint_key"]))
        # Accounts carry only the TransferFeeAmount
        # tail: 178 bytes, type byte 2, the type-2 TLV.
        account = test_validator.extension_account_bytes(
            addresses["mint"], addresses["holder"],
            352009, 501)
        self.assertEqual(len(account), 178)
        self.assertEqual(account[165], 2)
        self.assertEqual(
            account[166:],
            struct.pack("<HHQ", 2, 8, 501))

    def _multisig_scaled_transfer_fee_leg(self):
        cases = self._multisig_scaled_transfer_fee_cases()
        missing = "MissingRequiredSignature"
        kinds = [None] * 54
        codes = [None] * 54
        for i in (4, 5, 6, 7, 9, 18, 19, 20, 21, 24,
                  25, 26, 27):
            kinds[i] = missing
        for i, code in ((1, 31), (8, 4), (10, 66),
                        (14, 32), (22, 4), (28, 4),
                        (30, 32), (32, 4), (35, 4),
                        (38, 4), (43, 31), (46, 32),
                        (47, 29), (51, 29), (53, 29)):
            kinds[i] = "Custom"
            codes[i] = code
        pending = {
            "amount-to-ui-amount-pending": 1020,
            "transfer-with-fee-pending": 1020,
            "transfer-with-fee-wrong-fee-pending": 1020,
            "harvest-dst-withheld-before-effective": 1020,
            "amount-to-ui-amount-cleared-pending": 2020,
            "transfer-with-fee-cleared-pending": 2020,
            "transfer-plain-cleared-pending": 2020,
        }
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "src": "src", "dst": "dst",
            "fee_dst": "fee-dst",
            "mint_len": 338, "account_len": 178,
            "src_owner": "holder", "dst_owner": "holder",
            "fee_dst_owner": "holder",
            "holder_account": "holder",
            "mint_authority_account": "mint-key",
            "new_key_account": "new-key",
            "multiplier_authority_before": "multisig",
            "config_authority_before": "multisig",
            "withdraw_authority_before": "multisig",
            "multiplier_authority_after": None,
            "config_authority_after": None,
            "withdraw_authority_after": None,
            "multiplier_authority_decoded": None,
            "config_authority_decoded": None,
            "withdraw_authority_decoded": None,
            "initial_multiplier": 2.5,
            "scheduled_multiplier": 3.3,
            "cleared_multiplier": 6.25,
            "first_delay_seconds": 20,
            "cleared_delay_seconds": 20,
            "first_effective_timestamp": 1020,
            "cleared_effective_timestamp": 2020,
            "clock_at_start": 1000,
            "clock_at_end": 2020,
            "waits": [
                {"label": label,
                 "target_timestamp": target,
                 "clock_before_wait": target - 1,
                 "clock_after_wait": target}
                for label, target in (
                    ("amount-to-ui-amount-after-effective",
                     1020),
                    ("amount-to-ui-amount-cleared"
                     "-after-effective", 2020))],
            "multiplier_after": 3.3,
            "multiplier_decoded": 3.3,
            "new_multiplier_after": 6.25,
            "new_multiplier_decoded": 6.25,
            "effective_timestamp_after": 2020,
            "effective_timestamp_decoded": 2020,
            "mint_required_error_code": 31,
            "fee_mismatch_error_code": 32,
            "invalid_scale_error_code": 66,
            "no_authority_error_code": 29,
            "fee_basis_points": 250,
            "fee_maximum": 4000,
            "fee_epoch": 7,
            "epoch_after": 7,
            "new_fee_basis_points": 500,
            "new_fee_maximum": 9000,
            "rotated_fee_basis_points": 400,
            "rotated_fee_maximum": 7000,
            "new_fee_epoch": 9,
            "older_fee_decoded": [7, 4000, 250],
            "newer_fee_decoded": [9, 7000, 400],
            "mint_withheld_decoded": 0,
            "supply_after": 1000020,
            "src_amount_after": 639997,
            "dst_amount_after": 352009,
            "dst_withheld_after": 0,
            "fee_dst_amount_after": 8014,
            "mint_withheld_after": 0,
            "mint_tail_hex":
                "01" + "01006c00" + "00" * 64
                + struct.pack("<Q", 0).hex()
                + struct.pack("<QQH", 7, 4000, 250).hex()
                + struct.pack("<QQH", 9, 7000, 400).hex()
                + "19003800" + "00" * 32
                + struct.pack(
                    "<dqd", 3.3, 2020, 6.25).hex(),
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "return_data_hex": (
                     ret.hex() if ret is not None
                     else None),
                 "return_match": True,
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "clock_before_send": (
                     wait if wait is not None
                     else pending[label] - 1
                     if label in pending else 0),
                 "wait_until": wait,
                 "model": model}
                for (label, _ix, ok, _r, signers, model,
                     ret, wait), kind, code in zip(
                    cases, kinds, codes, strict=True)]}

    def test_multisig_scaled_transfer_fee_gate(self):
        gate = test_validator \
            ._multisig_scaled_transfer_fee_leg_ok
        leg = self._multisig_scaled_transfer_fee_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "multiplier_after": 6.25}))
        self.assertFalse(gate(
            {**leg, "new_multiplier_after": 3.3}))
        self.assertFalse(gate(
            {**leg, "supply_after": 1000021}))
        self.assertFalse(gate(
            {**leg, "mint_required_error_code": 32}))
        self.assertFalse(gate(
            {**leg, "fee_mismatch_error_code": 31}))
        self.assertFalse(gate(
            {**leg, "invalid_scale_error_code": 65}))
        self.assertFalse(gate(
            {**leg, "no_authority_error_code": 15}))
        self.assertFalse(gate(
            {**leg, "mint_len": 339}))
        self.assertFalse(gate(
            {**leg, "account_len": 182}))
        self.assertFalse(gate(
            {**leg,
             "cleared_effective_timestamp": 1020}))
        self.assertFalse(gate(
            {**leg, "waits": leg["waits"][:1]}))
        self.assertFalse(gate(
            {**leg, "config_authority_decoded": "new-key"}))

    def test_multisig_scaled_transfer_fee_mutations(self):
        gate = test_validator \
            ._multisig_scaled_transfer_fee_leg_ok
        leg = self._multisig_scaled_transfer_fee_leg()
        # A plain transfer, a wrong stated fee, an
        # invalid multiplier, a below-threshold or
        # wrong-authority schedule, withdraw, or
        # set-fee, a former-multisig act after a
        # rotation, or an act after a clear succeeding
        # each fails.
        for index in (1, 4, 6, 8, 9, 10, 14, 18, 22, 24,
                      28, 30, 32, 35, 38, 43, 46, 47,
                      51, 53):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # A conversion, a fee transfer, a harvest, a
        # threshold schedule, withdraw, or set-fee, a
        # rotation, the schedule before the clear, or
        # a clear failing each fails.
        for index in (0, 2, 11, 13, 15, 16, 17, 23, 29,
                      31, 33, 34, 36, 37, 39, 40, 42,
                      44, 45, 48, 49, 50, 52):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 32}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The plain transfer reading as the fee
        # mismatch (Custom 32), the wrong fee reading
        # as the missing mint (Custom 31), the invalid
        # multiplier reading as the cleared authority
        # (Custom 29), the below-threshold invalid
        # update reading as the scale refusal (Custom
        # 66), a pending conversion answering at the
        # scheduled multiplier, an after-effective
        # conversion answering at the old one, a wait
        # that starts past its boundary, a pending
        # transfer sent at its boundary, or a refusal
        # that moved state each fail.
        for index, kind, code in (
                (1, "Custom", 32), (14, "Custom", 31),
                (10, "Custom", 29),
                (9, "Custom", 66)):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_kind": kind,
                     "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "332e33"}
                if i == 12 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "322e35"}
                if i == 16 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "waits": [
                {**wait,
                 "clock_before_wait":
                     wait["target_timestamp"]}
                if i == 0 else wait
                for i, wait in enumerate(leg["waits"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "clock_before_send": 1020}
                if i == 13 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 46 else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_pausable_default_state_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "mint_key",
                 "delegate", "payer", "multisig", "mint",
                 "src", "dst", "spare", "late")
        addresses = {role: bytes([n]) * 32
                     for n, role in enumerate(roles,
                                              start=201)}
        addresses["late_rent"] = 767280
        return addresses

    def _multisig_interest_scaled_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "mint_key",
                 "new_key", "multisig", "combo",
                 "combo_reversed", "combo_account",
                 "interest_mint", "scaled_mint",
                 "interest_src", "interest_dst",
                 "scaled_src", "scaled_dst")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=101)}

    def _multisig_interest_scaled_cases(self):
        # The stub clock answers at the two schedule
        # points only, so the effective timestamps are
        # the stub values plus each schedule's delay:
        # 1020 and 2020.
        times = iter([1000, 2000])
        addresses = \
            self._multisig_interest_scaled_addresses()
        return list(test_validator
                    .multisig_interest_scaled_cases(
                        addresses, lambda: next(times)))

    def test_multisig_interest_scaled_shapes(self):
        addresses = \
            self._multisig_interest_scaled_addresses()
        cases = self._multisig_interest_scaled_cases()
        self.assertEqual(len(cases), 54)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m, _e, _w
                in cases), 24)
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        self.assertTrue(all(
            ix[0] == token_2022
            for _l, ix, _ok, _r, _s, _m, _e, _w in cases))
        # Refusals leave the model untouched and answer
        # no return data.
        for (_l, _ix, ok, _r, _s, model, ret, _w), prev \
                in zip(cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
                self.assertIsNone(ret)
        # The combo authorities are rewritten only by the
        # re-initializes, and the combination refusal
        # brackets them.
        self.assertEqual(
            [cases[i][5]["combo_rate_authority"]
             for i in (0, 14, 16, 53)],
            ["multisig", "new_key", "new_key", "new_key"])
        self.assertEqual(
            [cases[i][5]["combo_multiplier_authority"]
             for i in (0, 15, 16, 53)],
            ["multisig", None, None, None])
        self.assertEqual(
            [cases[i][5]["combo_rate"] for i in (0, 14)],
            [500, 250])
        self.assertEqual(
            [cases[i][5]["combo_multiplier"]
             for i in (0, 15)],
            [2.5, 4.0])
        # Each live authority rotates to the plain key
        # and clears independently, rate first.
        self.assertEqual(
            [cases[i][5]["rate_authority"]
             for i in (0, 38, 45, 53)],
            ["multisig", "new_key", None, None])
        self.assertEqual(
            [cases[i][5]["multiplier_authority"]
             for i in (0, 42, 47, 53)],
            ["multisig", "new_key", None, None])
        self.assertEqual(
            [cases[i][5]["current_rate"]
             for i in (0, 26, 40, 53)],
            [500, 1000, 250, 250])
        self.assertEqual(
            [cases[i][5]["rate_stage"]
             for i in (0, 26, 40, 53)],
            [0, 1, 2, 2])
        # The stored multiplier stays 2.5 while 3.3 is
        # pending and after it takes effect, folds to
        # 3.3 when 6.25 is scheduled before the clear,
        # and stays there after 6.25 fires.
        self.assertEqual(
            [cases[i][5]["multiplier"]
             for i in (0, 31, 36, 44, 53)],
            [2.5, 2.5, 2.5, 3.3, 3.3])
        self.assertEqual(
            [cases[i][5]["new_multiplier"]
             for i in (31, 44, 53)],
            [3.3, 6.25, 6.25])
        self.assertEqual(
            [cases[i][5][
                "new_multiplier_effective_timestamp"]
             for i in (31, 44, 53)],
            [1020, 2020, 2020])
        # Raw plain transfers move the units named on
        # both live mints, displays notwithstanding.
        self.assertEqual(
            [cases[i][5]["interest_src_amount"]
             for i in (0, 34, 53)],
            [1000000, 899997, 899997])
        self.assertEqual(
            [cases[i][5]["scaled_dst_amount"]
             for i in (0, 35, 53)],
            [7, 100010, 100010])
        # The waits poll the clock past each boundary
        # before the after-effective conversions, and
        # no other case waits.
        self.assertEqual(
            [(i, cases[i][7]) for i in range(len(cases))
             if cases[i][7] is not None],
            [(36, 1020), (52, 2020)])
        # InitializeMint2 is [20, decimals] plus the mint
        # authority and the freeze COption tag, on the
        # combo mint alone writable, in both orders and
        # after the re-initializes.
        for index, role in ((0, "combo"),
                            (1, "combo_reversed"),
                            (16, "combo")):
            self.assertEqual(
                cases[index][1][1],
                [(addresses[role], False, True)])
            self.assertEqual(
                cases[index][1][2],
                bytes([20, behavior.DECIMALS])
                + addresses["mint_key"] + b"\x00")
        # UpdateRate is [33, 1] plus the i16 rate;
        # UpdateMultiplier is [43, 1] plus the f64 and
        # the i64 effective timestamp, the refusal
        # shapes naming the far-future timestamp.
        self.assertEqual(
            cases[26][1][2],
            bytes([33, 1]) + struct.pack("<h", 1000))
        self.assertEqual(
            cases[26][1][1],
            [(addresses["interest_mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        self.assertEqual(
            cases[31][1][2],
            bytes([43, 1]) + struct.pack("<dq", 3.3, 1020))
        self.assertEqual(
            cases[27][1][2],
            bytes([43, 1])
            + struct.pack("<dq", 3.3, 4102444800))
        self.assertEqual(
            cases[30][1][2],
            bytes([43, 1]) + struct.pack("<dq", 0.0, 0))
        # The combo re-initializes are the extension
        # initializes themselves: [33, 0] plus the plain
        # authority and rate, [43, 0] plus the zero
        # authority and the multiplier.
        self.assertEqual(
            cases[14][1][2],
            bytes([33, 0]) + addresses["new_key"]
            + struct.pack("<h", 250))
        self.assertEqual(
            cases[15][1][2],
            bytes([43, 0]) + bytes(32)
            + struct.pack("<d", 4.0))
        # Rotations and clears are SetAuthority types 7
        # (rate) and 15 (multiplier), the clear carrying
        # the COption tag alone.
        self.assertEqual(
            cases[38][1][2],
            bytes([6, 7, 1]) + addresses["new_key"])
        self.assertEqual(
            cases[42][1][2],
            bytes([6, 15, 1]) + addresses["new_key"])
        self.assertEqual(cases[45][1][2], bytes([6, 7, 0]))
        self.assertEqual(cases[47][1][2], bytes([6, 15, 0]))
        # Conversions answer exact return bytes: the
        # interest display rounds, the scaled display
        # truncates, before and after each boundary.
        self.assertEqual(cases[17][6], b"1")
        self.assertEqual(cases[18][6], b"2.5")
        self.assertEqual(
            cases[19][6], struct.pack("<Q", 1000000))
        self.assertEqual(
            cases[20][6], struct.pack("<Q", 999999))
        self.assertEqual(cases[21][6], b"2.249992")
        self.assertEqual(cases[36][6], b"3.3")
        self.assertEqual(cases[52][6], b"6.25")

    def test_multisig_interest_scaled_layout(self):
        addresses = \
            self._multisig_interest_scaled_addresses()
        cases = self._multisig_interest_scaled_cases()
        pubkeys = {role: addresses[role] for role in
                   ("multisig", "new_key")}
        interest = {
            "initialization_timestamp": 1700000000,
            "pre_update_average_rate": 500,
            "last_update_timestamp": 1700000000,
            "current_rate": 500}

        # Combo initial (0) and after the re-initializes
        # (16): 282 bytes, zero base, account type 0,
        # then the type-10 and type-25 TLVs in
        # initialization order.
        for index in (0, 16):
            data = test_validator \
                .interest_scaled_combo_bytes(
                    cases[index][5], pubkeys, interest)
            self.assertEqual(len(data), 282)
            self.assertEqual(data[:165], bytes(165))
            self.assertEqual(data[165], 0)
            self.assertEqual(
                data[166:170],
                struct.pack("<HH", 10, 52))
            self.assertEqual(
                data[222:226],
                struct.pack("<HH", 25, 56))
            decoded = test_validator \
                .interest_scaled_combo_decode(data)
            self.assertEqual(
                decoded["current_rate"], 500)
            self.assertEqual(
                decoded["initialization_timestamp"],
                1700000000)
        initial = test_validator \
            .interest_scaled_combo_bytes(
                cases[0][5], pubkeys, interest)
        decoded = test_validator \
            .interest_scaled_combo_decode(initial)
        self.assertEqual(
            decoded["rate_authority"],
            addresses["multisig"])
        self.assertEqual(
            decoded["multiplier_authority"],
            addresses["multisig"])
        self.assertEqual(decoded["multiplier"], 2.5)
        rewritten = test_validator \
            .interest_scaled_combo_bytes(
                cases[16][5], pubkeys,
                {**interest, "current_rate": 250,
                 "pre_update_average_rate": 250})
        decoded = test_validator \
            .interest_scaled_combo_decode(rewritten)
        self.assertEqual(
            decoded["rate_authority"], addresses["new_key"])
        self.assertIsNone(decoded["multiplier_authority"])
        self.assertEqual(decoded["multiplier"], 4.0)
        self.assertEqual(decoded["current_rate"], 250)
        # The scaled-first combo mint carries the TLVs
        # the other way round and decodes only as such.
        reversed_data = test_validator \
            .interest_scaled_combo_reversed_bytes(
                addresses["multisig"], interest)
        self.assertEqual(len(reversed_data), 282)
        self.assertEqual(reversed_data[165], 0)
        self.assertEqual(
            reversed_data[166:170],
            struct.pack("<HH", 25, 56))
        self.assertEqual(
            reversed_data[226:230],
            struct.pack("<HH", 10, 52))
        decoded = test_validator \
            .interest_scaled_combo_reversed_decode(
                reversed_data)
        self.assertEqual(decoded["multiplier"], 2.5)
        self.assertEqual(decoded["current_rate"], 500)
        self.assertIsNone(test_validator
                          .interest_scaled_combo_decode(
                              reversed_data))
        self.assertIsNone(test_validator
                          .interest_scaled_combo_reversed_decode(
                              initial))
        # The live mints: 222 and 226 bytes, account
        # type 1, one TLV each, authorities zeroed once
        # cleared in the final model.
        interest_data = test_validator \
            .interest_only_mint_bytes(
                addresses["mint_key"], cases[53][5],
                pubkeys, interest)
        self.assertEqual(len(interest_data), 222)
        self.assertEqual(interest_data[165], 1)
        self.assertEqual(
            interest_data[166:170],
            struct.pack("<HH", 10, 52))
        decoded = test_validator \
            .interest_only_mint_decode(interest_data)
        self.assertIsNone(decoded["rate_authority"])
        scaled_data = test_validator \
            .scaled_only_mint_bytes(
                addresses["mint_key"], cases[53][5],
                pubkeys)
        self.assertEqual(len(scaled_data), 226)
        self.assertEqual(scaled_data[165], 1)
        self.assertEqual(
            scaled_data[166:170],
            struct.pack("<HH", 25, 56))
        decoded = test_validator \
            .scaled_only_mint_decode(scaled_data)
        self.assertIsNone(decoded["multiplier_authority"])
        self.assertEqual(decoded["multiplier"], 3.3)
        self.assertEqual(decoded["new_multiplier"], 6.25)
        self.assertEqual(
            decoded["new_multiplier_effective_timestamp"],
            2020)
        # A truncated or mistyped tail decodes as None.
        self.assertIsNone(test_validator
                          .interest_scaled_combo_decode(
                              initial[:281]))
        self.assertIsNone(test_validator
                          .interest_only_mint_decode(
                              scaled_data))
        self.assertIsNone(test_validator
                          .scaled_only_mint_decode(
                              interest_data))

    def _multisig_interest_scaled_leg(self):
        cases = self._multisig_interest_scaled_cases()
        missing = "MissingRequiredSignature"
        kinds = [None] * 54
        codes = [None] * 54
        for i, code in ((0, 51), (1, 51), (2, 2), (3, 2),
                        (4, 2), (16, 51), (25, 4),
                        (28, 4), (30, 66), (39, 4),
                        (43, 4), (46, 29), (48, 29),
                        (49, 15)):
            kinds[i] = "Custom"
            codes[i] = code
        for i in range(5, 12):
            kinds[i] = "UninitializedAccount"
        for i in (12, 13):
            kinds[i] = "InvalidAccountData"
        for i in (22, 23, 24, 27, 29, 37, 41):
            kinds[i] = missing
        pending = {
            "amount-to-ui-amount-scaled-pending": 1020,
            "amount-to-ui-amount-interest-pending": 1020,
            "amount-to-ui-amount-scaled-cleared-pending":
                2020,
            "amount-to-ui-amount-interest-after-clear":
                2020,
        }
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "combo_mint": "combo",
            "combo_reversed_mint": "combo-reversed",
            "combo_mint_len": 282,
            "interest_mint": "interest-mint",
            "interest_mint_len": 222,
            "scaled_mint": "scaled-mint",
            "scaled_mint_len": 226,
            "account_len": 165,
            "holder_account": "holder",
            "mint_authority_account": "mint-key",
            "new_key_account": "new-key",
            "combo_rate_authority_before": "multisig",
            "combo_multiplier_authority_before":
                "multisig",
            "combo_rate_authority_after": "new-key",
            "combo_multiplier_authority_after": None,
            "combo_rate_authority_decoded": "new-key",
            "combo_multiplier_authority_decoded": None,
            "combo_rate_after": 250,
            "combo_rate_decoded": 250,
            "combo_multiplier_after": 4.0,
            "combo_multiplier_decoded": 4.0,
            "rate_authority_before": "multisig",
            "multiplier_authority_before": "multisig",
            "rate_authority_after": None,
            "multiplier_authority_after": None,
            "rate_authority_decoded": None,
            "multiplier_authority_decoded": None,
            "initial_rate": 500,
            "updated_rate": 1000,
            "final_rate": 250,
            "initial_multiplier": 2.5,
            "scheduled_multiplier": 3.3,
            "cleared_multiplier": 6.25,
            "first_delay_seconds": 20,
            "cleared_delay_seconds": 20,
            "first_effective_timestamp": 1020,
            "cleared_effective_timestamp": 2020,
            "clock_at_start": 1000,
            "clock_at_end": 2020,
            "waits": [
                {"label": label,
                 "target_timestamp": target,
                 "clock_before_wait": target - 1,
                 "clock_after_wait": target}
                for label, target in (
                    ("amount-to-ui-amount-scaled"
                     "-after-effective", 1020),
                    ("amount-to-ui-amount-scaled-cleared"
                     "-after-effective", 2020))],
            "multiplier_after": 3.3,
            "multiplier_decoded": 3.3,
            "new_multiplier_after": 6.25,
            "new_multiplier_decoded": 6.25,
            "effective_timestamp_after": 2020,
            "effective_timestamp_decoded": 2020,
            "invalid_combination_error_code": 51,
            "not_initialized_error_code": 2,
            "invalid_scale_error_code": 66,
            "no_authority_error_code": 29,
            "authority_not_supported_error_code": 15,
            "supply_after": 1000007,
            "interest_src_amount_after": 899997,
            "interest_dst_amount_after": 100010,
            "scaled_src_amount_after": 899997,
            "scaled_dst_amount_after": 100010,
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "return_data_hex": (
                     ret.hex() if ret is not None
                     else None),
                 "return_match": True,
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "interest_match": True,
                 "clock_before_send": (
                     wait if wait is not None
                     else pending[label] - 1
                     if label in pending else 0),
                 "wait_until": wait,
                 "model": model}
                for (label, _ix, ok, _r, signers, model,
                     ret, wait), kind, code in zip(
                    cases, kinds, codes, strict=True)]}

    def test_multisig_interest_scaled_gate(self):
        gate = test_validator \
            ._multisig_interest_scaled_leg_ok
        leg = self._multisig_interest_scaled_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "multiplier_after": 6.25}))
        self.assertFalse(gate(
            {**leg, "new_multiplier_after": 3.3}))
        self.assertFalse(gate(
            {**leg, "supply_after": 1000008}))
        self.assertFalse(gate(
            {**leg, "invalid_combination_error_code": 50}))
        self.assertFalse(gate(
            {**leg, "not_initialized_error_code": 51}))
        self.assertFalse(gate(
            {**leg, "invalid_scale_error_code": 65}))
        self.assertFalse(gate(
            {**leg, "no_authority_error_code": 15}))
        self.assertFalse(gate(
            {**leg, "combo_mint_len": 283}))
        self.assertFalse(gate(
            {**leg, "interest_mint_len": 226}))
        self.assertFalse(gate(
            {**leg, "scaled_mint_len": 222}))
        self.assertFalse(gate(
            {**leg,
             "cleared_effective_timestamp": 1020}))
        self.assertFalse(gate(
            {**leg, "waits": leg["waits"][:1]}))
        self.assertFalse(gate(
            {**leg,
             "combo_multiplier_authority_decoded":
                 "new-key"}))
        self.assertFalse(gate(
            {**leg, "rate_authority_decoded": "new-key"}))

    def test_multisig_interest_scaled_mutations(self):
        gate = test_validator \
            ._multisig_interest_scaled_leg_ok
        leg = self._multisig_interest_scaled_leg()
        # A combo InitializeMint, a combo conversion, a
        # combo update or rotation, a below-threshold or
        # wrong-authority rate update or schedule, an
        # invalid multiplier, a former-multisig act after
        # a rotation, or an act after a clear succeeding
        # each fails.
        for index in (0, 1, 2, 4, 5, 7, 10, 12, 16, 22,
                      25, 27, 28, 30, 37, 39, 41, 43,
                      46, 48, 49):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # A combo re-initialize, a conversion, a
        # threshold rate update or schedule, a raw
        # transfer, a rotation, the schedule before the
        # clear, or a clear failing each fails.
        for index in (14, 15, 17, 18, 19, 20, 26, 31,
                      34, 35, 36, 38, 40, 42, 44, 45,
                      47, 50, 52, 53):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 51}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The combination reading as the uninitialized
        # refusal (Custom 2), the combo conversion
        # reading as the combination (Custom 51), the
        # combo update reading as the threshold refusal,
        # the invalid multiplier reading as the cleared
        # authority (Custom 29), the below-threshold
        # invalid update reading as the scale refusal
        # (Custom 66), a pending conversion answering at
        # the scheduled multiplier, an after-effective
        # conversion answering at the old one, a wait
        # that starts past its boundary, a pending
        # conversion sent at its boundary, or a refusal
        # that moved state each fail.
        for index, kind, code in (
                (0, "Custom", 2), (2, "Custom", 51),
                (7, "MissingRequiredSignature", None),
                (30, "Custom", 29),
                (29, "Custom", 66)):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_kind": kind,
                     "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "332e33"}
                if i == 32 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "322e35"}
                if i == 36 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "waits": [
                {**wait,
                 "clock_before_wait":
                     wait["target_timestamp"]}
                if i == 0 else wait
                for i, wait in enumerate(leg["waits"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "clock_before_send": 1020}
                if i == 32 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 46 else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_pausable_scaled_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "mint_key",
                 "new_key", "multisig", "mint", "src",
                 "dst")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=201)}

    def _multisig_pausable_scaled_cases(self):
        # The stub clock answers at the two schedule
        # points only, so the effective timestamps are
        # the stub values plus each schedule's delay:
        # 1020 and 2020.
        times = iter([1000, 2000])
        addresses = \
            self._multisig_pausable_scaled_addresses()
        return list(test_validator
                    .multisig_pausable_scaled_cases(
                        addresses,
                        lambda: next(times)))

    def test_multisig_pausable_scaled_shapes(self):
        addresses = \
            self._multisig_pausable_scaled_addresses()
        cases = self._multisig_pausable_scaled_cases()
        self.assertEqual(len(cases), 54)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m, _e, _w
                in cases), 25)
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        self.assertTrue(all(
            ix[0] == token_2022
            for _l, ix, _ok, _r, _s, _m, _e, _w in cases))
        # Refusals leave the model untouched and answer
        # no return data.
        for (_l, _ix, ok, _r, _s, model, ret, _w), prev \
                in zip(cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
                self.assertIsNone(ret)
        # The mint pauses at 11, schedules while paused
        # at 26, resumes at 33, pauses again by the new
        # authority at 42, and ends paused past both
        # clears.
        self.assertEqual(
            [cases[i][5]["paused"]
             for i in (0, 10, 11, 26, 32, 33, 41, 42, 53)],
            [False, False, True, True, True, False,
             False, True, True])
        # The stored multiplier stays 2.5 while 3.3 is
        # pending and after it takes effect, moves to
        # 4.0 on the update after the pause rotation,
        # and stays there after 6.25 fires past the
        # clear.
        self.assertEqual(
            [cases[i][5]["multiplier"]
             for i in (0, 26, 29, 36, 37, 41, 46, 53)],
            [2.5, 2.5, 2.5, 2.5, 4.0, 4.0, 4.0, 4.0])
        self.assertEqual(
            [cases[i][5]["new_multiplier"]
             for i in (26, 37, 41, 53)],
            [3.3, 4.0, 6.25, 6.25])
        self.assertEqual(
            [cases[i][5][
                "new_multiplier_effective_timestamp"]
             for i in (26, 37, 41, 53)],
            [1020, 0, 2020, 2020])
        # Each authority rotates to the plain key and
        # clears independently, multiplier first.
        self.assertEqual(
            [cases[i][5]["pause_authority"]
             for i in (0, 34, 35, 46, 47, 53)],
            ["multisig", "multisig", "new_key",
             "new_key", None, None])
        self.assertEqual(
            [cases[i][5]["multiplier_authority"]
             for i in (0, 38, 39, 42, 43, 53)],
            ["multisig", "multisig", "new_key",
             "new_key", None, None])
        # The waits poll the clock past each boundary
        # before the after-effective conversions, both
        # while paused, and no other case waits.
        self.assertEqual(
            [(i, cases[i][7]) for i in range(len(cases))
             if cases[i][7] is not None],
            [(29, 1020), (46, 2020)])
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1000007)
        self.assertEqual(final["src_amount"], 889994)
        self.assertEqual(final["dst_amount"], 110013)
        # Pause is [44, 1] and Resume [44, 2], accounts
        # the mint writable, the multisig authority
        # unsigned, then the member signer accounts.
        self.assertEqual(cases[11][1][2], bytes([44, 1]))
        self.assertEqual(
            cases[11][1][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        self.assertEqual(cases[33][1][2], bytes([44, 2]))
        # Scheduling is UpdateMultiplier [43, 1] plus
        # the f64 and the i64 effective timestamp; the
        # refusal shapes name the far-future timestamp
        # instead.
        self.assertEqual(
            cases[26][1][2],
            bytes([43, 1]) + struct.pack("<dq", 3.3, 1020))
        self.assertEqual(
            cases[19][1][2],
            bytes([43, 1])
            + struct.pack("<dq", 3.3, 4102444800))
        self.assertEqual(
            cases[25][1][2],
            bytes([43, 1]) + struct.pack("<dq", 0.0, 0))
        # The plain transfer names no mint; the checked
        # transfer is [12] plus amount and decimals.
        self.assertEqual(
            cases[3][1][1],
            [(addresses["src"], False, True),
             (addresses["dst"], False, True),
             (addresses["holder"], False, False),
             (addresses["holder"], True, False)])
        self.assertEqual(
            cases[4][1][2],
            bytes([12]) + struct.pack("<Q", 100003)
            + bytes([behavior.DECIMALS]))
        # Rotations and clears are SetAuthority types
        # 16 (pause) and 15 (multiplier), the clear
        # carrying the COption tag alone.
        self.assertEqual(
            cases[35][1][2],
            bytes([6, 16, 1]) + addresses["new_key"])
        self.assertEqual(
            cases[39][1][2],
            bytes([6, 15, 1]) + addresses["new_key"])
        self.assertEqual(cases[43][1][2], bytes([6, 15, 0]))
        self.assertEqual(cases[47][1][2], bytes([6, 16, 0]))
        # Conversions and the account size answer exact
        # return bytes before, during, and after the
        # pause, truncation included.
        self.assertEqual(cases[0][6], b"2.5")
        self.assertEqual(
            cases[1][6], struct.pack("<Q", 999999))
        self.assertEqual(
            cases[2][6], struct.pack("<Q", 170))
        self.assertEqual(cases[5][6], b"2.249992")
        self.assertEqual(cases[17][6], b"2.249992")
        self.assertEqual(cases[27][6], b"2.5")
        self.assertEqual(cases[29][6], b"3.3")
        self.assertEqual(cases[38][6], b"4")
        self.assertEqual(cases[44][6], b"4")
        self.assertEqual(cases[46][6], b"6.25")
        self.assertEqual(cases[51][6], b"6.25")

    def test_multisig_pausable_scaled_layout(self):
        addresses = \
            self._multisig_pausable_scaled_addresses()
        cases = self._multisig_pausable_scaled_cases()
        pubkeys = {role: addresses[role] for role in
                   ("multisig", "mint_key", "new_key")}

        def mint_bytes(index):
            return test_validator \
                .pausable_scaled_mint_bytes(
                    cases[index][5], pubkeys)

        # Mint initial (0), scheduled while paused
        # (26), and final (53): 263 bytes, zero padding
        # to the account-type byte at 165, then the
        # ScaledUiAmount TLV and the Pausable TLV in
        # initialization order.
        for index in (0, 26, 53):
            data = mint_bytes(index)
            self.assertEqual(len(data), 263)
            self.assertEqual(data[82:165], bytes(83))
            self.assertEqual(data[165], 1)
            self.assertEqual(
                data[166:170],
                struct.pack("<HH", 25, 56))
            self.assertEqual(
                data[226:230],
                struct.pack("<HH", 26, 33))
        self.assertEqual(
            test_validator.pausable_scaled_mint_decode(
                mint_bytes(0)),
            {"multiplier_authority": addresses["multisig"],
             "multiplier": 2.5,
             "new_multiplier_effective_timestamp": 0,
             "new_multiplier": 2.5,
             "pause_authority": addresses["multisig"],
             "paused": 0})
        self.assertEqual(
            test_validator.pausable_scaled_mint_decode(
                mint_bytes(26)),
            {"multiplier_authority": addresses["multisig"],
             "multiplier": 2.5,
             "new_multiplier_effective_timestamp": 1020,
             "new_multiplier": 3.3,
             "pause_authority": addresses["multisig"],
             "paused": 1})
        self.assertEqual(
            test_validator.pausable_scaled_mint_decode(
                mint_bytes(53)),
            {"multiplier_authority": None,
             "multiplier": 4.0,
             "new_multiplier_effective_timestamp": 2020,
             "new_multiplier": 6.25,
             "pause_authority": None,
             "paused": 1})
        self.assertEqual(
            mint_bytes(53)[165:].hex(),
            "01" + "19003800" + "00" * 32
            + struct.pack("<dqd", 4.0, 2020, 6.25).hex()
            + "1a002100" + "00" * 32 + "01")
        # A truncated or mistyped tail decodes as None.
        self.assertIsNone(
            test_validator.pausable_scaled_mint_decode(
                mint_bytes(53)[:-1]))
        self.assertIsNone(
            test_validator.pausable_scaled_mint_decode(
                mint_bytes(53)[:226]
                + struct.pack("<HH", 25, 33)
                + mint_bytes(53)[230:]))
        decoded_mint = behavior.decode_mint(mint_bytes(53))
        self.assertEqual(decoded_mint["supply"], 1000007)
        self.assertEqual(
            decoded_mint["mint_authority"],
            chain.b58encode(addresses["mint_key"]))
        # Accounts carry only the PausableAccount tail:
        # 170 bytes, type byte 2, the zero-length
        # type-27 TLV.
        account = test_validator.pausable_account_bytes(
            addresses["mint"], addresses["holder"],
            110013, 1)
        self.assertEqual(len(account), 170)
        self.assertEqual(account[165], 2)
        self.assertEqual(
            account[166:],
            struct.pack("<HH", 27, 0))

    def _multisig_pausable_scaled_leg(self):
        cases = self._multisig_pausable_scaled_cases()
        missing = "MissingRequiredSignature"
        kinds = [None] * 54
        codes = [None] * 54
        for i in (6, 7, 8, 9, 19, 20, 21, 22, 24, 31):
            kinds[i] = missing
        for i, code in ((3, 31), (10, 4), (13, 67),
                        (14, 31), (15, 67), (16, 67),
                        (23, 4), (25, 66), (28, 67),
                        (30, 67), (32, 4), (36, 4),
                        (40, 4), (45, 67), (48, 15),
                        (49, 29), (50, 15), (52, 31),
                        (53, 67)):
            kinds[i] = "Custom"
            codes[i] = code
        pending = {
            "amount-to-ui-amount-pending-while-paused":
                1020,
            "transfer-checked-pending-while-paused": 1020,
            "pause-by-new-authority": 2020,
            "clear-multiplier-authority-while-paused":
                2020,
            "amount-to-ui-amount-cleared-pending"
            "-while-paused": 2020,
            "transfer-checked-cleared-pending"
            "-while-paused": 2020,
        }
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "src": "src", "dst": "dst",
            "mint_len": 263, "account_len": 170,
            "src_owner": "holder", "dst_owner": "holder",
            "holder_account": "holder",
            "mint_authority_account": "mint-key",
            "new_key_account": "new-key",
            "pause_authority_before": "multisig",
            "multiplier_authority_before": "multisig",
            "pause_authority_after": None,
            "multiplier_authority_after": None,
            "pause_authority_decoded": None,
            "multiplier_authority_decoded": None,
            "paused_after": True, "paused_decoded": 1,
            "initial_multiplier": 2.5,
            "scheduled_multiplier": 3.3,
            "updated_multiplier": 4.0,
            "cleared_multiplier": 6.25,
            "first_delay_seconds": 20,
            "cleared_delay_seconds": 20,
            "first_effective_timestamp": 1020,
            "cleared_effective_timestamp": 2020,
            "clock_at_start": 1000,
            "clock_at_end": 2020,
            "waits": [
                {"label": label,
                 "target_timestamp": target,
                 "clock_before_wait": target - 1,
                 "clock_after_wait": target}
                for label, target in (
                    ("amount-to-ui-amount-after-effective"
                     "-while-paused", 1020),
                    ("amount-to-ui-amount-cleared"
                     "-after-effective-while-paused",
                     2020))],
            "multiplier_after": 4.0,
            "multiplier_decoded": 4.0,
            "new_multiplier_after": 6.25,
            "new_multiplier_decoded": 6.25,
            "effective_timestamp_after": 2020,
            "effective_timestamp_decoded": 2020,
            "mint_paused_error_code": 67,
            "mint_required_error_code": 31,
            "invalid_scale_error_code": 66,
            "no_authority_error_code": 29,
            "authority_not_supported_error_code": 15,
            "supply_after": 1000007,
            "src_amount_after": 889994,
            "dst_amount_after": 110013,
            "src_tail_hex": "021b000000",
            "dst_tail_hex": "021b000000",
            "mint_tail_hex":
                "01" + "19003800" + "00" * 32
                + struct.pack(
                    "<dqd", 4.0, 2020, 6.25).hex()
                + "1a002100" + "00" * 32 + "01",
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "return_data_hex": (
                     ret.hex() if ret is not None
                     else None),
                 "return_match": True,
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "clock_before_send": (
                     wait if wait is not None
                     else pending[label] - 1
                     if label in pending else 0),
                 "wait_until": wait,
                 "model": model}
                for (label, _ix, ok, _r, signers, model,
                     ret, wait), kind, code in zip(
                    cases, kinds, codes, strict=True)]}

    def test_multisig_pausable_scaled_gate(self):
        gate = test_validator \
            ._multisig_pausable_scaled_leg_ok
        leg = self._multisig_pausable_scaled_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "multiplier_after": 6.25}))
        self.assertFalse(gate(
            {**leg, "new_multiplier_after": 4.0}))
        self.assertFalse(gate(
            {**leg, "paused_after": False}))
        self.assertFalse(gate(
            {**leg, "paused_decoded": 0}))
        self.assertFalse(gate(
            {**leg, "supply_after": 1000008}))
        self.assertFalse(gate(
            {**leg, "mint_paused_error_code": 31}))
        self.assertFalse(gate(
            {**leg, "mint_required_error_code": 67}))
        self.assertFalse(gate(
            {**leg, "invalid_scale_error_code": 65}))
        self.assertFalse(gate(
            {**leg, "no_authority_error_code": 15}))
        self.assertFalse(gate(
            {**leg,
             "authority_not_supported_error_code": 29}))
        self.assertFalse(gate(
            {**leg, "mint_len": 264}))
        self.assertFalse(gate(
            {**leg, "account_len": 165}))
        self.assertFalse(gate(
            {**leg,
             "cleared_effective_timestamp": 1020}))
        self.assertFalse(gate(
            {**leg, "waits": leg["waits"][:1]}))
        self.assertFalse(gate(
            {**leg, "pause_authority_decoded": "new-key"}))

    def test_multisig_pausable_scaled_mutations(self):
        gate = test_validator \
            ._multisig_pausable_scaled_leg_ok
        leg = self._multisig_pausable_scaled_leg()
        # A plain or paused transfer, mint, or burn, a
        # below-threshold or wrong-authority pause,
        # resume, or schedule, an invalid multiplier, a
        # former-multisig act after a rotation, or an
        # act after a clear succeeding each fails.
        for index in (3, 6, 8, 10, 13, 14, 15, 16, 19,
                      23, 24, 25, 28, 30, 31, 32, 36,
                      40, 45, 48, 49, 50, 52, 53):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # A conversion, a checked transfer, a threshold
        # pause, resume, schedule, or update, a
        # rotation, the schedule before the clear, or a
        # clear failing each fails.
        for index in (0, 1, 2, 4, 5, 11, 12, 17, 18,
                      26, 27, 29, 33, 34, 35, 37, 38,
                      39, 41, 42, 43, 44, 46, 47, 51):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 67}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The plain transfer reading as the paused
        # refusal (Custom 67), the paused transfer
        # reading as the missing mint (Custom 31), the
        # invalid multiplier reading as the cleared
        # authority (Custom 29), the below-threshold
        # invalid update reading as the scale refusal
        # (Custom 66), the resume after the clear
        # reading as the no-authority refusal (Custom
        # 29), a pending conversion answering at the
        # scheduled multiplier, an after-effective
        # conversion answering at the old one, a wait
        # that starts past its boundary, a pending
        # transfer sent at its boundary, or a refusal
        # that moved state each fail.
        for index, kind, code in (
                (3, "Custom", 67), (13, "Custom", 31),
                (25, "Custom", 29),
                (24, "Custom", 66),
                (48, "Custom", 29)):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_kind": kind,
                     "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "332e33"}
                if i == 27 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "322e35"}
                if i == 29 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "waits": [
                {**wait,
                 "clock_before_wait":
                     wait["target_timestamp"]}
                if i == 0 else wait
                for i, wait in enumerate(leg["waits"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "clock_before_send": 1020}
                if i == 28 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 45 else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_nontransferable_scaled_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "mint_key",
                 "new_key", "payer", "ata_owner",
                 "multisig", "mint", "src", "dst", "ata")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=201)}

    def _multisig_nontransferable_scaled_cases(self):
        # The stub clock answers at the two schedule
        # points only, so the effective timestamps are
        # the stub values plus each schedule's delay:
        # 1020 and 2020.
        times = iter([1000, 2000])
        addresses = \
            self._multisig_nontransferable_scaled_addresses()
        return list(test_validator
                    .multisig_nontransferable_scaled_cases(
                        addresses,
                        lambda: next(times)))

    def test_multisig_nontransferable_scaled_shapes(self):
        addresses = \
            self._multisig_nontransferable_scaled_addresses()
        cases = self._multisig_nontransferable_scaled_cases()
        self.assertEqual(len(cases), 54)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m, _e, _w
                in cases), 25)
        # Every instruction targets Token-2022 except
        # the two ATA creations.
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        ata_program = chain.b58decode(
            test_validator.ATA_PROGRAM_ID)
        self.assertTrue(all(
            ix[0] == (ata_program if i in (14, 17)
                      else token_2022)
            for i, (_l, ix, _ok, _r, _s, _m, _e, _w)
            in enumerate(cases)))
        # Refusals leave the model untouched and answer
        # no return data.
        for (_l, _ix, ok, _r, _s, model, ret, _w), prev \
                in zip(cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
                self.assertIsNone(ret)
        # The stored multiplier stays 2.5 while 3.3 is
        # pending and after it takes effect, folds to
        # 3.3 when 6.25 is scheduled past it, and stays
        # there after 6.25 fires past the clear.
        self.assertEqual(
            [cases[i][5]["multiplier"]
             for i in (0, 26, 29, 37, 38, 42, 53)],
            [2.5, 2.5, 2.5, 2.5, 3.3, 3.3, 3.3])
        self.assertEqual(
            [cases[i][5]["new_multiplier"]
             for i in (26, 38, 53)],
            [3.3, 6.25, 6.25])
        self.assertEqual(
            [cases[i][5][
                "new_multiplier_effective_timestamp"]
             for i in (26, 38, 53)],
            [1020, 2020, 2020])
        # The multiplier authority rotates to the plain
        # key and then clears.
        self.assertEqual(
            [cases[i][5]["multiplier_authority"]
             for i in (0, 35, 36, 38, 39, 53)],
            ["multisig", "multisig", "new_key",
             "new_key", None, None])
        # The delegate is approved and revoked twice,
        # before and after the clear; the ATA exists
        # from its creation on.
        self.assertEqual(
            [cases[i][5]["src_delegate"]
             for i in (6, 7, 9, 51, 52, 53)],
            [None, "mallory", None,
             None, "mallory", None])
        self.assertEqual(
            [cases[i][5]["ata_exists"]
             for i in (13, 14, 53)],
            [False, True, True])
        # The waits poll the clock past each boundary
        # before the after-effective conversions, and
        # no other case waits.
        self.assertEqual(
            [(i, cases[i][7]) for i in range(len(cases))
             if cases[i][7] is not None],
            [(29, 1020), (42, 2020)])
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1128000)
        self.assertEqual(final["src_amount"], 990000)
        self.assertEqual(final["dst_amount"], 103000)
        self.assertEqual(final["ata_amount"], 35000)
        # Re-initializing is [32] for NonTransferable
        # and [43, 0] plus the authority and multiplier
        # for ScaledUiAmount, the mint alone writable.
        self.assertEqual(cases[3][1][2], bytes([32]))
        self.assertEqual(
            cases[3][1][1],
            [(addresses["mint"], False, True)])
        self.assertEqual(
            cases[4][1][2],
            bytes([43, 0]) + addresses["multisig"]
            + struct.pack("<d", 2.5))
        # The plain transfer names no mint; the checked
        # transfer is [12] plus amount and decimals.
        self.assertEqual(
            cases[5][1][1],
            [(addresses["src"], False, True),
             (addresses["dst"], False, True),
             (addresses["holder"], False, False),
             (addresses["holder"], True, False)])
        self.assertEqual(
            cases[6][1][2],
            bytes([12]) + struct.pack("<Q", 111111)
            + bytes([behavior.DECIMALS]))
        # Scheduling is UpdateMultiplier [43, 1] plus
        # the f64 and the i64 effective timestamp; the
        # refusal shapes name the far-future timestamp
        # instead.
        self.assertEqual(
            cases[26][1][2],
            bytes([43, 1]) + struct.pack("<dq", 3.3, 1020))
        self.assertEqual(
            cases[19][1][2],
            bytes([43, 1])
            + struct.pack("<dq", 3.3, 4102444800))
        self.assertEqual(
            cases[25][1][2],
            bytes([43, 1]) + struct.pack("<dq", 0.0, 0))
        # Rotation and clears are SetAuthority type 15,
        # the clear carrying the COption tag alone; the
        # owner reassignment is type 2.
        self.assertEqual(
            cases[36][1][2],
            bytes([6, 15, 1]) + addresses["new_key"])
        self.assertEqual(cases[39][1][2], bytes([6, 15, 0]))
        self.assertEqual(
            cases[10][1][2],
            bytes([6, 2, 1]) + addresses["mallory"])
        # Conversions, the account size, and the ATA
        # creation answer exact return bytes, truncation
        # included.
        self.assertEqual(cases[0][6], b"2.5")
        self.assertEqual(
            cases[1][6], struct.pack("<Q", 999999))
        self.assertEqual(
            cases[2][6], struct.pack("<Q", 174))
        self.assertEqual(
            cases[14][6], struct.pack("<Q", 174))
        self.assertEqual(cases[18][6], b"2.249992")
        self.assertEqual(cases[27][6], b"2.5")
        self.assertEqual(cases[29][6], b"3.3")
        self.assertEqual(cases[40][6], b"3.3")
        self.assertEqual(cases[42][6], b"6.25")
        self.assertEqual(cases[46][6], b"6.25")
        self.assertEqual(
            cases[47][6], struct.pack("<Q", 1000000))

    def test_multisig_nontransferable_scaled_layout(self):
        addresses = \
            self._multisig_nontransferable_scaled_addresses()
        cases = self._multisig_nontransferable_scaled_cases()
        pubkeys = {role: addresses[role] for role in
                   ("multisig", "mint_key", "new_key")}

        def mint_bytes(index):
            return test_validator \
                .nontransferable_scaled_mint_bytes(
                    cases[index][5], pubkeys)

        # Mint initial (0), scheduled (26), and final
        # (53): 230 bytes, zero padding to the
        # account-type byte at 165, then the empty
        # NonTransferable TLV and the ScaledUiAmount
        # TLV in initialization order.
        for index in (0, 26, 53):
            data = mint_bytes(index)
            self.assertEqual(len(data), 230)
            self.assertEqual(data[82:165], bytes(83))
            self.assertEqual(data[165], 1)
            self.assertEqual(
                data[166:170],
                struct.pack("<HH", 9, 0))
            self.assertEqual(
                data[170:174],
                struct.pack("<HH", 25, 56))
        self.assertEqual(
            test_validator
            .nontransferable_scaled_mint_decode(
                mint_bytes(0)),
            {"multiplier_authority": addresses["multisig"],
             "multiplier": 2.5,
             "new_multiplier_effective_timestamp": 0,
             "new_multiplier": 2.5})
        self.assertEqual(
            test_validator
            .nontransferable_scaled_mint_decode(
                mint_bytes(26)),
            {"multiplier_authority": addresses["multisig"],
             "multiplier": 2.5,
             "new_multiplier_effective_timestamp": 1020,
             "new_multiplier": 3.3})
        self.assertEqual(
            test_validator
            .nontransferable_scaled_mint_decode(
                mint_bytes(53)),
            {"multiplier_authority": None,
             "multiplier": 3.3,
             "new_multiplier_effective_timestamp": 2020,
             "new_multiplier": 6.25})
        self.assertEqual(
            mint_bytes(53)[165:].hex(),
            "01" + "09000000" + "19003800" + "00" * 32
            + struct.pack("<dqd", 3.3, 2020, 6.25).hex())
        # A truncated or mistyped tail decodes as None.
        self.assertIsNone(
            test_validator
            .nontransferable_scaled_mint_decode(
                mint_bytes(53)[:-1]))
        self.assertIsNone(
            test_validator
            .nontransferable_scaled_mint_decode(
                mint_bytes(53)[:166]
                + struct.pack("<HH", 25, 0)
                + mint_bytes(53)[170:]))
        decoded_mint = behavior.decode_mint(mint_bytes(53))
        self.assertEqual(decoded_mint["supply"], 1128000)
        self.assertEqual(
            decoded_mint["mint_authority"],
            chain.b58encode(addresses["mint_key"]))
        # Accounts carry the NonTransferableAccount and
        # ImmutableOwner tails: 174 bytes, type byte 2,
        # the plain pair in that order and the ATA pair
        # reversed.
        account = test_validator \
            .nontransferable_account_bytes(
                addresses["mint"], addresses["holder"],
                990000)
        self.assertEqual(len(account), 174)
        self.assertEqual(account[165], 2)
        self.assertEqual(
            account[166:],
            struct.pack("<HH", 13, 0)
            + struct.pack("<HH", 7, 0))
        ata = test_validator.nontransferable_account_bytes(
            addresses["mint"], addresses["ata_owner"],
            35000, ata=True)
        self.assertEqual(len(ata), 174)
        self.assertEqual(
            ata[166:],
            struct.pack("<HH", 7, 0)
            + struct.pack("<HH", 13, 0))

    def _multisig_nontransferable_scaled_leg(self):
        cases = self._multisig_nontransferable_scaled_cases()
        missing = "MissingRequiredSignature"
        kinds = [None] * 54
        codes = [None] * 54
        for i in (19, 20, 21, 22, 24, 32, 33, 34):
            kinds[i] = missing
        for i, code in ((3, 6), (4, 6), (5, 37), (6, 37),
                        (8, 37), (10, 34), (16, 37),
                        (23, 4), (25, 66), (28, 37),
                        (30, 37), (31, 37), (35, 4),
                        (37, 4), (41, 37), (43, 29),
                        (44, 15), (45, 15), (48, 37),
                        (49, 37)):
            kinds[i] = "Custom"
            codes[i] = code
        kinds[17] = "IllegalOwner"
        pending = {
            "amount-to-ui-amount-pending": 1020,
            "transfer-checked-pending": 1020,
            "clear-multiplier-authority": 2020,
            "amount-to-ui-amount-cleared-pending": 2020,
            "transfer-checked-cleared-pending": 2020,
        }
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "src": "src", "dst": "dst",
            "ata": "ata",
            "mint_len": 230, "account_len": 174,
            "ata_len": 174,
            "src_owner": "holder", "dst_owner": "holder",
            "ata_owner": "ata-owner",
            "holder_account": "holder",
            "mint_authority_account": "mint-key",
            "new_key_account": "new-key",
            "multiplier_authority_before": "multisig",
            "multiplier_authority_after": None,
            "multiplier_authority_decoded": None,
            "initial_multiplier": 2.5,
            "scheduled_multiplier": 3.3,
            "cleared_multiplier": 6.25,
            "first_delay_seconds": 20,
            "cleared_delay_seconds": 20,
            "first_effective_timestamp": 1020,
            "cleared_effective_timestamp": 2020,
            "clock_at_start": 1000,
            "clock_at_end": 2020,
            "waits": [
                {"label": label,
                 "target_timestamp": target,
                 "clock_before_wait": target - 1,
                 "clock_after_wait": target}
                for label, target in (
                    ("amount-to-ui-amount-after-effective",
                     1020),
                    ("amount-to-ui-amount-cleared"
                     "-after-effective", 2020))],
            "multiplier_after": 3.3,
            "multiplier_decoded": 3.3,
            "new_multiplier_after": 6.25,
            "new_multiplier_decoded": 6.25,
            "effective_timestamp_after": 2020,
            "effective_timestamp_decoded": 2020,
            "non_transferable_error_code": 37,
            "immutable_owner_error_code": 34,
            "already_in_use_error_code": 6,
            "invalid_scale_error_code": 66,
            "no_authority_error_code": 29,
            "authority_not_supported_error_code": 15,
            "supply_after": 1128000,
            "src_amount_after": 990000,
            "dst_amount_after": 103000,
            "ata_amount_after": 35000,
            "src_tail_hex": "020d00000007000000",
            "dst_tail_hex": "020d00000007000000",
            "ata_tail_hex": "02070000000d000000",
            "mint_tail_hex":
                "01" + "09000000" + "19003800" + "00" * 32
                + struct.pack(
                    "<dqd", 3.3, 2020, 6.25).hex(),
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "return_data_hex": (
                     ret.hex() if ret is not None
                     else None),
                 "return_match": True,
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "clock_before_send": (
                     wait if wait is not None
                     else pending[label] - 1
                     if label in pending else 0),
                 "wait_until": wait,
                 "model": model}
                for (label, _ix, ok, _r, signers, model,
                     ret, wait), kind, code in zip(
                    cases, kinds, codes, strict=True)]}

    def test_multisig_nontransferable_scaled_gate(self):
        gate = test_validator \
            ._multisig_nontransferable_scaled_leg_ok
        leg = self._multisig_nontransferable_scaled_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "multiplier_after": 2.5}))
        self.assertFalse(gate(
            {**leg, "new_multiplier_after": 3.3}))
        self.assertFalse(gate(
            {**leg, "supply_after": 1128001}))
        self.assertFalse(gate(
            {**leg, "non_transferable_error_code": 31}))
        self.assertFalse(gate(
            {**leg, "immutable_owner_error_code": 37}))
        self.assertFalse(gate(
            {**leg, "already_in_use_error_code": 15}))
        self.assertFalse(gate(
            {**leg, "invalid_scale_error_code": 65}))
        self.assertFalse(gate(
            {**leg, "no_authority_error_code": 15}))
        self.assertFalse(gate(
            {**leg,
             "authority_not_supported_error_code": 29}))
        self.assertFalse(gate(
            {**leg, "mint_len": 231}))
        self.assertFalse(gate(
            {**leg, "account_len": 165}))
        self.assertFalse(gate(
            {**leg, "ata_len": 170}))
        self.assertFalse(gate(
            {**leg,
             "cleared_effective_timestamp": 1020}))
        self.assertFalse(gate(
            {**leg, "waits": leg["waits"][:1]}))
        self.assertFalse(gate(
            {**leg,
             "multiplier_authority_decoded": "new-key"}))

    def test_multisig_nontransferable_scaled_mutations(self):
        gate = test_validator \
            ._multisig_nontransferable_scaled_leg_ok
        leg = self._multisig_nontransferable_scaled_leg()
        # A re-initialize, a plain, checked, delegate,
        # or ATA transfer, an owner reassignment, a
        # second ATA creation, a below-threshold or
        # wrong-authority schedule or rotation, an
        # invalid multiplier, a former-multisig update,
        # or an act after the clear succeeding each
        # fails.
        for index in (3, 4, 5, 6, 8, 10, 16, 17, 19,
                      23, 24, 25, 28, 30, 31, 32, 35,
                      37, 41, 43, 44, 45, 48, 49):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # A conversion, an approve, a revoke, a mint, a
        # burn, the ATA creation, a threshold schedule,
        # a rotation, the schedule before the clear, or
        # the clear failing each fails.
        for index in (0, 1, 2, 7, 9, 11, 12, 13, 14,
                      15, 18, 26, 27, 29, 36, 38, 39,
                      40, 42, 46, 47, 50, 51, 52, 53):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 37}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The plain transfer reading as the missing
        # mint (Custom 31), the owner reassignment
        # reading as the movement ban (Custom 37), the
        # invalid multiplier reading as the cleared
        # authority (Custom 29), the below-threshold
        # invalid update reading as the scale refusal
        # (Custom 66), the update after the clear
        # reading as the not-supported refusal (Custom
        # 15), a pending conversion answering at the
        # scheduled multiplier, an after-effective
        # conversion answering at the old one, a wait
        # that starts past its boundary, a pending
        # transfer sent at its boundary, or a refusal
        # that moved state each fail.
        for index, kind, code in (
                (5, "Custom", 31), (10, "Custom", 37),
                (25, "Custom", 29),
                (24, "Custom", 66),
                (43, "Custom", 15)):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_kind": kind,
                     "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "332e33"}
                if i == 27 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "322e35"}
                if i == 29 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "waits": [
                {**wait,
                 "clock_before_wait":
                     wait["target_timestamp"]}
                if i == 0 else wait
                for i, wait in enumerate(leg["waits"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "clock_before_send": 1020}
                if i == 28 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 41 else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def test_multisig_pausable_default_state_shapes(self):
        addresses = \
            self._multisig_pausable_default_state_addresses()
        cases = test_validator \
            .multisig_pausable_default_state_cases(addresses)
        self.assertEqual(len(cases), 75)
        self.assertEqual(
            sum(ok for _l, _ixs, ok, _r, _s, _m in cases),
            20)
        # Every instruction targets Token-2022 or the
        # system program (creating the late account,
        # case 39, then InitializeAccount3).
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        system = chain.b58decode(
            test_validator.SYSTEM_PROGRAM)
        self.assertTrue(all(
            ix[0] in (token_2022, system)
            for _l, ixs, _ok, _r, _s, _m in cases
            for ix in ixs))
        self.assertEqual(cases[39][1][0][0], system)
        self.assertEqual(cases[39][1][1][0], token_2022)
        # Refusals leave the model untouched.
        for (_l, _ixs, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        # The mint pauses at 20, thaws the destination
        # while paused at 30, updates the default at 38
        # and back at 42, resumes at 45, pauses again
        # at 47, clears the freeze authority at 53 and
        # the pause authority at 63, and closes the
        # late account and spare at 73 and 74.
        self.assertEqual(
            [cases[i][5]["paused"]
             for i in (0, 19, 20, 44, 45, 46, 47, 74)],
            [False, False, True, True, False, False,
             True, True])
        self.assertEqual(
            [cases[i][5]["dst_state"]
             for i in (0, 6, 7, 9, 29, 30, 32, 74)],
            [2, 2, 1, 2, 2, 1, 2, 2])
        self.assertEqual(
            [cases[i][5]["default_state"]
             for i in (0, 37, 38, 41, 42, 74)],
            [2, 2, 1, 1, 2, 2])
        self.assertEqual(
            [cases[i][5]["freeze_authority"]
             for i in (52, 53)],
            ["multisig", None])
        self.assertEqual(
            [cases[i][5]["pause_authority"]
             for i in (62, 63)],
            ["multisig", None])
        self.assertEqual(
            [cases[i][5]["late_exists"]
             for i in (38, 39)],
            [False, True])
        self.assertEqual(cases[39][5]["late_state"], 1)
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1000000)
        self.assertEqual(final["src_amount"], 876543)
        self.assertEqual(final["dst_amount"], 123457)
        self.assertTrue(final["spare_closed"])
        self.assertTrue(final["late_closed"])
        # Pause is [44, 1] on the mint writable, the
        # multisig pause authority unsigned, then the
        # member signer accounts; the unsigned form
        # lists the multisig itself unsigned among the
        # signer accounts beside one member.
        self.assertEqual(cases[20][1][0][2], bytes([44, 1]))
        self.assertEqual(
            cases[20][1][0][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        self.assertEqual(
            cases[18][1][0][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False)])
        self.assertEqual(cases[45][1][0][2], bytes([44, 2]))
        # Thaw is [11] and freeze [10];
        # UpdateDefaultAccountState is [28, 1, state]
        # on the mint writable, the freeze authority,
        # then the members, both ways while paused.
        self.assertEqual(cases[30][1][0][2], bytes([11]))
        self.assertEqual(cases[32][1][0][2], bytes([10]))
        self.assertEqual(cases[38][1][0][2],
                         bytes([28, 1, 1]))
        self.assertEqual(cases[42][1][0][2],
                         bytes([28, 1, 2]))
        self.assertEqual(
            cases[38][1][0][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_b"], True, False),
             (addresses["member_c"], True, False)])
        # Clearing the freeze authority is SetAuthority
        # type 1 to none and clearing the pause
        # authority type 16 to none, on the mint.
        self.assertEqual(cases[53][1][0][2],
                         bytes([6, 1, 0]))
        self.assertEqual(cases[63][1][0][2],
                         bytes([6, 16, 0]))
        # The paused-against-frozen transfers in (21),
        # out (22), and double-stranded in (66) are
        # the same checked transfer shape, so only the
        # direction and account state differ; the plain
        # form (23) carries no mint account.
        self.assertEqual(cases[21][1][0][2],
                         cases[66][1][0][2])
        self.assertEqual(
            cases[21][1][0][2],
            bytes([12]) + struct.pack("<Q", 111111)
            + bytes([behavior.DECIMALS]))
        self.assertEqual(
            cases[23][1][0][2],
            bytes([3]) + struct.pack("<Q", 111111))
        self.assertEqual(
            [account for account, _s, _w
             in cases[23][1][0][1]],
            [addresses["src"], addresses["dst"],
             addresses["holder"], addresses["holder"]])
        # The late account is created at 170 bytes for
        # the modeled rent, owned by Token-2022, then
        # InitializeAccount3 names the holder owner.
        self.assertEqual(
            cases[39][1][0][2],
            struct.pack("<IQQ", 0, 767280, 170)
            + token_2022)
        self.assertEqual(
            cases[39][1][1][2],
            bytes([18]) + addresses["holder"])

    def test_multisig_pausable_default_state_layout(self):
        addresses = \
            self._multisig_pausable_default_state_addresses()
        cases = test_validator \
            .multisig_pausable_default_state_cases(addresses)
        pubkeys = {"multisig": addresses["multisig"],
                   "mint_key": addresses["mint_key"]}
        # Mint before the first case and final: 208
        # bytes, zero padding to the account-type byte
        # at 165, then the DefaultAccountState TLV
        # (type 6, length 1) and the Pausable TLV
        # (type 26, length 33) in initialization order.
        def mint_bytes(index):
            return test_validator \
                .pausable_default_state_mint_bytes(
                    cases[index][5], pubkeys)

        for index in (0, 74):
            data = mint_bytes(index)
            self.assertEqual(len(data), 208)
            self.assertEqual(data[82:165], bytes(83))
            self.assertEqual(data[165], 1)
            self.assertEqual(
                data[166:170], struct.pack("<HH", 6, 1))
            self.assertEqual(data[170], 2)
            self.assertEqual(
                data[171:175], struct.pack("<HH", 26, 33))
        self.assertEqual(
            mint_bytes(0)[175:207], addresses["multisig"])
        self.assertEqual(mint_bytes(0)[207], 0)
        self.assertEqual(mint_bytes(74)[175:207], bytes(32))
        self.assertEqual(mint_bytes(74)[207], 1)
        self.assertEqual(
            test_validator
            .pausable_default_state_mint_decode(
                mint_bytes(0)),
            {"default_state": 2,
             "pause_authority": addresses["multisig"],
             "paused": False})
        self.assertEqual(
            test_validator
            .pausable_default_state_mint_decode(
                mint_bytes(74)),
            {"default_state": 2, "pause_authority": None,
             "paused": True})
        # A swapped TLV type or a truncated mint does
        # not decode.
        data = bytearray(mint_bytes(74))
        data[166:168] = struct.pack("<H", 26)
        self.assertIsNone(test_validator
                          .pausable_default_state_mint_decode(
                              bytes(data)))
        self.assertIsNone(test_validator
                          .pausable_default_state_mint_decode(
                              mint_bytes(74)[:207]))
        decoded_before = behavior.decode_mint(mint_bytes(0))
        self.assertEqual(
            decoded_before["mint_authority"],
            chain.b58encode(addresses["mint_key"]))
        self.assertEqual(
            decoded_before["freeze_authority"],
            chain.b58encode(addresses["multisig"]))
        decoded_final = behavior.decode_mint(mint_bytes(74))
        self.assertIsNone(decoded_final["freeze_authority"])
        # Accounts are 170 bytes: account type 2, then
        # the zero-length PausableAccount TLV (type
        # 27), in the modeled base state.
        frozen_account = test_validator \
            .pausable_account_bytes(
                addresses["mint"], addresses["holder"],
                123457, 2)
        self.assertEqual(len(frozen_account), 170)
        self.assertEqual(frozen_account[165:].hex(),
                         "021b000000")
        decoded_account = behavior.decode_account(
            frozen_account)
        self.assertEqual(decoded_account["amount"], 123457)
        self.assertEqual(decoded_account["state"], 2)

    def _multisig_pausable_default_state_leg(self):
        cases = test_validator \
            .multisig_pausable_default_state_cases(
                self._multisig_pausable_default_state_addresses())
        missing = "MissingRequiredSignature"
        kinds = ['Custom',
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
             'Custom',
             'Custom',
             'Custom',
             'Custom',
             missing,
             None,
             'Custom',
             None,
             missing,
             missing,
             missing,
             missing,
             'Custom',
             None,
             None,
             'Custom',
             'Custom',
             None,
             missing,
             'Custom',
             None,
             'Custom',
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
             'Custom',
             'Custom',
             'Custom',
             None,
             None,
             None,
             None]
        codes = [17,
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
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "src": "src", "dst": "dst",
            "spare": "spare", "late": "late",
            "mint_len": 208, "account_len": 170,
            "src_owner": "holder", "dst_owner": "holder",
            "spare_owner": "holder",
            "late_owner": "holder",
            "holder_account": "holder",
            "mint_authority_account": "mint-key",
            "freeze_authority_before": "multisig",
            "freeze_authority_after": None,
            "pause_authority_before": "multisig",
            "pause_authority_after": None,
            "pause_authority_decoded": None,
            "paused_after": True, "paused_decoded": True,
            "default_state_before": 2,
            "default_state_after": 2,
            "default_state_decoded": 2,
            "src_state_after": 1, "dst_state_after": 2,
            "spare_state_before_close": 2,
            "late_state_before_close": 1,
            "frozen_error_code": 17,
            "mint_paused_error_code": 67,
            "mint_required_error_code": 31,
            "mint_cannot_freeze_error_code": 16,
            "authority_not_supported_error_code": 15,
            "no_authority_error_code": 29,
            "refusal_amount": 111111,
            "delegate_refusal_amount": 40000,
            "transfer_amount": 123457,
            "approved_amount": 400000,
            "dst_approved_amount": 50000,
            "src_amount_before": 1000000,
            "supply_after": 1000000,
            "src_amount_after": 876543,
            "dst_amount_after": 123457,
            "late_amount_after": 0,
            "spare_closed": True, "late_closed": True,
            "spare_lamports_before_close": 767280,
            "late_lamports_before_close": 767280,
            "holder_lamports_before": 0,
            "holder_lamports_after": 1534560,
            "holder_lamports_delta": 1534560,
            "mint_tail_hex":
                "0106000100021a002100" + "00" * 32 + "01",
            "src_tail_hex": "021b000000",
            "dst_tail_hex": "021b000000",
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "model": model}
                for (label, _ixs, ok, _r, signers, model),
                kind, code in zip(
                    cases, kinds, codes, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(8)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mint_decoded": {
                "supply": 1000000, "decimals": 6,
                "mint_authority": "mint-key",
                "freeze_authority": None},
            "src_decoded": {
                "amount": 876543, "owner": "holder",
                "state": 1, "close_authority": None},
            "dst_decoded": {
                "amount": 123457, "owner": "holder",
                "state": 2, "close_authority": None}}

    def test_multisig_pausable_default_state_gate(self):
        gate = test_validator \
            ._multisig_pausable_default_state_leg_ok
        leg = self._multisig_pausable_default_state_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "default_state_after": 1}))
        self.assertFalse(gate(
            {**leg, "paused_after": False}))
        self.assertFalse(gate(
            {**leg, "freeze_authority_after":
              "multisig"}))
        self.assertFalse(gate(
            {**leg, "supply_after": 1000001}))
        self.assertFalse(gate(
            {**leg, "frozen_error_code": 67}))
        self.assertFalse(gate(
            {**leg, "no_authority_error_code": 16}))
        self.assertFalse(gate(
            {**leg, "mint_len": 209}))
        self.assertFalse(gate(
            {**leg, "dst_tail_hex": "020000000000"}))

    def test_multisig_pausable_default_state_mutations(self):
        gate = test_validator \
            ._multisig_pausable_default_state_leg_ok
        leg = self._multisig_pausable_default_state_leg()
        # Pausing, updating the default, or clearing
        # either authority below threshold or by the
        # wrong authority, a paused-against-frozen
        # movement succeeding, or a stranded authority
        # operation succeeding each fails.
        for index in (15, 19, 21, 22, 24, 33, 37, 48,
                      52, 54, 56, 58, 62, 64, 66, 68):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # Pausing, thawing while paused, updating the
        # default while paused, creating the late
        # account while paused, clearing either
        # authority, or closing the frozen spare
        # failing each fails.
        for index in (20, 30, 38, 39, 42, 53, 63, 74):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 17}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The precedence split reading the other way --
        # transfer in as frozen (17) instead of paused
        # (67), transfer out or MintTo in as paused
        # instead of frozen, the plain form as paused
        # instead of mint-required (31), or updating
        # the default after the freeze clear as
        # MintCannotFreeze (16) instead of
        # NoAuthorityExists (29) -- or a refusal that
        # moved state each fail.
        for index, code in ((21, 17), (22, 67), (24, 67),
                            (23, 67), (56, 16)):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 21 else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_transfer_fee_default_state_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "mint_key",
                 "new_key", "payer", "multisig", "mint",
                 "src", "dst", "fee_dst", "late")
        addresses = {role: bytes([n]) * 32
                     for n, role in enumerate(roles,
                                              start=201)}
        addresses["late_rent"] = 2129760
        return addresses

    def test_multisig_transfer_fee_default_state_shapes(self):
        addresses = self \
            ._multisig_transfer_fee_default_state_addresses()
        cases = test_validator \
            .multisig_transfer_fee_default_state_cases(
                addresses, 7)
        self.assertEqual(len(cases), 54)
        self.assertEqual(
            sum(ok for _l, _ixs, ok, _r, _s, _m in cases),
            27)
        # Every instruction targets Token-2022 or the
        # system program (creating the late account,
        # case 41, then InitializeAccount3).
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        system = chain.b58decode(
            test_validator.SYSTEM_PROGRAM)
        self.assertTrue(all(
            ix[0] in (token_2022, system)
            for _l, ixs, _ok, _r, _s, _m in cases
            for ix in ixs))
        self.assertEqual(cases[41][1][0][0], system)
        self.assertEqual(cases[41][1][1][0], token_2022)
        # Refusals leave the model untouched.
        for (_l, _ixs, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        # The source thaws at 6 and funds at 7, the
        # destination thaws at 12, re-freezes with the
        # capped fee withheld at 15, harvests frozen
        # at 16, and the fee destination thaws at 19
        # before withdrawing at 20; the default
        # updates at 40, the late account starts live
        # at 41, and the three authorities clear at
        # 43, 45, and 48.
        self.assertEqual(
            [cases[i][5]["src_state"]
             for i in (0, 6, 21, 24, 53)],
            [2, 1, 2, 1, 1])
        self.assertEqual(
            [cases[i][5]["dst_state"]
             for i in (0, 12, 15, 25, 35, 53)],
            [2, 1, 2, 1, 2, 2])
        self.assertEqual(
            [cases[i][5]["dst_withheld"]
             for i in (13, 16, 26, 36, 53)],
            [4000, 0, 2500, 0, 0])
        self.assertEqual(
            [cases[i][5]["default_state"]
             for i in (0, 39, 40, 53)],
            [2, 2, 1, 1])
        self.assertEqual(
            [cases[i][5]["config_authority"]
             for i in (29, 30, 42, 43)],
            ["multisig", "new_key", "new_key", None])
        self.assertEqual(
            [cases[i][5]["withdraw_authority"]
             for i in (32, 33, 44, 45)],
            ["multisig", "new_key", "new_key", None])
        self.assertEqual(
            [cases[i][5]["freeze_authority"]
             for i in (36, 37, 47, 48)],
            ["multisig", "new_key", "new_key", None])
        self.assertEqual(
            [cases[i][5]["late_exists"]
             for i in (40, 41)],
            [False, True])
        self.assertEqual(cases[41][5]["late_state"], 1)
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1000000)
        self.assertEqual(final["src_amount"], 650000)
        self.assertEqual(final["dst_amount"], 293500)
        self.assertEqual(final["fee_dst_amount"], 6500)
        self.assertEqual(final["late_amount"], 48750)
        self.assertEqual(final["late_withheld"], 250)
        self.assertEqual(final["mint_withheld"], 1000)
        self.assertEqual(final["newer"], (9, 7000, 400))
        # Thaw is [11] on the account writable, the
        # mint, the multisig freeze authority
        # unsigned, then the member signer accounts;
        # the unsigned form lists the multisig itself
        # unsigned beside one member, and freeze is
        # [10].
        self.assertEqual(cases[6][1][0][2], bytes([11]))
        self.assertEqual(
            cases[6][1][0][1],
            [(addresses["src"], False, True),
             (addresses["mint"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        self.assertEqual(
            cases[4][1][0][1],
            [(addresses["src"], False, True),
             (addresses["mint"], False, False),
             (addresses["multisig"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False)])
        self.assertEqual(cases[15][1][0][2], bytes([10]))
        # The wrong-fee transfer into the frozen
        # destination (10) and the same wrong fee
        # once live (14) are the same instruction, so
        # only the destination state differs; the
        # wrong fee out of the frozen source (23)
        # differs from the correct fee (22) only in
        # the stated fee, and the plain form (8)
        # carries no mint account.
        self.assertEqual(cases[10][1][0], cases[14][1][0])
        self.assertEqual(
            cases[10][1][0][2],
            bytes([26, 1]) + struct.pack("<Q", 100000)
            + bytes([behavior.DECIMALS])
            + struct.pack("<Q", 3000))
        self.assertEqual(
            cases[23][1][0][2][:-8], cases[22][1][0][2][:-8])
        self.assertEqual(
            struct.unpack("<Q", cases[22][1][0][2][-8:])[0],
            2500)
        self.assertEqual(
            cases[8][1][0][2],
            bytes([3]) + struct.pack("<Q", 111111))
        self.assertEqual(
            [account for account, _s, _w
             in cases[8][1][0][1]],
            [addresses["src"], addresses["dst"],
             addresses["holder"]])
        # Harvest is [26, 4] on the mint and source
        # writable with no authority; withdraw from
        # the mint is [26, 2] and from accounts
        # [26, 3, 1]; UpdateDefaultAccountState is
        # [28, 1, state]; rotating the config,
        # withdraw, and freeze authorities is
        # SetAuthority types 4, 5, and 1, clearing
        # each to none.
        self.assertEqual(cases[16][1][0][2], bytes([26, 4]))
        self.assertEqual(
            cases[16][1][0][1],
            [(addresses["mint"], False, True),
             (addresses["dst"], False, True)])
        self.assertEqual(cases[20][1][0][2], bytes([26, 2]))
        self.assertEqual(cases[36][1][0][2],
                         bytes([26, 3, 1]))
        self.assertEqual(cases[40][1][0][2],
                         bytes([28, 1, 1]))
        self.assertEqual(cases[30][1][0][2][:3],
                         bytes([6, 4, 1]))
        self.assertEqual(cases[33][1][0][2][:3],
                         bytes([6, 5, 1]))
        self.assertEqual(cases[37][1][0][2][:3],
                         bytes([6, 1, 1]))
        self.assertEqual(cases[43][1][0][2],
                         bytes([6, 4, 0]))
        self.assertEqual(cases[45][1][0][2],
                         bytes([6, 5, 0]))
        self.assertEqual(cases[48][1][0][2],
                         bytes([6, 1, 0]))
        # The late account is created at 178 bytes for
        # the modeled rent, owned by Token-2022, then
        # InitializeAccount3 names the holder owner.
        self.assertEqual(
            cases[41][1][0][2],
            struct.pack("<IQQ", 0, 2129760, 178)
            + token_2022)
        self.assertEqual(
            cases[41][1][1][2],
            bytes([18]) + addresses["holder"])

    def test_multisig_transfer_fee_default_state_layout(self):
        addresses = self \
            ._multisig_transfer_fee_default_state_addresses()
        cases = test_validator \
            .multisig_transfer_fee_default_state_cases(
                addresses, 7)
        pubkeys = {"multisig": addresses["multisig"],
                   "new_key": addresses["new_key"]}
        # Mint before the first case and final: 283
        # bytes, zero padding to the account-type byte
        # at 165, then the TransferFeeConfig TLV
        # (type 1, length 108) and the
        # DefaultAccountState TLV (type 6, length 1)
        # in initialization order.
        def mint_bytes(index):
            return test_validator \
                .transfer_fee_default_state_mint_bytes(
                    addresses["mint_key"], 7,
                    cases[index][5], pubkeys)

        for index in (0, 53):
            data = mint_bytes(index)
            self.assertEqual(len(data), 283)
            self.assertEqual(data[82:165], bytes(83))
            self.assertEqual(data[165], 1)
            self.assertEqual(
                data[166:170], struct.pack("<HH", 1, 108))
            self.assertEqual(
                data[278:282], struct.pack("<HH", 6, 1))
        self.assertEqual(mint_bytes(0)[282], 2)
        self.assertEqual(mint_bytes(53)[282], 1)
        self.assertEqual(
            mint_bytes(0)[170:202], addresses["multisig"])
        self.assertEqual(
            mint_bytes(0)[202:234], addresses["multisig"])
        self.assertEqual(mint_bytes(53)[170:234], bytes(64))
        self.assertEqual(
            test_validator
            .transfer_fee_default_state_mint_decode(
                mint_bytes(0)),
            {"config_authority": addresses["multisig"],
             "withdraw_authority": addresses["multisig"],
             "withheld": 0,
             "older": (7, 4000, 250),
             "newer": (7, 4000, 250),
             "default_state": 2})
        self.assertEqual(
            test_validator
            .transfer_fee_default_state_mint_decode(
                mint_bytes(53)),
            {"config_authority": None,
             "withdraw_authority": None,
             "withheld": 1000,
             "older": (7, 4000, 250),
             "newer": (9, 7000, 400),
             "default_state": 1})
        # A swapped TLV type or a truncated mint does
        # not decode.
        data = bytearray(mint_bytes(53))
        data[166:168] = struct.pack("<H", 6)
        self.assertIsNone(test_validator
                          .transfer_fee_default_state_mint_decode(
                              bytes(data)))
        self.assertIsNone(test_validator
                          .transfer_fee_default_state_mint_decode(
                              mint_bytes(53)[:282]))
        decoded_before = behavior.decode_mint(mint_bytes(0))
        self.assertEqual(
            decoded_before["mint_authority"],
            chain.b58encode(addresses["mint_key"]))
        self.assertEqual(
            decoded_before["freeze_authority"],
            chain.b58encode(addresses["multisig"]))
        decoded_final = behavior.decode_mint(mint_bytes(53))
        self.assertIsNone(decoded_final["freeze_authority"])
        self.assertEqual(decoded_final["supply"], 1000000)
        # Accounts are 178 bytes: account type 2, then
        # the TransferFeeAmount TLV (type 2, length
        # 8), in the modeled base state.
        frozen_account = test_validator \
            .extension_account_bytes(
                addresses["mint"], addresses["holder"],
                293500, 0, state=2)
        self.assertEqual(len(frozen_account), 178)
        self.assertEqual(frozen_account[165:].hex(),
                         "02020008000000000000000000")
        decoded_account = behavior.decode_account(
            frozen_account)
        self.assertEqual(decoded_account["amount"], 293500)
        self.assertEqual(decoded_account["state"], 2)

    def _multisig_transfer_fee_default_state_leg(self):
        cases = test_validator \
            .multisig_transfer_fee_default_state_cases(
                self._multisig_transfer_fee_default_state_addresses(),
                7)
        missing = "MissingRequiredSignature"
        kinds = ['Custom', missing, missing, missing,
                 missing, 'Custom', None, None, 'Custom',
                 'Custom', 'Custom', 'Custom', None, None,
                 'Custom', None, None, missing, 'Custom',
                 None, None, None, 'Custom', 'Custom',
                 None, None, None, missing, None, 'Custom',
                 None, 'Custom', None, None, 'Custom',
                 None, None, None, 'Custom', 'Custom',
                 None, None, None, None, 'Custom', None,
                 None, 'Custom', None, 'Custom', 'Custom',
                 'Custom', None, 'Custom']
        codes = [17, None, None, None, None, 4, None,
                 None, 31, 17, 32, 17, None, None, 32,
                 None, None, None, 17, None, None, None,
                 17, 17, None, None, None, None, None, 32,
                 None, 4, None, None, 4, None, None, None,
                 4, 4, None, None, None, None, 29, None,
                 None, 29, None, 29, 16, 31, None, 17]
        members = ["member-a", "member-b", "member-c"]
        epoch = 7
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "src": "src", "dst": "dst",
            "fee_dst": "fee-dst", "late": "late",
            "mint_len": 283, "account_len": 178,
            "src_owner": "holder", "dst_owner": "holder",
            "fee_dst_owner": "holder",
            "late_owner": "holder",
            "holder_account": "holder",
            "mint_authority_account": "mint-key",
            "new_key_account": "new-key",
            "freeze_authority_before": "multisig",
            "config_authority_before": "multisig",
            "withdraw_authority_before": "multisig",
            "freeze_authority_after": None,
            "config_authority_after": None,
            "withdraw_authority_after": None,
            "config_authority_decoded": None,
            "withdraw_authority_decoded": None,
            "default_state_before": 2,
            "default_state_after": 1,
            "default_state_decoded": 1,
            "src_state_after": 1, "dst_state_after": 2,
            "fee_dst_state_after": 1,
            "late_state_after": 1,
            "frozen_error_code": 17,
            "mint_required_error_code": 31,
            "fee_mismatch_error_code": 32,
            "mint_cannot_freeze_error_code": 16,
            "no_authority_error_code": 29,
            "fee_basis_points": 250, "fee_maximum": 4000,
            "fee_epoch": epoch, "epoch_after": epoch,
            "new_fee_basis_points": 500,
            "new_fee_maximum": 9000,
            "rotated_fee_basis_points": 400,
            "rotated_fee_maximum": 7000,
            "new_fee_epoch": epoch + 2,
            "refusal_amount": 111111,
            "src_amount_before": 1000000,
            "supply_after": 1000000,
            "src_amount_after": 650000,
            "dst_amount_after": 293500,
            "dst_withheld_after": 0,
            "fee_dst_amount_after": 6500,
            "late_amount_after": 48750,
            "late_withheld_after": 250,
            "mint_withheld_after": 1000,
            "mint_withheld_decoded": 1000,
            "older_fee_decoded": [epoch, 4000, 250],
            "newer_fee_decoded": [epoch + 2, 7000, 400],
            "src_tail_hex": "02020008000000000000000000",
            "dst_tail_hex": "02020008000000000000000000",
            "fee_dst_tail_hex":
                "02020008000000000000000000",
            "late_tail_hex": "0202000800fa00000000000000",
            "mint_tail_hex":
                "01" + "01006c00" + "00" * 64
                + struct.pack("<Q", 1000).hex()
                + struct.pack("<QQH", epoch, 4000, 250).hex()
                + struct.pack(
                    "<QQH", epoch + 2, 7000, 400).hex()
                + "06000100" + "01",
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "model": model}
                for (label, _ixs, ok, _r, signers, model),
                kind, code in zip(
                    cases, kinds, codes, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(8)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mint_decoded": {
                "supply": 1000000, "decimals": 6,
                "mint_authority": "mint-key",
                "freeze_authority": None},
            "src_decoded": {
                "amount": 650000, "owner": "holder",
                "state": 1, "close_authority": None},
            "dst_decoded": {
                "amount": 293500, "owner": "holder",
                "state": 2, "close_authority": None}}

    def test_multisig_transfer_fee_default_state_gate(self):
        gate = test_validator \
            ._multisig_transfer_fee_default_state_leg_ok
        leg = self._multisig_transfer_fee_default_state_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "default_state_after": 2}))
        self.assertFalse(gate(
            {**leg, "dst_state_after": 1}))
        self.assertFalse(gate(
            {**leg, "freeze_authority_after":
              "multisig"}))
        self.assertFalse(gate(
            {**leg, "supply_after": 1000001}))
        self.assertFalse(gate(
            {**leg, "frozen_error_code": 32}))
        self.assertFalse(gate(
            {**leg, "fee_mismatch_error_code": 17}))
        self.assertFalse(gate(
            {**leg, "mint_len": 284}))
        self.assertFalse(gate(
            {**leg, "late_tail_hex":
              "02020008000000000000000000"}))

    def test_multisig_transfer_fee_default_state_mutations(self):
        gate = test_validator \
            ._multisig_transfer_fee_default_state_leg_ok
        leg = self._multisig_transfer_fee_default_state_leg()
        # Minting or transferring into a frozen
        # account, thawing below threshold or by the
        # wrong authority, withdrawing to a frozen
        # fee destination, a former multisig acting
        # after rotation, or a cleared authority
        # acting each succeeding fails.
        for index in (0, 1, 5, 8, 9, 10, 18, 22, 31,
                      34, 38, 39, 44, 47, 49, 50, 53):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # Thawing, the capped fee transfer, harvesting
        # or withdrawing frozen, updating the
        # default, creating the late account, or
        # clearing an authority each failing fails.
        for index in (6, 13, 16, 20, 36, 40, 41, 43,
                      45, 48, 52):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 17}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The precedence split reading the other way --
        # the wrong fee into the frozen destination
        # as frozen (17) instead of fee mismatch
        # (32), out of the frozen source as fee
        # mismatch instead of frozen, the plain form
        # as frozen instead of mint-required (31), or
        # thawing after the freeze clear as
        # NoAuthorityExists (29) instead of
        # MintCannotFreeze (16) -- or a refusal that
        # moved state each fail.
        for index, code in ((10, 17), (23, 32), (8, 17),
                            (50, 29), (49, 16)):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 10 else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_default_state_scaled_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "mint_key",
                 "new_key", "payer", "multisig", "mint",
                 "src", "dst", "late")
        addresses = {role: bytes([n]) * 32
                     for n, role in enumerate(roles,
                                              start=201)}
        addresses["late_rent"] = 2039280
        return addresses

    def _multisig_default_state_scaled_cases(self):
        # The stub clock answers at the two schedule
        # points only, so the effective timestamps are
        # the stub values plus each schedule's delay:
        # 1020 and 2020.
        times = iter([1000, 2000])
        addresses = \
            self._multisig_default_state_scaled_addresses()
        return list(test_validator
                    .multisig_default_state_scaled_cases(
                        addresses,
                        lambda: next(times)))

    def test_multisig_default_state_scaled_shapes(self):
        addresses = \
            self._multisig_default_state_scaled_addresses()
        cases = self._multisig_default_state_scaled_cases()
        self.assertEqual(len(cases), 54)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m, _e, _w
                in cases), 26)
        # Every instruction targets Token-2022 or the
        # system program (creating the late account,
        # case 43, then InitializeAccount3).
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        system = chain.b58decode(
            test_validator.SYSTEM_PROGRAM)

        def instructions(case):
            ix = case[1]
            return ([ix] if isinstance(ix[0],
                                       (bytes, bytearray))
                    else list(ix))

        self.assertTrue(all(
            ix[0] in (token_2022, system)
            for case in cases
            for ix in instructions(case)))
        self.assertEqual(cases[43][1][0][0], system)
        self.assertEqual(cases[43][1][1][0], token_2022)
        # Refusals leave the model untouched and answer
        # no return data.
        for case, prev in zip(cases[1:], cases,
                              strict=False):
            if not case[2]:
                self.assertEqual(case[5], prev[5])
                self.assertIsNone(case[6])
        # The source thaws at 9 and funds at 10, the
        # destination thaws at 28, takes the checked
        # transfer at 29, and re-freezes at 30; the
        # default updates at 42, the late account
        # starts live at 43, and the multiplier and
        # freeze authorities clear at 40 and 46.
        self.assertEqual(
            [cases[i][5]["src_state"]
             for i in (0, 9, 53)],
            [2, 1, 1])
        self.assertEqual(
            [cases[i][5]["dst_state"]
             for i in (0, 28, 30, 53)],
            [2, 1, 2, 2])
        self.assertEqual(
            [cases[i][5]["default_state"]
             for i in (0, 41, 42, 53)],
            [2, 2, 1, 1])
        self.assertEqual(
            [cases[i][5]["freeze_authority"]
             for i in (32, 33, 45, 46)],
            ["multisig", "new_key", "new_key", None])
        self.assertEqual(
            [cases[i][5]["multiplier_authority"]
             for i in (36, 37, 39, 40)],
            ["multisig", "new_key", "new_key", None])
        self.assertEqual(
            [cases[i][5]["late_exists"]
             for i in (42, 43)],
            [False, True])
        self.assertEqual(cases[43][5]["late_state"], 1)
        # The scheduled 3.3 is pending at 21 with the
        # stored field still 2.5, the immediate update
        # at 36 folds to 4.0, and the schedule before
        # the clear at 39 leaves 6.25 pending.
        self.assertEqual(cases[21][5]["multiplier"], 2.5)
        self.assertEqual(cases[21][5]["new_multiplier"],
                         3.3)
        self.assertEqual(
            cases[21][5]
            ["new_multiplier_effective_timestamp"], 1020)
        self.assertEqual(cases[36][5]["multiplier"], 4.0)
        self.assertEqual(cases[36][5]["new_multiplier"],
                         4.0)
        self.assertEqual(
            cases[36][5]
            ["new_multiplier_effective_timestamp"], 0)
        self.assertEqual(cases[39][5]["new_multiplier"],
                         6.25)
        self.assertEqual(
            cases[39][5]
            ["new_multiplier_effective_timestamp"], 2020)
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1000000)
        self.assertEqual(final["src_amount"], 887991)
        self.assertEqual(final["dst_amount"], 100003)
        self.assertEqual(final["late_amount"], 12006)
        # Thaw is [11] on the account writable, the
        # mint, the multisig freeze authority
        # unsigned, then the member signer accounts;
        # the unsigned form lists the multisig itself
        # unsigned beside one member, and freeze is
        # [10].
        self.assertEqual(cases[9][1][2], bytes([11]))
        self.assertEqual(
            cases[9][1][1],
            [(addresses["src"], False, True),
             (addresses["mint"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        self.assertEqual(
            cases[7][1][1],
            [(addresses["src"], False, True),
             (addresses["mint"], False, False),
             (addresses["multisig"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False)])
        self.assertEqual(cases[30][1][2], bytes([10]))
        # The plain transfer into the frozen
        # destination (11) carries no mint account,
        # the checked form (12) names it with the
        # decimals byte, and both state the same raw
        # refusal amount.
        self.assertEqual(
            cases[11][1][2],
            bytes([3]) + struct.pack("<Q", 111111))
        self.assertEqual(
            [account for account, _s, _w
             in cases[11][1][1]],
            [addresses["src"], addresses["dst"],
             addresses["holder"], addresses["holder"]])
        self.assertEqual(
            cases[12][1][2],
            bytes([12]) + struct.pack("<Q", 111111)
            + bytes([behavior.DECIMALS]))
        # Scheduling is [43, 1] plus the multiplier
        # and timestamp, UpdateDefaultAccountState is
        # [28, 1, state], rotating the freeze and
        # multiplier authorities is SetAuthority types
        # 1 and 15, clearing each to none.
        self.assertEqual(
            cases[21][1][2],
            bytes([43, 1])
            + struct.pack("<dq", 3.3, 1020))
        self.assertEqual(cases[42][1][2],
                         bytes([28, 1, 1]))
        self.assertEqual(cases[33][1][2][:3],
                         bytes([6, 1, 1]))
        self.assertEqual(cases[37][1][2][:3],
                         bytes([6, 15, 1]))
        self.assertEqual(cases[40][1][2],
                         bytes([6, 15, 0]))
        self.assertEqual(cases[46][1][2],
                         bytes([6, 1, 0]))
        # The late account is created at 165 bytes for
        # the modeled rent, owned by Token-2022, then
        # InitializeAccount3 names the holder owner.
        self.assertEqual(
            cases[43][1][0][2],
            struct.pack("<IQQ", 0, 2039280, 165)
            + token_2022)
        self.assertEqual(
            cases[43][1][1][2],
            bytes([18]) + addresses["holder"])
        # Conversions answer at each multiplier stage,
        # the account size is the plain 165, and only
        # the after-effective conversions wait.
        self.assertEqual(cases[0][6], b"2.5")
        self.assertEqual(
            cases[1][6], struct.pack("<Q", 999999))
        self.assertEqual(
            cases[2][6], struct.pack("<Q", 165))
        self.assertEqual(cases[13][6], b"2.5")
        self.assertEqual(cases[22][6], b"2.5")
        self.assertEqual(cases[24][6], b"3.3")
        self.assertEqual(cases[32][6], b"3.3")
        self.assertEqual(cases[41][6], b"4")
        self.assertEqual(cases[45][6], b"6.25")
        self.assertEqual(cases[51][6], b"6.25")
        self.assertEqual(
            [(i, case[7]) for i, case in enumerate(cases)
             if case[7] is not None],
            [(24, 1020), (45, 2020)])

    def test_multisig_default_state_scaled_layout(self):
        addresses = \
            self._multisig_default_state_scaled_addresses()
        cases = self._multisig_default_state_scaled_cases()
        pubkeys = {"multisig": addresses["multisig"],
                   "mint_key": addresses["mint_key"],
                   "new_key": addresses["new_key"]}

        # Mint before the first case and final: 231
        # bytes, zero padding to the account-type byte
        # at 165, then the DefaultAccountState TLV
        # (type 6, length 1) and the ScaledUiAmount
        # TLV (type 25, length 56) in initialization
        # order.
        def mint_bytes(index):
            return test_validator \
                .default_state_scaled_mint_bytes(
                    cases[index][5], pubkeys)

        for index in (0, 53):
            data = mint_bytes(index)
            self.assertEqual(len(data), 231)
            self.assertEqual(data[82:165], bytes(83))
            self.assertEqual(data[165], 1)
            self.assertEqual(
                data[166:170], struct.pack("<HH", 6, 1))
            self.assertEqual(
                data[171:175], struct.pack("<HH", 25, 56))
        self.assertEqual(mint_bytes(0)[170], 2)
        self.assertEqual(mint_bytes(53)[170], 1)
        self.assertEqual(
            mint_bytes(0)[175:207], addresses["multisig"])
        self.assertEqual(mint_bytes(53)[175:207], bytes(32))
        self.assertEqual(
            mint_bytes(0)[207:231],
            struct.pack("<dqd", 2.5, 0, 2.5))
        self.assertEqual(
            mint_bytes(53)[207:231],
            struct.pack("<dqd", 4.0, 2020, 6.25))
        self.assertEqual(
            test_validator
            .default_state_scaled_mint_decode(
                mint_bytes(0)),
            {"default_state": 2,
             "multiplier_authority":
                 addresses["multisig"],
             "multiplier": 2.5,
             "new_multiplier_effective_timestamp": 0,
             "new_multiplier": 2.5})
        self.assertEqual(
            test_validator
            .default_state_scaled_mint_decode(
                mint_bytes(53)),
            {"default_state": 1,
             "multiplier_authority": None,
             "multiplier": 4.0,
             "new_multiplier_effective_timestamp": 2020,
             "new_multiplier": 6.25})
        # A swapped TLV type or a truncated mint does
        # not decode.
        data = bytearray(mint_bytes(53))
        data[166:168] = struct.pack("<H", 25)
        self.assertIsNone(test_validator
                          .default_state_scaled_mint_decode(
                              bytes(data)))
        self.assertIsNone(test_validator
                          .default_state_scaled_mint_decode(
                              mint_bytes(53)[:230]))
        decoded_before = behavior.decode_mint(mint_bytes(0))
        self.assertEqual(
            decoded_before["mint_authority"],
            chain.b58encode(addresses["mint_key"]))
        self.assertEqual(
            decoded_before["freeze_authority"],
            chain.b58encode(addresses["multisig"]))
        decoded_final = behavior.decode_mint(mint_bytes(53))
        self.assertIsNone(decoded_final["freeze_authority"])
        self.assertEqual(decoded_final["supply"], 1000000)
        # Accounts are plain 165 bytes with no tail,
        # in the modeled base state.
        frozen_account = behavior.encode_account({
            "initialized": True, "mint": addresses["mint"],
            "owner": addresses["holder"], "amount": 100003,
            "delegate": None, "state": 2,
            "is_native": None, "delegated_amount": 0,
            "close_authority": None})
        self.assertEqual(len(frozen_account), 165)
        decoded_account = behavior.decode_account(
            frozen_account)
        self.assertEqual(decoded_account["amount"], 100003)
        self.assertEqual(decoded_account["state"], 2)

    def _multisig_default_state_scaled_leg(self):
        cases = self._multisig_default_state_scaled_cases()
        missing = "MissingRequiredSignature"
        kinds = [None] * 54
        codes = [None] * 54
        for i in (4, 5, 6, 7, 14, 15, 16, 17, 19, 26):
            kinds[i] = missing
        for i, code in ((3, 17), (8, 4), (11, 17),
                        (12, 17), (18, 4), (20, 66),
                        (23, 17), (25, 17), (27, 4),
                        (31, 17), (34, 4), (35, 4),
                        (38, 4), (47, 16), (48, 29),
                        (49, 29), (50, 15), (53, 17)):
            kinds[i] = "Custom"
            codes[i] = code
        pending = {
            "amount-to-ui-amount-pending-while-frozen":
                1020,
            "transfer-checked-pending-to-frozen-dst": 1020,
            "clear-multiplier-authority-while-frozen":
                2020,
            "amount-to-ui-amount-cleared-pending"
            "-while-frozen": 2020,
            "update-default-to-initialized"
            "-by-new-authority": 2020,
            "create-late-account": 2020,
            "transfer-plain-to-late": 2020,
        }
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "src": "src", "dst": "dst",
            "late": "late",
            "mint_len": 231, "account_len": 165,
            "src_owner": "holder", "dst_owner": "holder",
            "late_owner": "holder",
            "holder_account": "holder",
            "mint_authority_account": "mint-key",
            "new_key_account": "new-key",
            "freeze_authority_before": "multisig",
            "multiplier_authority_before": "multisig",
            "freeze_authority_after": None,
            "multiplier_authority_after": None,
            "multiplier_authority_decoded": None,
            "default_state_before": 2,
            "default_state_after": 1,
            "default_state_decoded": 1,
            "src_state_after": 1, "dst_state_after": 2,
            "late_state_after": 1,
            "initial_multiplier": 2.5,
            "scheduled_multiplier": 3.3,
            "updated_multiplier": 4.0,
            "cleared_multiplier": 6.25,
            "first_delay_seconds": 20,
            "cleared_delay_seconds": 20,
            "first_effective_timestamp": 1020,
            "cleared_effective_timestamp": 2020,
            "clock_at_start": 1000,
            "clock_at_end": 2020,
            "waits": [
                {"label": label,
                 "target_timestamp": target,
                 "clock_before_wait": target - 1,
                 "clock_after_wait": target}
                for label, target in (
                    ("amount-to-ui-amount-after-effective"
                     "-while-frozen", 1020),
                    ("amount-to-ui-amount-cleared"
                     "-after-effective-while-frozen",
                     2020))],
            "multiplier_after": 4.0,
            "multiplier_decoded": 4.0,
            "new_multiplier_after": 6.25,
            "new_multiplier_decoded": 6.25,
            "effective_timestamp_after": 2020,
            "effective_timestamp_decoded": 2020,
            "frozen_error_code": 17,
            "mint_cannot_freeze_error_code": 16,
            "invalid_scale_error_code": 66,
            "no_authority_error_code": 29,
            "authority_not_supported_error_code": 15,
            "supply_after": 1000000,
            "src_amount_after": 887991,
            "dst_amount_after": 100003,
            "late_amount_after": 12006,
            "src_tail_hex": "", "dst_tail_hex": "",
            "late_tail_hex": "",
            "mint_tail_hex":
                "01" + "06000100" + "01" + "19003800"
                + "00" * 32
                + struct.pack(
                    "<dqd", 4.0, 2020, 6.25).hex(),
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "return_data_hex": (
                     ret.hex() if ret is not None
                     else None),
                 "return_match": True,
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "clock_before_send": (
                     wait if wait is not None
                     else pending[label] - 1
                     if label in pending else 0),
                 "wait_until": wait,
                 "model": model}
                for (label, _ix, ok, _r, signers, model,
                     ret, wait), kind, code in zip(
                    cases, kinds, codes, strict=True)]}

    def test_multisig_default_state_scaled_gate(self):
        gate = test_validator \
            ._multisig_default_state_scaled_leg_ok
        leg = self._multisig_default_state_scaled_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "multiplier_after": 6.25}))
        self.assertFalse(gate(
            {**leg, "new_multiplier_after": 4.0}))
        self.assertFalse(gate(
            {**leg, "default_state_after": 2}))
        self.assertFalse(gate(
            {**leg, "dst_state_after": 1}))
        self.assertFalse(gate(
            {**leg, "supply_after": 1000001}))
        self.assertFalse(gate(
            {**leg, "frozen_error_code": 31}))
        self.assertFalse(gate(
            {**leg, "mint_cannot_freeze_error_code": 29}))
        self.assertFalse(gate(
            {**leg, "invalid_scale_error_code": 65}))
        self.assertFalse(gate(
            {**leg, "no_authority_error_code": 15}))
        self.assertFalse(gate(
            {**leg,
             "authority_not_supported_error_code": 29}))
        self.assertFalse(gate(
            {**leg, "mint_len": 232}))
        self.assertFalse(gate(
            {**leg, "account_len": 170}))
        self.assertFalse(gate(
            {**leg,
             "cleared_effective_timestamp": 1020}))
        self.assertFalse(gate(
            {**leg, "waits": leg["waits"][:1]}))
        self.assertFalse(gate(
            {**leg,
             "multiplier_authority_decoded": "new-key"}))

    def test_multisig_default_state_scaled_mutations(self):
        gate = test_validator \
            ._multisig_default_state_scaled_leg_ok
        leg = self._multisig_default_state_scaled_leg()
        # Minting or transferring into a frozen
        # account, thawing or scheduling below
        # threshold or by the wrong authority, an
        # invalid multiplier, a former-multisig act
        # after a rotation, or an act after a clear
        # succeeding each fails.
        for index in (3, 4, 6, 8, 11, 12, 14, 18, 19,
                      20, 23, 25, 26, 27, 31, 34, 35,
                      38, 47, 48, 49, 50, 53):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # A conversion, a threshold thaw, schedule, or
        # update, a raw transfer, a rotation, the
        # schedule before the clear, updating the
        # default, creating the late account, or a
        # clear failing each fails.
        for index in (0, 1, 2, 9, 10, 13, 21, 22, 24,
                      28, 29, 30, 32, 33, 36, 37, 39,
                      40, 41, 42, 43, 44, 45, 46, 51,
                      52):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 17}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The plain or checked transfer into the
        # frozen destination reading as the missing
        # mint (Custom 31), the invalid multiplier
        # reading as the cleared authority (Custom
        # 29), the below-threshold invalid update
        # reading as the scale refusal (Custom 66),
        # thawing after the freeze clear reading as
        # NoAuthorityExists (Custom 29), updating the
        # default after the clear reading as
        # MintCannotFreeze (Custom 16), a pending
        # conversion answering at the scheduled
        # multiplier, an after-effective conversion
        # answering at the old one, a wait that starts
        # past its boundary, a pending transfer sent
        # at its boundary, or a refusal that moved
        # state each fail.
        for index, kind, code in (
                (11, "Custom", 31), (12, "Custom", 31),
                (20, "Custom", 29),
                (19, "Custom", 66),
                (47, "Custom", 29),
                (48, "Custom", 16)):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_kind": kind,
                     "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "332e33"}
                if i == 22 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "322e35"}
                if i == 24 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "waits": [
                {**wait,
                 "clock_before_wait":
                     wait["target_timestamp"]}
                if i == 0 else wait
                for i, wait in enumerate(leg["waits"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "clock_before_send": 1020}
                if i == 23 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 11 else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_memo_scaled_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "mint_key",
                 "new_key", "payer", "multisig", "mint",
                 "src", "dst")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=201)}

    def _multisig_memo_scaled_cases(self):
        # The stub clock answers at the two schedule
        # points only, so the effective timestamps are
        # the stub values plus each schedule's delay:
        # 1020 and 2020.
        times = iter([1000, 2000])
        addresses = self._multisig_memo_scaled_addresses()
        return list(test_validator
                    .multisig_memo_scaled_cases(
                        addresses,
                        lambda: next(times)))

    def test_multisig_memo_scaled_shapes(self):
        addresses = self._multisig_memo_scaled_addresses()
        cases = self._multisig_memo_scaled_cases()
        self.assertEqual(len(cases), 54)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m, _e, _w
                in cases), 29)
        # Every instruction targets Token-2022 or the
        # Memo program (the memo cases, where the memo
        # immediately precedes the transfer -- or, at
        # 14, pointedly does not).
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        memo = chain.b58decode(memo_bridge.MEMO_PROGRAM_ID)

        def instructions(case):
            ix = case[1]
            return ([ix] if isinstance(ix[0],
                                       (bytes, bytearray))
                    else list(ix))

        self.assertTrue(all(
            ix[0] in (token_2022, memo)
            for case in cases
            for ix in instructions(case)))
        self.assertEqual(
            [ix[0] for ix in instructions(cases[14])],
            [memo, token_2022, token_2022])
        self.assertEqual(
            [ix[0] for ix in instructions(cases[15])],
            [memo, token_2022])
        # Refusals leave the model untouched and answer
        # no return data, except the not-immediate case
        # at 14, whose conversion still answers.
        for i, (case, prev) in enumerate(
                zip(cases[1:], cases, strict=False),
                start=1):
            if not case[2]:
                self.assertEqual(case[5], prev[5])
                if i == 14:
                    self.assertEqual(case[6], b"2.5")
                else:
                    self.assertIsNone(case[6])
        # The gate enables at 10, disables at 37 after
        # the multiplier rotation, re-enables at 39,
        # and disables for good at 50 by the new owner;
        # the destination owner rotates at 46 and the
        # multiplier authority at 35, clearing at 41.
        self.assertEqual(
            [cases[i][5]["memo_dst"]
             for i in (0, 9, 10, 36, 37, 39, 49, 50, 53)],
            [None, None, True, True, False, True, True,
             False, False])
        self.assertEqual(
            [cases[i][5]["dst_owner"] for i in (45, 46, 53)],
            ["multisig", "new_key", "new_key"])
        self.assertEqual(
            [cases[i][5]["multiplier_authority"]
             for i in (34, 35, 40, 41)],
            ["multisig", "new_key", "new_key", None])
        # The scheduled 3.3 is pending at 28 with the
        # stored field still 2.5, the immediate update
        # at 34 folds to 4.0, and the schedule before
        # the clear at 40 leaves 6.25 pending.
        self.assertEqual(cases[28][5]["multiplier"], 2.5)
        self.assertEqual(cases[28][5]["new_multiplier"],
                         3.3)
        self.assertEqual(
            cases[28][5]
            ["new_multiplier_effective_timestamp"], 1020)
        self.assertEqual(cases[34][5]["multiplier"], 4.0)
        self.assertEqual(cases[34][5]["new_multiplier"],
                         4.0)
        self.assertEqual(
            cases[34][5]
            ["new_multiplier_effective_timestamp"], 0)
        self.assertEqual(cases[40][5]["new_multiplier"],
                         6.25)
        self.assertEqual(
            cases[40][5]
            ["new_multiplier_effective_timestamp"], 2020)
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1000500)
        self.assertEqual(final["src_amount"], 856072)
        self.assertEqual(final["dst_amount"], 144428)
        # Enabling is [30, 0] on the destination
        # writable, the multisig owner unsigned, then
        # the member signer accounts; disabling is
        # [30, 1], and the unsigned form lists the
        # multisig itself unsigned beside one member.
        self.assertEqual(cases[10][1][2], bytes([30, 0]))
        self.assertEqual(
            cases[10][1][1],
            [(addresses["dst"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        self.assertEqual(
            cases[8][1][1],
            [(addresses["dst"], False, True),
             (addresses["multisig"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False)])
        self.assertEqual(cases[37][1][2], bytes([30, 1]))
        # The not-immediate case separates the memo
        # from the checked transfer with a conversion;
        # the plain transfer with a memo at 16 carries
        # no mint account and states the raw amount.
        self.assertEqual(
            instructions(cases[14])[1][2],
            bytes([23]) + struct.pack("<Q", 1000000))
        self.assertEqual(
            instructions(cases[14])[2][2],
            bytes([12]) + struct.pack("<Q", 111111)
            + bytes([behavior.DECIMALS]))
        self.assertEqual(
            instructions(cases[16])[1][2],
            bytes([3]) + struct.pack("<Q", 23456))
        self.assertEqual(
            [account for account, _s, _w
             in instructions(cases[16])[1][1]],
            [addresses["src"], addresses["dst"],
             addresses["holder"], addresses["holder"]])
        # Scheduling is [43, 1] plus the multiplier
        # and timestamp, rotating the multiplier
        # authority and the destination owner is
        # SetAuthority types 15 and 2, clearing each
        # to none.
        self.assertEqual(
            cases[28][1][2],
            bytes([43, 1])
            + struct.pack("<dq", 3.3, 1020))
        self.assertEqual(cases[35][1][2][:3],
                         bytes([6, 15, 1]))
        self.assertEqual(cases[41][1][2],
                         bytes([6, 15, 0]))
        self.assertEqual(cases[46][1][2][:3],
                         bytes([6, 2, 1]))
        self.assertEqual(
            cases[46][1][1][0],
            (addresses["dst"], False, True))
        self.assertEqual(cases[48][1][2],
                         bytes([6, 2, 0]))
        # Conversions answer at each multiplier stage,
        # the account size is the plain 165, and only
        # the after-effective conversions wait.
        self.assertEqual(cases[0][6], b"2.5")
        self.assertEqual(
            cases[1][6], struct.pack("<Q", 999999))
        self.assertEqual(
            cases[2][6], struct.pack("<Q", 165))
        self.assertEqual(cases[14][6], b"2.5")
        self.assertEqual(cases[20][6], b"2.5")
        self.assertEqual(cases[29][6], b"2.5")
        self.assertEqual(cases[32][6], b"3.3")
        self.assertEqual(cases[42][6], b"4")
        self.assertEqual(cases[45][6], b"6.25")
        self.assertEqual(
            [(i, case[7]) for i, case in enumerate(cases)
             if case[7] is not None],
            [(32, 1020), (45, 2020)])

    def test_multisig_memo_scaled_layout(self):
        addresses = self._multisig_memo_scaled_addresses()
        cases = self._multisig_memo_scaled_cases()
        pubkeys = {"multisig": addresses["multisig"],
                   "mint_key": addresses["mint_key"],
                   "new_key": addresses["new_key"]}

        # Mint before the first case and final: 226
        # bytes, zero padding to the account-type byte
        # at 165, then the ScaledUiAmount TLV (type
        # 25, length 56) alone.
        def mint_bytes(index):
            return test_validator \
                .memo_scaled_mint_bytes(
                    cases[index][5], pubkeys)

        for index in (0, 53):
            data = mint_bytes(index)
            self.assertEqual(len(data), 226)
            self.assertEqual(data[82:165], bytes(83))
            self.assertEqual(data[165], 1)
            self.assertEqual(
                data[166:170], struct.pack("<HH", 25, 56))
        self.assertEqual(
            mint_bytes(0)[170:202], addresses["multisig"])
        self.assertEqual(mint_bytes(53)[170:202], bytes(32))
        self.assertEqual(
            mint_bytes(0)[202:226],
            struct.pack("<dqd", 2.5, 0, 2.5))
        self.assertEqual(
            mint_bytes(53)[202:226],
            struct.pack("<dqd", 4.0, 2020, 6.25))
        self.assertEqual(
            test_validator.memo_scaled_mint_decode(
                mint_bytes(0)),
            {"multiplier_authority":
                 addresses["multisig"],
             "multiplier": 2.5,
             "new_multiplier_effective_timestamp": 0,
             "new_multiplier": 2.5})
        self.assertEqual(
            test_validator.memo_scaled_mint_decode(
                mint_bytes(53)),
            {"multiplier_authority": None,
             "multiplier": 4.0,
             "new_multiplier_effective_timestamp": 2020,
             "new_multiplier": 6.25})
        # A swapped TLV type or a truncated mint does
        # not decode.
        data = bytearray(mint_bytes(53))
        data[166:168] = struct.pack("<H", 8)
        self.assertIsNone(test_validator
                          .memo_scaled_mint_decode(
                              bytes(data)))
        self.assertIsNone(test_validator
                          .memo_scaled_mint_decode(
                              mint_bytes(53)[:225]))
        decoded_before = behavior.decode_mint(mint_bytes(0))
        self.assertEqual(
            decoded_before["mint_authority"],
            chain.b58encode(addresses["mint_key"]))
        self.assertIsNone(decoded_before["freeze_authority"])
        decoded_final = behavior.decode_mint(mint_bytes(53))
        self.assertEqual(decoded_final["supply"], 1000500)
        # Accounts are 171 bytes: the base account,
        # account type 2, then zero padding before the
        # gate is first enabled and the MemoTransfer
        # TLV (type 8, length 1) after.
        def account_bytes(amount, memo, owner=None):
            return test_validator \
                .memo_scaled_account_bytes(
                    addresses["mint"],
                    owner or addresses["multisig"],
                    amount, memo)

        ungated = account_bytes(10003, None)
        self.assertEqual(len(ungated), 171)
        self.assertEqual(ungated[165], 2)
        self.assertEqual(ungated[166:], bytes(5))
        self.assertEqual(
            test_validator.memo_scaled_account_decode(
                ungated), {"memo": None})
        gated = account_bytes(144428, True)
        self.assertEqual(
            gated[166:], struct.pack("<HH", 8, 1) + b"\x01")
        self.assertEqual(
            test_validator.memo_scaled_account_decode(
                gated), {"memo": True})
        disabled = account_bytes(
            144428, False, owner=addresses["new_key"])
        self.assertEqual(
            disabled[166:],
            struct.pack("<HH", 8, 1) + b"\x00")
        self.assertEqual(
            test_validator.memo_scaled_account_decode(
                disabled), {"memo": False})
        decoded_account = behavior.decode_account(disabled)
        self.assertEqual(decoded_account["amount"], 144428)
        self.assertEqual(
            decoded_account["owner"],
            chain.b58encode(addresses["new_key"]))

    def _multisig_memo_scaled_leg(self):
        cases = self._multisig_memo_scaled_cases()
        missing = "MissingRequiredSignature"
        kinds = [None] * 54
        codes = [None] * 54
        for i in (5, 6, 7, 8, 18, 21, 22, 23, 24, 26):
            kinds[i] = missing
        for i, code in ((9, 4), (12, 36), (13, 36),
                        (14, 36), (25, 4), (27, 66),
                        (30, 36), (33, 36), (36, 4),
                        (43, 36), (47, 4), (48, 12),
                        (49, 36), (52, 29), (53, 15)):
            kinds[i] = "Custom"
            codes[i] = code
        pending = {
            "amount-to-ui-amount-pending-while-gated":
                1020,
            "transfer-checked-no-memo-pending": 1020,
            "transfer-checked-with-memo-pending": 1020,
            "clear-multiplier-authority-while-gated":
                2020,
            "amount-to-ui-amount-cleared-pending"
            "-while-gated": 2020,
            "transfer-checked-no-memo-cleared-pending":
                2020,
            "transfer-checked-with-memo-cleared-pending":
                2020,
        }
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "memo_program_id": memo_bridge.MEMO_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "src": "src", "dst": "dst",
            "mint_len": 226, "account_len": 171,
            "src_owner": "holder",
            "dst_owner_before": "multisig",
            "dst_owner_after": "new-key",
            "holder_account": "holder",
            "mint_authority_account": "mint-key",
            "new_key_account": "new-key",
            "multiplier_authority_before": "multisig",
            "multiplier_authority_after": None,
            "multiplier_authority_decoded": None,
            "memo_dst_after": False,
            "memo_dst_decoded": False,
            "initial_multiplier": 2.5,
            "scheduled_multiplier": 3.3,
            "updated_multiplier": 4.0,
            "cleared_multiplier": 6.25,
            "first_delay_seconds": 20,
            "cleared_delay_seconds": 20,
            "first_effective_timestamp": 1020,
            "cleared_effective_timestamp": 2020,
            "clock_at_start": 1000,
            "clock_at_end": 2020,
            "waits": [
                {"label": label,
                 "target_timestamp": target,
                 "clock_before_wait": target - 1,
                 "clock_after_wait": target}
                for label, target in (
                    ("amount-to-ui-amount-after-effective"
                     "-while-gated", 1020),
                    ("amount-to-ui-amount-cleared"
                     "-after-effective-while-gated",
                     2020))],
            "multiplier_after": 4.0,
            "multiplier_decoded": 4.0,
            "new_multiplier_after": 6.25,
            "new_multiplier_decoded": 6.25,
            "effective_timestamp_after": 2020,
            "effective_timestamp_decoded": 2020,
            "memo_error_code": 36,
            "clear_owner_error_code": 12,
            "invalid_scale_error_code": 66,
            "no_authority_error_code": 29,
            "authority_not_supported_error_code": 15,
            "supply_after": 1000500,
            "src_amount_after": 856072,
            "dst_amount_after": 144428,
            "src_tail_hex": "02" + "00" * 5,
            "dst_tail_hex": "02" + "08000100" + "00",
            "mint_tail_hex":
                "01" + "19003800" + "00" * 32
                + struct.pack(
                    "<dqd", 4.0, 2020, 6.25).hex(),
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "return_data_hex": (
                     ret.hex() if ret is not None
                     else None),
                 "return_match": True,
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "clock_before_send": (
                     wait if wait is not None
                     else pending[label] - 1
                     if label in pending else 0),
                 "wait_until": wait,
                 "model": model}
                for (label, _ix, ok, _r, signers, model,
                     ret, wait), kind, code in zip(
                    cases, kinds, codes, strict=True)]}

    def test_multisig_memo_scaled_gate(self):
        gate = test_validator._multisig_memo_scaled_leg_ok
        leg = self._multisig_memo_scaled_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "multiplier_after": 6.25}))
        self.assertFalse(gate(
            {**leg, "new_multiplier_after": 4.0}))
        self.assertFalse(gate(
            {**leg, "memo_dst_after": True}))
        self.assertFalse(gate(
            {**leg, "dst_owner_after": "multisig"}))
        self.assertFalse(gate(
            {**leg, "supply_after": 1000501}))
        self.assertFalse(gate(
            {**leg, "memo_error_code": 17}))
        self.assertFalse(gate(
            {**leg, "clear_owner_error_code": 36}))
        self.assertFalse(gate(
            {**leg, "invalid_scale_error_code": 65}))
        self.assertFalse(gate(
            {**leg, "no_authority_error_code": 15}))
        self.assertFalse(gate(
            {**leg,
             "authority_not_supported_error_code": 29}))
        self.assertFalse(gate(
            {**leg, "mint_len": 231}))
        self.assertFalse(gate(
            {**leg, "account_len": 165}))
        self.assertFalse(gate(
            {**leg,
             "cleared_effective_timestamp": 1020}))
        self.assertFalse(gate(
            {**leg, "waits": leg["waits"][:1]}))
        self.assertFalse(gate(
            {**leg,
             "multiplier_authority_decoded": "new-key"}))

    def test_multisig_memo_scaled_mutations(self):
        gate = test_validator._multisig_memo_scaled_leg_ok
        leg = self._multisig_memo_scaled_leg()
        # Enabling or scheduling below threshold or by
        # the wrong authority, a transfer in without a
        # memo (either form, not-immediate, pending,
        # after-effective, cleared-pending, or after
        # the owner rotation), an invalid multiplier,
        # a former-multisig act after a rotation,
        # clearing the owner, or an act after the
        # multiplier clear succeeding each fails.
        for index in (5, 6, 7, 8, 9, 12, 13, 14, 18,
                      21, 25, 26, 27, 30, 33, 36, 43,
                      47, 48, 49, 52, 53):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # A conversion, the ungated transfer, a
        # threshold enable, disable, schedule, update,
        # or rotation, a raw transfer with a memo,
        # MintTo in, transferring out, or a clear
        # failing each fails.
        for index in (0, 1, 2, 3, 4, 10, 11, 15, 16,
                      17, 19, 20, 28, 29, 31, 32, 34,
                      35, 37, 38, 39, 40, 41, 42, 44,
                      45, 46, 50, 51):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 36}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # A gated transfer reading as frozen (Custom
        # 17), clearing the owner reading as the memo
        # gate (Custom 36), the invalid multiplier
        # reading as the cleared authority (Custom
        # 29), the below-threshold invalid update
        # reading as the scale refusal (Custom 66), a
        # pending conversion answering at the
        # scheduled multiplier, an after-effective
        # conversion answering at the old one, the
        # not-immediate refusal losing the conversion's
        # return data, a wait that starts past its
        # boundary, a pending transfer sent at its
        # boundary, or a refusal that moved state each
        # fail.
        for index, kind, code in (
                (12, "Custom", 17), (13, "Custom", 17),
                (48, "Custom", 36),
                (27, "Custom", 29),
                (26, "Custom", 66)):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_kind": kind,
                     "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "332e33"}
                if i == 29 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "322e35"}
                if i == 32 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": None}
                if i == 14 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "waits": [
                {**wait,
                 "clock_before_wait":
                     wait["target_timestamp"]}
                if i == 0 else wait
                for i, wait in enumerate(leg["waits"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "clock_before_send": 1020}
                if i == 30 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 12 else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_interest_default_state_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "delegate",
                 "mint_key", "new_key", "payer",
                 "multisig", "mint", "src", "dst", "late")
        addresses = {role: bytes([n]) * 32
                     for n, role in enumerate(roles,
                                              start=201)}
        addresses["late_rent"] = 2039280
        return addresses

    def _multisig_interest_default_state_cases(self):
        addresses = \
            self._multisig_interest_default_state_addresses()
        return list(test_validator
                    .multisig_interest_default_state_cases(
                        addresses))

    def test_multisig_interest_default_state_shapes(self):
        addresses = \
            self._multisig_interest_default_state_addresses()
        cases = self._multisig_interest_default_state_cases()
        self.assertEqual(len(cases), 54)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m, _e, _w
                in cases), 24)
        # Every instruction targets Token-2022 or the
        # system program (creating the late account,
        # case 47, then InitializeAccount3).
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        system = chain.b58decode(
            test_validator.SYSTEM_PROGRAM)

        def instructions(case):
            ix = case[1]
            return ([ix] if isinstance(ix[0],
                                       (bytes, bytearray))
                    else list(ix))

        self.assertTrue(all(
            ix[0] in (token_2022, system)
            for case in cases
            for ix in instructions(case)))
        self.assertEqual(cases[47][1][0][0], system)
        self.assertEqual(cases[47][1][1][0], token_2022)
        # Refusals leave the model untouched and answer
        # no return data; no case waits on the clock.
        for case, prev in zip(cases[1:], cases,
                              strict=False):
            if not case[2]:
                self.assertEqual(case[5], prev[5])
                self.assertIsNone(case[6])
        self.assertTrue(all(case[7] is None
                            for case in cases))
        # The source thaws at 9 and funds at 10, the
        # destination thaws at 25, takes the checked
        # transfer and the delegate at 27 and 28, and
        # re-freezes at 29 with the delegate still
        # approved through the frozen approve and revoke
        # refusals; the default updates at 46 and the
        # late account starts live at 47.
        self.assertEqual(
            [cases[i][5]["src_state"]
             for i in (0, 9, 53)],
            [2, 1, 1])
        self.assertEqual(
            [cases[i][5]["dst_state"]
             for i in (0, 25, 29, 53)],
            [2, 1, 2, 2])
        self.assertEqual(
            [cases[i][5]["default_state"]
             for i in (0, 45, 46, 53)],
            [2, 2, 1, 1])
        self.assertEqual(
            [cases[i][5]["dst_delegate"]
             for i in (27, 28, 33, 53)],
            [None, "delegate", "delegate", "delegate"])
        self.assertEqual(
            cases[53][5]["dst_delegated_amount"], 50000)
        # The freeze authority rotates at 35 and clears
        # at 49, the rate authority rotates at 39 and
        # clears at 42, and the rate moves 500 to 1000
        # while frozen at 20, to 250 after the freeze
        # rotation at 38, and to 750 by the plain key
        # while frozen at 41.
        self.assertEqual(
            [cases[i][5]["freeze_authority"]
             for i in (34, 35, 48, 49)],
            ["multisig", "new_key", "new_key", None])
        self.assertEqual(
            [cases[i][5]["rate_authority"]
             for i in (38, 39, 41, 42)],
            ["multisig", "new_key", "new_key", None])
        self.assertEqual(
            [cases[i][5]["current_rate"]
             for i in (0, 20, 38, 41, 53)],
            [500, 1000, 250, 750, 750])
        self.assertEqual(
            [cases[i][5]["rate_stage"]
             for i in (0, 20, 38, 41)],
            [0, 1, 2, 3])
        self.assertEqual(
            [cases[i][5]["late_exists"]
             for i in (46, 47)],
            [False, True])
        self.assertEqual(cases[47][5]["late_state"], 1)
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1000000)
        self.assertEqual(final["src_amount"], 889994)
        self.assertEqual(final["dst_amount"], 100003)
        self.assertEqual(final["late_amount"], 10003)
        # Thaw is [11] on the account writable, the
        # mint, the multisig freeze authority
        # unsigned, then the member signer accounts;
        # the unsigned form lists the multisig itself
        # unsigned beside one member, and freeze is
        # [10].
        self.assertEqual(cases[9][1][2], bytes([11]))
        self.assertEqual(
            cases[9][1][1],
            [(addresses["src"], False, True),
             (addresses["mint"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        self.assertEqual(
            cases[7][1][1],
            [(addresses["src"], False, True),
             (addresses["mint"], False, False),
             (addresses["multisig"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False)])
        self.assertEqual(cases[29][1][2], bytes([10]))
        # The plain transfer into the frozen
        # destination (11) carries no mint account,
        # the checked form (12) names it with the
        # decimals byte, and both state the same raw
        # refusal amount.
        self.assertEqual(
            cases[11][1][2],
            bytes([3]) + struct.pack("<Q", 111111))
        self.assertEqual(
            [account for account, _s, _w
             in cases[11][1][1]],
            [addresses["src"], addresses["dst"],
             addresses["holder"], addresses["holder"]])
        self.assertEqual(
            cases[12][1][2],
            bytes([12]) + struct.pack("<Q", 111111)
            + bytes([behavior.DECIMALS]))
        # Updating the rate is [33, 1] plus the i16
        # rate on the mint writable, the rate
        # authority, then the members;
        # UpdateDefaultAccountState is [28, 1, state];
        # rotating the freeze and rate authorities is
        # SetAuthority types 1 and 7, clearing each to
        # none.
        self.assertEqual(
            cases[20][1][2],
            bytes([33, 1]) + struct.pack("<h", 1000))
        self.assertEqual(
            cases[20][1][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        self.assertEqual(cases[46][1][2],
                         bytes([28, 1, 1]))
        self.assertEqual(cases[35][1][2][:3],
                         bytes([6, 1, 1]))
        self.assertEqual(cases[39][1][2][:3],
                         bytes([6, 7, 1]))
        self.assertEqual(cases[42][1][2],
                         bytes([6, 7, 0]))
        self.assertEqual(cases[49][1][2],
                         bytes([6, 1, 0]))
        # Burn from the frozen destination is [8],
        # approve is [4] with the amount (the frozen
        # attempt naming a different amount), and
        # revoke is [5].
        self.assertEqual(
            cases[31][1][2],
            bytes([8]) + struct.pack("<Q", 111111))
        self.assertEqual(
            cases[28][1][2],
            bytes([4]) + struct.pack("<Q", 50000))
        self.assertEqual(
            cases[32][1][2],
            bytes([4]) + struct.pack("<Q", 60000))
        self.assertEqual(cases[33][1][2], bytes([5]))
        # The late account is created at 165 bytes for
        # the modeled rent, owned by Token-2022, then
        # InitializeAccount3 names the holder owner.
        self.assertEqual(
            cases[47][1][0][2],
            struct.pack("<IQQ", 0, 2039280, 165)
            + token_2022)
        self.assertEqual(
            cases[47][1][1][2],
            bytes([18]) + addresses["holder"])
        # Conversions answer "1" at every rate stage,
        # frozen or thawed, converting "1" back rounds
        # to the full raw amount, and the account size
        # is the plain 165.
        for index in (0, 14, 26, 34, 45, 52):
            self.assertEqual(cases[index][6], b"1")
        self.assertEqual(
            cases[1][6], struct.pack("<Q", 1000000))
        self.assertEqual(
            cases[2][6], struct.pack("<Q", 165))

    def test_multisig_interest_default_state_layout(self):
        addresses = \
            self._multisig_interest_default_state_addresses()
        cases = self._multisig_interest_default_state_cases()
        pubkeys = {"multisig": addresses["multisig"],
                   "mint_key": addresses["mint_key"],
                   "new_key": addresses["new_key"]}
        initial_interest = {
            "initialization_timestamp": 1000,
            "pre_update_average_rate": 500,
            "last_update_timestamp": 1000,
            "current_rate": 500}
        final_interest = {
            "initialization_timestamp": 1000,
            "pre_update_average_rate": 600,
            "last_update_timestamp": 1010,
            "current_rate": 750}

        # Mint before the first case and final: 227
        # bytes, zero padding to the account-type byte
        # at 165, then the InterestBearingConfig TLV
        # (type 10, length 52) and the
        # DefaultAccountState TLV (type 6, length 1)
        # in initialization order.
        def mint_bytes(index, interest):
            return test_validator \
                .interest_default_state_mint_bytes(
                    cases[index][5], pubkeys, interest)

        for index, interest in ((0, initial_interest),
                                (53, final_interest)):
            data = mint_bytes(index, interest)
            self.assertEqual(len(data), 227)
            self.assertEqual(data[82:165], bytes(83))
            self.assertEqual(data[165], 1)
            self.assertEqual(
                data[166:170], struct.pack("<HH", 10, 52))
            self.assertEqual(
                data[222:226], struct.pack("<HH", 6, 1))
        self.assertEqual(mint_bytes(0, initial_interest)[226],
                         2)
        self.assertEqual(mint_bytes(53, final_interest)[226],
                         1)
        self.assertEqual(
            mint_bytes(0, initial_interest)[170:202],
            addresses["multisig"])
        self.assertEqual(
            mint_bytes(53, final_interest)[170:202],
            bytes(32))
        self.assertEqual(
            mint_bytes(0, initial_interest)[202:222],
            struct.pack("<qhqh", 1000, 500, 1000, 500))
        self.assertEqual(
            mint_bytes(53, final_interest)[202:222],
            struct.pack("<qhqh", 1000, 600, 1010, 750))
        self.assertEqual(
            test_validator
            .interest_default_state_mint_decode(
                mint_bytes(0, initial_interest)),
            {"rate_authority": addresses["multisig"],
             "initialization_timestamp": 1000,
             "pre_update_average_rate": 500,
             "last_update_timestamp": 1000,
             "current_rate": 500,
             "default_state": 2})
        self.assertEqual(
            test_validator
            .interest_default_state_mint_decode(
                mint_bytes(53, final_interest)),
            {"rate_authority": None,
             "initialization_timestamp": 1000,
             "pre_update_average_rate": 600,
             "last_update_timestamp": 1010,
             "current_rate": 750,
             "default_state": 1})
        # A swapped TLV type or a truncated mint does
        # not decode.
        data = bytearray(mint_bytes(53, final_interest))
        data[166:168] = struct.pack("<H", 6)
        self.assertIsNone(test_validator
                          .interest_default_state_mint_decode(
                              bytes(data)))
        self.assertIsNone(test_validator
                          .interest_default_state_mint_decode(
                              mint_bytes(53,
                                         final_interest)
                              [:226]))
        decoded_before = behavior.decode_mint(
            mint_bytes(0, initial_interest))
        self.assertEqual(
            decoded_before["mint_authority"],
            chain.b58encode(addresses["mint_key"]))
        self.assertEqual(
            decoded_before["freeze_authority"],
            chain.b58encode(addresses["multisig"]))
        decoded_final = behavior.decode_mint(
            mint_bytes(53, final_interest))
        self.assertIsNone(decoded_final["freeze_authority"])
        self.assertEqual(decoded_final["supply"], 1000000)
        # Accounts are plain 165 bytes with no tail,
        # in the modeled base state, the frozen
        # destination keeping its delegate.
        frozen_account = behavior.encode_account({
            "initialized": True, "mint": addresses["mint"],
            "owner": addresses["holder"], "amount": 100003,
            "delegate": addresses["delegate"], "state": 2,
            "is_native": None, "delegated_amount": 50000,
            "close_authority": None})
        self.assertEqual(len(frozen_account), 165)
        decoded_account = behavior.decode_account(
            frozen_account)
        self.assertEqual(decoded_account["amount"], 100003)
        self.assertEqual(decoded_account["state"], 2)
        self.assertEqual(
            decoded_account["delegate"],
            chain.b58encode(addresses["delegate"]))
        self.assertEqual(
            decoded_account["delegated_amount"], 50000)

    def _multisig_interest_default_state_leg(self):
        cases = self._multisig_interest_default_state_cases()
        missing = "MissingRequiredSignature"
        kinds = [None] * 54
        codes = [None] * 54
        for i in (4, 5, 6, 7, 15, 16, 17, 18, 21, 23):
            kinds[i] = missing
        for i, code in ((3, 17), (8, 4), (11, 17),
                        (12, 17), (13, 17), (19, 4),
                        (22, 4), (24, 4), (30, 17),
                        (31, 17), (32, 17), (33, 17),
                        (36, 4), (37, 4), (40, 4),
                        (43, 29), (44, 15), (50, 16),
                        (51, 29), (53, 17)):
            kinds[i] = "Custom"
            codes[i] = code
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "src": "src", "dst": "dst",
            "late": "late",
            "mint_len": 227, "account_len": 165,
            "src_owner": "holder", "dst_owner": "holder",
            "late_owner": "holder",
            "holder_account": "holder",
            "delegate_account": "delegate",
            "mint_authority_account": "mint-key",
            "new_key_account": "new-key",
            "freeze_authority_before": "multisig",
            "rate_authority_before": "multisig",
            "freeze_authority_after": None,
            "rate_authority_after": None,
            "rate_authority_decoded": None,
            "default_state_before": 2,
            "default_state_after": 1,
            "default_state_decoded": 1,
            "src_state_after": 1, "dst_state_after": 2,
            "late_state_after": 1,
            "initial_rate": 500,
            "updated_rate": 1000,
            "rotated_rate": 250,
            "final_rate": 750,
            "current_rate_after": 750,
            "current_rate_decoded": 750,
            "initialization_timestamp": 1000,
            "last_update_timestamp_after_first_update":
                1005,
            "pre_update_average_rate_after_first_update":
                500,
            "last_update_timestamp_after": 1010,
            "pre_update_average_rate_after": 600,
            "clock_at_start": 990,
            "clock_at_end": 1020,
            "waits": [],
            "frozen_error_code": 17,
            "mint_cannot_freeze_error_code": 16,
            "no_authority_error_code": 29,
            "authority_not_supported_error_code": 15,
            "supply_after": 1000000,
            "src_amount_after": 889994,
            "dst_amount_after": 100003,
            "late_amount_after": 10003,
            "dst_delegate_after": "delegate",
            "dst_delegated_amount_after": 50000,
            "src_tail_hex": "", "dst_tail_hex": "",
            "late_tail_hex": "",
            "mint_tail_hex":
                "01" + "0a003400" + "00" * 32
                + struct.pack(
                    "<qhqh", 1000, 600, 1010, 750).hex()
                + "06000100" + "01",
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "return_data_hex": (
                     ret.hex() if ret is not None
                     else None),
                 "return_match": True,
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "interest_match": True,
                 "clock_before_send": 0,
                 "wait_until": wait,
                 "model": model}
                for (label, _ix, ok, _r, signers, model,
                     ret, wait), kind, code in zip(
                    cases, kinds, codes, strict=True)]}

    def test_multisig_interest_default_state_gate(self):
        gate = test_validator \
            ._multisig_interest_default_state_leg_ok
        leg = self._multisig_interest_default_state_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "current_rate_after": 250}))
        self.assertFalse(gate(
            {**leg, "final_rate": 1000}))
        self.assertFalse(gate(
            {**leg, "default_state_after": 2}))
        self.assertFalse(gate(
            {**leg, "dst_state_after": 1}))
        self.assertFalse(gate(
            {**leg, "supply_after": 1000001}))
        self.assertFalse(gate(
            {**leg, "dst_delegate_after": None}))
        self.assertFalse(gate(
            {**leg, "dst_delegated_amount_after": 60000}))
        self.assertFalse(gate(
            {**leg, "frozen_error_code": 31}))
        self.assertFalse(gate(
            {**leg, "mint_cannot_freeze_error_code": 29}))
        self.assertFalse(gate(
            {**leg, "no_authority_error_code": 15}))
        self.assertFalse(gate(
            {**leg,
             "authority_not_supported_error_code": 29}))
        self.assertFalse(gate(
            {**leg, "mint_len": 228}))
        self.assertFalse(gate(
            {**leg, "account_len": 170}))
        self.assertFalse(gate(
            {**leg,
             "pre_update_average_rate_after_first_update":
             1000}))
        self.assertFalse(gate(
            {**leg, "pre_update_average_rate_after": 100}))
        self.assertFalse(gate(
            {**leg, "last_update_timestamp_after": 999}))
        self.assertFalse(gate(
            {**leg, "rate_authority_decoded": "new-key"}))

    def test_multisig_interest_default_state_mutations(self):
        gate = test_validator \
            ._multisig_interest_default_state_leg_ok
        leg = self._multisig_interest_default_state_leg()
        # Minting or transferring into a frozen
        # account, thawing, updating the rate, or
        # updating the default below threshold or by
        # the wrong authority, burning, approving, or
        # revoking on the frozen destination, a
        # former-multisig act after a rotation, or an
        # act after a clear succeeding each fails.
        for index in (3, 4, 6, 8, 11, 12, 13, 15, 19,
                      21, 22, 23, 24, 30, 31, 32, 33,
                      36, 37, 40, 43, 44, 50, 51, 53):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # A conversion, a threshold thaw, rate update,
        # transfer, approve, or freeze, a rotation,
        # updating the default, creating the late
        # account, or a clear failing each fails.
        for index in (0, 1, 2, 9, 10, 14, 20, 25, 26,
                      27, 28, 29, 34, 35, 38, 39, 41,
                      42, 45, 46, 47, 48, 49, 52):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 17}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The plain or checked transfer into the
        # frozen destination reading as the missing
        # mint (Custom 31), updating the rate after
        # the clear reading as AuthorityNotSupported
        # (Custom 15) or rotating back as
        # NoAuthorityExists (Custom 29), thawing after
        # the freeze clear reading as NoAuthorityExists
        # (Custom 29), updating the default after the
        # clear reading as MintCannotFreeze (Custom
        # 16), a conversion answering past the accrued
        # display, an interest mismatch, or a refusal
        # that moved state each fail.
        for index, kind, code in (
                (11, "Custom", 31), (12, "Custom", 31),
                (43, "Custom", 15), (44, "Custom", 29),
                (50, "Custom", 29), (51, "Custom", 16)):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_kind": kind,
                     "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "312e30"}
                if i == 14 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "interest_match": False}
                if i == 20 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 11 else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_nontransferable_transfer_fee_addresses(
            self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "mint_key",
                 "new_key", "payer", "ata_owner",
                 "multisig", "mint", "src", "dst",
                 "fee_dst", "ata")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=201)}

    def _multisig_nontransferable_transfer_fee_cases(self):
        return test_validator \
            .multisig_nontransferable_transfer_fee_cases(
                self
                ._multisig_nontransferable_transfer_fee_addresses(),
                7)

    def test_multisig_nontransferable_transfer_fee_shapes(
            self):
        addresses = self \
            ._multisig_nontransferable_transfer_fee_addresses()
        cases = self \
            ._multisig_nontransferable_transfer_fee_cases()
        self.assertEqual(len(cases), 54)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m, _e in cases),
            26)
        # Every instruction targets Token-2022 except
        # creating the ATA (case 15, the Associated
        # Token program).
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        ata_program = chain.b58decode(
            test_validator.ATA_PROGRAM_ID)
        self.assertTrue(all(
            ix[0] == token_2022
            for i, (_l, ix, _ok, _r, _s, _m, _e)
            in enumerate(cases) if i not in (15, 18)))
        self.assertEqual(cases[15][1][0], ata_program)
        self.assertEqual(cases[18][1][0], ata_program)
        # Refusals leave the model untouched, and no
        # case ever withholds a fee: every withheld
        # field and the mint total stay zero from the
        # first case to the last.
        for (_l, _ix, ok, _r, _s, model, _e), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        for _l, _ix, _ok, _r, _s, model, _e in cases:
            self.assertEqual(
                (model["src_withheld"],
                 model["dst_withheld"],
                 model["fee_dst_withheld"],
                 model["ata_withheld"],
                 model["mint_withheld"]),
                (0, 0, 0, 0, 0))
        # The ATA exists from 15, the newer fee is set
        # at 29 and again by the rotated-in authority
        # at 34, and each authority rotates and clears
        # on its own schedule.
        self.assertEqual(
            [cases[i][5]["ata_exists"] for i in (14, 15)],
            [False, True])
        self.assertEqual(
            [cases[i][5]["newer"] for i in (28, 29, 34, 53)],
            [(7, 4000, 250), (9, 9000, 500),
             (9, 7000, 400), (9, 7000, 400)])
        self.assertEqual(
            [cases[i][5]["config_authority"]
             for i in (31, 32, 39, 40)],
            ["multisig", "new_key", "new_key", None])
        self.assertEqual(
            [cases[i][5]["withdraw_authority"]
             for i in (35, 36, 43, 44)],
            ["multisig", "new_key", "new_key", None])
        self.assertEqual(
            [cases[i][5]["src_delegate"]
             for i in (8, 10, 52, 53)],
            ["mallory", None, "mallory", None])
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1128013)
        self.assertEqual(final["src_amount"], 990000)
        self.assertEqual(final["dst_amount"], 103000)
        self.assertEqual(final["fee_dst_amount"], 13)
        self.assertEqual(final["ata_amount"], 35000)
        # The account-size answer and the ATA create
        # answer are the 186-byte account length; no
        # other case answers return data.
        self.assertEqual(
            [case[6] for case in cases if case[6] is not None],
            [struct.pack("<Q", 186)] * 2)
        self.assertEqual(cases[0][1][2], bytes([21]))
        self.assertEqual(
            cases[0][1][1],
            [(addresses["mint"], False, False)])
        # The plain form (3) carries no mint account;
        # the correct-fee (5) and wrong-fee (6)
        # with-fee forms differ only in the stated
        # fee, as do the newer-fee (30) and older-fee
        # (31) statements after SetTransferFee.
        self.assertEqual(
            cases[3][1][2],
            bytes([3]) + struct.pack("<Q", 111111))
        self.assertEqual(
            [account for account, _s, _w in cases[3][1][1]],
            [addresses["src"], addresses["dst"],
             addresses["holder"], addresses["holder"]])
        self.assertEqual(cases[5][1][2][:-8],
                         cases[6][1][2][:-8])
        self.assertEqual(
            struct.unpack("<Q", cases[5][1][2][-8:])[0],
            2500)
        self.assertEqual(
            struct.unpack("<Q", cases[6][1][2][-8:])[0],
            3000)
        self.assertEqual(cases[30][1][2][:-8],
                         cases[31][1][2][:-8])
        self.assertEqual(
            struct.unpack("<Q", cases[30][1][2][-8:])[0],
            2000)
        self.assertEqual(
            struct.unpack("<Q", cases[31][1][2][-8:])[0],
            1000)
        # Harvest is [26, 4] on the mint and the three
        # source accounts writable with no authority;
        # withdraw from accounts is [26, 3, 3] and from
        # the mint [26, 2]; SetTransferFee is [26, 5]
        # plus basis points and maximum; rotating and
        # clearing the config and withdraw authorities
        # is SetAuthority types 4 and 5.
        self.assertEqual(cases[19][1][2], bytes([26, 4]))
        self.assertEqual(
            cases[19][1][1],
            [(addresses["mint"], False, True),
             (addresses["src"], False, True),
             (addresses["dst"], False, True),
             (addresses["ata"], False, True)])
        self.assertEqual(cases[25][1][2], bytes([26, 3, 3]))
        self.assertEqual(cases[26][1][2], bytes([26, 2]))
        self.assertEqual(
            cases[29][1][2],
            bytes([26, 5]) + struct.pack("<HQ", 500, 9000))
        self.assertEqual(cases[32][1][2][:3],
                         bytes([6, 4, 1]))
        self.assertEqual(cases[36][1][2][:3],
                         bytes([6, 5, 1]))
        self.assertEqual(cases[40][1][2], bytes([6, 4, 0]))
        self.assertEqual(cases[44][1][2], bytes([6, 5, 0]))
        # Re-initializing is [26, 0] plus the two
        # authority COptions and the fee for the config
        # and [32] alone for non-transferable;
        # approving the delegate is ApproveChecked
        # [13] and revoking is [5].
        self.assertEqual(cases[1][1][2][:2], bytes([26, 0]))
        self.assertEqual(cases[2][1][2], bytes([32]))
        self.assertEqual(
            cases[8][1][2],
            bytes([13]) + struct.pack("<Q", 50000)
            + bytes([behavior.DECIMALS]))
        self.assertEqual(cases[10][1][2], bytes([5]))

    def test_multisig_nontransferable_transfer_fee_layout(
            self):
        addresses = self \
            ._multisig_nontransferable_transfer_fee_addresses()
        cases = self \
            ._multisig_nontransferable_transfer_fee_cases()
        pubkeys = {"multisig": addresses["multisig"],
                   "new_key": addresses["new_key"]}
        alt_model = {
            "supply": 0, "mint_withheld": 0,
            "newer": (7, 4000, 250),
            "config_authority": "multisig",
            "withdraw_authority": "multisig"}

        def mint_bytes(index, reversed_order=False):
            model = alt_model if reversed_order \
                else cases[index][5]
            return test_validator \
                .nontransferable_transfer_fee_mint_bytes(
                    addresses["mint_key"], 7, model,
                    pubkeys, reversed_order=reversed_order)

        # Both orders are 282 bytes with zero padding
        # to the account-type byte at 165; the main
        # mint's tail is the TransferFeeConfig TLV
        # (type 1, length 108) then the empty
        # NonTransferable TLV (type 9, length 0), the
        # second mint's the reverse.
        for index in (0, 53):
            data = mint_bytes(index)
            self.assertEqual(len(data), 282)
            self.assertEqual(data[82:165], bytes(83))
            self.assertEqual(data[165], 1)
            self.assertEqual(
                data[166:170], struct.pack("<HH", 1, 108))
            self.assertEqual(
                data[278:282], struct.pack("<HH", 9, 0))
        alt = mint_bytes(0, reversed_order=True)
        self.assertEqual(len(alt), 282)
        self.assertEqual(alt[165], 1)
        self.assertEqual(
            alt[166:170], struct.pack("<HH", 9, 0))
        self.assertEqual(
            alt[170:174], struct.pack("<HH", 1, 108))
        self.assertEqual(
            mint_bytes(0)[170:202], addresses["multisig"])
        self.assertEqual(
            mint_bytes(0)[202:234], addresses["multisig"])
        self.assertEqual(mint_bytes(53)[170:234], bytes(64))
        self.assertEqual(
            test_validator
            .nontransferable_transfer_fee_mint_decode(
                mint_bytes(0)),
            {"config_authority": addresses["multisig"],
             "withdraw_authority": addresses["multisig"],
             "withheld": 0,
             "older": (7, 4000, 250),
             "newer": (7, 4000, 250)})
        self.assertEqual(
            test_validator
            .nontransferable_transfer_fee_mint_decode(
                mint_bytes(53)),
            {"config_authority": None,
             "withdraw_authority": None,
             "withheld": 0,
             "older": (7, 4000, 250),
             "newer": (9, 7000, 400)})
        self.assertEqual(
            test_validator
            .nontransferable_transfer_fee_mint_decode(
                alt, reversed_order=True),
            {"config_authority": addresses["multisig"],
             "withdraw_authority": addresses["multisig"],
             "withheld": 0,
             "older": (7, 4000, 250),
             "newer": (7, 4000, 250)})
        # Each order read as the other, and a truncated
        # mint, do not decode.
        self.assertIsNone(test_validator
                          .nontransferable_transfer_fee_mint_decode(
                              mint_bytes(53),
                              reversed_order=True))
        self.assertIsNone(test_validator
                          .nontransferable_transfer_fee_mint_decode(
                              alt))
        self.assertIsNone(test_validator
                          .nontransferable_transfer_fee_mint_decode(
                              mint_bytes(53)[:281]))
        decoded_final = behavior.decode_mint(mint_bytes(53))
        self.assertEqual(
            decoded_final["mint_authority"],
            chain.b58encode(addresses["mint_key"]))
        self.assertIsNone(decoded_final["freeze_authority"])
        self.assertEqual(decoded_final["supply"], 1128013)
        self.assertEqual(
            behavior.decode_mint(alt)["supply"], 0)
        # Accounts are 186 bytes: account type 2, then
        # the TransferFeeAmount (type 2, length 8,
        # withheld zero), NonTransferableAccount (type
        # 13), and ImmutableOwner (type 7) TLVs; the
        # ATA carries ImmutableOwner first.
        account = test_validator \
            .nontransferable_transfer_fee_account_bytes(
                addresses["mint"], addresses["holder"],
                990000, 0)
        self.assertEqual(len(account), 186)
        self.assertEqual(
            account[165:].hex(),
            "020200080000000000000000000d00000007000000")
        ata = test_validator \
            .nontransferable_transfer_fee_account_bytes(
                addresses["mint"], addresses["ata_owner"],
                35000, 0, ata=True)
        self.assertEqual(len(ata), 186)
        self.assertEqual(
            ata[165:].hex(),
            "02070000000200080000000000000000000d000000")
        decoded_account = behavior.decode_account(account)
        self.assertEqual(decoded_account["amount"], 990000)
        self.assertEqual(decoded_account["state"], 1)
        self.assertIsNone(decoded_account["delegate"])

    def _multisig_nontransferable_transfer_fee_leg(self):
        cases = self \
            ._multisig_nontransferable_transfer_fee_cases()
        missing = "MissingRequiredSignature"
        kinds = [None, 'Custom', 'Custom', 'Custom',
                 'Custom', 'Custom', 'Custom', 'Custom',
                 None, 'Custom', None, 'Custom', None,
                 None, None, None, None, 'Custom',
                 'IllegalOwner', None, missing, missing,
                 missing, missing, 'Custom', None, None,
                 missing, 'Custom', None, 'Custom',
                 'Custom', None, 'Custom', None, None,
                 None, 'Custom', None, None, None,
                 'Custom', 'Custom', None, None, 'Custom',
                 'Custom', None, 'Custom', 'Custom', None,
                 None, None, None]
        codes = [None, 6, 6, 37, 37, 37, 37, 37, None, 37,
                 None, 34, None, None, None, None, None,
                 37, None, None, None, None, None, None,
                 4, None, None, None, 4, None, 37, 37,
                 None, 4, None, None, None, 4, None, None,
                 None, 29, 15, None, None, 29, 15, None,
                 37, 37, None, None, None, None]
        members = ["member-a", "member-b", "member-c"]
        epoch = 7
        setup_steps = [
            'create-multisig', 'create-mint',
            'create-alt_mint', 'create-src', 'create-dst',
            'create-fee_dst', 'initialize-multisig',
            'initialize-transfer-fee-config',
            'initialize-non-transferable',
            'initialize-mint',
            'initialize-alt-non-transferable',
            'initialize-alt-transfer-fee-config',
            'initialize-alt-mint', 'initialize-src',
            'initialize-dst', 'initialize-fee-dst',
            'mint-src-amount', 'mint-dst-amount',
            'mint-fee-dst-amount']
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "alt_mint": "alt-mint",
            "src": "src", "dst": "dst",
            "fee_dst": "fee-dst", "ata": "ata",
            "mint_len": 282, "alt_mint_len": 282,
            "account_len": 186, "ata_len": 186,
            "src_owner": "holder", "dst_owner": "holder",
            "fee_dst_owner": "holder",
            "ata_owner": "ata-owner",
            "holder_account": "holder",
            "mint_authority_account": "mint-key",
            "new_key_account": "new-key",
            "config_authority_before": "multisig",
            "withdraw_authority_before": "multisig",
            "config_authority_after": None,
            "withdraw_authority_after": None,
            "config_authority_decoded": None,
            "withdraw_authority_decoded": None,
            "alt_config_authority_decoded": "multisig",
            "alt_withdraw_authority_decoded": "multisig",
            "alt_supply_after": 0,
            "alt_withheld_decoded": 0,
            "alt_older_fee_decoded": [epoch, 4000, 250],
            "alt_newer_fee_decoded": [epoch, 4000, 250],
            "non_transferable_error_code": 37,
            "immutable_owner_error_code": 34,
            "already_in_use_error_code": 6,
            "owner_mismatch_error_code": 4,
            "no_authority_error_code": 29,
            "authority_not_supported_error_code": 15,
            "fee_basis_points": 250, "fee_maximum": 4000,
            "fee_epoch": epoch, "epoch_after": epoch,
            "new_fee_basis_points": 500,
            "new_fee_maximum": 9000,
            "rotated_fee_basis_points": 400,
            "rotated_fee_maximum": 7000,
            "new_fee_epoch": epoch + 2,
            "refusal_amount": 111111,
            "src_amount_before": 1000000,
            "dst_amount_before": 7,
            "fee_dst_amount_before": 13,
            "supply_after": 1128013,
            "src_amount_after": 990000,
            "dst_amount_after": 103000,
            "fee_dst_amount_after": 13,
            "ata_amount_after": 35000,
            "src_withheld_after": 0,
            "dst_withheld_after": 0,
            "fee_dst_withheld_after": 0,
            "ata_withheld_after": 0,
            "mint_withheld_after": 0,
            "mint_withheld_decoded": 0,
            "older_fee_decoded": [epoch, 4000, 250],
            "newer_fee_decoded": [epoch + 2, 7000, 400],
            "src_tail_hex":
                "020200080000000000000000000d00000007000000",
            "dst_tail_hex":
                "020200080000000000000000000d00000007000000",
            "fee_dst_tail_hex":
                "020200080000000000000000000d00000007000000",
            "ata_tail_hex":
                "02070000000200080000000000000000000d000000",
            "mint_tail_hex":
                "01" + "01006c00" + "00" * 64
                + struct.pack("<Q", 0).hex()
                + struct.pack("<QQH", epoch, 4000, 250).hex()
                + struct.pack(
                    "<QQH", epoch + 2, 7000, 400).hex()
                + "09000000",
            "alt_mint_tail_hex":
                "01" + "09000000" + "01006c00" + "11" * 64
                + struct.pack("<Q", 0).hex()
                + struct.pack("<QQH", epoch, 4000, 250).hex()
                + struct.pack("<QQH", epoch, 4000, 250).hex(),
            "setup": [{"step": step, "sig": "sig",
                       "err": None}
                      for step in setup_steps],
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "return_data_hex": (
                     expected.hex()
                     if expected is not None else None),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "return_match": True,
                 "model": model}
                for (label, _ix, ok, _r, signers, model,
                     expected), kind, code in zip(
                    cases, kinds, codes, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(9)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mint_decoded": {
                "supply": 1128013, "decimals": 6,
                "mint_authority": "mint-key",
                "freeze_authority": None},
            "alt_mint_decoded": {
                "supply": 0, "decimals": 6,
                "mint_authority": "mint-key",
                "freeze_authority": None},
            "src_decoded": {
                "amount": 990000, "owner": "holder",
                "state": 1, "close_authority": None},
            "dst_decoded": {
                "amount": 103000, "owner": "holder",
                "state": 1, "close_authority": None}}

    def test_multisig_nontransferable_transfer_fee_gate(
            self):
        gate = test_validator \
            ._multisig_nontransferable_transfer_fee_leg_ok
        leg = self._multisig_nontransferable_transfer_fee_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "alt_supply_after": 1}))
        self.assertFalse(gate(
            {**leg, "alt_config_authority_decoded":
              "new-key"}))
        self.assertFalse(gate(
            {**leg, "config_authority_after": "multisig"}))
        self.assertFalse(gate(
            {**leg, "supply_after": 1128014}))
        self.assertFalse(gate(
            {**leg, "dst_withheld_after": 2500}))
        self.assertFalse(gate(
            {**leg, "mint_withheld_decoded": 2500}))
        self.assertFalse(gate(
            {**leg, "non_transferable_error_code": 32}))
        self.assertFalse(gate(
            {**leg, "mint_len": 283}))
        self.assertFalse(gate(
            {**leg, "alt_mint_len": 278}))
        self.assertFalse(gate(
            {**leg, "ata_tail_hex":
              "020200080000000000000000000d00000007000000"}))
        self.assertFalse(gate(
            {**leg, "alt_mint_tail_hex":
              leg["mint_tail_hex"]}))
        self.assertFalse(gate(
            {**leg, "setup": leg["setup"][:-1]}))

    def test_multisig_nontransferable_transfer_fee_mutations(
            self):
        gate = test_validator \
            ._multisig_nontransferable_transfer_fee_leg_ok
        leg = self._multisig_nontransferable_transfer_fee_leg()
        # A transfer form landing, withdrawing or
        # setting the fee below threshold or by the
        # wrong or former authority, or a cleared
        # authority acting each succeeding fails.
        for index in (1, 3, 4, 5, 6, 9, 17, 20, 24, 27,
                      28, 30, 33, 37, 41, 42, 45, 46, 48,
                      49):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # Harvesting or withdrawing the zero, setting
        # the fee, rotating or clearing an authority,
        # minting, burning, approving, or revoking
        # each failing fails.
        for index in (0, 8, 12, 15, 19, 25, 26, 29, 32,
                      34, 35, 36, 38, 39, 40, 43, 44, 47,
                      50, 51, 53):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 37}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The precedence reading the other way -- the
        # plain form as mint-required (31) or a wrong
        # stated fee as fee mismatch (32) instead of
        # non-transferable (37), before or after the
        # fee is set -- a wrong authority as
        # non-transferable, or a refusal that moved
        # state each fail.
        for index, code in ((3, 31), (6, 32), (30, 32),
                            (48, 31), (24, 37), (41, 15),
                            (42, 29)):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 6 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": None}
                if i == 0 else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_pausable_interest_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "delegate",
                 "mint_key", "freeze_key", "new_key",
                 "multisig", "mint", "alt_mint",
                 "src", "dst", "spare")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles,
                                         start=201)}

    def _multisig_pausable_interest_cases(self):
        addresses = \
            self._multisig_pausable_interest_addresses()
        return test_validator \
            .multisig_pausable_interest_cases(addresses)

    def test_multisig_pausable_interest_shapes(self):
        addresses = \
            self._multisig_pausable_interest_addresses()
        cases = self._multisig_pausable_interest_cases()
        self.assertEqual(len(cases), 54)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m, _e
                in cases), 25)
        # Every instruction targets Token-2022.
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        self.assertTrue(all(
            case[1][0] == token_2022 for case in cases))
        # Refusals leave the model untouched and answer
        # no return data.
        for case, prev in zip(cases[1:], cases,
                              strict=False):
            if not case[2]:
                self.assertEqual(case[5], prev[5])
                self.assertIsNone(case[6])
        # The mint pauses at 12, resumes at 34, pauses
        # again by the plain key at 41, and ends stranded
        # paused; the pause authority rotates at 36 and
        # clears while paused at 42, the rate authority
        # rotates at 39 and clears while stranded at 50,
        # and the rate moves 500 to 1000 while paused at
        # 25, to 250 after the pause rotation at 38, and
        # to 750 while stranded at 45.
        self.assertEqual(
            [cases[i][5]["paused"]
             for i in (11, 12, 33, 34, 40, 41, 53)],
            [False, True, True, False, False, True, True])
        self.assertEqual(
            [cases[i][5]["pause_authority"]
             for i in (35, 36, 41, 42)],
            ["multisig", "new_key", "new_key", None])
        self.assertEqual(
            [cases[i][5]["rate_authority"]
             for i in (38, 39, 49, 50)],
            ["multisig", "new_key", "new_key", None])
        self.assertEqual(
            [cases[i][5]["current_rate"]
             for i in (0, 25, 38, 45, 53)],
            [500, 1000, 250, 750, 750])
        self.assertEqual(
            [cases[i][5]["rate_stage"]
             for i in (0, 25, 38, 45)],
            [0, 1, 2, 3])
        # The delegate is approved while paused at 26,
        # survives its refused transfer at 27, and is
        # revoked while paused at 28; the destination
        # freezes and thaws while paused at 29 and 30,
        # and the spare closes while paused at 31.
        self.assertEqual(
            [cases[i][5]["delegate"]
             for i in (25, 26, 27, 28)],
            [None, "delegate", "delegate", None])
        self.assertEqual(
            cases[26][5]["delegated_amount"], 50000)
        self.assertEqual(
            [cases[i][5]["dst_state"]
             for i in (28, 29, 30)],
            [1, 2, 1])
        self.assertEqual(
            [cases[i][5]["spare_closed"]
             for i in (30, 31)],
            [False, True])
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1000007)
        self.assertEqual(final["src_amount"], 889994)
        self.assertEqual(final["dst_amount"], 110013)
        # Re-initializing is [44, 0] plus the pause
        # authority and [33, 0] plus the rate authority
        # and the i16 rate, each on the mint alone.
        self.assertEqual(
            cases[3][1][2],
            bytes([44, 0]) + addresses["multisig"])
        self.assertEqual(
            cases[3][1][1],
            [(addresses["mint"], False, True)])
        self.assertEqual(
            cases[4][1][2],
            bytes([33, 0]) + addresses["multisig"]
            + struct.pack("<h", 500))
        # The plain transfer (5, and again while paused
        # at 15 and stranded at 48) carries no mint
        # account; the checked form (6, 14, 47) names it
        # with the decimals byte, all stating the same
        # raw refusal amount where refused.
        for index in (5, 15, 48):
            self.assertEqual(
                cases[index][1][2],
                bytes([3]) + struct.pack("<Q", 111111))
            self.assertEqual(
                [account for account, _s, _w
                 in cases[index][1][1]],
                [addresses["src"], addresses["dst"],
                 addresses["holder"], addresses["holder"]])
        for index in (14, 47):
            self.assertEqual(
                cases[index][1][2],
                bytes([12]) + struct.pack("<Q", 111111)
                + bytes([behavior.DECIMALS]))
        # Pause is [44, 1] and resume [44, 2] on the
        # mint writable, the pause authority unsigned,
        # then the member signer accounts; the unsigned
        # form lists the multisig itself unsigned beside
        # one member.
        self.assertEqual(cases[12][1][2], bytes([44, 1]))
        self.assertEqual(
            cases[12][1][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        self.assertEqual(
            cases[10][1][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False)])
        self.assertEqual(cases[34][1][2], bytes([44, 2]))
        # Updating the rate is [33, 1] plus the i16 rate
        # on the mint writable, the rate authority, then
        # the members; rotating the pause and rate
        # authorities is SetAuthority types 16 and 7,
        # clearing each to none.
        self.assertEqual(
            cases[25][1][2],
            bytes([33, 1]) + struct.pack("<h", 1000))
        self.assertEqual(
            cases[25][1][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        self.assertEqual(cases[36][1][2][:3],
                         bytes([6, 16, 1]))
        self.assertEqual(cases[39][1][2][:3],
                         bytes([6, 7, 1]))
        self.assertEqual(cases[42][1][2],
                         bytes([6, 16, 0]))
        self.assertEqual(cases[50][1][2],
                         bytes([6, 7, 0]))
        # MintTo while paused is [7], the plain burn
        # [8], the stranded checked burn [15] with the
        # decimals byte, approve [4] with the amount,
        # revoke [5], freeze [10], thaw [11], and close
        # [9].
        self.assertEqual(
            cases[16][1][2],
            bytes([7]) + struct.pack("<Q", 111111))
        self.assertEqual(
            cases[17][1][2],
            bytes([8]) + struct.pack("<Q", 111111))
        self.assertEqual(
            cases[49][1][2],
            bytes([15]) + struct.pack("<Q", 111111)
            + bytes([behavior.DECIMALS]))
        self.assertEqual(
            cases[26][1][2],
            bytes([4]) + struct.pack("<Q", 50000))
        self.assertEqual(cases[28][1][2], bytes([5]))
        self.assertEqual(cases[29][1][2], bytes([10]))
        self.assertEqual(cases[30][1][2], bytes([11]))
        self.assertEqual(cases[31][1][2], bytes([9]))
        # Conversions answer "1" at every rate stage,
        # paused or not, converting "1" back rounds to
        # the full raw amount, and the account size is
        # the pausable tail's 170.
        for index in (0, 18, 46, 53):
            self.assertEqual(cases[index][6], b"1")
        for index in (1, 19):
            self.assertEqual(
                cases[index][6],
                struct.pack("<Q", 1000000))
        self.assertEqual(
            cases[2][6], struct.pack("<Q", 170))

    def test_multisig_pausable_interest_layout(self):
        addresses = \
            self._multisig_pausable_interest_addresses()
        cases = self._multisig_pausable_interest_cases()
        pubkeys = {"multisig": addresses["multisig"],
                   "mint_key": addresses["mint_key"],
                   "freeze_key": addresses["freeze_key"],
                   "new_key": addresses["new_key"]}
        initial_interest = {
            "initialization_timestamp": 1000,
            "pre_update_average_rate": 500,
            "last_update_timestamp": 1000,
            "current_rate": 500}
        final_interest = {
            "initialization_timestamp": 1000,
            "pre_update_average_rate": 600,
            "last_update_timestamp": 1010,
            "current_rate": 750}
        alt_model = {
            "supply": 0, "paused": False,
            "pause_authority": "multisig",
            "rate_authority": "multisig",
            "current_rate": 500, "rate_stage": 0}

        # Mint before the first case and final: 259
        # bytes, zero padding to the account-type byte
        # at 165, then the Pausable TLV (type 26, length
        # 33) and the InterestBearingConfig TLV (type
        # 10, length 52) in initialization order; the
        # reverse-order mint carries the same pair
        # interest first at the same length.
        def mint_bytes(index, interest):
            return test_validator \
                .pausable_interest_mint_bytes(
                    cases[index][5], pubkeys, interest)

        for index, interest in ((0, initial_interest),
                                (53, final_interest)):
            data = mint_bytes(index, interest)
            self.assertEqual(len(data), 259)
            self.assertEqual(data[82:165], bytes(83))
            self.assertEqual(data[165], 1)
            self.assertEqual(
                data[166:170], struct.pack("<HH", 26, 33))
            self.assertEqual(
                data[203:207], struct.pack("<HH", 10, 52))
        self.assertEqual(
            mint_bytes(0, initial_interest)[170:202],
            addresses["multisig"])
        self.assertEqual(
            mint_bytes(0, initial_interest)[202], 0)
        self.assertEqual(
            mint_bytes(53, final_interest)[170:202],
            bytes(32))
        self.assertEqual(
            mint_bytes(53, final_interest)[202], 1)
        self.assertEqual(
            mint_bytes(0, initial_interest)[207:239],
            addresses["multisig"])
        self.assertEqual(
            mint_bytes(53, final_interest)[207:239],
            bytes(32))
        self.assertEqual(
            mint_bytes(0, initial_interest)[239:259],
            struct.pack("<qhqh", 1000, 500, 1000, 500))
        self.assertEqual(
            mint_bytes(53, final_interest)[239:259],
            struct.pack("<qhqh", 1000, 600, 1010, 750))
        alt_data = test_validator \
            .pausable_interest_mint_bytes(
                alt_model, pubkeys, initial_interest,
                reversed_order=True)
        self.assertEqual(len(alt_data), 259)
        self.assertEqual(
            alt_data[166:170], struct.pack("<HH", 10, 52))
        self.assertEqual(
            alt_data[222:226], struct.pack("<HH", 26, 33))
        self.assertEqual(
            test_validator.pausable_interest_mint_decode(
                mint_bytes(0, initial_interest)),
            {"rate_authority": addresses["multisig"],
             "initialization_timestamp": 1000,
             "pre_update_average_rate": 500,
             "last_update_timestamp": 1000,
             "current_rate": 500,
             "pause_authority": addresses["multisig"],
             "paused": 0})
        self.assertEqual(
            test_validator.pausable_interest_mint_decode(
                mint_bytes(53, final_interest)),
            {"rate_authority": None,
             "initialization_timestamp": 1000,
             "pre_update_average_rate": 600,
             "last_update_timestamp": 1010,
             "current_rate": 750,
             "pause_authority": None,
             "paused": 1})
        self.assertEqual(
            test_validator.pausable_interest_mint_decode(
                alt_data, reversed_order=True),
            {"rate_authority": addresses["multisig"],
             "initialization_timestamp": 1000,
             "pre_update_average_rate": 500,
             "last_update_timestamp": 1000,
             "current_rate": 500,
             "pause_authority": addresses["multisig"],
             "paused": 0})
        # The wrong order, a swapped TLV type, or a
        # truncated mint does not decode.
        self.assertIsNone(test_validator
                          .pausable_interest_mint_decode(
                              alt_data))
        self.assertIsNone(test_validator
                          .pausable_interest_mint_decode(
                              mint_bytes(0,
                                         initial_interest),
                              reversed_order=True))
        data = bytearray(mint_bytes(53, final_interest))
        data[166:168] = struct.pack("<H", 10)
        self.assertIsNone(test_validator
                          .pausable_interest_mint_decode(
                              bytes(data)))
        self.assertIsNone(test_validator
                          .pausable_interest_mint_decode(
                              mint_bytes(53,
                                         final_interest)
                              [:258]))
        decoded_before = behavior.decode_mint(
            mint_bytes(0, initial_interest))
        self.assertEqual(
            decoded_before["mint_authority"],
            chain.b58encode(addresses["mint_key"]))
        self.assertEqual(
            decoded_before["freeze_authority"],
            chain.b58encode(addresses["freeze_key"]))
        decoded_final = behavior.decode_mint(
            mint_bytes(53, final_interest))
        self.assertEqual(decoded_final["supply"], 1000007)
        # Accounts are 170 bytes with the zero-length
        # PausableAccount tail, in the modeled base
        # state.
        account = test_validator.pausable_account_bytes(
            addresses["mint"], addresses["holder"],
            110013, 1)
        self.assertEqual(len(account), 170)
        self.assertEqual(account[165:], bytes([2])
                         + struct.pack("<HH", 27, 0))
        decoded_account = behavior.decode_account(account)
        self.assertEqual(decoded_account["amount"], 110013)
        self.assertEqual(decoded_account["state"], 1)

    def _multisig_pausable_interest_leg(self):
        cases = self._multisig_pausable_interest_cases()
        missing = "MissingRequiredSignature"
        kinds = [None] * 54
        codes = [None] * 54
        for i in (7, 8, 9, 10, 20, 21, 22, 23, 32):
            kinds[i] = missing
        for i, code in ((3, 6), (4, 6), (5, 31),
                        (11, 4), (14, 67), (15, 31),
                        (16, 67), (17, 67), (24, 4),
                        (27, 67), (33, 4), (37, 4),
                        (40, 4), (43, 15), (44, 15),
                        (47, 67), (48, 31), (49, 67),
                        (51, 29), (52, 15)):
            kinds[i] = "Custom"
            codes[i] = code
        members = ["member-a", "member-b", "member-c"]
        steps = ['create-multisig', 'create-mint',
                 'create-alt_mint', 'create-src',
                 'create-dst', 'create-spare',
                 'initialize-multisig',
                 'initialize-pausable',
                 'initialize-interest-bearing',
                 'initialize-mint',
                 'initialize-alt-interest-bearing',
                 'initialize-alt-pausable',
                 'initialize-alt-mint', 'initialize-src',
                 'initialize-dst', 'initialize-spare',
                 'mint-src-amount', 'mint-dst-amount']
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "alt_mint": "alt-mint",
            "src": "src", "dst": "dst", "spare": "spare",
            "mint_len": 259, "alt_mint_len": 259,
            "account_len": 170,
            "src_owner": "holder", "dst_owner": "holder",
            "holder_account": "holder",
            "delegate_account": "delegate",
            "mint_authority_account": "mint-key",
            "freeze_authority_account": "freeze-key",
            "new_key_account": "new-key",
            "pause_authority_before": "multisig",
            "rate_authority_before": "multisig",
            "pause_authority_after": None,
            "rate_authority_after": None,
            "pause_authority_decoded": None,
            "rate_authority_decoded": None,
            "alt_pause_authority_decoded": "multisig",
            "alt_rate_authority_decoded": "multisig",
            "alt_paused_decoded": 0,
            "alt_current_rate_decoded": 500,
            "alt_supply_after": 0,
            "paused_after": True, "paused_decoded": 1,
            "dst_state_after": 1,
            "spare_closed": True,
            "spare_lamports_before_close": 767350,
            "holder_lamports_before": 0,
            "holder_lamports_after": 767350,
            "holder_lamports_delta": 767350,
            "initial_rate": 500,
            "updated_rate": 1000,
            "rotated_rate": 250,
            "final_rate": 750,
            "current_rate_after": 750,
            "current_rate_decoded": 750,
            "initialization_timestamp": 1000,
            "last_update_timestamp_after_first_update":
                1005,
            "pre_update_average_rate_after_first_update":
                500,
            "last_update_timestamp_after": 1010,
            "pre_update_average_rate_after": 600,
            "clock_at_start": 990,
            "clock_at_end": 1020,
            "waits": [],
            "mint_paused_error_code": 67,
            "mint_required_error_code": 31,
            "already_in_use_error_code": 6,
            "owner_mismatch_error_code": 4,
            "no_authority_error_code": 29,
            "authority_not_supported_error_code": 15,
            "supply_after": 1000007,
            "src_amount_after": 889994,
            "dst_amount_after": 110013,
            "delegate_after": None,
            "delegated_amount_after": 0,
            "src_tail_hex": "021b000000",
            "dst_tail_hex": "021b000000",
            "mint_tail_hex":
                "01" + "1a002100" + "00" * 32 + "01"
                + "0a003400" + "00" * 32
                + struct.pack(
                    "<qhqh", 1000, 600, 1010, 750).hex(),
            "alt_mint_tail_hex":
                "01" + "0a003400" + "11" * 32
                + struct.pack(
                    "<qhqh", 1000, 500, 1000, 500).hex()
                + "1a002100" + "11" * 32 + "00",
            "setup": [{"step": step, "err": None}
                      for step in steps],
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "return_data_hex": (
                     ret.hex() if ret is not None
                     else None),
                 "return_match": True,
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "interest_match": True,
                 "clock_before_send": 0,
                 "wait_until": None,
                 "model": model}
                for (label, _ix, ok, _r, signers, model,
                     ret), kind, code in zip(
                    cases, kinds, codes, strict=True)]}

    def test_multisig_pausable_interest_gate(self):
        gate = test_validator \
            ._multisig_pausable_interest_leg_ok
        leg = self._multisig_pausable_interest_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "current_rate_after": 250}))
        self.assertFalse(gate(
            {**leg, "final_rate": 1000}))
        self.assertFalse(gate(
            {**leg, "paused_after": False}))
        self.assertFalse(gate(
            {**leg, "paused_decoded": 0}))
        self.assertFalse(gate(
            {**leg, "alt_paused_decoded": 1}))
        self.assertFalse(gate(
            {**leg, "alt_current_rate_decoded": 750}))
        self.assertFalse(gate(
            {**leg, "alt_supply_after": 7}))
        self.assertFalse(gate(
            {**leg, "supply_after": 1000008}))
        self.assertFalse(gate(
            {**leg, "spare_closed": False}))
        self.assertFalse(gate(
            {**leg, "holder_lamports_delta": 0}))
        self.assertFalse(gate(
            {**leg, "mint_paused_error_code": 31}))
        self.assertFalse(gate(
            {**leg, "mint_required_error_code": 67}))
        self.assertFalse(gate(
            {**leg, "already_in_use_error_code": 4}))
        self.assertFalse(gate(
            {**leg, "owner_mismatch_error_code": 6}))
        self.assertFalse(gate(
            {**leg, "no_authority_error_code": 15}))
        self.assertFalse(gate(
            {**leg,
             "authority_not_supported_error_code": 29}))
        self.assertFalse(gate(
            {**leg, "mint_len": 260}))
        self.assertFalse(gate(
            {**leg, "alt_mint_len": 258}))
        self.assertFalse(gate(
            {**leg, "account_len": 165}))
        self.assertFalse(gate(
            {**leg,
             "pre_update_average_rate_after_first_update":
             1000}))
        self.assertFalse(gate(
            {**leg, "pre_update_average_rate_after": 100}))
        self.assertFalse(gate(
            {**leg, "last_update_timestamp_after": 999}))
        self.assertFalse(gate(
            {**leg, "pause_authority_decoded": "new-key"}))
        self.assertFalse(gate(
            {**leg, "rate_authority_decoded": "new-key"}))
        self.assertFalse(gate(
            {**leg,
             "alt_pause_authority_decoded": "new-key"}))

    def test_multisig_pausable_interest_mutations(self):
        gate = test_validator \
            ._multisig_pausable_interest_leg_ok
        leg = self._multisig_pausable_interest_leg()
        # Re-initializing, a plain transfer, pausing,
        # resuming, or updating the rate below threshold
        # or by the wrong or former authority, movement
        # while paused or stranded, or an act after a
        # clear succeeding each fails.
        for index in (3, 4, 5, 7, 9, 11, 14, 15, 16,
                      17, 20, 24, 27, 32, 33, 37, 40,
                      43, 44, 47, 48, 49, 51, 52):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # A conversion, a threshold pause, rate update,
        # or resume, a transfer, approve, revoke,
        # freeze, thaw, or close while paused, a
        # rotation, or a clear failing each fails.
        for index in (0, 1, 2, 6, 12, 13, 18, 19, 25,
                      26, 28, 29, 30, 31, 34, 35, 36,
                      38, 39, 41, 42, 45, 46, 50, 53):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 67}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The precedence reading the other way -- the
        # plain form as paused (67) instead of
        # mint-required (31) or the checked form as
        # mint-required instead of paused, before,
        # during, or after the pause, a wrong rate
        # authority as paused, resuming after the clear
        # as NoAuthorityExists (29), updating after the
        # clear as AuthorityNotSupported (15) or
        # rotating back as NoAuthorityExists -- a
        # conversion answering past the accrued display,
        # an interest mismatch, or a refusal that moved
        # state each fail.
        for index, code in ((5, 67), (14, 31), (15, 67),
                            (24, 67), (43, 29), (47, 31),
                            (48, 67), (51, 15), (52, 29)):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "error_kind": "Custom",
                 "error_code": 67}
                if i == 20 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "312e30"}
                if i == 18 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "interest_match": False}
                if i == 25 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 14 else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_interest_transfer_fee_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "mint_key",
                 "new_key", "multisig", "mint", "alt_mint",
                 "src", "dst", "fee_dst")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles,
                                         start=241)}

    def _multisig_interest_transfer_fee_cases(self):
        addresses = \
            self._multisig_interest_transfer_fee_addresses()
        return test_validator \
            .multisig_interest_transfer_fee_cases(
                addresses, 7)

    def test_multisig_interest_transfer_fee_shapes(self):
        addresses = \
            self._multisig_interest_transfer_fee_addresses()
        cases = self._multisig_interest_transfer_fee_cases()
        self.assertEqual(len(cases), 54)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m, _e
                in cases), 27)
        # Every instruction targets Token-2022.
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        self.assertTrue(all(
            case[1][0] == token_2022 for case in cases))
        # Refusals leave the model untouched and answer
        # no return data.
        for case, prev in zip(cases[1:], cases,
                              strict=False):
            if not case[2]:
                self.assertEqual(case[5], prev[5])
                self.assertIsNone(case[6])
        # The rate moves 500 to 1000 at threshold with
        # fees withheld at 16 and to 250 by the rotated
        # authority at 34; the rate authority rotates at
        # 32 and clears at 42, the fee config rotates at
        # 35 and clears at 47, and the withdraw
        # authority rotates at 38 and clears at 50.
        self.assertEqual(
            [cases[i][5]["current_rate"]
             for i in (0, 16, 34, 53)],
            [500, 1000, 250, 250])
        self.assertEqual(
            [cases[i][5]["rate_stage"]
             for i in (0, 16, 34)],
            [0, 1, 2])
        self.assertEqual(
            [cases[i][5]["rate_authority"]
             for i in (31, 32, 41, 42)],
            ["multisig", "new_key", "new_key", None])
        self.assertEqual(
            [cases[i][5]["config_authority"]
             for i in (34, 35, 46, 47)],
            ["multisig", "new_key", "new_key", None])
        self.assertEqual(
            [cases[i][5]["withdraw_authority"]
             for i in (37, 38, 49, 50)],
            ["multisig", "new_key", "new_key", None])
        # The newer fee is stamped two epochs out at
        # each SetTransferFee, whoever holds the config
        # authority, and the older fee never moves.
        self.assertEqual(
            [cases[i][5]["newer"]
             for i in (0, 22, 37, 46, 53)],
            [(7, 4000, 250), (9, 9000, 500),
             (9, 7000, 400), (9, 6000, 300),
             (9, 6000, 300)])
        # Withheld fees: 2500 in the destination after
        # the first transfer, still 2500 after the round
        # trip (its 2438 sits in the source), 2750 after
        # the older-fee transfer, harvested to 5188 on
        # the mint at 25 and withdrawn at 31, then 251
        # withheld, withdrawn, withheld again after the
        # config clear, and harvested to strand on the
        # mint at 52.
        self.assertEqual(
            [cases[i][5]["dst_withheld"]
             for i in (7, 9, 24, 25, 39, 41, 49, 52)],
            [2500, 2500, 2750, 0, 251, 0, 251, 0])
        self.assertEqual(cases[9][5]["src_withheld"], 2438)
        self.assertEqual(
            [cases[i][5]["mint_withheld"]
             for i in (24, 25, 31, 52)],
            [0, 5188, 0, 251])
        # The round trip leaves the source short by
        # exactly the two withheld fees.
        self.assertEqual(
            1000000 - cases[9][5]["src_amount"], 4938)
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1000020)
        self.assertEqual(final["src_amount"], 965056)
        self.assertEqual(final["dst_amount"], 29261)
        self.assertEqual(final["fee_dst_amount"], 5452)
        self.assertEqual(
            final["supply"],
            final["src_amount"] + final["dst_amount"]
            + final["fee_dst_amount"]
            + final["mint_withheld"])
        # Re-initializing is [33, 0] plus the rate
        # authority and the i16 rate, and [26, 0] plus
        # both fee authority COptions, the basis points,
        # and the maximum fee, each on the mint alone.
        self.assertEqual(
            cases[3][1][2],
            bytes([33, 0]) + addresses["multisig"]
            + struct.pack("<h", 500))
        self.assertEqual(
            cases[3][1][1],
            [(addresses["mint"], False, True)])
        self.assertEqual(
            cases[4][1][2],
            bytes([26, 0]) + b"\x01"
            + addresses["multisig"] + b"\x01"
            + addresses["multisig"]
            + struct.pack("<HQ", 250, 4000))
        self.assertEqual(
            cases[4][1][1],
            [(addresses["mint"], False, True)])
        # The plain transfer carries no mint account;
        # the with-fee form names source, mint,
        # destination, and holder with the amount,
        # decimals, and stated fee -- the wrong 3000
        # refused at 6, the correct 2500 at 7, and the
        # round trip back at 9 stating 2438.
        self.assertEqual(
            cases[5][1][2],
            bytes([3]) + struct.pack("<Q", 111111))
        self.assertEqual(
            [account for account, _s, _w
             in cases[5][1][1]],
            [addresses["src"], addresses["dst"],
             addresses["holder"]])
        for index, amount, fee in (
                (6, 100000, 3000), (7, 100000, 2500),
                (23, 10000, 500), (24, 10000, 250),
                (39, 10003, 251), (49, 10003, 251)):
            self.assertEqual(
                cases[index][1][2],
                bytes([26, 1])
                + struct.pack("<Q", amount)
                + bytes([behavior.DECIMALS])
                + struct.pack("<Q", fee))
        self.assertEqual(
            [account for account, _s, _w
             in cases[9][1][1]],
            [addresses["dst"], addresses["mint"],
             addresses["src"], addresses["holder"]])
        self.assertEqual(
            cases[9][1][2],
            bytes([26, 1]) + struct.pack("<Q", 97500)
            + bytes([behavior.DECIMALS])
            + struct.pack("<Q", 2438))
        # Updating the rate is [33, 1] plus the i16 rate
        # on the mint writable, the rate authority, then
        # the members; the unsigned form lists the
        # multisig itself unsigned beside one member.
        self.assertEqual(
            cases[16][1][2],
            bytes([33, 1]) + struct.pack("<h", 1000))
        self.assertEqual(
            cases[16][1][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        self.assertEqual(
            cases[14][1][1],
            [(addresses["mint"], False, True),
             (addresses["multisig"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False)])
        # SetTransferFee is [26, 5] plus basis points
        # and maximum fee, harvesting is [26, 4] on the
        # mint then each source with no authority, and
        # withdrawing from the mint is [26, 2].
        self.assertEqual(
            cases[22][1][2],
            bytes([26, 5]) + struct.pack("<HQ", 500, 9000))
        self.assertEqual(cases[25][1][2], bytes([26, 4]))
        self.assertEqual(
            [account for account, _s, _w
             in cases[25][1][1]],
            [addresses["mint"], addresses["dst"],
             addresses["src"]])
        self.assertEqual(cases[31][1][2], bytes([26, 2]))
        self.assertEqual(
            cases[41][1][2], bytes([26, 3, 1]))
        # Rotating the rate, fee config, and withdraw
        # authorities is SetAuthority types 7, 4, and 5,
        # clearing each to none.
        self.assertEqual(
            cases[32][1][2][:3], bytes([6, 7, 1]))
        self.assertEqual(
            cases[35][1][2][:3], bytes([6, 4, 1]))
        self.assertEqual(
            cases[38][1][2][:3], bytes([6, 5, 1]))
        self.assertEqual(
            cases[42][1][2], bytes([6, 7, 0]))
        self.assertEqual(
            cases[47][1][2], bytes([6, 4, 0]))
        self.assertEqual(
            cases[50][1][2], bytes([6, 5, 0]))
        # Conversions answer "1" for the raw 1000000 at
        # every rate stage, the destination's raw
        # 97507 and the source's raw 995062 after the
        # round trip convert at the accrued display,
        # converting "1" back rounds to the full raw
        # amount, and the account size is the fee
        # tail's 178.
        for index in (0, 45):
            self.assertEqual(cases[index][6], b"1")
        self.assertEqual(cases[8][6], b"0.097507")
        self.assertEqual(cases[10][6], b"0.995062")
        for index in (1, 53):
            self.assertEqual(
                cases[index][6],
                struct.pack("<Q", 1000000))
        self.assertEqual(
            cases[2][6], struct.pack("<Q", 178))

    def test_multisig_interest_transfer_fee_layout(self):
        addresses = \
            self._multisig_interest_transfer_fee_addresses()
        cases = self._multisig_interest_transfer_fee_cases()
        pubkeys = {"multisig": addresses["multisig"],
                   "mint_key": addresses["mint_key"],
                   "new_key": addresses["new_key"]}
        initial_interest = {
            "initialization_timestamp": 1000,
            "pre_update_average_rate": 500,
            "last_update_timestamp": 1000,
            "current_rate": 500}
        final_interest = {
            "initialization_timestamp": 1000,
            "pre_update_average_rate": 600,
            "last_update_timestamp": 1010,
            "current_rate": 250}
        alt_model = {
            "supply": 0, "mint_withheld": 0,
            "newer": (7, 4000, 250),
            "rate_authority": "multisig",
            "config_authority": "multisig",
            "withdraw_authority": "multisig",
            "current_rate": 500, "rate_stage": 0}

        # Mint before the first case and final: 334
        # bytes, zero padding to the account-type byte
        # at 165, then the InterestBearingConfig TLV
        # (type 10, length 52) and the TransferFeeConfig
        # TLV (type 1, length 108) in initialization
        # order; the reverse-order mint carries the
        # same pair fee first at the same length.
        def mint_bytes(index, interest):
            return test_validator \
                .interest_transfer_fee_mint_bytes(
                    cases[index][5], pubkeys, interest, 7)

        for index, interest in ((0, initial_interest),
                                (53, final_interest)):
            data = mint_bytes(index, interest)
            self.assertEqual(len(data), 334)
            self.assertEqual(data[82:165], bytes(83))
            self.assertEqual(data[165], 1)
            self.assertEqual(
                data[166:170], struct.pack("<HH", 10, 52))
            self.assertEqual(
                data[222:226], struct.pack("<HH", 1, 108))
        self.assertEqual(
            mint_bytes(0, initial_interest)[170:202],
            addresses["multisig"])
        self.assertEqual(
            mint_bytes(53, final_interest)[170:202],
            bytes(32))
        self.assertEqual(
            mint_bytes(0, initial_interest)[202:222],
            struct.pack("<qhqh", 1000, 500, 1000, 500))
        self.assertEqual(
            mint_bytes(53, final_interest)[202:222],
            struct.pack("<qhqh", 1000, 600, 1010, 250))
        self.assertEqual(
            mint_bytes(0, initial_interest)[226:290],
            addresses["multisig"] * 2)
        self.assertEqual(
            mint_bytes(53, final_interest)[226:290],
            bytes(64))
        self.assertEqual(
            struct.unpack_from(
                "<Q", mint_bytes(53, final_interest),
                290)[0], 251)
        self.assertEqual(
            struct.unpack_from(
                "<QQH", mint_bytes(0, initial_interest),
                298), (7, 4000, 250))
        self.assertEqual(
            struct.unpack_from(
                "<QQH", mint_bytes(0, initial_interest),
                316), (7, 4000, 250))
        self.assertEqual(
            struct.unpack_from(
                "<QQH", mint_bytes(53, final_interest),
                316), (9, 6000, 300))
        alt_data = test_validator \
            .interest_transfer_fee_mint_bytes(
                alt_model, pubkeys, initial_interest, 7,
                reversed_order=True)
        self.assertEqual(len(alt_data), 334)
        self.assertEqual(
            alt_data[166:170], struct.pack("<HH", 1, 108))
        self.assertEqual(
            alt_data[278:282], struct.pack("<HH", 10, 52))
        self.assertEqual(
            test_validator
            .interest_transfer_fee_mint_decode(
                mint_bytes(0, initial_interest)),
            {"rate_authority": addresses["multisig"],
             "initialization_timestamp": 1000,
             "pre_update_average_rate": 500,
             "last_update_timestamp": 1000,
             "current_rate": 500,
             "config_authority": addresses["multisig"],
             "withdraw_authority": addresses["multisig"],
             "withheld": 0,
             "older": (7, 4000, 250),
             "newer": (7, 4000, 250)})
        self.assertEqual(
            test_validator
            .interest_transfer_fee_mint_decode(
                mint_bytes(53, final_interest)),
            {"rate_authority": None,
             "initialization_timestamp": 1000,
             "pre_update_average_rate": 600,
             "last_update_timestamp": 1010,
             "current_rate": 250,
             "config_authority": None,
             "withdraw_authority": None,
             "withheld": 251,
             "older": (7, 4000, 250),
             "newer": (9, 6000, 300)})
        self.assertEqual(
            test_validator
            .interest_transfer_fee_mint_decode(
                alt_data, reversed_order=True),
            {"rate_authority": addresses["multisig"],
             "initialization_timestamp": 1000,
             "pre_update_average_rate": 500,
             "last_update_timestamp": 1000,
             "current_rate": 500,
             "config_authority": addresses["multisig"],
             "withdraw_authority": addresses["multisig"],
             "withheld": 0,
             "older": (7, 4000, 250),
             "newer": (7, 4000, 250)})
        # The wrong order, a swapped TLV type, or a
        # truncated mint does not decode.
        self.assertIsNone(test_validator
                          .interest_transfer_fee_mint_decode(
                              alt_data))
        self.assertIsNone(test_validator
                          .interest_transfer_fee_mint_decode(
                              mint_bytes(0,
                                         initial_interest),
                              reversed_order=True))
        data = bytearray(mint_bytes(53, final_interest))
        data[166:168] = struct.pack("<H", 1)
        self.assertIsNone(test_validator
                          .interest_transfer_fee_mint_decode(
                              bytes(data)))
        self.assertIsNone(test_validator
                          .interest_transfer_fee_mint_decode(
                              mint_bytes(53,
                                         final_interest)
                              [:333]))
        decoded_before = behavior.decode_mint(
            mint_bytes(0, initial_interest))
        self.assertEqual(
            decoded_before["mint_authority"],
            chain.b58encode(addresses["mint_key"]))
        self.assertIsNone(decoded_before["freeze_authority"])
        decoded_final = behavior.decode_mint(
            mint_bytes(53, final_interest))
        self.assertEqual(decoded_final["supply"], 1000020)
        # Accounts are 178 bytes with the
        # TransferFeeAmount tail carrying the withheld
        # fee.
        account = test_validator.extension_account_bytes(
            addresses["mint"], addresses["holder"],
            29261, 251)
        self.assertEqual(len(account), 178)
        self.assertEqual(
            account[165:],
            bytes([2]) + struct.pack("<HH", 2, 8)
            + struct.pack("<Q", 251))
        decoded_account = behavior.decode_account(account)
        self.assertEqual(decoded_account["amount"], 29261)
        self.assertEqual(decoded_account["state"], 1)

    def _multisig_interest_transfer_fee_leg(self):
        cases = self._multisig_interest_transfer_fee_cases()
        missing = "MissingRequiredSignature"
        kinds = [None] * 54
        codes = [None] * 54
        for i in (11, 12, 13, 14, 17, 18, 19, 20,
                  26, 27, 28, 29):
            kinds[i] = missing
        for i, code in ((3, 6), (4, 6), (5, 31),
                        (6, 32), (15, 4), (21, 4),
                        (23, 32), (30, 4), (33, 4),
                        (36, 4), (40, 4), (43, 29),
                        (44, 15), (48, 29), (51, 29)):
            kinds[i] = "Custom"
            codes[i] = code
        members = ["member-a", "member-b", "member-c"]
        steps = ['create-multisig', 'create-mint',
                 'create-alt_mint', 'create-src',
                 'create-dst', 'create-fee_dst',
                 'initialize-multisig',
                 'initialize-interest-bearing',
                 'initialize-transfer-fee-config',
                 'initialize-mint',
                 'initialize-alt-transfer-fee-config',
                 'initialize-alt-interest-bearing',
                 'initialize-alt-mint', 'initialize-src',
                 'initialize-dst', 'initialize-fee-dst',
                 'mint-src-amount', 'mint-dst-amount',
                 'mint-fee-dst-amount']
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "alt_mint": "alt-mint",
            "src": "src", "dst": "dst",
            "fee_dst": "fee-dst",
            "mint_len": 334, "alt_mint_len": 334,
            "account_len": 178,
            "src_owner": "holder", "dst_owner": "holder",
            "fee_dst_owner": "holder",
            "holder_account": "holder",
            "mint_authority_account": "mint-key",
            "new_key_account": "new-key",
            "rate_authority_before": "multisig",
            "config_authority_before": "multisig",
            "withdraw_authority_before": "multisig",
            "rate_authority_after": None,
            "config_authority_after": None,
            "withdraw_authority_after": None,
            "rate_authority_decoded": None,
            "config_authority_decoded": None,
            "withdraw_authority_decoded": None,
            "alt_rate_authority_decoded": "multisig",
            "alt_config_authority_decoded": "multisig",
            "alt_withdraw_authority_decoded": "multisig",
            "alt_current_rate_decoded": 500,
            "alt_supply_after": 0,
            "initial_rate": 500,
            "updated_rate": 1000,
            "final_rate": 250,
            "current_rate_after": 250,
            "current_rate_decoded": 250,
            "initialization_timestamp": 1000,
            "last_update_timestamp_after_first_update":
                1005,
            "pre_update_average_rate_after_first_update":
                500,
            "last_update_timestamp_after": 1010,
            "pre_update_average_rate_after": 600,
            "clock_at_start": 990,
            "clock_at_end": 1020,
            "waits": [],
            "mint_required_error_code": 31,
            "fee_mismatch_error_code": 32,
            "already_in_use_error_code": 6,
            "owner_mismatch_error_code": 4,
            "no_authority_error_code": 29,
            "authority_not_supported_error_code": 15,
            "fee_basis_points": 250,
            "fee_maximum": 4000,
            "fee_epoch": 7,
            "epoch_after": 7,
            "new_fee_basis_points": 500,
            "new_fee_maximum": 9000,
            "rotated_fee_basis_points": 400,
            "rotated_fee_maximum": 7000,
            "cleared_fee_basis_points": 300,
            "cleared_fee_maximum": 6000,
            "new_fee_epoch": 9,
            "round_trip_loss": 4938,
            "supply_after": 1000020,
            "src_amount_after": 965056,
            "src_withheld_after": 0,
            "dst_amount_after": 29261,
            "dst_withheld_after": 0,
            "fee_dst_amount_after": 5452,
            "fee_dst_withheld_after": 0,
            "mint_withheld_after": 251,
            "mint_withheld_decoded": 251,
            "older_fee_decoded": [7, 4000, 250],
            "newer_fee_decoded": [9, 6000, 300],
            "src_tail_hex":
                "02020008000000000000000000",
            "dst_tail_hex":
                "02020008000000000000000000",
            "fee_dst_tail_hex":
                "02020008000000000000000000",
            "mint_tail_hex":
                "01" + "0a003400" + "00" * 32
                + struct.pack(
                    "<qhqh", 1000, 600, 1010, 250).hex()
                + "01006c00" + "00" * 64
                + struct.pack("<Q", 251).hex()
                + struct.pack(
                    "<QQH", 7, 4000, 250).hex()
                + struct.pack(
                    "<QQH", 9, 6000, 300).hex(),
            "alt_mint_tail_hex":
                "01" + "01006c00" + "11" * 64
                + struct.pack("<Q", 0).hex()
                + struct.pack(
                    "<QQH", 7, 4000, 250).hex() * 2
                + "0a003400" + "11" * 32
                + struct.pack(
                    "<qhqh", 1000, 500, 1000, 500).hex(),
            "setup": [{"step": step, "err": None}
                      for step in steps],
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "return_data_hex": (
                     ret.hex() if ret is not None
                     else None),
                 "return_match": True,
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "interest_match": True,
                 "clock_before_send": 0,
                 "wait_until": None,
                 "model": model}
                for (label, _ix, ok, _r, signers, model,
                     ret), kind, code in zip(
                    cases, kinds, codes, strict=True)]}

    def test_multisig_interest_transfer_fee_gate(self):
        gate = test_validator \
            ._multisig_interest_transfer_fee_leg_ok
        leg = self._multisig_interest_transfer_fee_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "current_rate_after": 1000}))
        self.assertFalse(gate(
            {**leg, "final_rate": 500}))
        self.assertFalse(gate(
            {**leg, "alt_current_rate_decoded": 250}))
        self.assertFalse(gate(
            {**leg, "alt_supply_after": 7}))
        self.assertFalse(gate(
            {**leg, "supply_after": 1000021}))
        self.assertFalse(gate(
            {**leg, "round_trip_loss": 2500}))
        self.assertFalse(gate(
            {**leg, "mint_withheld_after": 0}))
        self.assertFalse(gate(
            {**leg, "fee_dst_amount_after": 5201}))
        self.assertFalse(gate(
            {**leg, "mint_required_error_code": 32}))
        self.assertFalse(gate(
            {**leg, "fee_mismatch_error_code": 31}))
        self.assertFalse(gate(
            {**leg, "already_in_use_error_code": 4}))
        self.assertFalse(gate(
            {**leg, "owner_mismatch_error_code": 6}))
        self.assertFalse(gate(
            {**leg, "no_authority_error_code": 15}))
        self.assertFalse(gate(
            {**leg,
             "authority_not_supported_error_code": 29}))
        self.assertFalse(gate(
            {**leg, "mint_len": 335}))
        self.assertFalse(gate(
            {**leg, "alt_mint_len": 333}))
        self.assertFalse(gate(
            {**leg, "account_len": 165}))
        self.assertFalse(gate(
            {**leg, "epoch_after": 8}))
        self.assertFalse(gate(
            {**leg, "new_fee_epoch": 8}))
        self.assertFalse(gate(
            {**leg, "newer_fee_decoded": [9, 7000, 400]}))
        self.assertFalse(gate(
            {**leg,
             "pre_update_average_rate_after_first_update":
             1000}))
        self.assertFalse(gate(
            {**leg, "pre_update_average_rate_after": 100}))
        self.assertFalse(gate(
            {**leg, "last_update_timestamp_after": 999}))
        self.assertFalse(gate(
            {**leg, "rate_authority_decoded": "new-key"}))
        self.assertFalse(gate(
            {**leg, "config_authority_decoded": "new-key"}))
        self.assertFalse(gate(
            {**leg,
             "withdraw_authority_decoded": "new-key"}))
        self.assertFalse(gate(
            {**leg,
             "alt_rate_authority_decoded": "new-key"}))

    def test_multisig_interest_transfer_fee_mutations(self):
        gate = test_validator \
            ._multisig_interest_transfer_fee_leg_ok
        leg = self._multisig_interest_transfer_fee_leg()
        # Re-initializing, a plain or wrong-fee
        # transfer, updating the rate, setting the fee,
        # or withdrawing below threshold or by the wrong
        # or former authority, stating the newer fee, or
        # an act after a clear succeeding each fails.
        for index in (3, 4, 5, 6, 11, 13, 15, 17, 19,
                      21, 23, 26, 28, 30, 33, 36, 40,
                      43, 44, 48, 51):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # A conversion, a correct-fee transfer, the
        # round trip, a threshold rate update, fee set,
        # harvest, or withdraw, a rotation, a clear, or
        # the final harvest failing each fails.
        for index in (0, 1, 2, 7, 8, 9, 10, 16, 22, 24,
                      25, 31, 32, 34, 35, 37, 38, 39,
                      41, 42, 45, 46, 47, 49, 50, 52,
                      53):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 32}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The precedence reading the other way -- the
        # plain form as fee mismatch (32) instead of
        # mint-required (31), a wrong stated fee as
        # mint-required, the newer fee stated as
        # charging, a wrong rate authority as no
        # authority, updating after the clear as
        # AuthorityNotSupported (15) or rotating back
        # as NoAuthorityExists (29), setting or
        # withdrawing after a clear as
        # AuthorityNotSupported -- a conversion
        # answering past the accrued display, an
        # interest mismatch, or a refusal that moved
        # state each fail.
        for index, code in ((5, 32), (6, 31), (23, 31),
                            (15, 29), (43, 15), (44, 29),
                            (48, 15), (51, 15)):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "error_kind": "Custom",
                 "error_code": 4}
                if i == 11 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "312e30"}
                if i == 8 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "interest_match": False}
                if i == 16 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 6 else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_cpi_guard_scaled_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "delegate",
                 "mint_key", "new_key", "payer",
                 "multisig", "mint", "src", "dst",
                 "helper")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=215)}

    def _multisig_cpi_guard_scaled_cases(self):
        # The stub clock answers at the two schedule
        # points only, so the effective timestamps are
        # the stub values plus each schedule's delay:
        # 1020 and 2020.
        times = iter([1000, 2000])
        addresses = \
            self._multisig_cpi_guard_scaled_addresses()
        return list(test_validator
                    .multisig_cpi_guard_scaled_cases(
                        addresses,
                        lambda: next(times)))

    def test_multisig_cpi_guard_scaled_shapes(self):
        addresses = \
            self._multisig_cpi_guard_scaled_addresses()
        cases = self._multisig_cpi_guard_scaled_cases()
        self.assertEqual(len(cases), 54)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m, _e, _w
                in cases), 29)
        # Every instruction targets Token-2022 or the
        # CPI helper (the CPI rows, where the helper
        # forwards the transfer into Token-2022).
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        helper = addresses["helper"]
        self.assertTrue(all(
            case[1][0] in (token_2022, helper)
            for case in cases))
        self.assertEqual(
            [i for i, case in enumerate(cases)
             if case[1][0] == helper],
            [5, 12, 13, 14, 15, 19, 28, 31, 36, 41, 49])
        # Refusals leave the model untouched and answer
        # no return data.
        for case, prev in zip(cases[1:], cases,
                              strict=False):
            if not case[2]:
                self.assertEqual(case[5], prev[5])
                self.assertIsNone(case[6])
        # The destination guard enables by its holder
        # at 4; the source guard enables at 11,
        # disables at 35 after the multiplier rotation,
        # re-enables at 37, disables at 45 so the owner
        # can rotate at 46, and re-enables at 48 by the
        # new owner. The multiplier authority rotates
        # at 33 and clears at 39; the delegate approved
        # at 18 is partly consumed at 19 and cleared by
        # the owner rotation at 46.
        self.assertEqual(
            [cases[i][5]["guard_dst"]
             for i in (0, 3, 4, 53)],
            [None, None, True, True])
        self.assertEqual(
            [cases[i][5]["guard_src"]
             for i in (0, 10, 11, 34, 35, 37, 44, 45,
                       47, 48, 53)],
            [None, None, True, True, False, True, True,
             False, False, True, True])
        self.assertEqual(
            [cases[i][5]["src_owner"] for i in (45, 46, 53)],
            ["multisig", "new_key", "new_key"])
        self.assertEqual(
            [cases[i][5]["multiplier_authority"]
             for i in (32, 33, 38, 39)],
            ["multisig", "new_key", "new_key", None])
        self.assertEqual(
            [cases[i][5]["delegated_amount"]
             for i in (17, 18, 19, 45, 46)],
            [0, 50000, 38889, 38889, 0])
        # The scheduled 3.3 is pending at 26 with the
        # stored field still 2.5, the immediate update
        # at 32 folds to 4.0, and the schedule before
        # the clear at 38 leaves 6.25 pending.
        self.assertEqual(cases[26][5]["multiplier"], 2.5)
        self.assertEqual(cases[26][5]["new_multiplier"],
                         3.3)
        self.assertEqual(
            cases[26][5]
            ["new_multiplier_effective_timestamp"], 1020)
        self.assertEqual(cases[32][5]["multiplier"], 4.0)
        self.assertEqual(cases[32][5]["new_multiplier"],
                         4.0)
        self.assertEqual(
            cases[32][5]
            ["new_multiplier_effective_timestamp"], 0)
        self.assertEqual(cases[38][5]["new_multiplier"],
                         6.25)
        self.assertEqual(
            cases[38][5]
            ["new_multiplier_effective_timestamp"], 2020)
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1000500)
        self.assertEqual(final["src_amount"], 820268)
        self.assertEqual(final["dst_amount"], 180232)
        # Enabling is [34, 0] on the source writable,
        # the multisig owner unsigned, then the member
        # signer accounts; disabling is [34, 1], and
        # the unsigned form lists the multisig itself
        # unsigned beside one member.
        self.assertEqual(cases[11][1][2], bytes([34, 0]))
        self.assertEqual(
            cases[11][1][1],
            [(addresses["src"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        self.assertEqual(
            cases[9][1][1],
            [(addresses["src"], False, True),
             (addresses["multisig"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False)])
        self.assertEqual(cases[35][1][2], bytes([34, 1]))
        # The helper rows carry [tag, amount, decimals]
        # with tag 0 checked and 1 plain, accounts the
        # token program, source, mint, destination, and
        # authority, then the members; the delegate's
        # row at 19 lists the delegate signing. The
        # direct transfer at 16 is Token-2022's own
        # checked form stating the raw amount.
        self.assertEqual(
            cases[5][1][2],
            bytes([0]) + struct.pack("<Q", 10001)
            + bytes([behavior.DECIMALS]))
        self.assertEqual(
            cases[5][1][1],
            [(token_2022, False, False),
             (addresses["src"], False, True),
             (addresses["mint"], False, False),
             (addresses["dst"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        self.assertEqual(
            cases[13][1][2],
            bytes([1]) + struct.pack("<Q", 111111)
            + bytes([behavior.DECIMALS]))
        self.assertEqual(
            cases[19][1][1][4],
            (addresses["delegate"], True, False))
        self.assertEqual(
            cases[16][1][2],
            bytes([12]) + struct.pack("<Q", 30000)
            + bytes([behavior.DECIMALS]))
        # Scheduling is [43, 1] plus the multiplier
        # and timestamp, rotating the multiplier
        # authority and the source owner is SetAuthority
        # types 15 and 2, clearing each to none.
        self.assertEqual(
            cases[26][1][2],
            bytes([43, 1])
            + struct.pack("<dq", 3.3, 1020))
        self.assertEqual(cases[33][1][2][:3],
                         bytes([6, 15, 1]))
        self.assertEqual(cases[39][1][2],
                         bytes([6, 15, 0]))
        self.assertEqual(cases[46][1][2][:3],
                         bytes([6, 2, 1]))
        self.assertEqual(
            cases[46][1][1][0],
            (addresses["src"], False, True))
        self.assertEqual(cases[51][1][2],
                         bytes([6, 2, 0]))
        # Conversions answer at each multiplier stage,
        # the account size is the plain 165, and only
        # the after-effective conversions wait.
        self.assertEqual(cases[0][6], b"2.5")
        self.assertEqual(
            cases[1][6], struct.pack("<Q", 999999))
        self.assertEqual(
            cases[2][6], struct.pack("<Q", 165))
        self.assertEqual(cases[27][6], b"2.5")
        self.assertEqual(cases[30][6], b"3.3")
        self.assertEqual(cases[40][6], b"4")
        self.assertEqual(cases[43][6], b"6.25")
        self.assertEqual(
            [(i, case[7]) for i, case in enumerate(cases)
             if case[7] is not None],
            [(30, 1020), (43, 2020)])

    def test_multisig_cpi_guard_scaled_layout(self):
        addresses = \
            self._multisig_cpi_guard_scaled_addresses()
        cases = self._multisig_cpi_guard_scaled_cases()
        pubkeys = {"multisig": addresses["multisig"],
                   "mint_key": addresses["mint_key"],
                   "new_key": addresses["new_key"]}

        # Mint before the first case and final: 226
        # bytes, zero padding to the account-type byte
        # at 165, then the ScaledUiAmount TLV (type
        # 25, length 56) alone.
        def mint_bytes(index):
            return test_validator \
                .cpi_guard_scaled_mint_bytes(
                    cases[index][5], pubkeys)

        for index in (0, 53):
            data = mint_bytes(index)
            self.assertEqual(len(data), 226)
            self.assertEqual(data[82:165], bytes(83))
            self.assertEqual(data[165], 1)
            self.assertEqual(
                data[166:170], struct.pack("<HH", 25, 56))
        self.assertEqual(
            mint_bytes(0)[170:202], addresses["multisig"])
        self.assertEqual(mint_bytes(53)[170:202], bytes(32))
        self.assertEqual(
            mint_bytes(0)[202:226],
            struct.pack("<dqd", 2.5, 0, 2.5))
        self.assertEqual(
            mint_bytes(53)[202:226],
            struct.pack("<dqd", 4.0, 2020, 6.25))
        self.assertEqual(
            test_validator.cpi_guard_scaled_mint_decode(
                mint_bytes(0)),
            {"multiplier_authority":
                 addresses["multisig"],
             "multiplier": 2.5,
             "new_multiplier_effective_timestamp": 0,
             "new_multiplier": 2.5})
        self.assertEqual(
            test_validator.cpi_guard_scaled_mint_decode(
                mint_bytes(53)),
            {"multiplier_authority": None,
             "multiplier": 4.0,
             "new_multiplier_effective_timestamp": 2020,
             "new_multiplier": 6.25})
        # A swapped TLV type or a truncated mint does
        # not decode.
        data = bytearray(mint_bytes(53))
        data[166:168] = struct.pack("<H", 11)
        self.assertIsNone(test_validator
                          .cpi_guard_scaled_mint_decode(
                              bytes(data)))
        self.assertIsNone(test_validator
                          .cpi_guard_scaled_mint_decode(
                              mint_bytes(53)[:225]))
        decoded_before = behavior.decode_mint(mint_bytes(0))
        self.assertEqual(
            decoded_before["mint_authority"],
            chain.b58encode(addresses["mint_key"]))
        self.assertIsNone(decoded_before["freeze_authority"])
        decoded_final = behavior.decode_mint(mint_bytes(53))
        self.assertEqual(decoded_final["supply"], 1000500)
        # Accounts are 176 bytes: the base account,
        # account type 2, then zero padding before the
        # guard is first enabled and the CpiGuard TLV
        # (type 11, length 1) plus five zero bytes
        # after.
        def account_bytes(amount, guard, owner=None,
                          delegate=None, delegated=0):
            return test_validator \
                .cpi_guard_scaled_account_bytes(
                    addresses["mint"],
                    owner or addresses["multisig"],
                    amount, delegate, delegated, guard)

        unlocked = account_bytes(10001, None)
        self.assertEqual(len(unlocked), 176)
        self.assertEqual(unlocked[165], 2)
        self.assertEqual(unlocked[166:], bytes(10))
        self.assertEqual(
            test_validator
            .cpi_guard_scaled_account_decode(unlocked),
            {"guard": None})
        locked = account_bytes(
            820268, True, owner=addresses["new_key"])
        self.assertEqual(
            locked[166:],
            struct.pack("<HH", 11, 1) + b"\x01" + bytes(5))
        self.assertEqual(
            test_validator
            .cpi_guard_scaled_account_decode(locked),
            {"guard": True})
        disabled = account_bytes(180232, False)
        self.assertEqual(
            disabled[166:],
            struct.pack("<HH", 11, 1) + b"\x00" + bytes(5))
        self.assertEqual(
            test_validator
            .cpi_guard_scaled_account_decode(disabled),
            {"guard": False})
        # A memo TLV in the guard's place, or a
        # truncated account, does not decode.
        data = bytearray(locked)
        data[166:168] = struct.pack("<H", 8)
        self.assertIsNone(test_validator
                          .cpi_guard_scaled_account_decode(
                              bytes(data)))
        self.assertIsNone(test_validator
                          .cpi_guard_scaled_account_decode(
                              locked[:175]))
        decoded_account = behavior.decode_account(locked)
        self.assertEqual(decoded_account["amount"], 820268)
        self.assertEqual(
            decoded_account["owner"],
            chain.b58encode(addresses["new_key"]))
        # The delegate pubkey and allowance ride the
        # base account while an allowance stands.
        delegated = account_bytes(
            949388, True,
            delegate=addresses["delegate"],
            delegated=38889)
        decoded_delegated = behavior.decode_account(
            delegated)
        self.assertEqual(
            decoded_delegated["delegate"],
            chain.b58encode(addresses["delegate"]))
        self.assertEqual(
            decoded_delegated["delegated_amount"], 38889)

    def _multisig_cpi_guard_scaled_leg(self):
        cases = self._multisig_cpi_guard_scaled_cases()
        missing = "MissingRequiredSignature"
        kinds = [None] * 54
        codes = [None] * 54
        for i in (6, 7, 8, 9, 20, 21, 22, 24):
            kinds[i] = missing
        for i, code in ((10, 4), (12, 42), (13, 42),
                        (14, 42), (15, 42), (23, 4),
                        (25, 66), (28, 42), (31, 42),
                        (34, 4), (41, 42), (44, 47),
                        (47, 4), (49, 42), (51, 47),
                        (52, 29), (53, 15)):
            kinds[i] = "Custom"
            codes[i] = code
        pending = {
            "amount-to-ui-amount-pending-while-locked":
                1020,
            "cpi-transfer-from-locked-src-pending": 1020,
            "direct-transfer-from-locked-src-pending":
                1020,
            "clear-multiplier-authority-while-locked":
                2020,
            "amount-to-ui-amount-cleared-pending"
            "-while-locked": 2020,
            "cpi-transfer-from-locked-src"
            "-cleared-pending": 2020,
            "direct-transfer-from-locked-src"
            "-cleared-pending": 2020,
        }
        members = ["member-a", "member-b", "member-c"]
        via = [i in (5, 12, 13, 14, 15, 19, 28, 31,
                     36, 41, 49)
               for i in range(54)]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "helper_fixture":
                "proof/cpi-helper-program/deploy/"
                "meridian_cpi_helper.so",
            "helper_elf_bytes": 25576,
            "helper_elf_sha256":
                test_validator.CGH_HELPER_ELF_SHA256,
            "helper_pin_sha256":
                test_validator.CGH_HELPER_ELF_SHA256,
            "helper_fixture_matches_pin": True,
            "helper_sbpf_version": 3,
            "helper_program_id": "helper",
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "src": "src", "dst": "dst",
            "mint_len": 226, "account_len": 176,
            "src_owner_before": "multisig",
            "src_owner_after": "new-key",
            "dst_owner": "holder",
            "holder_account": "holder",
            "delegate_account": "delegate",
            "mint_authority_account": "mint-key",
            "new_key_account": "new-key",
            "multiplier_authority_before": "multisig",
            "multiplier_authority_after": None,
            "multiplier_authority_decoded": None,
            "guard_src_after": True,
            "guard_src_decoded": True,
            "guard_dst_after": True,
            "guard_dst_decoded": True,
            "delegated_amount_after": 0,
            "initial_multiplier": 2.5,
            "scheduled_multiplier": 3.3,
            "updated_multiplier": 4.0,
            "cleared_multiplier": 6.25,
            "first_delay_seconds": 20,
            "cleared_delay_seconds": 20,
            "first_effective_timestamp": 1020,
            "cleared_effective_timestamp": 2020,
            "clock_at_start": 1000,
            "clock_at_end": 2020,
            "waits": [
                {"label": label,
                 "target_timestamp": target,
                 "clock_before_wait": target - 1,
                 "clock_after_wait": target}
                for label, target in (
                    ("amount-to-ui-amount-after-effective"
                     "-while-locked", 1020),
                    ("amount-to-ui-amount-cleared"
                     "-after-effective-while-locked",
                     2020))],
            "multiplier_after": 4.0,
            "multiplier_decoded": 4.0,
            "new_multiplier_after": 6.25,
            "new_multiplier_decoded": 6.25,
            "effective_timestamp_after": 2020,
            "effective_timestamp_decoded": 2020,
            "cpi_guard_locked_error_code": 42,
            "set_owner_locked_error_code": 47,
            "clear_owner_while_locked_error_code": 47,
            "owner_mismatch_error_code": 4,
            "invalid_scale_error_code": 66,
            "no_authority_error_code": 29,
            "authority_not_supported_error_code": 15,
            "supply_after": 1000500,
            "src_amount_after": 820268,
            "dst_amount_after": 180232,
            "src_tail_hex": "020b000100010000000000",
            "dst_tail_hex": "020b000100010000000000",
            "mint_tail_hex":
                "01" + "19003800" + "00" * 32
                + struct.pack(
                    "<dqd", 4.0, 2020, 6.25).hex(),
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "via_cpi": via_cpi,
                 "cpi_max_depth": 2 if via_cpi else 1,
                 "cpi_inner_program_ids": (
                     [behavior.TOKEN_2022_PROGRAM_ID]
                     if via_cpi else []),
                 "return_data_hex": (
                     ret.hex() if ret is not None
                     else None),
                 "return_match": True,
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "clock_before_send": (
                     wait if wait is not None
                     else pending[label] - 1
                     if label in pending else 0),
                 "wait_until": wait,
                 "model": model}
                for (label, _ix, ok, _r, signers, model,
                     ret, wait), kind, code, via_cpi
                in zip(cases, kinds, codes, via,
                       strict=True)]}

    def test_multisig_cpi_guard_scaled_gate(self):
        gate = test_validator \
            ._multisig_cpi_guard_scaled_leg_ok
        leg = self._multisig_cpi_guard_scaled_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "multiplier_after": 6.25}))
        self.assertFalse(gate(
            {**leg, "new_multiplier_after": 4.0}))
        self.assertFalse(gate(
            {**leg, "guard_src_after": False}))
        self.assertFalse(gate(
            {**leg, "guard_dst_decoded": False}))
        self.assertFalse(gate(
            {**leg, "src_owner_after": "multisig"}))
        self.assertFalse(gate(
            {**leg, "delegated_amount_after": 38889}))
        self.assertFalse(gate(
            {**leg, "supply_after": 1000501}))
        self.assertFalse(gate(
            {**leg, "cpi_guard_locked_error_code": 36}))
        self.assertFalse(gate(
            {**leg, "set_owner_locked_error_code": 42}))
        self.assertFalse(gate(
            {**leg,
             "clear_owner_while_locked_error_code": 12}))
        self.assertFalse(gate(
            {**leg, "owner_mismatch_error_code": 47}))
        self.assertFalse(gate(
            {**leg, "invalid_scale_error_code": 65}))
        self.assertFalse(gate(
            {**leg, "no_authority_error_code": 15}))
        self.assertFalse(gate(
            {**leg,
             "authority_not_supported_error_code": 29}))
        self.assertFalse(gate(
            {**leg, "mint_len": 231}))
        self.assertFalse(gate(
            {**leg, "account_len": 171}))
        self.assertFalse(gate(
            {**leg, "helper_elf_bytes": 25575}))
        self.assertFalse(gate(
            {**leg,
             "cleared_effective_timestamp": 1020}))
        self.assertFalse(gate(
            {**leg, "waits": leg["waits"][:1]}))
        self.assertFalse(gate(
            {**leg,
             "multiplier_authority_decoded": "new-key"}))

    def test_multisig_cpi_guard_scaled_mutations(self):
        gate = test_validator \
            ._multisig_cpi_guard_scaled_leg_ok
        leg = self._multisig_cpi_guard_scaled_leg()
        # Enabling or scheduling below threshold or by
        # the wrong authority, the owner's CPI transfer
        # out while locked (either form, below
        # threshold, pending, after-effective,
        # cleared-pending, or by the new owner), an
        # invalid multiplier, a former-multisig act
        # after a rotation, rotating or clearing the
        # owner while locked, or an act after the
        # multiplier clear succeeding each fails.
        for index in (6, 7, 8, 9, 10, 12, 13, 14, 15,
                      20, 21, 22, 23, 24, 25, 28, 31,
                      34, 41, 44, 47, 49, 51, 52, 53):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # A conversion, the CPI transfer before the
        # lock, a threshold enable, disable, schedule,
        # update, or rotation, a direct transfer or
        # MintTo under the lock, the delegate's CPI
        # transfer, or a clear failing each fails.
        for index in (0, 1, 2, 3, 4, 5, 11, 16, 17,
                      18, 19, 26, 27, 29, 30, 32, 33,
                      35, 36, 37, 38, 39, 40, 42, 43,
                      45, 46, 48, 50):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 42}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        # The precedence reading the other way -- a
        # locked CPI transfer as the memo gate (Custom
        # 36), the below-threshold locked transfer as
        # the threshold refusal instead of the guard,
        # rotating or clearing the owner while locked
        # as the plain-pubkey clear refusal (Custom
        # 12) instead of the guard, the invalid
        # multiplier as the cleared authority (Custom
        # 29), the below-threshold invalid update as
        # the scale refusal (Custom 66) -- a pending
        # conversion answering at the scheduled
        # multiplier, an after-effective conversion
        # answering at the old one, a CPI row reading
        # as direct or at depth 1, a wait that starts
        # past its boundary, a pending transfer sent
        # at its boundary, or a refusal that moved
        # state each fail.
        for index, kind, code in (
                (12, "Custom", 36), (13, "Custom", 36),
                (14, "MissingRequiredSignature", None),
                (44, "Custom", 12), (51, "Custom", 12),
                (25, "Custom", 29),
                (24, "Custom", 66)):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_kind": kind,
                     "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "332e33"}
                if i == 27 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "return_data_hex": "322e35"}
                if i == 30 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "via_cpi": False}
                if i == 12 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "cpi_max_depth": 1}
                if i == 12 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "waits": [
                {**wait,
                 "clock_before_wait":
                     wait["target_timestamp"]}
                if i == 0 else wait
                for i, wait in enumerate(leg["waits"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "clock_before_send": 1020}
                if i == 28 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 12 else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_cpi_guard_helper_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "delegate",
                 "multisig", "mint", "src", "dst",
                 "plain", "helper")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=231)}

    def test_multisig_cpi_guard_helper_shapes(self):
        addresses = \
            self._multisig_cpi_guard_helper_addresses()
        cases = test_validator \
            .multisig_cpi_guard_helper_cases(addresses)
        self.assertEqual(len(cases), 34)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m in cases),
            18)
        # Helper cases target the helper program, the
        # rest Token-2022; the helper's first account
        # is the token program it must check.
        helper = addresses["helper"]
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        self.assertEqual(
            [ix[0] == helper
             for _l, ix, _ok, _r, _s, _m in cases],
            [True, True, True, False, False, False,
             False, False, True, True, True, True, True,
             False, False, True, False, False, True,
             False, False, False, False, False, True,
             False, True, True, True, False, False, True,
             False, True])
        self.assertTrue(all(
            ix[0] in (helper, token_2022)
            for _l, ix, _ok, _r, _s, _m in cases))
        # The wrong-token-program case names SPL Token
        # in the helper's token program slot; every
        # other helper case names Token-2022.
        self.assertEqual(
            cases[0][1][1][0][0],
            chain.b58decode(behavior.TOKEN_PROGRAM_ID))
        self.assertTrue(all(
            ix[1][0][0] == token_2022
            for _l, ix, _ok, _r, _s, _m in cases
            if ix[0] == helper and _l != cases[0][0]))
        # Helper data is [tag, amount u64, decimals]:
        # tag 0 checked, 1 plain, 9 the unknown-tag
        # refusal; the locked refusal amount is the
        # amount that lands after disabling.
        self.assertEqual(cases[1][1][2][0], 9)
        self.assertEqual(cases[2][1][2][0], 0)
        self.assertEqual(cases[9][1][2][0], 1)
        self.assertEqual(cases[27][1][2][0], 1)
        for index in (8, 26):
            self.assertEqual(
                struct.unpack_from(
                    "<Q", cases[index][1][2], 1)[0],
                test_validator.CGH_REFUSAL_AMOUNT)
            self.assertEqual(
                cases[index][1][2][9], behavior.DECIMALS)
        # Guard enable is [34, 0] and disable [34, 1]
        # on the source, account writable then the
        # multisig and member signer accounts; the
        # unsigned-multisig disable lists the multisig
        # itself unsigned beside one member.
        self.assertEqual(cases[6][1][2], bytes([34, 0]))
        self.assertEqual(cases[25][1][2], bytes([34, 1]))
        self.assertEqual(
            cases[6][1][1],
            [(addresses["src"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        self.assertEqual(
            cases[23][1][1],
            [(addresses["src"], False, True),
             (addresses["multisig"], False, False),
             (addresses["multisig"], False, False),
             (addresses["member_b"], True, False)])
        # The delegate CPI cases carry the delegate as
        # the signing authority with no signer
        # accounts; the CPI-in case carries the holder.
        for index in (15, 28):
            self.assertEqual(
                cases[index][1][1][4],
                (addresses["delegate"], True, False))
            self.assertEqual(len(cases[index][1][1]), 5)
        self.assertEqual(
            cases[18][1][1][1],
            (addresses["plain"], False, True))
        self.assertEqual(
            cases[18][1][1][4],
            (addresses["holder"], True, False))
        # Refusals leave the model untouched; the
        # source locks at case 6, unlocks at 25,
        # re-locks at 30, and ends unlocked with the
        # destination locked from case 17.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        self.assertEqual(
            [cases[i][5]["cpi_src"]
             for i in (0, 6, 24, 25, 30, 32, 33)],
            [None, True, True, False, True, False,
             False])
        self.assertEqual(
            [cases[i][5]["cpi_dst"] for i in (0, 17, 33)],
            [None, True, True])
        final = cases[-1][5]
        self.assertEqual(final["src_amount"], 793885)
        self.assertEqual(final["dst_amount"], 229122)
        self.assertEqual(final["plain_amount"], 477000)
        self.assertEqual(final["delegated_amount"], 12777)
        self.assertEqual(
            final["src_amount"] + final["dst_amount"]
            + final["plain_amount"], 1500007)

    def test_multisig_cpi_guard_helper_layout(self):
        addresses = \
            self._multisig_cpi_guard_helper_addresses()
        # The checked-in helper ELF is the pinned
        # bytes, sBPF v3, so the leg's deploy executes
        # exactly what the source describes.
        elf = test_validator.CGH_HELPER_FIXTURE \
            .read_bytes()
        self.assertEqual(len(elf), 25576)
        self.assertEqual(
            hashlib.sha256(elf).hexdigest(),
            test_validator.CGH_HELPER_ELF_SHA256)
        self.assertEqual(elf[0x30], 3)
        self.assertEqual(
            test_validator.fixture_pin_mismatches(), [])
        # Source and destination are 176 bytes: the
        # 165-byte base account, account type 2, then
        # the CpiGuard TLV (type 11, one bool byte)
        # once enabled, zero-padded; before the first
        # enable the tail is all zero.
        cases = test_validator \
            .multisig_cpi_guard_helper_cases(addresses)
        src_before = test_validator.memo_cpi_account_bytes(
            addresses["mint"], addresses["multisig"],
            cases[0][5]["src_amount"], None, 0, [])
        src_locked = test_validator.memo_cpi_account_bytes(
            addresses["mint"], addresses["multisig"],
            cases[8][5]["src_amount"], None, 0,
            [(11, True)])
        src_unlocked = test_validator \
            .memo_cpi_account_bytes(
                addresses["mint"], addresses["multisig"],
                cases[-1][5]["src_amount"],
                addresses["delegate"],
                cases[-1][5]["delegated_amount"],
                [(11, False)])
        for account_bytes in (src_before, src_locked,
                              src_unlocked):
            self.assertEqual(len(account_bytes), 176)
            self.assertEqual(account_bytes[165], 2)
        self.assertEqual(src_before[166:], bytes(10))
        self.assertEqual(
            src_locked[166:],
            struct.pack("<HH", 11, 1) + b"\x01"
            + bytes(5))
        self.assertEqual(
            src_unlocked[166:].hex(),
            "0b000100000000000000")
        decoded = test_validator.memo_cpi_decode(
            src_locked)
        self.assertEqual(decoded, {11: True})
        self.assertEqual(
            behavior.decode_account(src_unlocked)
            ["delegated_amount"], 12777)
        # The helper instruction builder forwards the
        # account order the program documents: token
        # program, source, mint, destination,
        # authority, then signer accounts.
        ix = test_validator.cpi_helper_transfer_instruction(
            addresses["helper"], addresses["src"],
            addresses["mint"], addresses["dst"],
            addresses["multisig"],
            [(addresses["member_a"], True)], 5)
        self.assertEqual(ix[0], addresses["helper"])
        self.assertEqual(
            [account for account, _s, _w in ix[1]],
            [chain.b58decode(
                behavior.TOKEN_2022_PROGRAM_ID),
             addresses["src"], addresses["mint"],
             addresses["dst"], addresses["multisig"],
             addresses["member_a"]])
        self.assertEqual(
            ix[2],
            bytes([0]) + struct.pack("<Q", 5)
            + bytes([behavior.DECIMALS]))

    def _multisig_cpi_guard_helper_leg(self):
        cases = test_validator \
            .multisig_cpi_guard_helper_cases(
                self._multisig_cpi_guard_helper_addresses())
        missing = "MissingRequiredSignature"
        kinds = (
            ["IncorrectProgramId", "InvalidInstructionData",
             None] + [missing] * 3 + [None, None]
            + ["Custom"] * 5 + [None] * 7
            + [missing] * 4 + ["Custom"]
            + [None] * 6 + ["Custom", None, None])
        codes = (
            [None] * 8 + [42] * 5 + [None] * 11
            + [42] + [None] * 6 + [42, None, None])
        via_cpi = (
            [True, True, True] + [False] * 5
            + [True] * 5 + [False, False, True, False,
                            False, True, False]
            + [False] * 4 + [True, False]
            + [True, True, True, False, False, True,
               False, True])
        depths = (
            [1, 1, 2] + [1] * 5 + [2] * 5
            + [1, 1, 2, 1, 1, 2, 1] + [1] * 4
            + [2, 1, 2, 2, 2, 1, 1, 2, 1, 2])
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "helper_fixture":
                "proof/cpi-helper-program/deploy/"
                "meridian_cpi_helper.so",
            "helper_program_id": "helper-program",
            "helper_elf_bytes": 25576,
            "helper_elf_sha256":
                test_validator.CGH_HELPER_ELF_SHA256,
            "helper_pin_sha256":
                test_validator.CGH_HELPER_ELF_SHA256,
            "helper_fixture_matches_pin": True,
            "helper_sbpf_version": 3,
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": 2, "multisig_n": 3,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint", "mint_len": 82,
            "account_len": 176, "plain_len": 165,
            "src": "src", "dst": "dst", "plain": "plain",
            "src_owner": "multisig",
            "dst_owner": "multisig",
            "plain_owner": "holder",
            "holder_account": "holder",
            "delegate_account": "delegate",
            "cpi_src_after": False, "cpi_dst_after": True,
            "cpi_guard_locked_error_code": 42,
            "refusal_amount": 111111,
            "before_lock_amount": 10001,
            "direct_amount": 30000,
            "approved_amount": 50000,
            "delegate_refusal_amount": 11111,
            "delegate_direct_amount": 15001,
            "into_guard_amount": 20000,
            "direct_into_guard_amount": 3000,
            "plain_after_disable_amount": 10003,
            "final_amount": 7777,
            "src_amount_before": 1000000,
            "dst_amount_before": 7,
            "plain_amount_before": 500000,
            "supply_after": 1500007,
            "src_amount_after": 793885,
            "dst_amount_after": 229122,
            "plain_amount_after": 477000,
            "delegated_amount_after": 12777,
            "src_tail_hex": "020b000100000000000000",
            "dst_tail_hex": "020b000100010000000000",
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "via_cpi": via, "cpi_max_depth": depth,
                 "cpi_inner_program_ids":
                     [behavior.TOKEN_2022_PROGRAM_ID]
                     if depth == 2 else [],
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True,
                 "model": model}
                for (label, _ix, ok, _r, signers, model),
                kind, code, via, depth in zip(
                    cases, kinds, codes, via_cpi, depths,
                    strict=True)]}

    def test_multisig_cpi_guard_helper_gate(self):
        gate = test_validator \
            ._multisig_cpi_guard_helper_leg_ok
        leg = self._multisig_cpi_guard_helper_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "cpi_src_after": True}))
        self.assertFalse(gate(
            {**leg, "cpi_dst_after": False}))
        self.assertFalse(gate(
            {**leg, "src_amount_after": 793886}))
        self.assertFalse(gate(
            {**leg, "cpi_guard_locked_error_code": 36}))
        self.assertFalse(gate(
            {**leg, "helper_fixture_matches_pin": False}))
        self.assertFalse(gate(
            {**leg, "helper_elf_sha256": "0" * 64}))
        self.assertFalse(gate(
            {**leg, "account_len": 170}))

    def test_multisig_cpi_guard_helper_mutations(self):
        gate = test_validator \
            ._multisig_cpi_guard_helper_leg_ok
        leg = self._multisig_cpi_guard_helper_leg()
        # A helper shape refusal, a below-threshold
        # enable or disable, the owner's CPI transfer
        # out succeeding while locked or re-locked, or
        # the delegate's CPI transfer out refusing
        # while locked each fail.
        for index in (0, 1, 3, 8, 9, 10, 20, 24, 31):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "actual_ok": False,
                 "error_kind": "Custom", "error_code": 42}
                if i == 15 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        # The locked refusal reading as the threshold
        # refusal or with the memo code, a refusal
        # that moved state, a CPI case logging no CPI
        # depth, or the source tail still locked each
        # fail.
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case,
                 "error_kind":
                     "MissingRequiredSignature",
                 "error_code": None}
                if i == 10 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "error_code": 36}
                if i == 8 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 8 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "cpi_max_depth": 1}
                if i == 8 else case
                for i, case in enumerate(leg["cases"])]}
        ))
        self.assertFalse(gate(
            {**leg, "src_tail_hex":
                "020b000100010000000000"}))

    def _multisig_cpi_guard_ops_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "delegate",
                 "new_owner", "multisig", "multisig2",
                 "mint", "wallet", "helper",
                 *test_validator.CGO_SOURCES)
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=201)}

    def test_multisig_cpi_guard_ops_shapes(self):
        addresses = self._multisig_cpi_guard_ops_addresses()
        cases = test_validator \
            .multisig_cpi_guard_ops_cases(addresses)
        self.assertEqual(len(cases), 79)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m in cases),
            37)
        helper = addresses["helper"]
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        # Every instruction targets the helper or
        # Token-2022; helper cases name Token-2022 in
        # the token program slot the helper checks.
        self.assertTrue(all(
            ix[0] in (helper, token_2022)
            for _l, ix, _ok, _r, _s, _m in cases))
        self.assertTrue(all(
            ix[1][0][0] == token_2022
            for _l, ix, _ok, _r, _s, _m in cases
            if ix[0] == helper))
        # Helper tags per operation: approve 2,
        # approve-checked 3, burn 4, burn-checked 5,
        # close 6, set-authority 7.
        by_label = {label: ix
                    for label, ix, _ok, _r, _s, _m
                    in cases}
        for label, tag in (
                ("cpi-approve-from-locked-source", 2),
                ("cpi-approve-checked-from-locked-source", 3),
                ("cpi-burn-by-owner-from-locked-source", 4),
                ("cpi-burn-checked-by-owner-from-locked-"
                 "source", 5),
                ("cpi-close-to-wallet-from-locked-source", 6),
                ("cpi-set-close-authority-from-locked-"
                 "source", 7),
                ("cpi-set-owner-from-unlocked-source", 7)):
            self.assertEqual(by_label[label][2][0], tag,
                             label)
        # Close carries the tag alone; set-authority
        # carries [tag, type, COption]; amount forms
        # carry [tag, amount u64, decimals], and the
        # locked refusal amount is the amount that
        # lands after disabling.
        self.assertEqual(
            by_label["cpi-close-to-wallet-from-locked-"
                     "source"][2], bytes([6]))
        self.assertEqual(
            by_label["cpi-set-owner-from-unlocked-source"]
            [2],
            bytes([7, 2, 1]) + addresses["new_owner"])
        self.assertEqual(
            by_label["cpi-clear-close-authority-by-close-"
                     "authority-from-locked-source"][2],
            bytes([7, 3, 0]))
        for label in ("cpi-approve-from-locked-source",
                      "cpi-approve-from-unlocked-source",
                      "cpi-burn-by-owner-from-locked-source",
                      "cpi-burn-by-owner-from-unlocked-"
                      "source"):
            data = by_label[label][2]
            self.assertEqual(
                struct.unpack_from("<Q", data, 1)[0],
                test_validator.CGO_REFUSAL_AMOUNT, label)
            self.assertEqual(data[9], behavior.DECIMALS,
                             label)
        # Refusals leave the model untouched; every
        # source locks before its operation phase; the
        # five close sources end closed, rent counts
        # three to the wallet and two to the owner
        # multisig, and supply falls only on burns.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        locked_at = cases[11][5]
        self.assertTrue(all(
            locked_at[role]["guard"] is True
            for role in test_validator.CGO_SOURCES))
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1854317)
        self.assertEqual(final["wallet_rent_closes"], 3)
        self.assertEqual(final["multisig_rent_closes"], 2)
        for role in ("close_src", "close_owner_src",
                     "close_direct_src", "close_auth_src",
                     "close_auth_direct_src"):
            self.assertTrue(final[role]["closed"], role)
        self.assertEqual(final["approve_src"]["guard"],
                         True)
        self.assertEqual(final["approve_src"]["delegated"],
                         test_validator.CGO_REFUSAL_AMOUNT)
        self.assertEqual(final["burn_src"]["amount"],
                         354317)
        self.assertEqual(final["burn_src"]["delegated"],
                         165432)
        self.assertEqual(final["setauth_src"]["owner"],
                         "new_owner")
        self.assertEqual(
            final["setauth_src"]["close_authority"],
            "holder")
        self.assertEqual(
            sum(final[role]["amount"]
                for role in test_validator.CGO_SOURCES
                if not final[role]["closed"]),
            final["supply"])

    def test_multisig_cpi_guard_ops_layout(self):
        addresses = self._multisig_cpi_guard_ops_addresses()
        # The modeled source bytes: 165-byte base, type
        # 2, CpiGuard TLV once enabled, zero padding;
        # owner, delegate, and close authority by role.
        cases = test_validator \
            .multisig_cpi_guard_ops_cases(addresses)
        pubkeys = {role: addresses[role] for role in
                   ("multisig", "multisig2", "holder",
                    "delegate", "new_owner", "mallory")}
        final = cases[-1][5]["setauth_src"]
        data = test_validator.cpi_guard_ops_account_bytes(
            final, pubkeys, addresses["mint"])
        self.assertEqual(len(data), 176)
        self.assertEqual(data[165], 2)
        self.assertEqual(
            data[166:],
            struct.pack("<HH", 11, 1) + b"\x00" + bytes(5))
        decoded = behavior.decode_account(data)
        self.assertEqual(
            decoded["owner"],
            chain.b58encode(addresses["new_owner"]))
        self.assertEqual(
            decoded["close_authority"],
            chain.b58encode(addresses["holder"]))
        self.assertEqual(decoded["delegated_amount"],
                         test_validator.CGO_REFUSAL_AMOUNT)
        # The op builder forwards each operation's own
        # account order after the token program slot.
        helper = addresses["helper"]
        src = addresses["approve_src"]
        mint = addresses["mint"]
        delegate = addresses["delegate"]
        multisig = addresses["multisig"]
        member = [(addresses["member_a"], True)]
        token = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        shapes = {
            "approve": [token, src, delegate, multisig,
                        addresses["member_a"]],
            "approve_checked": [token, src, mint, delegate,
                                multisig,
                                addresses["member_a"]],
            "burn": [token, src, mint, multisig,
                     addresses["member_a"]],
            "close": [token, src, addresses["wallet"],
                      multisig, addresses["member_a"]],
            "set_authority": [token, src, multisig,
                              addresses["member_a"]],
        }
        for op, accounts in shapes.items():
            ix = test_validator.cpi_helper_op_instruction(
                helper, op, src, mint,
                delegate if "approve" in op
                else addresses["wallet"],
                multisig, member, amount=5,
                authority_type=3,
                new_authority=addresses["multisig2"])
            self.assertEqual(
                [account for account, _s, _w in ix[1]],
                accounts, op)
        # Burn lists the mint writable (supply falls);
        # approve lists the delegate readonly.
        burn = test_validator.cpi_helper_op_instruction(
            helper, "burn", src, mint, None, multisig,
            member, amount=5)
        self.assertEqual(burn[1][2], (mint, False, True))
        approve = test_validator.cpi_helper_op_instruction(
            helper, "approve", src, mint, delegate,
            multisig, member, amount=5)
        self.assertEqual(approve[1][2],
                         (delegate, False, False))

    def _multisig_cpi_guard_ops_leg(self):
        cases = test_validator \
            .multisig_cpi_guard_ops_cases(
                self._multisig_cpi_guard_ops_addresses())
        missing = "MissingRequiredSignature"
        kinds = (
            [missing] * 4 + [None] * 8
            + ["Custom", "Custom"] + [missing] * 4
            + ["Custom", None, None, missing, None, None,
               None, "Custom"]
            + ["Custom"] * 7
            + [None, None, None, None, None,
               missing, None, None, None, "Custom"]
            + ["Custom", "Custom", "Custom", None, None,
               missing, None, None, "Custom", "Custom",
               None, None]
            + ["Custom", missing, missing, missing,
               missing, "Custom", None, "Custom", None,
               None, "Custom", "Custom", missing, None,
               None, "Custom", None, "Custom", "Custom",
               None, None, "Custom", None, None])
        codes = (
            [None] * 12 + [45, 45] + [None] * 4
            + [4, None, None, None, None, None, None, 45]
            + [43] * 6
            + [4, None, None, None, None, None, None,
               None, None, None, 43]
            + [44, 44, 44, None, None, None, None, None,
               44, 44, None, None]
            + [46, None, None, None, None, 4, None, 4,
               None, None, 46, 47, None, None, None, 4,
               None, 4, 4, None, None, 45, None, None])
        assert len(kinds) == len(cases), len(kinds)
        assert len(codes) == len(cases), len(codes)
        rows = []
        for (label, instruction, ok, _reason, signers,
             model), kind, code in zip(cases, kinds, codes, strict=True):
            via = instruction[0] == \
                self._multisig_cpi_guard_ops_addresses()[
                    "helper"]
            rows.append({
                "label": label, "actual_ok": ok,
                "error_kind": kind, "error_code": code,
                "via_cpi": via,
                "cpi_max_depth": 2 if via else 1,
                "cpi_inner_program_ids":
                    [behavior.TOKEN_2022_PROGRAM_ID]
                    if via else [],
                "signers": list(signers),
                "unchanged": not ok,
                "state_match": True,
                "lamports_match": True,
                "model": model})
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "helper_fixture":
                "proof/cpi-helper-program/deploy/"
                "meridian_cpi_helper.so",
            "helper_elf_bytes": 25576,
            "helper_elf_sha256":
                test_validator.CGH_HELPER_ELF_SHA256,
            "helper_pin_sha256":
                test_validator.CGH_HELPER_ELF_SHA256,
            "helper_fixture_matches_pin": True,
            "helper_sbpf_version": 3,
            "helper_program_id": "helper-id",
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": test_validator.MULTISIG_M,
            "multisig_n": 3,
            "members": ["m1", "m2", "m3"],
            "multisig_account": "multisig-id",
            "close_authority_multisig_account":
                "multisig2-id",
            "mint_len": behavior.MINT_LEN,
            "account_len": test_validator.CGO_ACCOUNT_LEN,
            "account_rent": 782800,
            "wallet_lamports_before": 1000000,
            "wallet_lamports_after": 1000000 + 3 * 782800,
            "wallet_rent_closes": 3,
            "multisig_rent_closes": 2,
            "cpi_guard_locked_error_codes": {
                "burn": 43, "close": 44, "approve": 45,
                "set_authority": 46,
                "set_owner_direct": 47},
            "owner_mismatch_error_code": 4,
            "refusal_amount":
                test_validator.CGO_REFUSAL_AMOUNT,
            "supply_before": 2500000,
            "supply_after": 1854317,
            "cases": rows}

    def test_multisig_cpi_guard_ops_gate(self):
        gate = test_validator \
            ._multisig_cpi_guard_ops_leg_ok
        leg = self._multisig_cpi_guard_ops_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate({**leg, "all_agree": False}))
        self.assertFalse(gate(
            {**leg, "supply_after": 1854318}))
        self.assertFalse(gate(
            {**leg, "wallet_lamports_after":
             leg["wallet_lamports_after"] - 1}))
        self.assertFalse(gate(
            {**leg, "cpi_guard_locked_error_codes": {
                **leg["cpi_guard_locked_error_codes"],
                "approve": 42}}))

    def test_multisig_cpi_guard_ops_mutations(self):
        gate = test_validator \
            ._multisig_cpi_guard_ops_leg_ok
        leg = self._multisig_cpi_guard_ops_leg()
        labels = [c["label"] for c in leg["cases"]]
        # A locked CPI approve, burn, close, or
        # set-authority succeeding, a carve-out
        # refusing, or the former authorities landing
        # each fail.
        for label in (
                "cpi-approve-from-locked-source",
                "cpi-burn-by-owner-from-locked-source",
                "cpi-close-to-wallet-from-locked-source",
                "cpi-set-close-authority-from-locked-"
                "source",
                "cpi-set-owner-from-locked-source",
                "direct-set-owner-while-locked",
                "cpi-clear-close-authority-by-owner-from-"
                "locked-source",
                "cpi-set-close-authority-by-former-close-"
                "authority",
                "direct-approve-by-former-owner"):
            index = labels.index(label)
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ), label)
        for label in (
                "cpi-burn-by-delegate-from-locked-source",
                "cpi-close-to-owner-from-locked-source",
                "cpi-clear-close-authority-by-close-"
                "authority-from-locked-source",
                "cpi-approve-from-unlocked-source",
                "cpi-set-owner-from-unlocked-source"):
            index = labels.index(label)
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 45}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ), label)
        # The order pins: approve below threshold
        # reading as the guard refusal, burn below
        # threshold reading as the threshold refusal,
        # close under a wrong authority reading as the
        # authority refusal, and a refusal that moved
        # state each fail.
        swaps = (
            ("cpi-approve-from-locked-source-one-member",
             "Custom", 45),
            ("cpi-burn-by-owner-from-locked-source-one-"
             "member", "MissingRequiredSignature", None),
            ("cpi-close-from-locked-source-wrong-"
             "authority", "Custom", 4),
            ("cpi-set-close-authority-from-locked-source-"
             "one-member", "Custom", 46))
        for label, kind, code in swaps:
            index = labels.index(label)
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_kind": kind,
                     "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ), label)
        index = labels.index(
            "cpi-approve-from-locked-source")
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == index else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_cpi_guard_revoke_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "delegate", "multisig",
                 "mint", "src", "helper")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=231)}

    def test_multisig_cpi_guard_revoke_shapes(self):
        addresses = self._multisig_cpi_guard_revoke_addresses()
        cases = test_validator \
            .multisig_cpi_guard_revoke_cases(addresses)
        self.assertEqual(len(cases), 32)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m in cases),
            14)
        helper = addresses["helper"]
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        # Every instruction targets the helper or
        # Token-2022; helper cases name a token program
        # in the slot the helper checks, Token-2022
        # except the wrong-program refusal.
        self.assertTrue(all(
            ix[0] in (helper, token_2022)
            for _l, ix, _ok, _r, _s, _m in cases))
        self.assertTrue(all(
            ix[1][0][0] == token_2022
            for label, ix, _ok, _r, _s, _m in cases
            if ix[0] == helper
            and label != "cpi-helper-revoke-wrong-"
                         "token-program"))
        by_label = {label: ix
                    for label, ix, _ok, _r, _s, _m
                    in cases}
        # Revoke carries the helper tag alone; the
        # trailing-byte refusal carries one byte more;
        # direct revoke carries Token-2022 discriminant
        # 5 alone; the approve contrast carries tag 2
        # and the refusal amount.
        self.assertEqual(
            by_label["cpi-revoke-from-locked-source-"
                     "two-members"][2], bytes([8]))
        self.assertEqual(
            by_label["cpi-helper-revoke-trailing-byte"][2],
            bytes([8, 0]))
        self.assertEqual(
            by_label["direct-revoke-while-locked"][2],
            bytes([5]))
        approve = by_label["cpi-approve-from-locked-source"]
        self.assertEqual(approve[2][0], 2)
        self.assertEqual(
            struct.unpack_from("<Q", approve[2], 1)[0],
            test_validator.CGR_REFUSAL_AMOUNT)
        # Refusals leave the model untouched; the
        # delegated amount is cleared exactly when a
        # revoke lands and restored only by the direct
        # approves; the leg ends locked, no delegate.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        delegated = [model["delegated"]
                     for _l, _ix, _ok, _r, _s, model
                     in cases]
        self.assertEqual(max(delegated),
                         test_validator.CGR_APPROVED_AMOUNT)
        final = cases[-1][5]
        self.assertEqual(final["guard"], True)
        self.assertEqual(final["delegate"], None)
        self.assertEqual(final["delegated"], 0)
        self.assertEqual(final["amount"],
                         test_validator.CGR_SRC_AMOUNT)
        self.assertEqual(final["supply"], final["amount"])

    def test_multisig_cpi_guard_revoke_layout(self):
        addresses = self._multisig_cpi_guard_revoke_addresses()
        # The modeled source bytes at the end: 165-byte
        # base with the delegate slot zeroed, type 2,
        # CpiGuard TLV locked, zero padding.
        cases = test_validator \
            .multisig_cpi_guard_revoke_cases(addresses)
        final = cases[-1][5]
        data = test_validator.memo_cpi_account_bytes(
            addresses["mint"], addresses["multisig"],
            final["amount"], None, final["delegated"],
            [(11, final["guard"])])
        self.assertEqual(len(data), 176)
        self.assertEqual(data[165], 2)
        self.assertEqual(
            data[166:],
            struct.pack("<HH", 11, 1) + b"\x01" + bytes(5))
        self.assertEqual(data[72:108], bytes(36))
        decoded = behavior.decode_account(data)
        self.assertEqual(decoded["delegate"], None)
        self.assertEqual(decoded["delegated_amount"], 0)
        # The revoke builder forwards token program,
        # source writable, authority, then the signer
        # accounts, flags exactly as listed.
        helper = addresses["helper"]
        src = addresses["src"]
        multisig = addresses["multisig"]
        member = [(addresses["member_a"], True)]
        ix = test_validator.cpi_helper_op_instruction(
            helper, "revoke", src, addresses["mint"],
            None, multisig, member)
        token = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        self.assertEqual(
            ix[1],
            [(token, False, False), (src, False, True),
             (multisig, False, False),
             (addresses["member_a"], True, False)])
        self.assertEqual(ix[2], bytes([8]))

    def _multisig_cpi_guard_revoke_leg(self):
        addresses = self._multisig_cpi_guard_revoke_addresses()
        cases = test_validator \
            .multisig_cpi_guard_revoke_cases(addresses)
        missing = "MissingRequiredSignature"
        kinds = {
            "cpi-helper-revoke-wrong-token-program":
                "IncorrectProgramId",
            "cpi-helper-revoke-trailing-byte":
                "InvalidInstructionData",
            "cpi-approve-from-locked-source": "Custom",
            "cpi-revoke-from-locked-source-wrong-"
            "authority": "Custom",
            "cpi-approve-from-relocked-source": "Custom",
        }
        codes = {
            "cpi-approve-from-locked-source": 45,
            "cpi-revoke-from-locked-source-wrong-"
            "authority": 4,
            "cpi-approve-from-relocked-source": 45,
        }
        rows = []
        for label, instruction, ok, _reason, signers, \
                model in cases:
            via = instruction[0] == addresses["helper"]
            shape = label.startswith("cpi-helper-revoke-")
            rows.append({
                "label": label, "actual_ok": ok,
                "error_kind": None if ok else kinds.get(
                    label, missing),
                "error_code": codes.get(label),
                "via_cpi": via,
                "cpi_max_depth":
                    2 if via and not shape else 1,
                "cpi_inner_program_ids":
                    [behavior.TOKEN_2022_PROGRAM_ID]
                    if via and not shape else [],
                "signers": list(signers),
                "unchanged": not ok,
                "state_match": True,
                "lamports_match": True,
                "model": model})
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "helper_fixture":
                "proof/cpi-helper-program/deploy/"
                "meridian_cpi_helper.so",
            "helper_elf_bytes": 25576,
            "helper_elf_sha256":
                test_validator.CGH_HELPER_ELF_SHA256,
            "helper_pin_sha256":
                test_validator.CGH_HELPER_ELF_SHA256,
            "helper_fixture_matches_pin": True,
            "helper_sbpf_version": 3,
            "helper_program_id": "helper-id",
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": test_validator.MULTISIG_M,
            "multisig_n": 3,
            "members": ["m1", "m2", "m3"],
            "multisig_account": "multisig-id",
            "mint_len": behavior.MINT_LEN,
            "account_len": test_validator.CGR_ACCOUNT_LEN,
            "src_owner": "multisig-id",
            "delegate_account": "delegate-id",
            "cpi_guard_after": True,
            "revoke_cpi_guard_blocked": False,
            "cpi_guard_locked_error_codes": {"approve": 45},
            "owner_mismatch_error_code": 4,
            "refusal_amount":
                test_validator.CGR_REFUSAL_AMOUNT,
            "approved_amount":
                test_validator.CGR_APPROVED_AMOUNT,
            "second_approved_amount":
                test_validator.CGR_SECOND_APPROVED_AMOUNT,
            "third_approved_amount":
                test_validator.CGR_THIRD_APPROVED_AMOUNT,
            "fourth_approved_amount":
                test_validator.CGR_FOURTH_APPROVED_AMOUNT,
            "fifth_approved_amount":
                test_validator.CGR_FIFTH_APPROVED_AMOUNT,
            "src_amount_before":
                test_validator.CGR_SRC_AMOUNT,
            "src_amount_after": 1000000,
            "supply_after": 1000000,
            "delegated_amount_after": 0,
            "src_tail_hex": "020b000100010000000000",
            "cases": rows}

    def test_multisig_cpi_guard_revoke_gate(self):
        gate = test_validator \
            ._multisig_cpi_guard_revoke_leg_ok
        leg = self._multisig_cpi_guard_revoke_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate({**leg, "all_agree": False}))
        self.assertFalse(gate(
            {**leg, "revoke_cpi_guard_blocked": True}))
        self.assertFalse(gate(
            {**leg, "delegated_amount_after": 1}))
        self.assertFalse(gate(
            {**leg, "cpi_guard_locked_error_codes":
             {"approve": 42}}))
        self.assertFalse(gate(
            {**leg, "src_tail_hex":
             "020b000100000000000000"}))

    def test_multisig_cpi_guard_revoke_mutations(self):
        gate = test_validator \
            ._multisig_cpi_guard_revoke_leg_ok
        leg = self._multisig_cpi_guard_revoke_leg()
        labels = [c["label"] for c in leg["cases"]]
        # A locked CPI approve landing, or a
        # below-threshold or wrong-authority revoke
        # landing, each fail.
        for label in (
                "cpi-approve-from-locked-source",
                "cpi-approve-from-relocked-source",
                "cpi-revoke-from-locked-source-one-member",
                "cpi-revoke-from-locked-source-wrong-"
                "authority",
                "cpi-helper-revoke-trailing-byte"):
            index = labels.index(label)
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ), label)
        # The carve-out refusing -- locked, unlocked, or
        # relocked -- each fail, as does the direct
        # control refusing.
        for label in (
                "cpi-revoke-from-locked-source-two-members",
                "cpi-revoke-by-delegate-from-locked-source",
                "direct-revoke-while-locked",
                "cpi-revoke-from-unlocked-source",
                "cpi-revoke-from-relocked-source",
                "cpi-revoke-with-no-delegate-from-locked-"
                "source"):
            index = labels.index(label)
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 45}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ), label)
        # The order pins: a below-threshold revoke
        # reading as a guard refusal, the approve
        # contrast reading as the threshold refusal, and
        # a refusal that moved state each fail.
        swaps = (
            ("cpi-revoke-from-locked-source-one-member",
             "Custom", 45),
            ("cpi-approve-from-locked-source",
             "MissingRequiredSignature", None),
            ("cpi-revoke-from-locked-source-wrong-"
             "authority", "MissingRequiredSignature", None))
        for label, kind, code in swaps:
            index = labels.index(label)
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_kind": kind,
                     "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ), label)
        index = labels.index(
            "cpi-revoke-from-locked-source-one-member")
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == index else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_cpi_guard_permanent_delegate_addresses(
            self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "delegate",
                 "new_delegate", "multisig", "mint",
                 "src", "dst", "helper")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=231)}

    def test_multisig_cpi_guard_permanent_delegate_shapes(
            self):
        addresses = self \
            ._multisig_cpi_guard_permanent_delegate_addresses()
        cases = test_validator \
            .multisig_cpi_guard_permanent_delegate_cases(
                addresses)
        self.assertEqual(len(cases), 45)
        self.assertEqual(
            sum(ok for _l, _ix, ok, _r, _s, _m in cases),
            17)
        helper = addresses["helper"]
        token_2022 = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        # Every instruction targets the helper or
        # Token-2022; helper cases name Token-2022 in
        # the slot the helper checks.
        self.assertTrue(all(
            ix[0] in (helper, token_2022)
            for _l, ix, _ok, _r, _s, _m in cases))
        self.assertTrue(all(
            ix[1][0][0] == token_2022
            for _l, ix, _ok, _r, _s, _m in cases
            if ix[0] == helper))
        by_label = {label: (ix, model)
                    for label, ix, _ok, _r, _s, model
                    in cases}
        # Helper tags: transfer checked 0, plain 1,
        # burn 4, burn checked 5, each with its amount;
        # the direct plain form carries Token-2022
        # discriminant 3; rotation and clear carry
        # SetAuthority type 8; re-initializing carries
        # discriminant 35 plus the multisig.
        checked = by_label[
            "cpi-permanent-delegate-transfer-checked-"
            "from-locked-source-two-members"][0]
        self.assertEqual(checked[2][0], 0)
        self.assertEqual(
            struct.unpack_from("<Q", checked[2], 1)[0],
            test_validator
            .CGP_PD_TRANSFER_CHECKED_AMOUNT)
        self.assertGreater(
            test_validator.CGP_PD_TRANSFER_CHECKED_AMOUNT,
            test_validator.CGP_APPROVED_AMOUNT)
        plain = by_label[
            "cpi-permanent-delegate-transfer-"
            "from-locked-source-two-members"][0]
        self.assertEqual(plain[2][0], 1)
        burn = by_label[
            "cpi-permanent-delegate-burn-"
            "from-locked-source-two-members"][0]
        self.assertEqual(burn[2][0], 4)
        burn_checked = by_label[
            "cpi-permanent-delegate-burn-checked-"
            "from-locked-source-two-members"][0]
        self.assertEqual(burn_checked[2][0], 5)
        direct_plain = by_label[
            "direct-permanent-delegate-transfer-"
            "while-locked"][0]
        self.assertEqual(direct_plain[2][0], 3)
        self.assertEqual(
            by_label["rotate-permanent-delegate-"
                     "two-members"][0][2],
            bytes([6, 8, 1]) + addresses["new_delegate"])
        self.assertEqual(
            by_label["clear-permanent-delegate-"
                     "by-new-delegate"][0][2],
            bytes([6, 8, 0]))
        self.assertEqual(
            by_label["reinitialize-permanent-"
                     "delegate"][0][2],
            bytes([35]) + addresses["multisig"])
        # Refusals leave the model untouched; the
        # permanent delegate's landings leave the
        # delegated amount at the approved value, the
        # regular delegate's landing is what reduces
        # it, and the leg ends locked with no permanent
        # delegate.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        for label in (
                "cpi-permanent-delegate-transfer-checked-"
                "from-locked-source-two-members",
                "cpi-permanent-delegate-burn-checked-"
                "from-locked-source-two-members",
                "cpi-permanent-delegate-burn-"
                "from-locked-source-two-members"):
            self.assertEqual(
                by_label[label][1]["delegated"],
                test_validator.CGP_APPROVED_AMOUNT, label)
        self.assertEqual(
            by_label["cpi-delegate-transfer-from-"
                     "locked-source"][1]["delegated"],
            test_validator.CGP_APPROVED_AMOUNT
            - test_validator.CGP_DELEGATE_TRANSFER_AMOUNT)
        final = cases[-1][5]
        self.assertEqual(final["guard"], True)
        self.assertEqual(final["permanent_delegate"], None)
        self.assertEqual(final["src_amount"], 626955)
        self.assertEqual(final["dst_amount"], 279034)
        self.assertEqual(final["supply"], 905989)
        self.assertEqual(
            final["supply"],
            final["src_amount"] + final["dst_amount"])

    def test_multisig_cpi_guard_permanent_delegate_layout(
            self):
        addresses = self \
            ._multisig_cpi_guard_permanent_delegate_addresses()
        # The modeled mint: 82-byte base padded to 165,
        # type 1, PermanentDelegate TLV naming the
        # multisig, zeroed once cleared; 202 bytes.
        mint = test_validator \
            .cpi_guard_permanent_delegate_mint_bytes(
                addresses["holder"], 905989,
                addresses["multisig"])
        self.assertEqual(len(mint), 202)
        self.assertEqual(mint[165], 1)
        self.assertEqual(
            mint[166:],
            struct.pack("<HH", 12, 32)
            + addresses["multisig"])
        cleared = test_validator \
            .cpi_guard_permanent_delegate_mint_bytes(
                addresses["holder"], 905989, None)
        self.assertEqual(cleared[170:], bytes(32))
        self.assertEqual(
            cleared[165:].hex(),
            "010c002000" + "00" * 32)
        # The modeled source at the end: holder-owned,
        # delegate slot still naming the regular
        # delegate, type 2, CpiGuard TLV locked.
        cases = test_validator \
            .multisig_cpi_guard_permanent_delegate_cases(
                addresses)
        final = cases[-1][5]
        data = test_validator.memo_cpi_account_bytes(
            addresses["mint"], addresses["holder"],
            final["src_amount"], addresses["delegate"],
            final["delegated"], [(11, final["guard"])])
        self.assertEqual(len(data), 176)
        self.assertEqual(data[165], 2)
        self.assertEqual(
            data[166:],
            struct.pack("<HH", 11, 1) + b"\x01" + bytes(5))
        decoded = behavior.decode_account(data)
        self.assertEqual(decoded["owner"],
                         chain.b58encode(
                             addresses["holder"]))
        self.assertEqual(decoded["delegate"],
                         chain.b58encode(
                             addresses["delegate"]))
        self.assertEqual(decoded["delegated_amount"], 39999)
        # The transfer builder forwards token program,
        # source writable, mint, destination writable,
        # the permanent-delegate multisig unsigned,
        # then the member signers, flags as listed.
        helper = addresses["helper"]
        ix = test_validator.cpi_helper_transfer_instruction(
            helper, addresses["src"], addresses["mint"],
            addresses["dst"], addresses["multisig"],
            [(addresses["member_a"], True),
             (addresses["member_b"], True)],
            test_validator.CGP_PD_TRANSFER_CHECKED_AMOUNT)
        token = chain.b58decode(
            behavior.TOKEN_2022_PROGRAM_ID)
        self.assertEqual(
            ix[1],
            [(token, False, False),
             (addresses["src"], False, True),
             (addresses["mint"], False, False),
             (addresses["dst"], False, True),
             (addresses["multisig"], False, False),
             (addresses["member_a"], True, False),
             (addresses["member_b"], True, False)])
        self.assertEqual(ix[2][0], 0)

    def _multisig_cpi_guard_permanent_delegate_leg(self):
        addresses = self \
            ._multisig_cpi_guard_permanent_delegate_addresses()
        cases = test_validator \
            .multisig_cpi_guard_permanent_delegate_cases(
                addresses)
        missing = "MissingRequiredSignature"
        custom = {
            "reinitialize-permanent-delegate": 6,
            "enable-guard-wrong-authority": 4,
            "enable-guard-by-permanent-delegate": 4,
            "disable-guard-by-permanent-delegate": 4,
            "cpi-permanent-delegate-transfer-checked-"
            "wrong-authority": 4,
            "cpi-permanent-delegate-transfer-"
            "from-locked-source-two-members": 4,
            "cpi-permanent-delegate-burn-"
            "wrong-authority": 4,
            "direct-permanent-delegate-transfer-"
            "while-locked": 4,
            "cpi-permanent-delegate-transfer-"
            "over-balance": 1,
            "rotate-permanent-delegate-"
            "wrong-authority": 4,
            "cpi-former-permanent-delegate-transfer-"
            "from-locked-source": 4,
            "cpi-cleared-permanent-delegate-transfer-"
            "from-locked-source": 4,
        }
        rows = []
        for label, instruction, ok, _reason, signers, \
                model in cases:
            via = instruction[0] == addresses["helper"]
            if ok:
                kind, code = None, None
            elif label.startswith("cpi-owner-transfer"):
                kind, code = "Custom", 42
            elif label.startswith("cpi-owner-burn"):
                kind, code = "Custom", 43
            elif label in custom:
                kind, code = "Custom", custom[label]
            else:
                kind, code = missing, None
            rows.append({
                "label": label, "actual_ok": ok,
                "error_kind": kind, "error_code": code,
                "via_cpi": via,
                "cpi_max_depth": 2 if via else 1,
                "cpi_inner_program_ids":
                    [behavior.TOKEN_2022_PROGRAM_ID]
                    if via else [],
                "signers": list(signers),
                "unchanged": not ok,
                "state_match": True,
                "lamports_match": True,
                "model": model})
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "helper_fixture":
                "proof/cpi-helper-program/deploy/"
                "meridian_cpi_helper.so",
            "helper_elf_bytes": 25576,
            "helper_elf_sha256":
                test_validator.CGH_HELPER_ELF_SHA256,
            "helper_pin_sha256":
                test_validator.CGH_HELPER_ELF_SHA256,
            "helper_fixture_matches_pin": True,
            "helper_sbpf_version": 3,
            "helper_program_id": "helper-id",
            "multisig_len": test_validator.MULTISIG_LEN,
            "multisig_m": test_validator.MULTISIG_M,
            "multisig_n": 3,
            "members": ["m1", "m2", "m3"],
            "multisig_account": "multisig-id",
            "mint_len": test_validator.CGP_MINT_LEN,
            "account_len": test_validator.CGP_ACCOUNT_LEN,
            "dst_len": test_validator.CGP_DST_LEN,
            "src_owner": "holder-id",
            "dst_owner": "dst-owner-id",
            "delegate_account": "delegate-id",
            "new_delegate_account": "new-delegate-id",
            "permanent_delegate_before": "multisig-id",
            "permanent_delegate_rotated_to":
                "new-delegate-id",
            "permanent_delegate_after": None,
            "cpi_guard_after": True,
            "permanent_delegate_cpi_guard_blocked": False,
            "cpi_guard_locked_error_codes":
                {"transfer": 42, "burn": 43},
            "owner_mismatch_error_code": 4,
            "insufficient_funds_error_code": 1,
            "already_in_use_error_code": 6,
            "refusal_amount":
                test_validator.CGP_REFUSAL_AMOUNT,
            "approved_amount":
                test_validator.CGP_APPROVED_AMOUNT,
            "src_amount_before":
                test_validator.CGP_SRC_AMOUNT,
            "dst_amount_before":
                test_validator.CGP_DST_AMOUNT_BEFORE,
            "src_amount_after": 626955,
            "dst_amount_after": 279034,
            "supply_after": 905989,
            "delegated_amount_after": 39999,
            "mint_tail_hex": "010c002000" + "00" * 32,
            "src_tail_hex": "020b000100010000000000",
            "cases": rows}

    def test_multisig_cpi_guard_permanent_delegate_gate(
            self):
        gate = test_validator \
            ._multisig_cpi_guard_permanent_delegate_leg_ok
        leg = self \
            ._multisig_cpi_guard_permanent_delegate_leg()
        self.assertTrue(gate(leg))
        self.assertFalse(gate({**leg, "all_agree": False}))
        self.assertFalse(gate(
            {**leg,
             "permanent_delegate_cpi_guard_blocked": True}))
        self.assertFalse(gate(
            {**leg, "delegated_amount_after": 50000}))
        self.assertFalse(gate(
            {**leg, "cpi_guard_locked_error_codes":
             {"transfer": 42, "burn": 42}}))
        self.assertFalse(gate(
            {**leg, "permanent_delegate_after":
             "new-delegate-id"}))
        self.assertFalse(gate(
            {**leg, "src_tail_hex":
             "020b000100000000000000"}))

    def test_multisig_cpi_guard_permanent_delegate_mutations(
            self):
        gate = test_validator \
            ._multisig_cpi_guard_permanent_delegate_leg_ok
        leg = self \
            ._multisig_cpi_guard_permanent_delegate_leg()
        labels = [c["label"] for c in leg["cases"]]
        # A locked owner CPI landing, a below-threshold
        # or wrong-authority permanent-delegate CPI
        # landing, the plain form landing, and the
        # former or cleared delegate landing each fail.
        for label in (
                "cpi-owner-transfer-checked-"
                "from-locked-source",
                "cpi-owner-burn-from-locked-source",
                "cpi-permanent-delegate-transfer-checked-"
                "one-member",
                "cpi-permanent-delegate-burn-"
                "wrong-authority",
                "cpi-permanent-delegate-transfer-"
                "from-locked-source-two-members",
                "direct-permanent-delegate-transfer-"
                "while-locked",
                "cpi-former-permanent-delegate-transfer-"
                "from-locked-source",
                "cpi-cleared-permanent-delegate-transfer-"
                "from-locked-source",
                "enable-guard-by-permanent-delegate"):
            index = labels.index(label)
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ), label)
        # The carve-out refusing -- locked, re-locked,
        # rotated -- each fail, as do the direct and
        # unlocked controls refusing.
        for label in (
                "cpi-permanent-delegate-transfer-checked-"
                "from-locked-source-two-members",
                "cpi-permanent-delegate-burn-"
                "from-locked-source-two-members",
                "cpi-delegate-transfer-from-locked-source",
                "direct-permanent-delegate-transfer-"
                "checked-while-locked",
                "cpi-owner-transfer-from-unlocked-source",
                "cpi-permanent-delegate-transfer-checked-"
                "from-relocked-source-two-members",
                "cpi-new-permanent-delegate-transfer-"
                "checked-from-locked-source",
                "clear-permanent-delegate-"
                "by-new-delegate"):
            index = labels.index(label)
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 42}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ), label)
        # The order pins: a below-threshold permanent
        # delegate reading as a guard refusal, the
        # owner contrast reading as the threshold
        # refusal, the plain form reading as the guard
        # code, and a refusal that moved state each
        # fail.
        swaps = (
            ("cpi-permanent-delegate-transfer-checked-"
             "one-member", "Custom", 42),
            ("cpi-owner-transfer-checked-"
             "from-locked-source",
             "MissingRequiredSignature", None),
            ("cpi-permanent-delegate-transfer-"
             "from-locked-source-two-members",
             "Custom", 42),
            ("cpi-permanent-delegate-transfer-"
             "over-balance", "Custom", 42))
        for label, kind, code in swaps:
            index = labels.index(label)
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "error_kind": kind,
                     "error_code": code}
                    if i == index else case
                    for i, case in enumerate(leg["cases"])]}
            ), label)
        index = labels.index(
            "cpi-permanent-delegate-transfer-checked-"
            "one-member")
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == index else case
                for i, case in enumerate(leg["cases"])]}
        ))

    def _multisig_memo_cpi_guard_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "delegate",
                 "new_holder", "wallet", "payer",
                 "multisig", "mint", "src", "dst",
                 "plain", "owner_mint", "owner_ata",
                 "nested", "dest_ata")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=121)}

    def test_multisig_memo_cpi_guard_case_shapes(self):
        addresses = \
            self._multisig_memo_cpi_guard_addresses()
        cases = test_validator \
            .multisig_memo_cpi_guard_cases(addresses)
        self.assertEqual(len(cases), 48)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [False, False, False, False, False, True,
             True, True, False, False, False, True,
             False, True, True, True, True, False, True,
             False, True, True, True, False, False, True,
             True, True, False, True, False, False, True,
             True, True, True, True, False, True, True,
             False, True, False, False, False, False,
             True, False])
        # Extension discriminants: [30, 0/1] MemoTransfer
        # enable/disable and [34, 0/1] CpiGuard lock/
        # unlock, account writable then the authority
        # and member signer accounts; unknown
        # sub-discriminants and trailing bytes are
        # sampled as their own cases.
        self.assertEqual(cases[5][1][0][2], bytes([30, 0]))
        self.assertEqual(cases[20][1][0][2], bytes([30, 1]))
        self.assertEqual(cases[25][1][0][2], bytes([34, 0]))
        self.assertEqual(cases[29][1][0][2], bytes([34, 1]))
        self.assertEqual(cases[4][1][0][2], bytes([30, 2]))
        self.assertEqual(cases[24][1][0][2], bytes([34, 2]))
        self.assertEqual(
            cases[7][1][0][2], bytes([30, 0, 0]))
        self.assertEqual(
            cases[26][1][0][2], bytes([34, 0, 0]))
        self.assertEqual(
            [account for account, _s, _w in cases[5][1][0][1]],
            [addresses["dst"], addresses["multisig"],
             addresses["member_a"], addresses["member_b"]])
        self.assertTrue(cases[5][1][0][1][0][2])
        # The memo cases are multi-instruction
        # transactions: memo immediately before the
        # transfer counts (empty and zero-account forms
        # included), after it or separated by a system
        # transfer does not. The memo instruction is
        # the pinned Memo program id.
        memo_id = chain.b58decode(
            memo_bridge.MEMO_PROGRAM_ID)
        self.assertEqual(
            [len(ix) for _l, ix, _o, _r, _s, _m in cases],
            [1] * 9 + [2, 3, 2, 1, 2] + [1] * 4 + [2]
            + [1] * 29)
        self.assertEqual(cases[11][1][0][0], memo_id)
        self.assertEqual(cases[11][1][0][2], b"")
        self.assertEqual(cases[13][1][0][0], memo_id)
        self.assertEqual(cases[13][1][0][1], [])
        self.assertEqual(cases[9][1][1][0], memo_id)
        self.assertEqual(
            cases[10][1][1][0],
            chain.b58decode(test_validator.SYSTEM_PROGRAM))
        # Plain Transfer and MintTo discriminants in the
        # gating cases; SetAuthority type 2 is the owner
        # rotation the guard lock refuses.
        self.assertEqual(cases[12][1][0][2][0], 3)
        self.assertEqual(cases[14][1][0][2][0], 7)
        self.assertEqual(cases[37][1][0][2][:2],
                         bytes([6, 2]))
        # The no-space enables name the plain account
        # and the destination ATA; RecoverNested is the
        # ATA program's data [2].
        self.assertEqual(
            cases[42][1][0][1][0][0], addresses["plain"])
        self.assertEqual(
            cases[44][1][0][1][0][0],
            addresses["dest_ata"])
        self.assertEqual(
            cases[46][1][0][0],
            chain.b58decode(test_validator.ATA_PROGRAM_ID))
        self.assertEqual(cases[46][1][0][2], b"\x02")
        # Refusals leave the model untouched; the
        # sequence ends with both destination flags off,
        # the source locked under its new owner with the
        # delegate cleared, and the nested account
        # recovered and closed.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        final = cases[-1][5]
        self.assertEqual(final["src_amount"], 767977)
        self.assertEqual(final["dst_amount"], 232419)
        self.assertEqual(final["supply"], 1424645)
        self.assertIs(final["memo_dst"], False)
        self.assertIs(final["cpi_dst"], False)
        self.assertIs(final["cpi_src"], True)
        self.assertEqual(final["src_owner"], "new_holder")
        self.assertEqual(final["delegated_amount"], 0)
        self.assertTrue(final["nested_closed"])
        self.assertEqual(final["dest_ata_amount"], 424249)

    def test_multisig_memo_cpi_guard_model_layout(self):
        addresses = \
            self._multisig_memo_cpi_guard_addresses()
        bare = test_validator.memo_cpi_account_bytes(
            addresses["mint"], addresses["multisig"], 7,
            None, 0, [])
        self.assertEqual(
            len(bare), test_validator.MC_ACCOUNT_LEN)
        self.assertEqual(bare[165], 2)
        self.assertEqual(bare[166:], bytes(10))
        self.assertEqual(
            test_validator.memo_cpi_decode(bare), {})
        both = test_validator.memo_cpi_account_bytes(
            addresses["mint"], addresses["multisig"], 7,
            None, 0, [(8, True), (11, False)])
        # MemoTransfer TLV type 8 then CpiGuard type 11,
        # one bool byte each, filling the 176 bytes
        # exactly in enable order.
        self.assertEqual(
            both[165:].hex(), "0208000100010b00010000")
        self.assertEqual(
            test_validator.memo_cpi_decode(both),
            {8: True, 11: False})
        guard_only = test_validator.memo_cpi_account_bytes(
            addresses["mint"], addresses["holder"], 9,
            addresses["delegate"], 5, [(11, True)])
        self.assertEqual(
            guard_only[165:].hex(),
            "020b000100010000000000")
        self.assertEqual(
            test_validator.memo_cpi_decode(guard_only),
            {11: True})
        # A foreign tail, a wrong length, and a non-bool
        # TLV value decode as None overall.
        self.assertIsNone(
            test_validator.memo_cpi_decode(bytes(176)))
        self.assertIsNone(
            test_validator.memo_cpi_decode(both[:175]))
        self.assertIsNone(test_validator.memo_cpi_decode(
            both[:170] + bytes([2]) + both[171:]))

    def _multisig_memo_cpi_guard_leg(self):
        cases = test_validator \
            .multisig_memo_cpi_guard_cases(
                self._multisig_memo_cpi_guard_addresses())
        missing = "MissingRequiredSignature"
        kinds = [missing, missing, missing, "Custom",
                 "Custom", None, None, None, "Custom",
                 "Custom", "Custom", None, "Custom", None,
                 None, None, None, "Custom", None, missing,
                 None, None, None, missing, "Custom", None,
                 None, None, missing, None, missing,
                 "Custom", None, None, None, None, None,
                 "Custom", None, None, "Custom", None,
                 "InvalidAccountData", "InvalidAccountData",
                 "InvalidAccountData", "InvalidAccountData",
                 None, "IllegalOwner"]
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "memo_program_id": memo_bridge.MEMO_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint",
            "account_len": 176, "plain_len": 165,
            "ata_len": 170,
            "src_amount_after": 767977,
            "dst_amount_after": 232419,
            "supply_after": 1424645,
            "memo_dst_after": False,
            "cpi_dst_after": False,
            "cpi_src_after": True,
            "src_owner_after": "new-holder",
            "new_holder": "new-holder",
            "delegated_amount_after": 0,
            "dst_tail_hex": "0208000100000b00010000",
            "src_tail_hex": "020b000100010000000000",
            "nested_closed": True,
            "dest_ata_amount_after": 424249,
            "wallet_lamports_after": 767350,
            "ata_rent_lamports": 767350,
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind,
                 "signers": list(signers),
                 "instruction_count": len(instructions),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True}
                for (label, instructions, ok, _r, signers,
                     _m), kind
                in zip(cases, kinds, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(10)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mint_decoded": {
                "supply": 1424645, "decimals": 6,
                "freeze_authority": None},
            "src_decoded": {
                "amount": 767977, "owner": "new-holder",
                "delegate": None, "delegated_amount": 0},
            "dst_decoded": {
                "amount": 232419, "owner": "multisig"}}

    def test_multisig_memo_cpi_guard_leg_gate(self):
        leg = self._multisig_memo_cpi_guard_leg()
        gate = test_validator \
            ._multisig_memo_cpi_guard_leg_ok
        self.assertTrue(gate(leg))
        # Token-2022 and the pinned Memo program only;
        # the destination flags end off, the source
        # locked under the new owner.
        self.assertFalse(gate(
            {**leg, "token_program_id":
             behavior.TOKEN_PROGRAM_ID}))
        self.assertFalse(gate(
            {**leg, "memo_program_id": "memo"}))
        self.assertFalse(gate(
            {**leg, "memo_dst_after": True}))
        self.assertFalse(gate(
            {**leg, "cpi_src_after": False}))
        self.assertFalse(gate(
            {**leg, "src_owner_after": "holder"}))

    def test_multisig_memo_cpi_guard_gate_mutations(self):
        leg = self._multisig_memo_cpi_guard_leg()
        gate = test_validator \
            ._multisig_memo_cpi_guard_leg_ok
        # A below-threshold enable, a no-memo transfer
        # landing, the locked owner rotation landing, a
        # no-space ATA enable landing, or the second
        # recovery landing each fail.
        for index in (0, 8, 37, 44, 47):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None}
                    if i == index else case
                    for i, case in
                    enumerate(leg["cases"])]}))
        # A refusal that moved state, a tail drift, or
        # a recovered-amount drift each fail.
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 0 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg, "dst_tail_hex":
             "0208000100010b00010000"}))
        self.assertFalse(gate(
            {**leg, "dest_ata_amount_after": 424242}))

    def _multisig_cpi_guard_freeze_close_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "delegate",
                 "new_holder", "freeze_key", "close_key",
                 "wallet", "payer", "multisig", "mint",
                 "src", "spare", "dst", "owner_mint",
                 "owner_ata", "nested", "dest_ata")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=90)}

    def test_multisig_cpi_guard_freeze_close_shapes(self):
        addresses = \
            self._multisig_cpi_guard_freeze_close_addresses()
        cases = test_validator \
            .multisig_cpi_guard_freeze_close_cases(addresses)
        self.assertEqual(len(cases), 45)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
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
            True])
        # Guard lock data [34, 0/1], freeze/thaw [10]/[11]
        # naming the freeze key, owner rotation type 2
        # and close-authority type 3 under the lock.
        self.assertEqual(cases[3][1][2], bytes([34, 0]))
        self.assertEqual(cases[10][1][2], bytes([34, 1]))
        self.assertEqual(cases[5][1][2], bytes([10]))
        self.assertEqual(cases[13][1][2], bytes([11]))
        self.assertEqual(
            cases[5][1][1][2][0], addresses["freeze_key"])
        self.assertEqual(cases[16][1][2][:2], bytes([6, 2]))
        self.assertEqual(cases[18][1][2][:2], bytes([6, 3]))
        self.assertEqual(cases[20][1][2], bytes([6, 3, 0]))
        self.assertEqual(
            cases[20][1][1][1][0], addresses["close_key"])
        # CloseAccount [9] with mallory as rent
        # destination; Reallocate [29] plus the CpiGuard
        # extension type as u16, payer and system program
        # before the owner; RecoverNested is the ATA
        # program's data [2].
        self.assertEqual(cases[25][1][2], bytes([9]))
        self.assertEqual(
            cases[25][1][1][1][0], addresses["mallory"])
        self.assertEqual(
            cases[36][1][2], bytes([29, 11, 0]))
        self.assertEqual(
            [account for account, _s, _w in cases[36][1][1]],
            [addresses["dest_ata"], addresses["payer"],
             chain.b58decode(test_validator.SYSTEM_PROGRAM),
             addresses["wallet"]])
        self.assertEqual(
            cases[32][1][1][0][0], addresses["nested"])
        self.assertEqual(
            cases[33][1][2], bytes([29, 11, 0]))
        self.assertEqual(
            cases[40][1][0],
            chain.b58decode(test_validator.ATA_PROGRAM_ID))
        self.assertEqual(cases[40][1][2], b"\x02")
        # Refusals leave the model untouched; the guard
        # moves while frozen, both multisig accounts end
        # closed locked, and the destination ATA ends
        # reallocated with its guard off.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        self.assertIs(cases[10][5]["cpi_src"], False)
        self.assertEqual(cases[10][5]["src_state"], 2)
        self.assertIs(cases[11][5]["cpi_src"], True)
        final = cases[-1][5]
        self.assertTrue(final["src_closed"])
        self.assertTrue(final["spare_closed"])
        self.assertEqual(final["dst_amount"], 123467)
        self.assertEqual(final["supply"], 547713)
        self.assertEqual(final["dest_ata_amount"], 424246)
        self.assertEqual(final["dest_ata_len"], 175)
        self.assertIs(final["cpi_dest"], False)
        self.assertTrue(final["nested_closed"])
        self.assertEqual(final["mallory_rents"], 2)

    def test_multisig_cpi_guard_freeze_close_layout(self):
        addresses = \
            self._multisig_cpi_guard_freeze_close_addresses()
        bare = test_validator.cpi_guard_freeze_account_bytes(
            addresses["mint"], addresses["multisig"], 7, 1,
            None, None)
        self.assertEqual(len(bare), 176)
        self.assertEqual(bare[165], 2)
        self.assertEqual(bare[166:], bytes(10))
        locked_frozen = test_validator \
            .cpi_guard_freeze_account_bytes(
                addresses["mint"], addresses["multisig"], 0,
                2, addresses["close_key"], True)
        # State byte 2 at offset 108, close authority
        # COption at 129, CpiGuard TLV type 11 in the tail.
        self.assertEqual(locked_frozen[108], 2)
        self.assertEqual(
            struct.unpack_from("<I", locked_frozen, 129),
            (1,))
        self.assertEqual(
            locked_frozen[133:165], addresses["close_key"])
        self.assertEqual(
            locked_frozen[165:].hex(),
            "020b000100010000000000")
        decoded = behavior.decode_account(locked_frozen)
        self.assertEqual(decoded["state"], 2)
        self.assertEqual(
            decoded["close_authority"],
            chain.b58encode(addresses["close_key"]))

    def _multisig_cpi_guard_freeze_close_leg(self):
        cases = test_validator \
            .multisig_cpi_guard_freeze_close_cases(
                self._multisig_cpi_guard_freeze_close_addresses())
        kinds = ['MissingRequiredSignature',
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
        members = ["member-a", "member-b", "member-c"]
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "ata_program_id": test_validator.ATA_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "members": members,
            "multisig_account": "multisig",
            "mint": "mint",
            "freeze_authority": "freeze-key",
            "close_authority": "close-key",
            "account_len": 176, "dst_len": 165,
            "ata_len": 170, "dest_ata_len_after": 175,
            "src_closed": True, "spare_closed": True,
            "dst_amount_after": 123467,
            "supply_after": 547713,
            "cpi_dest_after": False,
            "dest_tail_hex": "02070000000b00010000",
            "nested_closed": True,
            "dest_ata_amount_after": 424246,
            "wallet_lamports_after": 767350,
            "mallory_lamports_after": 1565600,
            "account_rent_lamports": 782800,
            "ata_rent_lamports": 767350,
            "dest_ata_rent_lamports": 780225,
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind,
                 "signers": list(signers),
                 "instruction_count": 1,
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True}
                for (label, _ix, ok, _r, signers, _m), kind
                in zip(cases, kinds, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(11)},
            "multisig_decoded": {
                "m": 2, "n": 3, "initialized": True,
                "members": members},
            "mint_decoded": {
                "supply": 547713, "decimals": 6,
                "freeze_authority": "freeze-key"},
            "dst_decoded": {"amount": 123467},
            "dest_ata_decoded": {
                "amount": 424246, "owner": "wallet"}}

    def test_multisig_cpi_guard_freeze_close_gate(self):
        leg = self._multisig_cpi_guard_freeze_close_leg()
        gate = test_validator \
            ._multisig_cpi_guard_freeze_close_leg_ok
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "token_program_id":
             behavior.TOKEN_PROGRAM_ID}))
        self.assertFalse(gate(
            {**leg, "cpi_dest_after": True}))
        self.assertFalse(gate(
            {**leg, "src_closed": False}))
        self.assertFalse(gate(
            {**leg, "dest_ata_len_after": 170}))

    def test_multisig_cpi_guard_freeze_close_mutations(self):
        leg = self._multisig_cpi_guard_freeze_close_leg()
        gate = test_validator \
            ._multisig_cpi_guard_freeze_close_leg_ok
        # A below-threshold enable, a frozen transfer, the
        # locked owner rotation, the owner clearing the
        # close authority, a nested-ATA guard enable, or
        # the second recovery landing each fail.
        for index in (0, 7, 16, 19, 32, 41):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None}
                    if i == index else case
                    for i, case in
                    enumerate(leg["cases"])]}))
        # The guard failing to move while frozen, a
        # refusal that moved state, a tail drift, or a
        # rent drift each fail.
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "actual_ok": False,
                 "error_kind": "Custom"}
                if i == 10 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 0 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg,
             "dest_tail_hex": "02070000000b00010001"}))
        self.assertFalse(gate(
            {**leg, "mallory_lamports_after": 782800}))

    def _memo_destination_addresses(self):
        roles = ("holder", "mallory", "wallet", "payer",
                 "mint", "src", "owner_mint", "owner_ata",
                 "nested", "dest_ata")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=130)}

    def test_memo_destination_shapes(self):
        addresses = self._memo_destination_addresses()
        cases = test_validator.memo_destination_cases(
            addresses)
        self.assertEqual(len(cases), 22)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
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
             True])
        # MemoTransfer enable/disable data [30, 0/1];
        # Reallocate [29] plus the MemoTransfer extension
        # type 8 as u16, payer and system program before
        # the owner; RecoverNested is the ATA program's
        # data [2].
        self.assertEqual(cases[0][1][0][2], bytes([30, 0]))
        self.assertEqual(cases[17][1][0][2], bytes([30, 1]))
        self.assertEqual(cases[3][1][0][2], bytes([29, 8, 0]))
        self.assertEqual(
            [account for account, _s, _w in cases[3][1][0][1]],
            [addresses["dest_ata"], addresses["payer"],
             chain.b58decode(test_validator.SYSTEM_PROGRAM),
             addresses["wallet"]])
        self.assertEqual(
            cases[18][1][0][0],
            chain.b58decode(test_validator.ATA_PROGRAM_ID))
        self.assertEqual(cases[18][1][0][2], b"\x02")
        # The memo cases are multi-instruction
        # transactions: a pinned Memo instruction
        # immediately before the direct transfer, after
        # it, separated from RecoverNested by the
        # idempotent enable, and immediately before
        # RecoverNested.
        memo_id = chain.b58decode(
            memo_bridge.MEMO_PROGRAM_ID)
        self.assertEqual(cases[9][1][1][0], memo_id)
        self.assertEqual(cases[10][1][0][0], memo_id)
        self.assertEqual(
            [ix[0] for ix in cases[14][1]],
            [memo_id,
             chain.b58decode(
                 behavior.TOKEN_2022_PROGRAM_ID),
             chain.b58decode(test_validator.ATA_PROGRAM_ID)])
        self.assertEqual(cases[15][1][0][0], memo_id)
        self.assertEqual(
            cases[15][1][1][0],
            chain.b58decode(test_validator.ATA_PROGRAM_ID))
        # Refusals leave the model untouched; the
        # immediate-memo recovery refusal keeps the nested
        # balance stranded with the gate still on, and
        # only the disable lets the same recovery land.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        stranded = cases[15][5]
        self.assertIs(stranded["memo_dest"], True)
        self.assertFalse(stranded["nested_closed"])
        self.assertEqual(
            stranded["nested_amount"],
            test_validator.MD_NESTED_AMOUNT)
        self.assertIs(cases[17][5]["memo_dest"], False)
        self.assertTrue(cases[18][5]["nested_closed"])
        final = cases[-1][5]
        self.assertEqual(final["src_amount"], 977658)
        self.assertEqual(final["supply"], 1424249)
        self.assertEqual(final["dest_ata_amount"], 446591)
        self.assertEqual(final["dest_ata_len"], 175)
        self.assertIs(final["memo_dest"], False)
        self.assertTrue(final["wallet_rent"])

    def _memo_destination_leg(self):
        cases = test_validator.memo_destination_cases(
            self._memo_destination_addresses())
        kinds = ['InvalidAccountData',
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
        codes = [None,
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
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "ata_program_id": test_validator.ATA_PROGRAM_ID,
            "memo_program_id": memo_bridge.MEMO_PROGRAM_ID,
            "src_len": 165, "ata_len": 170,
            "dest_ata_len_after": 175,
            "src_amount_after": 977658,
            "supply_after": 1424249,
            "memo_dest_after": False,
            "dest_tail_hex": "02070000000800010000",
            "nested_closed": True,
            "dest_ata_amount_after": 446591,
            "wallet_lamports_after": 767350,
            "src_rent_lamports": 754475,
            "ata_rent_lamports": 767350,
            "dest_ata_rent_lamports": 780225,
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "instruction_count": len(instructions),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True}
                for (label, instructions, ok, _r, signers,
                     _m), kind, code
                in zip(cases, kinds, codes, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(9)},
            "mint_decoded": {
                "supply": 1424249, "decimals": 6,
                "freeze_authority": None},
            "src_decoded": {"amount": 977658},
            "dest_ata_decoded": {"amount": 446591}}

    def test_memo_destination_gate(self):
        leg = self._memo_destination_leg()
        gate = test_validator._memo_destination_leg_ok
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "token_program_id":
             behavior.TOKEN_PROGRAM_ID}))
        self.assertFalse(gate(
            {**leg, "memo_dest_after": True}))
        self.assertFalse(gate(
            {**leg, "nested_closed": False}))
        self.assertFalse(gate(
            {**leg, "dest_ata_len_after": 170}))

    def test_memo_destination_mutations(self):
        leg = self._memo_destination_leg()
        gate = test_validator._memo_destination_leg_ok
        # The direct no-memo transfer, any RecoverNested
        # memo placement (immediate included), or the
        # second recovery landing each fail.
        for index in (8, 12, 13, 14, 15, 19):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in
                    enumerate(leg["cases"])]}))
        # The disable failing, the immediate-memo refusal
        # carrying a different code, a refusal that moved
        # state, a tail drift, or a rent drift each fail.
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "actual_ok": False,
                 "error_kind": "Custom",
                 "error_code": 4}
                if i == 17 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "error_code": None}
                if i == 15 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 15 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg,
             "dest_tail_hex": "02070000000800010001"}))
        self.assertFalse(gate(
            {**leg, "wallet_lamports_after": 0}))


    def _multisig_memo_transfer_fee_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "payer", "multisig",
                 "mint", "src", "dst", "fee_dst")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=140)}

    def test_multisig_memo_transfer_fee_shapes(self):
        addresses = \
            self._multisig_memo_transfer_fee_addresses()
        cases = test_validator \
            .multisig_memo_transfer_fee_cases(addresses)
        self.assertEqual(len(cases), 31)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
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
            True])
        # MemoTransfer enable/disable data [30, 0/1] on
        # the multisig-owned destination; the empty memo
        # immediately before the capped transfer, the
        # zero-account memo before the with-fee transfer,
        # and the plain transfer data [3] plus amount.
        self.assertEqual(cases[4][1][0][2], bytes([30, 0]))
        self.assertEqual(cases[27][1][0][2], bytes([30, 1]))
        memo_id = chain.b58decode(
            memo_bridge.MEMO_PROGRAM_ID)
        self.assertEqual(cases[11][1][0][0], memo_id)
        self.assertEqual(cases[11][1][0][2], b"")
        self.assertEqual(cases[16][1][0][0], memo_id)
        self.assertEqual(cases[16][1][0][1], [])
        self.assertEqual(
            cases[16][1][1][2],
            bytes([26, 1])
            + struct.pack(
                "<Q", test_validator.MTF_WITH_FEE_TRANSFER)
            + bytes([behavior.DECIMALS])
            + struct.pack(
                "<Q", test_validator.MTF_WITH_FEE_FEE))
        self.assertEqual(cases[12][1][0][2][0], 3)
        self.assertEqual(cases[13][1][0][0], memo_id)
        self.assertEqual(cases[13][1][1][2][0], 3)
        # Harvest data [26, 4] with no authority account,
        # withdraw-from-mint [26, 2], and
        # withdraw-from-accounts [26, 3, 1].
        self.assertEqual(cases[20][1][0][2], bytes([26, 4]))
        self.assertEqual(
            [account for account, _s, _w
             in cases[20][1][0][1]],
            [addresses["mint"], addresses["dst"]])
        self.assertEqual(cases[22][1][0][2], bytes([26, 2]))
        self.assertEqual(
            cases[24][1][0][2], bytes([26, 3, 1]))
        # The fees are the extension leg's rate: the cap
        # binds the first transfer, the basis points
        # price the rest.
        for amount, fee in (
                (test_validator.MTF_CAPPED_TRANSFER,
                 test_validator.MTF_CAPPED_FEE),
                (test_validator.MTF_WITH_FEE_TRANSFER,
                 test_validator.MTF_WITH_FEE_FEE),
                (test_validator.MTF_TRANSFER_OUT,
                 test_validator.MTF_TRANSFER_OUT_FEE),
                (test_validator.MTF_AFTER_DISABLE_TRANSFER,
                 test_validator.MTF_AFTER_DISABLE_FEE)):
            self.assertEqual(
                test_validator.extension_fee(amount), fee)
        # Refusals leave the model untouched, withheld
        # fees included; the gated harvest and withdraws
        # move the exact totals with no memo, and only
        # the post-disable fee stays withheld.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        self.assertEqual(cases[11][5]["dst_withheld"], 4000)
        self.assertEqual(cases[16][5]["dst_withheld"], 6500)
        self.assertEqual(cases[17][5]["dst_withheld"], 6500)
        self.assertEqual(cases[18][5]["src_withheld"], 1000)
        self.assertEqual(cases[20][5]["mint_withheld"], 6500)
        self.assertEqual(cases[20][5]["dst_withheld"], 0)
        self.assertEqual(
            cases[22][5]["fee_dst_amount"], 6513)
        self.assertEqual(cases[24][5]["src_withheld"], 0)
        self.assertEqual(
            cases[24][5]["fee_dst_amount"], 7513)
        self.assertEqual(
            cases[24][5]["fee_dst_withheld"], 0)
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1000520)
        self.assertEqual(final["src_amount"], 729000)
        self.assertEqual(final["dst_amount"], 263757)
        self.assertEqual(final["dst_withheld"], 250)
        self.assertEqual(final["fee_dst_amount"], 7513)
        self.assertEqual(final["mint_withheld"], 0)
        self.assertIs(final["memo_dst"], False)
        self.assertIs(final["memo_fee_dst"], False)

    def test_multisig_memo_transfer_fee_layout(self):
        addresses = \
            self._multisig_memo_transfer_fee_addresses()
        mint, multisig = (addresses["mint"],
                          addresses["multisig"])
        # Before the first enable the 183-byte account
        # is the TransferFeeAmount TLV and zero padding;
        # enabling writes the MemoTransfer TLV after it.
        before = test_validator \
            .memo_transfer_fee_account_bytes(
                mint, multisig, 7, 0, None)
        self.assertEqual(
            len(before), test_validator.MTF_ACCOUNT_LEN)
        self.assertEqual(
            before[behavior.ACCOUNT_LEN:].hex(),
            "02020008000000000000000000" + "00" * 5)
        gated = test_validator \
            .memo_transfer_fee_account_bytes(
                mint, multisig, 263757, 250, False)
        self.assertEqual(
            gated[behavior.ACCOUNT_LEN:].hex(),
            "0202000800fa000000000000000800010000")
        decoded = behavior.decode_account(gated)
        self.assertEqual(decoded["amount"], 263757)
        self.assertEqual(decoded["owner"],
                         chain.b58encode(multisig))
        # The mint is the lifecycle leg's 278-byte
        # TransferFeeConfig-only shape, both authorities
        # the multisig.
        fee = (0, test_validator.EXT_FEE_MAXIMUM,
               test_validator.EXT_FEE_BASIS_POINTS)
        mint_bytes = test_validator \
            .transfer_fee_lifecycle_mint_bytes(
                addresses["payer"], multisig, 1000520, 0,
                fee, fee)
        self.assertEqual(
            len(mint_bytes), test_validator.MTF_MINT_LEN)
        config = test_validator.transfer_fee_config_decode(
            mint_bytes)
        self.assertEqual(
            config["config_authority"], multisig)
        self.assertEqual(
            config["withdraw_authority"], multisig)
        self.assertEqual(config["withheld"], 0)
        self.assertEqual(config["older"], fee)
        self.assertEqual(config["newer"], fee)

    def _multisig_memo_transfer_fee_leg(self):
        cases = test_validator \
            .multisig_memo_transfer_fee_cases(
                self._multisig_memo_transfer_fee_addresses())
        kinds = ['MissingRequiredSignature',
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
        codes = [None,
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
        members = [chain.b58encode(bytes([n]) * 32)
                   for n in (140, 141, 142)]
        multisig = chain.b58encode(bytes([146]) * 32)
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "memo_program_id": memo_bridge.MEMO_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "members": members,
            "multisig_account": multisig,
            "mint_len": 278, "src_len": 178,
            "account_len": 183,
            "fee_basis_points": 250, "fee_maximum": 4000,
            "fee_epoch": 0, "epoch_after": 0,
            "supply_after": 1000520,
            "src_amount_after": 729000,
            "src_withheld_after": 0,
            "dst_amount_after": 263757,
            "dst_withheld_after": 250,
            "fee_dst_amount_after": 7513,
            "fee_dst_withheld_after": 0,
            "mint_withheld_after": 0,
            "memo_dst_after": False,
            "memo_fee_dst_after": False,
            "dst_tail_hex":
                "0202000800fa000000000000000800010000",
            "fee_dst_tail_hex":
                "020200080000000000000000000800010000",
            "src_tail_hex":
                "02020008000000000000000000",
            "config_authority_after": multisig,
            "withdraw_authority_after": multisig,
            "mint_withheld_decoded": 0,
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "instruction_count": len(instructions),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True}
                for (label, instructions, ok, _r, signers,
                     _m), kind, code
                in zip(cases, kinds, codes, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(7)},
            "mint_decoded": {
                "supply": 1000520, "decimals": 6,
                "freeze_authority": None},
            "src_decoded": {"amount": 729000},
            "dst_decoded": {"amount": 263757,
                            "owner": multisig},
            "fee_dst_decoded": {"amount": 7513,
                                "owner": multisig}}

    def test_multisig_memo_transfer_fee_gate(self):
        leg = self._multisig_memo_transfer_fee_leg()
        gate = test_validator \
            ._multisig_memo_transfer_fee_leg_ok
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "token_program_id":
             behavior.TOKEN_PROGRAM_ID}))
        self.assertFalse(gate(
            {**leg, "memo_dst_after": True}))
        self.assertFalse(gate(
            {**leg, "dst_withheld_after": 0}))
        self.assertFalse(gate(
            {**leg, "epoch_after": 1}))

    def test_multisig_memo_transfer_fee_mutations(self):
        leg = self._multisig_memo_transfer_fee_leg()
        gate = test_validator \
            ._multisig_memo_transfer_fee_leg_ok
        # A memo refusal landing, the plain transfer
        # landing with a memo, the wrong stated fee
        # landing, or a threshold refusal landing each
        # fail.
        for index in (7, 8, 9, 10, 13, 14, 15, 21):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in
                    enumerate(leg["cases"])]}))
        # The gated harvest or either gated withdraw
        # failing, a refusal that moved state, a tail
        # drift, or a withheld drift each fail.
        for index in (20, 22, 24):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 36}
                    if i == index else case
                    for i, case in
                    enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 8 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg,
             "dst_tail_hex":
             "0202000800fa000000000000000800010001"}))
        self.assertFalse(gate(
            {**leg, "fee_dst_amount_after": 6513}))

    def _multisig_memo_delegate_recover_addresses(self):
        roles = ("member_a", "member_b", "member_c",
                 "mallory", "holder", "wallet", "payer",
                 "multisig", "mint", "src", "owner_mint",
                 "owner_ata", "nested", "dest_ata")
        return {role: bytes([n]) * 32
                for n, role in enumerate(roles, start=160)}

    def test_multisig_memo_delegate_recover_shapes(self):
        addresses = \
            self._multisig_memo_delegate_recover_addresses()
        cases = test_validator \
            .multisig_memo_delegate_recover_cases(addresses)
        self.assertEqual(len(cases), 35)
        self.assertEqual(
            [ok for _l, _ix, ok, _r, _s, _m in cases],
            [False,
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
             True])
        # MemoTransfer enable/disable data [30, 0/1] on
        # the wallet destination ATA; Reallocate [29]
        # plus the MemoTransfer type 8; Approve [4] plus
        # the amount naming the multisig delegate; the
        # delegate TransferChecked [12] plus amount and
        # decimals with the multisig authority unsigned
        # and the members after it; RecoverNested is the
        # ATA program's data [2].
        self.assertEqual(cases[0][1][0][2], bytes([30, 0]))
        self.assertEqual(cases[34][1][0][2], bytes([30, 1]))
        self.assertEqual(cases[2][1][0][2], bytes([29, 8, 0]))
        self.assertEqual(
            cases[6][1][0][2],
            bytes([4]) + struct.pack(
                "<Q",
                test_validator.MDR_APPROVED_AMOUNT))
        self.assertEqual(
            [account for account, _s, _w
             in cases[6][1][0][1]],
            [addresses["src"], addresses["multisig"],
             addresses["holder"]])
        memo_id = chain.b58decode(
            memo_bridge.MEMO_PROGRAM_ID)
        self.assertEqual(cases[14][1][0][0], memo_id)
        self.assertEqual(cases[14][1][0][2], b"")
        self.assertEqual(
            cases[14][1][1][2],
            bytes([12]) + struct.pack(
                "<Q", test_validator.MDR_CAPPED_TRANSFER)
            + bytes([behavior.DECIMALS]))
        self.assertEqual(
            [account for account, _s, _w
             in cases[14][1][1][1]],
            [addresses["src"], addresses["mint"],
             addresses["dest_ata"], addresses["multisig"],
             addresses["member_a"], addresses["member_b"]])
        self.assertEqual(cases[17][1][0][1], [])
        self.assertEqual(
            cases[17][1][1][2],
            bytes([26, 1])
            + struct.pack(
                "<Q", test_validator.MDR_WITH_FEE_TRANSFER)
            + bytes([behavior.DECIMALS])
            + struct.pack(
                "<Q", test_validator.MDR_WITH_FEE_FEE))
        self.assertEqual(cases[18][1][1][2][0], 3)
        self.assertEqual(
            cases[21][1][1][0],
            chain.b58decode(test_validator.ATA_PROGRAM_ID))
        self.assertEqual(cases[21][1][1][2], b"\x02")
        # Harvest data [26, 4] with no authority account
        # and withdraw-from-mint [26, 2] into the gated
        # destination.
        self.assertEqual(cases[31][1][0][2], bytes([26, 4]))
        self.assertEqual(
            [account for account, _s, _w
             in cases[31][1][0][1]],
            [addresses["mint"], addresses["dest_ata"]])
        self.assertEqual(cases[33][1][0][2], bytes([26, 2]))
        # The fees are the extension leg's rate: the cap
        # binds the first delegate transfer, the basis
        # points price the rest, recovery included.
        for amount, fee in (
                (test_validator.MDR_CAPPED_TRANSFER,
                 test_validator.MDR_CAPPED_FEE),
                (test_validator.MDR_WITH_FEE_TRANSFER,
                 test_validator.MDR_WITH_FEE_FEE),
                (test_validator.MDR_NESTED_AMOUNT,
                 test_validator.MDR_NESTED_FEE),
                (test_validator.MDR_REMAINING_TRANSFER,
                 test_validator.MDR_REMAINING_FEE)):
            self.assertEqual(
                test_validator.extension_fee(amount), fee)
        # Refusals leave the model untouched; the
        # delegate fees and the recovery fee stack in
        # the destination's withheld total, the exact
        # remainder clears the delegate, and only the
        # harvested total withdrawn back stays spendable.
        for (_l, _ix, ok, _r, _s, model), prev in zip(
                cases[1:], cases, strict=False):
            if not ok:
                self.assertEqual(model, prev[5])
        self.assertEqual(cases[14][5]["dest_withheld"], 4000)
        self.assertEqual(
            cases[14][5]["delegated_amount"], 100000)
        self.assertEqual(cases[17][5]["dest_withheld"], 5000)
        stranded = cases[21][5]
        self.assertIs(stranded["memo_dest"], True)
        self.assertFalse(stranded["nested_closed"])
        self.assertEqual(
            stranded["nested_amount"],
            test_validator.MDR_NESTED_AMOUNT)
        self.assertEqual(cases[26][5]["dest_amount"], 332509)
        self.assertEqual(cases[26][5]["dest_withheld"], 7501)
        self.assertTrue(cases[26][5]["nested_closed"])
        self.assertFalse(cases[28][5]["delegate"])
        self.assertEqual(cases[28][5]["delegated_amount"], 0)
        self.assertEqual(cases[31][5]["mint_withheld"], 9001)
        self.assertEqual(cases[31][5]["dest_withheld"], 0)
        final = cases[-1][5]
        self.assertEqual(final["supply"], 1100010)
        self.assertEqual(final["src_amount"], 700000)
        self.assertEqual(final["dest_amount"], 400010)
        self.assertEqual(final["dest_withheld"], 0)
        self.assertEqual(final["mint_withheld"], 0)
        self.assertIs(final["memo_dest"], False)
        self.assertTrue(final["wallet_rent"])

    def test_multisig_memo_delegate_recover_layout(self):
        addresses = \
            self._multisig_memo_delegate_recover_addresses()
        mint, multisig = (addresses["mint"],
                          addresses["multisig"])
        wallet, holder = (addresses["wallet"],
                          addresses["holder"])
        # The 182-byte destination ATA is the
        # ImmutableOwner and TransferFeeAmount TLVs;
        # Reallocate pads it to 187, and the first
        # enable writes the MemoTransfer TLV in the pad.
        before = test_validator \
            .memo_delegate_recover_dest_bytes(
                mint, wallet, 7, 0, None,
                test_validator.MDR_ATA_LEN)
        self.assertEqual(
            len(before), test_validator.MDR_ATA_LEN)
        self.assertEqual(
            before[behavior.ACCOUNT_LEN:].hex(),
            "0207000000020008000000000000000000")
        reallocated = test_validator \
            .memo_delegate_recover_dest_bytes(
                mint, wallet, 7, 0, None,
                test_validator.MDR_DEST_ATA_LEN_AFTER)
        self.assertEqual(
            reallocated[behavior.ACCOUNT_LEN:].hex(),
            "0207000000020008000000000000000000"
            + "00" * 5)
        gated = test_validator \
            .memo_delegate_recover_dest_bytes(
                mint, wallet, 400010, 0, False,
                test_validator.MDR_DEST_ATA_LEN_AFTER)
        self.assertEqual(
            gated[behavior.ACCOUNT_LEN:].hex(),
            "0207000000020008000000000000000000"
            "0800010000")
        decoded = behavior.decode_account(gated)
        self.assertEqual(decoded["amount"], 400010)
        self.assertEqual(decoded["owner"],
                         chain.b58encode(wallet))
        # The source carries the multisig delegate and
        # remaining amount in its base account, cleared
        # to None and zero once exhausted.
        approved = test_validator \
            .memo_delegate_recover_src_bytes(
                mint, holder, 1000000, multisig, 300000)
        self.assertEqual(
            len(approved), test_validator.MDR_SRC_LEN)
        decoded = behavior.decode_account(approved)
        self.assertEqual(decoded["delegate"],
                         chain.b58encode(multisig))
        self.assertEqual(decoded["delegated_amount"], 300000)
        cleared = test_validator \
            .memo_delegate_recover_src_bytes(
                mint, holder, 700000, None, 0)
        decoded = behavior.decode_account(cleared)
        self.assertIsNone(decoded["delegate"])
        self.assertEqual(decoded["delegated_amount"], 0)
        # The mint is the lifecycle leg's 278-byte
        # TransferFeeConfig-only shape, both authorities
        # the multisig.
        fee = (0, test_validator.EXT_FEE_MAXIMUM,
               test_validator.EXT_FEE_BASIS_POINTS)
        mint_bytes = test_validator \
            .transfer_fee_lifecycle_mint_bytes(
                addresses["payer"], multisig, 1100010, 0,
                fee, fee)
        self.assertEqual(
            len(mint_bytes), test_validator.MDR_MINT_LEN)
        config = test_validator.transfer_fee_config_decode(
            mint_bytes)
        self.assertEqual(
            config["config_authority"], multisig)
        self.assertEqual(
            config["withdraw_authority"], multisig)
        self.assertEqual(config["withheld"], 0)

    def _multisig_memo_delegate_recover_leg(self):
        cases = test_validator \
            .multisig_memo_delegate_recover_cases(
                self._multisig_memo_delegate_recover_addresses())
        kinds = [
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
        codes = [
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
        members = [chain.b58encode(bytes([n]) * 32)
                   for n in (160, 161, 162)]
        multisig = chain.b58encode(bytes([167]) * 32)
        wallet = chain.b58encode(bytes([165]) * 32)
        return {
            "all_agree": True, "pre_state_match": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "ata_program_id": test_validator.ATA_PROGRAM_ID,
            "memo_program_id": memo_bridge.MEMO_PROGRAM_ID,
            "multisig_len": test_validator.MULTISIG_LEN,
            "members": members,
            "multisig_account": multisig,
            "wallet": wallet,
            "mint_len": 278, "src_len": 178,
            "ata_len": 182, "dest_ata_len_after": 187,
            "owner_ata_len": 170,
            "fee_basis_points": 250, "fee_maximum": 4000,
            "fee_epoch": 0, "epoch_after": 0,
            "supply_after": 1100010,
            "src_amount_after": 700000,
            "src_withheld_after": 0,
            "delegate_after": False,
            "delegated_amount_after": 0,
            "dest_amount_after": 400010,
            "dest_withheld_after": 0,
            "mint_withheld_after": 0,
            "memo_dest_after": False,
            "nested_closed": True,
            "wallet_lamports_after": 798250,
            "ata_rent_lamports": 798250,
            "dest_ata_rent_lamports": 811125,
            "dest_tail_hex":
                "0207000000020008000000000000000000"
                "0800010000",
            "src_tail_hex":
                "02020008000000000000000000",
            "config_authority_after": multisig,
            "withdraw_authority_after": multisig,
            "mint_withheld_decoded": 0,
            "cases": [
                {"label": label, "actual_ok": ok,
                 "error_kind": kind, "error_code": code,
                 "signers": list(signers),
                 "instruction_count": len(instructions),
                 "unchanged": not ok,
                 "state_match": True,
                 "lamports_match": True}
                for (label, instructions, ok, _r, signers,
                     _m), kind, code
                in zip(cases, kinds, codes, strict=True)],
            "bytes_match": {f"role-{i}": True
                            for i in range(10)},
            "mint_decoded": {
                "supply": 1100010, "decimals": 6,
                "freeze_authority": None},
            "src_decoded": {"amount": 700000,
                            "delegate": None,
                            "delegated_amount": 0},
            "dest_ata_decoded": {"amount": 400010,
                                 "owner": wallet}}

    def test_multisig_memo_delegate_recover_gate(self):
        leg = self._multisig_memo_delegate_recover_leg()
        gate = test_validator \
            ._multisig_memo_delegate_recover_leg_ok
        self.assertTrue(gate(leg))
        self.assertFalse(gate(
            {**leg, "token_program_id":
             behavior.TOKEN_PROGRAM_ID}))
        self.assertFalse(gate(
            {**leg, "memo_dest_after": True}))
        self.assertFalse(gate(
            {**leg, "nested_closed": False}))
        self.assertFalse(gate(
            {**leg, "delegate_after": True}))
        self.assertFalse(gate(
            {**leg, "epoch_after": 1}))

    def test_multisig_memo_delegate_recover_mutations(self):
        leg = self._multisig_memo_delegate_recover_leg()
        gate = test_validator \
            ._multisig_memo_delegate_recover_leg_ok
        # A threshold, memo, delegated-cap, plain,
        # wrong-fee, RecoverNested-placement (immediate
        # memo included), or exhausted-delegate refusal
        # landing each fail.
        for index in (7, 10, 13, 16, 18, 19, 20, 21, 29):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": True,
                     "error_kind": None,
                     "error_code": None}
                    if i == index else case
                    for i, case in
                    enumerate(leg["cases"])]}))
        # The recovery after disable, the gated harvest,
        # or the gated withdraw failing, a refusal that
        # moved state, a tail drift, or a withheld drift
        # each fail.
        for index in (26, 31, 33):
            self.assertFalse(gate(
                {**leg, "cases": [
                    {**case, "actual_ok": False,
                     "error_kind": "Custom",
                     "error_code": 36}
                    if i == index else case
                    for i, case in
                    enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg, "cases": [
                {**case, "unchanged": False}
                if i == 21 else case
                for i, case in enumerate(leg["cases"])]}))
        self.assertFalse(gate(
            {**leg,
             "dest_tail_hex":
             "0207000000020008000000000000000000"
             "0800010001"}))
        self.assertFalse(gate(
            {**leg, "dest_amount_after": 391009}))

    def test_token_2022_extension_model_layout(self):
        payer = bytes([11]) * 32
        mallory = bytes([12]) * 32
        before = test_validator.token_2022_ext_mint_bytes(
            payer, payer, initialized=False)
        live = test_validator.token_2022_ext_mint_bytes(
            payer, payer)
        rotated = test_validator.token_2022_ext_mint_bytes(
            payer, mallory)
        for raw in (before, live, rotated):
            self.assertEqual(
                len(raw),
                test_validator.TOKEN_2022_EXT_MINT_LEN)
            # Padding between base mint and account type.
            self.assertEqual(raw[82:165], bytes(83))
            # TLV header: type 3 (MintCloseAuthority), len 32.
            self.assertEqual(
                struct.unpack_from("<HH", raw, 166), (3, 32))
        # Account type byte flips only at mint initialization.
        self.assertEqual(before[165], 0)
        self.assertEqual(live[165], 1)
        self.assertEqual(before[:82], bytes(82))
        decoded = behavior.decode_mint(live[:82])
        self.assertEqual(decoded["supply"], 0)
        self.assertEqual(decoded["decimals"], behavior.DECIMALS)
        self.assertTrue(decoded["initialized"])
        self.assertIsNone(decoded["freeze_authority"])
        # Rotation moves only the TLV value, nothing else.
        self.assertEqual(live[:170], rotated[:170])
        self.assertEqual(live[170:], payer)
        self.assertEqual(rotated[170:], mallory)

    def test_token_2022_extension_cases_shape(self):
        payer = bytes([11]) * 32
        mallory = bytes([12]) * 32
        cases = test_validator.token_2022_extension_cases(
            payer, mallory)
        self.assertEqual(
            [c[0] for c in cases],
            ["initialize_mint_close_authority",
             "initialize_extension_mint",
             "reinitialize_mint_close_authority",
             "rotate_close_authority_wrong_authority",
             "rotate_close_authority",
             "close_mint_wrong_authority",
             "close_mint_by_close_authority"])
        self.assertEqual([c[4] for c in cases],
                         [True, True, False, False, True,
                          False, True])
        # Every refusal leaves the modeled bytes untouched;
        # the sequence ends closed.
        for (_name, _ix, _data, _accts, ok, _reason,
             model), prev in zip(cases[1:], cases,
                                 strict=False):
            if not ok:
                self.assertEqual(model, prev[6])
        self.assertEqual(cases[-1][6], "closed")
        # Instruction discriminators: 25 init close authority,
        # 20 InitializeMint2, 6 SetAuthority (type 6), 9 close.
        self.assertEqual([c[2][0] for c in cases],
                         [25, 20, 25, 6, 6, 9, 9])
        self.assertEqual(cases[3][2][1], 6)
        self.assertEqual(cases[4][2][1], 6)

    def test_leg_gate_helpers(self):
        pin = "ab" * 32
        leg = {
            "fixture_matches_pin": True, "all_agree": True,
            "cases": [{"state_match": True}] * 25,
            "tie_verdict": "match",
            "receipt_verdict": "fresh", "pin_sha256": pin,
            "readback": {"bytecode_sha256": pin,
                         "upgrade_authority": None},
            "dst_closed": True}
        self.assertTrue(test_validator._token_leg_ok(leg))
        ext = {"all_agree": True,
               "cases": [{"state_match": True}] * 7,
               "mint_closed": True,
               "destination_lamports_delta": 100,
               "mint_lamports_before_close": 100}
        self.assertTrue(test_validator._token_leg_ok(
            {**leg, "extension": ext}))
        # A closed mint whose lamports did not move, or a
        # case whose bytes drifted, fails the gate.
        self.assertFalse(test_validator._token_leg_ok(
            {**leg, "extension": {
                **ext, "destination_lamports_delta": 99}}))
        self.assertFalse(test_validator._token_leg_ok(
            {**leg, "extension": {
                **ext,
                "cases": [{"state_match": False}] * 7}}))
        ata = {
            "fixture_matches_pin": True, "all_agree": True,
            "token_program_id":
                behavior.TOKEN_2022_PROGRAM_ID,
            "cases": [{}] * 3, "tie_verdict": "match",
            "receipt_verdict": "fresh", "pin_sha256": pin,
            "readback": {"bytecode_sha256": pin,
                         "upgrade_authority": None},
            "cpi_max_depth": 2,
            "cpi_inner_program_ids": [
                behavior.TOKEN_2022_PROGRAM_ID,
                test_validator.SYSTEM_PROGRAM],
            "return_data": [{
                "program_id":
                    behavior.TOKEN_2022_PROGRAM_ID}],
            "account_owner": behavior.TOKEN_2022_PROGRAM_ID,
            "account_bytes_match": True,
            "account_data_len": behavior.ACCOUNT_LEN + 5,
            "expected_account_data_len":
                behavior.ACCOUNT_LEN + 5,
            "unchanged_after_refusal_and_idempotent": True}
        self.assertTrue(test_validator._ata_leg_ok(
            ata, behavior.TOKEN_2022_PROGRAM_ID))
        # The same leg claimed against SPL Token fails: CPI
        # target and owner are Token-2022.
        self.assertFalse(test_validator._ata_leg_ok(
            ata, behavior.TOKEN_PROGRAM_ID))
        alt_case = {"state_match": True,
                    "lamports_match": True,
                    "owner_match": True, "cpi_match": True}
        alt = {
            "fixture_matches_pin": True, "all_agree": True,
            "cases": [alt_case] * 27,
            "tie_verdict": "match",
            "receipt_verdict": "fresh", "pin_sha256": pin,
            "readback": {"bytecode_sha256": pin,
                         "upgrade_authority": None},
            "table_a": {"decoded": {
                "deactivation_slot": 123,
                "addresses": ["x", "y", "x"],
                "last_extended_slot_start_index": 2}},
            "table_b": {"decoded": {
                "authority": None,
                "deactivation_slot":
                    test_validator
                    .LOOKUP_TABLE_NEVER_DEACTIVATED,
                "addresses": ["x", "y"]}}}
        self.assertTrue(
            test_validator._lookup_table_leg_ok(alt))
        # A deduplicated table A, a still-live table B
        # authority, or a lamport drift each fail the gate.
        self.assertFalse(test_validator._lookup_table_leg_ok(
            {**alt, "table_a": {"decoded": {
                **alt["table_a"]["decoded"],
                "addresses": ["x", "y", "z"]}}}))
        self.assertFalse(test_validator._lookup_table_leg_ok(
            {**alt, "table_b": {"decoded": {
                **alt["table_b"]["decoded"],
                "authority": "someone"}}}))
        self.assertFalse(test_validator._lookup_table_leg_ok(
            {**alt, "cases": [{**alt_case,
                               "lamports_match": False}]
             * 27}))

    def test_cpi_log_evidence(self):
        logs = [
            "Program ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL"
            " invoke [1]",
            "Program log: Create",
            "Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
            " invoke [2]",
            "Program return: "
            "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
            " pQAAAAAAAAA=",
            "Program TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
            " success",
            "Program 11111111111111111111111111111111 invoke [2]",
            "Program 11111111111111111111111111111111 success",
            "Program ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL"
            " success",
        ]
        cpi = test_validator.cpi_log_evidence(logs)
        self.assertEqual(cpi["max_depth"], 2)
        self.assertEqual(
            cpi["inner_program_ids"],
            [behavior.TOKEN_PROGRAM_ID,
             test_validator.SYSTEM_PROGRAM])
        self.assertEqual(len(cpi["invokes"]), 3)
        self.assertEqual(len(cpi["return_data"]), 1)
        self.assertEqual(cpi["return_data"][0]["program_id"],
                         behavior.TOKEN_PROGRAM_ID)
        # The account-size answer is a u64: 165, the token
        # account length, little-endian.
        self.assertEqual(cpi["return_data"][0]["data_len"], 8)
        empty = test_validator.cpi_log_evidence([])
        self.assertEqual(empty["max_depth"], 0)
        self.assertEqual(empty["inner_program_ids"], [])
        self.assertEqual(empty["return_data"], [])

    def test_parse_tx_evidence_inner_instructions(self):
        ev = test_validator.parse_tx_evidence({
            "slot": 7,
            "meta": {"fee": 5000, "computeUnitsConsumed": 13409,
                     "err": None,
                     "logMessages": [
                         "Program X invoke [1]",
                         "Program Y invoke [2]"],
                     "innerInstructions": [{
                         "index": 0,
                         "instructions": [
                             {"stackHeight": 2},
                             {"stackHeight": 2}]}]}})
        self.assertEqual(ev["inner_instruction_count"], 2)
        self.assertEqual(ev["inner_max_stack_height"], 2)
        self.assertEqual(ev["cpi"]["max_depth"], 2)
        missing = test_validator.parse_tx_evidence(None)
        self.assertIsNone(missing["inner_instruction_count"])
        self.assertEqual(missing["cpi"]["max_depth"], 0)

    def test_find_bin_or_none(self):
        found = test_validator.find_solana_bin()
        self.assertTrue(found is None or
                        (found / "solana-test-validator").exists())


class LegFilterTest(unittest.TestCase):
    def test_unset_env_runs_all_legs(self):
        with unittest.mock.patch.dict(os.environ):
            os.environ.pop("MERIDIAN_VALIDATOR_LEGS", None)
            self.assertEqual(
                test_validator.parse_leg_filter(),
                test_validator.LEG_NAMES)
        # The registry covers every result var and the
        # lifecycle core, with no duplicates.
        self.assertEqual(
            len(set(test_validator.LEG_NAMES)),
            len(test_validator.LEG_NAMES))
        self.assertEqual(
            set(test_validator.LEG_RESULT_VARS),
            set(test_validator.LEG_NAMES) - {"lifecycle"})

    def test_single_and_multiple_legs(self):
        self.assertEqual(
            test_validator.parse_leg_filter(
                "token_multisig_query"),
            ("token_multisig_query",))
        # Whitespace and duplicates collapse, and the
        # result is in execution order whatever order
        # was asked for.
        self.assertEqual(
            test_validator.parse_leg_filter(
                " v0_lookup_table , memo,memo "),
            ("memo", "v0_lookup_table"))
        self.assertEqual(
            test_validator.parse_leg_filter(
                ["token_2022_multisig_data_shapes",
                 "lifecycle"]),
            ("lifecycle",
             "token_2022_multisig_data_shapes"))
        with unittest.mock.patch.dict(
                os.environ,
                {"MERIDIAN_VALIDATOR_LEGS":
                 "token_multisig_data_shapes"}):
            self.assertEqual(
                test_validator.parse_leg_filter(),
                ("token_multisig_data_shapes",))

    def test_ata_dependency_pulls_token_leg(self):
        # The ATA leg reads the mint its token leg
        # initialized, so selecting it runs both.
        self.assertEqual(
            test_validator.parse_leg_filter(
                "associated_token"),
            ("token", "associated_token"))
        self.assertEqual(
            test_validator.parse_leg_filter(
                "associated_token_2022"),
            ("token_2022", "associated_token_2022"))

    def test_unknown_and_empty_legs_error(self):
        with self.assertRaises(ValueError) as caught:
            test_validator.parse_leg_filter("bogus")
        message = str(caught.exception)
        self.assertIn("unknown validator leg(s): bogus",
                      message)
        self.assertIn("token_multisig_query", message)
        with self.assertRaises(ValueError):
            test_validator.parse_leg_filter(
                "memo,bogus,also-bogus")
        for empty in ("", "  ", ",", []):
            with self.assertRaises(ValueError):
                test_validator.parse_leg_filter(empty)
        # An unknown leg in the environment errors the
        # same way, before any validator boots.
        with unittest.mock.patch.dict(
                os.environ,
                {"MERIDIAN_VALIDATOR_LEGS": "bogus"}):
            with self.assertRaises(ValueError):
                test_validator.parse_leg_filter()

    def test_run_ok_gates_only_selected_legs(self):
        pin = "ab" * 32
        memo = {
            "fixture_matches_pin": True, "all_agree": True,
            "cases": [{}] * 8, "tie_verdict": "match",
            "receipt_verdict": "fresh", "pin_sha256": pin,
            "readback": {"bytecode_sha256": pin,
                         "upgrade_authority": None}}
        out = {"level": "test-validator",
               "legs_run": ["memo"], "memo": memo}
        # Unselected legs are absent and not required.
        self.assertTrue(test_validator._run_ok(out))
        # A selected leg that is missing or failing, an
        # unknown leg name, an empty selection, and a
        # not-run result each fail the gate.
        self.assertFalse(test_validator._run_ok(
            {**out, "legs_run": ["memo", "token"]}))
        self.assertFalse(test_validator._run_ok(
            {**out, "memo": {**memo, "all_agree": False}}))
        self.assertFalse(test_validator._run_ok(
            {**out, "legs_run": ["bogus"]}))
        self.assertFalse(test_validator._run_ok(
            {**out, "legs_run": []}))
        self.assertFalse(test_validator._run_ok(
            {"level": "not-run", "legs_run": ["memo"],
             "memo": memo}))


class LookupTableTest(unittest.TestCase):
    def _v0_parts(self):
        payer = test_validator.Keypair(bytes([1]) * 32)
        table = bytes([9]) * 32
        src, dst, mint = (bytes([2]) * 32, bytes([3]) * 32,
                          bytes([4]) * 32)
        token = chain.b58decode(behavior.TOKEN_PROGRAM_ID)
        tx = test_validator.build_v0_transaction(
            payer, [payer],
            [(token,
              [(src, False, True), (mint, False, False),
               (dst, False, True), (payer.pubkey, True, False)],
              bytes([12]) + struct.pack("<Q", 5) + b"\x06")],
            [(table, [(0, src), (1, dst)], [(2, mint)])],
            bytes(32))
        return payer, table, src, dst, mint, token, tx

    def test_v0_tx_layout(self):
        payer, table, _src, _dst, _mint, token, tx = \
            self._v0_parts()
        self.assertEqual(tx[0], 1)  # one signature
        msg = tx[1 + 64:]
        # Version prefix, then header: 1 signer, 0 readonly
        # signed, 1 readonly unsigned (the token program is
        # the only static nonsigner; src/dst/mint load).
        self.assertEqual(msg[0], 0x80)
        self.assertEqual(msg[1:4], bytes([1, 0, 1]))
        self.assertEqual(msg[4], 2)  # static key count
        self.assertEqual(msg[5:37], payer.pubkey)
        self.assertEqual(msg[37:69], token)
        self.assertEqual(msg[69:101], bytes(32))  # blockhash
        self.assertEqual(msg[101], 1)  # instruction count
        # Program index 1 (static), accounts src=2, mint=4,
        # dst=3, payer=0: loaded writable (src, dst) come
        # before loaded readonly (mint) after the 2 statics.
        self.assertEqual(msg[102], 1)
        self.assertEqual(msg[103], 4)
        self.assertEqual(msg[104:108], bytes([2, 4, 3, 0]))
        self.assertEqual(msg[108], 10)  # data length
        rest = msg[119:]
        self.assertEqual(rest[0], 1)  # lookup count
        self.assertEqual(rest[1:33], table)
        self.assertEqual(rest[33], 2)  # writable indexes
        self.assertEqual(rest[34:36], bytes([0, 1]))
        self.assertEqual(rest[36], 1)  # readonly indexes
        self.assertEqual(rest[37], 2)
        self.assertEqual(len(rest), 38)

    def test_v0_rejects_signer_and_program_in_lookup(self):
        payer, table, src, _dst, _mint, token, _tx = \
            self._v0_parts()
        with self.assertRaises(ValueError):
            test_validator.build_v0_transaction(
                payer, [payer],
                [(token, [(payer.pubkey, True, False)], b"")],
                [(table, [], [(0, payer.pubkey)])], bytes(32))
        with self.assertRaises(ValueError):
            test_validator.build_v0_transaction(
                payer, [payer],
                [(token, [(payer.pubkey, True, False)], b"")],
                [(table, [], [(0, token)])], bytes(32))
        with self.assertRaises(ValueError):
            test_validator.build_v0_transaction(
                payer, [payer],
                [(token, [(src, False, True),
                          (payer.pubkey, True, False)], b"")],
                [(table, [(0, src)], [(1, src)])], bytes(32))

    def test_lookup_table_instruction_shapes(self):
        authority = bytes([1]) * 32
        payer = bytes([2]) * 32
        table, bump = test_validator.lookup_table_address(
            authority, 12345)
        again, again_bump = test_validator.find_program_address(
            [authority, struct.pack("<Q", 12345)],
            chain.b58decode(test_validator.ALT_PROGRAM_ID))
        self.assertEqual((table, bump), (again, again_bump))
        pid, accounts, data = \
            test_validator.create_lookup_table_instruction(
                table, authority, payer, 12345, bump)
        self.assertEqual(
            pid, chain.b58decode(test_validator.ALT_PROGRAM_ID))
        self.assertEqual(data, struct.pack("<IQB", 0, 12345,
                                           bump))
        self.assertEqual([a[0] for a in accounts],
                         [table, authority, payer,
                          chain.b58decode(
                              test_validator.SYSTEM_PROGRAM)])
        _pid, _accounts, data = \
            test_validator.extend_lookup_table_instruction(
                table, authority, payer,
                [bytes([3]) * 32, bytes([4]) * 32])
        self.assertEqual(data, struct.pack("<IQ", 2, 2)
                         + bytes([3]) * 32 + bytes([4]) * 32)
        _pid, accounts, data = \
            test_validator.freeze_lookup_table_instruction(
                table, authority)
        self.assertEqual(data, struct.pack("<I", 1))
        self.assertEqual(accounts, [(table, False, True),
                                    (authority, True, False)])
        _pid, accounts, data = \
            test_validator.deactivate_lookup_table_instruction(
                table, authority)
        self.assertEqual(data, struct.pack("<I", 3))
        self.assertEqual(accounts, [(table, False, True),
                                    (authority, True, False)])
        _pid, accounts, data = \
            test_validator.close_lookup_table_instruction(
                table, authority, payer)
        self.assertEqual(data, struct.pack("<I", 4))
        self.assertEqual(accounts, [(table, False, True),
                                    (authority, True, False),
                                    (payer, False, True)])

    def test_parse_lookup_table(self):
        authority = bytes([7]) * 32
        addresses = [bytes([8]) * 32, bytes([9]) * 32]
        data = (struct.pack("<IQQ", 1, 2 ** 64 - 1, 4242)
                + bytes([0, 1]) + authority + b"\x00\x00"
                + b"".join(addresses))
        self.assertEqual(len(data), 56 + 64)
        parsed = test_validator.parse_lookup_table(data)
        self.assertEqual(parsed["state_type"], 1)
        self.assertTrue(parsed["active"])
        self.assertEqual(parsed["last_extended_slot"], 4242)
        self.assertEqual(parsed["last_extended_start_index"], 0)
        self.assertEqual(parsed["authority"],
                         chain.b58encode(authority))
        self.assertEqual(parsed["addresses"],
                         [chain.b58encode(a) for a in addresses])
        frozen = bytearray(data)
        frozen[21] = 0
        frozen[22:54] = bytes(32)
        self.assertIsNone(test_validator.parse_lookup_table(
            bytes(frozen))["authority"])
        for bad in (None, b"", data[:55], data + b"\x00"):
            with self.assertRaises(ValueError):
                test_validator.parse_lookup_table(bad)

    def test_parse_tx_evidence_v0(self):
        ev = test_validator.parse_tx_evidence({
            "slot": 9, "version": 0,
            "meta": {"fee": 5000, "computeUnitsConsumed": 6000,
                     "err": None, "logMessages": [],
                     "loadedAddresses": {
                         "writable": ["A", "B"],
                         "readonly": ["C"]}}})
        self.assertEqual(ev["version"], 0)
        self.assertEqual(ev["loaded_addresses"],
                         {"writable": ["A", "B"],
                          "readonly": ["C"]})
        self.assertIsNone(
            test_validator.parse_tx_evidence(None)["version"])

    def test_lookup_table_close_cap_leg_ok_gate(self):
        pin = "ab" * 32
        names = [
            "create_cooldown_table",
            "extend_cooldown_table",
            "deactivate_cooldown_table",
            "close_cooldown_immediately",
            "create_cap_table",
            "extend_cap_to_30", "extend_cap_to_60",
            "extend_cap_to_90", "extend_cap_to_120",
            "extend_cap_to_150", "extend_cap_to_180",
            "extend_cap_to_210", "extend_cap_to_240",
            "extend_cap_to_255",
            "extend_cap_crossing_255_plus_2",
            "extend_cap_to_256", "extend_cap_past_256",
            "extend_cap_empty_at_256",
            "close_cooldown_wrong_authority",
            "close_cooldown_after_cooldown",
            "close_cooldown_again_absent",
            "recreate_cooldown_table_stale_recent_slot"]
        oks = [True, True, True, False] + [True] * 10 \
            + [False, True, False, False, False, True,
               False, False]
        kinds = [None, None, None, "InvalidArgument"] \
            + [None] * 10 \
            + ["InvalidInstructionData", None,
               "InvalidArgument", "InvalidArgument",
               "IncorrectAuthority", None,
               "InvalidAccountOwner",
               "InvalidInstructionData"]
        cases = [{
            "name": name, "actual_ok": ok,
            "error_kind": kind, "state_match": True,
            "lamports_match": True, "owner_match": True,
            "cpi_match": True,
            "execution_slot": 1000,
            # Creates read their recent slot from
            # SlotHashes (present in the pre-send read),
            # the stale re-create's is out of it, and the
            # immediate close's deactivation slot is in it
            # while the after-cooldown close's is out.
            "recent_slot_in_slot_hashes": name in (
                "create_cooldown_table",
                "create_cap_table"),
            "deactivation_in_slot_hashes":
                name == "close_cooldown_immediately"}
            for name, ok, kind in zip(names, oks, kinds, strict=True)]
        addresses = [f"addr{i}" for i in range(256)]
        leg = {
            "fixture_matches_pin": True, "all_agree": True,
            "cases": cases, "tie_verdict": "match",
            "receipt_verdict": "fresh", "pin_sha256": pin,
            "readback": {"bytecode_sha256": pin,
                         "upgrade_authority": None},
            "cap_table": {
                "data_len": 56 + 32 * 256,
                "decoded": {"addresses": addresses}},
            "cap_addresses_expected": addresses,
            "cooldown_table": {"decoded": None,
                               "lamports": 0},
            "recipient_lamports_before_close": 0,
            "recipient_lamports_delta": 721000,
            "table_lamports_before_close": 721000,
            "deactivation_slot": 100,
            "cooldown_wait": {
                "deactivation_in_slot_hashes_after_wait":
                    False}}
        self.assertTrue(
            test_validator._lookup_table_close_cap_leg_ok(
                leg))
        # A 255-address cap, a rent shortfall, a close
        # inside the cooldown, or a still-present
        # cooldown table each fail the gate.
        broken = dict(leg, cap_table={
            "data_len": 56 + 32 * 255,
            "decoded": {"addresses": addresses[:255]}})
        self.assertFalse(
            test_validator._lookup_table_close_cap_leg_ok(
                broken))
        for key, value in (
                ("recipient_lamports_delta", 720999),
                ("deactivation_slot", 900),
                ("cooldown_table",
                 {"decoded": {}, "lamports": 721000}),
                ("cooldown_wait",
                 {"deactivation_in_slot_hashes_after_wait":
                  True})):
            self.assertFalse(
                test_validator
                ._lookup_table_close_cap_leg_ok(
                    dict(leg, **{key: value})), key)
        # A create whose recent slot was absent from the
        # pre-send SlotHashes read (the current-slot race
        # that desynced Agave CI run 52161061797) fails
        # the gate even with every outcome agreeing.
        raced = [dict(c) for c in cases]
        raced[0]["recent_slot_in_slot_hashes"] = False
        self.assertFalse(
            test_validator._lookup_table_close_cap_leg_ok(
                dict(leg, cases=raced)))

    def test_v0_lookup_leg_ok_gate(self):
        leg = {
            "all_agree": True,
            "program_id": test_validator.ALT_PROGRAM_ID,
            "table_owner": test_validator.ALT_PROGRAM_ID,
            "steps": [
                {"step": name, "err": err, "unchanged": True}
                for name, err in (
                    ("createLookupTable", None),
                    ("extendWrongAuthority", {"x": 1}),
                    ("extendLookupTable", None),
                    ("freezeLookupTable", None),
                    ("v0TransferCheckedAndMemo", None),
                    ("extendAfterFreeze", {"x": 1}))],
            "created": {"addresses": []},
            "extended": {"addresses": ["a", "b", "c"]},
            "expected_addresses": ["a", "b", "c"],
            "frozen": {"authority": None, "active": True},
            "token_bytes_match": True,
            "minted": 100, "moved": 40,
            "src_amount_before": 100, "dst_amount_before": 0,
            "src_amount_after": 60, "dst_amount_after": 40,
            "v0_version": 0, "loaded_match": True,
            "out_of_range_rejected": "invalid index",
            "unchanged_after_out_of_range": True}
        self.assertTrue(
            test_validator._v0_lookup_leg_ok(leg))
        # A landed out-of-range transaction, a legacy
        # version, or a still-authorized table each fail.
        for key, value in (("out_of_range_rejected", None),
                           ("v0_version", "legacy"),
                           ("loaded_match", False)):
            broken = dict(leg, **{key: value})
            self.assertFalse(
                test_validator._v0_lookup_leg_ok(broken),
                key)
        broken = dict(leg, frozen={"authority": "x",
                                   "active": True})
        self.assertFalse(
            test_validator._v0_lookup_leg_ok(broken))

    def test_v0_lookup_deactivate_close_leg_ok_gate(self):
        names = [
            "createLookupTable", "extendLookupTable",
            "v0TransferBeforeDeactivate",
            "deactivateWrongAuthority",
            "deactivateLookupTable", "deactivateAgain",
            "recreateWhileDeactivated",
            "closeBeforeCooldown",
            "v0TransferDuringCooldown",
            "v0TransferAfterCooldown",
            "closeWrongAuthority", "closeLookupTable",
            "v0TransferAfterClose"]
        oks = [True, True, True, False, True, False, True,
               False, True, False, False, True, False]
        kinds = [None, None, None, "IncorrectAuthority",
                 None, "InvalidArgument", None,
                 "InvalidArgument", None, None,
                 "IncorrectAuthority", None, None]
        steps = [{
            "step": name, "actual_ok": ok,
            "error_kind": kind, "agree": True,
            "state_match": True, "lamports_match": True,
            "owner_match": True,
            # Refusals and the re-create no-op leave the
            # modeled bytes/lamports untouched.
            "unchanged": not ok
            or name == "recreateWhileDeactivated",
            "loaded_match": True,
            "recent_slot_in_slot_hashes": True,
            "deactivation_in_slot_hashes": True,
            "rejected": None if ok else "invalid index",
            "payer_lamports_delta": 0,
            "table_lamports_after": 0}
            for name, ok, kind in zip(names, oks, kinds,
                                      strict=True)]
        leg = {
            "all_agree": True,
            "program_id": test_validator.ALT_PROGRAM_ID,
            "steps": steps,
            "deactivation_in_hashes_before_cooldown_v0":
                True,
            "cooldown_wait": {
                "deactivation_in_slot_hashes_after_wait":
                    False},
            "deactivation_slot": 100,
            "close_execution_slot": 700,
            "table_lamports_before_close": 721000,
            "close_fee": 5000,
            "authority_lamports_delta_on_close": 716000,
            "final_table_lamports": 0,
            "final_table_data_len": None,
            "src_amount_final": 650000,
            "dst_amount_final": 350000}
        self.assertTrue(
            test_validator
            ._v0_lookup_deactivate_close_leg_ok(leg))
        # A v0 transfer refused during the cooldown (or
        # landing after it), a re-create refused while
        # deactivated, a close inside the cooldown, or a
        # rent shortfall each fail the gate: those are the
        # sampled behaviors, not assumptions.
        for index, key, value in (
                (8, "actual_ok", False),
                (9, "actual_ok", True),
                (9, "rejected", None),
                (6, "actual_ok", False),
                (12, "payer_lamports_delta", -5000)):
            broken = [dict(step) for step in steps]
            broken[index][key] = value
            self.assertFalse(
                test_validator
                ._v0_lookup_deactivate_close_leg_ok(
                    dict(leg, steps=broken)),
                (index, key))
        for key, value in (
                ("authority_lamports_delta_on_close",
                 715999),
                ("close_execution_slot", 400),
                ("final_table_lamports", 721000),
                ("src_amount_final", 600000)):
            self.assertFalse(
                test_validator
                ._v0_lookup_deactivate_close_leg_ok(
                    dict(leg, **{key: value})), key)



@unittest.skipUnless(
    os.environ.get("MERIDIAN_TEST_VALIDATOR") == "1",
    "integration: set MERIDIAN_TEST_VALIDATOR=1 with Agave installed")
class TestValidatorIntegrationTest(unittest.TestCase):
    def test_deploy_execute_receipt(self):
        out = test_validator.run()
        self.assertEqual(out["level"], "test-validator", out)
        self.assertTrue(out["receipt"]["elf_hash_matches"], out)
        self.assertTrue(
            out["receipt"]["authority_is_deployer"], out)
        self.assertEqual(
            [s["err"] for s in out["steps"][:3]], [None] * 3)
        self.assertIsNotNone(out["steps"][3]["err"])
        self.assertEqual(out["channel"]["spent"], 400_000)
        self.assertEqual(out["channel"]["open"], 1)
        life = out["lifecycle"]
        self.assertEqual([s["err"] for s in life["steps"]],
                         [None] * len(life["steps"]))
        self.assertTrue(life["receipt_stale_after_upgrade"])
        self.assertTrue(life["receipt_stale_after_rotation"])
        self.assertTrue(life["immutable_at_end"])
        self.assertTrue(life["upgrade_after_immutable_rejected"])
        self.assertTrue(
            life["elf_unchanged_after_rejected_upgrade"])
        self.assertEqual(
            life["receipt_verdict_sequence"],
            ["fresh", "stale", "fresh", "stale", "fresh"])
        self.assertIsNone(life["final_receipt_authority"])
        self.assertTrue(life["refusals_all_rejected"])
        self.assertTrue(life["unchanged_after_refusals"])
        self.assertTrue(life["receipt_fresh_after_refusals"])
        loader = life["loader_completion"]
        self.assertTrue(loader["extend_grew_space"])
        self.assertEqual(
            loader["programdata_lamports_after_close"], 0)
        self.assertEqual(loader["buffer_lamports_after_close"], 0)
        self.assertIsNotNone(
            loader["close_buffer_wrong_authority"]["err"])
        settle = life["tx_evidence"]["settle"]
        self.assertTrue(settle["available"])
        self.assertGreater(settle["compute_units"], 0)
        self.assertGreater(settle["fee"], 0)
        memo = out["memo"]
        self.assertTrue(memo["fixture_matches_pin"], memo)
        self.assertEqual(memo["sbpf_version"], 0)
        self.assertFalse(memo["loader_deploy_attempted"])
        self.assertTrue(memo["all_agree"], memo["cases"])
        self.assertEqual(len(memo["cases"]), 8)
        self.assertEqual(memo["tie_verdict"], "match")
        self.assertEqual(memo["receipt_verdict"], "fresh")
        self.assertEqual(
            memo["readback"]["bytecode_sha256"],
            memo_bridge.MEMO_ELF_SHA256)
        self.assertIsNone(
            memo["readback"]["upgrade_authority"])
        token = out["token"]
        self.assertTrue(token["fixture_matches_pin"], token)
        self.assertEqual(token["sbpf_version"], 0)
        self.assertFalse(token["loader_deploy_attempted"])
        self.assertTrue(token["all_agree"], token["cases"])
        self.assertEqual(len(token["cases"]), 25)
        self.assertTrue(all(c["state_match"]
                            for c in token["cases"]))
        self.assertEqual(token["tie_verdict"], "match")
        self.assertEqual(token["receipt_verdict"], "fresh")
        self.assertEqual(token["readback"]["bytecode_sha256"],
                         test_validator.TOKEN_ELF_SHA256)
        self.assertIsNone(token["readback"]["upgrade_authority"])
        self.assertTrue(token["dst_closed"])
        self.assertEqual(token["final_mint"]["supply"], 1_000_000)
        self.assertEqual(token["final_src"]["amount"], 1_000_000)
        ata = out["associated_token"]
        self.assertTrue(ata["fixture_matches_pin"], ata)
        self.assertEqual(ata["sbpf_version"], 0)
        self.assertFalse(ata["loader_deploy_attempted"])
        self.assertTrue(ata["all_agree"], ata["cases"])
        self.assertEqual(
            [c["label"] for c in ata["cases"]],
            ["create", "create-again", "create-idempotent"])
        self.assertIsNotNone(ata["cases"][1]["err"])
        self.assertEqual(ata["tie_verdict"], "match")
        self.assertEqual(ata["receipt_verdict"], "fresh")
        self.assertEqual(ata["readback"]["bytecode_sha256"],
                         test_validator.ATA_ELF_SHA256)
        self.assertIsNone(ata["readback"]["upgrade_authority"])
        self.assertEqual(ata["cpi_max_depth"], 2)
        self.assertEqual(
            set(ata["cpi_inner_program_ids"]),
            {behavior.TOKEN_PROGRAM_ID,
             test_validator.SYSTEM_PROGRAM})
        self.assertEqual(len(ata["return_data"]), 1)
        self.assertEqual(ata["return_data"][0]["program_id"],
                         behavior.TOKEN_PROGRAM_ID)
        self.assertEqual(ata["account_owner"],
                         behavior.TOKEN_PROGRAM_ID)
        self.assertEqual(ata["account_data_len"],
                         behavior.ACCOUNT_LEN)
        self.assertEqual(ata["decoded"]["amount"], 0)
        self.assertEqual(ata["decoded"]["state"], 1)
        self.assertTrue(
            ata["unchanged_after_refusal_and_idempotent"])
        token_2022 = out["token_2022"]
        self.assertTrue(
            test_validator._token_leg_ok(token_2022), token_2022)
        self.assertEqual(token_2022["program_id"],
                         behavior.TOKEN_2022_PROGRAM_ID)
        self.assertEqual(token_2022["elf_bytes"], 1382016)
        self.assertEqual(token_2022["sbpf_version"], 0)
        self.assertFalse(token_2022["loader_deploy_attempted"])
        self.assertEqual(
            token_2022["readback"]["bytecode_sha256"],
            test_validator.TOKEN_2022_ELF_SHA256)
        # Local preload authority read is none; mainnet has a
        # live authority (the note must say so).
        self.assertIsNone(
            token_2022["readback"]["upgrade_authority"])
        self.assertIn("live upgrade authority",
                      token_2022["note"])
        self.assertEqual(token_2022["final_mint"]["supply"],
                         1_000_000)
        self.assertEqual(token_2022["final_src"]["amount"],
                         1_000_000)
        extension = token_2022["extension"]
        self.assertTrue(extension["all_agree"], extension)
        self.assertEqual(len(extension["cases"]), 7)
        self.assertTrue(all(
            c["state_match"] for c in extension["cases"]))
        self.assertEqual(
            [c["actual_ok"] for c in extension["cases"]],
            [True, True, False, False, True, False, True])
        self.assertTrue(extension["mint_closed"])
        self.assertGreater(
            extension["mint_lamports_before_close"], 0)
        self.assertEqual(
            extension["destination_lamports_delta"],
            extension["mint_lamports_before_close"])
        ata_2022 = out["associated_token_2022"]
        self.assertTrue(test_validator._ata_leg_ok(
            ata_2022, behavior.TOKEN_2022_PROGRAM_ID), ata_2022)
        self.assertEqual(
            set(ata_2022["cpi_inner_program_ids"]),
            {behavior.TOKEN_2022_PROGRAM_ID,
             test_validator.SYSTEM_PROGRAM})
        self.assertEqual(
            ata_2022["return_data"][0]["program_id"],
            behavior.TOKEN_2022_PROGRAM_ID)
        self.assertEqual(ata_2022["account_owner"],
                         behavior.TOKEN_2022_PROGRAM_ID)
        # 170, not 165: ATA initializes ImmutableOwner on
        # Token-2022 accounts even for an extension-free mint.
        self.assertEqual(ata_2022["account_data_len"],
                         behavior.ACCOUNT_LEN + 5)
        self.assertEqual(
            ata_2022["account_extension_tail_hex"],
            "0207000000")
        self.assertTrue(ata_2022["account_bytes_match"])
        self.assertNotEqual(ata_2022["ata_address"],
                            ata["ata_address"])
        lookup = out["address_lookup_table"]
        self.assertTrue(
            test_validator._lookup_table_leg_ok(lookup),
            lookup)
        self.assertEqual(
            lookup["program_id"],
            test_validator.LOOKUP_TABLE_PROGRAM_ID)
        self.assertEqual(lookup["elf_bytes"], 170144)
        self.assertEqual(lookup["sbpf_version"], 0)
        self.assertFalse(lookup["loader_deploy_attempted"])
        self.assertEqual(
            lookup["readback"]["bytecode_sha256"],
            test_validator.LOOKUP_TABLE_ELF_SHA256)
        self.assertIsNone(
            lookup["readback"]["upgrade_authority"])
        self.assertEqual(len(lookup["cases"]), 27)
        self.assertTrue(all(
            c["agree"] and c["state_match"]
            and c["lamports_match"] and c["owner_match"]
            and c["cpi_match"]
            and c["evidence"]["available"]
            and c["evidence"]["compute_units"] > 0
            for c in lookup["cases"]), lookup["cases"])
        self.assertEqual(
            [c["actual_ok"] for c in lookup["cases"]],
            [c["expect_ok"] for c in lookup["cases"]])
        self.assertEqual(
            lookup["table_a"]["owner"],
            test_validator.LOOKUP_TABLE_PROGRAM_ID)
        self.assertEqual(
            lookup["table_a"]["decoded"]["addresses"],
            [lookup["addresses"][name]
             for name in ("x", "y", "x")])
        self.assertIsNone(
            lookup["table_b"]["decoded"]["authority"])
        self.assertEqual(
            lookup["table_b"]["decoded"]["addresses"],
            [lookup["addresses"][name]
             for name in ("x", "y")])

        lookup = out["address_lookup_table_close_cap"]
        self.assertTrue(
            test_validator._lookup_table_close_cap_leg_ok(
                lookup), lookup)
        self.assertTrue(lookup["setup_at_run_start"], lookup)
        self.assertEqual(len(lookup["cases"]), 22)
        self.assertTrue(all(
            c["agree"] and c["state_match"]
            and c["lamports_match"] and c["owner_match"]
            and c["cpi_match"]
            and c["evidence"]["available"]
            and c["evidence"]["compute_units"] > 0
            for c in lookup["cases"]), lookup["cases"])
        self.assertEqual(
            [c["actual_ok"] for c in lookup["cases"]],
            [c["expect_ok"] for c in lookup["cases"]])
        self.assertEqual(
            len(lookup["cap_table"]["decoded"]["addresses"]),
            256)
        self.assertEqual(
            lookup["cap_table"]["decoded"]["addresses"],
            lookup["cap_addresses_expected"])
        self.assertEqual(lookup["cap_table"]["data_len"],
                         56 + 32 * 256)
        self.assertIsNone(
            lookup["cooldown_table"]["decoded"])
        self.assertEqual(
            lookup["cooldown_table"]["lamports"], 0)
        self.assertEqual(
            lookup["recipient_lamports_delta"],
            lookup["table_lamports_before_close"])
        self.assertGreater(
            lookup["table_lamports_before_close"], 0)
        self.assertFalse(
            lookup["cooldown_wait"]
            ["deactivation_in_slot_hashes_after_wait"])
        self.assertGreaterEqual(
            lookup["cooldown_wait"]["waited_seconds"], 0)

        lookup = out["v0_lookup_table"]
        self.assertTrue(
            test_validator._v0_lookup_leg_ok(lookup), lookup)
        self.assertEqual(lookup["table_owner"],
                         test_validator.ALT_PROGRAM_ID)
        self.assertEqual(
            [s["err"] is None for s in lookup["steps"]],
            [True, False, True, True, True, False])
        self.assertEqual(lookup["created"]["addresses"], [])
        self.assertEqual(lookup["extended"]["addresses"],
                         lookup["expected_addresses"])
        self.assertIsNone(lookup["frozen"]["authority"])
        self.assertTrue(lookup["frozen"]["active"])
        self.assertEqual(lookup["src_amount_before"],
                         lookup["minted"])
        self.assertEqual(lookup["dst_amount_after"],
                         lookup["moved"])
        self.assertEqual(lookup["v0_version"], 0)
        self.assertEqual(
            lookup["loaded_addresses"]["writable"],
            [lookup["src"], lookup["dst"]])
        self.assertEqual(
            lookup["loaded_addresses"]["readonly"],
            [lookup["mint"]])
        self.assertTrue(lookup["out_of_range_rejected"])
        self.assertTrue(lookup["unchanged_after_out_of_range"])

        lookup = out["v0_lookup_table_deactivate_close"]
        self.assertTrue(
            test_validator
            ._v0_lookup_deactivate_close_leg_ok(lookup),
            lookup)
        self.assertTrue(lookup["setup_at_run_start"], lookup)
        self.assertEqual(
            [s["actual_ok"] for s in lookup["steps"]],
            [True, True, True, False, True, False, True,
             False, True, False, False, True, False])
        self.assertTrue(all(
            s["agree"] and s["state_match"]
            and s["lamports_match"] and s["owner_match"]
            for s in lookup["steps"]), lookup["steps"])
        self.assertEqual(
            lookup["authority_lamports_delta_on_close"],
            lookup["table_lamports_before_close"]
            - lookup["close_fee"])
        self.assertGreater(
            lookup["table_lamports_before_close"], 0)
        self.assertEqual(lookup["final_table_lamports"], 0)
        self.assertIsNone(lookup["final_table_data_len"])


if __name__ == "__main__":
    unittest.main()
