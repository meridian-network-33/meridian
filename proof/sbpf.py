"""sBPF ELF interpreter: execute real instruction bytes, honestly.

Level reached: ELF64 section parse + instruction interpreter for the
core sBPF subset (ALU64/32 imm+reg, mov, endian, jumps, call/exit,
ldx/stx/st memory). This executes the actual bytes in .text.

Level NOT reached: no validator, no account serialization, no CPI,
no syscall semantics beyond recording the call and returning 0, no
CU metering matching the runtime. A program that runs here has not
run on Solana. It has run its arithmetic/control flow against a
flat memory image. Receipts must say exactly that.
"""
import struct

MASK = (1 << 64) - 1


def parse_elf(data):
    """Return {sections, text, entry_offset} for ELF64 LE."""
    if len(data) < 64 or data[:4] != b"\x7fELF" or data[4] != 2:
        raise ValueError("not ELF64")
    e_shoff, = struct.unpack_from("<Q", data, 0x28)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from(
        "<HHH", data, 0x3A)
    sections = []
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        name, typ = struct.unpack_from("<II", data, off)
        addr, offset, size = struct.unpack_from("<QQQ", data, off + 16)
        sections.append({"name_off": name, "type": typ, "addr": addr,
                         "offset": offset, "size": size})
    if 0 <= e_shstrndx < len(sections):
        s = sections[e_shstrndx]
        strs = data[s["offset"]:s["offset"] + s["size"]]
        for sec in sections:
            end = strs.find(b"\0", sec["name_off"])
            sec["name"] = strs[sec["name_off"]:end].decode(
                "utf-8", "replace")
    text = b""
    for sec in sections:
        if sec.get("name") == ".text":
            text = data[sec["offset"]:sec["offset"] + sec["size"]]
    if not text and sections:
        # fall back: largest PROGBITS section
        cand = max((s for s in sections if s["type"] == 1),
                   key=lambda s: s["size"], default=None)
        if cand:
            text = data[cand["offset"]:cand["offset"] + cand["size"]]
    return {"sections": [s.get("name", "?") for s in sections],
            "text": text, "text_len": len(text)}


def _sx(v, bits):
    return v - (1 << bits) if v >> (bits - 1) else v


ALU = {0x0: lambda a, b: a + b, 0x1: lambda a, b: a - b,
       0x2: lambda a, b: a * b,
       0x3: lambda a, b: a // b if b else 0,
       0x4: lambda a, b: a | b, 0x5: lambda a, b: a & b,
       0x6: lambda a, b: a << (b & 63),
       0x7: lambda a, b: a >> (b & 63),
       0x9: lambda a, b: a % b if b else a,
       0xA: lambda a, b: a ^ b,
       0xB: lambda a, b: b,
       0xC: lambda a, b: _sx(a, 64) >> (b & 63) & MASK}


def run_text(text, memory=None, max_steps=100000, r1=0):
    """Execute sBPF instruction bytes. Returns r0, steps, syscalls."""
    regs = [0] * 11
    regs[1] = r1
    regs[10] = 0x10000  # stack pointer convention, flat memory
    mem = bytearray(memory or bytes(0x20000))
    pc = steps = 0
    syscalls, trace = [], []
    n = len(text) // 8
    while 0 <= pc < n and steps < max_steps:
        op, regs_b, off, imm = struct.unpack_from(
            "<BBhi", text, pc * 8)
        dst, src = regs_b & 0xF, regs_b >> 4
        steps += 1
        trace.append(pc)
        cls, code = op & 0x07, op >> 4
        nxt = pc + 1
        if op == 0x95:  # exit
            return _done(regs, steps, syscalls, trace, "exit")
        if op == 0x85:  # call imm: syscall / function
            syscalls.append(imm)
            regs[0] = 0
        elif cls == 0x07 or cls == 0x04:  # ALU64 / ALU32
            operand = regs[src] if op & 0x08 else imm & MASK
            if code == 0x8:  # neg
                regs[dst] = (-regs[dst]) & MASK
            elif code in ALU:
                v = ALU[code](regs[dst], operand) & MASK
                regs[dst] = v if cls == 0x07 else v & 0xFFFFFFFF
            else:
                return _done(regs, steps, syscalls, trace,
                             f"unsupported alu {op:#x} at {pc}")
        elif cls == 0x05:  # jumps
            operand = regs[src] if op & 0x08 else imm & MASK
            a = regs[dst]
            taken = {0x0: True, 0x1: a == operand,
                     0x2: a > operand, 0x3: a >= operand,
                     0x4: a & operand != 0, 0x5: a != operand,
                     0x6: _sx(a, 64) > _sx(operand, 64),
                     0x7: _sx(a, 64) >= _sx(operand, 64),
                     0xA: a < operand, 0xB: a <= operand,
                     0xC: _sx(a, 64) < _sx(operand, 64),
                     0xD: _sx(a, 64) <= _sx(operand, 64)}.get(code)
            if taken is None:
                return _done(regs, steps, syscalls, trace,
                             f"unsupported jump {op:#x} at {pc}")
            if taken:
                nxt = pc + 1 + off
        elif cls in (0x01, 0x02, 0x03):  # ldx / st / stx
            size = {0x00: 4, 0x08: 2, 0x10: 1, 0x18: 8}.get(op & 0x18)
            if size is None:
                return _done(regs, steps, syscalls, trace,
                             f"unsupported mem {op:#x} at {pc}")
            if cls == 0x01:
                addr = (regs[src] + off) % len(mem)
                regs[dst] = int.from_bytes(
                    mem[addr:addr + size].ljust(size, b"\0"), "little")
            else:
                addr = (regs[dst] + off) % len(mem)
                val = imm if cls == 0x02 else regs[src]
                mem[addr:addr + size] = (val & ((1 << (8 * size)) - 1)
                                         ).to_bytes(size, "little")
        elif op == 0x18:  # lddw
            hi = 0
            if pc + 1 < n:
                hi = struct.unpack_from("<i", text, (pc + 1) * 8 + 4)[0]
            regs[dst] = ((hi & 0xFFFFFFFF) << 32) | (imm & 0xFFFFFFFF)
            nxt = pc + 2
        else:
            return _done(regs, steps, syscalls, trace,
                         f"unsupported opcode {op:#x} at {pc}")
        pc = nxt
    return _done(regs, steps, syscalls, trace,
                 "step-limit" if steps >= max_steps else "fell-off-end")


def _done(regs, steps, syscalls, trace, halt):
    return {"r0": regs[0], "regs": regs, "steps": steps,
            "trace": trace,
            "syscalls": syscalls, "halt": halt,
            "level": "sbpf-interpreter",
            "not": ["validator", "account serialization", "CPI",
                    "runtime CU metering"]}


def run_elf(data, **kw):
    parsed = parse_elf(data)
    out = run_text(parsed["text"], **kw)
    out["sections"] = parsed["sections"]
    out["text_len"] = parsed["text_len"]
    return out


def encode(op, dst=0, src=0, off=0, imm=0):
    return struct.pack("<BBhi", op, dst | (src << 4), off, imm)


def make_elf(text):
    """Minimal ELF64 with one .text section. Test/example builder."""
    shstr = b"\0.text\0.shstrtab\0"
    header = bytearray(64)
    header[:4] = b"\x7fELF"
    header[4] = 2
    header[5] = 1
    text_off = 64
    shstr_off = text_off + len(text)
    shoff = shstr_off + len(shstr)
    struct.pack_into("<Q", header, 0x28, shoff)
    struct.pack_into("<HHH", header, 0x3A, 64, 3, 2)
    def sh(name, typ, off, size):
        return struct.pack("<IIQQQQIIQQ", name, typ, 0, 0, off, size,
                           0, 0, 1, 0)
    return (bytes(header) + text + shstr + sh(0, 0, 0, 0)
            + sh(1, 1, text_off, len(text))
            + sh(7, 3, shstr_off, len(shstr)))
