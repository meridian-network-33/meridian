"""Build the provider leaderboard from the voucher ledger.

Reads router/providers.json (the registered channels) and
router/ledger.jsonl (every voucher the router ever signed) and ranks
the channels by answers served, all time. The public demo backend is
NOT a channel — it is a separate deployment — so it is not in this
file; the site prints it as its own stamped row and fills its live
cells from /v1/demo/health in the browser.

Writes website/assets/leaderboard.json, which the site fetches and
renders as the table in #leaderboard. The page also carries the same
numbers as static fallback rows, so the section is readable even if
the fetch fails.

Usage:  python3 scripts/build_leaderboard.py
No network, no keys. Deterministic: same ledger, same JSON.
"""

import json
import os
from datetime import UTC, datetime

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
PROVIDERS = os.path.join(_REPO, "router", "providers.json")
LEDGER = os.path.join(_REPO, "router", "ledger.jsonl")
OUT = os.path.join(_REPO, "website", "assets", "leaderboard.json")

# Channel id -> the name the site calls the shrine. Unknown channels
# fall back to their id, so a new channel never breaks the build.
SHRINE_NAMES = {
    "qwen2.5-0.5b": "Qwen shrine",
    "qwen2.5-1.5b": "Qwen 1.5B shrine",
    "smollm2-360m": "SmolLM shrine",
}


def load_providers(path=PROVIDERS):
    """The registered channels, in providers.json order."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_ledger(path=LEDGER):
    """Yield one parsed voucher entry per line of the ledger."""
    entries = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries


def build(providers, entries):
    """Rank every registered channel by answers served, all time.

    Sums cost_micro_usd per entry — each line is one signed voucher
    for one answer — so a channel that restarts (cumulative resets
    to 1) is never double-counted. A registered channel with no
    vouchers still ranks, at zero: absence is a result, not a gap.
    Ties break on channel id, so the order is deterministic.
    """
    by_channel = {}
    for e in entries:
        row = by_channel.setdefault(e["channel"], {
            "answers": 0,
            "tokens": 0,
            "earned_micro_usd": 0,
        })
        row["answers"] += 1
        row["tokens"] += int(e["prompt_tokens"]) + int(e["completion_tokens"])
        row["earned_micro_usd"] += int(e["cost_micro_usd"])
    rows = []
    for p in providers:
        counts = by_channel.get(p["channel_id"], {
            "answers": 0, "tokens": 0, "earned_micro_usd": 0})
        rows.append({
            "channel": p["channel_id"],
            "model": p["model_id"],
            "shrine": SHRINE_NAMES.get(p["model_id"], p["model_id"]),
            "where": "local",
            "answers": counts["answers"],
            "tokens": counts["tokens"],
            "earned_micro_usd": counts["earned_micro_usd"],
        })
    rows.sort(key=lambda r: (-r["answers"], r["channel"]))
    for i, r in enumerate(rows, start=1):
        r["rank"] = i
    total_answers = sum(r["answers"] for r in rows)
    total_tokens = sum(r["tokens"] for r in rows)
    total_micro = sum(r["earned_micro_usd"] for r in rows)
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
    providers = load_providers()
    entries = load_ledger()
    data = build(providers, entries)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    print(f"{data['ledger_entries']} ledger entries, "
          f"{len(data['rows'])} channels -> {OUT}")
    for r in data["rows"]:
        print(f"  #{r['rank']} {r['channel']} ({r['model']}): "
              f"{r['answers']} answers, {r['earned_micro_usd']} micro-USD")


if __name__ == "__main__":
    main()
