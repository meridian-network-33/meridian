"""Seat -> provider/model routing scored on cost, quality, latency.

The Coding Team has six seats (plan, code, tune, research, words,
review). Each seat has different needs: planning wants the smartest
model, words wants cheap-and-fast, review wants a different model
than the coder (same model reviewing itself catches less).

Routing is a scored decision, not a hardcoded map: every candidate
provider/model carries price, measured quality (from evals, see
meridian/evals.py) and latency; the router picks the best score for
the seat's weights and logs WHY, so a bad route is debuggable.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field

SEATS = ("plan", "code", "tune", "research", "words", "review")

# weight = how much the seat cares (quality, cost, latency)
SEAT_WEIGHTS = {
    "plan":     (0.70, 0.10, 0.20),
    "code":     (0.65, 0.15, 0.20),
    "tune":     (0.55, 0.20, 0.25),
    "research": (0.50, 0.20, 0.30),
    "words":    (0.25, 0.50, 0.25),
    "review":   (0.70, 0.15, 0.15),
}


@dataclass
class Candidate:
    provider: str            # e.g. "local", "malibu", "meridian-voucher"
    model: str
    price_in_micro_usd_per_mtok: int
    price_out_micro_usd_per_mtok: int
    quality: float           # 0..1, from eval harness, per seat if known
    latency_ms: int
    quality_by_seat: dict = field(default_factory=dict)

    def est_cost_micro_usd(self, prompt_tokens: int,
                           completion_tokens: int) -> int:
        raw = (prompt_tokens * self.price_in_micro_usd_per_mtok
               + completion_tokens * self.price_out_micro_usd_per_mtok)
        return max(-(-raw // 1_000_000), 1) if raw else 0


@dataclass
class Decision:
    seat: str
    provider: str
    model: str
    score: float
    reasons: list
    alternatives: list
    issued: int = field(default_factory=lambda: int(time.time()))

    def to_json(self) -> str:
        return json.dumps(self.__dict__)


def route(seat: str, candidates: list[Candidate],
          prompt_tokens: int = 2000, completion_tokens: int = 1000,
          exclude_models: tuple = (), max_cost_micro_usd: int | None = None,
          ) -> Decision:
    """Pick the best candidate for a seat. `exclude_models` enforces
    reviewer != coder. Raises ValueError if nothing qualifies."""
    if seat not in SEAT_WEIGHTS:
        raise ValueError(f"unknown seat {seat!r}, expected one of {SEATS}")
    wq, wc, wl = SEAT_WEIGHTS[seat]
    pool = [c for c in candidates if c.model not in exclude_models]
    if max_cost_micro_usd is not None:
        pool = [c for c in pool
                if c.est_cost_micro_usd(prompt_tokens, completion_tokens)
                <= max_cost_micro_usd]
    if not pool:
        raise ValueError(f"no candidate qualifies for seat {seat}")
    costs = [c.est_cost_micro_usd(prompt_tokens, completion_tokens)
             for c in pool]
    lats = [c.latency_ms for c in pool]
    scored = []
    for c, cost in zip(pool, costs, strict=False):
        q = c.quality_by_seat.get(seat, c.quality)
        # cost/latency normalized 0..1 across pool; free+fast = 1
        cs = 1.0 - (cost / max(costs)) if max(costs) else 1.0
        ls = 1.0 - (c.latency_ms / max(lats)) if max(lats) else 1.0
        score = wq * q + wc * cs + wl * ls
        scored.append((score, c, q, cost))
    scored.sort(key=lambda t: -t[0])
    score, best, q, cost = scored[0]
    reasons = [
        f"quality {q:.2f} (weight {wq})",
        f"est cost {cost} micro-USD for {prompt_tokens}+{completion_tokens} tok",
        f"latency {best.latency_ms}ms",
    ]
    if exclude_models:
        reasons.append(f"excluded {list(exclude_models)} (reviewer != coder)")
    return Decision(seat, best.provider, best.model, round(score, 4),
                    reasons,
                    [{"provider": c.provider, "model": c.model,
                      "score": round(s, 4)} for s, c, _, _ in scored[1:]])
