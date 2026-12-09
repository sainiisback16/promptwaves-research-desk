"""Criterion: explainability / UX (15%) and engineering / cost (10%).

    flesch_reading_ease   Flesch (1948); 60-70 = plain English, higher is easier
    words_per_sentence    shorter sentences are easier on phones and for second-language readers
    counterfactual_share  cards that say what would change the call (Wachter et al. 2017)
    frequency_share       cards that state the chance as a natural frequency ("6 in 10";
                          Gigerenzer & Hoffrage 1995)
    runtime_seconds, llm_calls
"""
from __future__ import annotations

import re
import time

from bench import data
from desk.agents.llm import LLM
from desk.explain.explainer import split_sources
from desk.pipeline import Desk, card_for

_MD = re.compile(r"[*_`#>|\\\[\]]|<!--.*?-->")


def _syllables(word: str) -> int:
    groups = re.findall(r"[aeiouy]+", word.lower())
    n = len(groups) - (1 if word.lower().endswith("e") and len(groups) > 1 else 0)
    return max(1, n)


def flesch(text: str) -> tuple[float, float]:
    sentences = [s for s in re.split(r"[.!?\n]+", text) if re.search(r"[A-Za-z]", s)]
    words = re.findall(r"[A-Za-z][A-Za-z'-]*", text)
    if not sentences or not words:
        return 0.0, 0.0
    wps = len(words) / len(sentences)
    spw = sum(_syllables(w) for w in words) / len(words)
    return 206.835 - 1.015 * wps - 84.6 * spw, wps


def evaluate() -> dict:
    ds = data.visible(7)
    llm = LLM(None, use_cache=False)
    t0 = time.perf_counter()
    res = Desk(ds, llm).run()
    runtime = time.perf_counter() - t0
    scores, wps, cf, freq = [], [], 0, 0
    for cid in res.verdicts:
        card, _ = split_sources(card_for(res, ds, cid, lang="en", level="simple"))
        plain = _MD.sub(" ", card)
        s, w = flesch(plain)
        scores.append(s)
        wps.append(w)
        cf += bool(re.search(r"would (flip|change)|what would change", plain, re.I))
        freq += bool(re.search(r"\b\d+ (in|out of) (10|100)\b", plain))
    n = len(res.verdicts)
    return {"cards": n, "flesch_reading_ease": sum(scores) / n, "words_per_sentence": sum(wps) / n,
            "counterfactual_share": cf / n, "frequency_share": freq / n,
            "runtime_seconds": round(runtime, 2), "llm_calls": llm.calls}
