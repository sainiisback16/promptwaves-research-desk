"""Claim-support checker (desk/evidence/support.py): each failure mode it exists to catch."""
import pytest

from desk.evidence.support import check, numbers

PASSAGE = "A12 reported quarterly revenue of Rs 1,240.5 crore, up 12 per cent, and raised its guidance."


@pytest.mark.parametrize("claim", [
    PASSAGE,
    "According to the filing, A12 reported quarterly revenue of Rs 1,240.5 crore.",
    "A12 posted quarter's sales of Rs 1240.5 crore.",            # reworded but numerically anchored
    "A12 raised its guidance.",
])
def test_supported_claims_pass(claim):
    assert check(claim, [PASSAGE]).supported


@pytest.mark.parametrize("claim,reason", [
    ("A12 reported quarterly revenue of Rs 1,340.5 crore.", "number"),
    ("A21 reported quarterly revenue of Rs 1,240.5 crore.", "A21"),
    ("A12 cut its guidance.", "tone"),
    ("Management announced a large share buyback programme.", "words"),
])
def test_unsupported_claims_fail_with_a_reason(claim, reason):
    res = check(claim, [PASSAGE])
    assert not res.supported and reason in res.reason


def test_numbers_ignore_company_ids_and_keep_signs():
    assert numbers("A07 rose 1,200.5 and fell -3") == [1200.5, -3.0]


def test_real_tickers_are_checked_once_registered():
    from desk.evidence import support
    support.set_company_ids(["RELIANCE", "TCS", "M-M"])
    try:
        ok = support.check("TCS won a large order.", ["TCS said it won a large order from a bank."])
        wrong = support.check("RELIANCE won a large order.", ["TCS said it won a large order from a bank."])
        assert ok.supported and not wrong.supported and "RELIANCE" in wrong.reason
        assert support.check("EPS rose this quarter.", ["EPS rose this quarter for the bank."]).supported
    finally:
        support.set_company_ids([])


def test_news_must_name_the_company_to_move_a_forecast():
    """A market wrap tagged to a stock by the news feed is not news about that stock."""
    from desk.evidence import support as S
    S.set_company_names({"INFY": "Infosys", "ASIANPAINT": "Asian Paints", "TMPV": "Tata Motors Passenger Vehicles",
                         "TATASTEEL": "Tata Steel", "LT": "Larsen & Toubro"})
    try:
        assert S.mentions_company("Infosys wins a $1 billion deal", "INFY")
        assert not S.mentions_company("Asian equities traded in the US decline", "INFY")
        assert not S.mentions_company("Asian equities traded in the US decline", "ASIANPAINT")
        assert S.mentions_company("Tata Motors launches a new EV", "TMPV")
        assert not S.mentions_company("Tata group stocks fell", "TATASTEEL")
        assert not S.mentions_company("Ltd firms reported results", "LT")
        assert S.mentions_company("anything", "UNREGISTERED")       # no names known: never filter
    finally:
        S.set_company_names({})
