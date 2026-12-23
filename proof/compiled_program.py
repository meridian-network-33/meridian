"""Compiled Rust program execution leg. Original.

The settlement program in settlement-program/ is a native Solana
program (solana-program crate, no Anchor). When the Solana
toolchain is present, build_program() compiles it to a real sBPF
ELF with cargo-build-sbf (platform-tools rustc fork). The ELF is
then executed in LiteSVM (see validator.py) against real account
state: the channel account is created by a system-program
createAccount instruction, then open_channel / settle /
close_channel run as separate signed transactions.

Labels, stated plainly:
- LiteSVM is the Solana runtime in-process, not a validator: no
  consensus, networking, block production, or mainnet state.
  solana-test-validator was not run for this leg.
- The program records spent against a cap; it moves no lamports
  and no tokens. Escrow transfer is not wired, so a settle here
  proves the accounting checks execute, not that anyone got paid.
- A checked-in ELF (settlement-program/deploy/) lets the tests
  run without the toolchain. Its SHA-256 is pinned in
  settlement-program/README.md; rebuild and compare before
  trusting it. Source-to-ELF correspondence is only as strong as
  that rebuild check.
"""
import base64
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import validator

HERE = Path(__file__).resolve().parent
PROGRAM_DIR = HERE / "settlement-program"
CHECKED_IN_SO = PROGRAM_DIR / "deploy" / "meridian_settlement.so"
BUILT_SO = PROGRAM_DIR / "target" / "deploy" / "meridian_settlement.so"
CHANNEL_LEN = 89
# Fixed program id for the LiteSVM scenario: 32 bytes of 0x07,
# base58-encoded. Not a deployed program; the id only has to be
# consistent between createAccount's owner field and addProgram.
PROGRAM_ID_BYTES = bytes([7]) * 32
PROVIDER_BYTES = bytes([8]) * 32
_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58encode(raw):
    n = int.from_bytes(raw, "big")
    out = ""
    while n:
        n, r = divmod(n, 58)
        out = _B58[r] + out
    pad = len(raw) - len(raw.lstrip(b"\0"))
    return "1" * pad + out


def b58decode(text):
    n = 0
    for ch in text:
        n = n * 58 + _B58.index(ch)
    raw = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    pad = len(text) - len(text.lstrip("1"))
    return b"\0" * pad + raw


def find_cargo_build_sbf():
    env = os.environ.get("MERIDIAN_SOLANA_BIN")
    candidates = [Path(env)] if env else []
    found = shutil.which("cargo-build-sbf")
    if found:
        candidates.append(Path(found).parent)
    candidates.append(Path.home() / ".local" / "share" / "solana"
                      / "install" / "active_release" / "bin")
    for cand in candidates:
        exe = cand / "cargo-build-sbf"
        if exe.exists():
            return str(exe)
    return None


def build_program(timeout=1800):
    """Compile settlement-program/ to sBPF. Returns result dict;
    level 'not-built' with the reason when the toolchain is absent.
    First run downloads platform-tools and crates (network)."""
    exe = find_cargo_build_sbf()
    if not exe:
        return {"level": "not-built",
                "reason": "cargo-build-sbf not found; install the "
                          "Solana toolchain or set MERIDIAN_SOLANA_BIN"}
    r = subprocess.run([exe], cwd=PROGRAM_DIR, capture_output=True,
                       text=True, timeout=timeout)
    if r.returncode != 0 or not BUILT_SO.exists():
        return {"level": "not-built", "reason": "cargo-build-sbf failed",
                "stderr": (r.stdout + r.stderr)[-2000:]}
    return {"level": "built", "so_path": str(BUILT_SO),
            **elf_facts(BUILT_SO.read_bytes())}


def elf_facts(elf):
    return {"elf_bytes": len(elf),
            "elf_sha256": hashlib.sha256(elf).hexdigest(),
            "elf_magic_ok": elf[:4] == b"\x7fELF"
            and struct.unpack_from("<H", elf, 18)[0] == 247}  # EM_BPF


def settlement_elf():
    """ELF bytes from env override, fresh build, or checked-in
    copy, in that order; (bytes, source) or (None, reason)."""
    env = os.environ.get("MERIDIAN_SETTLEMENT_SO")
    for path, source in ((Path(env) if env else None, "env"),
                         (BUILT_SO, "target/deploy build"),
                         (CHECKED_IN_SO, "checked-in deploy/ copy")):
        if path and path.exists():
            return path.read_bytes(), source
    return None, "no settlement ELF; run build_program() with the " \
                 "Solana toolchain installed"


def _ix(program_role, accounts, data):
    return {"program_role": program_role,
            "accounts": [{"role": role, "signer": signer,
                          "writable": writable}
                         for role, signer, writable in accounts],
            "data_b64": base64.b64encode(data).decode()}


def settlement_scenario(elf, cap=1_000_000, settle_to=400_000):
    """createAccount -> open -> settle -> over-cap (refused) ->
    replay (no-op) -> close -> settle-after-close (refused) ->
    open with non-signer payer (refused)."""
    create = (struct.pack("<IQQ", 0, 2_000_000, CHANNEL_LEN)
              + PROGRAM_ID_BYTES)
    return {
        "payer_lamports": 2_000_000_000,
        "programs": {"settlement": {
            "address": b58encode(PROGRAM_ID_BYTES),
            "elf_b64": base64.b64encode(elf).decode()}},
        "addresses": {"system": validator.SYSTEM_PROGRAM,
                      "provider": b58encode(PROVIDER_BYTES)},
        "keypairs": ["channel"],
        "instructions": [
            _ix("system", [("payer", True, True),
                           ("channel", True, True)], create),
            _ix("settlement", [("payer", True, True),
                               ("provider", False, False),
                               ("channel", False, True)],
                b"\x00" + struct.pack("<Q", cap)),
            _ix("settlement", [("channel", False, True),
                               ("provider", False, False)],
                b"\x01" + struct.pack("<QQ", settle_to, 1)),
            _ix("settlement", [("channel", False, True),
                               ("provider", False, False)],
                b"\x01" + struct.pack("<QQ", cap + 1, 2)),
            # replay: nonce already seen, returns Ok, spent unchanged
            _ix("settlement", [("channel", False, True),
                               ("provider", False, False)],
                b"\x01" + struct.pack("<QQ", settle_to - 1, 1)),
            _ix("settlement", [("payer", True, True),
                               ("channel", False, True)], b"\x02"),
            _ix("settlement", [("channel", False, True),
                               ("provider", False, False)],
                b"\x01" + struct.pack("<QQ", settle_to + 100_000, 3)),
            _ix("settlement", [("provider", False, False),
                               ("provider", False, False),
                               ("channel", False, True)],
                b"\x00" + struct.pack("<Q", cap)),
        ],
    }


def parse_channel(data):
    return {
        "payer": b58encode(data[0:32]),
        "provider": b58encode(data[32:64]),
        "cap": struct.unpack_from("<Q", data, 64)[0],
        "spent": struct.unpack_from("<Q", data, 72)[0],
        "last_nonce": struct.unpack_from("<Q", data, 80)[0],
        "open": data[88],
    }


def demo_settlement(elf=None, cap=1_000_000, settle_to=400_000):
    source = "supplied"
    if elf is None:
        elf, source = settlement_elf()
        if elf is None:
            return {"level": "not-run", "reason": source}
    out = validator.run_scenario(
        settlement_scenario(elf, cap, settle_to))
    out["elf_source"] = source
    out.update(elf_facts(elf))
    if out["level"] == "litesvm":
        channel = out["accounts"]["channel"]
        out["channel"] = parse_channel(
            base64.b64decode(channel["data_b64"]))
        out["channel_owner"] = channel["owner"]
        out["channel_lamports"] = channel["lamports"]
        out["tx_ok"] = [r["ok"] for r in out["results"]]
        out["not"] = ["validator consensus", "test-validator",
                      "token/lamport escrow payout",
                      "deployed program"]
    return out


if __name__ == "__main__":
    if "--build" in sys.argv:
        print(json.dumps(build_program(), indent=2))
    print(json.dumps(demo_settlement(), indent=2, default=str))
