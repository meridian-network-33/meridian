"""sBPF ELF interpreter: execute real instruction bytes, honestly.

Two levels, labelled on every outcome:

  run_program  the v0 program path. ELF64 parse with section
               details, dynamic symbols and relocations; the
               relocation pass binds R_BPF_64_RELATIVE pointers
               and R_BPF_64_32 syscall / defined-symbol call
               sites; execution starts at the entrypoint symbol
               (or e_entry) with region memory matching the
               runtime map (bytecode+rodata read-only at
               0x100000000, stack at 0x200000000 with gapped
               4 KiB frames, 32 KiB heap at 0x300000000, input
               at 0x400000000), internal call/return with
               callee-saved r6-r9 and r10 restored, callx, and
               real semantics for the log / memory / return-data
               syscalls named in _SYSCALLS. Memory faults are
               named outcomes, never modulo wrap. An unknown
               syscall is a named fault, never a stubbed 0.
  run_text     the legacy flat path, kept for existing callers
               (bridge.py, cubench.py, validator.py fallback):
               flat modulo memory, every call recorded as a
               syscall stub returning 0. Its outcomes say so.

Level NOT reached by either: no validator, no CPI, no CU
metering matching the runtime, stack-gap accesses are not
faulted, heap is a plain 32 KiB region (no allocator checks),
and only the syscalls in _SYSCALLS are performed. A program
that runs here has run its arithmetic, control flow, memory
accesses and those syscalls against the region map. It has
not run on Solana. Receipts must say exactly that.
"""
import struct

MASK = (1 << 64) - 1
PROGRAM_BASE = 0x100000000
STACK_BASE = 0x200000000
HEAP_BASE = 0x300000000
INPUT_BASE = 0x400000000
STACK_FRAME = 4096
STACK_GAP = 4096
HEAP_SIZE = 32 * 1024
MAX_CALL_DEPTH = 64

# Syscalls run_program performs. Anything else reached is a
# named fault (fault:unknown-syscall:<name>), not a stub.
_SYSCALLS = frozenset({
    "abort", "sol_log_", "sol_log_64_", "sol_log_pubkey",
    "sol_memcpy_", "sol_memmove_", "sol_memset_", "sol_memcmp_",
    "sol_set_return_data", "sol_get_return_data",
})

_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def _b58encode(raw):
    n = int.from_bytes(raw, "big")
    out = ""
    while n:
        n, r = divmod(n, 58)
        out = _B58[r] + out
    return "1" * (len(raw) - len(raw.lstrip(b"\0"))) + out


def murmur3_32(data, seed=0):
    """Syscall symbol hash the runtime registers names under
    (same algorithm as validator.murmur3_32; duplicated here
    because validator imports this module)."""
    h, c1, c2 = seed, 0xCC9E2D51, 0x1B873593
    body = len(data) // 4 * 4
    for i in range(0, body, 4):
        k, = struct.unpack_from("<I", data, i)
        k = (k * c1) & 0xFFFFFFFF
        k = ((k << 15) | (k >> 17)) & 0xFFFFFFFF
        k = (k * c2) & 0xFFFFFFFF
        h ^= k
        h = ((h << 13) | (h >> 19)) & 0xFFFFFFFF
        h = (h * 5 + 0xE6546B64) & 0xFFFFFFFF
    k = 0
    tail = data[body:]
    if len(tail) >= 3:
        k ^= tail[2] << 16
    if len(tail) >= 2:
        k ^= tail[1] << 8
    if len(tail) >= 1:
        k ^= tail[0]
        k = (k * c1) & 0xFFFFFFFF
        k = ((k << 15) | (k >> 17)) & 0xFFFFFFFF
        k = (k * c2) & 0xFFFFFFFF
        h ^= k
    h ^= len(data)
    h ^= h >> 16
    h = (h * 0x85EBCA6B) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0xC2B2AE35) & 0xFFFFFFFF
    h ^= h >> 16
    return h


_SYSCALL_HASHES = {murmur3_32(name.encode()): name
                   for name in _SYSCALLS}


def _cstr(data, off):
    if not 0 <= off < len(data):
        return ""
    end = data.find(b"\0", off)
    return data[off:end if end >= 0 else len(data)].decode(
        "utf-8", "replace")


def parse_elf(data):
    """Parse ELF64 LE. Backward compatible keys (sections as a
    list of names, text, text_len) plus section_details, entry
    (e_entry), e_flags, dynsym and relocations."""
    if len(data) < 64 or data[:4] != b"\x7fELF" or data[4] != 2:
        raise ValueError("not ELF64")
    e_entry, = struct.unpack_from("<Q", data, 0x18)
    e_shoff, = struct.unpack_from("<Q", data, 0x28)
    e_flags, = struct.unpack_from("<I", data, 0x30)
    e_shentsize, e_shnum, e_shstrndx = struct.unpack_from(
        "<HHH", data, 0x3A)
    details = []
    for i in range(e_shnum):
        off = e_shoff + i * e_shentsize
        if off + 64 > len(data):
            break
        name_off, typ = struct.unpack_from("<II", data, off)
        flags, addr, offset, size = struct.unpack_from(
            "<QQQQ", data, off + 8)
        link, info = struct.unpack_from("<II", data, off + 40)
        details.append({"name_off": name_off, "type": typ,
                        "flags": flags, "addr": addr,
                        "offset": offset, "size": size,
                        "link": link, "info": info, "name": "?"})
    if 0 <= e_shstrndx < len(details):
        s = details[e_shstrndx]
        strs = data[s["offset"]:s["offset"] + s["size"]]
        for sec in details:
            sec["name"] = _cstr(strs, sec["name_off"]) or "?"
    by_name = {}
    for sec in details:
        by_name.setdefault(sec["name"], sec)
    text_sec = by_name.get(".text")
    if text_sec is None or not text_sec["size"]:
        cand = max((s for s in details if s["type"] == 1),
                   key=lambda s: s["size"], default=None)
        text_sec = cand
    text = b""
    text_offset = text_addr = 0
    if text_sec is not None:
        text_offset = text_sec["offset"]
        text_addr = text_sec["addr"]
        text = data[text_offset:text_offset + text_sec["size"]]
    dynsym = []
    ds = by_name.get(".dynsym")
    if ds is not None:
        str_sec = details[ds["link"]] \
            if 0 <= ds["link"] < len(details) else None
        strs = data[str_sec["offset"]:
                    str_sec["offset"] + str_sec["size"]] \
            if str_sec else b""
        for off in range(ds["offset"], ds["offset"] + ds["size"],
                         24):
            if off + 24 > len(data):
                break
            name_off, info, _other, shndx, value, size = \
                struct.unpack_from("<IBBHQQ", data, off)
            dynsym.append({"name": _cstr(strs, name_off),
                           "info": info, "shndx": shndx,
                           "value": value, "size": size})
    relocations = []
    rel = by_name.get(".rel.dyn")
    if rel is not None:
        for off in range(rel["offset"],
                         rel["offset"] + rel["size"], 16):
            if off + 16 > len(data):
                break
            r_offset, r_info = struct.unpack_from("<QQ", data, off)
            sym = r_info >> 32
            relocations.append({
                "offset": r_offset, "type": r_info & 0xFFFFFFFF,
                "symbol_index": sym,
                "symbol": (dynsym[sym]["name"]
                           if sym < len(dynsym) else None)})
    return {"sections": [s["name"] for s in details],
            "section_details": details,
            "text": text, "text_len": len(text),
            "text_offset": text_offset, "text_addr": text_addr,
            "entry": e_entry, "e_flags": e_flags,
            "dynsym": dynsym, "relocations": relocations}


def instruction_starts(text):
    """Linear sweep: instruction start pcs, counting lddw's
    second slot as part of the lddw."""
    starts, pc, n = [], 0, len(text) // 8
    while pc < n:
        starts.append(pc)
        pc += 2 if text[pc * 8] == 0x18 else 1
    return starts


def branch_sites(text):
    """Conditional-jump pcs (class 0x05, code != 0, excluding
    call 0x85 and exit 0x95 which share the class bits)."""
    return {pc for pc in instruction_starts(text)
            if text[pc * 8] & 0x07 == 0x05
            and text[pc * 8] >> 4 != 0
            and text[pc * 8] not in (0x85, 0x95)}


def load_program(data):
    """Apply v0 relocations to a copy of the ELF image.

    Returns a loaded-program dict reusable across run_program
    calls: relocated image (mapped at PROGRAM_BASE, address =
    base + file offset), patched text, entry_pc, syscall table
    {pc: name}, relocation counts and anything unresolved
    (named, never silently dropped)."""
    parsed = parse_elf(data)
    image = bytearray(data)
    text_off = parsed["text_offset"]
    text_len = parsed["text_len"]
    dynsym = parsed["dynsym"]
    syscalls = {}
    applied = {"relative": 0, "syscall": 0, "defined_symbol": 0}
    unresolved = []
    for rel in parsed["relocations"]:
        off, typ = rel["offset"], rel["type"]
        sym = dynsym[rel["symbol_index"]] \
            if rel["symbol_index"] < len(dynsym) else None
        if typ == 8:  # R_BPF_64_RELATIVE
            if off + 8 > len(image):
                unresolved.append({**rel, "reason": "out of image"})
                continue
            if image[off] == 0x18:  # lddw imm64 += base
                lo, = struct.unpack_from("<I", image, off + 4)
                hi, = struct.unpack_from("<I", image, off + 12) \
                    if off + 16 <= len(image) else (0,)
                value = ((hi << 32) | lo) + PROGRAM_BASE
                struct.pack_into("<I", image, off + 4,
                                 value & 0xFFFFFFFF)
                if off + 16 <= len(image):
                    struct.pack_into("<I", image, off + 12,
                                     (value >> 32) & 0xFFFFFFFF)
            else:
                stored, = struct.unpack_from("<Q", image, off)
                # Data slots store offset<<32; the relocated
                # pointer is that offset rebased. A plain small
                # offset rebases the same way.
                base_off = stored >> 32 if stored >> 32 else stored
                struct.pack_into(
                    "<Q", image, off,
                    (base_off + PROGRAM_BASE) & MASK)
            applied["relative"] += 1
        elif typ == 10:  # R_BPF_64_32: call site binding
            pc = (off - text_off) // 8
            if sym is None or not sym["name"]:
                unresolved.append({**rel, "reason": "no symbol"})
            elif sym["shndx"] != 0:
                target_pc = (sym["value"] - text_off) // 8
                struct.pack_into("<i", image, off + 4,
                                 target_pc - pc - 1)
                applied["defined_symbol"] += 1
            else:
                syscalls[pc] = sym["name"]
                applied["syscall"] += 1
        elif typ == 1:  # R_BPF_64_64: lddw symbol address
            if sym is not None and off + 16 <= len(image):
                value = sym["value"] + PROGRAM_BASE
                struct.pack_into("<I", image, off + 4,
                                 value & 0xFFFFFFFF)
                struct.pack_into("<I", image, off + 12,
                                 (value >> 32) & 0xFFFFFFFF)
                applied["defined_symbol"] += 1
            else:
                unresolved.append({**rel, "reason": "no symbol"})
        else:
            unresolved.append({**rel,
                               "reason": f"type {typ} unhandled"})
    entry = parsed["entry"]
    for sym in dynsym:
        if sym["name"] == "entrypoint" and sym["shndx"] != 0:
            entry = sym["value"]
            break
    if text_off <= entry < text_off + text_len:
        entry_pc = (entry - text_off) // 8
    elif entry == 0:
        entry_pc = 0
    elif 0 <= entry < text_len:
        entry_pc = entry // 8
    else:
        entry_pc = 0
        unresolved.append({"offset": entry, "type": None,
                           "symbol": "entrypoint",
                           "reason": "entry outside .text; "
                                     "started at pc 0"})
    text = bytes(image[text_off:text_off + text_len])
    return {"parsed": parsed, "image": bytes(image), "text": text,
            "text_offset": text_off, "entry_pc": entry_pc,
            "syscalls": syscalls, "relocations_applied": applied,
            "unresolved_relocations": unresolved,
            "instructions_counted": len(instruction_starts(text)),
            "branch_sites": sorted(branch_sites(text))}


def _sx(v, bits):
    return v - (1 << bits) if v >> (bits - 1) else v


class _Fault(Exception):
    pass


class _Memory:
    """Region memory: (base, buffer, writable, name). Reads and
    writes must land wholly inside one region."""

    def __init__(self, image, input_data):
        self.regions = [
            (PROGRAM_BASE, bytearray(image), False, "bytecode"),
            (STACK_BASE, bytearray(
                STACK_FRAME + MAX_CALL_DEPTH
                * (STACK_FRAME + STACK_GAP)), True, "stack"),
            (HEAP_BASE, bytearray(HEAP_SIZE), True, "heap"),
            (INPUT_BASE, bytearray(input_data), True, "input"),
        ]

    def _find(self, addr, size):
        for base, buf, writable, name in self.regions:
            if base <= addr and addr + size <= base + len(buf):
                return base, buf, writable, name
        return None

    def read(self, addr, size):
        found = self._find(addr, size)
        if found is None:
            raise _Fault(f"fault:unmapped-read:{addr:#x}+{size}")
        base, buf, _w, _n = found
        return bytes(buf[addr - base:addr - base + size])

    def write(self, addr, data):
        found = self._find(addr, len(data))
        if found is None:
            raise _Fault(
                f"fault:unmapped-write:{addr:#x}+{len(data)}")
        base, buf, writable, name = found
        if not writable:
            raise _Fault(f"fault:ro-write:{name}:{addr:#x}")
        buf[addr - base:addr - base + len(data)] = data


def _alu(code, a, operand, wide):
    """ALU result before width truncation. Div/mod by zero keep
    the classic eBPF result (0 / dividend); shifts mask to the
    operand width; endian converts per imm width in operand."""
    bits = 64 if wide else 32
    mask = (1 << bits) - 1
    a &= mask
    operand &= mask
    if code == 0x0:
        return a + operand
    if code == 0x1:
        return a - operand
    if code == 0x2:
        return a * operand
    if code == 0x3:
        return a // operand if operand else 0
    if code == 0x4:
        return a | operand
    if code == 0x5:
        return a & operand
    if code == 0x6:
        return a << (operand & (bits - 1))
    if code == 0x7:
        return a >> (operand & (bits - 1))
    if code == 0x9:
        return a % operand if operand else a
    if code == 0xA:
        return a ^ operand
    if code == 0xB:
        return operand
    if code == 0xC:
        return _sx(a, bits) >> (operand & (bits - 1))
    raise _Fault(f"fault:unsupported-alu:{code:#x}")


def run_program(data, input_data=b"", max_steps=1000000,
                trace=False):
    """Execute a v0 ELF (bytes, or a load_program dict) with
    input_data mapped at INPUT_BASE, r1 = INPUT_BASE.

    Outcome: ok, r0, halt (exit/abort/fault/step-limit), fault
    (named or None), logs, return_data, steps, visited_pcs,
    visited_count, branch_outcomes {pc: [bool]}, branch
    both/visited counts, syscalls hit (name -> count), regs."""
    loaded = data if isinstance(data, dict) else load_program(data)
    text = loaded["text"]
    n = len(text) // 8
    mem = _Memory(loaded["image"], input_data)
    regs = [0] * 11
    regs[1] = INPUT_BASE
    regs[10] = STACK_BASE + STACK_FRAME
    pc = loaded["entry_pc"]
    steps = 0
    stack = []
    logs = []
    return_data = b""
    visited = set()
    trace_pcs = [] if trace else None
    branches = {}
    syscall_hits = {}
    halt, fault = "step-limit", None

    def syscall(name):
        nonlocal return_data
        syscall_hits[name] = syscall_hits.get(name, 0) + 1
        if name == "abort":
            raise _Fault("abort")
        if name not in _SYSCALLS:
            raise _Fault(f"fault:unknown-syscall:{name}")
        if name == "sol_log_":
            logs.append(mem.read(regs[1], regs[2]).decode(
                "utf-8", "replace"))
            regs[0] = 0
        elif name == "sol_log_64_":
            logs.append(", ".join(f"{regs[i]:#x}"
                                  for i in range(1, 6)))
            regs[0] = 0
        elif name == "sol_log_pubkey":
            logs.append(_b58encode(mem.read(regs[1], 32)))
            regs[0] = 0
        elif name in ("sol_memcpy_", "sol_memmove_"):
            mem.write(regs[1], mem.read(regs[2], regs[3]))
            regs[0] = regs[1]
        elif name == "sol_memset_":
            mem.write(regs[1], bytes([regs[2] & 0xFF]) * regs[3])
            regs[0] = regs[1]
        elif name == "sol_memcmp_":
            a = mem.read(regs[1], regs[3])
            b = mem.read(regs[2], regs[3])
            regs[0] = ((a > b) - (a < b)) & MASK
        elif name == "sol_set_return_data":
            return_data = mem.read(regs[1], regs[2])
            regs[0] = 0
        elif name == "sol_get_return_data":
            take = min(regs[2], len(return_data))
            mem.write(regs[1], return_data[:take])
            regs[0] = len(return_data)

    try:
        while steps < max_steps:
            if not 0 <= pc < n:
                raise _Fault(f"fault:pc-out-of-text:{pc}")
            op, regs_b, off, imm = struct.unpack_from(
                "<BBhi", text, pc * 8)
            dst, src = regs_b & 0xF, regs_b >> 4
            steps += 1
            visited.add(pc)
            if trace_pcs is not None:
                trace_pcs.append(pc)
            nxt = pc + 1
            cls, code = op & 0x07, op >> 4
            if op == 0x95:  # exit: return, or halt at depth 0
                if not stack:
                    halt = "exit"
                    break
                pc, saved = stack.pop()
                regs[6:10] = saved[:4]
                regs[10] = saved[4]
                continue
            elif op == 0x85:  # call imm
                name = loaded["syscalls"].get(pc)
                if name is None and imm & 0xFFFFFFFF \
                        in _SYSCALL_HASHES:
                    name = _SYSCALL_HASHES[imm & 0xFFFFFFFF]
                if name is not None:
                    syscall(name)
                else:
                    if len(stack) >= MAX_CALL_DEPTH:
                        raise _Fault("fault:call-depth")
                    stack.append((pc + 1, [*regs[6:10], regs[10]]))
                    regs[10] += STACK_FRAME + STACK_GAP
                    nxt = pc + 1 + imm
            elif op == 0x8D:  # callx: v0 register in imm
                reg = imm if 0 <= imm <= 10 else src
                target = regs[reg]
                if PROGRAM_BASE <= target < PROGRAM_BASE \
                        + len(loaded["image"]):
                    nxt = (target - PROGRAM_BASE
                           - loaded["text_offset"]) // 8
                elif 0 <= target < len(text):
                    nxt = target // 8
                else:
                    raise _Fault(
                        f"fault:callx-target:{target:#x}")
                if len(stack) >= MAX_CALL_DEPTH:
                    raise _Fault("fault:call-depth")
                stack.append((pc + 1, [*regs[6:10], regs[10]]))
                regs[10] += STACK_FRAME + STACK_GAP
            elif cls in (0x07, 0x04):  # ALU64 / ALU32
                wide = cls == 0x07
                if code == 0x8:  # neg
                    value = -regs[dst]
                elif code == 0xD:  # endian le (0xD4) / be (0xDC)
                    if imm not in (16, 32, 64):
                        raise _Fault(
                            f"fault:endian-width:{imm}")
                    raw = (regs[dst] & ((1 << imm) - 1)).to_bytes(
                        imm // 8, "little")
                    value = int.from_bytes(
                        raw, "little" if op == 0xD4 else "big")
                else:
                    operand = regs[src] if op & 0x08 else \
                        (imm & MASK if wide else imm & 0xFFFFFFFF)
                    value = _alu(code, regs[dst], operand, wide)
                regs[dst] = value & (MASK if wide else 0xFFFFFFFF)
            elif cls == 0x05:  # jumps
                operand = regs[src] if op & 0x08 else imm & MASK
                a = regs[dst]
                taken = {
                    0x0: True, 0x1: a == operand,
                    0x2: a > operand, 0x3: a >= operand,
                    0x4: a & operand != 0, 0x5: a != operand,
                    0x6: _sx(a, 64) > _sx(operand, 64),
                    0x7: _sx(a, 64) >= _sx(operand, 64),
                    0xA: a < operand, 0xB: a <= operand,
                    0xC: _sx(a, 64) < _sx(operand, 64),
                    0xD: _sx(a, 64) <= _sx(operand, 64),
                }.get(code)
                if taken is None:
                    raise _Fault(
                        f"fault:unsupported-jump:{op:#x}@{pc}")
                if code != 0:
                    branches.setdefault(pc, set()).add(taken)
                if taken:
                    nxt = pc + 1 + off
            elif cls in (0x01, 0x02, 0x03):  # ldx / st / stx
                size = {0x00: 4, 0x08: 2, 0x10: 1,
                        0x18: 8}.get(op & 0x18)
                if size is None:
                    raise _Fault(
                        f"fault:unsupported-mem:{op:#x}@{pc}")
                if cls == 0x01:
                    addr = (regs[src] + off) & MASK
                    regs[dst] = int.from_bytes(
                        mem.read(addr, size), "little")
                else:
                    addr = (regs[dst] + off) & MASK
                    val = imm if cls == 0x02 else regs[src]
                    mem.write(addr, (val & ((1 << (8 * size)) - 1))
                              .to_bytes(size, "little"))
            elif op == 0x18:  # lddw
                hi = struct.unpack_from(
                    "<i", text, (pc + 1) * 8 + 4)[0] \
                    if pc + 1 < n else 0
                regs[dst] = ((hi & 0xFFFFFFFF) << 32) \
                    | (imm & 0xFFFFFFFF)
                nxt = pc + 2
            else:
                raise _Fault(f"fault:unsupported-opcode:"
                             f"{op:#x}@{pc}")
            pc = nxt
    except _Fault as exc:
        fault = str(exc)
        halt = "abort" if fault == "abort" else "fault"
    both = sum(1 for seen in branches.values() if len(seen) == 2)
    return {
        "ok": halt == "exit" and regs[0] == 0,
        "r0": regs[0], "regs": regs, "halt": halt, "fault": fault,
        "logs": logs, "return_data": return_data,
        "steps": steps, "visited_pcs": sorted(visited),
        "visited_count": len(visited),
        "instructions_counted": loaded["instructions_counted"],
        "branch_outcomes": {pc: sorted(seen)
                            for pc, seen in sorted(
                                branches.items())},
        "branch_sites_total": len(loaded["branch_sites"]),
        "branch_sites_visited": len(branches),
        "branch_sites_both_outcomes": both,
        "syscalls": syscall_hits,
        "trace": trace_pcs,
        "entry_pc": loaded["entry_pc"],
        "level": "sbpf-interpreter-v0-regions",
        "not": ["validator", "CPI", "runtime CU metering",
                "stack-gap enforcement",
                "syscalls beyond log/mem/return-data/abort"],
    }


# --- legacy flat path (existing callers; labelled as such) ---------------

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


def run_text(text, memory=None, max_steps=100000, r1=0,
             return_memory=False):
    """Legacy flat execution: modulo memory, every call a
    recorded syscall stub returning 0, no internal calls, no
    relocations. Kept for bridge.py / cubench.py / validator.py
    fallback; new work uses run_program."""
    regs = [0] * 11
    regs[1] = r1
    regs[10] = 0x10000  # stack pointer convention, flat memory
    mem = bytearray(memory or bytes(0x20000))
    pc = steps = 0
    syscalls, trace = [], []
    done = lambda halt: _done(  # noqa: E731
        regs, steps, syscalls, trace, halt,
        mem if return_memory else None)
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
            return done("exit")
        if op == 0x85:  # call imm: syscall stub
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
                return done(f"unsupported alu {op:#x} at {pc}")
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
                return done(f"unsupported jump {op:#x} at {pc}")
            if taken:
                nxt = pc + 1 + off
        elif cls in (0x01, 0x02, 0x03):  # ldx / st / stx
            size = {0x00: 4, 0x08: 2, 0x10: 1, 0x18: 8}.get(op & 0x18)
            if size is None:
                return done(f"unsupported mem {op:#x} at {pc}")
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
            return done(f"unsupported opcode {op:#x} at {pc}")
        pc = nxt
    return done("step-limit" if steps >= max_steps
                else "fell-off-end")


def _done(regs, steps, syscalls, trace, halt, memory=None):
    out = {"r0": regs[0], "regs": regs, "steps": steps,
           "trace": trace,
           "syscalls": syscalls, "halt": halt,
           "ok": halt == "exit" and regs[0] == 0,
           "level": "sbpf-interpreter-flat-stubbed",
           "not": ["validator", "account serialization", "CPI",
                   "runtime CU metering", "internal calls",
                   "relocations", "syscall semantics"]}
    if memory is not None:
        out["memory"] = bytes(memory)
    return out


def run_elf(data, input_data=b"", **kw):
    """Run an ELF through run_program (region memory, real
    internal calls and the named syscalls)."""
    loaded = load_program(data)
    out = run_program(loaded, input_data, **kw)
    # Legacy level label for existing callers; mode is exact.
    out["interpreter_mode"] = out["level"]
    out["level"] = "sbpf-interpreter"
    out["sections"] = loaded["parsed"]["sections"]
    out["text_len"] = loaded["parsed"]["text_len"]
    out["relocations_applied"] = loaded["relocations_applied"]
    out["unresolved_relocations"] = \
        loaded["unresolved_relocations"]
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
