"""Memo bridge: Lean model vs deployed Memo ELF, differentially.

Lock-in step 2 (2026-12-24). The model is proof/Memo.lean: an
instruction is accepted exactly when every account passed is a
signer and the instruction data is well-formed UTF-8 (strict:
overlong forms, surrogates, and code points above U+10FFFF
reject). Zero accounts is accepted. This module is the Python
mirror of that model's `validUtf8` table, plus the harness that
runs it against the real deployed Memo ELF bytes in LiteSVM
(proof/litesvm_bridge.py) and assembles one receipt.

Honest labels, stated on the receipt:
  proved     the Lean theorems about the model, only when the
             local Lean kernel check passes in this run.
  exercised  differential agreement between the mirror and the
             pinned ELF on generated + curated inputs in LiteSVM,
             the mirror against Python's UTF-8 decoder, and a
             three-way leg (model vs local sBPF interpreter vs
             LiteSVM) comparing ok and error kind, with real
             interpreter instruction/branch coverage and
             entrypoint-mutant sensitivity.
  unchecked  equivalence of the ELF to the model (no formal sBPF
             semantics in this repo; the interpreter is Python,
             differentially pinned, not proved), validator
             execution, CU/heap resource limits, and every
             input not run.

Differential agreement is not a proof that the ELF implements
the model. It is the furthest verifiable step today, and the
receipt names the remaining obligations exactly.
"""
import hashlib
import json
import sys
from pathlib import Path

import bridge
import chain
import litesvm_bridge as lb
import proofseat
import sbpf
import validator

HERE = Path(__file__).resolve().parent
MEMO_PROGRAM_ID = "MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr"
# Pinned by proof/receipts/memo-v2-2026-12-23.json; immutable
# loader, no upgrade authority, so this hash should never move.
MEMO_ELF_SHA256 = ("f520eaf096361abbb9639ea4dc3e5388a87b9330e"
                   "121f476607b87c46ef67954")

LEAN_THEOREMS = [
    "memo_accepts_iff: acceptance iff every account is a signer "
    "and the data is well-formed UTF-8 (model)",
    "memo_unsigned_rejected: any unsigned account rejects (model)",
    "memo_no_accounts: zero accounts reduces to the UTF-8 check "
    "(model)",
    "ascii_valid / ascii_memo_accepted: pure ASCII always "
    "well-formed, always accepted with signer accounts (model)",
    "invalid_lead_rejected: continuation/overlong/0xF5+ lead "
    "byte rejects the whole input (model)",
    "memo_step_identity: the model writes no account state",
    "strictness witnesses by kernel decide: overlong, surrogate, "
    "above-U+10FFFF and truncated sequences reject; boundary "
    "code points accept (model)",
    "memo_accepts_append / memo_accepts_reverse / "
    "memo_accepts_duplicate: account grouping, order and "
    "duplication cannot change the verdict (model)",
    "valid_utf8_cons_ascii / valid_utf8_ascii_prefix: an ASCII "
    "prefix is transparent to the UTF-8 verdict (model)",
    "lone_lead_rejected: a lone multi-byte lead byte always "
    "rejects (model)",
    "memo_invalid_data_rejected: invalid UTF-8 rejects whatever "
    "the account list is (model)",
    "e0_second_byte_rejected / ed_second_byte_rejected / "
    "f0_second_byte_rejected / f4_second_byte_rejected: the "
    "restricted second-byte ranges reject as general rules, "
    "not only as witnesses (model)",
]

REMAINING_OBLIGATIONS = [
    "formal sBPF semantics: the local interpreter "
    "(proof/sbpf.py run_program) executes the pinned ELF with "
    "v0 relocations, region memory and internal calls, and is "
    "differentially pinned to LiteSVM on the three-way inputs, "
    "but it is Python, not a proved semantics; model-to-ELF "
    "equivalence for all inputs is not proved",
    "the deployed program's UTF-8 check is assumed to be the "
    "strict table in Memo.lean; agreement is exercised on "
    "generated/curated inputs and against Python's decoder, "
    "not proved for all byte strings against the ELF",
    "error kind (MissingRequiredSignature before "
    "InvalidInstructionData) is exercised on the three-way, "
    "curated and signer-matrix rows, not stated in the Lean "
    "model yet",
    "log lines are compared byte for byte only where the "
    "three-way receipt counts them; log truncation/escaping "
    "beyond those rows is unchecked",
    "validator execution: LiteSVM is a local VM, not consensus; "
    "the interpreter is not LiteSVM (no CPI, no CU metering, "
    "stack gaps not faulted, unknown syscalls fault by name)",
    "compute-unit and heap resource limits: somewhere in "
    "signer-count x memo-length space the ELF can fail where "
    "the model accepts; that boundary is unchecked",
    "mutants are entrypoint mutants (always-accept / "
    "always-reject patched at the entrypoint) plus a mutated "
    "model, not signer-branch or UTF-8-branch mutants of the "
    "ELF; they prove harness sensitivity, nothing about the "
    "deployed bytes",
]


# --- Python mirror of Memo.lean validUtf8 --------------------------

def _tail_ok(lo, hi, extra, rest):
    """Mirror of Memo.lean tailOk: second byte in [lo, hi], then
    `extra` plain continuation bytes. Returns remaining bytes or
    None."""
    if not rest or not lo <= rest[0] <= hi:
        return None
    rest = rest[1:]
    for _ in range(extra):
        if not rest or not 0x80 <= rest[0] <= 0xBF:
            return None
        rest = rest[1:]
    return rest


def _decode_one(data):
    """Mirror of Memo.lean decodeOne. Remaining bytes or None."""
    if not data:
        return None
    b, rest = data[0], data[1:]
    if b < 0x80:
        return rest
    if 0xC2 <= b <= 0xDF:
        return _tail_ok(0x80, 0xBF, 0, rest)
    if b == 0xE0:
        return _tail_ok(0xA0, 0xBF, 1, rest)
    if 0xE1 <= b <= 0xEC or b in (0xEE, 0xEF):
        return _tail_ok(0x80, 0xBF, 1, rest)
    if b == 0xED:
        return _tail_ok(0x80, 0x9F, 1, rest)
    if b == 0xF0:
        return _tail_ok(0x90, 0xBF, 2, rest)
    if 0xF1 <= b <= 0xF3:
        return _tail_ok(0x80, 0xBF, 2, rest)
    if b == 0xF4:
        return _tail_ok(0x80, 0x8F, 2, rest)
    return None


def valid_utf8(data):
    """Mirror of Memo.lean validUtf8 (fuel = len + 1)."""
    fuel = len(data) + 1
    while data:
        if fuel == 0:
            return False
        fuel -= 1
        rest = _decode_one(data)
        if rest is None:
            return False
        data = rest
    return True


def memo_accepts(signers, data):
    """Mirror of Memo.lean memoAccepts: every account a signer
    and the data strict UTF-8."""
    return all(signers) and valid_utf8(data)


def memo_model(data):
    """Bridge model for the signer-account fixture: predict ok
    exactly when the data is well-formed UTF-8. The fixture
    passes one signer account (the payer), so the signer leg of
    the model is satisfied by construction; the unsigned and
    zero-account legs are exercised separately in curated runs.
    """
    return {"ok": valid_utf8(data)}


MISSING_SIGNATURE = "MissingRequiredSignature"
INVALID_DATA = "InvalidInstructionData"


def memo_model_full(signers, data):
    """Model outcome with error kind. Signer precedence: any
    unsigned account rejects as MissingRequiredSignature before
    the data is looked at; only then does invalid UTF-8 reject
    as InvalidInstructionData. Exercised against the ELF, not
    yet stated in Memo.lean."""
    if not all(signers):
        return {"ok": False, "error_kind": MISSING_SIGNATURE}
    if not valid_utf8(data):
        return {"ok": False, "error_kind": INVALID_DATA}
    return {"ok": True, "error_kind": None}


def interpreter_error_kind(out):
    """Interpreter outcome -> (ok, error_kind). The deployed
    program returns the runtime error code shifted into the
    high half of r0: 8 = MissingRequiredSignature,
    3 = InvalidInstructionData."""
    if out.get("fault"):
        return False, out["fault"]
    r0 = out.get("r0", 0)
    if out.get("halt") == "exit" and r0 == 0:
        return True, None
    if r0 == 8 << 32:
        return False, MISSING_SIGNATURE
    if r0 == 3 << 32:
        return False, INVALID_DATA
    return False, f"r0:{r0:#x}"


def litesvm_error_kind(result):
    """LiteSVM batch result -> (ok, error_kind), naming only
    the two kinds the model states; anything else is reported
    as the raw error, never smoothed into a model kind."""
    if result.get("ok"):
        return True, None
    err = result.get("err") or ""
    for kind in (MISSING_SIGNATURE, INVALID_DATA):
        if kind in err:
            return False, kind
    return False, err or "unknown-error"


# Curated inputs: boundaries the generator rarely hits. Each is
# (label, data). Expected ok comes from the model, never by hand.
CURATED = [
    ("empty", b""),
    ("ascii", b"hello meridian"),
    ("two-byte", "héllo".encode()),
    ("three-byte", "€uro".encode()),
    ("four-byte", "squid \U0001f991".encode()),
    ("min-two-byte", b"\xc2\x80"),
    ("min-three-byte", b"\xe0\xa0\x80"),
    ("max-before-surrogates", b"\xed\x9f\xbf"),
    ("min-after-surrogates", b"\xee\x80\x80"),
    ("max-codepoint", b"\xf4\x8f\xbf\xbf"),
    ("overlong-nul", b"\xc0\x80"),
    ("overlong-two-byte", b"\xc1\xbf"),
    ("overlong-three-byte", b"\xe0\x80\x80"),
    ("surrogate", b"\xed\xa0\x80"),
    ("above-max", b"\xf4\x90\x80\x80"),
    ("lead-f5", b"\xf5\x80\x80\x80"),
    ("continuation-lead", b"\x80abc"),
    ("truncated-two", b"\xc2"),
    ("truncated-three", b"\xe2\x82"),
    ("truncated-four", b"\xf0\x9f\xa6"),
    ("valid-then-invalid", b"ok \xff no"),
    ("nul-bytes", b"a\x00b"),
    ("long-ascii", b"a" * 500),
]


def run_curated(elf, runner=None):
    """Curated inputs through LiteSVM, signer fixture, plus the
    unsigned-account and zero-account legs on one valid memo.
    Returns rows with model expectation vs actual ok."""
    cases = [{"instruction_data": data, "account_data": b"",
              "account_lamports": 1_000_000,
              "account_writable": True}
             for _, data in CURATED]
    if runner is not None:
        batch = runner(elf, cases, {"data_address":
                                    lb.DEFAULT_DATA_ADDRESS})
    else:
        batch = validator.run_program_batch(
            elf, cases, MEMO_PROGRAM_ID, lb.DEFAULT_DATA_ADDRESS,
            layout=("payer",))
    rows = []
    if batch.get("level") == "litesvm":
        for (label, data), result in zip(CURATED, batch["results"],
                                         strict=True):
            model = memo_model_full((True,), data)
            actual_ok, actual_kind = litesvm_error_kind(result)
            rows.append({
                "label": label, "input_hex": data.hex(),
                "model_ok": model["ok"],
                "actual_ok": actual_ok,
                "model_error_kind": model["error_kind"],
                "actual_error_kind": actual_kind,
                "error": result.get("err"),
                "compute_units": result.get("compute_units"),
                "agree": model["ok"] == actual_ok,
                "agree_error_kind":
                    model["error_kind"] == actual_kind,
            })
    legs = {}
    if runner is None and batch.get("level") == "litesvm":
        case = [{"instruction_data": b"hi", "account_data": b"",
                 "account_lamports": 1_000_000,
                 "account_writable": False}]
        unsigned = validator.run_program_batch(
            elf, case, MEMO_PROGRAM_ID, lb.DEFAULT_DATA_ADDRESS,
            layout=("data", "payer"))
        zero = validator.run_program_batch(
            elf, case, MEMO_PROGRAM_ID, lb.DEFAULT_DATA_ADDRESS,
            layout=())
        legs = {
            "unsigned_account_rejected": {
                "actual_ok": bool(unsigned["results"][0].get("ok")),
                "error": unsigned["results"][0].get("err"),
                "model_ok": False},
            "zero_accounts_accepted": {
                "actual_ok": bool(zero["results"][0].get("ok")),
                "error": zero["results"][0].get("err"),
                "model_ok": True},
        }
    return {"level": batch.get("level"), "rows": rows, "legs": legs}


# Signer-set matrix: the account-list leg of the model, run
# against the ELF. Each row is (label, signers, layout, kwargs);
# every row runs on a valid and an invalid memo, expected from
# memo_accepts, never by hand. "data" is a second account that
# signs only with data_signer; the extra account never signs.
_EXTRA_UNSIGNED = {
    "address": None,  # filled from chain.b58encode below
    "owner": "11111111111111111111111111111111",
    "lamports": 1_000_000, "data": b"", "writable": False,
}
SIGNER_MATRIX = [
    ("zero-accounts", (), (), {}),
    ("one-signer", (True,), ("payer",), {}),
    ("duplicate-signer", (True, True), ("payer", "payer"), {}),
    ("unsigned-first", (False, True), ("data", "payer"), {}),
    ("unsigned-second", (True, False), ("payer", "data"), {}),
    ("two-signers", (True, True), ("data", "payer"),
     {"data_signer": True,
      "data_seed": b"meridian memo matrix data signer"}),
    ("signer-plus-extra-unsigned", (True, False), ("payer",),
     {"extra_accounts": ("extra",)}),
]


def run_signer_matrix(elf, runner=None):
    """Signer matrix vs the ELF in LiteSVM. With a fake runner
    (tests) each layout batch is answered by the runner."""
    rows = []
    for label, signers, layout, kwargs in SIGNER_MATRIX:
        kwargs = dict(kwargs)
        if kwargs.get("extra_accounts") == ("extra",):
            extra = dict(_EXTRA_UNSIGNED)
            extra["address"] = chain.b58encode(bytes([9]) * 32)
            kwargs["extra_accounts"] = (extra,)
        cases = [{"instruction_data": data, "account_data": b"",
                  "account_lamports": 1_000_000,
                  "account_writable": False}
                 for data in (b"hi meridian", b"\xc0\x80")]
        if runner is not None:
            batch = runner(elf, cases, {
                "data_address": lb.DEFAULT_DATA_ADDRESS,
                "layout": layout, "signers": signers})
        else:
            batch = validator.run_program_batch(
                elf, cases, MEMO_PROGRAM_ID,
                lb.DEFAULT_DATA_ADDRESS, layout=layout, **kwargs)
        if batch.get("level") != "litesvm":
            return {"level": batch.get("level"), "rows": rows,
                    "reason": batch.get("reason")}
        for case, result in zip(cases, batch["results"],
                                strict=True):
            model = memo_model_full(
                signers, case["instruction_data"])
            actual_ok, actual_kind = litesvm_error_kind(result)
            rows.append({
                "label": label,
                "signers": list(signers),
                "data_hex": case["instruction_data"].hex(),
                "model_ok": model["ok"],
                "actual_ok": actual_ok,
                "model_error_kind": model["error_kind"],
                "actual_error_kind": actual_kind,
                "error": result.get("err"),
                "agree": model["ok"] == actual_ok,
                "agree_error_kind":
                    model["error_kind"] == actual_kind,
            })
    return {"level": "litesvm", "rows": rows}


def _matrix_kwargs(kwargs):
    kwargs = dict(kwargs)
    if kwargs.get("extra_accounts") == ("extra",):
        extra = dict(_EXTRA_UNSIGNED)
        extra["address"] = chain.b58encode(bytes([9]) * 32)
        kwargs["extra_accounts"] = (extra,)
    return kwargs


def _serialize_input(program_key, accounts, data):
    """Runtime input serialization for the interpreter leg.

    Delegates to validator.serialize_input, whose duplicate
    accounts occupy an 8-byte slot (dup marker + 7 pad bytes),
    which is what deployed deserializers expect.
    """
    return validator.serialize_input(program_key, accounts, data)


def _interp_accounts(layout, signers, kwargs, batch):
    """Serialized-input accounts matching a LiteSVM layout, so
    the interpreter sees the same signer flags (and, when the
    batch reports them, the same keys, so Signed-by log lines
    are comparable byte for byte)."""
    def key(address, fallback):
        try:
            raw = chain.b58decode(address) if address else b""
        except Exception:  # noqa: BLE001 - fixture address
            raw = b""
        return raw if len(raw) == 32 else fallback
    keys = {
        "payer": key((batch or {}).get("payer_address"),
                     bytes([1]) * 32),
        "data": key((batch or {}).get("data_address"),
                    bytes([2]) * 32),
        "extra": bytes([9]) * 32,
    }
    names = list(layout)
    if kwargs.get("extra_accounts"):
        names.append("extra")
    program_key = chain.b58decode(MEMO_PROGRAM_ID)
    accounts = []
    for name, signer in zip(names, signers, strict=True):
        accounts.append({
            "key": keys[name],
            "owner": program_key if name == "data" else bytes(32),
            "lamports": 1_000_000, "data": b"",
            "is_signer": bool(signer),
            "is_writable": name == "payer",
            "executable": False, "rent_epoch": 0})
    return accounts


def _three_way_groups(rounds, seed, generated_subset=64):
    """(label, signers, layout, kwargs, [(row_label, data)])
    groups: curated (one signer), signer matrix, and the first
    generated_subset of the differential's generated inputs."""
    groups = [("curated", (True,), ("payer",), {},
               [(label, data) for label, data in CURATED])]
    for label, signers, layout, kwargs in SIGNER_MATRIX:
        groups.append((f"matrix:{label}", signers, layout,
                       _matrix_kwargs(kwargs),
                       [(label, b"hi meridian"),
                        (label, b"\xc0\x80")]))
    generated = bridge.generate_inputs(
        rounds=rounds, seed=seed, max_len=64)[:generated_subset]
    groups.append(("generated", (True,), ("payer",), {},
                   [(f"generated-{i}", data)
                    for i, data in enumerate(generated)]))
    return groups


def run_three_way(elf, rounds=256, seed=20261224, runner=None,
                  generated_subset=64):
    """Model vs local interpreter vs LiteSVM on the same
    inputs, comparing ok and error kind on every row.
    Interpreter coverage is the union over these rows."""
    loaded = sbpf.load_program(elf)
    program_key = chain.b58decode(MEMO_PROGRAM_ID)
    rows = []
    visited, branch_outcomes = set(), {}
    syscalls = {}
    steps_total = steps_max = 0
    level = "litesvm"
    for group, signers, layout, kwargs, cases in \
            _three_way_groups(rounds, seed, generated_subset):
        batch_cases = [{"instruction_data": data,
                        "account_data": b"",
                        "account_lamports": 1_000_000,
                        "account_writable": False}
                       for _label, data in cases]
        if runner is not None:
            batch = runner(elf, batch_cases, {
                "data_address": lb.DEFAULT_DATA_ADDRESS,
                "layout": layout, "signers": signers})
        else:
            batch = validator.run_program_batch(
                elf, batch_cases, MEMO_PROGRAM_ID,
                lb.DEFAULT_DATA_ADDRESS, layout=layout, **kwargs)
        if batch.get("level") != "litesvm":
            level = batch.get("level")
            return {"level": level, "rows": rows,
                    "reason": batch.get("reason")}
        accounts = _interp_accounts(layout, signers, kwargs, batch)
        for (label, data), result in zip(
                cases, batch["results"], strict=True):
            model = memo_model_full(signers, data)
            buf = _serialize_input(
                program_key, accounts, data)
            out = sbpf.run_program(loaded, buf)
            interp_ok, interp_kind = interpreter_error_kind(out)
            live_ok, live_kind = litesvm_error_kind(result)
            live_logs = [line[len("Program log: "):]
                         for line in (result.get("logs") or [])
                         if line.startswith("Program log: ")]
            visited.update(out["visited_pcs"])
            for pc, seen in out["branch_outcomes"].items():
                branch_outcomes.setdefault(pc, set()).update(seen)
            for name, count in out["syscalls"].items():
                syscalls[name] = syscalls.get(name, 0) + count
            steps_total += out["steps"]
            steps_max = max(steps_max, out["steps"])
            rows.append({
                "group": group, "label": label,
                "signers": list(signers),
                "data_hex": data.hex(),
                "model": model,
                "interpreter": {"ok": interp_ok,
                                "error_kind": interp_kind,
                                "r0": out["r0"],
                                "halt": out["halt"],
                                "fault": out["fault"],
                                "steps": out["steps"],
                                "visited_count":
                                    out["visited_count"],
                                "syscalls": out["syscalls"],
                                "logs": out["logs"]},
                "litesvm": {"ok": live_ok,
                            "error_kind": live_kind,
                            "error": result.get("err"),
                            "compute_units":
                                result.get("compute_units"),
                            "logs": live_logs},
                "agree": (model["ok"] == interp_ok == live_ok
                          and model["error_kind"] == interp_kind
                          == live_kind),
                "logs_agree": out["logs"] == live_logs,
            })
    starts = set(sbpf.instruction_starts(loaded["text"]))
    both = sum(1 for seen in branch_outcomes.values()
               if len(seen) == 2)
    coverage = {
        "instructions_counted": loaded["instructions_counted"],
        "instructions_visited": len(visited & starts),
        "visited_pct": round(
            100.0 * len(visited & starts)
            / loaded["instructions_counted"], 2)
        if loaded["instructions_counted"] else 0.0,
        "branch_sites_total": len(loaded["branch_sites"]),
        "branch_sites_visited": len(branch_outcomes),
        "branch_sites_both_outcomes": both,
        "steps_total": steps_total, "steps_max": steps_max,
        "syscalls_hit": syscalls,
        "relocations_applied": loaded["relocations_applied"],
        "unresolved_relocations":
            loaded["unresolved_relocations"],
        "note": "interpreter union over the three-way rows; "
                "lddw counts once; not a LiteSVM PC trace",
    }
    return {"level": level, "rows": rows, "coverage": coverage,
            "agree": sum(1 for r in rows if r["agree"]),
            "total": len(rows),
            "logs_agree": sum(1 for r in rows if r["logs_agree"])}


def _patch_entrypoint(elf, r0_value):
    """Entrypoint mutant: load r0 with <value>, then exit,
    patched over the first instruction slots at the
    entrypoint (mov+exit, or lddw+exit for a 64-bit value)."""
    loaded = sbpf.load_program(elf)
    off = loaded["text_offset"] + loaded["entry_pc"] * 8
    mutant = bytearray(elf)
    if -(1 << 31) <= r0_value < (1 << 31):
        mutant[off:off + 8] = sbpf.encode(0xB7, 0, 0, 0, r0_value)
        mutant[off + 8:off + 16] = sbpf.encode(0x95)
    else:
        lo = r0_value & 0xFFFFFFFF
        hi = (r0_value >> 32) & 0xFFFFFFFF
        mutant[off:off + 8] = sbpf.encode(
            0x18, 0, 0, 0, lo - (1 << 32) if lo >= (1 << 31) else lo)
        mutant[off + 8:off + 16] = sbpf.encode(
            0, 0, 0, 0, hi - (1 << 32) if hi >= (1 << 31) else hi)
        mutant[off + 16:off + 24] = sbpf.encode(0x95)
    return bytes(mutant)


def _valid_utf8_accepting_surrogates(data):
    try:
        data.decode("utf-8", "surrogatepass")
        return True
    except UnicodeDecodeError:
        return False


def run_mutants(elf, rounds=256, seed=20261224):
    """Harness sensitivity: two entrypoint mutants of the ELF
    (always-accept, always-reject) run through the interpreter
    against the model, and a mutated model that accepts UTF-8
    surrogates run against the real ELF in the interpreter.
    A mutant is killed when at least one row diverges. These
    are entrypoint mutants, not signer-branch mutants."""
    program_key = chain.b58decode(MEMO_PROGRAM_ID)
    cases = []
    for group, signers, layout, kwargs, group_cases in \
            _three_way_groups(rounds, seed):
        accounts = _interp_accounts(layout, signers, kwargs, None)
        for label, data in group_cases:
            cases.append((group, label, signers, accounts, data))
    curated_matrix = [c for c in cases
                      if not c[0].startswith("generated")]
    mutants = []
    for name, r0_value in (
            ("entrypoint-always-accept", 0),
            # InvalidInstructionData, the program's own code.
            ("entrypoint-always-reject", 3 << 32)):
        loaded = sbpf.load_program(_patch_entrypoint(elf, r0_value))
        divergences = []
        for group, label, signers, accounts, data in \
                curated_matrix:
            model = memo_model_full(signers, data)
            out = sbpf.run_program(
                loaded, _serialize_input(
                    program_key, accounts, data))
            ok, kind = interpreter_error_kind(out)
            if (ok, kind) != (model["ok"], model["error_kind"]):
                divergences.append({
                    "group": group, "label": label,
                    "signers": list(signers),
                    "data_hex": data.hex(),
                    "model": model,
                    "mutant": {"ok": ok, "error_kind": kind}})
        mutants.append({
            "name": name, "kind": "entrypoint-mutant",
            "rows": len(curated_matrix),
            "divergences": len(divergences),
            "killed": bool(divergences),
            "first_divergence":
                divergences[0] if divergences else None})
    loaded = sbpf.load_program(elf)
    divergences = []
    for group, label, signers, accounts, data in cases:
        if not all(signers):
            mutant_model = {"ok": False,
                            "error_kind": MISSING_SIGNATURE}
        elif not _valid_utf8_accepting_surrogates(data):
            mutant_model = {"ok": False,
                            "error_kind": INVALID_DATA}
        else:
            mutant_model = {"ok": True, "error_kind": None}
        out = sbpf.run_program(
            loaded, _serialize_input(
                program_key, accounts, data))
        ok, kind = interpreter_error_kind(out)
        if (ok, kind) != (mutant_model["ok"],
                          mutant_model["error_kind"]):
            divergences.append({
                "group": group, "label": label,
                "signers": list(signers), "data_hex": data.hex(),
                "mutant_model": mutant_model,
                "interpreter": {"ok": ok, "error_kind": kind}})
    mutants.append({
        "name": "model-accepts-surrogates",
        "kind": "mutated-model", "rows": len(cases),
        "divergences": len(divergences),
        "killed": bool(divergences),
        "first_divergence":
            divergences[0] if divergences else None})
    return {"mutants": mutants,
            "killed": sum(1 for m in mutants if m["killed"]),
            "total": len(mutants)}


def memo_bridge_receipt(elf, info=None, rounds=256, seed=20261224,
                        runner=None, lean_audit=None):
    """Assemble the Memo bridge receipt: LiteSVM differential
    (generated inputs) + curated batch + Lean kernel audit.
    `info` is bridge.fetch_deployed-shaped; without it the ELF
    is pinned against MEMO_ELF_SHA256."""
    pin = None
    if info is not None:
        pin = chain.tie(MEMO_PROGRAM_ID, MEMO_ELF_SHA256,
                        fetched=info)
    diff = lb.bridge_litesvm(
        elf, memo_model, model_name="memo-lean-mirror",
        rounds=rounds, seed=seed, max_len=64,
        expected_sha256=MEMO_ELF_SHA256,
        source=f"deployed:{MEMO_PROGRAM_ID}",
        program_id=MEMO_PROGRAM_ID,
        slot=(info or {}).get("slot"),
        upgrade_authority=(info or {}).get("upgrade_authority"),
        pin=pin, layout=("payer",), runner=runner)
    curated = run_curated(elf, runner=runner)
    signer_matrix = run_signer_matrix(elf, runner=runner)
    three_way = run_three_way(elf, rounds=rounds, seed=seed,
                              runner=runner)
    mutants = run_mutants(elf, rounds=rounds, seed=seed)
    matrix_agree = sum(1 for r in signer_matrix["rows"]
                       if r["agree"])
    audit = lean_audit if lean_audit is not None else \
        proofseat.audit_lean([HERE / "Memo.lean"])
    kernel = audit["kernel"]
    proved = list(LEAN_THEOREMS) if (
        kernel.get("checked") and kernel.get("ok")
        and not audit["escapes"]) else []
    curated_agree = sum(1 for r in curated["rows"] if r["agree"])
    receipt = {
        "kind": "memo-bridge",
        "program_id": MEMO_PROGRAM_ID,
        "elf_sha256": hashlib.sha256(elf).hexdigest(),
        "elf_len": len(elf),
        "pin": diff["pin"],
        "slot": (info or {}).get("slot"),
        "upgrade_authority": (info or {}).get("upgrade_authority"),
        "model": {
            "lean_file": "proof/Memo.lean",
            "mirror": "proof/memo_bridge.py valid_utf8",
            "rule": "accept iff every account is a signer and "
                    "instruction data is strict UTF-8; zero "
                    "accounts accepted; no state written",
        },
        "lean_audit": audit,
        "differential_generated": {
            "verdict": diff["verdict"], "results": diff["results"],
            "inputs": diff["inputs"], "coverage": diff["coverage"],
            "divergences": diff["divergences"],
            "runtime": diff["runtime"],
        },
        "curated": curated,
        "signer_matrix": signer_matrix,
        "three_way": three_way,
        "mutants": mutants,
        "proved": proved,
        "proved_note": (
            "Lean theorems about the model only, kernel-checked "
            "in this run. Nothing here proves the ELF implements "
            "the model."
            if proved else
            "nothing: Lean kernel check did not pass in this "
            "run, so no theorem is claimed"),
        "exercised": [
            f"model mirror vs deployed Memo ELF in LiteSVM on "
            f"{diff['inputs']['generated']} generated inputs "
            f"(seed {seed}): {diff['results']['agree']} agree, "
            f"{diff['results']['diverge']} diverge, "
            f"{diff['results']['inconclusive']} inconclusive",
            f"curated boundary inputs in LiteSVM: "
            f"{curated_agree}/{len(curated['rows'])} agree "
            f"(overlong, surrogate, above-max, truncated, "
            f"boundary code points)",
            "unsigned-account rejection and zero-account "
            "acceptance legs in LiteSVM"
            if curated["legs"] else
            "unsigned/zero-account legs not run (no runtime)",
            f"signer-set matrix in LiteSVM: {matrix_agree}/"
            f"{len(signer_matrix['rows'])} agree (zero, one, "
            f"duplicate and two signers; unsigned first, second "
            f"and extra; valid and invalid memo each)",
            (f"three-way model vs local sBPF interpreter vs "
             f"LiteSVM, ok and error kind: "
             f"{three_way['agree']}/{three_way['total']} agree "
             f"(curated {len(CURATED)}, signer matrix "
             f"{2 * len(SIGNER_MATRIX)}, generated subset "
             f"{three_way['total'] - len(CURATED) - 2 * len(SIGNER_MATRIX)} "
             f"of the differential "
             f"inputs, seed {seed}); interpreter logs matched "
             f"LiteSVM Program-log lines byte for byte on "
             f"{three_way['logs_agree']}/{three_way['total']} "
             f"rows"
             if three_way.get("total") else
             "three-way leg not run (no runtime)"),
            (f"interpreter coverage over the three-way rows: "
             f"{three_way['coverage']['instructions_visited']}/"
             f"{three_way['coverage']['instructions_counted']} "
             f"instructions visited "
             f"({three_way['coverage']['visited_pct']}%), "
             f"{three_way['coverage']['branch_sites_both_outcomes']}"
             f"/{three_way['coverage']['branch_sites_total']} "
             f"branch sites both outcomes, syscalls hit "
             f"{three_way['coverage']['syscalls_hit']} "
             f"(interpreter union, not a LiteSVM PC trace)"
             if three_way.get("coverage") else
             "interpreter coverage not run"),
            f"mutant sensitivity: {mutants['killed']}/"
            f"{mutants['total']} killed (entrypoint "
            f"always-accept and always-reject mutants of the "
            f"ELF vs the model, and a surrogate-accepting "
            f"mutated model vs the ELF in the interpreter; "
            f"entrypoint mutants, not signer-branch mutants)",
            f"ELF pinned by sha256 "
            f"{hashlib.sha256(elf).hexdigest()} "
            f"(pin verdict: {diff['pin']['verdict']})",
        ],
        "unchecked": REMAINING_OBLIGATIONS,
        "not_an_audit": True,
    }
    receipt["receipt_id"] = hashlib.sha256(
        json.dumps(receipt, sort_keys=True, default=str)
        .encode()).hexdigest()
    return receipt


def render_markdown(receipt):
    d = receipt["differential_generated"]
    lines = [
        "# Memo bridge receipt — Lean model vs deployed ELF",
        "",
        f"Program `{receipt['program_id']}`, ELF sha256 "
        f"`{receipt['elf_sha256']}` ({receipt['elf_len']} bytes), "
        f"pin verdict `{receipt['pin']['verdict']}`, slot "
        f"{receipt['slot']}, upgrade authority "
        f"{receipt['upgrade_authority']}. Receipt id "
        f"`{receipt['receipt_id']}`.",
        "",
        "Model: accept iff every account is a signer and the "
        "instruction data is strict UTF-8; zero accounts "
        "accepted; no state written. Lean model "
        "`proof/Memo.lean`, Python mirror `proof/memo_bridge.py`.",
        "",
        "## Proved (model only)",
        "",
    ]
    lines += [f"- {p}" for p in receipt["proved"]] or ["- nothing"]
    lines += ["", receipt["proved_note"] + ".", "",
              "## Exercised (differential, not proof)", ""]
    lines += [f"- {e}" for e in receipt["exercised"]]
    lines += [
        "",
        f"Generated-input verdict: `{d['verdict']}`, results "
        f"{d['results']}. Curated rows and full coverage are in "
        "the JSON receipt beside this file.",
        "",
        (f"Three-way (model / interpreter / LiteSVM, ok and "
         f"error kind): {receipt['three_way']['agree']}/"
         f"{receipt['three_way']['total']} agree; interpreter "
         f"coverage "
         f"{receipt['three_way']['coverage']['instructions_visited']}"
         f"/{receipt['three_way']['coverage']['instructions_counted']}"
         f" instructions, "
         f"{receipt['three_way']['coverage']['branch_sites_both_outcomes']}"
         f"/{receipt['three_way']['coverage']['branch_sites_total']}"
         f" branch sites both outcomes; mutants killed "
         f"{receipt['mutants']['killed']}/"
         f"{receipt['mutants']['total']} (entrypoint mutants "
         f"plus mutated model). Equivalence for all inputs is "
         f"not proved."
         if receipt.get("three_way", {}).get("total")
         else "Three-way leg not run."),
        "",
        "## Unchecked / remaining obligations",
        "",
    ]
    lines += [f"- {u}" for u in receipt["unchecked"]]
    lines += ["", "This is not an audit. LiteSVM is not a "
              "validator.", ""]
    return "\n".join(lines)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    write = "--write" in argv
    elf, info = bridge.fetch_deployed(MEMO_PROGRAM_ID)
    receipt = memo_bridge_receipt(elf, info=info)
    print(json.dumps({
        "verdict": receipt["differential_generated"]["verdict"],
        "results": receipt["differential_generated"]["results"],
        "curated_agree": sum(1 for r in receipt["curated"]["rows"]
                             if r["agree"]),
        "curated_total": len(receipt["curated"]["rows"]),
        "legs": receipt["curated"]["legs"],
        "signer_matrix_agree": sum(
            1 for r in receipt["signer_matrix"]["rows"]
            if r["agree"]),
        "signer_matrix_total": len(
            receipt["signer_matrix"]["rows"]),
        "three_way_agree": receipt["three_way"].get("agree"),
        "three_way_total": receipt["three_way"].get("total"),
        "three_way_logs_agree":
            receipt["three_way"].get("logs_agree"),
        "interpreter_coverage":
            receipt["three_way"].get("coverage"),
        "mutants_killed": receipt["mutants"]["killed"],
        "mutants_total": receipt["mutants"]["total"],
        "proved_count": len(receipt["proved"]),
        "pin": receipt["pin"]["verdict"],
        "receipt_id": receipt["receipt_id"],
    }, indent=2))
    if write:
        import datetime
        day = datetime.date.today().isoformat()
        out = HERE / "bridge-receipts"  # receipts/ is meridian-receipt/1 schema only
        (out / f"memo-bridge-{day}.json").write_text(
            json.dumps(receipt, indent=2, default=str) + "\n")
        (out / f"memo-bridge-{day}.md").write_text(
            render_markdown(receipt))
        print(f"wrote proof/bridge-receipts/memo-bridge-{day}."
              "{json,md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
