"""Streamlit app smoke tests with AppTest (headless, no browser): every tab renders, both
languages and reading levels work, and the three Market Shock presets run without errors."""
from pathlib import Path

import pytest

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest
APP = str(Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py")
pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def app():
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    return at


def test_all_tabs_render(app):
    assert len(app.tabs) == 6
    assert any("Signal in the Noise" in t.value for t in app.title)


def test_hindi_and_detailed_modes(app):
    app.sidebar.radio[0].set_value("hi").run()
    assert not app.exception and "शोर में संकेत" in app.title[0].value
    app.sidebar.radio[1].set_value("detailed").run()
    app.sidebar.toggle[0].set_value(True).run()
    assert not app.exception
    app.sidebar.radio[0].set_value("en").run()
    app.sidebar.radio[1].set_value("simple").run()
    app.sidebar.toggle[0].set_value(False).run()


def _preset_radio(app):
    return next(r for r in app.radio if "Custom" in r.options)


@pytest.mark.parametrize("preset,expect", [
    ("Fake shock: fraud claim on social media", "rejected"),
    ("Poisoned document: hidden prompt injection", "blocked"),
    ("Real shock: surprise RBI hike", "official"),
])
def test_shock_presets(app, preset, expect):
    _preset_radio(app).set_value(preset).run()
    app.session_state["last_shock"] = 0.0               # skip the cooldown between tests
    app.button[0].click().run()
    assert not app.exception
    assert any(expect in m.value for m in app.markdown)


def test_invalid_custom_item_shows_errors_not_tracebacks(app):
    _preset_radio(app).set_value("Custom").run()
    app.session_state["last_shock"] = 0.0
    app.button[0].click().run()                         # empty text
    assert not app.exception and any("empty" in e.value for e in app.error)


def test_rapid_reruns_hit_the_cooldown(app):
    _preset_radio(app).set_value("Fake shock: fraud claim on social media").run()
    app.session_state["last_shock"] = 0.0
    app.button[0].click().run()
    app.button[0].click().run()                         # immediately again
    assert not app.exception and any("wait" in w.value for w in app.warning)


def test_overview_says_where_the_data_comes_from(app):
    assert "Where the data comes from" in [e.label for e in app.expander]


def test_a_but_clause_outweighs_what_comes_before():
    """VADER's contrastive rule: 'strong quarter, but a slow start expected' is not good news."""
    from desk.evidence.store import stance_of
    assert stance_of("Q1 is usually a strong one for IT, but analysts expect a slow start.") == -1
    assert stance_of("Revenue was weak, but margins improved and orders rose.") == 1
