"""Explainer + guardrails: no advice language, disclaimer always, every citation real, XSS escaped."""
import re

import pytest

from desk.agents.debate import Point, Verdict
from desk.data.loader import Document
from desk.evidence.store import EvidenceStore
from desk.explain.explainer import SOURCES_MARKER, company_card, plain_headline, split_sources
from desk.explain.guardrails import BANNED, DISCLAIMER, DISCLAIMER_HI, sanitize, with_disclaimer
from desk.explain.safe_text import md_code, md_escape
from desk.validation import ValidationError

XSS = ["<script>alert(1)</script>", "<img src=x onerror=alert(1)>", "[click me](javascript:alert(1))",
       "![x](https://evil.example/x.png)", "$\\href{javascript:alert(1)}{x}$", "<iframe src=//evil>"]


@pytest.mark.parametrize("phrase", ["guaranteed returns", "a sure shot winner", "risk-free", "will definitely rise",
                                    "can't lose", "strong buy", "strong sell", "buy now", "sell now", "multibagger"])
def test_every_banned_phrase_is_rewritten(phrase):
    text, changes = sanitize(f"This is {phrase}.")
    assert changes
    assert not any(re.search(p, text, re.I) for p in BANNED if "guarantee" not in p)


def test_negations_are_kept():
    text, _ = sanitize("Past patterns do not guarantee future returns. Returns are not guaranteed.")
    assert "do not guarantee" in text and "not guaranteed" in text


def test_disclaimer_always_added():
    assert DISCLAIMER in with_disclaimer("hello")
    assert DISCLAIMER_HI in with_disclaimer("hello", hindi=True)
    assert "strong buy" not in with_disclaimer("a strong buy").lower()


@pytest.mark.parametrize("payload", XSS)
def test_md_escape_neutralises_markup(payload):
    out = md_escape(payload)
    assert not re.search(r"(?<!\\)[<\[!$]", out)        # every opener is backslash-escaped
    assert "\n" not in md_escape("line1\n# heading")


def test_md_code_cannot_break_out():
    assert md_code("a`b<i>") == "`a_b_i_`"


def _poisoned_card(lang="en", level="simple"):
    doc = Document("EVIL-1", "2024-01-10", "news", "<b>evil.example</b>", "wire", "t",
                   "Profit grew <script>alert(1)</script> strongly in the quarter.", "B01")
    store = EvidenceStore(None)
    fact = store.add_passage(doc, "Profit grew <script>alert(1)</script> strongly in the quarter.", 1)
    v = Verdict("B01", 0.55, 0.56, 0.01, [fact.fact_id], "leans positive",
                bull=[Point("<img src=x onerror=alert(1)> strong buy now", [fact.fact_id])],
                ignored=[dict(doc_id="X`<script>", verdict="rejected", reasons=["<script>bad</script>"])])
    return company_card(v, "Banking<script>", store, lang=lang, level=level)


@pytest.mark.parametrize("lang", ["en", "hi"])
def test_cards_escape_untrusted_text(lang):
    card = _poisoned_card(lang).replace(SOURCES_MARKER, "")
    assert not re.search(r"(?<!\\)<", card)                    # no unescaped tag opener anywhere
    assert "\\<script\\>" in card
    assert "strong buy" not in card.lower()                   # guardrail applied to agent text


def test_sources_split_marker_cannot_be_forged():
    body, sources = split_sources(_poisoned_card())
    assert "[F0001]" in sources and "Profit grew" in sources


def test_levels_and_languages_are_validated(result):
    v = next(iter(result.verdicts.values()))
    with pytest.raises(ValidationError):
        company_card(v, "x", result.store, lang="fr")
    with pytest.raises(ValidationError):
        company_card(v, "x", result.store, level="expert")


def test_every_cited_id_in_cards_exists(result):
    for card in result.cards.values():
        for fid in re.findall(r"\[(F\d{4})\]", card):
            assert fid in result.store.facts


def test_cards_carry_no_advice_language(result):
    for card in result.cards.values():
        assert not re.search(r"strong buy|guaranteed returns|sure[- ]shot", card, re.I)


def test_plain_headline_is_markup_free(result):
    v = next(iter(result.verdicts.values()))
    for lang in ("en", "hi"):
        h = plain_headline(v, lang)
        assert "**" not in h and "%" in h


def test_ignored_list_is_short_for_beginners_and_never_echoes_blocked_text():
    from desk.agents.debate import Verdict
    from desk.evidence.store import EvidenceStore
    from desk.explain.explainer import company_card
    ignored = [dict(doc_id=f"D{i}", verdict="unverified", reasons=["low-trust source"]) for i in range(8)]
    ignored.append(dict(doc_id="EVIL", verdict="quarantined", reasons=["hidden instructions"]))
    v = Verdict(company_id="A01", p_quant=0.5, p_final=0.5, adjustment=0.0, adjustment_facts=[],
                stance="neutral", ignored=ignored)
    simple = company_card(v, "IT", EvidenceStore(None), level="simple")
    assert simple.index("`EVIL`") < simple.index("`D0`")          # most serious first
    assert "`D2`" not in simple and "6 more" in simple
    assert "`D7`" in company_card(v, "IT", EvidenceStore(None), level="detailed")
