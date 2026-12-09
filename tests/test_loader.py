"""Data loader: safe names (no path traversal), schema checks, malformed lines, immutability."""
import json
import shutil

import pandas as pd
import pytest

from desk.data.loader import DatasetError, Document, dataset_folder, load, parse_document


@pytest.mark.parametrize("bad", ["../etc", "..", "mock/../../x", "/etc/passwd", "a b", "", "x" * 65, "mock\x00"])
def test_rejects_unsafe_dataset_names(bad):
    with pytest.raises(DatasetError):
        dataset_folder(bad)


def test_rejects_symlink_escape(tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "outside").mkdir()
    try:
        (tmp_path / "data" / "link").symlink_to(tmp_path / "outside", target_is_directory=True)
    except OSError:
        pytest.skip("symlinks not permitted on this platform")
    with pytest.raises(DatasetError):
        dataset_folder("link", tmp_path / "data")


def test_missing_dataset_has_helpful_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="make_mock_data"):
        load("nothing_here", root=tmp_path)


def _copy_mock(ds_root, tmp_path):
    from desk import config
    shutil.copytree(config.DATA_DIR / "mock", tmp_path / "copy")
    return tmp_path / "copy"


def test_missing_column_is_a_clear_error(ds, tmp_path):
    folder = _copy_mock(ds, tmp_path)
    pd.read_csv(folder / "prices.csv").drop(columns=["close"]).to_csv(folder / "prices.csv", index=False)
    with pytest.raises(DatasetError, match="prices.csv is missing required column"):
        load("copy", root=tmp_path)


def test_non_numeric_column_is_a_clear_error(ds, tmp_path):
    folder = _copy_mock(ds, tmp_path)
    idx = pd.read_csv(folder / "index.csv")
    idx["close"] = "abc"
    idx.to_csv(folder / "index.csv", index=False)
    with pytest.raises(DatasetError, match="must be numeric"):
        load("copy", root=tmp_path)


def test_malformed_document_lines_are_skipped_and_counted(ds, tmp_path):
    folder = _copy_mock(ds, tmp_path)
    with open(folder / "documents.jsonl", "a", encoding="utf-8") as fh:
        fh.write("{not json}\n")
        fh.write(json.dumps({"doc_id": "X"}) + "\n")                         # missing fields
        fh.write(json.dumps({"doc_id": 1, "date": "2025-01-01", "kind": "news", "source": "s",
                             "source_type": "rss", "title": "t", "text": "x"}) + "\n")  # wrong type
    loaded = load("copy", root=tmp_path)
    assert loaded.skipped_lines == 3
    assert len(loaded.documents) == len(ds.documents)


def test_parse_document_ignores_unknown_fields():
    line = json.dumps({"doc_id": "D1", "date": "2025-01-01", "kind": "news", "source": "s", "source_type": "rss",
                       "title": "t", "text": "hello", "__class__": "evil", "extra": 1})
    doc = parse_document(line)
    assert isinstance(doc, Document) and doc.doc_id == "D1"


def test_with_documents_does_not_modify_original(tiny):
    n_docs, n_macro = len(tiny.documents), len(tiny.macro_events)
    _ = tiny.close  # warm the shared cache
    doc = Document("NEW", "2024-01-01", "news", "s", "rss", "t", "text")
    macro = pd.DataFrame([dict(date=tiny.as_of, event="rbi_policy", rate_change_bps=25, expected_bps=0,
                               doc_id="NEW")])
    new = tiny.with_documents([doc], macro)
    assert len(tiny.documents) == n_docs and len(tiny.macro_events) == n_macro
    assert len(new.documents) == n_docs + 1 and len(new.macro_events) == n_macro + 1
    assert new.close is tiny.close             # price views are shared, not recomputed
    assert new.doc("NEW") is doc and tiny.doc("NEW") is None


def test_views(tiny):
    assert tiny.as_of == tiny.close.index.max()
    assert tiny.company_ids == sorted(tiny.companies["company_id"])
    assert tiny.sector_of("B04") == "IT"
    assert [d.doc_id for d in tiny.docs_for("B01", {"filing"})] == ["B01-F1"]
