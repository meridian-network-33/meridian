"""Brain memory: claim graph + contradiction detection over wiki pages.

Pages make claims like "X is Y", "X costs $N", "X runs on Z". This
module extracts (entity, attribute, value) claims with citations,
builds a graph, and flags pages that disagree about the same
entity+attribute — the failure mode of every AI memory that just
dumps vectors and never checks itself.

Extraction is deliberately deterministic (patterns, not an LLM) so
it runs offline, in CI, and its mistakes are debuggable. An LLM
extractor can plug into the same Claim shape later.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# "Entity is value." / "Entity costs $5." / "Entity runs on Solana."
_PATTERNS = [
    (re.compile(r"\b([A-Z][\w .-]{1,40}?) is (?:a |an |the )?([\w $./-]{2,60}?)[.\n]"),
     "is"),
    (re.compile(r"\b([A-Z][\w .-]{1,40}?) costs? (\$[\d,.]+[KMB]?)[.\n]"),
     "cost"),
    (re.compile(r"\b([A-Z][\w .-]{1,40}?) runs on ([\w .-]{2,40}?)[.\n]"),
     "runs_on"),
    (re.compile(r"\b([A-Z][\w .-]{1,40}?) (?:has|have) ([\d,]+) ([\w ]{2,30}?)[.\n]"),
     None),  # attribute = the noun phrase
]

_STOP_ENTITIES = {"It", "This", "That", "There", "The", "A", "An"}


@dataclass(frozen=True)
class Claim:
    entity: str
    attribute: str
    value: str
    page: str
    quote: str

    def key(self):
        return (self.entity.lower(), self.attribute.lower())


def extract_claims(page: str, text: str) -> list[Claim]:
    claims = []
    for pattern, attr in _PATTERNS:
        for m in pattern.finditer(text):
            entity = m.group(1).strip()
            if entity in _STOP_ENTITIES or len(entity) < 2:
                continue
            if attr is None:
                attribute, value = m.group(3).strip(), m.group(2).strip()
            else:
                attribute, value = attr, m.group(2).strip()
            claims.append(Claim(entity, attribute, value, page,
                                m.group(0).strip()))
    return claims


@dataclass
class ClaimGraph:
    claims: list = field(default_factory=list)

    def ingest(self, page: str, text: str) -> list[Claim]:
        new = extract_claims(page, text)
        self.claims.extend(new)
        return new

    def contradictions(self) -> list[dict]:
        """Same entity+attribute, different values, with citations.
        Numeric values that agree after normalization don't flag."""
        by_key: dict = {}
        for c in self.claims:
            by_key.setdefault(c.key(), []).append(c)
        out = []
        for (_entity, attr), group in sorted(by_key.items()):
            values = {}
            for c in group:
                values.setdefault(_normalize(c.value), []).append(c)
            if len(values) > 1:
                out.append({
                    "entity": group[0].entity, "attribute": attr,
                    "values": {v: [{"page": c.page, "quote": c.quote}
                                    for c in cs]
                               for v, cs in values.items()},
                })
        return out

    def entities(self) -> dict:
        graph: dict = {}
        for c in self.claims:
            graph.setdefault(c.entity, {}).setdefault(
                c.attribute, set()).add(c.value)
        return {e: {a: sorted(v) for a, v in attrs.items()}
                for e, attrs in sorted(graph.items())}

    def lint(self) -> dict:
        contra = self.contradictions()
        return {"claims": len(self.claims),
                "entities": len(self.entities()),
                "contradictions": len(contra),
                "ok": not contra,
                "details": contra}


def _normalize(value: str) -> str:
    v = value.strip().lower().rstrip(".")
    m = re.fullmatch(r"\$([\d,.]+)([kmb]?)", v)
    if m:
        mult = {"": 1, "k": 1_000, "m": 1_000_000, "b": 1_000_000_000}
        return str(int(float(m.group(1).replace(",", ""))
                       * mult[m.group(2)]))
    return re.sub(r"\s+", " ", v)
