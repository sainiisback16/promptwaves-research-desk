"""Research agent (requirement 01): reads filings, transcripts and screened news,
and turns them into verified Facts. Also records every quant number as a
'computed' fact, so numeric claims are cited too.

LLM job here is narrow: pick verbatim sentences and tag stance. Code verifies
every quote and drops anything not found word-for-word in the source.
"""
from __future__ import annotations

import re

import pandas as pd

from desk.agents.llm import LLM, SYSTEM_RULES
from desk.data.loader import Dataset, Document
from desk.evidence import support
from desk.evidence.store import EvidenceStore, Fact, sentences, stance_of
from desk.firewall.injection import wrap_as_data
from desk.firewall.rumour import Screening
from desk.quant.features import PLAIN_NAMES

BOILERPLATE = re.compile(r"^(good (morning|evening)|welcome|thank you)", re.I)
MAX_DOCS_PER_COMPANY = 6
MEDIA = ("wire", "rss", "social")   # news outlets; filings and company releases are about their company by source
MAX_FACTS_PER_DOC = 3
MAX_QUOTE_CHARS = 600

EXTRACT_PROMPT = """Below are {k} documents about one company. From EACH document, copy up to {n}
sentences that matter most to an investor (results, guidance, orders, risks).
Copy them EXACTLY, character for character, and say which document each came from.
Return JSON: {{"facts": [{{"doc_id": "<id>", "quote": "<exact sentence>", "stance": 1 | 0 | -1}}]}}
stance: 1 = good for the company, -1 = bad, 0 = neutral.

{docs}"""


def _offline_pick(doc: Document) -> list[dict]:
    picks = []
    for s in sentences(doc):
        if BOILERPLATE.match(s):
            continue
        if re.search(r"\d", s) or stance_of(s) != 0:
            picks.append({"doc_id": doc.doc_id, "quote": s, "stance": stance_of(s)})
    return picks[:MAX_FACTS_PER_DOC]


def _offline_extract(docs: list[Document]) -> dict:
    return {"facts": [item for d in docs for item in _offline_pick(d)]}


def _valid_items(raw: object, docs: list[Document]) -> list[tuple[Document, str, int | None]]:
    """Schema check of the model's reply: known doc IDs, string quotes of sane length,
    at most MAX_FACTS_PER_DOC per document, reply order preserved."""
    by_id = {d.doc_id: d for d in docs}
    per_doc: dict[str, int] = {}
    out = []
    items = raw.get("facts", []) if isinstance(raw, dict) else []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        doc = by_id.get(str(item.get("doc_id", "")))
        quote = item.get("quote")
        if doc is None or not isinstance(quote, str) or len(quote) > MAX_QUOTE_CHARS:
            continue
        if per_doc.get(doc.doc_id, 0) >= MAX_FACTS_PER_DOC:
            continue
        per_doc[doc.doc_id] = per_doc.get(doc.doc_id, 0) + 1
        stance = item.get("stance") if item.get("stance") in (-1, 0, 1) else None
        out.append((doc, quote, stance))
    return out


def _about(doc: Document, cid: str) -> bool:
    """A news story is evidence about a company only if it names it. Yahoo tags one story to several
    tickers (an Airtel story to Jio Financial, a US-listed ADR round-up to HDFC Bank), and a story that
    does not name the company should not appear on its card as a reason."""
    return doc.source_type not in MEDIA or support.mentions_company(doc.text, cid)


def research_company(cid: str, ds: Dataset, store: EvidenceStore, screenings: dict[str, Screening],
                     llm: LLM) -> list[Fact]:
    """One LLM call per company (all usable documents together) to save API quota.
    Every quote is then verified word-for-word by code; anything else is dropped."""
    usable = [d for d in ds.docs_for(cid) if screenings.get(d.doc_id) and screenings[d.doc_id].usable
              and _about(d, cid)]
    usable = sorted(usable, key=lambda d: d.date)[-MAX_DOCS_PER_COMPANY:]
    if not usable:
        return []
    prompt = EXTRACT_PROMPT.format(k=len(usable), n=MAX_FACTS_PER_DOC,
                                   docs="\n\n".join(wrap_as_data(d.doc_id, d.text) for d in usable))
    out = llm.json(SYSTEM_RULES, prompt, fallback=lambda: _offline_extract(usable))
    facts = []
    for doc, quote, stance in _valid_items(out, usable):
        fact = store.add_passage(doc, quote, stance)
        if fact:
            facts.append(fact)
    return facts


def computed_facts(row: pd.Series, ds: Dataset, store: EvidenceStore) -> list[Fact]:
    """Each quant driver becomes a citable 'computed' fact pointing at the dataset tables."""
    facts = []
    for name, contribution in row["drivers"].items():
        value = row["signals"].get(name)
        if value is None:
            continue
        table = "earnings.csv" if name == "sue" else "macro_events.csv" if name == "macro" else "prices.csv"
        text = (f"{row['company_id']}, {PLAIN_NAMES[name]}: value {value:+.4f}, "
                f"pushing the score {'up' if contribution > 0 else 'down'} ({contribution:+.3f}).")
        doc = Document(doc_id=f"CALC-{row['company_id']}-{name}", date=str(ds.as_of.date()), kind="computed",
                       source=f"Quant engine, from {table}", source_type="computed", title=name, text=text,
                       company_id=row["company_id"])
        f = store.add_passage(doc, text, stance=1 if contribution > 0 else -1 if contribution < 0 else 0)
        if f:
            facts.append(f)
    return facts


def macro_fact(info: dict | None, ds: Dataset, store: EvidenceStore) -> Fact | None:
    if not info:
        return None
    doc = ds.doc(info["doc_id"])
    if doc is None:
        return None
    first = sentences(doc)[0]
    return store.add_passage(doc, first, stance=0)
