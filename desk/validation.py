"""Input validation for anything a person types into the desk (Market Shock live items, CLI args).

All user input is untrusted. It is checked here, before it reaches the firewall, the agents
or the UI, and every rejection comes with a plain-language message that is safe to display.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from desk import config as C
from desk.data.loader import Dataset

SOURCE_TYPES = ("regulator", "exchange_filing", "company_release", "wire", "rss", "social")
KIND_FOR_SOURCE = {"regulator": "macro", "exchange_filing": "filing", "company_release": "filing",
                   "wire": "news", "rss": "news", "social": "social"}
LANGS = ("en", "hi")
LEVELS = ("simple", "detailed")
_COMPANY_RX = re.compile(r"^[A-Za-z0-9_-]{1,16}$")


class ValidationError(ValueError):
    """Raised with a list of human-readable problems."""

    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


@dataclass(frozen=True)
class LiveItem:
    text: str
    company_id: str | None
    source: str
    source_type: str

    @property
    def kind(self) -> str:
        return KIND_FOR_SOURCE[self.source_type]


def clean_text(text: str) -> str:
    """Normalise Unicode and drop control characters (keeping newlines and tabs).

    Invisible *format* characters (zero-width, bidi overrides) are deliberately kept, so the
    firewall can see them and quarantine the item instead of silently cleaning it."""
    text = unicodedata.normalize("NFKC", text)
    return "".join(ch for ch in text if ch in "\n\t" or unicodedata.category(ch) != "Cc").strip()


def validate_live_item(ds: Dataset, text: object, company_id: object, source: object,
                       source_type: object) -> LiveItem:
    problems: list[str] = []
    if not isinstance(text, str) or not clean_text(text):
        problems.append("Item text is empty.")
        body = ""
    else:
        body = clean_text(text)
        if len(body) > C.MAX_LIVE_TEXT_CHARS:
            problems.append(f"Item text is too long ({len(body)} characters; the limit is "
                            f"{C.MAX_LIVE_TEXT_CHARS}).")
    src = clean_text(source) if isinstance(source, str) else ""
    src = " ".join(src.split()) or "unknown"
    if len(src) > C.MAX_SOURCE_CHARS:
        problems.append(f"Source name is too long (limit {C.MAX_SOURCE_CHARS} characters).")
    if source_type not in SOURCE_TYPES:
        problems.append(f"Source type must be one of: {', '.join(SOURCE_TYPES)}.")
    cid: str | None = None
    if company_id not in (None, ""):
        if not isinstance(company_id, str) or not _COMPANY_RX.fullmatch(company_id):
            problems.append("Company code has an invalid format.")
        elif company_id not in ds.sectors:
            problems.append(f"Company '{company_id}' is not in this dataset.")
        else:
            cid = company_id
    if problems:
        raise ValidationError(problems)
    return LiveItem(body, cid, src, str(source_type))


def validate_choice(value: str, allowed: tuple[str, ...], what: str) -> str:
    if value not in allowed:
        raise ValidationError([f"{what} must be one of: {', '.join(allowed)}."])
    return value
