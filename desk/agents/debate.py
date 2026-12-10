"""Debate (requirement 02): Bull, Bear and Skeptic argue from the same fact sheet;
the Judge writes the thesis.

Division of labour:
  * The PROBABILITY comes from the quant engine. The debate cannot invent it.
  * The judge may apply an event adjustment of at most +/-0.05, and only from
    recent official/verified event facts, each cited (config.MAX_EVENT_ADJUSTMENT).
  * Agents cite by Fact ID only; IDs not on the fact sheet are discarded.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from desk import config as C
from desk.agents.llm import LLM, SYSTEM_RULES
from desk.evidence import support
from desk.evidence.store import EvidenceStore, Fact
from desk.firewall import injection
from desk.firewall.rumour import Screening

EVENT_KINDS = {"news", "filing"}
EVENT_WINDOW_DAYS = 14
EVENT_STEP = 0.02
MAX_POINTS = 3
MAX_CLAIM_CHARS = 400

ROLE_PROMPT = """You are the {role} on a research desk. Company: {cid} (sector {sector}).
Quant probability that {cid} beats the index over the next 4 weeks: {p:.0%}.
Fact sheet (cite ONLY these IDs):
{sheet}
{extra}
Write 1-3 short points for your side in plain English. Every point must cite at least one fact ID,
and must only restate what its cited facts say: copy numbers and company IDs exactly as written there.
Points that the cited facts do not support are discarded automatically.
Return JSON: {{"points": [{{"claim": "<one sentence>", "fact_ids": ["F0001"]}}]}}"""


@dataclass
class Point:
    claim: str
    fact_ids: list[str]


@dataclass
class Verdict:
    company_id: str
    p_quant: float
    p_final: float
    adjustment: float
    adjustment_facts: list[str]
    stance: str
    bull: list[Point] = field(default_factory=list)
    bear: list[Point] = field(default_factory=list)
    skeptic: list[Point] = field(default_factory=list)
    ignored: list[dict] = field(default_factory=list)
    unsupported: list[dict] = field(default_factory=list)  # agent claims dropped by the support checker
    macro_effect: float = 0.0                               # part of p_quant from a recent RBI surprise
    macro_facts: list[str] = field(default_factory=list)    # the RBI statement it cites
    macro_basis: int = 0                                    # past RBI surprises the effect is measured on


def _sheet(facts: list[Fact]) -> str:
    return "\n".join(f"{f.fact_id} [{'+' if f.stance > 0 else '-' if f.stance < 0 else '0'}] "
                     f"({f.source}, {f.date[:10]}): {f.passage}" for f in facts)


def _validate(raw: object, facts: dict[str, Fact], unsupported: list[dict] | None = None) -> list[Point]:
    """Schema- and evidence-check an agent's reply. A point survives only if it has a short plain-text
    claim, cites at least one fact ID from the sheet, carries no injected instructions, and is
    supported by the passages it cites (desk.evidence.support). Dropped claims go to `unsupported`."""
    items = raw.get("points", []) if isinstance(raw, dict) else []
    points: list[Point] = []
    for item in (items if isinstance(items, list) else [])[:MAX_POINTS]:
        if not isinstance(item, dict):
            continue
        raw_ids = item.get("fact_ids", [])
        ids = [i for i in raw_ids if isinstance(i, str) and i in facts] if isinstance(raw_ids, list) else []
        claim = item.get("claim")
        if not isinstance(claim, str):
            continue
        claim = " ".join(claim.split())
        if not (ids and claim and len(claim) <= MAX_CLAIM_CHARS and not injection.scan(claim)):
            continue
        ids = list(dict.fromkeys(ids))
        result = support.check(claim, [facts[i].passage for i in ids])
        same = next((pt for pt in points if pt.claim.casefold() == claim.casefold()), None)
        if result.supported and same is not None:  # one claim, several sources: one bullet, all citations
            same.fact_ids += [i for i in ids if i not in same.fact_ids]
        elif result.supported:
            points.append(Point(claim, ids))
        elif unsupported is not None:
            unsupported.append({"claim": claim, "fact_ids": ids, "reason": result.reason})
    return points


def validate_points(raw: object, facts: list[Fact], unsupported: list[dict] | None = None) -> list[Point]:
    """Public entry point used by the debate and the benchmark: schema, citation and support checks."""
    return _validate(raw, {f.fact_id: f for f in facts}, unsupported)


def _offline_side(facts: list[Fact], sign: int) -> dict:
    """Up to three distinct passages; identical text from several documents becomes one cited point."""
    ranked = sorted([f for f in facts if f.stance == sign], key=lambda f: (f.source_type != "computed", f.date),
                    reverse=True)
    by_text: dict[str, list[str]] = {}
    for f in ranked:
        if f.passage in by_text or len(by_text) < 3:
            by_text.setdefault(f.passage, []).append(f.fact_id)
    return {"points": [{"claim": text, "fact_ids": ids} for text, ids in by_text.items()]}


def _offline_skeptic(facts: list[Fact], p: float, ignored: list[dict]) -> dict:
    """The skeptic's two jobs, each backed by the facts it cites:
    1. if the quant signals pull in opposite directions, name the strongest on each side;
    2. quote the strongest piece of evidence against the lean (what could make the call wrong)."""
    pts = []
    calc = [f for f in facts if f.source_type == "computed"]
    ups, downs = [f for f in calc if f.stance > 0], [f for f in calc if f.stance < 0]
    if ups and downs and abs(p - 0.5) < 0.04:
        up, down = ups[0], downs[0]
        pts.append({"claim": f"Mixed signals: {_signal_label(up)} is pushing the score up, but "
                             f"{_signal_label(down)} is pushing the score down.",
                    "fact_ids": [up.fact_id, down.fact_id]})
    against = -1 if p >= 0.5 else 1
    counter = [f for f in facts if f.stance == against and f.source_type != "computed"] or \
              [f for f in facts if f.stance == against]
    if counter:
        f = sorted(counter, key=lambda x: x.date)[-1]
        pts.append({"claim": f"Counter-point: {f.passage}", "fact_ids": [f.fact_id]})
    return {"points": pts}


def _signal_label(f: Fact) -> str:
    """'A01, price trend vs the market over 6 months: value ...' -> the signal's plain name."""
    head = f.passage.split(": value", 1)[0]
    return head.split(", ", 1)[1] if ", " in head else head


MEDIA_TYPES = ("wire", "rss", "social")


def event_adjustment(facts: list[Fact], as_of: pd.Timestamp) -> tuple[float, list[str]]:
    # Media items move a forecast only if the cited sentence names the company: a market wrap
    # ("Asian equities decline") tagged to a stock by the feed is not news about that stock.
    recent = [f for f in facts
              if (as_of - pd.Timestamp(f.date).normalize()).days <= EVENT_WINDOW_DAYS
              and f.stance != 0 and f.kind in EVENT_KINDS
              and (f.source_type not in MEDIA_TYPES or support.mentions_company(f.passage, f.company_id))]
    # One event is often reported twice (wire + exchange filing): count each day once.
    by_day: dict[str, int] = {}
    for f in recent:
        by_day[f.date[:10]] = by_day.get(f.date[:10], 0) + f.stance
    adj = sum(EVENT_STEP * (1 if v > 0 else -1) for v in by_day.values() if v)
    adj = max(-C.MAX_EVENT_ADJUSTMENT, min(C.MAX_EVENT_ADJUSTMENT, adj))
    return round(adj, 4), [f.fact_id for f in recent]


def run_debate(row: pd.Series, facts: list[Fact], screenings: list[Screening], store: EvidenceStore,
               llm: LLM, as_of: pd.Timestamp) -> Verdict:
    cid, p = row["company_id"], float(row["p_quant"])
    by_id = {f.fact_id: f for f in facts}
    unsupported: list[dict] = []
    sheet = _sheet(facts)
    ignored = [dict(doc_id=s.doc_id, verdict=s.verdict, reasons=s.reasons) for s in screenings if not s.usable]
    fmt = dict(cid=cid, sector=row["sector"], p=p, sheet=sheet)

    bull = _validate(llm.json(SYSTEM_RULES, ROLE_PROMPT.format(role="BULL (argue why it could beat the index)",
                                                                extra="", **fmt),
                              fallback=lambda: _offline_side(facts, +1)), by_id, unsupported)
    bear = _validate(llm.json(SYSTEM_RULES, ROLE_PROMPT.format(role="BEAR (argue why it could lag the index)",
                                                                extra="", **fmt),
                              fallback=lambda: _offline_side(facts, -1)), by_id, unsupported)
    extra = ("Items rejected by the manipulation firewall (do NOT use them as evidence):\n" +
             "\n".join(f"- {i['doc_id']}: {i['verdict']} ({'; '.join(i['reasons'][:1])})" for i in ignored)) \
        if ignored else ""
    skeptic = _validate(llm.json(SYSTEM_RULES, ROLE_PROMPT.format(
        role="SKEPTIC (point out weak evidence, uncertainty and what could make both sides wrong)",
        extra=extra, **fmt), fallback=lambda: _offline_skeptic(facts, p, ignored)), by_id, unsupported)

    adj, adj_ids = event_adjustment(facts, as_of)
    p_final = round(min(C.PROB_CEIL, max(C.PROB_FLOOR, p + adj)), 4)
    return Verdict(cid, p, p_final, adj, adj_ids, stance_for(p_final), bull, bear, skeptic, ignored, unsupported)


def stance_for(p_final: float) -> str:
    """A word for the lean, so meaning never depends on colour or a number alone."""
    return ("leans positive" if p_final >= 0.55 else "leans negative" if p_final <= 0.45
            else "slight positive lean" if p_final > 0.52 else "slight negative lean" if p_final < 0.48
            else "no clear edge")
