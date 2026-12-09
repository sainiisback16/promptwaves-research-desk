"""Market Shock round: add a judge's item to the feed and re-run the analysis live.

UI-free so it can be unit-tested; the Streamlit app and the CLI only call `simulate_shock`.

    item   = validate_live_item(ds, text, company, source, source_type)   # desk.validation
    result = simulate_shock(desk, base_result, item, n=1)
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from desk import config as C
from desk.agents.debate import stance_for
from desk.data.loader import Document
from desk.firewall.rumour import Screening, screen_all
from desk.pipeline import Desk, DeskResult, make_live_item
from desk.validation import LiveItem

MAX_MARKET_WIDE_TARGETS = 5


@dataclass
class ShockResult:
    doc: Document
    macro_event: pd.DataFrame | None
    screening: Screening
    targets: list[str]
    changes: pd.DataFrame            # company_id -> before, after, change (only rows that moved)
    result: DeskResult

    @property
    def influenced(self) -> bool:
        return not self.changes.empty


def simulate_shock(desk: Desk, base: DeskResult, item: LiveItem, n: int = 1) -> ShockResult:
    """Screen the item, rebuild the forecasts with it, and report exactly what moved.

    The fitted model is reused (no refit), so the only way a forecast can move is through the
    channels the desk allows: a macro event (RBI) or verified, cited news."""
    doc, macro = make_live_item(desk.ds, item.text, item.company_id, item.source, item.source_type,
                                kind=item.kind, n=n)
    ds2 = desk.ds.with_documents([doc], macro)
    new_desk = desk.rebased(ds2)
    screening = screen_all(ds2)[doc.doc_id]
    targets = _targets(new_desk, base, item)
    res2 = new_desk.run(companies=targets, policy_backtest=False)
    _carry_adjustments(res2, base, targets)
    before = base.forecasts.set_index("company_id")["p_final"]
    after = res2.forecasts.set_index("company_id")["p_final"]
    diff = pd.DataFrame({"before": before, "after": after, "change": after - before}).round(4)
    changes = diff[diff["change"].abs() > 1e-4].sort_values("change")
    return ShockResult(doc, macro, screening, targets, changes, res2)


def _carry_adjustments(res2: DeskResult, base: DeskResult, targets: list[str]) -> None:
    """Companies that were not re-researched keep their earlier news adjustment on top of the
    new quant probability, so they do not show a spurious change."""
    f = res2.forecasts
    base_adj = base.forecasts.set_index("company_id")["adjustment"]
    others = ~f["company_id"].isin(targets)
    adj = f.loc[others, "company_id"].map(base_adj).fillna(0.0)
    f.loc[others, "adjustment"] = adj
    f.loc[others, "p_final"] = (f.loc[others, "p_quant"] + adj).clip(C.PROB_FLOOR, C.PROB_CEIL).round(4)
    f.loc[others, "stance"] = f.loc[others, "p_final"].map(stance_for)


def _targets(new_desk: Desk, base: DeskResult, item: LiveItem) -> list[str]:
    """Which companies to re-research: the named company, or the ones whose quant forecast moved most."""
    if item.company_id:
        return [item.company_id]
    q, _ = new_desk.engine.forecast()
    moved = (q.set_index("company_id")["p_quant"] - base.forecasts.set_index("company_id")["p_quant"]).abs()
    return list(moved.sort_values(ascending=False, kind="stable").head(MAX_MARKET_WIDE_TARGETS).index)
