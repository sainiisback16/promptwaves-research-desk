# desk/agents/
Purpose:  LLM work that code cannot do: pick key sentences from filings, argue bull/bear/skeptic.
In / Out: screened documents + quant row -> facts; fact sheet -> Verdict (points with fact IDs, p_final)
Rules:    `llm.py` is the only network code; offline fallback for every call; JSON only; documents are
          wrapped as untrusted data. The debate never sets the probability: the judge may add at most
          +/-0.05, from recent official/verified events only, each cited. Fact IDs not on the sheet are dropped.
Safety:   Providers are injectable (`GeminiProvider`, `FakeProvider`); HTTPS only, timeout, retries, call
          budget (`DESK_LLM_MAX_CALLS`); replies must be JSON objects under the size limit; agent claims are
          scanned for injections. The API key never appears in errors, logs or the cache.
Scores:   Req 01 researches, Req 02 debates
Tests:    `tests/test_llm.py`, `tests/test_research_debate.py`
