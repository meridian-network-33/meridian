"""Eval harness: measure seat output quality, feed it to routing.

Fixtures live in evals/*.json (promptfoo-style: prompt + assertions).
Assertions are deterministic (contains / not_contains / regex /
max_chars / json_keys) so evals run offline in CI with canned or
live outputs alike. A provider's quality score for a seat is its
pass rate; routing consumes exactly that number — no vibes.
"""
from __future__ import annotations

import glob
import json
import os
import re


def load_fixtures(directory: str = "evals") -> list[dict]:
    out = []
    for path in sorted(glob.glob(os.path.join(directory, "*.json"))):
        with open(path, encoding="utf-8") as f:
            out.extend(json.load(f))
    return out


def check(assertion: dict, output: str) -> bool:
    kind, value = assertion["type"], assertion.get("value")
    if kind == "contains":
        return value.lower() in output.lower()
    if kind == "not_contains":
        return value.lower() not in output.lower()
    if kind == "regex":
        return re.search(value, output, re.I | re.S) is not None
    if kind == "max_chars":
        return len(output) <= int(value)
    if kind == "json_keys":
        try:
            data = json.loads(output)
        except (ValueError, TypeError):
            return False
        return all(k in data for k in value)
    raise ValueError(f"unknown assertion type {kind!r}")


def score_output(fixture: dict, output: str) -> dict:
    results = [check(a, output) for a in fixture["assertions"]]
    return {"id": fixture["id"], "seat": fixture["seat"],
            "passed": sum(results), "total": len(results),
            "score": sum(results) / len(results) if results else 0.0}


def quality_by_seat(fixtures: list[dict], outputs: dict) -> dict:
    """outputs: fixture id -> model output. Returns seat -> 0..1."""
    agg: dict[str, list] = {}
    for fx in fixtures:
        if fx["id"] in outputs:
            agg.setdefault(fx["seat"], []).append(
                score_output(fx, outputs[fx["id"]])["score"])
    return {seat: round(sum(v) / len(v), 4) for seat, v in agg.items()}
