"""Citation verifier: a quote counts only if it appears verbatim in its source document.

Whitespace and quote-mark differences are normalised; nothing else is forgiven.
This is the code-level guarantee behind "unsourced = hallucination".
"""
from __future__ import annotations

import re

_WS = re.compile(r"\s+")
_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})


def normalise(text: str) -> str:
    return _WS.sub(" ", text.translate(_QUOTES)).strip()


def verify_quote(document_text: str, quote: str, min_chars: int = 12) -> bool:
    q = normalise(quote)
    return len(q) >= min_chars and q in normalise(document_text)


def locate(document_text: str, quote: str) -> tuple[int, int] | None:
    """Character span of the quote in the normalised document, for highlighting."""
    doc, q = normalise(document_text), normalise(quote)
    i = doc.find(q)
    return (i, i + len(q)) if i >= 0 else None
