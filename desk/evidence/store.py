"""Evidence store: turns documents into numbered, verifiable facts.

A Fact is a passage copied *verbatim* from a document, plus a stance tag.
Agents never write citations; they pick Fact IDs, and code attaches the passage.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass

from desk.data.loader import Dataset, Document
from desk.evidence.verifier import verify_quote

# Finance-specific tone words (in the spirit of Loughran & McDonald 2011: generic
# sentiment lists misread finance text, e.g. "liability" or "tax" are not negative).
POSITIVE = {"raised", "strong", "growth", "record", "won", "award", "expanded", "beat",
            "increase", "improved", "added", "healthy", "upgrade", "order"}
NEGATIVE = {"soft", "pressure", "decline", "loss", "weak", "fraud", "raided", "default",
            "downgrade", "impairment", "probe", "cut", "fell", "crash", "penalty"}
# Inflected forms common in real wire copy (Reuters, PTI, ET); the core lists above came from the mock news.
POSITIVE |= {"rose", "rise", "rises", "gain", "gains", "gained", "jumped", "jumps", "surged", "surges", "beats",
             "upgraded", "outperformed", "wins", "boosted", "strongest"}
NEGATIVE |= {"slow", "slower", "slowdown", "subdued", "muted", "weaker", "declined", "declines", "falls", "drop",
             "dropped", "drops", "plunged", "slumped", "tumbled", "missed", "misses", "downgraded", "losses",
             "headwinds", "shortfall"}

_SENTENCE = re.compile(r"(?<=[.!?])\s+")


@dataclass(frozen=True)
class Fact:
    fact_id: str
    doc_id: str
    company_id: str | None
    date: str
    source: str
    source_type: str
    kind: str
    passage: str
    stance: int  # +1 supportive, -1 adverse, 0 neutral

    def to_dict(self) -> dict:
        return asdict(self)


# Interest-rate news ("RBI raised the repo rate") is not company news: word tone says nothing about the
# company, and the quant engine already prices it through each sector's measured RBI sensitivity.
# Counting it again would double count it, and "raised" would read as good news.
# Only central-bank decisions: "HDFC Bank raises FD interest rates" is company news and keeps its tone.
_RATE_NEWS = re.compile(r"\b(repo rate|policy rates?|monetary policy|MPC|central bank|federal reserve|"
                        r"(?:RBI|Fed)(?:'s)? (?:\w+ ){0,2}rates? (?:cut|hike|decision)s?)\b", re.IGNORECASE)


def stance_of(text: str) -> int:
    if _RATE_NEWS.search(text):
        return 0
    # "X, but Y": the clause after "but" carries more weight (the VADER rule, Hutto & Gilbert 2014:
    # words before "but" count half, words after count 1.5 times).
    head, sep, tail = text.lower().partition(" but ")
    total = _tone(head) * (0.5 if sep else 1.0) + (1.5 * _tone(tail) if sep else 0.0)
    return (total > 0) - (total < 0)


def _tone(text: str) -> int:
    words = set(re.findall(r"[a-z]+", text))
    return len(words & POSITIVE) - len(words & NEGATIVE)


def sentences(doc: Document) -> list[str]:
    return [s.strip() for s in _SENTENCE.split(doc.text) if s.strip()]


class EvidenceStore:
    """Holds every fact the desk is allowed to cite. Facts from quarantined
    documents are never added (see desk.firewall)."""

    def __init__(self, ds: Dataset | None):
        self.ds = ds
        self.facts: dict[str, Fact] = {}

    def add_passage(self, doc: Document, passage: str, stance: int | None = None) -> Fact | None:
        if not verify_quote(doc.text, passage):
            return None  # not verbatim -> treated as hallucination, dropped
        fid = f"F{len(self.facts) + 1:04d}"
        fact = Fact(fid, doc.doc_id, doc.company_id, doc.date, doc.source, doc.source_type,
                    doc.kind, passage, stance_of(passage) if stance is None else stance)
        self.facts[fid] = fact
        return fact

    def for_company(self, company_id: str) -> list[Fact]:
        return [f for f in self.facts.values() if f.company_id == company_id]

    def get(self, fact_id: str) -> Fact | None:
        return self.facts.get(fact_id)

    def cite(self, fact_id: str) -> str:
        f = self.facts[fact_id]
        return f'[{f.fact_id}] "{f.passage}" ({f.source}, {f.doc_id}, {f.date[:10]})'
