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
             and the mirror against Python's UTF-8 decoder.
  unchecked  equivalence of the ELF to the model (no formal sBPF
             semantics in this repo), validator execution, exact
             log bytes, CU, and every input not run.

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
]

REMAINING_OBLIGATIONS = [
    "formal sBPF semantics: no instruction-level semantics of "
    "the ELF exists in this repo, so model-to-ELF equivalence "
    "is differential only, never proved",
    "the deployed program's UTF-8 check is assumed to be the "
    "strict table in Memo.lean; agreement is exercised on "
    "generated/curated inputs and against Python's decoder, "
    "not proved for all byte strings against the ELF",
    "signer checking order and the exact Signed-by log lines "
    "are observed, not modelled or compared byte for byte",
    "validator execution: LiteSVM is a local VM, not consensus "
    "(lock-in step 1, parallel work)",
    "compute-unit cost, log truncation/escaping for control "
    "characters, and instruction data near transaction size "
    "limits are unchecked",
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
            rows.append({
                "label": label, "input_hex": data.hex(),
                "model_ok": valid_utf8(data),
                "actual_ok": bool(result.get("ok")),
                "error": result.get("err"),
                "compute_units": result.get("compute_units"),
                "agree": valid_utf8(data) == bool(result.get("ok")),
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
            expected = memo_accepts(
                signers, case["instruction_data"])
            rows.append({
                "label": label,
                "signers": list(signers),
                "data_hex": case["instruction_data"].hex(),
                "model_ok": expected,
                "actual_ok": bool(result.get("ok")),
                "error": result.get("err"),
                "agree": expected == bool(result.get("ok")),
            })
    return {"level": "litesvm", "rows": rows}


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
