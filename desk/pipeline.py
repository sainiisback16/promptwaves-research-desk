"""End-to-end desk: data -> quant -> firewall -> research -> debate -> portfolio -> explain.

    python -m desk run [--data mock] [--llm offline|gemini] [--light]
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

import pandas as pd

from desk import config as C
from desk.agents.debate import Verdict, run_debate
from desk.agents.llm import LLM
from desk.agents.research import computed_facts, macro_fact, research_company
from desk.data.loader import Dataset, Document
from desk.evidence import support
from desk.evidence.store import EvidenceStore
from desk.explain import counterfactual
from desk.explain.counterfactual import Flip
from desk.explain.explainer import company_card
from desk.explain.guardrails import DISCLAIMER, with_disclaimer
from desk.explain.safe_text import md_code, md_escape
from desk.firewall.rumour import Screening, screen_all
from desk.quant.model import QuantEngine
from desk.risk import portfolio as P
from desk.risk import stress


@dataclass
class DeskResult:
    forecasts: pd.DataFrame
    verdicts: dict[str, Verdict]
    cards: dict[str, str]
    screenings: dict[str, Screening]
    store: EvidenceStore
    portfolio: pd.DataFrame
    limits: dict
    stress: dict
    backtest: dict
    policy: dict
    macro: dict | None
    llm: str
    notes: list[str] = field(default_factory=list)
    flips: dict[str, Flip] = field(default_factory=dict)


class Desk:
    def __init__(self, ds: Dataset, llm: LLM | None = None, engine: QuantEngine | None = None):
        self.ds = ds
        support.set_company_ids(ds.company_ids)
        support.set_company_names({c: ds.name_of(c) for c in ds.company_ids})
        self.llm = llm or LLM()
        self.engine = engine or QuantEngine(ds)

    def rebased(self, ds: Dataset) -> Desk:
        """Same fitted model, new information (used for live Market Shock items)."""
        eng = QuantEngine(ds)
        eng.calibration, eng.active, eng.report = self.engine.calibration, self.engine.active, self.engine.report
        return Desk(ds, self.llm, eng)

    def run(self, companies: list[str] | None = None, policy_backtest: bool = True) -> DeskResult:
        if self.engine.calibration is None:
            self.engine.fit()
        forecasts, macro_info = self.engine.forecast()
        screenings = screen_all(self.ds)
        store = EvidenceStore(self.ds)
        targets = companies or list(forecasts["company_id"])
        verdicts = self._debate_all(forecasts, targets, screenings, store, macro_info)
        flips = self._flips(forecasts, verdicts)
        cards = {cid: company_card(v, self.ds.sector_of(cid), store, level="detailed",
                                   name=self.ds.name_of(cid),
                                   drivers=_drivers(forecasts, cid), flip=flips.get(cid))
                 for cid, v in verdicts.items()}
        f = _apply_verdicts(forecasts, verdicts)
        port, st, notes = self._portfolio(f)
        policy = P.backtest_policy(self.engine) if policy_backtest else {}
        report = asdict(self.engine.report) if self.engine.report is not None else {}
        return DeskResult(f, verdicts, cards, screenings, store, port, P.check_limits(port), st,
                          report, policy, macro_info, self.llm.describe(), notes, flips)

    def _flips(self, forecasts: pd.DataFrame, verdicts: dict[str, Verdict]) -> dict[str, Flip]:
        """Exact counterfactual per company: what would flip the lean (desk.explain.counterfactual)."""
        cal = self.engine.calibration
        if cal is None:  # pragma: no cover  run() fits first
            return {}
        rows = forecasts.set_index("company_id")
        targets: dict[float, float | None] = {}
        return {cid: counterfactual.compute(v.p_final, v.adjustment, rows.at[cid, "score"], rows.at[cid, "drivers"],
                                            cal, targets) for cid, v in verdicts.items()}

    def _debate_all(self, forecasts: pd.DataFrame, targets: list[str], screenings: dict[str, Screening],
                    store: EvidenceStore, macro_info: dict | None) -> dict[str, Verdict]:
        """Research + debate for each target company, in forecast order."""
        mfact = macro_fact(macro_info, self.ds, store)
        by_company: dict[str | None, list[Screening]] = {}
        for s in screenings.values():
            by_company.setdefault(s.company_id, []).append(s)
        verdicts = {}
        for _, row in forecasts[forecasts["company_id"].isin(targets)].iterrows():
            cid = row["company_id"]
            facts = computed_facts(row, self.ds, store) + research_company(cid, self.ds, store, screenings, self.llm)
            macro_effect = float(row.get("macro_effect", 0.0) or 0.0)
            if mfact and ("macro" in row["drivers"] or macro_effect):
                facts.append(mfact)
            v = run_debate(row, facts, by_company.get(cid, []), store, self.llm, self.ds.as_of)
            if mfact and abs(macro_effect) >= 0.005:
                v.macro_effect, v.macro_facts = macro_effect, [mfact.fact_id]
                v.macro_basis = int((macro_info or {}).get("n_past_surprises", 0))
            verdicts[cid] = v
        return verdicts

    def _portfolio(self, f: pd.DataFrame) -> tuple[pd.DataFrame, dict, list[str]]:
        """Build the paper portfolio, stress it, and halve exposure if a limit is breached."""
        port = P.sizer_for()(f, self.ds)
        st = stress.run(port, self.ds)
        notes = []
        if st.get("breach"):
            port["weight"] = (port["weight"] * 0.5).round(4)
            notes.append(f"Stress test breached the {C.MAX_DRAWDOWN_LIMIT:.0%} loss limit; exposure halved.")
            st = stress.run(port, self.ds)
        return port, st, notes


def _drivers(forecasts: pd.DataFrame, cid: str) -> dict[str, float]:
    row = forecasts.loc[forecasts["company_id"] == cid]
    return dict(row["drivers"].iloc[0]) if len(row) else {}


def _apply_verdicts(forecasts: pd.DataFrame, verdicts: dict[str, Verdict]) -> pd.DataFrame:
    f = forecasts.copy()
    f["adjustment"] = f["company_id"].map(lambda c: verdicts[c].adjustment if c in verdicts else 0.0)
    f["p_final"] = f["company_id"].map(lambda c: verdicts[c].p_final if c in verdicts else None)
    f["p_final"] = f["p_final"].fillna(f["p_quant"])
    f["stance"] = f["company_id"].map(lambda c: verdicts[c].stance if c in verdicts else "")
    return f


def card_for(res: DeskResult, ds: Dataset, cid: str, lang: str = "en", level: str = "simple") -> str:
    """Re-render one company's card in another language or reading level (no re-run needed)."""
    return company_card(res.verdicts[cid], ds.sector_of(cid), res.store, lang=lang, level=level,
                        name=ds.name_of(cid),
                        drivers=_drivers(res.forecasts, cid), flip=res.flips.get(cid))


# ---- live items (Market Shock round) ------------------------------------------
# Bounded quantifiers keep these regexes linear-time on long inputs (no catastrophic backtracking).
RBI_RX = re.compile(r"(increase|hike|raise|cut|reduce|lower)\w{0,10}\s.{0,120}?by\s{1,5}(\d{1,3})\s{0,3}"
                    r"(basis points|bps)", re.I)
EXPECTED_RX = re.compile(r"expected\D{0,40}?(-?\d{1,3})\s{0,3}(basis points|bps)", re.I)


def make_live_item(ds: Dataset, text: str, company_id: str | None, source: str, source_type: str,
                   kind: str = "news", n: int = 1) -> tuple[Document, pd.DataFrame | None]:
    """Build a judge-injected document dated at T; RBI statements also become a macro event.

    Low-level builder: callers that take user input go through `desk.shock.simulate_shock`,
    which validates the input first (desk.validation)."""
    doc = Document(doc_id=f"LIVE-{n:03d}", date=str(ds.as_of.date()), kind=kind, source=source,
                   source_type=source_type, title="Live item", text=text, company_id=company_id or None,
                   author=source if source_type == "social" else None)
    macro = None
    m = RBI_RX.search(text)
    if source_type == "regulator" and m:
        sign = 1 if m.group(1).lower().startswith(("increase", "hike", "raise")) else -1
        expected = EXPECTED_RX.search(text)
        macro = pd.DataFrame([dict(date=ds.as_of, event="rbi_policy", rate_change_bps=sign * int(m.group(2)),
                                   expected_bps=int(expected.group(1)) if expected else 0, doc_id=doc.doc_id)])
    return doc, macro


# ---- writing outputs --------------------------------------------------------------
def write_outputs(res: DeskResult, ds: Dataset, out: Path = C.OUTPUT_DIR) -> None:
    out.mkdir(parents=True, exist_ok=True)
    cols = ["company_id", "sector", "p_quant", "macro_effect", "adjustment", "p_final", "stance", "score"]
    ledger = res.forecasts.reindex(columns=cols).fillna({"macro_effect": 0.0})
    # A dated ledger, so anyone can score these forecasts later: p_final is P(the stock's return beats
    # the index's from the as_of close to the close HORIZON_DAYS trading days later). resolves_on counts
    # weekdays minus the NSE holidays in config.MARKET_HOLIDAYS.
    ledger.insert(0, "as_of", str(ds.as_of.date()))
    resolves = pd.bdate_range(ds.as_of + pd.Timedelta(days=1), periods=C.HORIZON_DAYS, freq="C",
                              holidays=list(C.MARKET_HOLIDAYS))[-1]
    ledger.insert(1, "resolves_on", str(resolves.date()))
    ledger.sort_values("p_final", ascending=False).to_csv(out / "forecasts.csv", index=False)
    res.portfolio.to_csv(out / "portfolio.csv", index=False)
    (out / "evidence.json").write_text(json.dumps([f.to_dict() for f in res.store.facts.values()], indent=1),
                                       encoding="utf-8")
    (out / "firewall.json").write_text(json.dumps(
        [asdict(s) for s in res.screenings.values() if s.verdict not in {"official"}], indent=1), encoding="utf-8")
    (out / "backtest.json").write_text(json.dumps({"forecast": res.backtest, "portfolio_policy": res.policy,
                                                  "stress": res.stress, "limits": res.limits}, indent=1,
                                                 default=str), encoding="utf-8")
    (out / "companies.md").write_text(with_disclaimer("# Company research cards\n\n" + "\n\n".join(
        res.cards[c] for c in sorted(res.cards))), encoding="utf-8")
    hindi = [card_for(res, ds, c, lang="hi", level="simple") for c in sorted(res.verdicts)]
    (out / "companies_hi.md").write_text(with_disclaimer("# कंपनी रिसर्च कार्ड (सरल हिन्दी)\n\n" + "\n\n".join(hindi),
                                                         hindi=True), encoding="utf-8")
    (out / "report.md").write_text(render_report(res, ds), encoding="utf-8")


def render_report(res: DeskResult, ds: Dataset) -> str:
    sections = [_report_header(res, ds), _report_backtest(res.backtest), _report_forecasts(res),
                _report_portfolio(res), _report_policy(res.policy), _report_firewall(res)]
    return "\n".join(line for sec in sections for line in sec) + "\n"


def _report_header(res: DeskResult, ds: Dataset) -> list[str]:
    return [f"# Research desk report: dataset `{ds.name}`, as of T = {ds.as_of.date()}", "",
            f"LLM: {res.llm}. Forecast target: probability each company beats the index over the next "
            f"{C.HORIZON_DAYS} trading days.", ""]


def _report_backtest(bt: dict) -> list[str]:
    return [
        "## 1. Forecast quality (walk-forward backtest, before T)", "",
        "| Metric | Value |", "|---|---|",
        f"| Forecasts scored | {bt['n_forecasts']} |",
        f"| Brier score, our model | **{bt['brier_model']}** |",
        f"| Brier, always 50% | {bt['brier_coinflip']} |",
        f"| Brier, historical base rate | {bt['brier_base_rate']} |",
        f"| Shrink factor toward 50% (lambda) | {bt['lam']} |",
        f"| Signals kept by the sign check | {', '.join(bt['active_signals'])} |", "",
        "Signal information coefficients (rank correlation with next-4-week market-adjusted return, "
        "positive = works as the literature predicts):", "",
        "| Signal | IC |", "|---|---|", *[f"| {k} | {v:+.3f} |" for k, v in bt["signal_ic"].items()], "",
        "Calibration (forecast bucket vs what actually happened):", "",
        "| Bucket | n | Mean forecast | Hit rate |", "|---|---|---|---|",
        *[f"| {r['bin']} | {r['n']} | {r['mean_forecast']} | {r['hit_rate']} |" for r in bt["calibration_table"]], "",
    ]


def _report_forecasts(res: DeskResult) -> list[str]:
    f = res.forecasts.sort_values("p_final", ascending=False)
    return [
        "## 2. Forecasts at T (top and bottom 5)", "",
        "| Company | Sector | Quant p | News adj. | Final p | View |", "|---|---|---|---|---|---|",
        *[f"| {r.company_id} | {r.sector} | {r.p_quant:.3f} | {r.adjustment:+.2f} | {r.p_final:.3f} | {r.stance} |"
          for r in pd.concat([f.head(5), f.tail(5)]).itertuples()], "",
        "Full table: `outputs/forecasts.csv`. Research cards with citations: `outputs/companies.md` "
        "(Hindi: `outputs/companies_hi.md`).", "",
        *_report_citations(res),
    ]


def _report_citations(res: DeskResult) -> list[str]:
    kept = sum(len(v.bull) + len(v.bear) + len(v.skeptic) for v in res.verdicts.values())
    dropped = [u for v in res.verdicts.values() for u in v.unsupported]
    return [f"Citation check: {kept} agent claims kept, each verified against the passages it cites "
            f"(numbers, company IDs, tone, wording); {len(dropped)} dropped as unsupported.", "",
            *[f"- dropped: \"{md_escape(u['claim'], 160)}\" ({md_escape(u['reason'])})" for u in dropped[:10]],
            *([""] if dropped else [])]


def _report_portfolio(res: DeskResult) -> list[str]:
    st, lim = res.stress, res.limits
    mc = st.get("monte_carlo", {})
    return [
        "## 3. Paper portfolio", "",
        "| Company | Sector | Weight | p |", "|---|---|---|---|",
        *[f"| {r.company_id} | {r.sector} | {r.weight:.1%} | {r.p:.3f} |" for r in res.portfolio.itertuples()],
        f"| Cash | | {lim['cash']:.1%} | |", "",
        f"Limits: position <= {C.MAX_POSITION:.0%} ({'ok' if lim['position_limit_ok'] else 'BREACH'}), "
        f"sector <= {C.MAX_SECTOR:.0%} ({'ok' if lim['sector_limit_ok'] else 'BREACH'}), "
        f"cash >= {C.MIN_CASH:.0%} ({'ok' if lim['cash_ok'] else 'BREACH'}).", "",
        "### Stress tests", "", "| Scenario | Portfolio impact |", "|---|---|",
        *[f"| {k} | {v:+.2%} |" for k, v in st.get("scenarios", {}).items()], "",
        f"Monte Carlo ({mc.get('paths', 0)} resampled 4-week paths): "
        f"VaR95 {mc.get('var_95', 0):.2%}, expected shortfall "
        f"{mc.get('expected_shortfall_95', 0):.2%}, "
        f"P(drawdown > 10%) {mc.get('prob_drawdown_over_10pct', 0):.1%}.", "",
        *(["Notes: " + " ".join(res.notes), ""] if res.notes else []),
    ]


def _report_policy(pol: dict) -> list[str]:
    if not pol:
        return []
    how = ("walk-forward: each date uses a calibration fitted on earlier dates only"
           if pol.get("walk_forward") else "in-sample calibration")
    rows = [(name, pol[key]) for name, key in (("Paper portfolio", "portfolio"), ("Index", "index"))]
    return [f"### Policy backtest ({pol['periods']} rebalances; {how})", "",
            "| | Total return | Sharpe | Max drawdown | CVaR 95% (4 weeks) |", "|---|---|---|---|---|",
            *[f"| {name} | {s['total_return']:+.1%} | {s['sharpe']} | {s['max_drawdown']:.1%} | "
              f"{s.get('cvar_95', 0):.1%} |" for name, s in rows],
            "", f"Information ratio vs index: {pol.get('information_ratio', 0)}; "
            f"average one-way turnover per rebalance: {pol.get('avg_turnover', 0):.0%}.", ""]


def _report_firewall(res: DeskResult) -> list[str]:
    fw = pd.Series([s.verdict for s in res.screenings.values()]).value_counts().to_dict()
    return ["## 4. Manipulation firewall", "",
            "| Verdict | Count |", "|---|---|", *[f"| {k} | {v} |" for k, v in fw.items()], "",
            "Non-official items:", "",
            *[f"- {md_code(s.doc_id)} ({md_escape(s.company_id or 'market')}): **{s.verdict}**: "
              f"{md_escape('; '.join(s.reasons))}" for s in res.screenings.values() if s.verdict != "official"], "",
            f"---\n*{DISCLAIMER}*"]
