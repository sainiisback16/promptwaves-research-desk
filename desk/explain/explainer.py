"""Explainer (requirement 07): turns the judge's structured verdict into plain language
for a first-time investor. Every claim keeps its [Fact ID]; sources are listed in full.

Accessibility: two reading levels ("simple": short, no jargon; "detailed": adds how the
number was built) and two languages (English, Hindi). Probabilities are always given as a
percentage, as "about N in 10", and as a word, never by colour alone.

Security: all text that came from documents or models is escaped (see safe_text), so a
poisoned feed item cannot inject HTML, scripts or links into the page.
"""
from __future__ import annotations

import html

from desk.agents.debate import Point, Verdict
from desk.evidence.store import EvidenceStore
from desk.explain.counterfactual import Flip
from desk.explain.guardrails import sanitize
from desk.explain.i18n import fmt_date, in_ten, pct, points, signal_name, stance_text, t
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


def _size(change: float) -> str:
    return "size_small" if change < 0.75 else "size_moderate" if change < 1.75 else "size_large"


def counterfactual_lines(flip: Flip, lang: str = "en", level: str = "simple") -> list[str]:
    """Plain-language 'what would flip this' bullets (see desk.explain.counterfactual)."""
    if not flip.lean:
        return [f"- {t('cf_none', lang)}"]
    lines = []
    if not flip.quant_can_flip:
        lines.append(f"- {t('cf_locked', lang)}")
    elif flip.signal and flip.one_signal_enough:
        size = t(_size(abs(flip.z_needed - flip.z_now)), lang)
        name = md_escape(signal_name(flip.signal, lang))
        if level == "detailed":
            text = t("cf_signal_detailed", lang, signal=name, now=f"{flip.z_now:+.1f}",
                     needed=f"{flip.z_needed:+.1f}", size=size)
            lines.append(f"- {text}")
        else:
            direction = t("weaker" if flip.lean > 0 else "stronger", lang)
            lines.append(f"- {t('cf_signal_simple', lang, signal=name, direction=direction, size=size)}")
    else:
        lines.append(f"- {t('cf_many', lang)}")
    if flip.news_days_needed:
        key = "cf_news_one" if flip.news_days_needed == 1 else "cf_news"
        lines.append(f"- {t(key, lang, n=flip.news_days_needed, kind=t('bad' if flip.lean > 0 else 'good', lang))}")
    else:
        lines.append(f"- {t('cf_news_no', lang)}")
    return lines


def _cited_ids(v: Verdict, limit: int | None = None) -> list[str]:
    """Fact IDs in the order they appear on the card (only the points actually shown)."""
    cited: list[str] = []
    for p in v.bull[:limit] + v.bear[:limit] + v.skeptic[:limit]:
        cited += [i for i in p.fact_ids if i not in cited]
    cited += [i for i in v.adjustment_facts if i not in cited]
    return cited + [i for i in v.macro_facts if i not in cited]


def source_line(store: EvidenceStore, fact_id: str) -> str:
    f = store.facts[fact_id]
    doc = store.ds.doc(f.doc_id) if store.ds is not None else None
    link = f" [link]({doc.url})" if doc is not None and doc.url else ""  # url validated by the loader
    return (f'- [{f.fact_id}] "{md_escape(f.passage)}" ({md_escape(f.source)}, {md_code(f.doc_id)}, '
            f"{fmt_date(f.date[:10])}){link}")


IGNORED_SHOWN = {"simple": 3, "detailed": 10}


def _short(text: str, n: int = 70) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1].rsplit(" ", 1)[0] + "\u2026"


def company_card(v: Verdict, sector: str, store: EvidenceStore, lang: str = "en", level: str = "simple",
                 drivers: dict[str, float] | None = None, flip: Flip | None = None, name: str | None = None) -> str:
    validate_choice(lang, tuple(LANGS), "Language")
    validate_choice(level, LEVELS, "Reading level")
    limit = SIMPLE_MAX_POINTS if level == "simple" else None
    who = f"{md_escape(v.company_id)} · {md_escape(name)}" if name else md_escape(v.company_id)
    lines = [f"### {who} ({md_escape(sector)}): {stance_text(v.stance, lang)}", "",
             headline(v, lang), ""]
    if lang == "en":
        lines += [f"> {headline_hi(v)}", ""]
    lines += [f"**{t('why_up', lang)}**", _bullets(v.bull, lang, limit),
              f"**{t('why_down', lang)}**", _bullets(v.bear, lang, limit),
              f"**{t('careful', lang)}**", _bullets(v.skeptic, lang, limit)]
    if flip is not None:
        lines += [f"**{t('cf_title', lang)}**", *counterfactual_lines(flip, lang, level), ""]
    if level == "detailed" and drivers:
        lines += [f"**{t('how_built', lang)}**", "", t("how_built_note", lang, pq=pct(v.p_quant)), "",
                  *_drivers_table(drivers, lang), ""]
    if v.macro_facts:
        basis = (t("macro_basis_one", lang) if v.macro_basis == 1
                 else t("macro_basis_many", lang, n=v.macro_basis))
        lines += [t("macro_moved", lang, adj=points(v.macro_effect, lang), sector=md_escape(sector),
                    basis=basis) + " "
                  + " ".join(f"[{i}]" for i in v.macro_facts), ""]
    if v.adjustment:
        lines += [t("news_moved", lang, adj=points(v.adjustment, lang), pq=pct(v.p_quant)) + " "
                  + " ".join(f"[{i}]" for i in v.adjustment_facts), ""]
    if v.ignored:
        lines.append(f"**{t('ignored', lang)}**")
        # Most serious first (blocked, then rejected, then unconfirmed); a short list for beginners.
        order = {"quarantined": 0, "rejected": 1, "unverified": 2}
        items = sorted(v.ignored, key=lambda i: order.get(i["verdict"], 3))
        cap = IGNORED_SHOWN[level]
        for item in items[:cap]:
            verdict = t(item["verdict"], lang) if item["verdict"] in ("rejected", "quarantined", "unverified") \
                else md_escape(item["verdict"])
            reason = md_escape(item["reasons"][0]) if item["reasons"] else ""
            doc = store.ds.doc(item["doc_id"]) if store.ds is not None else None
            # Never echo a blocked document's words: they may carry the injected instructions.
            title = f" \u201c{md_escape(_short(doc.title))}\u201d" \
                if doc is not None and doc.title and item["verdict"] != "quarantined" else ""
            lines.append(f"- {md_code(item['doc_id'])}{title}: {verdict}: {reason}")
        if len(items) > cap:
            lines.append(t("ignored_more", lang, n=len(items) - cap))
        lines.append("")
    cited = _cited_ids(v, limit)
    if cited:
        lines += [SOURCES_MARKER, f"**{t('sources', lang)}**", ""]
        if t("quote_note", lang):
            lines += [t("quote_note", lang), ""]
        lines += [source_line(store, fid) for fid in cited] + [""]
    return "\n".join(lines)


def icon_array_html(p: float, lang: str = "en") -> str:
    """100-dot icon array (Galesic, Garcia-Retamero & Gigerenzer 2009): filled dot = beats the market.
    Filled vs hollow carries the meaning (not colour alone); the label is read by screen readers.
    Only numbers are interpolated, so this markup is safe to render as HTML."""
    n = max(0, min(100, int(round(float(p) * 100))))
    label = html.escape(t("icon_label", lang, n=n, m=100 - n), quote=True)
    dot = ("<span style='display:inline-block;width:10px;height:10px;margin:1px;border-radius:50%;"
           "border:1.5px solid #0B5394;background:{bg}'></span>")
    rows = []
    for r in range(10):
        cells = [dot.format(bg="#0B5394" if r * 10 + c < n else "transparent") for c in range(10)]
        rows.append("<div style='line-height:0'>" + "".join(cells) + "</div>")
    return (f"<figure role='img' aria-label='{label}' style='margin:4px 0'>{''.join(rows)}"
            f"<figcaption style='font-size:0.9rem' aria-hidden='true'>{label}</figcaption></figure>")


def split_sources(card: str) -> tuple[str, str]:
    """(body, sources) so the app can put the source list in a collapsible section."""
    body, _, sources = card.partition(SOURCES_MARKER)
    return body, sources
