"""Validator-grade execution leg for the Proof seat. Original.

What runs here, in descending order of strength:

1. LiteSVM (the Solana runtime crates in-process, via the npm
   package of that name) executing a real sBPF ELF: account
   serialization by the runtime, syscall dispatch, CPI into the
   system program, compute-unit metering, log capture. This is
   the same execution a validator performs for one transaction,
   minus consensus, networking, and block production. It is not
   a validator and receipts say so.
2. If node or the litesvm package is absent: the local sBPF
   interpreter (proof/sbpf.py) over a serialized input buffer
   built by serialize_input() below. Arithmetic and account
   parsing execute; syscalls are recorded, not performed, and
   CPI does not happen. Labelled interpreter, never validator.

The example programs here are hand-assembled and wrapped in an
ELF the runtime loader accepts: ET_DYN / EM_BPF, .text + .rodata,
a .dynsym naming each syscall, and R_BPF_64_32 relocations
binding call sites to those names. That is the same shape a
compiled program ships, at toy scale. For a program actually
compiled from Rust with cargo-build-sbf and executed the same
way, see compiled_program.py. probe_toolchain() reports which
toolchain pieces are present on this machine.

Setup for leg 1: `npm install litesvm` in proof/ (or anywhere)
and point MERIDIAN_LITESVM_HOME at the directory containing
node_modules, or leave node_modules under proof/ or the repo
root where find_litesvm_home() looks.
"""
import base64
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import sbpf

HERE = Path(__file__).resolve().parent
PROGRAM_BASE = 0x100000000   # runtime mapping for program bytes
INPUT_BASE = 0x400000000     # runtime mapping for serialized input
MAX_PERMITTED_DATA_INCREASE = 1024 * 10
NON_DUP_MARKER = 0xFF
SYSTEM_PROGRAM = "11111111111111111111111111111111"


# --- toolchain probe ----------------------------------------------------

def _which(name, extra_dirs=()):
    found = shutil.which(name)
    if found:
        return found
    for d in extra_dirs:
        cand = Path(d) / name
        if cand.exists():
            return str(cand)
    return None


def _version(path, *args):
    if not path:
        return None
    try:
        r = subprocess.run([path, *args], capture_output=True,
                           text=True, timeout=15)
        out = (r.stdout or r.stderr).strip().splitlines()
        return out[0] if out else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def find_litesvm_home():
    """Directory containing node_modules/litesvm, or None."""
    candidates = []
    env = os.environ.get("MERIDIAN_LITESVM_HOME")
    if env:
        candidates.append(Path(env))
    candidates += [HERE, HERE.parent, Path.cwd()]
    for cand in candidates:
        if (cand / "node_modules" / "litesvm").is_dir():
            return str(cand)
    npm = shutil.which("npm")
    if npm:
        try:
            r = subprocess.run([npm, "root", "-g"], capture_output=True,
                               text=True, timeout=15)
            root = Path(r.stdout.strip())
            if (root / "litesvm").is_dir():
                return str(root.parent)
        except (OSError, subprocess.TimeoutExpired):
            pass
    return None


def probe_toolchain():
    cargo_bin = Path.home() / ".cargo" / "bin"
    tools = {}
    for name, extra in (("solana", ()), ("solana-test-validator", ()),
                        ("cargo", (cargo_bin,)), ("rustc", (cargo_bin,)),
                        ("anchor", (cargo_bin,)), ("node", ()),
                        ("npm", ())):
        path = _which(name, extra)
        tools[name] = {"path": path, "version": _version(path, "--version")}
    home = find_litesvm_home()
    return {
        "tools": tools,
        "litesvm_home": home,
        "level_available": ("litesvm" if home and tools["node"]["path"]
                            else "interpreter-only"),
        "notes": [
            "solana / solana-test-validator / anchor absent means no "
            "compiled-program path on this machine; example programs "
            "are hand-assembled ELF instead",
            "cargo/rustc may exist under ~/.cargo/bin without being "
            "on PATH; both are reported as found",
        ],
    }


# --- account serialization (runtime input buffer layout) ----------------
# u64 num_accounts, then per account: u8 dup marker (0xFF = unique,
# else index of the earlier copy), u8 is_signer, u8 is_writable,
# u8 executable, 4 pad bytes, pubkey[32], owner[32], u64 lamports,
# u64 data_len, data, MAX_PERMITTED_DATA_INCREASE zero bytes of
# realloc headroom, pad to 8-byte alignment, u64 rent_epoch.
# Then u64 instruction_data_len, instruction data, program_id[32].

def serialize_input(program_id, accounts, instruction_data=b""):
    """accounts: [{key, owner, lamports, data, is_signer,
    is_writable, executable, rent_epoch}] with 32-byte keys."""
    out = bytearray(struct.pack("<Q", len(accounts)))
    seen = {}
    for i, acct in enumerate(accounts):
        if acct["key"] in seen:
            # Duplicate accounts occupy an 8-byte slot: dup
            # marker plus 7 pad bytes. Writing only the marker
            # misaligns every following field for the deployed
            # program's deserializer.
            out.append(seen[acct["key"]])
            out += b"\0" * 7
            continue
        seen[acct["key"]] = i
        out.append(NON_DUP_MARKER)
        out.append(1 if acct.get("is_signer") else 0)
        out.append(1 if acct.get("is_writable") else 0)
        out.append(1 if acct.get("executable") else 0)
        out += b"\0" * 4
        out += acct["key"] + acct["owner"]
        out += struct.pack("<QQ", acct["lamports"], len(acct["data"]))
        out += acct["data"]
        out += b"\0" * MAX_PERMITTED_DATA_INCREASE
        while len(out) % 8:
            out.append(0)
        out += struct.pack("<Q", acct.get("rent_epoch", 0))
    out += struct.pack("<Q", len(instruction_data))
    out += instruction_data + program_id
    return bytes(out)


def deserialize_input(buf):
    """Inverse of serialize_input; raises ValueError on truncation."""
    def need(off, n):
        if off + n > len(buf):
            raise ValueError(f"truncated input at {off}+{n}")
    need(0, 8)
    count, = struct.unpack_from("<Q", buf, 0)
    off, accounts = 8, []
    for _ in range(count):
        need(off, 1)
        dup = buf[off]
        off += 1
        if dup != NON_DUP_MARKER:
            if dup >= len(accounts):
                raise ValueError(f"dup marker {dup} out of range")
            need(off, 7)  # dup slot is 8 bytes: marker + pad
            off += 7
            accounts.append({"duplicate_of": dup})
            continue
        need(off, 7 + 64 + 16)
        is_signer, is_writable, executable = buf[off:off + 3]
        off += 7
        key, owner = buf[off:off + 32], buf[off + 32:off + 64]
        off += 64
        lamports, data_len = struct.unpack_from("<QQ", buf, off)
        off += 16
        need(off, data_len)
        data = buf[off:off + data_len]
        off += data_len + MAX_PERMITTED_DATA_INCREASE
        off = (off + 7) & ~7
        need(off, 8)
        rent_epoch, = struct.unpack_from("<Q", buf, off)
        off += 8
        accounts.append({
            "key": key, "owner": owner, "lamports": lamports,
            "data": data, "is_signer": bool(is_signer),
            "is_writable": bool(is_writable),
            "executable": bool(executable), "rent_epoch": rent_epoch})
    need(off, 8)
    ix_len, = struct.unpack_from("<Q", buf, off)
    off += 8
    need(off, ix_len + 32)
    return {"accounts": accounts,
            "instruction_data": buf[off:off + ix_len],
            "program_id": buf[off + ix_len:off + ix_len + 32]}


# --- tiny sBPF assembler + ELF builder ----------------------------------
# Opcodes used below are the core sBPF subset proof/sbpf.py decodes.
# Syscall call sites carry a placeholder imm; the loader binds them
# through .dynsym relocations, exactly as for a compiled program.

def murmur3_32(data, seed=0):
    """Syscall symbol hash the runtime registers names under."""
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
    tail, k = data[body:], 0
    for b in reversed(tail):
        k = (k << 8) | b
    if tail:
        k = (k * c1) & 0xFFFFFFFF
        k = ((k << 15) | (k >> 17)) & 0xFFFFFFFF
        k = (k * c2) & 0xFFFFFFFF
        h ^= k
    h ^= len(data)
    h ^= h >> 16
    h = (h * 0x85EBCA6B) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0xC2B2AE35) & 0xFFFFFFFF
    return h ^ (h >> 16)


class Asm:
    def __init__(self):
        self.insns = []       # [op, dst, src, off, imm]
        self.labels = {}
        self.jumps = []       # (insn index, label)
        self.calls = []       # (insn index, syscall name)
        self.rodata_refs = []  # (insn index, rodata offset)

    def emit(self, op, dst=0, src=0, off=0, imm=0):
        self.insns.append([op, dst, src, off, imm])
        return len(self.insns) - 1

    def label(self, name):
        self.labels[name] = len(self.insns)

    def jump(self, op, dst, imm, label):
        idx = self.emit(op, dst, 0, 0, imm)
        self.jumps.append((idx, label))

    def call(self, syscall):
        idx = self.emit(0x85)
        self.calls.append((idx, syscall))

    def lddw_rodata(self, dst, rodata_off):
        idx = self.emit(0x18, dst)
        self.emit(0)
        self.rodata_refs.append((idx, rodata_off))

    def build(self, rodata=b""):
        text_len = len(self.insns) * 8
        rodata_addr = PROGRAM_BASE + 120 + text_len
        for idx, label in self.jumps:
            self.insns[idx][3] = self.labels[label] - idx - 1
        for idx, off in self.rodata_refs:
            addr = rodata_addr + off
            self.insns[idx][4] = addr & 0xFFFFFFFF
            self.insns[idx + 1][4] = addr >> 32
        text = b"".join(
            sbpf.encode(op, dst, src, off,
                        imm - (1 << 32) if imm >= (1 << 31) else imm)
            for op, dst, src, off, imm in self.insns)
        return build_elf(text, rodata, self.calls)


def build_elf(text, rodata=b"", calls=()):
    """ELF64 ET_DYN/EM_BPF with .text, .rodata, .dynsym naming each
    syscall in calls, and one R_BPF_64_32 relocation per call site.
    Section virtual addresses equal file offsets; the runtime maps
    the image at PROGRAM_BASE. calls: [(insn index, name)].

    An empty .rodata is padded to one zero byte: the runtime loader
    rejects a zero-size .rodata section header. A program with no
    syscall calls at all is still rejected by the loader (empty
    dynamic relocation table); callers see that as a load failure,
    never as a program result."""
    rodata = rodata or b"\0"
    syscalls = sorted({name for _, name in calls})
    dynstr, sym_off = b"\0", {}
    for name in syscalls:
        sym_off[name] = len(dynstr)
        dynstr += name.encode() + b"\0"
    shstr = (b"\0.text\0.rodata\0.dynsym\0.dynstr\0.rel.dyn"
             b"\0.dynamic\0.shstrtab\0")
    name_at = {n: shstr.index(n.encode()) for n in
               (".text", ".rodata", ".dynsym", ".dynstr", ".rel.dyn",
                ".dynamic", ".shstrtab")}
    text_off = 120  # 64-byte header + one 56-byte program header
    rodata_off = text_off + len(text)
    dynsym_off = (rodata_off + len(rodata) + 7) & ~7
    dynsym = b"\0" * 24 + b"".join(
        struct.pack("<IBBHQQ", sym_off[n], 0x10, 0, 0,
                    murmur3_32(n.encode()), 0) for n in syscalls)
    dynstr_off = dynsym_off + len(dynsym)
    rel_off = (dynstr_off + len(dynstr) + 7) & ~7
    sym_index = {n: i + 1 for i, n in enumerate(syscalls)}
    rel = b"".join(struct.pack("<QQ", text_off + idx * 8,
                               (sym_index[name] << 32) | 10)
                   for idx, name in calls)
    dynamic_off = rel_off + len(rel)
    dyn = b"".join(struct.pack("<qQ", tag, val) for tag, val in
                   ((17, rel_off), (18, len(rel)), (19, 16),
                    (6, dynsym_off), (5, dynstr_off), (10, len(dynstr)),
                    (11, 24), (0, 0)))
    shstr_off = dynamic_off + len(dyn)
    shoff = (shstr_off + len(shstr) + 7) & ~7

    header = bytearray(64)
    header[:4] = b"\x7fELF"
    header[4:7] = bytes([2, 1, 1])  # 64-bit, little-endian, version
    struct.pack_into("<HHI", header, 16, 3, 247, 1)  # ET_DYN, EM_BPF
    struct.pack_into("<QQQ", header, 24, text_off, 64, shoff)
    struct.pack_into("<IHHHHHH", header, 48, 0, 64, 56, 1, 64, 8, 7)
    total = shoff + 8 * 64
    phdr = struct.pack("<IIQQQQQQ", 1, 5, text_off, text_off, text_off,
                       total - text_off, total - text_off, 8)

    def sh(name, typ, flags, addr, off, size, align=1, entsize=0,
           link=0, info=0):
        return struct.pack("<IIQQQQIIQQ", name, typ, flags, addr, off,
                           size, link, info, align, entsize)

    body = bytearray(bytes(header) + phdr + text + rodata)
    body += b"\0" * (dynsym_off - len(body)) + dynsym + dynstr
    body += b"\0" * (rel_off - len(body)) + rel + dyn + shstr
    body += b"\0" * (shoff - len(body))
    sections = [
        sh(0, 0, 0, 0, 0, 0),
        sh(name_at[".text"], 1, 0x6, text_off, text_off, len(text), 8),
        sh(name_at[".rodata"], 1, 0x2, rodata_off, rodata_off,
           len(rodata)),
        sh(name_at[".dynsym"], 11, 0x2, dynsym_off, dynsym_off,
           len(dynsym), 8, 24, 4, 1),
        sh(name_at[".dynstr"], 3, 0x2, dynstr_off, dynstr_off,
           len(dynstr)),
        sh(name_at[".rel.dyn"], 9, 0x2, rel_off, rel_off, len(rel),
           8, 16, 3),
        sh(name_at[".dynamic"], 6, 0x3, dynamic_off, dynamic_off,
           len(dyn), 8, 16, 4),
        sh(name_at[".shstrtab"], 3, 0, 0, shstr_off, len(shstr)),
    ]
    return bytes(body) + b"".join(sections)


# --- example programs (hand-assembled) ----------------------------------
# Account header offsets from the account's dup-marker byte:
# signer +1, writable +2, executable +3, key +8, owner +40,
# lamports +72, data_len +80, data +88. First account starts at
# input+8, so its data_len is at input+88 and data at input+96.

def counter_program():
    """Increment u64 at account[0].data[0..8]. Refuses (exit code
    1/2/3) on no accounts / read-only account / short data. Logs
    and sets return data to the new value."""
    msg = b"counter incremented"
    a = Asm()
    a.emit(0xBF, 6, 1)                    # r6 = input
    a.emit(0x79, 7, 6, 0)                 # r7 = num_accounts
    a.jump(0xA5, 7, 1, "err1")            # jlt r7, 1
    a.emit(0x71, 7, 6, 10)                # r7 = account0.is_writable
    a.jump(0x15, 7, 0, "err2")            # jeq r7, 0
    a.emit(0x79, 7, 6, 88)                # r7 = account0.data_len
    a.jump(0xA5, 7, 8, "err3")
    a.emit(0x79, 8, 6, 96)                # r8 = counter value
    a.emit(0x07, 8, 0, 0, 1)              # r8 += 1
    a.emit(0x7B, 6, 8, 96)                # store back into account data
    a.emit(0x7B, 10, 8, -8)               # stack copy for return data
    a.lddw_rodata(1, 0)
    a.emit(0xB7, 2, 0, 0, len(msg))
    a.call("sol_log_")
    a.emit(0xBF, 1, 8)
    for reg in (2, 3, 4, 5):
        a.emit(0xB7, reg, 0, 0, 0)
    a.call("sol_log_64_")
    a.emit(0xBF, 1, 10)
    a.emit(0x07, 1, 0, 0, -8)
    a.emit(0xB7, 2, 0, 0, 8)
    a.call("sol_set_return_data")
    a.emit(0xB7, 0, 0, 0, 0)
    a.emit(0x95)
    for code in (1, 2, 3):
        a.label(f"err{code}")
        a.emit(0xB7, 0, 0, 0, code)
        a.emit(0x95)
    return a.build(msg)


def _walk_next(a, cursor, nxt, rent_slot):
    """nxt = header of account after cursor; rent_epoch of cursor
    saved at [r10+rent_slot]. Clobbers r1."""
    a.emit(0x79, 1, cursor, 80)           # data_len
    a.emit(0xBF, nxt, cursor)
    a.emit(0x07, nxt, 0, 0, 88)
    a.emit(0x0F, nxt, 1)                  # += data_len
    a.emit(0x07, nxt, 0, 0, MAX_PERMITTED_DATA_INCREASE)
    a.emit(0x07, nxt, 0, 0, 7)
    a.emit(0x57, nxt, 0, 0, -8)           # align up to 8
    a.emit(0x79, 1, nxt, 0)               # rent_epoch
    a.emit(0x7B, 10, 1, rent_slot)
    a.emit(0x07, nxt, 0, 0, 8)


def _account_info(a, acct, info_off, rent_slot):
    """Fill a 56-byte SolAccountInfo at [r10+info_off] pointing
    into the serialized account at acct. Clobbers r1."""
    for field, delta in ((0, 8), (8, 72), (24, 88), (32, 40)):
        a.emit(0xBF, 1, acct)
        a.emit(0x07, 1, 0, 0, delta)
        a.emit(0x7B, 10, 1, info_off + field)
    a.emit(0x79, 1, acct, 80)
    a.emit(0x7B, 10, 1, info_off + 16)     # data_len
    a.emit(0x79, 1, 10, rent_slot)
    a.emit(0x7B, 10, 1, info_off + 40)     # rent_epoch
    for field, delta in ((48, 1), (49, 2), (50, 3)):
        a.emit(0x71, 1, acct, delta)
        a.emit(0x73, 10, 1, info_off + field)


def cpi_transfer_program():
    """CPI into the system program: transfer lamports from
    account[0] (signer) to account[1]; account[2] must be the
    system program. Amount is the u64 in instruction data.
    Exit codes: 1 too few accounts, 3 short instruction data,
    4 account[2] is not the system program."""
    msg = b"cpi transfer"
    infos, ix, metas, ixdata, rents = -512, -344, -304, -272, -256
    a = Asm()
    a.emit(0xBF, 6, 1)                    # r6 = input
    a.emit(0x79, 7, 6, 0)
    a.jump(0xA5, 7, 3, "err1")
    a.emit(0xBF, 7, 6)
    a.emit(0x07, 7, 0, 0, 8)              # r7 = account0 header
    _walk_next(a, 7, 8, rents)             # r8 = account1
    _walk_next(a, 8, 9, rents + 8)         # r9 = account2
    _walk_next(a, 9, 6, rents + 16)        # r6 = instruction_data_len
    a.emit(0x79, 1, 6, 0)
    a.jump(0xA5, 1, 8, "err3")
    a.emit(0x79, 1, 6, 8)                 # amount
    a.emit(0x7B, 10, 1, ixdata + 4)
    a.emit(0x62, 10, 0, ixdata, 2)        # system ix: transfer = 2
    for delta in (8, 16, 24, 32):         # system key is all zero
        a.emit(0x79, 1, 9, delta)
        a.jump(0x55, 1, 0, "err4")         # jne r1, 0
    for acct, slot in ((7, 0), (8, 1), (9, 2)):
        _account_info(a, acct, infos + slot * 56, rents + slot * 8)
    for slot, acct, writable, signer in ((0, 7, 1, 1), (1, 8, 1, 0)):
        a.emit(0xBF, 1, acct)
        a.emit(0x07, 1, 0, 0, 8)
        a.emit(0x7B, 10, 1, metas + slot * 16)
        a.emit(0x72, 10, 0, metas + slot * 16 + 8, writable)
        a.emit(0x72, 10, 0, metas + slot * 16 + 9, signer)
    a.emit(0xBF, 1, 9)
    a.emit(0x07, 1, 0, 0, 8)
    a.emit(0x7B, 10, 1, ix)               # program_id ptr
    a.emit(0xBF, 1, 10)
    a.emit(0x07, 1, 0, 0, metas)
    a.emit(0x7B, 10, 1, ix + 8)           # accounts ptr
    a.emit(0xB7, 1, 0, 0, 2)
    a.emit(0x7B, 10, 1, ix + 16)          # account_len
    a.emit(0xBF, 1, 10)
    a.emit(0x07, 1, 0, 0, ixdata)
    a.emit(0x7B, 10, 1, ix + 24)          # data ptr
    a.emit(0xB7, 1, 0, 0, 12)
    a.emit(0x7B, 10, 1, ix + 32)          # data_len
    a.lddw_rodata(1, 0)
    a.emit(0xB7, 2, 0, 0, len(msg))
    a.call("sol_log_")
    a.emit(0xBF, 1, 10)
    a.emit(0x07, 1, 0, 0, ix)
    a.emit(0xBF, 2, 10)
    a.emit(0x07, 2, 0, 0, infos)
    a.emit(0xB7, 3, 0, 0, 3)
    a.emit(0xB7, 4, 0, 0, 0)
    a.emit(0xB7, 5, 0, 0, 0)
    a.call("sol_invoke_signed_c")          # r0 = 0 or error code
    a.emit(0x95)
    for code in (1, 3, 4):
        a.label(f"err{code}")
        a.emit(0xB7, 0, 0, 0, code)
        a.emit(0x95)
    return a.build(msg)


# --- LiteSVM runner -----------------------------------------------------
# One node process per scenario. Roles name every keypair; python
# asserts on the returned account states by role, so no address
# needs to be known in advance. A scenario may instead pin signers
# by 32-byte seed (signer_seeds, payer included) when instruction
# data must name a signer's pubkey before the run; those seeds are
# throwaway local test keys, airdropped inside LiteSVM only. Each
# result carries an accounts_after snapshot so a multi-instruction
# scenario can be checked step by step, not only at the end. The
# driver is generated here and
# run from a temp dir whose node_modules symlinks to the install
# find_litesvm_home() located -- nothing is written into the repo.

DRIVER_JS = r"""
import { LiteSVM, FailedTransactionMetadata } from "litesvm";
import {
  appendTransactionMessageInstruction, createKeyPairSignerFromPrivateKeyBytes,
  createTransactionMessage, generateKeyPairSigner, lamports, pipe,
  setTransactionMessageFeePayerSigner, signTransactionMessageWithSigners,
} from "@solana/kit";
import fs from "fs";

const scenario = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const svm = new LiteSVM();
const signers = {}, addresses = {};
async function role(name, fixed) {
  if (fixed) { addresses[name] = fixed; return fixed; }
  if (signers[name]) return addresses[name];
  signers[name] = await generateKeyPairSigner();
  addresses[name] = signers[name].address;
  return addresses[name];
}
for (const [name, seed] of Object.entries(scenario.signer_seeds || {})) {
  signers[name] = await createKeyPairSignerFromPrivateKeyBytes(
    Buffer.from(seed, "base64"));
  addresses[name] = signers[name].address;
}
await role("payer");
svm.airdrop(addresses.payer, lamports(BigInt(scenario.payer_lamports)));
for (const [name, prog] of Object.entries(scenario.programs || {})) {
  await role(name, prog.address);
  svm.addProgram(addresses[name],
                 Buffer.from(prog.elf_b64, "base64"));
}
for (const [name, addr] of Object.entries(scenario.addresses || {})) {
  addresses[name] = addr;
}
for (const name of scenario.keypairs || []) {
  await role(name);
}
for (const [name, acct] of Object.entries(scenario.accounts || {})) {
  await role(name, acct.address);
  const data = Buffer.from(acct.data_b64 || "", "base64");
  svm.setAccount({
    address: addresses[name], data, executable: !!acct.executable,
    lamports: lamports(BigInt(acct.lamports)),
    programAddress: acct.owner_role ? addresses[acct.owner_role]
                                    : acct.owner,
    space: BigInt(data.length),
  });
}
const results = [];
for (const ix of scenario.instructions || []) {
  const instruction = {
    programAddress: addresses[ix.program_role],
    accounts: ix.accounts.map(a => ({
      address: addresses[a.role],
      role: (a.signer ? 2 : 0) + (a.writable ? 1 : 0),
      // attach the keypair so non-payer roles (e.g. a new account
      // in createAccount) can actually sign; fixed addresses and
      // pre-seeded accounts have no signer and stay unsigned
      ...(a.signer && signers[a.role]
          ? { signer: signers[a.role] } : {}),
    })),
    data: Buffer.from(ix.data_b64 || "", "base64"),
  };
  const tx = await pipe(createTransactionMessage({ version: 0 }),
    t => setTransactionMessageFeePayerSigner(signers.payer, t),
    t => svm.setTransactionMessageLifetimeUsingLatestBlockhash(t),
    t => appendTransactionMessageInstruction(instruction, t),
    t => signTransactionMessageWithSigners(t));
  const r = svm.sendTransaction(tx);
  // Each instruction is its own transaction; expiring the
  // blockhash between them keeps a repeated identical
  // instruction from being rejected as a duplicate signature
  // instead of executing (and failing) on its own merits.
  svm.expireBlockhash();
  const failed = r instanceof FailedTransactionMetadata;
  const meta = failed ? r.meta() : r;
  let returnData = null;
  try {
    const rd = meta.returnData();
    if (rd) returnData = Buffer.from(rd.data()).toString("base64");
  } catch (e) { /* older/newer shape: leave null */ }
  results.push({
    ok: !failed,
    err: failed ? String(r.err()) : null,
    logs: meta.logs(),
    compute_units: Number(meta.computeUnitsConsumed()),
    return_data_b64: returnData,
    accounts_after: snapshot(),
  });
}
function snapshot() {
  const accounts = {};
  for (const name of Object.keys(addresses)) {
    const acct = svm.getAccount(addresses[name]);
    accounts[name] = acct && acct.exists ? {
      lamports: Number(acct.lamports),
      data_b64: Buffer.from(acct.data).toString("base64"),
      owner: acct.programAddress, executable: acct.executable,
    } : null;
  }
  return accounts;
}
const accounts = snapshot();
console.log(JSON.stringify({ addresses, results, accounts }));
"""


def run_scenario(scenario, home=None, timeout=120):
    """Execute scenario in LiteSVM. Returns result dict with
    level 'litesvm', or level 'not-run' with the reason named."""
    home = home or find_litesvm_home()
    node = shutil.which("node")
    if not home or not node:
        return {"level": "not-run",
                "reason": ("node missing" if not node else
                           "litesvm npm package not found; "
                           "npm install litesvm and set "
                           "MERIDIAN_LITESVM_HOME")}
    with tempfile.TemporaryDirectory(prefix="meridian-validator-") as td:
        td = Path(td)
        (td / "node_modules").symlink_to(Path(home) / "node_modules")
        (td / "driver.mjs").write_text(DRIVER_JS, encoding="utf-8")
        (td / "scenario.json").write_text(json.dumps(scenario),
                                          encoding="utf-8")
        r = subprocess.run([node, str(td / "driver.mjs"),
                            str(td / "scenario.json")],
                           capture_output=True, text=True,
                           timeout=timeout)
    if r.returncode != 0:
        return {"level": "not-run", "reason": "driver failed",
                "stderr": r.stderr[-2000:]}
    out = json.loads(r.stdout.strip().splitlines()[-1])
    out["level"] = "litesvm"
    out["not"] = ["validator consensus", "block production",
                  "networking", "mainnet state"]
    return out


def _b64(data):
    return base64.b64encode(data).decode()


def demo_counter(start=41, writable=True):
    scenario = {
        "payer_lamports": 2_000_000_000,
        "programs": {"counter": {"elf_b64": _b64(counter_program())}},
        "accounts": {"counter_acct": {
            "owner_role": "counter", "lamports": 1_000_000,
            "data_b64": _b64(struct.pack("<Q", start))}},
        "instructions": [{
            "program_role": "counter",
            "accounts": [
                {"role": "counter_acct", "signer": False,
                 "writable": writable},
                {"role": "payer", "signer": True, "writable": True}],
            "data_b64": ""}],
    }
    out = run_scenario(scenario)
    if out["level"] == "litesvm":
        acct = out["accounts"]["counter_acct"]
        out["counter_before"] = start
        out["counter_after"] = struct.unpack(
            "<Q", base64.b64decode(acct["data_b64"]))[0]
    return out


def demo_cpi(amount=123_456_789):
    scenario = {
        "payer_lamports": 2_000_000_000,
        "programs": {"transfer": {"elf_b64": _b64(cpi_transfer_program())}},
        "addresses": {"system": SYSTEM_PROGRAM},
        "accounts": {
            "recipient": {"owner": SYSTEM_PROGRAM,
                          "lamports": 1_000_000, "data_b64": ""}},
        "instructions": [{
            "program_role": "transfer",
            "accounts": [
                {"role": "payer", "signer": True, "writable": True},
                {"role": "recipient", "signer": False,
                 "writable": True},
                {"role": "system", "signer": False,
                 "writable": False}],
            "data_b64": _b64(struct.pack("<Q", amount))}],
    }
    out = run_scenario(scenario)
    if out["level"] == "litesvm":
        out["amount"] = amount
        recipient = out["accounts"]["recipient"]
        out["recipient_lamports"] = \
            recipient["lamports"] if recipient else 0
        out["payer_lamports_after"] = out["accounts"]["payer"]["lamports"]
    return out


def run_elf(elf_bytes, data_len=64):
    """Run a supplied program ELF in LiteSVM with one writable
    program-owned data account and the payer as signer."""
    scenario = {
        "payer_lamports": 2_000_000_000,
        "programs": {"program": {"elf_b64": _b64(elf_bytes)}},
        "accounts": {"data_acct": {
            "owner_role": "program", "lamports": 1_000_000,
            "data_b64": _b64(bytes(data_len))}},
        "instructions": [{
            "program_role": "program",
            "accounts": [
                {"role": "data_acct", "signer": False, "writable": True},
                {"role": "payer", "signer": True, "writable": True}],
            "data_b64": ""}],
    }
    return run_scenario(scenario)


# --- LiteSVM batch runner (differential harness) -------------------------
# One node process for the whole batch, but a fresh LiteSVM instance
# per case: account state, transaction history, and blockhash never
# leak from one generated input into the next, so cases are
# independent and a repeated input is not rejected as a duplicate.
# The fee payer (and optionally the data account) sign with
# deterministic seeds supplied by the caller, so addresses — and
# therefore logs and serialized account keys — are reproducible
# across runs. Those seeds are fixture material for a local VM,
# never keys that hold anything.

BATCH_DRIVER_JS = r"""
import { LiteSVM, FailedTransactionMetadata } from "litesvm";
import {
  appendTransactionMessageInstruction, createTransactionMessage,
  createKeyPairSignerFromPrivateKeyBytes, lamports, pipe,
  setTransactionMessageFeePayerSigner, signTransactionMessageWithSigners,
} from "@solana/kit";
import fs from "fs";

const batch = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const elf = Buffer.from(batch.elf_b64, "base64");
const payer = await createKeyPairSignerFromPrivateKeyBytes(
  Buffer.from(batch.payer_seed_b64, "base64"));
let dataSigner = null;
let dataAddress = batch.data_address;
if (batch.data_seed_b64) {
  dataSigner = await createKeyPairSignerFromPrivateKeyBytes(
    Buffer.from(batch.data_seed_b64, "base64"));
  dataAddress = dataSigner.address;
}
const results = [];
for (const c of batch.cases) {
  const svm = new LiteSVM();
  svm.airdrop(payer.address, lamports(BigInt(batch.payer_lamports)));
  try {
    svm.addProgram(batch.program_address, elf);
  } catch (e) {
    // Same bytes every case: a load failure is a property of the
    // ELF, not of this input. Stop and say so once.
    console.log(JSON.stringify({
      level: "not-run", stage: "addProgram", reason: String(e),
      payer_address: payer.address, data_address: dataAddress,
    }));
    process.exit(0);
  }
  for (const extra of batch.extra_accounts || []) {
    if (extra.set === false) continue;
    const data = Buffer.from(extra.data_b64 || "", "base64");
    svm.setAccount({
      address: extra.address, data, executable: !!extra.executable,
      lamports: lamports(BigInt(extra.lamports)),
      programAddress: extra.owner, space: BigInt(data.length),
    });
  }
  const acctData = Buffer.from(c.account_data_b64 || "", "base64");
  if (batch.layout.includes("data")) {
    svm.setAccount({
      address: dataAddress, data: acctData, executable: false,
      lamports: lamports(BigInt(c.account_lamports)),
      programAddress: batch.account_owner || batch.program_address,
      space: BigInt(acctData.length),
    });
  }
  const accounts = [];
  for (const part of batch.layout) {
    if (part === "data") {
      const meta = { address: dataAddress,
                     role: (batch.data_signer ? 2 : 0)
                           + (c.account_writable ? 1 : 0) };
      if (batch.data_signer) meta.signer = dataSigner;
      accounts.push(meta);
    } else if (part === "payer") {
      accounts.push({ address: payer.address, role: 3,
                      signer: payer });
    }
  }
  for (const extra of batch.extra_accounts || []) {
    accounts.push({ address: extra.address,
                    role: extra.writable ? 1 : 0 });
  }
  const instruction = {
    programAddress: batch.program_address, accounts,
    data: Buffer.from(c.instruction_data_b64 || "", "base64"),
  };
  const tx = await pipe(createTransactionMessage({ version: 0 }),
    t => setTransactionMessageFeePayerSigner(payer, t),
    t => svm.setTransactionMessageLifetimeUsingLatestBlockhash(t),
    t => appendTransactionMessageInstruction(instruction, t),
    t => signTransactionMessageWithSigners(t));
  const r = svm.sendTransaction(tx);
  const failed = r instanceof FailedTransactionMetadata;
  const meta = failed ? r.meta() : r;
  let returnData = null;
  try {
    const rd = meta.returnData();
    if (rd && rd.data().length) {
      returnData = Buffer.from(rd.data()).toString("base64");
    }
  } catch (e) { /* shape drift: leave null, caller says so */ }
  const acct = batch.layout.includes("data")
    ? svm.getAccount(dataAddress) : null;
  const payerAcct = svm.getAccount(payer.address);
  results.push({
    ok: !failed,
    err: failed ? String(r.err()) : null,
    logs: meta.logs(),
    compute_units: Number(meta.computeUnitsConsumed()),
    return_data_b64: returnData,
    account: acct && acct.exists ? {
      lamports: Number(acct.lamports),
      data_b64: Buffer.from(acct.data).toString("base64"),
      owner: acct.programAddress, executable: acct.executable,
    } : null,
    payer_lamports: payerAcct && payerAcct.exists
      ? Number(payerAcct.lamports) : null,
  });
}
console.log(JSON.stringify({
  level: "litesvm", payer_address: payer.address,
  data_address: dataAddress, results,
  not: ["validator consensus", "block production", "networking",
        "mainnet state"],
}));
"""


def run_program_batch(elf_bytes, cases, program_address, data_address,
                      layout=("data", "payer"), payer_lamports=2_000_000_000,
                      account_owner=None,
                      payer_seed=None, data_seed=None, data_signer=False,
                      extra_accounts=(), home=None, timeout=300):
    """Run one program ELF over many cases in LiteSVM, isolated.

    cases: [{instruction_data, account_data, account_lamports,
    account_writable}] with bytes values. layout names the
    instruction accounts in order ("data" = the data account,
    owned by account_owner or the program, "payer" = fee payer,
    writable signer); extra_accounts
    (fixed across cases, {address, owner, lamports, data, writable,
    executable, set}) are appended after them and may not sign —
    only the payer and, with data_signer, the data account sign.
    Returns {level: "litesvm", payer_address, data_address,
    results} or {level: "not-run", reason, ...} when node/LiteSVM
    is absent or the loader rejects the ELF. A not-run batch says
    nothing about the program's behaviour either way."""
    home = home or find_litesvm_home()
    node = shutil.which("node")
    if not home or not node:
        return {"level": "not-run",
                "reason": ("node missing" if not node else
                           "litesvm npm package not found; "
                           "npm install litesvm and set "
                           "MERIDIAN_LITESVM_HOME")}
    if data_signer and not data_seed:
        raise ValueError("data_signer needs data_seed")
    for extra in extra_accounts:
        if extra.get("signer"):
            raise ValueError("extra accounts cannot sign in this "
                             "harness; only payer/data sign")
    payer_seed = payer_seed or hashlib.sha256(
        b"meridian litesvm batch payer").digest()
    batch = {
        "elf_b64": _b64(elf_bytes),
        "program_address": program_address,
        "account_owner": account_owner,
        "data_address": data_address,
        "layout": list(layout),
        "payer_lamports": payer_lamports,
        "payer_seed_b64": _b64(payer_seed),
        "data_seed_b64": _b64(data_seed) if data_seed else None,
        "data_signer": bool(data_signer),
        "extra_accounts": [{
            "address": e["address"], "owner": e["owner"],
            "lamports": e["lamports"],
            "data_b64": _b64(e.get("data", b"")),
            "writable": bool(e.get("writable")),
            "executable": bool(e.get("executable")),
            "set": e.get("set", True),
        } for e in extra_accounts],
        "cases": [{
            "instruction_data_b64": _b64(c.get("instruction_data", b"")),
            "account_data_b64": _b64(c.get("account_data", b"")),
            "account_lamports": c.get("account_lamports", 1_000_000),
            "account_writable": bool(c.get("account_writable", True)),
        } for c in cases],
    }
    with tempfile.TemporaryDirectory(prefix="meridian-batch-") as td:
        td = Path(td)
        (td / "node_modules").symlink_to(Path(home) / "node_modules")
        (td / "driver.mjs").write_text(BATCH_DRIVER_JS,
                                       encoding="utf-8")
        (td / "batch.json").write_text(json.dumps(batch),
                                       encoding="utf-8")
        try:
            r = subprocess.run([node, str(td / "driver.mjs"),
                                str(td / "batch.json")],
                               capture_output=True, text=True,
                               timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"level": "not-run",
                    "reason": f"batch driver timed out after "
                              f"{timeout}s"}
    if r.returncode != 0:
        return {"level": "not-run", "reason": "batch driver failed",
                "stderr": r.stderr[-2000:]}
    return json.loads(r.stdout.strip().splitlines()[-1])


# --- interpreter fallback ------------------------------------------------

def interpreter_counter(start=41, writable=True):
    """Counter program over a serialize_input() buffer in the local
    interpreter. Syscalls are recorded by sbpf.py, not performed;
    the account-data write is real and read back from the buffer."""
    program_id, key, owner = bytes(32), bytes([1]) * 32, bytes(32)
    buf = bytearray(serialize_input(program_id, [{
        "key": key, "owner": owner, "lamports": 1_000_000,
        "data": struct.pack("<Q", start), "is_signer": False,
        "is_writable": writable}], b""))
    parsed = sbpf.parse_elf(counter_program())
    memory = bytes(buf) + bytes(0x20000 - len(buf))
    out = sbpf.run_text(parsed["text"], memory=memory, r1=INPUT_BASE,
                        return_memory=True)
    after = struct.unpack_from("<Q", out["memory"], 96)[0]
    return {"level": "interpreter", "r0": out["r0"],
            "steps": out["steps"], "halt": out["halt"],
            "syscalls_recorded": len(out["syscalls"]),
            "counter_before": start, "counter_after": after,
            "not": ["validator", "syscall execution", "CPI",
                    "runtime CU metering"]}


def validator_report():
    probe = probe_toolchain()
    report = {"probe": probe}
    if probe["level_available"] == "litesvm":
        report["counter"] = demo_counter()
        report["cpi"] = demo_cpi()
    else:
        report["counter"] = interpreter_counter()
        report["cpi"] = {"level": "not-run",
                         "reason": "CPI needs the runtime; the "
                                   "interpreter records the invoke "
                                   "call and does not perform it"}
    return report


if __name__ == "__main__":
    print(json.dumps(validator_report(), indent=2, default=str))
    sys.exit(0)
