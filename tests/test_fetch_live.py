"""The live-data adapter's pure parts: RSS parsing, company matching, publisher allowlist, RBI table."""
import pytest

pytest.importorskip("defusedxml")
from scripts import fetch_live as F  # noqa: E402

NAMES = {"INFY": "Infosys", "TCS": "Tata Consultancy Services", "WIPRO": "Wipro", "HDFCBANK": "HDFC Bank"}
RSS = """<?xml version="1.0"?><rss version="2.0"><channel>
<item><title>Infosys wins $1.5 billion deal from a European bank</title>
  <description><![CDATA[<p>The IT major said the deal runs for seven years.</p>]]></description>
  <link>https://economictimes.indiatimes.com/a1.cms</link><pubDate>Wed, 09 Dec 2026 10:15:00 +0530</pubDate></item>
<item><title>Sensex, Nifty end higher; Infosys, TCS, Wipro and HDFC Bank lead</title>
  <link>https://economictimes.indiatimes.com/a2.cms</link><pubDate>Wed, 09 Dec 2026 16:00:00 +0530</pubDate></item>
<item><title>Gold prices steady ahead of US data</title>
  <link>https://economictimes.indiatimes.com/a3.cms</link><pubDate>Wed, 09 Dec 2026 11:00:00 +0530</pubDate></item>
<item><title>No date item about Wipro</title><link>https://x.example/a4</link></item>
</channel></rss>"""


def test_rss_items_are_matched_to_the_companies_they_name():
    from desk.evidence import support
    try:
        docs = F.parse_rss(RSS, "The Economic Times", NAMES)
    finally:
        support.set_company_names({})
    assert [d["company_id"] for d in docs] == ["INFY"]           # wrap (4 names), no-company and undated items skipped
    d = docs[0]
    assert d["source"] == "The Economic Times" and d["source_type"] == "wire"
    assert d["date"] == "2026-12-09T04:45:00" and d["url"].startswith("https://")
    assert "<p>" not in d["text"] and "seven years" in d["text"]


def test_rss_parser_refuses_entity_expansion_attacks():
    bomb = ('<?xml version="1.0"?><!DOCTYPE r [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;">]>'
            "<rss><channel><item><title>&b;</title></item></channel></rss>")
    with pytest.raises(Exception):  # noqa: B017  defusedxml raises EntitiesForbidden
        F.parse_rss(bomb, "x", NAMES)


def test_only_established_newsrooms_are_kept_and_every_rbi_row_is_sourced():
    assert "reuters" in F.TRUSTED_PUBLISHERS and "moneycontrol" in F.TRUSTED_PUBLISHERS
    assert not {"gurufocus.com", "simply wall st.", "zacks", "marketbeat"} & F.TRUSTED_PUBLISHERS
    days = [r[0] for r in F.RBI_DECISIONS]
    assert days == sorted(days) and len(days) == len(set(days)) == 18
    for day, change, expected, repo, url, expectation in F.RBI_DECISIONS:
        assert url.startswith("https://") and "rbi" in url, day     # decision: official RBI source
        assert expectation.strip(), day                               # expectation: says where it came from
    surprises = [r[0] for r in F.RBI_DECISIONS if r[1] != r[2]]
    assert surprises == ["2025-06-06", "2026-12-04"]
