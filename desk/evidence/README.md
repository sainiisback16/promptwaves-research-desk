# desk/evidence/
Purpose:  Numbered, verifiable facts. A fact is a passage copied verbatim from a document.
In / Out: Document + passage -> `Fact(fact_id, doc_id, passage, stance)`, or None if not verbatim
Rules:    `verifier.verify_quote` must pass before a fact exists. Agents cite fact IDs, never free text.
          Quant numbers are stored as `computed` facts pointing at the table they came from.
Scores:   Req 04 cites everything · Citation faithfulness (20%)
Tests:    `tests/test_verifier.py`
