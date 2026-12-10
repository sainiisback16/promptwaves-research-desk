"""Guardrails (requirement 08): education, not advice. Enforced in code on every output."""
from __future__ import annotations

import re

DISCLAIMER = (
    "Educational research only, not investment advice. Probabilities are estimates and can be wrong; "
    "past patterns do not guarantee future returns. All trades shown are paper trades (no real money) "
    "on market data from public sources, which can be delayed or wrong. Do your own research and "
    "consider speaking to a SEBI-registered adviser "
    "before investing real money."
)
DISCLAIMER_HI = (
    "यह केवल शैक्षिक शोध है, निवेश सलाह नहीं। संभावनाएँ अनुमान हैं और गलत हो सकती हैं। "
    "सभी ट्रेड काल्पनिक (पेपर) ट्रेड हैं।"
)

# phrase -> safer wording
BANNED = {
    r"(?<!not )(?<!no )(?<!n't )\bguaranteed\b": "possible (not guaranteed)",
    r"(?<!not )(?<!no )(?<!n't )\bguarantees?\b": "cannot promise",
    r"\bsure[- ]shot\b": "possible",
    r"\brisk[- ]free\b": "lower-risk",
    r"\bwill definitely\b": "may",
    r"\bcan(no|')t lose\b": "carries risk",
    r"\bstrong buy\b": "positive lean",
    r"\bstrong sell\b": "negative lean",
    r"\bbuy now\b": "consider researching",
    r"\bsell now\b": "consider reviewing",
    r"\bmultibagger\b": "high-risk stock",
}
_COMPILED = [(re.compile(p, re.IGNORECASE), r) for p, r in BANNED.items()]


def sanitize(text: str) -> tuple[str, list[str]]:
    """Rewrite advice-like or return-promising language. Returns (clean_text, changes)."""
    changes = []
    for rx, repl in _COMPILED:
        if rx.search(text):
            changes.append(rx.pattern)
            text = rx.sub(repl, text)
    return text, changes


def with_disclaimer(text: str, hindi: bool = False) -> str:
    text, _ = sanitize(text)
    footer = DISCLAIMER + ("\n\n" + DISCLAIMER_HI if hindi else "")
    return f"{text.rstrip()}\n\n---\n*{footer}*\n"
