"""Input validation for live Market Shock items."""
import pytest

from desk import config as C
from desk.validation import SOURCE_TYPES, ValidationError, clean_text, validate_choice, validate_live_item


def test_valid_item(tiny):
    item = validate_live_item(tiny, "  RBI hikes the repo rate.  ", "", "  RBI ", "regulator")
    assert item.text == "RBI hikes the repo rate." and item.company_id is None
    assert item.source == "RBI" and item.kind == "macro"


@pytest.mark.parametrize("text", ["", "   ", None, 42])
def test_empty_or_wrong_type_text_rejected(tiny, text):
    with pytest.raises(ValidationError, match="empty"):
        validate_live_item(tiny, text, "", "s", "rss")


def test_oversized_text_rejected(tiny):
    with pytest.raises(ValidationError, match="too long"):
        validate_live_item(tiny, "x" * (C.MAX_LIVE_TEXT_CHARS + 1), "", "s", "rss")


def test_long_source_rejected(tiny):
    with pytest.raises(ValidationError, match="Source name"):
        validate_live_item(tiny, "ok text", "", "s" * (C.MAX_SOURCE_CHARS + 1), "rss")


@pytest.mark.parametrize("bad", ["filing", "REGULATOR", "", None, "computed"])
def test_unknown_source_type_rejected(tiny, bad):
    with pytest.raises(ValidationError, match="Source type"):
        validate_live_item(tiny, "ok text", "", "s", bad)


@pytest.mark.parametrize("cid,msg", [("Z99", "not in this dataset"), ("../B01", "invalid format"),
                                     ("B01; DROP", "invalid format")])
def test_unknown_or_malformed_company_rejected(tiny, cid, msg):
    with pytest.raises(ValidationError, match=msg):
        validate_live_item(tiny, "ok text", cid, "s", "rss")


def test_all_problems_reported_together(tiny):
    with pytest.raises(ValidationError) as exc:
        validate_live_item(tiny, "", "Z99", "s", "bogus")
    assert len(exc.value.problems) == 3


def test_clean_text_drops_control_chars_but_keeps_invisible_format_chars():
    assert clean_text("a\x00b\x07c\nd") == "abc\nd"
    assert "\u200b" in clean_text("a\u200bb")          # kept so the firewall can quarantine it


def test_kinds_cover_every_source_type(tiny):
    for st in SOURCE_TYPES:
        assert validate_live_item(tiny, "ok text", "", "s", st).kind


def test_validate_choice():
    assert validate_choice("en", ("en", "hi"), "Language") == "en"
    with pytest.raises(ValidationError):
        validate_choice("xx", ("en", "hi"), "Language")


def test_live_item_regexes_stay_fast_on_hostile_input(tiny):
    """Bounded regexes: a maximum-length adversarial item parses in well under a second (no ReDoS)."""
    import time

    from desk.pipeline import make_live_item
    text = ("increase " + "by " * 300 + "x ") * 3
    text = text[: C.MAX_LIVE_TEXT_CHARS]
    t0 = time.perf_counter()
    make_live_item(tiny, text, None, "RBI", "regulator")
    assert time.perf_counter() - t0 < 0.5


def test_rbi_statement_is_parsed(tiny):
    from desk.pipeline import make_live_item
    _, macro = make_live_item(tiny, "The MPC decided to reduce the repo rate by 50 basis points. Markets had "
                                    "expected a change of -25 basis points.", None, "RBI", "regulator")
    assert int(macro["rate_change_bps"].iloc[0]) == -50 and int(macro["expected_bps"].iloc[0]) == -25
