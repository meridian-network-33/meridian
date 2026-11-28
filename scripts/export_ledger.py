"""Export the public voucher ledger from the router's signed record.

Reads router/ledger.jsonl — every voucher the router ever signed — and
verifies each entry twice before publishing it: the Ed25519 signature
against the entry's session public key, and the usage chain, rebuilt
from the genesis hash through the entry's own record (the chain
restarts at genesis whenever the session key changes, which is also
when a channel's running total resets to 1 — entry 6 is exactly that
case). An entry that fails either check stops the build: the public
ledger never prints an unverified voucher.

Writes website/assets/ledger.json, which the site fetches and renders
as the table in #ledger. The page also carries the same entries as
static fallback rows, so the section reads even if the fetch fails.

Redaction: the ledger is a payment record, not a directory. Channel
ids are masked in the middle (chan-...-001), and the usage head,
signature and session public key are truncated to their first and
last characters — enough to identify an entry and to cross-check it
against the full values in the repo, not enough to reprint the raw
record. The voucher message itself is not published here at all: it
contains the full channel id. The first voucher is already printed
in full in #settlement, with the one-liner that verifies it; the
ledger section carries the one-liner that verifies all seven.

Usage:  python3 scripts/export_ledger.py
No network, no keys. Deterministic: same ledger, same JSON (except
generated_utc).
"""

import json
import os
import sys
from datetime import UTC, datetime

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.dirname(_HERE)
LEDGER = os.path.join(_REPO, "router", "ledger.jsonl")
OUT = os.path.join(_REPO, "website", "assets", "ledger.json")

sys.path.insert(0, os.path.join(_REPO, "router"))
from voucher import (  # noqa: E402
    SessionKey,
    canonical_message,
    usage_genesis,
    usage_next,
)


def _short(value, head, tail):
    """First `head` chars, an ellipsis, last `tail` chars."""
    return value[:head] + "\u2026" + value[-tail:]


def _redact_channel(channel):
    """chan-qwen-001 -> chan-...-001: prefix and number stay, the
    middle — the routing handle — is masked."""
    parts = channel.split("-")
    if len(parts) >= 3:
        return parts[0] + "-\u2026-" + parts[-1]
    return _short(channel, 4, 3)


def _usage_record(entry):
    return (
        f'{entry["channel"]}|{entry["model"]}|'
        f'{entry["prompt_tokens"]}|{entry["completion_tokens"]}|'
        f'{entry["cost_micro_usd"]}'
    )


def load_ledger(path=LEDGER):
    """One parsed voucher entry per line of the ledger."""
    entries = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries


def verify_entry(entry, chains):
    """Signature + usage chain for one entry.

    `chains` maps (channel, session key) to the running usage head,
    so a channel's chain restarts at genesis exactly when its
    session key changes. Returns (signature_ok, chain_ok).
    """
    msg = canonical_message(
        entry["channel"], entry["cumulative_micro_usd"],
        entry["usage_head"], entry["issued"])
    message_ok = msg.decode("utf-8") == entry["voucher_message"]
    signature_ok = message_ok and SessionKey.verify(
        entry["session_public_key_hex"], msg,
        bytes.fromhex(entry["voucher_signature_hex"]))
    key = (entry["channel"], entry["session_public_key_hex"])
    prev = chains.get(key)
    if prev is None:
        head = usage_next(usage_genesis(), _usage_record(entry))
    else:
        head = usage_next(prev, _usage_record(entry))
    chains[key] = head
    chain_ok = head.hex() == entry["usage_head"]
    return signature_ok, chain_ok


def build(entries):
    """Verify every entry, then redact it for publication.

    Raises ValueError on the first entry that fails either check —
    the public ledger never prints an unverified voucher.
    """
    chains = {}
    rows = []
    for i, e in enumerate(entries, start=1):
        signature_ok, chain_ok = verify_entry(e, chains)
        if not (signature_ok and chain_ok):
            raise ValueError(
                f"ledger entry {i} ({e['channel']}, issued "
                f"{e['issued']}) failed verification: "
                f"signature={signature_ok} chain={chain_ok}")
        issued = datetime.fromtimestamp(e["issued"], tz=UTC)
        rows.append({
            "seq": i,
            "issued_utc": issued.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "channel": _redact_channel(e["channel"]),
            "model": e["model"],
            "prompt_tokens": int(e["prompt_tokens"]),
            "completion_tokens": int(e["completion_tokens"]),
            "tokens": int(e["prompt_tokens"]) + int(e["completion_tokens"]),
            "cost_micro_usd": int(e["cost_micro_usd"]),
            "cumulative_micro_usd": int(e["cumulative_micro_usd"]),
            "usage_head": _short(e["usage_head"], 8, 8),
            "signature": _short(e["voucher_signature_hex"], 16, 16),
            "session_public_key": _short(e["session_public_key_hex"], 8, 8),
            "signature_valid": True,
            "usage_chain_valid": True,
        })
    total_tokens = sum(r["tokens"] for r in rows)
    total_micro = sum(r["cost_micro_usd"] for r in rows)
    return {
        "generated_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ledger_entries": len(entries),
        "entries": rows,
        "total": {
            "answers": len(rows),
            "tokens": total_tokens,
            "earned_micro_usd": total_micro,
            "earned_usdc": total_micro / 1_000_000,
        },
    }


def main():
    entries = load_ledger()
    data = build(entries)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    print(f"{data['ledger_entries']} ledger entries, all verified "
          f"(signature + usage chain) -> {OUT}")
    print(f"  {data['total']['tokens']} tokens, "
          f"{data['total']['earned_micro_usd']} micro-USD "
          f"({data['total']['earned_usdc']} USDC)")


if __name__ == "__main__":
    main()
