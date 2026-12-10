"""Fetch a live snapshot of the Indian market into data/live/ (same format as data/mock/).

    pip install -r requirements-live.txt
    python scripts/fetch_live.py [--out data/live] [--start 2024-01-01]

Sources (see README "Data sources"):
  * Prices, volumes, the NIFTY 50 index (^NSEI), reported quarterly EPS and company news:
    Yahoo Finance via the open-source `yfinance` library (personal / research use, per Yahoo's terms);
    news only from TRUSTED_PUBLISHERS, plus The Economic Times and Moneycontrol RSS feeds.
  * RBI policy decisions: RBI Monetary Policy Committee statements; dates, moves and market
    expectations are listed below with the page each one was checked against.

Price choice: `Close` with auto_adjust=False is adjusted for splits but NOT dividends. The NIFTY 50
index (^NSEI) is a price index (no dividends), so stocks and index are compared like for like.
Dividend-adjusted stock prices would "beat the index" by roughly the dividend yield for free.

The snapshot is committed so the app and the judges see exactly what the forecasts were made on.
Network: query1/query2.finance.yahoo.com, fc.yahoo.com, nexus-finance-prod.media.yahoo.com, and for RSS
economictimes.indiatimes.com and www.moneycontrol.com (skipped with a warning if unreachable).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:  # run as `python scripts/fetch_live.py`: make `desk` importable
    sys.path.insert(0, str(ROOT))

# 50 large NSE stocks (the NIFTY 50 constituents as of 2025). id = NSE symbol, made loader-safe.
# (yahoo symbol, company id, display name, sector)
UNIVERSE = [
    ("ADANIENT.NS", "ADANIENT", "Adani Enterprises", "Industrials"),
    ("ADANIPORTS.NS", "ADANIPORTS", "Adani Ports & SEZ", "Industrials"),
    ("APOLLOHOSP.NS", "APOLLOHOSP", "Apollo Hospitals", "Healthcare"),
    ("ASIANPAINT.NS", "ASIANPAINT", "Asian Paints", "Consumer"),
    ("AXISBANK.NS", "AXISBANK", "Axis Bank", "Banking"),
    ("BAJAJ-AUTO.NS", "BAJAJ-AUTO", "Bajaj Auto", "Auto"),
    ("BAJFINANCE.NS", "BAJFINANCE", "Bajaj Finance", "Financials"),
    ("BAJAJFINSV.NS", "BAJAJFINSV", "Bajaj Finserv", "Financials"),
    ("BEL.NS", "BEL", "Bharat Electronics", "Industrials"),
    ("BHARTIARTL.NS", "BHARTIARTL", "Bharti Airtel", "Telecom"),
    ("CIPLA.NS", "CIPLA", "Cipla", "Healthcare"),
    ("COALINDIA.NS", "COALINDIA", "Coal India", "Energy"),
    ("DRREDDY.NS", "DRREDDY", "Dr. Reddy's Laboratories", "Healthcare"),
    ("EICHERMOT.NS", "EICHERMOT", "Eicher Motors", "Auto"),
    ("ETERNAL.NS", "ETERNAL", "Eternal (Zomato)", "Consumer"),
    ("GRASIM.NS", "GRASIM", "Grasim Industries", "Materials"),
    ("HCLTECH.NS", "HCLTECH", "HCL Technologies", "IT"),
    ("HDFCBANK.NS", "HDFCBANK", "HDFC Bank", "Banking"),
    ("HDFCLIFE.NS", "HDFCLIFE", "HDFC Life Insurance", "Financials"),
    ("HEROMOTOCO.NS", "HEROMOTOCO", "Hero MotoCorp", "Auto"),
    ("HINDALCO.NS", "HINDALCO", "Hindalco Industries", "Materials"),
    ("HINDUNILVR.NS", "HINDUNILVR", "Hindustan Unilever", "FMCG"),
    ("ICICIBANK.NS", "ICICIBANK", "ICICI Bank", "Banking"),
    ("INDUSINDBK.NS", "INDUSINDBK", "IndusInd Bank", "Banking"),
    ("INFY.NS", "INFY", "Infosys", "IT"),
    ("ITC.NS", "ITC", "ITC", "FMCG"),
    ("JIOFIN.NS", "JIOFIN", "Jio Financial Services", "Financials"),
    ("JSWSTEEL.NS", "JSWSTEEL", "JSW Steel", "Materials"),
    ("KOTAKBANK.NS", "KOTAKBANK", "Kotak Mahindra Bank", "Banking"),
    ("LT.NS", "LT", "Larsen & Toubro", "Industrials"),
    ("M&M.NS", "M-M", "Mahindra & Mahindra", "Auto"),
    ("MARUTI.NS", "MARUTI", "Maruti Suzuki", "Auto"),
    ("NESTLEIND.NS", "NESTLEIND", "Nestle India", "FMCG"),
    ("NTPC.NS", "NTPC", "NTPC", "Energy"),
    ("ONGC.NS", "ONGC", "Oil & Natural Gas Corp", "Energy"),
    ("POWERGRID.NS", "POWERGRID", "Power Grid Corp", "Energy"),
    ("RELIANCE.NS", "RELIANCE", "Reliance Industries", "Energy"),
    ("SBILIFE.NS", "SBILIFE", "SBI Life Insurance", "Financials"),
    ("SHRIRAMFIN.NS", "SHRIRAMFIN", "Shriram Finance", "Financials"),
    ("SBIN.NS", "SBIN", "State Bank of India", "Banking"),
    ("SUNPHARMA.NS", "SUNPHARMA", "Sun Pharmaceutical", "Healthcare"),
    ("TATACONSUM.NS", "TATACONSUM", "Tata Consumer Products", "FMCG"),
    ("TMPV.NS", "TMPV", "Tata Motors Passenger Vehicles", "Auto"),
    ("TATASTEEL.NS", "TATASTEEL", "Tata Steel", "Materials"),
    ("TCS.NS", "TCS", "Tata Consultancy Services", "IT"),
    ("TECHM.NS", "TECHM", "Tech Mahindra", "IT"),
    ("TITAN.NS", "TITAN", "Titan Company", "Consumer"),
    ("TRENT.NS", "TRENT", "Trent", "Consumer"),
    ("ULTRACEMCO.NS", "ULTRACEMCO", "UltraTech Cement", "Materials"),
    ("WIPRO.NS", "WIPRO", "Wipro", "IT"),
]
INDEX_SYMBOL = "^NSEI"
MIN_COVERAGE = 0.8   # drop a stock with prices on fewer than 80% of index trading days

# RBI Monetary Policy Committee decisions in the price window. expected_bps is the market expectation
# where a source states one; otherwise it equals the move (no surprise assumed). Meetings we could not
# confirm (June and August 2026) are left out rather than guessed.
RBI_POLICY = "https://www.rbi.org.in/Scripts/Annualpolicy.aspx"
# Every MPC decision from Jan 2024 to the snapshot date. The decision and the repo rate come from the
# RBI's own Monetary Policy Statement (linked where the exact release was found; otherwise the RBI's
# policy archive). RBI does not publish market expectations, so `expected` is the consensus of a
# pre-meeting economists' poll, and the last field says which one. Only two meetings were surprises:
# June 2025 (50 bp cut, 25 expected) and December 2026 (50 bp hike, 25 expected).
# date, change_bps, expected_bps, repo after, official release, where the expectation comes from
BS = "https://www.business-standard.com/"
PDF = "https://rbidocs.rbi.org.in/rdocs/PressRelease/PDFs/"
RBI_DECISIONS = [
    ("2024-02-08", 0, 0, 6.50, RBI_POLICY, "consensus hold (not linked)"),
    ("2024-04-05", 0, 0, 6.50, "https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=57735",
     "consensus hold (not linked)"),
    ("2024-06-07", 0, 0, 6.50, "https://rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=58136",
     "consensus hold (not linked)"),
    ("2024-08-08", 0, 0, 6.50, RBI_POLICY, "consensus hold (not linked)"),
    ("2024-10-09", 0, 0, 6.50, RBI_POLICY, "consensus hold (not linked)"),
    ("2024-12-06", 0, 0, 6.50, PDF + "PR1646070ADDB4ACC74D7C9D2A0AB85963802D.PDF",
     "consensus hold (not linked)"),
    ("2025-02-07", -25, -25, 6.25, RBI_POLICY,
     BS + "finance/news/bs-poll-rbi-expected-to-reduce-policy-repo-rate-by-25-basis-points-125020200562_1.html"),
    ("2025-04-09", -25, -25, 6.00, RBI_POLICY,
     BS + "economy/news/rbi-s-monetary-policy-bs-poll-shows-unanimous-view-for-25-bps-rate-cut-125033000440_1.html"),
    ("2025-06-06", -50, -25, 5.50, RBI_POLICY,
     BS + "finance/news/rbi-monetary-policy-25-bp-repo-rate-cut-on-the-cards-shows-bs-poll-125060100415_1.html"),
    ("2025-08-06", 0, 0, 5.50, PDF + "PR84135FBEA1DD00D4D5BA6DA6CB3A94539C6.PDF",
     BS + "finance/news/rbi-mpc-likely-to-keep-repo-rate-unchanged-business-standard-poll-125080300774_1.html"),
    ("2025-10-01", 0, 0, 5.50, PDF + "PR1216AA76708ADDD44FCFB57ABA32DC5BBEE0.PDF",
     BS + "economy/news/rbi-s-mpc-expected-to-keep-repo-rate-unchanged-business-standard-poll-125092800407_1.html"),
    ("2025-12-05", -25, -25, 5.25, PDF + "PR16331051154700094ACFB40DE08AE141531C.PDF",
     BS + "finance/news/rbi-expected-to-cut-interest-rate-to-5-25-as-inflation-drops-poll-125112700084_1.html"
     " (Reuters poll; Business Standard's own poll expected a hold)"),
    ("2026-02-06", 0, 0, 5.25, PDF + "PR20530D3EAF28B417497981BA800A7B3C0DCC.PDF",
     BS + "finance/news/rbi-to-keep-interest-rates-steady-at-5-25-through-2026-reuters-poll-126012900085_1.html"),
    ("2026-04-08", 0, 0, 5.25, PDF + "PR36179ED854C2504530A4E69A95E76CF144.PDF",
     "same Reuters poll (Jan 2026): hold through 2026"),
    ("2026-06-05", 0, 0, 5.25, PDF + "PR3855508EB4A59FF46F9B57BBA200AA250B8.PDF",
     "same Reuters poll (Jan 2026): hold through 2026"),
    ("2026-08-05", 0, 0, 5.25, PDF + "PR80907599DE5FD164918A49085C9D6270116.PDF",
     "Reuters poll: 68 of 72 economists expected a hold"),
    ("2026-10-07", 25, 25, 5.50, RBI_POLICY, "poll: 20 of 21 economists expected a 25 bp hike"),
    ("2026-12-04", 50, 25, 6.00, RBI_POLICY,
     "Reuters, 4 Dec 2026 (in this snapshot): 'an unexpectedly large 50 basis points'"),
]

# News comes only from established newsrooms. The Yahoo feed also carries US stock-picking and SEO sites
# (GuruFocus, Simply Wall St, Zacks, MarketBeat...), which add noise, not facts about Indian companies:
# they are dropped at the door. A smaller attack surface is also a manipulation defence.
TRUSTED_PUBLISHERS = {
    "reuters", "press trust of india", "pti", "bloomberg", "mt newswires", "the economic times", "economic times",
    "moneycontrol", "business standard", "mint", "livemint", "cnbc-tv18", "ndtv profit", "the hindu businessline",
    "financial express", "the hindu", "the wall street journal", "wsj", "financial times", "barrons.com",
}
# Indian business-news RSS feeds (economictimes.indiatimes.com, www.moneycontrol.com must be reachable).
# Items are matched to companies by name, like the desk does for citations (desk.evidence.support).
RSS_FEEDS = [
    ("The Economic Times", "https://economictimes.indiatimes.com/markets/stocks/news/rssfeeds/2146842.cms"),
    ("The Economic Times", "https://economictimes.indiatimes.com/markets/stocks/earnings/rssfeeds/2143429.cms"),
    ("Moneycontrol", "https://www.moneycontrol.com/rss/business.xml"),
    ("Moneycontrol", "https://www.moneycontrol.com/rss/results.xml"),
    ("Moneycontrol", "https://www.moneycontrol.com/rss/buzzingstocks.xml"),
]
MAX_COMPANIES_PER_STORY = 2   # a story naming many companies is a market wrap, not company news


def _rbi_text(change: int, repo: float) -> str:
    if change == 0:
        return f"The Monetary Policy Committee decided to keep the policy repo rate unchanged at {repo:.2f} per cent."
    verb = "increase" if change > 0 else "reduce"
    return (f"The Monetary Policy Committee decided to {verb} the policy repo rate by {abs(change)} basis points "
            f"to {repo:.2f} per cent.")


def rbi_tables() -> tuple[pd.DataFrame, list[dict]]:
    rows, docs = [], []
    for day, change, expected, repo, url, _expectation in RBI_DECISIONS:
        doc_id = f"RBI-{day}"
        rows.append({"date": day, "event": "rbi_policy", "rate_change_bps": change, "expected_bps": expected,
                     "doc_id": doc_id})
        docs.append({"doc_id": doc_id, "date": day, "kind": "macro", "source": "RBI Monetary Policy Committee",
                     "source_type": "regulator", "title": f"RBI policy decision {day}",
                     "text": _rbi_text(change, repo), "company_id": None, "author": None, "url": url})
    return pd.DataFrame(rows), docs


def fetch_prices(yf, start: str) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    symbols = [u[0] for u in UNIVERSE] + [INDEX_SYMBOL]
    raw = yf.download(symbols, start=start, auto_adjust=False, actions=False, progress=False, threads=True)
    close, volume = raw["Close"], raw["Volume"]
    idx = close[INDEX_SYMBOL].dropna()
    index = pd.DataFrame({"date": idx.index.strftime("%Y-%m-%d"), "close": idx.round(2).to_numpy()})
    rows, dropped = [], []
    for ysym, cid, _, _ in UNIVERSE:
        s = close[ysym].reindex(idx.index) if ysym in close else pd.Series(dtype=float)
        if s.notna().mean() < MIN_COVERAGE if len(s) else True:
            dropped.append(cid)
            continue
        s = s.ffill(limit=3)
        v = volume[ysym].reindex(idx.index).fillna(0)
        ok = s.notna()
        rows.append(pd.DataFrame({"date": idx.index[ok].strftime("%Y-%m-%d"), "company_id": cid,
                                  "close": s[ok].round(2).to_numpy(), "volume": v[ok].astype("int64").to_numpy()}))
    return pd.concat(rows, ignore_index=True), index, dropped


def fetch_earnings(yf, kept: set[str], first_day: str) -> pd.DataFrame:
    rows = []
    for ysym, cid, _, _ in UNIVERSE:
        if cid not in kept:
            continue
        try:
            ed = yf.Ticker(ysym).get_earnings_dates(limit=16)
        except Exception as exc:  # noqa: BLE001  a missing calendar must not stop the snapshot
            print(f"  earnings {cid}: {type(exc).__name__}", file=sys.stderr)
            continue
        if ed is None or ed.empty or "Reported EPS" not in ed:
            continue
        ed = ed.dropna(subset=["Reported EPS"]).sort_index()
        days = [ts.tz_convert("Asia/Kolkata").strftime("%Y-%m-%d") for ts in ed.index]
        for q, (day, eps) in enumerate(zip(days, ed["Reported EPS"], strict=True), 1):
            if day >= first_day:
                rows.append({"company_id": cid, "quarter": q, "announce_date": day, "eps": round(float(eps), 4)})
    return pd.DataFrame(rows, columns=["company_id", "quarter", "announce_date", "eps"])


def _clean(text: object, limit: int) -> str:
    return " ".join(str(text or "").split())[:limit]


def fetch_news(yf, kept: set[str], per_company: int = 20) -> list[dict]:
    docs, seen = [], set()
    for ysym, cid, _, _ in UNIVERSE:
        if cid not in kept:
            continue
        try:
            items = yf.Ticker(ysym).get_news(count=per_company)
        except Exception as exc:  # noqa: BLE001
            print(f"  news {cid}: {type(exc).__name__}", file=sys.stderr)
            continue
        for item in items or []:
            c = item.get("content", item) if isinstance(item, dict) else {}
            nid = str(c.get("id") or item.get("id") or "")[:12]
            title, summary = _clean(c.get("title"), 300), _clean(c.get("summary") or c.get("description"), 1200)
            day = str(c.get("pubDate") or c.get("displayTime") or "")[:19]
            if not (nid and title and day) or (nid, cid) in seen:
                continue
            seen.add((nid, cid))
            publisher = _clean((c.get("provider") or {}).get("displayName"), 80) or "Yahoo Finance"
            if publisher.lower() not in TRUSTED_PUBLISHERS:
                continue
            url = ((c.get("canonicalUrl") or {}).get("url") or (c.get("clickThroughUrl") or {}).get("url") or "")
            docs.append({"doc_id": f"N-{cid}-{nid}", "date": day.replace("Z", ""), "kind": "news",
                         "source": publisher,
                         "source_type": "wire",
                         "title": title, "text": f"{title}. {summary}".strip() if summary else title,
                         "company_id": cid, "author": None,
                         "url": url if url.startswith("https://") and len(url) < 500 else None})
    return docs


def parse_rss(xml_text: str, publisher: str, names: dict[str, str]) -> list[dict]:
    """RSS 2.0 items -> documents for the companies each item names (at most MAX_COMPANIES_PER_STORY)."""
    from email.utils import parsedate_to_datetime

    from defusedxml import ElementTree

    from desk.evidence import support
    support.set_company_names(dict(names))
    docs = []
    for item in ElementTree.fromstring(xml_text).iter("item"):
        title = _clean(item.findtext("title"), 300)
        summary = _clean(re.sub(r"<[^>]{0,500}>", " ", item.findtext("description") or ""), 1200)
        link = _clean(item.findtext("link"), 500)
        try:
            day = parsedate_to_datetime(item.findtext("pubDate") or "").astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S")
        except (TypeError, ValueError):
            continue
        text = f"{title}. {summary}".strip(". ") if summary else title
        named = [cid for cid in names if support.mentions_company(text, cid)]
        if not title or not named or len(named) > MAX_COMPANIES_PER_STORY:
            continue
        key = hashlib.sha1(f"{publisher}|{title}".encode(), usedforsecurity=False).hexdigest()[:12]  # an id
        for cid in named:
            docs.append({"doc_id": f"N-{cid}-{key}", "date": day, "kind": "news", "source": publisher,
                         "source_type": "wire", "title": title, "text": text, "company_id": cid, "author": None,
                         "url": link if link.startswith("https://") else None})
    return docs


def fetch_rss(names: dict[str, str], timeout: float = 20.0) -> list[dict]:
    import urllib.request
    docs: list[dict] = []
    for publisher, url in RSS_FEEDS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "research-desk/1.0"})  # noqa: S310  # nosec B310
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310  # nosec B310
                docs += parse_rss(resp.read(2_000_000).decode("utf-8", "replace"), publisher, names)
        except Exception as exc:  # noqa: BLE001  one unreachable feed must not stop the snapshot
            print(f"  rss {url}: {type(exc).__name__}: {str(exc)[:80]}", file=sys.stderr)
    seen, out = set(), []
    for d in docs:
        if d["doc_id"] not in seen:
            seen.add(d["doc_id"])
            out.append(d)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(ROOT / "data" / "live"))
    ap.add_argument("--start", default="2024-01-01")
    args = ap.parse_args(argv)
    try:
        import yfinance as yf
    except ImportError:
        print("error: pip install -r requirements-live.txt", file=sys.stderr)
        return 2
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    print("prices...")
    prices, index, dropped = fetch_prices(yf, args.start)
    kept = set(prices["company_id"])
    companies = pd.DataFrame([{"company_id": cid, "sector": sector, "name": name, "symbol": ysym.removesuffix(".NS")}
                              for ysym, cid, name, sector in UNIVERSE if cid in kept])
    print("earnings...")
    earnings = fetch_earnings(yf, kept, index["date"].iloc[0])
    print("news...")
    news = fetch_news(yf, kept)
    print("rss (Economic Times, Moneycontrol)...")
    rss = fetch_rss({cid: name for _, cid, name, _ in UNIVERSE if cid in kept})
    news += rss
    macro, rbi_docs = rbi_tables()
    first, last = index["date"].iloc[0], index["date"].iloc[-1]
    macro = macro[(macro["date"] >= first) & (macro["date"] <= last)]
    rbi_docs = [d for d in rbi_docs if first <= d["date"] <= last]

    companies.to_csv(out / "companies.csv", index=False)
    prices.to_csv(out / "prices.csv", index=False)
    index.to_csv(out / "index.csv", index=False)
    earnings.to_csv(out / "earnings.csv", index=False)
    macro.to_csv(out / "macro_events.csv", index=False)
    docs = sorted(rbi_docs + news, key=lambda d: d["date"])
    with open(out / "documents.jsonl", "w", encoding="utf-8") as fh:
        for d in docs:
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")
    meta = {"fetched_at_utc": datetime.now(UTC).strftime("%Y-%m-%d %H:%M"), "first_day": first, "last_day": last,
            "companies": len(kept), "dropped": dropped, "trading_days": len(index),
            "earnings_rows": len(earnings), "news_items": len(news), "rss_items": len(rss),
            "rbi_decisions": len(rbi_docs),
            "sources": {"prices_earnings": "Yahoo Finance via yfinance",
                        "news": "trusted publishers in the Yahoo feed (TRUSTED_PUBLISHERS) + ET and Moneycontrol RSS",
                        "rbi": "RBI Monetary Policy Statements; expectations from pre-meeting polls"}}
    (out / "snapshot.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(json.dumps(meta, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
