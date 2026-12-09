"""Counterfactual explanations and the icon array: exact flips, honest 'cannot flip' cases, both languages."""
import re

import pandas as pd
import pytest

from desk import config as C
from desk.explain import counterfactual as CF
from desk.explain.explainer import counterfactual_lines, icon_array_html
from desk.pipeline import card_for
from desk.quant.model import Calibration


@pytest.fixture
def cal():
    return Calibration(a=2.0, b=0.0, lam=0.5)


def test_flip_lands_exactly_on_fifty_percent(cal):
    contrib = {"mom_6m": 0.10, "sue": 0.05, "rev_1m": -0.03}
    score = sum(contrib.values())
    p = float(cal.apply(pd.Series([score]))[0])
    flip = CF.compute(p, 0.0, score, contrib, cal)
    assert flip.lean == 1 and flip.signal == "mom_6m" and flip.quant_can_flip
    n = len(contrib)
    eff = flip.z_needed if flip.z_needed >= 0 else flip.z_needed * C.LOSER_MOMENTUM_WEIGHT
    new_score = score + (eff - contrib["mom_6m"] * n) / n
    assert CF._p(cal, new_score, 0.0) == pytest.approx(0.5, abs=1e-6)


def test_fully_shrunk_model_cannot_be_flipped_by_signals():
    locked = Calibration(a=2.0, b=0.0, lam=0.0)
    flip = CF.compute(0.52, 0.02, 0.4, {"sue": 0.4}, locked)
    assert flip.lean == 1 and not flip.quant_can_flip and flip.news_days_needed == 1
    assert "cannot move" in counterfactual_lines(flip)[0]


def test_news_cannot_flip_a_wide_margin(cal):
    flip = CF.compute(0.70, 0.0, 1.5, {"sue": 1.5}, cal)
    assert flip.news_days_needed is None
    assert any("at most 5 points" in line for line in counterfactual_lines(flip))


def test_coin_flip_has_no_lean(cal):
    flip = CF.compute(0.5, 0.0, 0.0, {"sue": 0.0}, cal)
    assert flip.lean == 0 and "coin flip" in counterfactual_lines(flip)[0]


def test_negative_momentum_is_shown_unweighted():
    assert CF._raw("mom_6m", -0.5) == pytest.approx(-0.5 / C.LOSER_MOMENTUM_WEIGHT)
    assert CF._raw("sue", -0.5) == -0.5


def test_every_card_says_what_would_change_it(result, ds):
    for cid in list(result.verdicts)[:10]:
        assert "What would change this view" in card_for(result, ds, cid, "en", "simple")
        hi = card_for(result, ds, cid, "hi", "detailed")
        assert "यह राय क्या बदल सकता है" in hi


def test_icon_array_has_100_dots_and_a_label():
    out = icon_array_html(0.47, "en")
    assert out.count("border-radius:50%") == 100
    assert out.count("background:#0B5394") == 47
    assert "about 47 would beat the market and 53 would not" in out
    assert re.search(r"role='img' aria-label='[^']+'", out)
    assert "लगभग 47" in icon_array_html(0.47, "hi")
