#!/usr/bin/env python3
"""Meridian MCP server (stdio, JSON-RPC). No external deps.
Tools: brain_query, wiki_contradictions, seat_route, tab_balance.
Honest scope: local/offline logic; voucher tab is off-chain core,
on-chain SOL/USDC settlement not deployed."""
import json
import re
import sys

SEATS = ["plan", "code", "tune", "research", "words", "review"]


def brain_query(q, pages=None):
    pages = pages or {}
    hits = []
    for p, t in pages.items():
        if q.lower() in t.lower():
            start = max(0, t.lower().find(q.lower()) - 40)
            end = t.lower().find(q.lower()) + 80
            hits.append({"page": p, "snippet": t[start:end]})
    return {"query": q, "hits": hits,
            "note": "searches provided wiki pages; "
                    "pass pages={name:text}"}


def _nums(text):
    out = []
    for m in re.finditer(r"\$([\d,]+(?:\.\d+)?)\s*([KMB])?\b",
                         text, re.I):
        v = float(m.group(1).replace(",", ""))
        mult = {"K": 1e3, "M": 1e6, "B": 1e9}.get(
            (m.group(2) or "").upper(), 1)
        out.append(v * mult)
    return out


def wiki_contradictions(pages):
    claims = {}
    for p, t in pages.items():
        for s in re.split(r"\n|(?<=[a-z])\.\s", t):
            for v in _nums(s):
                key = re.sub(r"\$[\d,]+(?:\.\d+)?\s*[KMB]?", "",
                             s, flags=re.I)
                key = key.strip().lower().strip(" .")[:60]
                claims.setdefault(key, []).append((p, v))
    flags = [{"claim": k,
              "values": sorted({v for _, v in vs}),
              "pages": sorted({p for p, _ in vs})}
             for k, vs in claims.items()
             if len({v for _, v in vs}) > 1]
    return {"contradictions": flags}


def seat_route(seat, budget_usd=1.0):
    if seat not in SEATS:
        return {"error": f"seat must be one of {SEATS}"}
    lanes = [{"lane": "free-key", "cost": 0},
             {"lane": "local", "cost": 0},
             {"lane": "voucher", "cost": 0.01}]
    pick = lanes[0] if budget_usd >= 0 else lanes[1]
    return {"seat": seat, "lane": pick["lane"],
            "est_cost_usd": pick["cost"],
            "reviewer_never_coder": True,
            "note": "voucher lane off-chain core; "
                    "settlement roadmap"}


def tab_balance(tab=None):
    tab = tab or {"deposited": 0, "charged": 0, "currency": "USDC"}
    return {**tab,
            "balance": round(tab.get("deposited", 0)
                             - tab.get("charged", 0), 6),
            "note": "off-chain tab core; "
                    "on-chain settlement not deployed"}


TOOLS = {"brain_query": brain_query,
         "wiki_contradictions": wiki_contradictions,
         "seat_route": seat_route, "tab_balance": tab_balance}


def handle(req):
    m = req.get("method")
    i = req.get("id")
    if m == "initialize":
        return {"jsonrpc": "2.0", "id": i,
                "result": {"protocolVersion": "2024-11-05",
                           "capabilities": {"tools": {}},
                           "serverInfo": {"name": "meridian",
                                          "version": "0.1.0"}}}
    if m == "tools/list":
        tools = [{"name": n, "description": f"Meridian {n}",
                  "inputSchema": {"type": "object"}}
                 for n in TOOLS]
        return {"jsonrpc": "2.0", "id": i,
                "result": {"tools": tools}}
    if m == "tools/call":
        p = req.get("params", {})
        fn = TOOLS.get(p.get("name"))
        if not fn:
            return {"jsonrpc": "2.0", "id": i,
                    "error": {"code": -32601,
                              "message": "unknown tool"}}
        r = fn(**(p.get("arguments") or {}))
        return {"jsonrpc": "2.0", "id": i,
                "result": {"content": [{"type": "text",
                                        "text": json.dumps(r)}]}}
    return {"jsonrpc": "2.0", "id": i,
            "error": {"code": -32601,
                      "message": "unknown method"}}


if __name__ == "__main__":
    for line in sys.stdin:
        if line.strip():
            print(json.dumps(handle(json.loads(line))), flush=True)
