"""Measured compute benchmarks over the sBPF interpreter. Original.

What is measured: the interpreter executes real .text bytes and the
trace is counted -- steps taken, op-class mix, syscalls hit. Those
numbers come from a run, not a table.

What is modeled: converting steps to CU. Plain instructions are
weighted 1 CU each, which matches the runtime's per-instruction
meter for the core subset, but this is still a conversion, so it is
labelled modeled, not measured.

What stays estimated/unchecked: syscall and CPI cost (the
interpreter records calls, it does not execute them, so they are
counted and left unpriced), account loading, and the validator's
own metering. A modeled total with unpriced calls in it is a floor,
not a transaction CU figure. budget.cu_estimate remains the static
estimate; compare() puts the two side by side with labels on every
number instead of blending them.
"""
import sbpf

CU_CAP = 1_400_000
DEFAULT_CU = 200_000
WEIGHTS = {"alu": 1, "jump": 1, "mem": 1, "lddw": 1, "exit": 1,
           "call": None}  # None: counted, not priced


def classify(op):
    if op == 0x95:
        return "exit"
    if op == 0x85:
        return "call"
    if op == 0x18:
        return "lddw"
    cls = op & 0x07
    if cls in (0x04, 0x07):
        return "alu"
    if cls == 0x05:
        return "jump"
    if cls in (0x01, 0x02, 0x03):
        return "mem"
    return "other"


def measure_text(text, **kw):
    """Run .text bytes, meter the trace. Labels on every number."""
    out = sbpf.run_text(text, **kw)
    mix = {}
    for pc in out["trace"]:
        op = text[pc * 8]
        kind = classify(op)
        mix[kind] = mix.get(kind, 0) + 1
    unpriced = mix.get("call", 0) + mix.get("other", 0)
    modeled = sum(WEIGHTS[k] * n for k, n in mix.items()
                  if WEIGHTS.get(k) is not None)
    return {
        "halt": out["halt"], "r0": out["r0"],
        "measured_steps": out["steps"],
        "measured_op_mix": mix,
        "measured_syscalls": out["syscalls"],
        "modeled_cu": modeled,
        "unpriced_calls": unpriced,
        "complete": unpriced == 0 and out["halt"] == "exit",
        "over_default_cu": modeled > DEFAULT_CU,
        "over_cap": modeled > CU_CAP,
        "labels": {
            "measured_steps": "measured: interpreter executed "
                              "these instruction bytes",
            "modeled_cu": "modeled: 1 CU per plain instruction; "
                          "syscalls/CPI unpriced, so this is a "
                          "floor when unpriced_calls > 0",
            "validator_cu": "unchecked: no validator ran this",
        },
    }


def measure_elf(data, **kw):
    parsed = sbpf.parse_elf(data)
    out = measure_text(parsed["text"], **kw)
    out["sections"] = parsed["sections"]
    out["text_len"] = parsed["text_len"]
    return out


def compare(instructions, text, **kw):
    """Static estimate vs measured run, labels kept separate."""
    import budget
    est = budget.cu_estimate(instructions)
    meas = measure_text(text, **kw)
    return {
        "static_cu_estimate": est["total_cu_estimate"],
        "static_label": "estimated: base/account/CPI allowances "
                        "from a table, nothing executed",
        "measured_steps": meas["measured_steps"],
        "modeled_cu": meas["modeled_cu"],
        "measured_label": meas["labels"]["measured_steps"],
        "modeled_label": meas["labels"]["modeled_cu"],
        "unpriced_calls": meas["unpriced_calls"],
        "complete": meas["complete"],
        "note": "static includes allowances the interpreter never "
                "sees (accounts, CPI); measured covers only the "
                "bytes that ran. Neither is validator CU.",
    }


# --- benchmark programs: real sBPF bytes, known answers -----------

def _enc(op, dst=0, src=0, off=0, imm=0):
    return sbpf.encode(op, dst, src, off, imm)


def sum_loop(n):
    """r0 = n + (n-1) + ... + 1. 3 steps per iteration."""
    return (_enc(0xB7, 0, 0, 0, 0) + _enc(0xB7, 2, 0, 0, n)
            + _enc(0x0F, 0, 2) + _enc(0x17, 2, 0, 0, 1)
            + _enc(0x55, 2, 0, -3, 0) + _enc(0x95))


def mem_loop(n):
    """Store counter to stack, load it back, add. 5 steps/iter."""
    return (_enc(0xB7, 0, 0, 0, 0) + _enc(0xB7, 2, 0, 0, n)
            + _enc(0x7B, 10, 2, -8) + _enc(0x79, 3, 10, -8)
            + _enc(0x0F, 0, 3) + _enc(0x17, 2, 0, 0, 1)
            + _enc(0x55, 2, 0, -5, 0) + _enc(0x95))


def mix_loop(n):
    """Xorshift-style mixing. 8 steps per iteration."""
    return (_enc(0xB7, 0, 0, 0, 0x1234) + _enc(0xB7, 2, 0, 0, n)
            + _enc(0xBF, 3, 0) + _enc(0x67, 3, 0, 0, 13)
            + _enc(0xAF, 0, 3) + _enc(0xBF, 3, 0)
            + _enc(0x77, 3, 0, 0, 7) + _enc(0xAF, 0, 3)
            + _enc(0x17, 2, 0, 0, 1) + _enc(0x55, 2, 0, -8, 0)
            + _enc(0x95))


BENCHES = {"sum_loop": sum_loop, "mem_loop": mem_loop,
           "mix_loop": mix_loop}


def run_benchmarks(sizes=(100, 1000, 10000)):
    rows = []
    for name, build in BENCHES.items():
        runs = []
        for n in sizes:
            m = measure_text(build(n), max_steps=10 * n + 100)
            runs.append({"n": n, "measured_steps": m["measured_steps"],
                         "modeled_cu": m["modeled_cu"], "r0": m["r0"],
                         "complete": m["complete"]})
        per_iter = None
        if len(runs) >= 2:
            a, b = runs[0], runs[-1]
            per_iter = ((b["measured_steps"] - a["measured_steps"])
                        / (b["n"] - a["n"]))
        rows.append({"bench": name, "runs": runs,
                     "measured_steps_per_iter": per_iter})
    return {"benchmarks": rows,
            "labels": {"measured_steps": "measured in interpreter",
                       "modeled_cu": "modeled at 1 CU/instruction",
                       "validator_cu": "unchecked"},
            "note": "steps scale linearly with n in every bench; "
                    "per-iter cost is the slope, measured, not "
                    "assumed from the source"}


def regression(baseline, current, tolerance_pct=5.0):
    """Flag benches whose measured steps grew past tolerance.

    baseline/current: {bench_name: measured_steps} at same n.
    """
    flags = []
    for name, steps in current.items():
        base = baseline.get(name)
        if base is None:
            flags.append({"bench": name, "status": "new",
                          "measured_steps": steps})
        elif steps > base * (1 + tolerance_pct / 100):
            flags.append({"bench": name, "status": "regressed",
                          "baseline_steps": base,
                          "measured_steps": steps,
                          "growth_pct": round(
                              100 * (steps - base) / base, 2)})
    return {"ok": not any(f["status"] == "regressed" for f in flags),
            "flags": flags, "tolerance_pct": tolerance_pct}
