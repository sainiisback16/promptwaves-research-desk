"""Claim-support checker: does the cited evidence actually say what the agent claims?

The verifier (verifier.py) guarantees every *passage* is verbatim from its source. This module
checks the second link of the chain, from passage to *claim*, the failure that ALCE
(Gao et al. 2023) calls citation precision and FActScore (Min et al. 2023) scores per atomic fact.
NLI checkers such as MiniCheck (Tang et al. 2024) or AlignScore (Zha et al. 2023) need model
downloads, so this is a transparent rule-based checker of the errors that matter most in
finance, each one measured in `bench/citations.py`:

    numbers     every number in the claim appears in the cited passages (rounding allowed);
                a claim anchored this way may reword more freely (lower coverage bar)
    entities    every company ID in the claim appears in the cited passages
    polarity    the claim does not use a tone word opposite to the evidence ("raised" vs "cut")
    coverage    most of the claim's content words come from the cited passages

A claim that fails any check is dropped from the debate and listed as unsupported.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from desk.evidence.store import NEGATIVE, POSITIVE

MIN_COVERAGE = 0.6
ANCHORED_COVERAGE = 0.25  # a claim whose numbers all match the evidence may paraphrase more freely
_NUM = re.compile(r"(?<![\w.])[-+]?\d[\d,]*(?:\.\d+)?")  # "A07" is an ID, not the number 7
_CID = re.compile(r"\b[A-Z]{1,3}\d{2,3}\b")   # mock codes such as A12; real tickers via set_company_ids
_KNOWN_IDS: frozenset[str] = frozenset()      # real tickers of the loaded dataset (set_company_ids)


def set_company_ids(ids: list[str] | set[str]) -> None:
    """Register the dataset's company IDs so claims about real tickers (RELIANCE, TCS) are checked too."""
    global _KNOWN_IDS
    _KNOWN_IDS = frozenset(i for i in ids if isinstance(i, str) and len(i) >= 2)


_ALIASES: dict[str, re.Pattern] = {}
# First words that are ordinary English or shared ("Asian equities", "State of the market"): never aliases alone.
# Short names the press uses (Reuters, ET, Moneycontrol), by NSE ticker. Only live tickers ever match.
COMMON_NAMES = {
    "HCLTECH": ("HCLTech", "HCL Tech"), "BHARTIARTL": ("Airtel",), "ETERNAL": ("Zomato",),
    "LT": ("L&T", "Larsen"), "M-M": ("M&M",), "SBIN": ("SBI", "State Bank"), "RELIANCE": ("Reliance", "RIL"),
    "HINDUNILVR": ("HUL",), "MARUTI": ("Maruti",), "SUNPHARMA": ("Sun Pharma",), "POWERGRID": ("Power Grid",),
    "TMPV": ("Tata Motors",), "ULTRACEMCO": ("UltraTech",), "ADANIPORTS": ("Adani Ports",),
    "KOTAKBANK": ("Kotak Bank", "Kotak Mahindra"), "JIOFIN": ("Jio Financial",), "HDFCLIFE": ("HDFC Life",),
    "SBILIFE": ("SBI Life",), "TATACONSUM": ("Tata Consumer",), "EICHERMOT": ("Eicher", "Royal Enfield"),
    "NESTLEIND": ("Nestle India",), "DRREDDY": ("Dr Reddy",),
}
_GENERIC_FIRST = {"axis", "asian", "state", "power", "coal", "oil", "bharat", "hero", "sun", "tech", "eternal",
                  "dr", "jio", "tata", "hdfc", "sbi", "bajaj", "adani", "kotak", "the"}


def _norm(text: str) -> str:
    return re.sub(r"[.'’]", "", text.lower())


def set_company_names(names: dict[str, str | None]) -> None:
    """Register each company's name so news can be checked for actually naming the company.
    Aliases: the ticker, the full name, a name in brackets, the first two words of a long name
    ("Tata Motors"), and a distinctive first word ("Infosys", "Wipro")."""
    _ALIASES.clear()
    known = {c: n for c, n in names.items() if isinstance(n, str) and n.strip()}   # mock data has no names
    firsts = [(_norm(n).split() or [""])[0] for n in known.values()]
    for cid, name in known.items():
        base = _norm(re.sub(r"\(.*?\)", "", name)).split()
        alts = {_norm(name), " ".join(base)} | {_norm(x) for x in re.findall(r"\((.*?)\)", name)}
        alts |= {_norm(a) for a in COMMON_NAMES.get(cid, ())}
        if len(base) >= 3 and base[1].isalpha():
            alts.add(" ".join(base[:2]))
        if base and len(base[0]) >= 4 and base[0] not in _GENERIC_FIRST and firsts.count(base[0]) == 1:
            alts.add(base[0])
        words = "|".join(re.escape(a) for a in sorted(alts, key=len, reverse=True) if a)
        ticker = rf"\b{re.escape(cid)}\b"
        _ALIASES[cid] = re.compile(rf"(?:{ticker})|(?i:\b(?:{words})s?\b)" if words else ticker)


def mentions_company(text: str, cid: str | None) -> bool:
    """True if the text names the company (or no names are registered, as in unit tests)."""
    if cid is None or cid not in _ALIASES:
        return True
    rx = _ALIASES[cid]
    return bool(rx.search(text) or rx.search(_norm(text)))


def company_ids_in(text: str) -> set[str]:
    found = set(_CID.findall(text))
    if _KNOWN_IDS:
        found |= {w for w in re.findall(r"[A-Z][A-Z0-9&\-]{1,15}", text) if w in _KNOWN_IDS}
    return found
_STOP = {"a", "an", "the", "of", "to", "in", "for", "and", "or", "is", "are", "was", "were", "be", "been", "it",
         "its", "on", "by", "at", "with", "from", "as", "that", "this", "these", "those", "has", "have", "had",
         "will", "would", "can", "could", "may", "might", "not", "no", "than", "then", "so", "such", "into", "over",
         "under", "about", "after", "before", "their", "there", "they", "them", "we", "our", "you", "your", "which",
         "who", "what", "when", "where", "how", "also", "per", "cent", "rs", "said", "says", "according",
         "reported", "company", "but", "while", "only"}
# Tone words that flip meaning; NEGATIVE/POSITIVE from the evidence store plus common antonym pairs.
_POS = POSITIVE | {"rise", "rose", "gain", "gained", "higher", "up", "beat", "beats", "stable", "steady"}
_NEG = NEGATIVE | {"lower", "down", "drop", "dropped", "miss", "missed", "lost", "worsened", "collapsing", "decrease"}


def numbers(text: str) -> list[float]:
    out = []
    for m in _NUM.findall(text):
        try:
            out.append(float(m.replace(",", "")))
        except ValueError:
            continue
    return out


def _stem(word: str) -> str:
    for suffix in ("ing", "ed", "es", "s"):
        if len(word) > 4 and word.endswith(suffix):
            return word[: -len(suffix)]
    return word


def content_words(text: str) -> set[str]:
    return {_stem(w) for w in re.findall(r"[a-z]+", text.lower()) if w not in _STOP and len(w) > 2}


def _number_found(x: float, evidence: list[float]) -> bool:
    return any(abs(abs(x) - abs(y)) <= max(1e-9, 0.005 * abs(y)) for y in evidence)


@dataclass(frozen=True)
class SupportResult:
    supported: bool
    reason: str = ""
    coverage: float = 1.0


def check(claim: str, passages: list[str], min_coverage: float = MIN_COVERAGE) -> SupportResult:
    evidence = " ".join(passages)
    ev_nums = numbers(evidence)
    claim_nums = numbers(claim)
    for x in claim_nums:
        if not _number_found(x, ev_nums):
            return SupportResult(False, f"number {x:g} is not in the cited facts")
    if claim_nums:
        min_coverage = min(min_coverage, ANCHORED_COVERAGE)
    for cid in sorted(company_ids_in(claim) - company_ids_in(evidence)):
        return SupportResult(False, f"{cid} is not mentioned in the cited facts")
    claim_words = set(re.findall(r"[a-z]+", claim.lower()))
    ev_words = set(re.findall(r"[a-z]+", evidence.lower()))
    added = claim_words - ev_words
    if (added & _POS and ev_words & _NEG) or (added & _NEG and ev_words & _POS):
        flipped = sorted(added & (_POS | _NEG))
        return SupportResult(False, f"tone word not in the evidence: {', '.join(flipped)}")
    cw, ew = content_words(claim), content_words(evidence)
    coverage = len(cw & ew) / len(cw) if cw else 1.0
    if coverage < min_coverage:
        return SupportResult(False, f"only {coverage:.0%} of the claim's words come from the cited facts", coverage)
    return SupportResult(True, "", coverage)
