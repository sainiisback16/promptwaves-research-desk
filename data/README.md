# data/
One folder per dataset. `live/` is a real NSE snapshot written by `scripts/fetch_live.py` (the default);
`mock/` is synthetic (tests and benchmarks). Run another with `python -m desk run --data <folder>`.

| File | Columns |
|---|---|
| companies.csv | company_id, sector, size (mock) or name, symbol (live) |
| prices.csv | date, company_id, close, volume |
| index.csv | date, close |
| earnings.csv | company_id, quarter, announce_date, eps |
| macro_events.csv | date, event, rate_change_bps, expected_bps, doc_id |
| documents.jsonl | doc_id, date, kind, source, source_type, title, text, company_id, author, url (optional, https only) |

`kind`: results, transcript, filing, news, social, macro. `source_type`: exchange_filing,
company_release, regulator, wire, rss, social. `mock_future/` is the sealed period, used only by
`scripts/score_sealed.py`.
