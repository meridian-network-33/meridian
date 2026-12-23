"""Bytecode bridge: model vs deployed ELF bytes, differentially.

Original to this repo. The gap this narrows: a model (Python mirror,
Lean statement's executable reading, hand-written spec) is normally
checked against another model, while the deployed program is only
hash-pinned (proof/chain.py). Neither says the model and the bytes
agree. This runs both on the same generated inputs:

  model side   a callable bytes -> int (expected r0)
  bytes side   the ELF's .text executed by proof/sbpf.py, input
               placed at offset 0 of flat memory, r1 = 0

and issues a receipt naming the exact ELF hash, how many inputs ran,
where they diverged (shrunk), and what was not checked.

Honest scope, stated on every receipt: this is differential testing,
not a proof. ``proved`` is empty. Agreement covers only the inputs
generated, only the .text paths they visited, and only under the
interpreter's flat-memory convention — no validator, no account
serialization (r1 points at raw input bytes here, not at serialized
accounts), no CPI, syscall semantics stubbed to 0 (any input that
hits a syscall is inconclusive, never counted as agreement), no
relocations or entrypoint handling (execution starts at .text
offset 0), no runtime CU metering. A divergence is a real finding:
model and bytes disagree on that input, under that convention. An
inconclusive input is neither agreement nor divergence and is never
smoothed into either.
"""
import base64
import hashlib
import importlib.util
import json
import random
import struct
from pathlib import Path

import chain
import sbpf

MASK = (1 << 64) - 1
# Input sits at memory offset 0; the interpreter's stack pointer is
# 0x10000 and stores land below it, so keep inputs clear of the stack.
MAX_INPUT = 0xF000
CONVENTION = ("input bytes at flat-memory offset 0, r1 = 0, rest of "
              "memory zero; compare model r0 vs interpreter r0 on "
              "clean exit with no syscalls")


# --- built-in reference models ---------------------------------------
# Small, exact, and only useful when the program really computes one
# of these over its raw input. Anything real wants --model-file.

def _u64le_first(data):
    return int.from_bytes(data[:8].ljust(8, b"\0"), "little")


MODELS = {
    "first-byte": lambda data: data[0] if data else 0,
    "len": lambda data: len(data),
    "sum-bytes": lambda data: sum(data) & MASK,
    "xor-bytes": lambda data: _xor(data),
    "u64le-first": _u64le_first,
    "zero": lambda data: 0,
}


def _xor(data):
    out = 0
    for b in data:
        out ^= b
    return out


def load_model(spec):
    """Load ``path.py:function`` as a model. Local code, run as-is:
    only point this at a file you trust, same as running it."""
    path, _, func = spec.rpartition(":")
    if not path or not func:
        raise ValueError("model spec must be path.py:function")
    mod_spec = importlib.util.spec_from_file_location(
        "bridge_model", path)
    if mod_spec is None or mod_spec.loader is None:
        raise ValueError(f"cannot load model file {path}")
    module = importlib.util.module_from_spec(mod_spec)
    mod_spec.loader.exec_module(module)
    fn = getattr(module, func, None)
    if not callable(fn):
        raise ValueError(f"{func} is not callable in {path}")
    return fn


# --- generated inputs -------------------------------------------------

_U64_EDGES = (0, 1, 2, 255, 256, (1 << 32) - 1, 1 << 32,
              (1 << 63) - 1, 1 << 63, MASK - 1, MASK)


def _edge_inputs(max_len):
    edges = [b"", b"\0", b"\x01", b"\xff", b"\x00" * 8,
             b"\xff" * 8, b"\x00" * 32, b"\xff" * 32,
             bytes(range(32))]
    edges += [struct.pack("<Q", v) for v in _U64_EDGES]
    edges += [struct.pack("<QQ", a, b)
              for a, b in ((0, 0), (1, MASK), (MASK, 1))]
    return [e for e in edges if len(e) <= max_len]


def generate_inputs(rounds=256, seed=20261223, max_len=64):
    """Deterministic inputs: edge cases first, then seeded mixes of
    random bytes, boundary u64 words, repeated bytes, small values.
    Duplicates removed, order kept; the receipt reports both the
    requested and the actually-run count."""
    if rounds < 1:
        raise ValueError("rounds must be >= 1")
    if not 0 <= max_len <= MAX_INPUT:
        raise ValueError(f"max_len must be within 0..{MAX_INPUT}")
    rng = random.Random(seed)
    out, seen = [], set()

    def add(data):
        if data not in seen and len(out) < rounds:
            seen.add(data)
            out.append(data)

    for edge in _edge_inputs(max_len):
        add(edge)
    attempts = 0
    while len(out) < rounds and attempts < rounds * 20:
        attempts += 1
        kind = rng.randrange(4)
        if kind == 0:
            data = bytes(rng.randrange(256)
                         for _ in range(rng.randrange(max_len + 1)))
        elif kind == 1:
            words = [rng.choice((*_U64_EDGES, rng.getrandbits(64)))
                     for _ in range(rng.randrange(1, 5))]
            data = b"".join(struct.pack("<Q", w) for w in words)
        elif kind == 2:
            data = bytes([rng.randrange(256)]) * rng.randrange(
                max_len + 1)
        else:
            data = bytes(rng.randrange(4)
                         for _ in range(rng.randrange(max_len + 1)))
        add(data[:max_len])
    return out


# --- one input, both sides --------------------------------------------

def _model_r0(model, data):
    value = model(data)
    if isinstance(value, dict):
        value = value.get("r0")
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"model returned non-int r0: {value!r}")
    return value & MASK


def run_one(text, model, data, max_steps=100000):
    """Classify one input: agree / diverge / inconclusive /
    model-error. Syscalls and non-exit halts are inconclusive: the
    interpreter stubbed or stopped, so r0 means nothing there."""
    memory = bytearray(max(0x20000, len(data)))
    memory[:len(data)] = data
    elf = sbpf.run_text(text, memory=bytes(memory), r1=0,
                        max_steps=max_steps)
    base = {"input_hex": data.hex(), "input_len": len(data),
            "elf_r0": elf["r0"], "halt": elf["halt"],
            "steps": elf["steps"], "syscalls": elf["syscalls"],
            "trace": elf["trace"]}
    try:
        base["model_r0"] = _model_r0(model, data)
    except Exception as exc:  # noqa: BLE001 - model is caller code;
        # its failure is a result to report, not a crash to hide
        base.update(outcome="model-error",
                    reason=f"{type(exc).__name__}: {exc}")
        return base
    if elf["syscalls"]:
        base.update(outcome="inconclusive",
                    reason="syscall hit; interpreter stubs it to 0, "
                           "semantics not executed")
    elif elf["halt"] != "exit":
        base.update(outcome="inconclusive",
                    reason=f"interpreter halted: {elf['halt']}")
    elif base["model_r0"] == elf["r0"]:
        base.update(outcome="agree", reason=None)
    else:
        base.update(outcome="diverge",
                    reason="model r0 != ELF r0 on clean exit")
    return base


def shrink_divergence(text, model, data, max_steps=100000,
                      budget=500):
    """Greedily drop/zero bytes while the input still diverges, so
    the receipt carries a small counterexample, not a blob."""
    def diverges(candidate):
        return run_one(text, model, candidate,
                       max_steps)["outcome"] == "diverge"

    if not diverges(data):
        return data
    data = bytearray(data)
    evals = 1
    changed = True
    while changed and evals < budget:
        changed = False
        for i in range(len(data)):
            if evals >= budget:
                break
            for trial in (bytes(data[:i]) + bytes(data[i + 1:]),
                          bytes(data[:i]) + b"\0" + bytes(data[i + 1:])):
                if trial == bytes(data):
                    continue
                evals += 1
                if diverges(trial):
                    data, changed = bytearray(trial), True
                    break
            if changed:
                break
    return bytes(data)


# --- the bridge --------------------------------------------------------

def _pin(actual_sha256, expected_sha256):
    if expected_sha256 is None:
        verdict = "pinned"
        note = ("hash recorded; a later receipt must name this exact "
                "hash or say the program changed")
    elif expected_sha256 == actual_sha256:
        verdict = "match"
        note = "bytes run are the bytes the pin names"
    else:
        verdict = "MISMATCH"
        note = ("bytes run differ from the pin — this receipt does "
                "not cover the pinned program")
    return {"verdict": verdict, "note": note,
            "bytecode_sha256": actual_sha256,
            "expected_sha256": expected_sha256}


def bridge(elf, model, model_name="custom", rounds=256,
           seed=20261223, max_len=64, expected_sha256=None,
           source=None, program_id=None, slot=None,
           upgrade_authority=None, pin=None, max_steps=100000,
           max_examples=5):
    """Run model vs ELF bytes on generated inputs; return a receipt.

    ``pin`` may carry a precomputed chain.tie() result (deployed
    path); otherwise the pin is computed from expected_sha256 here
    with the same verdict words chain.py uses.
    """
    parsed = sbpf.parse_elf(elf)
    text = parsed["text"]
    if not text:
        raise ValueError("ELF has no .text bytes to execute")
    elf_sha256 = hashlib.sha256(elf).hexdigest()
    pin = pin if pin is not None else _pin(elf_sha256,
                                           expected_sha256)
    inputs = generate_inputs(rounds=rounds, seed=seed,
                             max_len=max_len)
    counts = {"agree": 0, "diverge": 0, "inconclusive": 0,
              "model-error": 0}
    divergences, inconclusive = [], []
    visited, steps_total, steps_max = set(), 0, 0
    for data in inputs:
        result = run_one(text, model, data, max_steps)
        counts[result["outcome"]] += 1
        visited.update(result["trace"])
        steps_total += result["steps"]
        steps_max = max(steps_max, result["steps"])
        example = {k: result[k] for k in
                   ("input_hex", "input_len", "model_r0", "elf_r0",
                    "halt", "steps", "syscalls", "reason")
                   if k in result}
        if result["outcome"] == "diverge" \
                and len(divergences) < max_examples:
            divergences.append(example)
        elif result["outcome"] in ("inconclusive", "model-error") \
                and len(inconclusive) < max_examples:
            inconclusive.append(example)
    if divergences:
        first = bytes.fromhex(divergences[0]["input_hex"])
        small = shrink_divergence(text, model, first, max_steps)
        shrunk = run_one(text, model, small, max_steps)
        divergences[0]["shrunk_input_hex"] = small.hex()
        divergences[0]["shrunk_model_r0"] = shrunk.get("model_r0")
        divergences[0]["shrunk_elf_r0"] = shrunk["elf_r0"]
    total_insns = len(text) // 8
    if counts["diverge"]:
        verdict = "diverge"
    elif counts["inconclusive"] or counts["model-error"]:
        verdict = "inconclusive"
    elif counts["agree"]:
        verdict = "agree-on-exercised"
    else:
        verdict = "no-inputs"
    ok = verdict == "agree-on-exercised" \
        and pin["verdict"] != "MISMATCH"
    receipt = {
        "kind": "bytecode-bridge",
        "verdict": verdict,
        "ok": ok,
        "source": source,
        "program_id": program_id,
        "slot": slot,
        "upgrade_authority": upgrade_authority,
        "elf_sha256": elf_sha256,
        "elf_len": len(elf),
        "text_sha256": hashlib.sha256(text).hexdigest(),
        "text_len": len(text),
        "sections": parsed["sections"],
        "pin": pin,
        "model": {"name": model_name, "convention": CONVENTION},
        "inputs": {"seed": seed, "requested": rounds,
                   "run": len(inputs), "max_len": max_len,
                   "generator": "edge cases + seeded random/"
                                "boundary-u64/repeated/small-byte "
                                "mix, duplicates removed"},
        "results": counts,
        "divergences": divergences,
        "inconclusive_examples": inconclusive,
        "coverage": {
            "instructions_total": total_insns,
            "instructions_visited": len(visited),
            "visited_pct": round(100.0 * len(visited)
                                 / total_insns, 2)
            if total_insns else 0.0,
            "steps_total": steps_total, "steps_max": steps_max,
            "note": "visited = distinct .text instruction offsets "
                    "executed across all inputs; unvisited paths "
                    "say nothing either way"},
        "proved": [],
        "proved_note": "nothing: differential testing over "
                       "generated inputs is not a proof, and the "
                       "model itself is assumed, not verified",
        "exercised": [
            f"model vs ELF .text via the sBPF interpreter on "
            f"{len(inputs)} generated inputs (seed {seed}): "
            f"{counts['agree']} agree, {counts['diverge']} "
            f"diverge, {counts['inconclusive']} inconclusive, "
            f"{counts['model-error']} model-error",
            f"{len(visited)}/{total_insns} .text instructions "
            f"visited",
            f"ELF pinned by sha256 {elf_sha256} "
            f"(pin verdict: {pin['verdict']})"],
        "unchecked": [
            "validator execution — the interpreter is not Solana",
            "account serialization: r1 points at raw input bytes "
            "here, not serialized accounts, so entrypoint parsing "
            "of real accounts is unexercised",
            "CPI and syscall semantics (stubbed to 0; inputs "
            "hitting one are inconclusive, not agreement)",
            "relocations, dynamic symbols, entrypoint selection — "
            "execution starts at .text offset 0",
            "memory regions, permissions, and stack layout beyond "
            "the flat image and r10 = 0x10000 convention",
            "runtime CU metering and compute-budget failure",
            "inputs outside the generated set and distribution, "
            "and .text paths no generated input visited",
            "the model itself — agreement with a wrong model "
            "proves nothing about intent",
            "bytes changing after this run: an upgrade authority "
            "can replace the program; this receipt names one hash"],
        "not_an_audit": True,
    }
    receipt["receipt_id"] = hashlib.sha256(
        json.dumps(receipt, sort_keys=True).encode()).hexdigest()
    return receipt


def bridge_file(path, model, model_name="custom", **kw):
    return bridge(Path(path).read_bytes(), model,
                  model_name=model_name, source=str(path), **kw)


# --- deployed bytes -----------------------------------------------------

def fetch_deployed(program_id, url=chain.RPC_DEFAULT):
    """Deployed ELF bytes + chain.py-shaped info, read live.

    chain.program_bytes() returns only the hash; the bridge needs
    the bytes themselves, so this reuses chain's account fetch and
    loader parsing and returns both. The hash here is over the same
    byte range chain.py hashes, so pins are interchangeable.
    """
    acct, slot = chain._account(program_id, url)
    if acct is None:
        raise ValueError(f"no account at {program_id}")
    data = base64.b64decode(acct["data"][0])
    parsed = chain.parse_program_account(acct["owner"], data)
    info = {"program_id": program_id, "found": True, "slot": slot,
            "owner": acct["owner"], "executable": acct["executable"],
            "loader": parsed["loader"], "upgrade_authority": None,
            "deployed_slot": None}
    if parsed["loader"] == "upgradeable" \
            and parsed.get("programdata"):
        pd_acct, _ = chain._account(parsed["programdata"], url)
        pd = chain.parse_programdata(
            base64.b64decode(pd_acct["data"][0]))
        elf = pd["elf"]
        info["programdata"] = parsed["programdata"]
        info["upgrade_authority"] = pd["upgrade_authority"]
        info["deployed_slot"] = pd["deployed_slot"]
    else:
        elf = data
    info["bytecode_len"] = len(elf)
    info["bytecode_sha256"] = hashlib.sha256(elf).hexdigest()
    info["is_elf"] = elf[:4] == b"\x7fELF"
    return elf, info


def bridge_deployed(program_id, model, model_name="custom",
                    url=chain.RPC_DEFAULT, expected_sha256=None,
                    fetched=None, **kw):
    """Fetch (or accept fetched ``(elf, info)``), pin via
    chain.tie(), then bridge. ``fetched`` keeps tests off-network."""
    elf, info = fetched if fetched is not None else fetch_deployed(
        program_id, url)
    pin = chain.tie(program_id, expected_sha256, fetched=info)
    return bridge(elf, model, model_name=model_name,
                  source=f"deployed:{program_id}",
                  program_id=program_id, slot=info.get("slot"),
                  upgrade_authority=info.get("upgrade_authority"),
                  pin=pin, **kw)
