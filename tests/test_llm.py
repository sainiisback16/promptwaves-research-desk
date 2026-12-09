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


@pytest.mark.parametrize("status", [404, 429])
def test_missing_or_rate_limited_smart_model_falls_back_to_fast(tmp_path, status):
    fake = FakeProvider([ProviderError("gone", status=status), '{"ok": 1}', '{"ok": 2}'])
    llm = LLM(fake, cache_dir=tmp_path)
    smart = llm.smart_model
    assert llm.json("s", "p", fallback, smart=True) == {"ok": 1}
    assert [m for m, _, _ in fake.prompts] == [smart, llm.fast_model]
    assert llm.smart_model == llm.fast_model and llm.fallbacks == 0 and smart in llm.errors[0]
    assert llm.json("s", "p2", fallback, smart=True) == {"ok": 2}  # no second try on the retired model
    assert fake.prompts[-1][0] == llm.fast_model


def test_other_errors_do_not_downgrade_the_smart_model(tmp_path):
    llm = LLM(FakeProvider([ProviderError("boom", status=500)]), cache_dir=tmp_path)
    smart = llm.smart_model
    assert llm.json("s", "p", fallback, smart=True) == {"from": "fallback"} and llm.smart_model == smart


def test_downgrade_respects_the_call_budget(tmp_path):
    llm = LLM(FakeProvider([ProviderError("gone", status=404)]), cache_dir=tmp_path, max_calls=1)
    assert llm.json("s", "p", fallback, smart=True) == {"from": "fallback"} and llm.calls == 1


def _models_body(*names):
    return json.dumps({"models": [{"name": f"models/{n}", "supportedGenerationMethods": ["generateContent"]}
                                  for n in names] + [{"name": "models/embed-x",
                                                      "supportedGenerationMethods": ["embedContent"]}]}).encode()


def test_list_models_uses_header_key_and_keeps_generate_models():
    seen = {}

    def transport(req, timeout):
        seen.update(url=req.full_url, headers=dict(req.header_items()))
        return _models_body("gemini-b-flash", "gemini-a-pro")

    assert GeminiProvider(SECRET, transport=transport).list_models() == ["gemini-a-pro", "gemini-b-flash"]
    assert SECRET not in seen["url"] and seen["headers"]["X-goog-api-key"] == SECRET


def test_llm_check_reports_models_and_test_call(capsys, monkeypatch):
    from desk.__main__ import cmd_llm_check

    class Fake(FakeProvider):
        def list_models(self):
            return [C.GEMINI_FAST_MODEL, "gemini-9-flash-preview", "gemini-9-pro"]

    monkeypatch.delenv("GEMINI_FAST_MODEL", raising=False)
    monkeypatch.delenv("GEMINI_SMART_MODEL", raising=False)
    assert cmd_llm_check(Fake(['{"ok": true}'])) == 0
    out = capsys.readouterr().out
    assert "NOT AVAILABLE" in out and "gemini-9-pro" in out and "preview" not in out.split("stable flash")[1]
    assert "test call" in out and out.rstrip().endswith("ok")


def test_llm_check_without_a_key(monkeypatch, capsys):
    from desk.__main__ import cmd_llm_check
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert cmd_llm_check() == 2 and "GEMINI_API_KEY" in capsys.readouterr().err
