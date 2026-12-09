"""Accessibility checks that can be automated: colour contrast (WCAG AA), complete Hindi
coverage of all fixed text, number/date formats, and probability shown in words."""
import re
import tomllib
from pathlib import Path

import pytest

from desk.explain import i18n

ROOT = Path(__file__).resolve().parent.parent


def _luminance(hex_colour: str) -> float:
    rgb = [int(hex_colour.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a: str, b: str) -> float:
    la, lb = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def test_theme_meets_wcag_aa():
    theme = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text())["theme"]
    for bg in (theme["backgroundColor"], theme["secondaryBackgroundColor"]):
        assert contrast(theme["textColor"], bg) >= 7.0          # AAA for body text
        assert contrast(theme["primaryColor"], bg) >= 4.5       # AA for links/buttons


@pytest.mark.parametrize("table", ["STRINGS", "UI", "STANCES", "VERDICT_LABELS"])
def test_every_fixed_string_has_hindi(table):
    for key, entry in getattr(i18n, table).items():
        assert entry.get("en") is not None and entry.get("hi") is not None, key
        assert set(re.findall(r"{(\w+)", entry["en"])) == set(re.findall(r"{(\w+)", entry["hi"])), key


def test_glossary_is_bilingual():
    assert len(i18n.GLOSSARY) >= 10
    for g in i18n.GLOSSARY:
        assert g["term_en"] and g["term_hi"] and g["en"] and g["hi"]


def test_every_signal_has_a_hindi_name():
    from desk.quant.features import SIGNS
    assert set(SIGNS) <= set(i18n.SIGNAL_NAMES_HI)


@pytest.mark.parametrize("amount,text", [(0, "₹0"), (999, "₹999"), (1000, "₹1,000"), (100000, "₹1,00,000"),
                                         (1234567, "₹12,34,567"), (-250000, "-₹2,50,000")])
def test_indian_rupee_format(amount, text):
    assert i18n.fmt_inr(amount) == text


def test_date_format():
    assert i18n.fmt_date("2025-06-13") == "13 Jun 2025"


def test_probability_in_words():
    assert i18n.in_ten(0.54) == "about 5 in 10"
    assert i18n.in_ten(0.74, "hi") == "10 में से लगभग 7"
    assert i18n.pct(0.537) == "54%"


def test_app_never_enables_raw_html_for_content():
    src = (ROOT / "app" / "streamlit_app.py").read_text(encoding="utf-8")
    assert "unsafe_allow_html=True" not in src
