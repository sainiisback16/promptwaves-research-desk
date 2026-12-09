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
from desk.evidence.store import EvidenceStore, Fact, sentences, stance_of
from desk.firewall.injection import wrap_as_data
from desk.firewall.rumour import Screening
from desk.quant.features import PLAIN_NAMES

BOILERPLATE = re.compile(r"^(good (morning|evening)|welcome|thank you)", re.I)
MAX_DOCS_PER_COMPANY = 6
MAX_FACTS_PER_DOC = 3

EXTRACT_PROMPT = """From the document below, copy up to {n} sentences that matter most to an investor
(results, guidance, orders, risks). Copy them EXACTLY, character for character.
Return JSON: {{"facts": [{{"quote": "<exact sentence>", "stance": 1 | 0 | -1}}]}}
stance: 1 = good for the company, -1 = bad, 0 = neutral.

{doc}"""


def _offline_pick(doc: Document) -> dict:
    picks = []
    for s in sentences(doc):
        if BOILERPLATE.match(s):
            continue
        if re.search(r"\d", s) or stance_of(s) != 0:
            picks.append({"quote": s, "stance": stance_of(s)})
    return {"facts": picks[:MAX_FACTS_PER_DOC]}


def research_company(cid: str, ds: Dataset, store: EvidenceStore, screenings: dict[str, Screening],
                     llm: LLM) -> list[Fact]:
    usable = [d for d in ds.docs_for(cid) if screenings.get(d.doc_id) and screenings[d.doc_id].usable]
    usable = sorted(usable, key=lambda d: d.date)[-MAX_DOCS_PER_COMPANY:]
    facts = []
    for doc in usable:
        out = llm.json(SYSTEM_RULES, EXTRACT_PROMPT.format(n=MAX_FACTS_PER_DOC, doc=wrap_as_data(doc.doc_id, doc.text)),
                       fallback=lambda d=doc: _offline_pick(d))
        for item in (out or {}).get("facts", [])[:MAX_FACTS_PER_DOC]:
            stance = item.get("stance") if item.get("stance") in (-1, 0, 1) else None
            fact = store.add_passage(doc, str(item.get("quote", "")), stance)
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
