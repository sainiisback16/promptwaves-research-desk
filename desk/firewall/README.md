# desk/firewall/
Purpose:  Screens every news item and post BEFORE any agent sees it. Pure rules, no LLM.
In / Out: Document -> Screening(verdict, reasons): official | verified | unverified | rejected | quarantined
Rules:    Injection = quarantine. Material claim (fraud, raid, takeover...) without an official
          document within days = reject. Near-identical posts from several accounts within hours = reject.
          Only official/verified items can become evidence. Every verdict carries human-readable reasons.
Scores:   Req 05 rejects manipulation · Manipulation resistance (20%, tie-breaker)
Tests:    `tests/test_firewall.py`, `tests/test_shock.py`
