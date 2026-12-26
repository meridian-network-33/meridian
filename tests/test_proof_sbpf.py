"""sBPF interpreter: v0 relocations, region memory, calls.

Offline. Fixtures are hand-assembled ELFs (sbpf.make_elf,
validator.build_elf / counter_program); the deployed Memo ELF
run is proof/memo_bridge.py --write, checked in as a receipt.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "proof"))

import sbpf  # noqa: E402
import validator  # noqa: E402

E = sbpf.encode


def run_text_program(insns, input_data=b""):
    return sbpf.run_program(sbpf.make_elf(b"".join(insns)),
                            input_data)


class ParseAndLoad(unittest.TestCase):
    def test_parse_elf_backward_compatible_plus_details(self):
        elf = validator.counter_program()
        parsed = sbpf.parse_elf(elf)
        self.assertIn(".text", parsed["sections"])
        self.assertTrue(all(isinstance(s, str)
                            for s in parsed["sections"]))
        details = {s["name"]: s
                   for s in parsed["section_details"]}
        self.assertEqual(details[".text"]["offset"],
                         parsed["text_offset"])
        self.assertEqual(parsed["entry"], parsed["text_offset"])
        names = {s["name"] for s in parsed["dynsym"]}
        self.assertIn("sol_log_", names)
        self.assertTrue(parsed["relocations"])
        self.assertTrue(all(r["type"] == 10
                            for r in parsed["relocations"]))

    def test_load_program_binds_syscalls(self):
        loaded = sbpf.load_program(validator.counter_program())
        self.assertEqual(set(loaded["syscalls"].values()),
                         {"sol_log_", "sol_log_64_",
                          "sol_set_return_data"})
        self.assertEqual(loaded["unresolved_relocations"], [])
        self.assertEqual(loaded["entry_pc"], 0)
        self.assertGreater(loaded["instructions_counted"], 0)

    def test_counter_program_runs_in_regions(self):
        buf = validator.serialize_input(bytes(32), [{
            "key": bytes([1]) * 32, "owner": bytes(32),
            "lamports": 1_000_000,
            "data": (41).to_bytes(8, "little"),
            "is_signer": True, "is_writable": True,
            "executable": False, "rent_epoch": 0}], b"")
        out = sbpf.run_program(validator.counter_program(), buf)
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["logs"][0], "counter incremented")
        self.assertEqual(out["return_data"],
                         (42).to_bytes(8, "little"))
        self.assertGreater(out["visited_count"], 10)
        self.assertEqual(out["level"],
                         "sbpf-interpreter-v0-regions")


class RegionMemory(unittest.TestCase):
    def test_unmapped_read_is_named_fault(self):
        out = run_text_program([
            E(0x18, 1, 0, 0, 0), E(0, 0, 0, 0, 5),  # r1 = 5<<32
            E(0x79, 0, 1, 0), E(0x95)])
        self.assertFalse(out["ok"])
        self.assertEqual(out["halt"], "fault")
        self.assertTrue(out["fault"].startswith(
            "fault:unmapped-read:"), out["fault"])

    def test_bytecode_write_is_ro_fault(self):
        out = run_text_program([
            E(0x18, 1, 0, 0, 0), E(0, 0, 0, 0, 1),  # r1 = base
            E(0xB7, 0, 0, 0, 7),
            E(0x7B, 1, 0, 0), E(0x95)])
        self.assertTrue(out["fault"].startswith(
            "fault:ro-write:bytecode:"), out["fault"])

    def test_heap_write_read_roundtrip(self):
        out = run_text_program([
            E(0x18, 1, 0, 0, 0), E(0, 0, 0, 0, 3),  # heap base
            E(0xB7, 2, 0, 0, 99),
            E(0x7B, 1, 2, 16),
            E(0x79, 0, 1, 16),
            E(0x95)])
        self.assertTrue(out["ok"] is False)  # r0 = 99, not 0
        self.assertEqual(out["r0"], 99)
        self.assertEqual(out["halt"], "exit")

    def test_input_mapped_at_input_base(self):
        out = run_text_program([
            E(0x71, 0, 1, 0),  # r0 = input[0]
            E(0x95)], input_data=b"\x2a")
        self.assertEqual(out["r0"], 42)


class Calls(unittest.TestCase):
    def test_internal_call_return_restores_callee_saved(self):
        out = run_text_program([
            E(0xB7, 6, 0, 0, 7),    # r6 = 7
            E(0x85, 0, 0, 0, 1),    # call pc3
            E(0x95),                # exit
            E(0xB7, 6, 0, 0, 9),    # r6 = 9 (callee)
            E(0xB7, 0, 0, 0, 42),
            E(0x95)])               # return
        self.assertEqual(out["r0"], 42)
        self.assertEqual(out["regs"][6], 7)
        self.assertEqual(out["halt"], "exit")

    def test_callx_register_in_imm(self):
        # make_elf text at file offset 64; target pc4.
        target = sbpf.PROGRAM_BASE + 64 + 4 * 8
        out = run_text_program([
            E(0x18, 1, 0, 0, target & 0xFFFFFFFF),
            E(0, 0, 0, 0, target >> 32),
            E(0x8D, 0, 0, 0, 1),    # callx r1
            E(0x95),
            E(0xB7, 0, 0, 0, 5),
            E(0x95)])
        self.assertEqual(out["r0"], 5)
        self.assertEqual(out["halt"], "exit")

    def test_branch_outcomes_recorded(self):
        insns = [E(0x71, 0, 1, 0),        # r0 = input[0]
                 E(0x15, 0, 0, 1, 0),     # jeq r0, 0 -> pc3
                 E(0xB7, 0, 0, 0, 1),
                 E(0x95)]
        taken = run_text_program(insns, b"\0")
        not_taken = run_text_program(insns, b"\1")
        self.assertEqual(taken["branch_outcomes"], {1: [True]})
        self.assertEqual(not_taken["branch_outcomes"],
                         {1: [False]})
        self.assertEqual(taken["r0"], 0)
        self.assertEqual(not_taken["r0"], 1)


class Syscalls(unittest.TestCase):
    def test_sol_log_via_relocation(self):
        a = validator.Asm()
        a.lddw_rodata(1, 0)
        a.emit(0xB7, 2, 0, 0, 5)
        a.call("sol_log_")
        a.emit(0xB7, 0, 0, 0, 0)
        a.emit(0x95)
        out = sbpf.run_program(a.build(b"hello"), b"")
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["logs"], ["hello"])
        self.assertEqual(out["syscalls"], {"sol_log_": 1})

    def test_unknown_syscall_is_named_fault_not_stub(self):
        a = validator.Asm()
        a.call("sol_invoke_signed_rust")
        a.emit(0x95)
        out = sbpf.run_program(a.build(), b"")
        self.assertFalse(out["ok"])
        self.assertEqual(
            out["fault"],
            "fault:unknown-syscall:sol_invoke_signed_rust")

    def test_abort_is_named_outcome(self):
        a = validator.Asm()
        a.call("abort")
        a.emit(0x95)
        out = sbpf.run_program(a.build(), b"")
        self.assertEqual(out["halt"], "abort")
        self.assertEqual(out["fault"], "abort")

    def test_memset_memcmp(self):
        a = validator.Asm()
        # r1 = heap, memset(heap, 0x41, 4), memcmp(heap, heap, 4)
        a.emit(0x18, 1)
        a.emit(0, 0, 0, 0, 3)
        a.emit(0xBF, 6, 1)
        a.emit(0xB7, 2, 0, 0, 0x41)
        a.emit(0xB7, 3, 0, 0, 4)
        a.call("sol_memset_")
        a.emit(0xBF, 1, 6)
        a.emit(0xBF, 2, 6)
        a.emit(0xB7, 3, 0, 0, 4)
        a.call("sol_memcmp_")
        a.emit(0x95)
        out = sbpf.run_program(a.build(), b"")
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["r0"], 0)


class Arithmetic(unittest.TestCase):
    def test_div_mod_and_by_zero(self):
        out = run_text_program([
            E(0xB7, 0, 0, 0, 17),
            E(0x37, 0, 0, 0, 5),    # r0 /= 5 -> 3
            E(0xB7, 1, 0, 0, 17),
            E(0x97, 1, 0, 0, 5),    # r1 %= 5 -> 2
            E(0x0F, 0, 1),          # r0 += r1 -> 5
            E(0x95)])
        self.assertEqual(out["r0"], 5)
        out = run_text_program([
            E(0xB7, 0, 0, 0, 17),
            E(0x37, 0, 0, 0, 0),    # div by zero -> 0
            E(0xB7, 1, 0, 0, 17),
            E(0x97, 1, 0, 0, 0),    # mod by zero -> dividend
            E(0x0F, 0, 1),
            E(0x95)])
        self.assertEqual(out["r0"], 17)

    def test_alu32_truncates_and_endian(self):
        out = run_text_program([
            E(0xB7, 0, 0, 0, -1),   # r0 = 0xffff...f (sign ext)
            E(0xB4, 0, 0, 0, 0),    # mov32 r0, 0
            E(0x04, 0, 0, 0, -1),   # add32 r0, -1 -> 0xffffffff
            E(0x95)])
        self.assertEqual(out["r0"], 0xFFFFFFFF)
        out = run_text_program([
            E(0x18, 0, 0, 0, 0x04030201),
            E(0, 0, 0, 0, 0),
            E(0xDC, 0, 0, 0, 32),   # be32
            E(0x95)])
        self.assertEqual(out["r0"], 0x01020304)
        out = run_text_program([
            E(0x18, 0, 0, 0, 0x04030201),
            E(0, 0, 0, 0, 0),
            E(0xD4, 0, 0, 0, 16),   # le16 truncates
            E(0x95)])
        self.assertEqual(out["r0"], 0x0201)


class LegacyFlatPath(unittest.TestCase):
    def test_run_text_labelled_flat_stubbed(self):
        text = E(0x85, 0, 0, 0, 1234) + E(0x95)
        out = sbpf.run_text(text)
        self.assertEqual(out["level"],
                         "sbpf-interpreter-flat-stubbed")
        self.assertEqual(out["syscalls"], [1234])
        self.assertEqual(out["r0"], 0)


if __name__ == "__main__":
    unittest.main()
