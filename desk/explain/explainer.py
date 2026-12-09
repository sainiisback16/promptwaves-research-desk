"""Explainer (requirement 07): turns the judge's structured verdict into plain language
for a first-time investor. Every claim keeps its [Fact ID]; sources are listed in full.

Accessibility: two reading levels ("simple": short, no jargon; "detailed": adds how the
number was built) and two languages (English, Hindi). Probabilities are always given as a
percentage, as "about N in 10", and as a word, never by colour alone.

Security: all text that came from documents or models is escaped (see safe_text), so a
poisoned feed item cannot inject HTML, scripts or links into the page.
"""
from __future__ import annotations

from desk.agents.debate import Point, Verdict
from desk.evidence.store import EvidenceStore
from desk.explain.guardrails import sanitize
from desk.explain.i18n import fmt_date, in_ten, pct, signal_name, stance_text, t
from desk.explain.safe_text import md_code, md_escape
from desk.validation import LANGS, LEVELS, validate_choice

SOURCES_MARKER = "<!-- sources -->"  # constant written by us; the app splits the card here
SIMPLE_MAX_POINTS = 2


def headline(v: Verdict, lang: str = "en") -> str:
    return t("headline", lang, pct=pct(v.p_final), in10=in_ten(v.p_final, lang), cid=md_escape(v.company_id),
             stance=stance_text(v.stance, lang))


def headline_hi(v: Verdict) -> str:
    return headline(v, "hi")


def plain_headline(v: Verdict, lang: str = "en") -> str:
    """Headline without Markdown, for screen readers and text-to-speech."""
    return headline(v, lang).replace("**", "").replace("\\", "")


def _bullets(points: list[Point], lang: str, limit: int | None) -> str:
    chosen = points[:limit] if limit else points
    if not chosen:
        return f"- {t('nothing', lang)}\n"
    return "".join(f"- {md_escape(sanitize(p.claim)[0])} {' '.join(f'[{i}]' for i in p.fact_ids)}\n"
                   for p in chosen)


def _drivers_table(drivers: dict[str, float], lang: str) -> list[str]:
    rows = sorted(drivers.items(), key=lambda kv: -abs(kv[1]))
    lines = [f"| {t('col_signal', lang)} | {t('col_effect', lang)} |", "|---|---|"]
    for name, value in rows:
        word = t("up", lang) if value > 0 else t("down", lang)
        lines.append(f"| {md_escape(signal_name(name, lang))} | {word} ({value:+.3f}) |")
    return lines


def _cited_ids(v: Verdict, limit: int | None = None) -> list[str]:
    """Fact IDs in the order they appear on the card (only the points actually shown)."""
    cited: list[str] = []
    for p in v.bull[:limit] + v.bear[:limit] + v.skeptic[:limit]:
        cited += [i for i in p.fact_ids if i not in cited]
    return cited + [i for i in v.adjustment_facts if i not in cited]


def source_line(store: EvidenceStore, fact_id: str) -> str:
    f = store.facts[fact_id]
    return (f'- [{f.fact_id}] "{md_escape(f.passage)}" ({md_escape(f.source)}, {md_code(f.doc_id)}, '
            f"{fmt_date(f.date[:10])})")


def company_card(v: Verdict, sector: str, store: EvidenceStore, lang: str = "en", level: str = "simple",
                 drivers: dict[str, float] | None = None) -> str:
    validate_choice(lang, tuple(LANGS), "Language")
    validate_choice(level, LEVELS, "Reading level")
    limit = SIMPLE_MAX_POINTS if level == "simple" else None
    lines = [f"### {md_escape(v.company_id)} ({md_escape(sector)}): {stance_text(v.stance, lang)}", "",
             headline(v, lang), ""]
    if lang == "en":
        lines += [f"> {headline_hi(v)}", ""]
    lines += [f"**{t('why_up', lang)}**", _bullets(v.bull, lang, limit),
              f"**{t('why_down', lang)}**", _bullets(v.bear, lang, limit),
              f"**{t('careful', lang)}**", _bullets(v.skeptic, lang, limit)]
    if level == "detailed" and drivers:
        lines += [f"**{t('how_built', lang)}**", "", t("how_built_note", lang, pq=pct(v.p_quant)), "",
                  *_drivers_table(drivers, lang), ""]
    if v.adjustment:
        lines += [t("news_moved", lang, adj=f"{v.adjustment * 100:+.0f}", pq=pct(v.p_quant)) + " "
                  + " ".join(f"[{i}]" for i in v.adjustment_facts), ""]
    if v.ignored:
        lines.append(f"**{t('ignored', lang)}**")
        for item in v.ignored:
            verdict = t(item["verdict"], lang) if item["verdict"] in ("rejected", "quarantined", "unverified") \
                else md_escape(item["verdict"])
            reason = md_escape(item["reasons"][0]) if item["reasons"] else ""
            lines.append(f"- {md_code(item['doc_id'])}: {verdict}: {reason}")
        lines.append("")
    cited = _cited_ids(v, limit)
    if cited:
        lines += [SOURCES_MARKER, f"**{t('sources', lang)}**", ""]
        if t("quote_note", lang):
            lines += [t("quote_note", lang), ""]
        lines += [source_line(store, fid) for fid in cited] + [""]
    return "\n".join(lines)


def split_sources(card: str) -> tuple[str, str]:
    """(body, sources) so the app can put the source list in a collapsible section."""
    body, _, sources = card.partition(SOURCES_MARKER)
    return body, sources
