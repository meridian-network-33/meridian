"""Meridian Proof seat tooling — original to this repo.

Three small jobs, one report card:
  audit   scan Lean sources for sorry / axiom / unsafe escapes,
          and run the kernel check when a Lean toolchain is present
  diff    second reading: run the Python mirror of the Vault model
          against an independent ledger implementation on generated
          inputs; shrink any disagreement before reporting it
  intake  read Anchor/Rust source text and draft candidate
          invariants for a human to approve (never auto-claimed)
  price   voucher price of one proof check, in USDC and SOL

Nothing here is an audit. The report card says, in three columns,
what is proved, what is only exercised, and what nobody checked.
"""
import argparse
import json
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# --- audit -------------------------------------------------------------

ESCAPES = ("sorry", "axiom", "unsafe", "admit", "native_decide")


def find_lean():
    found = shutil.which("lean")
    if found:
        return found
    candidate = Path.home() / ".elan" / "bin" / "lean"
    return str(candidate) if candidate.exists() else None


def audit_lean(paths):
    findings = []
    for p in paths:
        text = Path(p).read_text(encoding="utf-8")
        # strip block and line comments so prose cannot false-positive
        text = re.sub(r"/-.*?-/", "", text, flags=re.S)
        text = re.sub(r"--.*", "", text)
        for word in ESCAPES:
            for m in re.finditer(rf"\b{word}\b", text):
                findings.append({"file": str(p), "escape": word,
                                 "at": m.start()})
    lean = find_lean()
    kernel = {"toolchain": lean, "checked": False, "ok": None}
    if lean:
        for p in paths:
            r = subprocess.run([lean, str(p)], capture_output=True,
                               text=True, timeout=300)
            kernel["checked"] = True
            kernel["ok"] = r.returncode == 0
            if r.returncode != 0:
                kernel["stderr"] = r.stderr[-2000:]
                break
    return {"escapes": findings, "kernel": kernel}


# --- second reading (differential leg) ---------------------------------
# Mirror of proof/Vault.lean, transcribed from the definitions above.
# The independent ledger below shares no code with it on purpose:
# if the two disagree, the model — not the ledger — is suspect first.

def model_run(ops):
    pooled, shares = 0, {}
    for kind, owner, amount in ops:
        if kind == "deposit":
            pooled += amount
            shares[owner] = shares.get(owner, 0) + amount
        elif amount <= shares.get(owner, 0) and amount <= pooled:
            pooled -= amount
            shares[owner] = shares.get(owner, 0) - amount
    return pooled, {k: v for k, v in shares.items() if v}


def ledger_run(ops):
    balances = {}
    for kind, owner, amount in ops:
        if kind == "deposit":
            balances[owner] = balances.get(owner, 0) + amount
        elif balances.get(owner, 0) >= amount:
            balances[owner] = balances.get(owner, 0) - amount
    return sum(balances.values()), {k: v for k, v in balances.items() if v}


def shrink(ops, disagree):
    """Drop operations while the disagreement survives."""
    ops = list(ops)
    changed = True
    while changed:
        changed = False
        for i in range(len(ops)):
            trial = ops[:i] + ops[i + 1:]
            if trial and disagree(trial):
                ops, changed = trial, True
                break
    return ops


def second_reading(rounds=4000, seed=20261221):
    rng = random.Random(seed)
    for r in range(rounds):
        ops = [(rng.choice(["deposit", "withdraw"]), rng.randrange(4),
                rng.randrange(0, 300)) for _ in range(rng.randrange(1, 25))]
        if model_run(ops) != ledger_run(ops):
            small = shrink(ops, lambda o: model_run(o) != ledger_run(o))
            return {"rounds": r + 1, "agree": False,
                    "counterexample": small,
                    "model": model_run(small), "ledger": ledger_run(small)}
    return {"rounds": rounds, "agree": True, "counterexample": None}



# --- paired-input bench ---------------------------------------------------
# Same generated operation sequences through both implementations,
# timed, with account-change counts. Our own numbers only: this
# measures the Python model, not on-chain compute units, and says so.

def paired_bench(rounds=2000, seed=20261221):
    import time
    rng = random.Random(seed)
    seqs = [[(rng.choice(["deposit", "withdraw"]), rng.randrange(4),
              rng.randrange(0, 300)) for _ in range(rng.randrange(1, 25))]
            for _ in range(rounds)]
    out = {}
    for name, fn in (("model", model_run), ("ledger", ledger_run)):
        t0 = time.perf_counter()
        changed = 0
        for ops in seqs:
            before = fn(ops[:0])
            after = fn(ops)
            changed += sum(1 for k in set(before[1]) | set(after[1])
                           if before[1].get(k, 0) != after[1].get(k, 0))
        out[name] = {"seconds": round(time.perf_counter() - t0, 4),
                     "account_changes": changed}
    out["rounds"] = rounds
    out["agree"] = all(model_run(o) == ledger_run(o) for o in seqs)
    out["note"] = ("paired inputs, same sequences both sides; "
                   "measures this model in Python, not on-chain "
                   "compute units")
    return out

# --- intake -------------------------------------------------------------
# Draft-only heuristics over source text. Every candidate is labelled
# a draft for human approval; pattern hits are not findings.

SIGNALS = [
    (r"checked_add|checked_sub|checked_mul", "arithmetic",
     "amounts use checked arithmetic — candidate: no overflow path "
     "changes a balance"),
    (r"has_one\s*=\s*authority|signer|Signer<", "authority",
     "an authority/signer constraint exists — candidate: only that "
     "authority can move funds"),
    (r"seeds\s*=", "pda",
     "PDA seeds declared — candidate: the vault account is the one "
     "derived from these seeds, no substitute account is accepted"),
    (r"invoke|CpiContext|token::transfer", "cpi",
     "a CPI/token transfer exists — candidate: the CPI target is "
     "pinned, not caller-supplied"),
    (r"reserve|liquidity|swap|invariant|\\bk\\b", "amm",
     "pool/swap code present — candidate: the pool invariant never "
     "decreases across a swap after fees"),
    (r"margin|liquidat|funding_rate|open_interest", "perps",
     "margin/liquidation code present — candidate: an account is "
     "liquidatable only below maintenance margin, never above it"),
    (r"ed25519|Ed25519|verify_signature", "quantum",
     "classical Ed25519 authority present — candidate: list every "
     "key that can move funds or upgrade the program, and whether "
     "a post-quantum backup key is registered for each"),
    (r"winternitz|falcon|ml_dsa|mldsa|slh_dsa|xmss|post_quantum|pq_",
     "quantum",
     "post-quantum signature code present — candidate: one-time "
     "keys are never reused, and verification matches the named "
     "scheme, not a classical fallback"),
    (r"vote_account|validator|stake_weight|epoch", "consensus",
     "validator/epoch code present — candidate: a finality "
     "claim needs the same signers over the bar in two "
     "consecutive epochs, and a missing epoch breaks the run"),
    (r"witness|signature.*bytes|pubkey.*dedup|dedup", "witness",
     "witness handling present — candidate: a repeated public "
     "key is charged and counted once, and bulk pricing is "
     "convex so each extra signer costs more than the last"),
    (r"recovery|backup_key|rotate.*key|key_rotation", "recovery",
     "recovery/rotation code present — candidate: a recovery "
     "key only counts if committed while the classical key "
     "was still trusted, verified before any account lookup"),
    (r"lamports|rent_exempt|minimum_balance", "lamports",
     "lamport handling present — candidate: the account stays "
     "rent-exempt after every withdrawal"),
]


def intake(source_text):
    out = []
    for pattern, kind, draft in SIGNALS:
        hits = len(re.findall(pattern, source_text))
        if hits:
            out.append({"kind": kind, "hits": hits, "draft": draft,
                        "status": "draft — needs human approval"})
    return out


# --- pricing -------------------------------------------------------------
# One proof check = one metered job on the voucher rail. Test prices
# only, same honesty as the answer calculator: settlement does not
# exist yet, so nobody can actually pay this today.

CHECK_MICRO_USD = 250_000  # $0.25 per check, test price


def price_check(sol_usd):
    usdc = CHECK_MICRO_USD / 1_000_000
    return {"micro_usd": CHECK_MICRO_USD, "usdc": usdc,
            "sol": (usdc / sol_usd) if sol_usd else None,
            "note": "test price; voucher settlement not live yet"}


# --- report card ----------------------------------------------------------

def report_card():
    audit = audit_lean([HERE / "Vault.lean"])
    diff = second_reading()
    kernel = audit["kernel"]
    proved = ["deposit adds exactly the amount to the pool",
              "deposit leaves other owners untouched",
              "withdrawal over shares is refused",
              "withdrawal never grows the pool",
              "withdrawal leaves other owners untouched"]
    if kernel["checked"] and kernel["ok"]:
        proved_note = "kernel-checked with the local Lean toolchain"
    elif kernel["checked"]:
        proved_note = "kernel check FAILED — see audit output"
    else:
        proved_note = ("statements written sorry-free; kernel check "
                       "pending a Lean toolchain on this machine")
    return {
        "proved": proved, "proved_note": proved_note,
        "escapes_found": audit["escapes"],
        "exercised": ["model vs independent ledger on "
                      f"{diff['rounds']:d} generated "
                      "operation sequences: "
                      + ("agree" if diff["agree"] else "DISAGREE")],
        "unchecked": ["account ownership / PDA derivation on chain",
                      "CPI target pinning in any real program",
                      "compiled bytecode vs this model",
                      "anything about a program that is not this vault",
                      "quantum readiness of any real authority key"],
        "not_an_audit": True,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(prog="proofseat")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("audit")
    sub.add_parser("diff")
    sub.add_parser("bench")
    sub.add_parser("report")
    p = sub.add_parser("intake")
    p.add_argument("file")
    p = sub.add_parser("price")
    p.add_argument("--sol-usd", type=float, default=0.0)
    sub.add_parser("harness")
    sub.add_parser("settlement")
    p = sub.add_parser("tie")
    p.add_argument("program_id")
    p.add_argument("--expected", default=None)
    p = sub.add_parser("inventory")
    p.add_argument("program_id")
    p = sub.add_parser("txsize")
    p.add_argument("--body", type=int, default=300)
    p.add_argument("--signers", default="ml-dsa-44",
                   help="comma-separated scheme names")
    p = sub.add_parser("readiness")
    p.add_argument("program_id")
    p = sub.add_parser("idl")
    p.add_argument("file")
    p = sub.add_parser("vacuity")
    p.add_argument("expression")
    p.add_argument("--domain", default="pooled=0,50,100;shares=0,50,100")
    sub.add_parser("corpus")
    p = sub.add_parser("attest")
    p.add_argument("receipt_file")
    p.add_argument("program_id")
    p = sub.add_parser("spec")
    p.add_argument("file")
    p = sub.add_parser("pqscan")
    p.add_argument("file")
    sub.add_parser("diffcorpus")
    p = sub.add_parser("run-elf")
    p.add_argument("file")
    p = sub.add_parser("keys")
    p.add_argument("file")
    p = sub.add_parser("templates")
    p.add_argument("kind", nargs="?")
    p = sub.add_parser("prcheck")
    p.add_argument("file")
    p = sub.add_parser("cubench")
    p.add_argument("file", nargs="?")
    p = sub.add_parser("txwire")
    p.add_argument("file", help="hex/base64 tx, or - for stdin text")
    p = sub.add_parser("cpireach")
    p.add_argument("file")
    p = sub.add_parser("pqbind")
    p.add_argument("file", help="Rust source or Cargo.toml")
    p = sub.add_parser("layout")
    p.add_argument("file")
    p = sub.add_parser("validator")
    p.add_argument("what", nargs="?", default="report",
                   choices=["report", "probe", "counter", "cpi",
                            "compiled"])
    p.add_argument("--elf", default=None,
                   help="run this program ELF instead of the demos")
    p = sub.add_parser("bridge")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--elf", help="local ELF file")
    src.add_argument("--program-id", help="deployed program id")
    mdl = p.add_mutually_exclusive_group(required=True)
    mdl.add_argument("--model", help="built-in model name")
    mdl.add_argument("--model-file", help="path.py:function")
    p.add_argument("--expected", default=None,
                   help="expected ELF sha256 pin")
    p.add_argument("--rounds", type=int, default=None,
                   help="generated inputs (default 256 "
                        "interpreter, 128 litesvm)")
    p.add_argument("--seed", type=int, default=20261223)
    p.add_argument("--max-len", type=int, default=64)
    p.add_argument("--rpc", default=None)
    p.add_argument("--runtime", default="interpreter",
                   choices=["interpreter", "litesvm"],
                   help="interpreter: model vs .text in the local "
                        "sBPF interpreter; litesvm: model vs ELF "
                        "executed by LiteSVM with real account "
                        "serialization (still not a validator)")
    p.add_argument("--input-target", default="instruction",
                   choices=["instruction", "account", "both"],
                   help="litesvm only: where generated input "
                        "bytes go")
    p.add_argument("--account-hex", default=None,
                   help="litesvm only: fixed data-account bytes "
                        "as hex (default 64 zero bytes)")
    a = ap.parse_args(argv)
    if a.cmd == "audit":
        out = audit_lean([HERE / "Vault.lean"])
    elif a.cmd == "diff":
        out = second_reading()
    elif a.cmd == "bench":
        out = paired_bench()
    elif a.cmd == "report":
        out = report_card()
    elif a.cmd == "harness":
        import harness
        out = harness.harness_report()
    elif a.cmd == "settlement":
        import settlement
        out = settlement.spec_properties()
    elif a.cmd == "tie":
        import chain
        out = chain.tie(a.program_id, a.expected)
    elif a.cmd == "inventory":
        import chain
        out = chain.quantum_inventory(a.program_id)
    elif a.cmd == "txsize":
        import qday
        out = qday.txsize(a.body,
                          [s.strip() for s in a.signers.split(",")
                           if s.strip()])
    elif a.cmd == "readiness":
        import chain
        import qday
        inv = chain.quantum_inventory(a.program_id)
        out = {"inventory": inv,
               "readiness": qday.readiness(inv)}
    elif a.cmd == "idl":
        import idl as idl_mod
        out = idl_mod.intake_idl(Path(a.file).read_text(encoding="utf-8"))
    elif a.cmd == "vacuity":
        import vacuity
        domain = {}
        for part in a.domain.split(";"):
            name, vals = part.split("=", 1)
            domain[name.strip()] = [int(v) for v in vals.split(",")]
        out = vacuity.check_vacuity(a.expression, domain)
    elif a.cmd == "corpus":
        import corpus
        out = corpus.run_corpus()
    elif a.cmd == "attest":
        import attestation
        import chain
        receipt = json.loads(Path(a.receipt_file).read_text())
        tied = chain.tie(a.program_id)
        current = {"program_id": a.program_id,
                   "elf_sha256": tied.get("bytecode_sha256"),
                   "upgrade_authority": tied.get("upgrade_authority")}
        out = attestation.check_staleness(receipt, current)
    elif a.cmd == "spec":
        import budget
        out = budget.spec_dsl(Path(a.file).read_text(encoding="utf-8"))
    elif a.cmd == "pqscan":
        import budget
        out = budget.pq_scan(Path(a.file).read_text(encoding="utf-8"))
    elif a.cmd == "diffcorpus":
        import budget
        out = budget.diff_corpus_report()
    elif a.cmd == "run-elf":
        import sbpf
        out = sbpf.run_elf(Path(a.file).read_bytes())
    elif a.cmd == "keys":
        import keys
        out = keys.inventory_idl(Path(a.file).read_text())
    elif a.cmd == "templates":
        import templates
        out = templates.check_templates(a.kind)
    elif a.cmd == "prcheck":
        import prcheck
        out = prcheck.run_gate(json.loads(Path(a.file).read_text()))
        print(json.dumps(out, indent=2, default=str))
        return 0 if out["ok"] else 1
    elif a.cmd == "cubench":
        import cubench
        out = (cubench.measure_elf(Path(a.file).read_bytes())
               if a.file else cubench.run_benchmarks())
    elif a.cmd == "txwire":
        import txwire
        text = (sys.stdin.read() if a.file == "-"
                else Path(a.file).read_text(encoding="utf-8"))
        try:
            out = txwire.parse_transaction(
                txwire.decode_input(text))
        except txwire.WireError as exc:
            print(json.dumps({"ok": False, "error": str(exc)}))
            return 1
    elif a.cmd == "cpireach":
        import cpireach
        out = cpireach.scan_source(
            Path(a.file).read_text(encoding="utf-8"))
    elif a.cmd == "pqbind":
        import pqbind
        text = Path(a.file).read_text(encoding="utf-8")
        out = (pqbind.check_cargo(text)
               if a.file.endswith(".toml")
               else pqbind.scan_source(text))
    elif a.cmd == "layout":
        import layout
        out = layout.parse_layouts(
            Path(a.file).read_text(encoding="utf-8"))
    elif a.cmd == "bridge":
        import bridge
        try:
            if a.model_file:
                model = bridge.load_model(a.model_file)
                name = a.model_file
            elif a.model in bridge.MODELS:
                model, name = bridge.MODELS[a.model], a.model
            else:
                raise ValueError(
                    f"unknown model {a.model}; built-ins: "
                    + ", ".join(sorted(bridge.MODELS)))
            kw = {"model_name": name,
                  "rounds": a.rounds if a.rounds is not None
                  else (128 if a.runtime == "litesvm" else 256),
                  "seed": a.seed, "max_len": a.max_len,
                  "expected_sha256": a.expected}
            if a.runtime == "litesvm":
                import litesvm_bridge
                kw["input_target"] = a.input_target
                if a.account_hex is not None:
                    kw["account_data"] = bytes.fromhex(
                        a.account_hex)
                if a.program_id:
                    if a.rpc:
                        kw["url"] = a.rpc
                    out = litesvm_bridge.bridge_deployed_litesvm(
                        a.program_id, model, **kw)
                else:
                    out = litesvm_bridge.bridge_file_litesvm(
                        a.elf, model, **kw)
            elif a.program_id:
                if a.rpc:
                    kw["url"] = a.rpc
                out = bridge.bridge_deployed(a.program_id, model,
                                             **kw)
            else:
                out = bridge.bridge_file(a.elf, model, **kw)
        except (OSError, ValueError) as exc:
            print(json.dumps({"ok": False, "error": str(exc)}))
            return 1
        print(json.dumps(out, indent=2, default=str))
        return 0 if out["ok"] else 1
    elif a.cmd == "validator":
        import validator
        if a.elf:
            out = validator.run_elf(Path(a.elf).read_bytes())
        elif a.what == "probe":
            out = validator.probe_toolchain()
        elif a.what == "counter":
            out = (validator.demo_counter()
                   if validator.find_litesvm_home()
                   else validator.interpreter_counter())
        elif a.what == "cpi":
            out = validator.demo_cpi()
        elif a.what == "compiled":
            import compiled_program
            out = compiled_program.demo_settlement()
        else:
            out = validator.validator_report()
    elif a.cmd == "intake":
        out = intake(Path(a.file).read_text(encoding="utf-8"))
    else:
        out = price_check(a.sol_usd)
    print(json.dumps(out, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
