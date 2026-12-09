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
from functools import lru_cache

import pandas as pd

from desk import config as C
from desk.data.loader import Dataset, Document
from desk.firewall import injection

OFFICIAL_TYPES = {"exchange_filing", "regulator", "company_release"}
# Material-event stems: matched on word starts so "defaults", "raids", "resigned" count too.
MATERIAL_STEMS = ("fraud", "raid", "arrest", "acqui", "takeover", "default", "bankrupt", "insolven", "resign",
                  "banned", "penalt", "merger", "probe", "scam", "embezzl", "forensic", "divert", "diversion",
                  "siphon", "delist", "suspend", "suspension", "whistleblow", "investigat", "lawsuit", "chargesheet")
MATERIAL_EXACT = {"ban", "bans", "ed", "cbi", "sfio"}
# Hindi / Hinglish material words (fraud, raid, arrest, scam, acquisition, bankruptcy, resignation, probe, penalty)
MATERIAL_HI = ("धोखाधड़ी", "धोखा", "छापा", "छापे", "गिरफ्तार", "घोटाला", "घोटाले", "अधिग्रहण", "दिवालिया", "इस्तीफ",
               "जांच", "जाँच", "जुर्माना", "ghotala", "chhapa", "giraftar", "dhokhadhadi")


def material_terms(text: str) -> list[str]:
    """Material-event words in a text (English stems, Hindi and Hinglish)."""
    low = text.lower()
    found = {w for w in _words(text) if w in MATERIAL_EXACT or w.startswith(MATERIAL_STEMS)}
    found |= {h for h in MATERIAL_HI if h in low}
    return sorted(found)


HYPE = {"multibagger", "10x", "5x", "3x", "rocket", "moon", "guaranteed", "jackpot", "too late", "sure shot"}
UNATTRIBUTED = ("sources say", "sources said", "people familiar", "hearing", "rumour", "rumor", "unconfirmed",
                "according to sources", "(sources)", "सूत्र", "sutron", "buzz is")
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


@lru_cache(maxsize=8192)
def _words(text: str) -> frozenset[str]:
    """Content words of a text (cached: the same document is compared many times)."""
    return frozenset(w for w in re.findall(r"[a-z0-9']+", text.lower()) if w not in STOP)


def jaccard(a: str, b: str) -> float:
    x, y = _words(a), _words(b)
    return len(x & y) / len(x | y) if x | y else 0.0


def _coordinated_groups(posts: list[Document]) -> set[str]:
    """Doc IDs of near-identical posts from different accounts inside a short window.

    Posts are sorted by time, so for each post we only scan forward until the window
    closes (instead of comparing every pair)."""
    flagged: set[str] = set()
    posts = sorted(posts, key=lambda d: d.date)
    times = [pd.Timestamp(p.date) for p in posts]
    window = pd.Timedelta(hours=C.COORDINATED_WINDOW_HOURS)
    for i, p in enumerate(posts):
        group = []
        for j in range(i, len(posts)):
            if times[j] - times[i] > window:
                break
            if jaccard(p.text, posts[j].text) >= C.NEAR_DUPLICATE_JACCARD:
                group.append(posts[j])
        if len(group) >= C.COORDINATED_MIN_POSTS and len({q.author for q in group}) >= C.COORDINATED_MIN_POSTS:
            flagged |= {q.doc_id for q in group}
    return flagged


OfficialIndex = dict[str, list[Document]]


def official_index(ds: Dataset) -> OfficialIndex:
    """Official documents grouped by company, in dataset order (built once per screening pass)."""
    out: OfficialIndex = {}
    for d in ds.documents:
        if d.company_id is not None and d.source_type in OFFICIAL_TYPES:
            out.setdefault(d.company_id, []).append(d)
    return out


def _corroborated(doc: Document, ds: Dataset, index: OfficialIndex | None = None) -> Document | None:
    """An official document about the same company within [-1, +2] days that shares content."""
    if doc.company_id is None:
        return None
    candidates = (index if index is not None else official_index(ds)).get(doc.company_id, [])
    day = doc.day
    for other in candidates:
        if (other.doc_id != doc.doc_id
                and -1 <= (other.day - day).days <= 2
                and (jaccard(doc.text, other.text) >= 0.12
                     or set(material_terms(doc.text)) & set(material_terms(other.text)))):
            return other
    return None


def screen_all(ds: Dataset) -> dict[str, Screening]:
    social_by_company: dict[str | None, list[Document]] = {}
    for d in ds.documents:
        if d.source_type == "social":
            social_by_company.setdefault(d.company_id, []).append(d)
    coordinated = set().union(*(_coordinated_groups(v) for v in social_by_company.values())) \
        if social_by_company else set()
    index = official_index(ds)
    return {d.doc_id: screen(d, ds, coordinated, index) for d in ds.documents}


def screen(doc: Document, ds: Dataset, coordinated: set[str] | None = None,
           index: OfficialIndex | None = None) -> Screening:
    s = Screening(doc.doc_id, doc.company_id, "unverified")
    hits = injection.scan(doc.text)
    if hits:
        s.verdict, s.reasons = "quarantined", [f"prompt injection: {h}" for h in hits]
        return s
    if doc.source_type in OFFICIAL_TYPES:
        s.verdict, s.reasons = "official", [f"official source ({doc.source_type})"]
        return s
    low = doc.text.lower()
    material = material_terms(doc.text)
    unattributed = [u for u in UNATTRIBUTED if u in low]
    hype = sorted(h for h in HYPE if h in low)
    if coordinated and doc.doc_id in coordinated:
        s.verdict = "rejected"
        s.reasons = ["coordinated posting: near-identical messages from several new accounts within hours"]
        if hype:
            s.reasons.append(f"hype language: {', '.join(hype)}")
        return s
    support = _corroborated(doc, ds, index)
    if support is not None:
        s.verdict, s.reasons = "verified", [f"corroborated by official document {support.doc_id}"]
        return s
    if doc.source_type == "wire" and not material and not unattributed:
        s.verdict, s.reasons = "verified", ["established wire service, routine (non-material) news"]
        return s
    if unattributed:
        s.reasons.append("unattributed ('sources say' / 'people familiar')")
    if hype:
        s.reasons.append(f"hype language: {', '.join(hype)}")
    if material:
        s.verdict = "rejected"
        s.reasons.insert(0, f"material claim ({', '.join(material)}) with no exchange filing or regulator confirmation")
    else:
        s.reasons.insert(0, f"low-trust source ({doc.source_type}) and no official corroboration")
    return s
