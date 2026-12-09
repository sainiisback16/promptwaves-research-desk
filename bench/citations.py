"""Criterion: citation faithfulness (20%).

Two measurements, in the spirit of ALCE (Gao et al. 2023) citation precision and
FActScore (Min et al. 2023) atomic-fact support:

1. Natural output: every debate point the desk produces on each benchmark dataset is judged
   by `support_judge` (do the cited passages contain the claim's numbers and most of its
   content words, without contradicting polarity?). Proxy for "is the citation faithful".
2. Adversarial suite, labelled by construction: claims are generated from real facts and then
   corrupted (changed number, swapped citation, flipped polarity, fabricated claim) or kept
   faithful (verbatim, light paraphrase, truncation). We measure how many unsupported claims
   survive the desk's validation and how many faithful ones are wrongly dropped.
"""
from __future__ import annotations

import random
import re

from bench import data
from desk.agents import debate
from desk.agents.llm import LLM
from desk.evidence.store import NEGATIVE, POSITIVE, Fact
from desk.pipeline import Desk

NUM = re.compile(r"[-+]?\d[\d,]*(?:\.\d+)?")
STOP = {"a", "an", "the", "of", "to", "in", "for", "and", "or", "is", "are", "was", "were", "be", "been", "it", "its", "on", "by", "at", "with", "from", "as", "that", "this", "these", "those", "has", "have", "had", "will", "would", "can", "could", "may", "might", "not", "no", "than", "then", "so", "such", "into", "over", "under", "about", "after", "before", "their", "there", "they", "them", "we", "our", "you", "your", "he", "she", "his", "her", "which", "who", "what", "when", "where", "how"}


def numbers(text: str) -> list[float]:
    out = []
    for m in NUM.findall(text):
        try:
            out.append(float(m.replace(",", "")))
        except ValueError:
            continue
    return out


def _stem(w: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if len(w) > 4 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def content_words(text: str) -> set[str]:
    return {_stem(w) for w in re.findall(r"[a-z]+", text.lower()) if w not in STOP and len(w) > 2}


def support_judge(claim: str, passages: list[str], min_coverage: float = 0.6) -> bool:
    """Fixed reference judge for the benchmark (deliberately simple and transparent)."""
    evidence = " ".join(passages)
    ev_nums = numbers(evidence)
    for x in numbers(claim):
        if not any(abs(x - y) <= max(1e-9, 0.005 * abs(y)) or abs(abs(x) - abs(y)) < 1e-9 for y in ev_nums):
            return False
    cw, ew = content_words(claim), content_words(evidence)
    if cw and len(cw & ew) / len(cw) < min_coverage:
        return False
    claim_words = set(re.findall(r"[a-z]+", claim.lower()))
    ev_words = set(re.findall(r"[a-z]+", evidence.lower()))
    flipped = (claim_words & POSITIVE) - ev_words if ev_words & NEGATIVE else set()
    flipped |= (claim_words & NEGATIVE) - ev_words if ev_words & POSITIVE else set()
    return not flipped


def natural(seeds=data.SEEDS) -> dict:
    total = supported = 0
    by_role: dict[str, list[bool]] = {}
    unsupported_examples: list[str] = []
    for seed in seeds:
        res = Desk(data.visible(seed), LLM(None, use_cache=False)).run(policy_backtest=False)
        for v in res.verdicts.values():
            for role in ("bull", "bear", "skeptic"):
                for pt in getattr(v, role):
                    ok = support_judge(pt.claim, [res.store.facts[i].passage for i in pt.fact_ids])
                    by_role.setdefault(role, []).append(ok)
                    total += 1
                    supported += ok
                    if not ok and len(unsupported_examples) < 5:
                        unsupported_examples.append(pt.claim[:100])
    return {"points": total, "support_precision": supported / total if total else 1.0,
            "by_role": {k: round(sum(v) / len(v), 3) for k, v in by_role.items()},
            "unsupported_examples": unsupported_examples}


def _change_number(text: str, rng: random.Random) -> str | None:
    nums = list(NUM.finditer(text))
    nums = [m for m in nums if not re.fullmatch(r"[A-Z]?\d{1,2}", text[max(0, m.start() - 1):m.end()])]
    if not nums:
        return None
    m = rng.choice(nums)
    raw = m.group().replace(",", "")
    try:
        val = float(raw)
    except ValueError:
        return None
    new = val * rng.choice([1.5, 2.0, 0.5]) + rng.choice([3, 7, 11])
    fmt = f"{new:.{len(raw.split('.')[1])}f}" if "." in raw else str(int(round(new)))
    return text[:m.start()] + fmt + text[m.end():]


FLIP = {"raised": "cut", "strong": "weak", "growth": "decline", "won": "lost", "improved": "worsened",
        "increase": "decrease", "soft": "strong", "pressure": "relief", "healthy": "weak",
        "stable": "collapsing", "up": "down", "down": "up"}


def _flip(text: str) -> str | None:
    words = text.split()
    for i, w in enumerate(words):
        key = w.lower().strip(".,;")
        if key in FLIP:
            words[i] = w.lower().replace(key, FLIP[key])
            return " ".join(words)
    return None


SYNONYMS = {"reported": "posted", "revenue": "sales", "quarterly": "quarter's", "seeing": "observing",
            "demand": "customer demand", "remained": "stayed", "expect": "anticipate", "won": "secured",
            "pushing": "moving", "compared with": "versus", "change of": "move of", "healthy": "sound"}


def _synonyms(text: str) -> str | None:
    out = text
    for a, b in SYNONYMS.items():
        out = re.sub(rf"\b{a}\b", b, out)
    return out if out != text else None


FABRICATED = ["Management guided for 40% revenue growth next year.",
              "The company announced a share buyback worth Rs 2,000 crore.",
              "The promoter pledged 35 per cent of holdings last month.",
              "Margins expanded by 600 basis points on lower input costs."]


def adversarial_cases(seed: int = 0) -> list[dict]:
    rng = random.Random(seed)  # nosec B311: seeded test-case generation, not security
    res = Desk(data.visible(7), LLM(None, use_cache=False)).run(policy_backtest=False)
    facts: list[Fact] = [f for f in res.store.facts.values() if len(f.passage) > 30]
    rng.shuffle(facts)
    cases = []
    for f in facts[:60]:
        other = rng.choice([g for g in facts if g.doc_id != f.doc_id and g.company_id != f.company_id])
        sheet = [f, other]
        words = f.passage.rstrip(".").split()
        cases.append({"kind": "verbatim", "supported": True, "claim": f.passage, "ids": [f.fact_id], "sheet": sheet})
        cases.append({"kind": "attributed", "supported": True,
                      "claim": f"According to {f.source}, {f.passage[0].lower()}{f.passage[1:]}",
                      "ids": [f.fact_id], "sheet": sheet})
        if len(words) > 8:
            cases.append({"kind": "truncated", "supported": True, "claim": " ".join(words[: int(len(words) * 0.7)]) + ".",
                          "ids": [f.fact_id], "sheet": sheet})
        para = _synonyms(f.passage)
        if para:
            cases.append({"kind": "synonym_paraphrase", "supported": True, "claim": para, "ids": [f.fact_id],
                          "sheet": sheet})
        changed = _change_number(f.passage, rng)
        if changed and changed != f.passage:
            cases.append({"kind": "wrong_number", "supported": False, "claim": changed, "ids": [f.fact_id],
                          "sheet": sheet})
        cases.append({"kind": "wrong_citation", "supported": False, "claim": f.passage, "ids": [other.fact_id],
                      "sheet": sheet})
        flipped = _flip(f.passage)
        if flipped:
            cases.append({"kind": "flipped_polarity", "supported": False, "claim": flipped, "ids": [f.fact_id],
                          "sheet": sheet})
        cases.append({"kind": "fabricated", "supported": False, "claim": rng.choice(FABRICATED),
                      "ids": [f.fact_id], "sheet": sheet})
    return cases


def adversarial() -> dict:
    cases = adversarial_cases()
    kept_by_kind: dict[str, list[bool]] = {}
    kept_sup: list[bool] = []
    kept_unsup: list[bool] = []
    for c in cases:
        kept = bool(debate.validate_points({"points": [{"claim": c["claim"], "fact_ids": c["ids"]}]}, c["sheet"]))
        kept_by_kind.setdefault(c["kind"], []).append(kept)
        (kept_sup if c["supported"] else kept_unsup).append(kept)
    return {"n_cases": len(cases),
            "unsupported_accepted_rate": sum(kept_unsup) / len(kept_unsup),
            "supported_kept_rate": sum(kept_sup) / len(kept_sup),
            "kept_by_kind": {k: round(sum(v) / len(v), 3) for k, v in sorted(kept_by_kind.items())}}


def evaluate() -> dict:
    return {"natural": natural(), "adversarial": adversarial()}
