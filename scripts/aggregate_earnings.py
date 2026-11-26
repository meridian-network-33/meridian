"""Aggregate provider earnings from the voucher ledger.

Reads router/ledger.jsonl — every voucher the router ever signed — and
totals what each shrine (model) earned, in micro-USD and in USDC. The
money maps 1:1: 1 micro-USD is 1 USDC base unit (USDC has 6 decimals),
so the voucher total is the amount the settlement program pays.

Writes website/assets/earnings.json, which the site fetches and renders
as the leaderboard in #earnings. The page also carries the same numbers
as static fallback rows, so the section is readable even if the fetch
fails.

Usage:  python3 scripts/aggregate_earnings.py
No network, no keys. Deterministic: same ledger, same JSON.
"""

import json
import os
from datetime import UTC, datetime

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
LEDGER = os.path.join(_REPO, "router", "ledger.jsonl")
OUT = os.path.join(_REPO, "website", "assets", "earnings.json")

# Model id -> the name the site calls the shrine. Unknown models fall
# back to their id, so a new model never breaks the aggregation.
SHRINE_NAMES = {
    "qwen2.5-0.5b": "Qwen shrine",
    "qwen2.5-1.5b": "Qwen 1.5B shrine",
    "smollm2-360m": "SmolLM shrine",
}


def load_ledger(path=LEDGER):
    """Yield one parsed voucher entry per line of the ledger."""
    entries = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries


def aggregate(entries):
    """Total earnings per model, plus the network total.

    Sums cost_micro_usd per entry — each line is one signed voucher for
    one answer — so a channel that restarts (cumulative resets to 1)
    is never double-counted or under-counted.
    """
    by_model = {}
    for e in entries:
        row = by_model.setdefault(e["model"], {
            "model": e["model"],
            "shrine": SHRINE_NAMES.get(e["model"], e["model"]),
            "answers": 0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "tokens": 0,
            "earned_micro_usd": 0,
            "channels": set(),
        })
        row["answers"] += 1
        row["prompt_tokens"] += int(e["prompt_tokens"])
        row["completion_tokens"] += int(e["completion_tokens"])
        row["tokens"] += int(e["prompt_tokens"]) + int(e["completion_tokens"])
        row["earned_micro_usd"] += int(e["cost_micro_usd"])
        row["channels"].add(e["channel"])
    total_micro = sum(r["earned_micro_usd"] for r in by_model.values())
    rows = []
    for r in sorted(by_model.values(), key=lambda x: -x["earned_micro_usd"]):
        rows.append({
            "model": r["model"],
            "shrine": r["shrine"],
            "answers": r["answers"],
            "tokens": r["tokens"],
            "earned_micro_usd": r["earned_micro_usd"],
            # 1 micro-USD = 1 USDC base unit = 0.000001 USDC.
            "earned_usdc": r["earned_micro_usd"] / 1_000_000,
            "share": (r["earned_micro_usd"] / total_micro) if total_micro else 0,
            "channels": sorted(r["channels"]),
        })
    total_tokens = sum(r["tokens"] for r in rows)
    total_answers = sum(r["answers"] for r in rows)
    return {
        "generated_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ledger_entries": len(entries),
        "rows": rows,
        "total": {
            "answers": total_answers,
            "tokens": total_tokens,
            "earned_micro_usd": total_micro,
            "earned_usdc": total_micro / 1_000_000,
        },
    }


def main():
    entries = load_ledger()
    data = aggregate(entries)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    print(f"{data['ledger_entries']} ledger entries -> {OUT}")
    print(f"total: {data['total']['answers']} answers, "
          f"{data['total']['earned_micro_usd']} micro-USD "
          f"({data['total']['earned_usdc']:.6f} USDC)")


if __name__ == "__main__":
    main()
