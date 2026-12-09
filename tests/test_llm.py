"""LLM wrapper: offline fallback, cache, budget, schema/size checks, retries, and no key leakage.
All network calls are replaced by FakeProvider or a fake transport."""
import io
import json
import urllib.error

import pytest

from desk import config as C
from desk.agents.llm import LLM, FakeProvider, GeminiProvider, ProviderError, parse_json_reply, safe_model

SECRET = "AIza-test-secret-key-123"


def fallback():
    return {"from": "fallback"}


def test_offline_by_default_uses_fallback():
    llm = LLM()
    assert not llm.online and llm.json("s", "p", fallback) == {"from": "fallback"}
    assert llm.fallbacks == 1 and llm.calls == 0
    assert "offline" in llm.describe()


def test_valid_reply_is_used_and_cached(tmp_path):
    fake = FakeProvider(['{"ok": 1}'])
    llm = LLM(fake, cache_dir=tmp_path)
    assert llm.json("s", "p", fallback) == {"ok": 1}
    llm2 = LLM(FakeProvider(['{"ok": 2}']), cache_dir=tmp_path)
    assert llm2.json("s", "p", fallback) == {"ok": 1} and llm2.cache_hits == 1 and llm2.calls == 0


@pytest.mark.parametrize("reply", ["not json", "[1, 2]", '"text"', "x" * (C.LLM_MAX_RESPONSE_CHARS + 1)])
def test_invalid_or_oversized_reply_falls_back(tmp_path, reply):
    llm = LLM(FakeProvider([reply]), cache_dir=tmp_path)
    assert llm.json("s", "p", fallback) == {"from": "fallback"}
    assert not list(tmp_path.iterdir())                      # nothing bad is cached


def test_code_fenced_json_is_accepted():
    assert parse_json_reply('```json\n{"a": 1}\n```') == {"a": 1}


def test_provider_errors_fall_back(tmp_path):
    llm = LLM(FakeProvider([ProviderError("Gemini HTTP 500"), RuntimeError("boom")]), cache_dir=tmp_path)
    assert llm.json("s", "p1", fallback) == {"from": "fallback"}
    assert llm.json("s", "p2", fallback) == {"from": "fallback"}
    assert llm.errors == ["Gemini HTTP 500", "provider error (RuntimeError)"]


def test_call_budget_is_enforced(tmp_path):
    llm = LLM(FakeProvider(default='{"ok": 1}'), cache_dir=tmp_path, max_calls=2, use_cache=False)
    results = [llm.json("s", f"p{i}", fallback) for i in range(4)]
    assert results == [{"ok": 1}, {"ok": 1}, {"from": "fallback"}, {"from": "fallback"}]
    assert llm.calls == 2


def test_corrupt_cache_entry_is_ignored(tmp_path):
    llm = LLM(FakeProvider(['{"ok": 3}']), cache_dir=tmp_path)
    llm._cache_path(llm.fast_model, "s", "p").write_text("{broken")
    assert llm.json("s", "p", fallback) == {"ok": 3}


def _gemini_body(text):
    return json.dumps({"candidates": [{"content": {"parts": [{"text": text}]}}]}).encode()


def test_gemini_request_shape_and_key_in_header_only():
    seen = {}

    def transport(req, timeout):
        seen.update(url=req.full_url, headers=dict(req.header_items()), timeout=timeout, body=req.data)
        return _gemini_body('{"x": 1}')

    out = GeminiProvider(SECRET, transport=transport).complete("gemini-2.5-flash", "sys", "prompt")
    assert json.loads(out) == {"x": 1}
    assert seen["url"].startswith("https://") and SECRET not in seen["url"]
    assert SECRET not in seen["body"].decode()
    assert seen["headers"]["X-goog-api-key"] == SECRET and seen["timeout"] == C.LLM_TIMEOUT_SECONDS


def test_gemini_retries_then_succeeds():
    calls, sleeps = [], []

    def transport(req, timeout):
        calls.append(1)
        if len(calls) < 3:
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {}, io.BytesIO())
        return _gemini_body('{"ok": true}')

    out = GeminiProvider(SECRET, transport=transport, sleep=sleeps.append).complete("m", "s", "p")
    assert json.loads(out) == {"ok": True} and len(calls) == 3 and sleeps == [1, 2]


def test_gemini_errors_never_contain_the_key():
    def transport(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 403, f"bad key {SECRET}", {}, io.BytesIO())

    with pytest.raises(ProviderError) as exc:
        GeminiProvider(SECRET, transport=transport, retries=0).complete("m", "s", "p")
    assert SECRET not in str(exc.value) and exc.value.__cause__ is None
    assert SECRET not in repr(GeminiProvider(SECRET))


def test_gemini_unexpected_shape():
    with pytest.raises(ProviderError):
        GeminiProvider(SECRET, transport=lambda r, t: b'{"nope": 1}').complete("m", "s", "p")


def test_env_selects_gemini_only_with_a_key(monkeypatch):
    monkeypatch.setenv("DESK_LLM", "gemini")
    assert not LLM().online                                   # no key -> offline
    monkeypatch.setenv("GEMINI_API_KEY", SECRET)
    llm = LLM()
    assert llm.online and SECRET not in llm.describe()


def test_model_names_are_validated(monkeypatch):
    assert safe_model("gemini-2.5-pro", "d") == "gemini-2.5-pro"
    assert safe_model("../../v1/evil?x=", "d") == "d"
    monkeypatch.setenv("GEMINI_FAST_MODEL", "x/../../y")
    assert LLM().fast_model == C.GEMINI_FAST_MODEL


def test_budget_from_env(monkeypatch):
    monkeypatch.setenv("DESK_LLM_MAX_CALLS", "7")
    assert LLM().max_calls == 7
