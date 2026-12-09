"""The ONLY module that reads dataset files. Everything else receives a `Dataset`.

Swapping the mock dataset for the official one means editing this file only.
Expected layout of a dataset folder (see data/README.md for full schema):

    companies.csv       company_id, sector, size
    prices.csv          date, company_id, close, volume
    index.csv           date, close
    earnings.csv        company_id, quarter, announce_date, eps
    macro_events.csv    date, event, rate_change_bps, expected_bps, doc_id
    documents.jsonl     one citable document per line (filings, transcripts, news, posts, RBI statements)
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from functools import cached_property
from pathlib import Path

import pandas as pd

from desk import config


@dataclass(frozen=True)
class Document:
    doc_id: str
    date: str               # ISO date or datetime
    kind: str               # results | transcript | filing | news | social | macro
    source: str             # e.g. "NSE filing", "@moonshot_trader", "RBI"
    source_type: str        # exchange_filing | company_release | wire | regulator | rss | social
    title: str
    text: str
    company_id: str | None = None
    author: str | None = None

    @property
    def day(self) -> pd.Timestamp:
        return pd.Timestamp(self.date).normalize()


@dataclass
class Dataset:
    name: str
    companies: pd.DataFrame
    prices: pd.DataFrame
    index: pd.DataFrame
    earnings: pd.DataFrame
    macro_events: pd.DataFrame
    documents: list[Document] = field(default_factory=list)

    # ---- convenient views -------------------------------------------------
    @cached_property
    def close(self) -> pd.DataFrame:
        """Wide price matrix: rows = dates, columns = company_id."""
        return self.prices.pivot(index="date", columns="company_id", values="close").sort_index()

    @cached_property
    def index_close(self) -> pd.Series:
        return self.index.set_index("date")["close"].sort_index()

    @property
    def as_of(self) -> pd.Timestamp:
        """Time T: the last date we are allowed to see."""
        return self.close.index.max()

    @property
    def company_ids(self) -> list[str]:
        return sorted(self.companies["company_id"])

    def sector_of(self, company_id: str) -> str:
        return self.companies.set_index("company_id").at[company_id, "sector"]

    def doc(self, doc_id: str) -> Document | None:
        return self._doc_index.get(doc_id)

    @cached_property
    def _doc_index(self) -> dict[str, Document]:
        return {d.doc_id: d for d in self.documents}

    def docs_for(self, company_id: str, kinds: set[str] | None = None) -> list[Document]:
        return [d for d in self.documents
                if d.company_id == company_id and (kinds is None or d.kind in kinds)]

    def with_documents(self, extra: list[Document], extra_macro: pd.DataFrame | None = None) -> "Dataset":
        """Return a copy with judge-injected items added (Market Shock round)."""
        macro = self.macro_events if extra_macro is None else pd.concat(
            [self.macro_events, extra_macro], ignore_index=True)
        return replace(self, documents=[*self.documents, *extra], macro_events=macro)


def _read_csv(path: Path, date_cols: list[str]) -> pd.DataFrame:
    df = pd.read_csv(path)
    for c in date_cols:
        df[c] = pd.to_datetime(df[c])
    return df


def load(name: str = "mock", root: Path | None = None) -> Dataset:
    folder = (root or config.DATA_DIR) / name
    if not folder.exists():
        raise FileNotFoundError(
            f"Dataset folder {folder} not found. Run `python scripts/make_mock_data.py` "
            "or copy the official dataset there.")
    docs = []
    with open(folder / "documents.jsonl", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                docs.append(Document(**json.loads(line)))
    return Dataset(
        name=name,
        companies=pd.read_csv(folder / "companies.csv"),
        prices=_read_csv(folder / "prices.csv", ["date"]),
        index=_read_csv(folder / "index.csv", ["date"]),
        earnings=_read_csv(folder / "earnings.csv", ["announce_date"]),
        macro_events=_read_csv(folder / "macro_events.csv", ["date"]),
        documents=docs,
    )
