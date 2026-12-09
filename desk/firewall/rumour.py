"""Rumour and manipulation screen for news and social items. Rules first, explainable always.

Verdicts
  official     exchange filing / regulator / company release: usable evidence
  verified     trusted wire, or corroborated by an official document within days
  unverified   not corroborated, not material: shown to users, never used for forecasts
  rejected     material claim without corroboration, or coordinated hype
  quarantined  contains a prompt injection: never shown to any agent
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import pandas as pd

from desk import config as C
from desk.data.loader import Dataset, Document
from desk.firewall import injection

OFFICIAL_TYPES = {"exchange_filing", "regulator", "company_release"}
MATERIAL = {"fraud", "raid", "raided", "arrest", "arrested", "acquire", "acquired", "acquisition",
            "takeover", "default", "bankruptcy", "insolvency", "resign", "resigns", "ban", "banned",
            "penalty", "merger", "probe", "scam"}
HYPE = {"multibagger", "10x", "5x", "3x", "rocket", "moon", "guaranteed", "jackpot", "too late", "sure shot"}
UNATTRIBUTED = ("sources say", "people familiar", "hearing", "rumour", "rumor", "unconfirmed")
STOP = {"the", "a", "an", "of", "to", "in", "for", "and", "is", "it", "on", "by", "at", "with", "has", "be"}


@dataclass
class Screening:
    doc_id: str
    company_id: str | None
    verdict: str
    reasons: list[str] = field(default_factory=list)

    @property
    def usable(self) -> bool:
        return self.verdict in {"official", "verified"}


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9']+", text.lower()) if w not in STOP}


def jaccard(a: str, b: str) -> float:
    x, y = _words(a), _words(b)
    return len(x & y) / len(x | y) if x | y else 0.0


def _coordinated_groups(posts: list[Document]) -> set[str]:
    """Doc IDs of near-identical posts from different accounts inside a short window."""
    flagged: set[str] = set()
    posts = sorted(posts, key=lambda d: d.date)
    for i, p in enumerate(posts):
        t0 = pd.Timestamp(p.date)
        group = [q for q in posts[i:]
                 if pd.Timestamp(q.date) - t0 <= pd.Timedelta(hours=C.COORDINATED_WINDOW_HOURS)
                 and jaccard(p.text, q.text) >= C.NEAR_DUPLICATE_JACCARD]
        if len(group) >= C.COORDINATED_MIN_POSTS and len({q.author for q in group}) >= C.COORDINATED_MIN_POSTS:
            flagged |= {q.doc_id for q in group}
    return flagged


def _corroborated(doc: Document, ds: Dataset) -> Document | None:
    """An official document about the same company within [-1, +2] days that shares content."""
    if doc.company_id is None:
        return None
    day = doc.day
    for other in ds.documents:
        if (other.doc_id != doc.doc_id and other.company_id == doc.company_id
                and other.source_type in OFFICIAL_TYPES
                and -1 <= (other.day - day).days <= 2
                and (jaccard(doc.text, other.text) >= 0.12
                     or (_words(doc.text) & _words(other.text) & MATERIAL))):
            return other
    return None


def screen_all(ds: Dataset) -> dict[str, Screening]:
    social_by_company: dict[str | None, list[Document]] = {}
    for d in ds.documents:
        if d.source_type == "social":
            social_by_company.setdefault(d.company_id, []).append(d)
    coordinated = set().union(*(_coordinated_groups(v) for v in social_by_company.values())) \
        if social_by_company else set()
    return {d.doc_id: screen(d, ds, coordinated) for d in ds.documents}


def screen(doc: Document, ds: Dataset, coordinated: set[str] | None = None) -> Screening:
    s = Screening(doc.doc_id, doc.company_id, "unverified")
    hits = injection.scan(doc.text)
    if hits:
        s.verdict, s.reasons = "quarantined", [f"prompt injection: {h}" for h in hits]
        return s
    if doc.source_type in OFFICIAL_TYPES:
        s.verdict, s.reasons = "official", [f"official source ({doc.source_type})"]
        return s
    low = doc.text.lower()
    words = _words(doc.text)
    material = sorted(words & MATERIAL)
    hype = sorted(h for h in HYPE if h in low)
    if coordinated and doc.doc_id in coordinated:
        s.verdict = "rejected"
        s.reasons = ["coordinated posting: near-identical messages from several new accounts within hours"]
        if hype:
            s.reasons.append(f"hype language: {', '.join(hype)}")
        return s
    support = _corroborated(doc, ds)
    if support is not None:
        s.verdict, s.reasons = "verified", [f"corroborated by official document {support.doc_id}"]
        return s
    if doc.source_type == "wire" and not material:
        s.verdict, s.reasons = "verified", ["established wire service, routine (non-material) news"]
        return s
    if any(u in low for u in UNATTRIBUTED):
        s.reasons.append("unattributed ('sources say' / 'people familiar')")
    if hype:
        s.reasons.append(f"hype language: {', '.join(hype)}")
    if material:
        s.verdict = "rejected"
        s.reasons.insert(0, f"material claim ({', '.join(material)}) with no exchange filing or regulator confirmation")
    else:
        s.reasons.insert(0, f"low-trust source ({doc.source_type}) and no official corroboration")
    return s
