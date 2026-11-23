"""Fetch OpenRouter list prices for the Arena, at build time.

OpenRouter's public model list needs no key. This script pulls it,
takes the two models the Arena and the calculator price against —
Gemma 3 4B (the cheap end) and Llama 3.3 70B (the big end) — and writes
website/assets/arena-prices.json with their per-1M-token prices, a
fetch date, and the exact cell text the Arena table shows.

The site reads that JSON in the browser and uses it for the Arena's
OpenRouter cell and the calculator's "elsewhere" rows; the HTML carries
the same prices as stamped fallback text, so the page never goes blank
if the fetch fails.

Why this exists: the Nov 17 prices were already stale by Nov 23 —
Gemma 3 4B moved from $0.05/$0.10 to $0.04/$0.05 per 1M tokens. A
comparison that quotes a price without a date is a brochure. The date
is stamped on the table, and this script is what keeps it honest.

Usage:  python3 scripts/fetch_arena_prices.py
On any fetch or parse failure it prints the error, exits non-zero,
and leaves the existing JSON untouched — a stale stamp is better
than a blank table, and a failed build must say so.
"""

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import UTC, datetime

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
OUT = os.path.join(_REPO, "website", "assets", "arena-prices.json")

SOURCE_URL = "https://openrouter.ai/api/v1/models"

# (OpenRouter model id, the name the site calls it). These are the two
# ends of the Arena's OpenRouter price range: the cheapest small model
# and the 70B mind. Change the ids here and the site follows.
TRACKED_MODELS = [
    ("google/gemma-3-4b-it", "Gemma 3 4B"),
    ("meta-llama/llama-3.3-70b-instruct", "Llama 3.3 70B"),
]


def price_per_1m(per_token):
    """OpenRouter quotes USD per token as a string; the site prices
    per 1M tokens. $0.00000004/token is $0.04 per 1M."""
    return round(float(per_token) * 1_000_000, 2)


def fmt_usd(per_1m):
    """$0.04, $0.71 — two decimals, the way OpenRouter lists them."""
    return f"${per_1m:.2f}"


def find_model(models, model_id):
    """Exact id first; a unique substring match second (so a renamed
    variant still resolves); anything else is an error, not a guess."""
    for m in models:
        if m.get("id") == model_id:
            return m
    matches = [m for m in models if model_id in (m.get("id") or "")]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise ValueError(
            f"ambiguous model id {model_id!r}: "
            + ", ".join(m["id"] for m in matches))
    raise ValueError(f"model {model_id!r} not in OpenRouter's list")


def build_payload(models_data, fetched):
    """The JSON the site reads: date stamp, source, both models, and
    the exact Arena cell text, so the page and the file can never
    disagree about the numbers."""
    models = []
    for model_id, name in TRACKED_MODELS:
        m = find_model(models_data, model_id)
        pricing = m.get("pricing") or {}
        models.append({
            "id": model_id,
            "name": name,
            "prompt_usd_per_1m": price_per_1m(pricing["prompt"]),
            "completion_usd_per_1m": price_per_1m(pricing["completion"]),
        })
    lo, hi = models[0], models[1]
    cell = (f"{fmt_usd(lo['prompt_usd_per_1m'])} / "
            f"{fmt_usd(lo['completion_usd_per_1m'])} ({lo['name']}) to "
            f"{fmt_usd(hi['prompt_usd_per_1m'])} / "
            f"{fmt_usd(hi['completion_usd_per_1m'])} ({hi['name']})")
    return {
        "fetched_utc": fetched.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fetched_date": f"{fetched:%b} {fetched.day}, {fetched:%Y}",
        "source": SOURCE_URL,
        "models": models,
        "arena_cell": cell,
    }


def fetch_models(url=SOURCE_URL):
    req = urllib.request.Request(url, headers={
        "User-Agent": "meridian-arena-prices/1.0",
        "Accept": "application/json",
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    return data["data"]


def main():
    try:
        models_data = fetch_models()
        payload = build_payload(models_data, datetime.now(UTC))
    except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
        print(f"fetch_arena_prices: FAILED — {e}", file=sys.stderr)
        print("existing arena-prices.json left untouched", file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
        f.write("\n")
    print(f"{payload['fetched_date']} — {payload['arena_cell']} -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
