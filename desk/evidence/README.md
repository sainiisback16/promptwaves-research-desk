# desk/evidence/
Purpose:  Numbered, verifiable facts. A fact is a passage copied verbatim from a document.
In / Out: Document + passage -> `Fact(fact_id, doc_id, passage, stance)`, or None if not verbatim
Rules:    `verifier.verify_quote` must pass before a fact exists. Agents cite fact IDs, never free text.
          Quant numbers are stored as `computed` facts pointing at the table they came from.
          `support.check` then tests each agent claim against the passages it cites (numbers, company
          IDs, tone, wording); unsupported claims are dropped from the debate and listed in the report.
Scores:   Req 04 cites everything · Citation faithfulness (20%)
Bench:    `python -m bench --only citations` (adversarial cases labelled by construction)
Tests:    `tests/test_verifier.py`, `tests/test_support.py`
