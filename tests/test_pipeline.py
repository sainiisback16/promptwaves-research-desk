"""End-to-end run on the mock dataset: every output file is written and parses."""
import json

import pandas as pd
import pytest

from desk.explain.guardrails import DISCLAIMER
from desk.pipeline import card_for, render_report, write_outputs


@pytest.mark.integration
def test_outputs_are_complete_and_parse(result, ds, tmp_path):
    write_outputs(result, ds, tmp_path)
    expected = {"forecasts.csv", "portfolio.csv", "evidence.json", "firewall.json", "backtest.json",
                "companies.md", "companies_hi.md", "report.md"}
    assert expected <= {p.name for p in tmp_path.iterdir()}
    f = pd.read_csv(tmp_path / "forecasts.csv")
    assert len(f) == len(ds.company_ids) and f["p_final"].between(0.25, 0.75).all()
    assert (f["as_of"] == str(ds.as_of.date())).all() and (f["resolves_on"] > f["as_of"]).all()
    assert json.loads((tmp_path / "backtest.json").read_text())["forecast"]["n_forecasts"] > 0
    assert len(json.loads((tmp_path / "evidence.json").read_text())) == len(result.store.facts)
    assert DISCLAIMER in (tmp_path / "companies.md").read_text(encoding="utf-8")
    assert "संभावना" in (tmp_path / "companies_hi.md").read_text(encoding="utf-8")


def test_report_sections(result, ds):
    rep = render_report(result, ds)
    for heading in ("## 1. Forecast quality", "## 2. Forecasts at T", "## 3. Paper portfolio",
                    "## 4. Manipulation firewall"):
        assert heading in rep
    assert rep.rstrip().endswith(f"*{DISCLAIMER}*")


def test_card_for_every_language_and_level(result, ds):
    cid = sorted(result.verdicts)[0]
    cards = {(lang, lvl): card_for(result, ds, cid, lang, lvl) for lang in ("en", "hi") for lvl in ("simple", "detailed")}
    assert len(cards[("en", "detailed")]) > len(cards[("en", "simple")])
    assert "Why it might do better" in cards[("en", "simple")]
    assert "बेहतर करने के कारण" in cards[("hi", "simple")]


def test_tiny_end_to_end(tiny):
    from desk.pipeline import Desk
    res = Desk(tiny).run(policy_backtest=True)
    assert set(res.verdicts) == set(tiny.company_ids)
    assert res.policy["periods"] > 0 and res.limits["cash_ok"]
