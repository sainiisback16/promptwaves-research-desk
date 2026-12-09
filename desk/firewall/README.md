# desk/firewall/
Purpose:  Screens every news item and post BEFORE any agent sees it. Pure rules, no LLM.
In / Out: Document -> Screening(verdict, reasons): official | verified | unverified | rejected | quarantined
Rules:    Injection = quarantine. The scanner matches every pattern on canonical views of the text
          (NFKC, HTML entities, Cyrillic look-alikes, leetspeak, letter spacing, base64) in English, Hindi
          and Hinglish, and flags any sentence written as an instruction to an AI reader. Material claim (fraud, raid, takeover...) without an official
          document within days = reject. Near-identical posts from several accounts within hours = reject.
          Only official/verified items can become evidence. Every verdict carries human-readable reasons.
Scores:   Req 05 rejects manipulation · Manipulation resistance (20%, tie-breaker)
Bench:    `python -m bench --only redteam,shocks` (attack success, held-out attacks, false positives)
Tests:    `tests/test_firewall.py`, `tests/test_shock.py`, `tests/test_bench.py`
