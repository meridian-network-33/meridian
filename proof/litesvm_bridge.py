"""LiteSVM bridge: model vs program bytes, executed by the runtime.

Original to this repo. proof/bridge.py runs the model against the
ELF's .text in the local sBPF interpreter, where r1 points at raw
input bytes and syscalls are stubbed. This leg runs the same ELF
in LiteSVM (proof/validator.py batch harness): real account
serialization, syscall dispatch, CPI into loaded programs, CU
metering, logs, return data, and post-state are the runtime's,
not a mirror's. It is still not a validator: no consensus, no
block production, no mainnet state, and only the programs and
accounts the fixture loads exist in that VM.

Convention (stated on every receipt): each generated input is one
transaction in a fresh LiteSVM instance. The input bytes go to
the instruction data, the data account, or both; the account
layout is [data account (program-owned), payer (writable signer)]
plus any fixed extra accounts. Addresses are deterministic
fixture addresses unless a deployed program id is supplied, in
which case the ELF is loaded at its real id. The model is called
with the input bytes and returns either an int (expected exit
code: 0 = success, n = custom program error n) or a dict naming
the observables it predicts — ok, exit_code, error_contains,
return_data, account_data, account_lamports, payer_lamports,
logs_contains, cu_max. Only named observables are compared;
unnamed ones are unchecked, and a model naming none is a
model-error, never agreement.

Outcomes: agree (every named observable matched), diverge (one
did not; first divergence shrunk by batched greedy byte removal),
inconclusive (the runtime could not decide: LiteSVM absent, the
loader rejected the ELF, or the transaction failed before the
program ran), model-error (the model raised or returned a shape
this bridge cannot compare). Inconclusive is never smoothed into
agreement.

Coverage is reported in two labelled parts. Runtime coverage is
what LiteSVM actually exposed: inputs, outcomes, exit codes,
error kinds, CU spread, distinct log signatures. LiteSVM exposes
no PC trace here, so instruction/path coverage comes from
replaying the same serialized inputs through the local sBPF
interpreter (sbpf.run_program: v0 relocations, region memory,
internal calls, log/mem/return-data syscalls performed) and is
labelled a proxy: CPI is not performed and syscalls outside that
set fault by name there, so paths can differ from the runtime's.

Honest scope: differential testing, not a proof. ``proved`` is
empty. Agreement covers only the generated inputs, the fixture
accounts, and the observables the model named.
"""
import base64
import hashlib
import itertools
import json
import re
from pathlib import Path

import bridge
import chain
import sbpf
import validator

MASK = bridge.MASK
MAX_LEN = 8192
CONVENTION = ("one fresh LiteSVM instance per generated input; "
              "input bytes to instruction data, data account, or "
              "both; accounts [data (program-owned), payer "
              "(writable signer)] plus fixed extras; compare only "
              "the observables the model names")
OBSERVABLES = ("ok", "exit_code", "error_contains", "return_data",
               "account_data", "account_lamports", "payer_lamports",
               "logs_contains", "cu_max")

_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_CUSTOM = re.compile(r"InstructionErrorCustom \{ code: (\d+) \}")
# Transaction failures that happen before the program runs: the
# harness/fixture is at fault, not the model or the program.
_PRE_EXECUTION = ("AccountNotFound", "InvalidAccountForFee",
                  "BlockhashNotFound", "AlreadyProcessed",
                  "SignatureFailure", "AccountInUse",
                  "InvalidAccountIndex", "MissingSignatureForFee")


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
    pad = len(text) - len(text.lstrip("1"))
    body = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    return b"\0" * pad + body


def _fixture_address(label):
    return b58encode(hashlib.sha256(label.encode()).digest())


DEFAULT_PROGRAM_ADDRESS = _fixture_address(
    "meridian litesvm bridge program")
DEFAULT_DATA_ADDRESS = _fixture_address(
    "meridian litesvm bridge data account")


class ModelError(ValueError):
    pass


# --- model contract -------------------------------------------------------

def _as_bytes(value, field):
    if value is None or isinstance(value, bytes):
        return value
    if isinstance(value, str):
        try:
            return bytes.fromhex(value)
        except ValueError:
            raise ModelError(f"{field} is not valid hex") from None
    raise ModelError(f"{field} must be bytes, hex str, or None")


def normalize_model_output(value):
    """Int -> {exit_code}; dict -> validated observable subset.

    Raises ModelError on anything this bridge cannot compare
    exactly: unknown keys (a typo must not silently uncheck a
    field), wrong types, or a dict naming no observables."""
    if isinstance(value, bool):
        raise ModelError("model returned a bool; return an exit "
                         "code int or an observables dict")
    if isinstance(value, int):
        return {"exit_code": value & MASK}
    if not isinstance(value, dict):
        raise ModelError(f"model returned {type(value).__name__}; "
                         "expected int or dict")
    unknown = sorted(set(value) - set(OBSERVABLES))
    if unknown:
        raise ModelError(f"unknown observable(s) {unknown}; "
                         f"known: {list(OBSERVABLES)}")
    if not value:
        raise ModelError("model named no observables; nothing to "
                         "compare is not agreement")
    out = {}
    for key, val in value.items():
        if key == "ok":
            if not isinstance(val, bool):
                raise ModelError("ok must be a bool")
            out[key] = val
        elif key in ("exit_code", "account_lamports",
                     "payer_lamports", "cu_max"):
            if not isinstance(val, int) or isinstance(val, bool):
                raise ModelError(f"{key} must be an int")
            out[key] = val & MASK if key == "exit_code" else val
        elif key in ("return_data", "account_data"):
            out[key] = _as_bytes(val, key)
        elif key == "error_contains":
            if not isinstance(val, str) or not val:
                raise ModelError("error_contains must be a "
                                 "non-empty str")
            out[key] = val
        elif key == "logs_contains":
            vals = [val] if isinstance(val, str) else val
            if not isinstance(vals, (list, tuple)) or not vals \
                    or not all(isinstance(v, str) and v
                               for v in vals):
                raise ModelError("logs_contains must be a str or "
                                 "non-empty list of str")
            out[key] = list(vals)
    return out


def _expected_json(expected):
    return {k: (v.hex() if isinstance(v, bytes) else v)
            for k, v in expected.items()}


# --- actual outcome ---------------------------------------------------------

def classify_actual(result):
    """One batch result -> comparable actual outcome.

    exit_code is 0 on success, the custom code on
    InstructionErrorCustom, and None for every other failure
    (invalid error code, program-failed-to-complete, ...): the
    runtime did not hand back a code, so none is invented."""
    err = result.get("err")
    if result.get("ok"):
        kind, exit_code = "success", 0
    elif err and _CUSTOM.search(err):
        kind = "custom"
        exit_code = int(_CUSTOM.search(err).group(1))
    elif err and "InvalidError" in err:
        kind, exit_code = "invalid-error-code", None
    elif err and any(tag in err for tag in _PRE_EXECUTION):
        kind, exit_code = "pre-execution", None
    elif err and "ProgramFailedToComplete" in err:
        kind, exit_code = "program-failed", None
    else:
        kind, exit_code = "other-failure", None
    return_data = result.get("return_data_b64")
    account = result.get("account")
    return {
        "ok": bool(result.get("ok")),
        "exit_code": exit_code,
        "error_kind": kind,
        "error": err,
        "compute_units": result.get("compute_units"),
        "return_data": (base64.b64decode(return_data)
                        if return_data else None),
        "account_data": (base64.b64decode(account["data_b64"])
                         if account else None),
        "account_lamports": (account["lamports"]
                             if account else None),
        "payer_lamports": result.get("payer_lamports"),
        "logs": result.get("logs") or [],
    }


def compare(expected, actual):
    """-> (outcome, mismatches). Pre-execution failure is
    inconclusive whatever the model said: the program never ran."""
    if actual["error_kind"] == "pre-execution":
        return "inconclusive", [{
            "field": "execution",
            "expected": "program runs",
            "actual": actual["error"]}]
    mismatches = []

    def check(field, exp, act):
        if exp != act:
            mismatches.append({"field": field, "expected": exp,
                               "actual": act})

    for field, exp in expected.items():
        if field == "return_data":
            # Empty return data and no return data are the same
            # observation through this harness; say so on receipt.
            check(field, (exp or b"").hex(),
                  (actual["return_data"] or b"").hex())
        elif field == "account_data":
            check(field, exp.hex() if exp is not None else None,
                  actual["account_data"].hex()
                  if actual["account_data"] is not None else None)
        elif field == "error_contains":
            if not actual["error"] or exp not in actual["error"]:
                mismatches.append({"field": field, "expected": exp,
                                   "actual": actual["error"]})
        elif field == "logs_contains":
            joined = "\n".join(actual["logs"])
            for needle in exp:
                if needle not in joined:
                    mismatches.append({"field": field,
                                       "expected": needle,
                                       "actual": "not in logs"})
        elif field == "cu_max":
            cu = actual["compute_units"]
            if cu is None or cu > exp:
                mismatches.append({"field": field, "expected": exp,
                                   "actual": cu})
        else:
            check(field, exp, actual[field])
    return ("diverge" if mismatches else "agree"), mismatches


def _actual_json(actual):
    return {
        "ok": actual["ok"],
        "exit_code": actual["exit_code"],
        "error_kind": actual["error_kind"],
        "error": actual["error"],
        "compute_units": actual["compute_units"],
        "return_data_hex": (actual["return_data"].hex()
                            if actual["return_data"] is not None
                            else None),
        "account_data_hex": (actual["account_data"].hex()
                             if actual["account_data"] is not None
                             else None),
        "account_lamports": actual["account_lamports"],
        "payer_lamports": actual["payer_lamports"],
        "last_log": actual["logs"][-1] if actual["logs"] else None,
    }


# --- fixture / cases ---------------------------------------------------------

def _fixture(input_target, account_data, instruction_data,
             account_lamports, account_writable, payer_lamports,
             layout, data_signer, extra_accounts, program_address,
             data_address, account_owner):
    if input_target not in ("instruction", "account", "both"):
        raise ValueError("input_target must be instruction, "
                         "account, or both")
    if input_target in ("account", "both") \
            and "data" not in layout:
        raise ValueError("input_target account/both needs the "
                         "data account in layout")
    return {
        "input_target": input_target,
        "account_data": account_data,
        "instruction_data": instruction_data,
        "account_lamports": account_lamports,
        "account_writable": account_writable,
        "payer_lamports": payer_lamports,
        "layout": tuple(layout),
        "data_signer": data_signer,
        "extra_accounts": tuple(extra_accounts),
        "program_address": program_address,
        "data_address": data_address,
        "account_owner": account_owner,
    }


def _case(fixture, data):
    return {
        "instruction_data": data
        if fixture["input_target"] in ("instruction", "both")
        else fixture["instruction_data"],
        "account_data": data
        if fixture["input_target"] in ("account", "both")
        else fixture["account_data"],
        "account_lamports": fixture["account_lamports"],
        "account_writable": fixture["account_writable"],
    }


def _run_batch(elf, fixture, inputs, runner):
    cases = [_case(fixture, data) for data in inputs]
    if runner is not None:
        return runner(elf, cases, fixture)
    data_seed = hashlib.sha256(
        b"meridian litesvm bridge data signer").digest() \
        if fixture["data_signer"] else None
    return validator.run_program_batch(
        elf, cases, fixture["program_address"],
        fixture["data_address"], layout=fixture["layout"],
        payer_lamports=fixture["payer_lamports"],
        account_owner=fixture["account_owner"],
        data_seed=data_seed, data_signer=fixture["data_signer"],
        extra_accounts=fixture["extra_accounts"])


def _evaluate(model, data):
    try:
        return normalize_model_output(model(data)), None
    except Exception as exc:  # noqa: BLE001 - model is caller code;
        # its failure is a result to report, not a crash to hide
        return None, f"{type(exc).__name__}: {exc}"


def _classify_inputs(model, inputs, results):
    """Zip generated inputs with batch results -> per-input rows."""
    rows = []
    for data, result in zip(inputs, results, strict=True):
        actual = classify_actual(result)
        expected, model_error = _evaluate(model, data)
        if model_error is not None:
            outcome, mismatches = "model-error", []
        else:
            outcome, mismatches = compare(expected, actual)
        rows.append({"input": data, "expected": expected,
                     "model_error": model_error, "actual": actual,
                     "outcome": outcome, "mismatches": mismatches})
    return rows


# --- coverage -----------------------------------------------------------------

def _runtime_coverage(rows, program_address):
    cus = [r["actual"]["compute_units"] for r in rows
           if r["actual"]["compute_units"] is not None]
    log_sigs, return_datas = set(), set()
    for row in rows:
        logs = "\n".join(row["actual"]["logs"]).replace(
            program_address, "<program>")
        log_sigs.add(hashlib.sha256(logs.encode()).hexdigest())
        return_datas.add(row["actual"]["return_data"])
    lengths = [len(r["input"]) for r in rows]
    return {
        "inputs_run": len(rows),
        "input_len_min": min(lengths) if lengths else 0,
        "input_len_max": max(lengths) if lengths else 0,
        "distinct_input_lengths": len(set(lengths)),
        "ok": sum(1 for r in rows if r["actual"]["ok"]),
        "failed": sum(1 for r in rows if not r["actual"]["ok"]),
        "distinct_exit_codes": sorted(
            {r["actual"]["exit_code"] for r in rows
             if r["actual"]["exit_code"] is not None}),
        "error_kinds": {kind: sum(
            1 for r in rows if r["actual"]["error_kind"] == kind)
            for kind in sorted({r["actual"]["error_kind"]
                                for r in rows})},
        "compute_units": {
            "min": min(cus) if cus else None,
            "max": max(cus) if cus else None,
            "total": sum(cus),
            "mean": round(sum(cus) / len(cus), 2) if cus else None,
            "distinct_values": len(set(cus)),
        },
        "distinct_log_signatures": len(log_sigs),
        "distinct_return_data": len(return_datas),
        "note": "what LiteSVM exposed per transaction; it exposes "
                "no PC trace here, so instruction/path coverage "
                "below is an interpreter proxy, not a runtime "
                "trace",
    }


def _instruction_starts(text):
    """Linear sweep of .text: instruction start offsets in
    instruction units, counting lddw's second slot as part of
    the lddw, not as an instruction of its own."""
    starts, pc, n = [], 0, len(text) // 8
    while pc < n:
        starts.append(pc)
        pc += 2 if text[pc * 8] == 0x18 else 1
    return starts


def _proxy_accounts(fixture, data, payer_address, data_address):
    program_key = b58decode(fixture["program_address"]).rjust(
        32, b"\0")[-32:]
    accounts = []
    for part in fixture["layout"]:
        if part == "data":
            owner = fixture["account_owner"]
            accounts.append({
                "key": b58decode(data_address).rjust(32, b"\0")[-32:],
                "owner": (b58decode(owner).rjust(32, b"\0")[-32:]
                          if owner else program_key),
                "lamports": fixture["account_lamports"],
                "data": _case(fixture, data)["account_data"],
                "is_signer": fixture["data_signer"],
                "is_writable": fixture["account_writable"]})
        elif part == "payer":
            accounts.append({
                "key": b58decode(payer_address).rjust(32, b"\0")[-32:],
                "owner": bytes(32),
                "lamports": fixture["payer_lamports"],
                "data": b"", "is_signer": True,
                "is_writable": True})
    for extra in fixture["extra_accounts"]:
        accounts.append({
            "key": b58decode(extra["address"]).rjust(32, b"\0")[-32:],
            "owner": b58decode(extra["owner"]).rjust(32, b"\0")[-32:],
            "lamports": extra["lamports"],
            "data": extra.get("data", b""),
            "is_signer": False,
            "is_writable": bool(extra.get("writable"))})
    return program_key, accounts


def _serialize_input(program_key, accounts, data):
    """Runtime input serialization for the interpreter leg.

    Delegates to validator.serialize_input, whose duplicate
    accounts occupy an 8-byte slot (dup marker + 7 pad bytes),
    which is what deployed deserializers expect.
    """
    return validator.serialize_input(program_key, accounts, data)


def _interpreter_coverage(elf, fixture, inputs, payer_address,
                          data_address, max_steps):
    """Replay serialized inputs in sbpf.run_program (relocations,
    region memory, internal calls, named syscalls performed).
    Still a proxy: LiteSVM exposes no PC trace, CPI is not
    performed here, and an unknown syscall faults by name."""
    try:
        loaded = sbpf.load_program(elf)
    except ValueError as exc:
        return {"available": False, "reason": str(exc)}
    text = loaded["text"]
    starts = set(sbpf.instruction_starts(text))
    branch_sites = set(loaded["branch_sites"])
    visited, edges, paths = set(), set(), set()
    branch_outcomes = {pc: set() for pc in branch_sites}
    halts, faults = {}, {}
    syscall_inputs, steps_total, steps_max = 0, 0, 0
    for data in inputs:
        program_key, accounts = _proxy_accounts(
            fixture, data, payer_address, data_address)
        buf = _serialize_input(
            program_key, accounts,
            _case(fixture, data)["instruction_data"])
        out = sbpf.run_program(loaded, buf, max_steps=max_steps,
                               trace=True)
        trace = out["trace"]
        visited.update(trace)
        edges.update(itertools.pairwise(trace))
        paths.add(hashlib.sha256(
            json.dumps(trace).encode()).hexdigest())
        for pc, seen in out["branch_outcomes"].items():
            if pc in branch_outcomes:
                branch_outcomes[pc].update(seen)
        halts[out["halt"]] = halts.get(out["halt"], 0) + 1
        if out["fault"]:
            faults[out["fault"]] = faults.get(out["fault"], 0) + 1
        syscall_inputs += 1 if out["syscalls"] else 0
        steps_total += out["steps"]
        steps_max = max(steps_max, out["steps"])
    both = sum(1 for seen in branch_outcomes.values()
               if len(seen) == 2)
    total = len(starts)
    visited_count = len(visited & starts)
    return {
        "available": True,
        "level": "sbpf-interpreter-v0-regions",
        "instructions_total": total,
        "instructions_visited": visited_count,
        "visited_pct": round(100.0 * visited_count / total, 2)
        if total else 0.0,
        "edges_distinct": len(edges),
        "paths_distinct": len(paths),
        "branch_sites_total": len(branch_sites),
        "branch_sites_visited": sum(
            1 for seen in branch_outcomes.values() if seen),
        "branch_sites_both_outcomes": both,
        "branch_both_pct": round(
            100.0 * both / len(branch_sites), 2)
        if branch_sites else 0.0,
        "halt_counts": halts,
        "fault_counts": faults,
        "inputs_hitting_syscall": syscall_inputs,
        "steps_total": steps_total,
        "steps_max": steps_max,
        "relocations_applied": loaded["relocations_applied"],
        "unresolved_relocations":
            loaded["unresolved_relocations"],
        "note": "proxy: same serialized inputs replayed in the "
                "local sBPF interpreter (v0 relocations, region "
                "memory, internal calls, log/mem/return-data "
                "syscalls performed; CPI not performed, unknown "
                "syscalls fault by name), so visited instructions "
                "and paths approximate the runtime's; lddw counts "
                "once",
    }


# --- shrinking ------------------------------------------------------------------

def _shrink_trials(current):
    """Candidate reductions, largest first: remove chunks of
    halving size, then single-byte drops, then single-byte
    zeroing. Deduped, current excluded."""
    seen = {current}
    sizes = []
    size = len(current) // 2
    while size >= 2:
        sizes.append(size)
        size //= 2
    for size in sizes:
        for i in range(0, len(current) - size + 1):
            trial = current[:i] + current[i + size:]
            if trial not in seen:
                seen.add(trial)
                yield trial
    for i in range(len(current)):
        for trial in (current[:i] + current[i + 1:],
                      current[:i] + b"\0" + current[i + 1:]):
            if trial not in seen:
                seen.add(trial)
                yield trial


def shrink_divergence(elf, model, fixture, data, original_actual,
                      runner=None, budget=256):
    """Greedily shrink while the input still diverges with the
    same runtime error kind (and exit code, when the original
    had one), so the shrunk case is the same finding, not a
    different one. Trials run in small LiteSVM batches, largest
    reduction first, and only trials actually run count against
    the budget. Returns (shrunk, evaluations, shrunk_row)."""
    def diverges(row):
        return row["outcome"] == "diverge" \
            and row["actual"]["error_kind"] \
            == original_actual["error_kind"] \
            and (original_actual["exit_code"] is None
                 or row["actual"]["exit_code"]
                 == original_actual["exit_code"])

    current, evaluations, best_row = data, 0, None
    improved = True
    while improved and evaluations < budget:
        improved = False
        trials = _shrink_trials(current)
        while evaluations < budget and not improved:
            group = [t for _, t in zip(
                range(min(16, budget - evaluations)), trials,
                strict=False)]
            if not group:
                break
            batch = _run_batch(elf, fixture, group, runner)
            evaluations += len(group)
            if batch.get("level") != "litesvm":
                return current, evaluations, best_row
            for trial, row in zip(
                    group,
                    _classify_inputs(model, group,
                                     batch["results"]),
                    strict=True):
                if diverges(row):
                    current, best_row, improved = trial, row, True
                    break
    return current, evaluations, best_row


# --- the bridge -------------------------------------------------------------------

def bridge_litesvm(elf, model, model_name="custom", rounds=128,
                   seed=20261223, max_len=64, expected_sha256=None,
                   source=None, program_id=None, slot=None,
                   upgrade_authority=None, pin=None,
                   input_target="instruction",
                   account_data=bytes(64), instruction_data=b"",
                   account_lamports=1_000_000, account_writable=True,
                   payer_lamports=2_000_000_000,
                   layout=("data", "payer"), data_signer=False,
                   extra_accounts=(), program_address=None,
                   data_address=DEFAULT_DATA_ADDRESS,
                   account_owner=None,
                   max_examples=5, shrink_budget=256,
                   coverage_proxy=True, proxy_max_steps=1000000,
                   runner=None):
    """Run model vs ELF bytes in LiteSVM on generated inputs.

    ``runner(elf, cases, fixture)`` may replace the LiteSVM batch
    harness (tests); it must return the run_program_batch shape.
    ``pin`` may carry a precomputed chain.tie() result."""
    if not 0 <= max_len <= MAX_LEN:
        raise ValueError(f"max_len must be within 0..{MAX_LEN}")
    parsed = sbpf.parse_elf(elf)
    text = parsed["text"]
    if not text:
        raise ValueError("ELF has no .text bytes")
    elf_sha256 = hashlib.sha256(elf).hexdigest()
    pin = pin if pin is not None else bridge._pin(
        elf_sha256, expected_sha256)
    fixture = _fixture(
        input_target, account_data, instruction_data,
        account_lamports, account_writable, payer_lamports, layout,
        data_signer, extra_accounts,
        program_address or program_id or DEFAULT_PROGRAM_ADDRESS,
        data_address, account_owner)
    inputs = bridge.generate_inputs(rounds=rounds, seed=seed,
                                    max_len=max_len)
    batch = _run_batch(elf, fixture, inputs, runner)
    counts = {"agree": 0, "diverge": 0, "inconclusive": 0,
              "model-error": 0}
    divergences, inconclusive = [], []
    rows, runtime = [], {"level": batch.get("level"),
                         "isolation": "fresh LiteSVM instance "
                                      "per input",
                         "program_address":
                             fixture["program_address"],
                         "data_address": batch.get(
                             "data_address", data_address),
                         "payer_address": batch.get("payer_address")}
    if batch.get("level") != "litesvm":
        counts["inconclusive"] = len(inputs)
        runtime["reason"] = batch.get("reason")
        runtime["stage"] = batch.get("stage")
        if batch.get("stderr"):
            runtime["stderr"] = batch["stderr"]
        verdict = "inconclusive"
        coverage = {"runtime": {"inputs_run": 0,
                                "note": "LiteSVM did not run; no "
                                        "runtime coverage"},
                    "interpreter_proxy": {"available": False,
                                          "reason": "not run"}}
        exercised = [f"generated {len(inputs)} inputs (seed "
                     f"{seed}); LiteSVM not run: "
                     f"{batch.get('reason')}"]
    else:
        rows = _classify_inputs(model, inputs, batch["results"])
        for row in rows:
            counts[row["outcome"]] += 1
            example = {
                "input_hex": row["input"].hex(),
                "input_len": len(row["input"]),
                "expected": (_expected_json(row["expected"])
                             if row["expected"] is not None
                             else None),
                "model_error": row["model_error"],
                "actual": _actual_json(row["actual"]),
                "mismatches": row["mismatches"],
            }
            if row["outcome"] == "diverge" \
                    and len(divergences) < max_examples:
                divergences.append(example)
            elif row["outcome"] in ("inconclusive", "model-error") \
                    and len(inconclusive) < max_examples:
                inconclusive.append(example)
        shrink_evals = 0
        if divergences and shrink_budget > 0:
            first = next(r for r in rows
                         if r["outcome"] == "diverge")
            small, shrink_evals, small_row = shrink_divergence(
                elf, model, fixture, first["input"],
                first["actual"], runner=runner,
                budget=shrink_budget)
            divergences[0]["shrunk_input_hex"] = small.hex()
            divergences[0]["shrink_evaluations"] = shrink_evals
            if small_row is not None:
                divergences[0]["shrunk_expected"] = _expected_json(
                    small_row["expected"])
                divergences[0]["shrunk_actual"] = _actual_json(
                    small_row["actual"])
        if counts["diverge"]:
            verdict = "diverge"
        elif counts["inconclusive"] or counts["model-error"]:
            verdict = "inconclusive"
        elif counts["agree"]:
            verdict = "agree-on-exercised"
        else:
            verdict = "no-inputs"
        coverage = {
            "runtime": _runtime_coverage(
                rows, fixture["program_address"]),
            "interpreter_proxy": (
                _interpreter_coverage(
                    elf, fixture, inputs,
                    batch.get("payer_address")
                    or _fixture_address(
                        "meridian litesvm bridge payer proxy"),
                    runtime["data_address"], proxy_max_steps)
                if coverage_proxy else
                {"available": False, "reason": "disabled"}),
        }
        exercised = [
            f"model vs ELF bytes in LiteSVM on {len(inputs)} "
            f"generated inputs (seed {seed}, target "
            f"{input_target}): {counts['agree']} agree, "
            f"{counts['diverge']} diverge, "
            f"{counts['inconclusive']} inconclusive, "
            f"{counts['model-error']} model-error",
            f"runtime CU min/max "
            f"{coverage['runtime']['compute_units']['min']}/"
            f"{coverage['runtime']['compute_units']['max']}, "
            f"{coverage['runtime']['distinct_log_signatures']} "
            f"distinct log signatures",
            f"ELF pinned by sha256 {elf_sha256} "
            f"(pin verdict: {pin['verdict']})"]
        proxy = coverage["interpreter_proxy"]
        if proxy.get("available"):
            exercised.append(
                f"interpreter proxy visited "
                f"{proxy['instructions_visited']}/"
                f"{proxy['instructions_total']} instructions, "
                f"{proxy['paths_distinct']} distinct paths "
                f"(proxy, not a runtime trace)")
    observables_named = sorted({
        key for row in rows if row["expected"]
        for key in row["expected"]})
    ok = verdict == "agree-on-exercised" \
        and pin["verdict"] != "MISMATCH"
    receipt = {
        "kind": "litesvm-bridge",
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
        "model": {"name": model_name, "convention": CONVENTION,
                  "observables_named": observables_named},
        "fixture": {
            "input_target": input_target,
            "layout": list(layout),
            "account_data_hex": account_data.hex()
            if input_target == "instruction" else None,
            "instruction_data_hex": instruction_data.hex()
            if input_target == "account" else None,
            "account_lamports": account_lamports,
            "account_writable": account_writable,
            "account_owner": account_owner or
            fixture["program_address"],
            "data_signer": data_signer,
            "payer_lamports": payer_lamports,
            "extra_accounts": [e["address"]
                               for e in extra_accounts],
        },
        "runtime": runtime,
        "inputs": {"seed": seed, "requested": rounds,
                   "run": len(rows) if rows else 0,
                   "generated": len(inputs), "max_len": max_len,
                   "generator": "edge cases + seeded random/"
                                "boundary-u64/repeated/small-byte "
                                "mix, duplicates removed "
                                "(proof/bridge.py)"},
        "results": counts,
        "divergences": divergences,
        "inconclusive_examples": inconclusive,
        "coverage": coverage,
        "proved": [],
        "proved_note": "nothing: differential testing over "
                       "generated inputs in a local VM is not a "
                       "proof, and the model itself is assumed, "
                       "not verified",
        "exercised": exercised,
        "unchecked": [
            "validator consensus, block production, networking, "
            "and mainnet state — LiteSVM is a local VM, and only "
            "the fixture's programs and accounts exist in it; a "
            "program that CPIs to an unloaded program or reads "
            "an unloaded account fails here for fixture reasons",
            "the upgradeable-loader path: the ELF is loaded "
            "directly, bypassing programdata account and upgrade "
            "authority checks; the pin names the bytes, not the "
            "loader state",
            "observables the model did not name "
            f"(named: {observables_named or 'none'}); unnamed "
            "account writes, lamport moves, logs, and return "
            "data were observed but not compared",
            "empty return data vs no return data — identical "
            "through this harness",
            "inputs outside the generated set and distribution, "
            "account shapes outside the fixture (other owners, "
            "signers, duplicates, PDAs, rent/sysvar variation), "
            "and multi-instruction transactions",
            "instruction/path coverage as the runtime executed "
            "it — LiteSVM exposes no PC trace here; the proxy "
            "replays serialized inputs in the local interpreter "
            "(relocations, region memory, internal calls, "
            "log/mem/return-data syscalls; no CPI, no CU "
            "metering, unknown syscalls fault by name)",
            "compute budget above the default transaction limit "
            "and priority-fee / blockhash / slot behaviour",
            "the model itself — agreement with a wrong model "
            "proves nothing about intent",
            "bytes changing after this run: an upgrade authority "
            "can replace the program; this receipt names one hash"],
        "not_an_audit": True,
    }
    receipt["receipt_id"] = hashlib.sha256(
        json.dumps(receipt, sort_keys=True).encode()).hexdigest()
    return receipt


def bridge_file_litesvm(path, model, model_name="custom", **kw):
    return bridge_litesvm(Path(path).read_bytes(), model,
                          model_name=model_name,
                          source=str(path), **kw)


def bridge_deployed_litesvm(program_id, model, model_name="custom",
                            url=chain.RPC_DEFAULT,
                            expected_sha256=None, fetched=None,
                            **kw):
    """Fetch deployed ELF bytes (or accept fetched ``(elf, info)``),
    pin via chain.tie(), load at the real program id in LiteSVM,
    then bridge. Other deployed programs/accounts the program
    touches are not fetched — the receipt says so."""
    elf, info = fetched if fetched is not None else \
        bridge.fetch_deployed(program_id, url)
    pin = chain.tie(program_id, expected_sha256, fetched=info)
    return bridge_litesvm(
        elf, model, model_name=model_name,
        source=f"deployed:{program_id}", program_id=program_id,
        slot=info.get("slot"),
        upgrade_authority=info.get("upgrade_authority"),
        pin=pin, program_address=program_id, **kw)
