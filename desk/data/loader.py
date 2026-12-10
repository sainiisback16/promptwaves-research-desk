"""The ONLY module that reads dataset files. Everything else receives a `Dataset`.

Swapping the mock dataset for the official one means editing this file only.
Expected layout of a dataset folder (see data/README.md for full schema):

    companies.csv       company_id, sector, size
    prices.csv          date, company_id, close, volume
    index.csv           date, close
    earnings.csv        company_id, quarter, announce_date, eps
    macro_events.csv    date, event, rate_change_bps, expected_bps, doc_id
    documents.jsonl     one citable document per line (filings, transcripts, news, posts, RBI statements)

Safety: dataset names are validated (no path traversal), every file is schema-checked,
and malformed document lines are skipped and counted instead of crashing the desk.
"""
from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from desk import config

_NAME_RX = re.compile(config.DATASET_NAME_PATTERN)
_URL_RX = re.compile(r"https://[A-Za-z0-9.\-]{1,253}(/[^\s()<>\"\\]{0,400})?")

# file -> (required columns, date columns, numeric columns)
SCHEMA: dict[str, tuple[set[str], list[str], list[str]]] = {
    "companies.csv": ({"company_id", "sector"}, [], []),
    "prices.csv": ({"date", "company_id", "close"}, ["date"], ["close"]),
    "index.csv": ({"date", "close"}, ["date"], ["close"]),
    "earnings.csv": ({"company_id", "announce_date", "eps"}, ["announce_date"], ["eps"]),
    "macro_events.csv": ({"date", "event", "rate_change_bps", "expected_bps", "doc_id"}, ["date"],
                         ["rate_change_bps", "expected_bps"]),
}
DOC_REQUIRED = {"doc_id", "date", "kind", "source", "source_type", "title", "text"}
DOC_FIELDS = DOC_REQUIRED | {"company_id", "author", "url"}


class DatasetError(ValueError):
    """A dataset name or file is invalid. The message is safe to show to users."""


@dataclass(frozen=True, slots=True)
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
    url: str | None = None   # https link to the original, shown next to the citation

    @property
    def day(self) -> pd.Timestamp:
        return pd.Timestamp(self.date).normalize()


# Memo keys starting with this prefix depend only on prices/companies/earnings, which a
# live feed item never changes, so they are shared with copies made by `with_documents`.
STATIC = "static:"


@dataclass(eq=False)
class Dataset:
    name: str
    companies: pd.DataFrame
    prices: pd.DataFrame
    index: pd.DataFrame
    earnings: pd.DataFrame
    macro_events: pd.DataFrame
    documents: list[Document] = field(default_factory=list)
    skipped_lines: int = 0
    _memo: dict[str, Any] = field(default_factory=dict, init=False, repr=False)

    def memo(self, key: str, compute: Callable[[], Any]) -> Any:
        """Compute once per dataset (time efficiency); callers must not mutate the result."""
        if key not in self._memo:
            self._memo[key] = compute()
        return self._memo[key]

    # ---- convenient views (computed once) ----------------------------------
    @property
    def close(self) -> pd.DataFrame:
        """Wide price matrix: rows = dates, columns = company_id."""
        return self.memo(STATIC + "close", lambda: self.prices.pivot(
            index="date", columns="company_id", values="close").sort_index())

    @property
    def index_close(self) -> pd.Series:
        return self.memo(STATIC + "index_close", lambda: self.index.set_index("date")["close"].sort_index())

    @property
    def rel_log_price(self) -> pd.DataFrame:
        """log(stock) - log(index): its changes are market-adjusted returns."""
        def compute() -> pd.DataFrame:
            idx = self.index_close.reindex(self.close.index)
            return np.log(self.close).sub(np.log(idx), axis=0)
        return self.memo(STATIC + "rel_log_price", compute)

    @property
    def as_of(self) -> pd.Timestamp:
        """Time T: the last date we are allowed to see."""
        return self.close.index.max()

    @property
    def company_ids(self) -> list[str]:
        return self.memo(STATIC + "company_ids", lambda: sorted(self.companies["company_id"]))

    @property
    def sectors(self) -> dict[str, str]:
        return self.memo(STATIC + "sectors", lambda: dict(zip(self.companies["company_id"],
                                                               self.companies["sector"])))

    def sector_of(self, company_id: str) -> str:
        return self.sectors[company_id]

    def name_of(self, company_id: str) -> str | None:
        """Company name when the dataset has one (live data), else None (mock codes)."""
        names = self.memo(STATIC + "names", lambda: dict(zip(self.companies["company_id"],
                          self.companies["name"], strict=True)) if "name" in self.companies else {})
        name = names.get(company_id)
        return str(name) if isinstance(name, str) and name.strip() else None

    def doc(self, doc_id: str) -> Document | None:
        return self.memo("doc_index", lambda: {d.doc_id: d for d in self.documents}).get(doc_id)

    def docs_for(self, company_id: str, kinds: set[str] | None = None) -> list[Document]:
        by_company: dict[str | None, list[Document]] = self.memo("docs_by_company", self._group_docs)
        return [d for d in by_company.get(company_id, []) if kinds is None or d.kind in kinds]

    def _group_docs(self) -> dict[str | None, list[Document]]:
        out: dict[str | None, list[Document]] = {}
        for d in self.documents:
            out.setdefault(d.company_id, []).append(d)
        return out

    def with_documents(self, extra: list[Document], extra_macro: pd.DataFrame | None = None) -> Dataset:
        """Return a copy with judge-injected items added (Market Shock round).

        The original is never modified. Price-derived views are shared, not recomputed."""
        macro = self.macro_events if extra_macro is None else pd.concat(
            [self.macro_events, extra_macro], ignore_index=True)
        new = replace(self, documents=[*self.documents, *extra], macro_events=macro)
        new._memo.update({k: v for k, v in self._memo.items() if k.startswith(STATIC)})
        return new


# ---- reading files -------------------------------------------------------------
def dataset_folder(name: str, root: Path | None = None) -> Path:
    """Resolve a dataset name to its folder, refusing anything outside the data root."""
    if not isinstance(name, str) or not _NAME_RX.fullmatch(name):
        raise DatasetError("Dataset name must be 1-64 letters, digits, '-' or '_' (got an invalid name).")
    base = (root or config.DATA_DIR).resolve()
    folder = (base / name).resolve()
    if folder.parent != base:
        raise DatasetError("Dataset folder must be directly inside the data directory.")
    if not folder.is_dir():
        raise FileNotFoundError(
            f"Dataset '{name}' not found in {base.name}/. Run `python scripts/make_mock_data.py` "
            "or copy the official dataset there.")
    return folder


def _read_csv(folder: Path, fname: str) -> pd.DataFrame:
    required, date_cols, numeric_cols = SCHEMA[fname]
    path = folder / fname
    if not path.is_file():
        raise DatasetError(f"{fname} is missing from the dataset folder.")
    df = pd.read_csv(path)
    missing = required - set(df.columns)
    if missing:
        raise DatasetError(f"{fname} is missing required column(s): {', '.join(sorted(missing))}.")
    for c in date_cols:
        try:
            df[c] = pd.to_datetime(df[c])
        except (ValueError, TypeError) as exc:
            raise DatasetError(f"{fname}: column '{c}' has values that are not dates.") from exc
    for c in numeric_cols:
        if not pd.api.types.is_numeric_dtype(df[c]):
            raise DatasetError(f"{fname}: column '{c}' must be numeric.")
    return df


def parse_document(line: str) -> Document | None:
    """One JSONL line -> Document, or None if the line is malformed (counted by the caller)."""
    try:
        raw = json.loads(line)
    except json.JSONDecodeError:
        return None
    if not isinstance(raw, dict) or not DOC_REQUIRED <= raw.keys():
        return None
    clean = {k: raw.get(k) for k in DOC_FIELDS}
    if not all(isinstance(clean[k], str) for k in DOC_REQUIRED):
        return None
    if any(clean[k] is not None and not isinstance(clean[k], str) for k in ("company_id", "author")):
        return None
    url = clean.get("url")
    clean["url"] = url if isinstance(url, str) and _URL_RX.fullmatch(url) else None  # bad link: keep the text
    return Document(**clean)  # type: ignore[arg-type]  # types checked just above


def read_documents(path: Path) -> tuple[list[Document], int]:
    docs, skipped = [], 0
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            doc = parse_document(line)
            if doc is None:
                skipped += 1
            else:
                docs.append(doc)
    return docs, skipped


def load(name: str = "mock", root: Path | None = None) -> Dataset:
    folder = dataset_folder(name, root)
    docs_path = folder / "documents.jsonl"
    docs, skipped = read_documents(docs_path) if docs_path.is_file() else ([], 0)
    return Dataset(
        name=name,
        companies=_read_csv(folder, "companies.csv"),
        prices=_read_csv(folder, "prices.csv"),
        index=_read_csv(folder, "index.csv"),
        earnings=_read_csv(folder, "earnings.csv"),
        macro_events=_read_csv(folder, "macro_events.csv"),
        documents=docs,
        skipped_lines=skipped,
    )
