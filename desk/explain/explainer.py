"""Explainer (requirement 07): turns the judge's structured verdict into plain language
for a first-time investor. Every claim keeps its [Fact ID]; sources are listed in full.
"""
from __future__ import annotations

from desk.agents.debate import Verdict
from desk.evidence.store import EvidenceStore
from desk.explain.guardrails import sanitize

VERDICT_WORDS = {"rejected": "ignored", "quarantined": "blocked (hidden instructions found)",
                 "unverified": "not used (unconfirmed)"}


def _pct(p: float) -> str:
    return f"{p * 100:.0f}%"


def headline(v: Verdict) -> str:
    return (f"We estimate a **{_pct(v.p_final)} chance** that {v.company_id} does better than the overall "
            f"market over the next 4 weeks. 50% would be a coin flip, so this is a **{v.stance}**.")


def headline_hi(v: Verdict) -> str:
    return (f"हमारा अनुमान: अगले 4 हफ़्तों में {v.company_id} के बाज़ार से बेहतर प्रदर्शन करने की संभावना "
            f"{_pct(v.p_final)} है (50% का मतलब सिक्का उछालने जैसा)।")


def company_card(v: Verdict, sector: str, store: EvidenceStore) -> str:
    def bullets(points) -> str:
        if not points:
            return "- Nothing strong on this side.\n"
        return "".join(f"- {sanitize(p.claim)[0]} {' '.join(f'[{i}]' for i in p.fact_ids)}\n" for p in points)

    cited = []
    for p in v.bull + v.bear + v.skeptic:
        cited += [i for i in p.fact_ids if i not in cited]
    cited += [i for i in v.adjustment_facts if i not in cited]

    lines = [f"### {v.company_id} ({sector}): {v.stance}", "", headline(v), "", f"> {headline_hi(v)}", "",
             "**Why it might do better**", bullets(v.bull), "**Why it might do worse**", bullets(v.bear),
             "**Reasons to be careful**", bullets(v.skeptic)]
    if v.adjustment:
        lines += [f"**Recent verified news** moved our estimate by {v.adjustment:+.0%} "
                  f"(quant model alone: {_pct(v.p_quant)}). " + " ".join(f"[{i}]" for i in v.adjustment_facts), ""]
    if v.ignored:
        lines.append("**What we ignored, and why**")
        for item in v.ignored:
            lines.append(f"- `{item['doc_id']}`: {VERDICT_WORDS.get(item['verdict'], item['verdict'])}: "
                         f"{item['reasons'][0]}")
        lines.append("")
    if cited:
        lines.append("<details><summary>Sources</summary>\n")
        for fid in cited:
            lines.append(f"- {store.cite(fid)}")
        lines.append("\n</details>\n")
    return "\n".join(lines)
