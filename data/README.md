# data/
One folder per dataset. `mock/` is synthetic; put the official dataset in e.g. `data/official/`
and run `python -m desk run --data official` (adapt `desk/data/loader.py` if its format differs).

| File | Columns |
|---|---|
| companies.csv | company_id, sector, size |
| prices.csv | date, company_id, close, volume |
| index.csv | date, close |
| earnings.csv | company_id, quarter, announce_date, eps |
| macro_events.csv | date, event, rate_change_bps, expected_bps, doc_id |
| documents.jsonl | doc_id, date, kind, source, source_type, title, text, company_id, author |

`kind`: results, transcript, filing, news, social, macro. `source_type`: exchange_filing,
company_release, regulator, wire, rss, social. `mock_future/` is the sealed period, used only by
`scripts/score_sealed.py`.
