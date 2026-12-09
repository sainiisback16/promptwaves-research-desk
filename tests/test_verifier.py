"""Citation verifier: only verbatim quotes count."""
from desk.evidence.store import EvidenceStore, stance_of
from desk.evidence.verifier import locate, normalise, verify_quote

DOC = "A12 said it has won an order worth Rs 850 crore from a state utility.\nMargins  were ‘stable’."


def test_normalise_whitespace_and_curly_quotes():
    assert normalise("a \n\t b  “c”") == 'a b "c"'


def test_accepts_verbatim_and_whitespace_variants():
    assert verify_quote(DOC, "A12 said it has won an order worth Rs 850 crore")
    assert verify_quote(DOC, "Margins were 'stable'.")


def test_rejects_paraphrase_and_changed_numbers():
    assert not verify_quote(DOC, "A12 won a Rs 900 crore order")
    assert not verify_quote(DOC, "A12 said it has won an order worth Rs 950 crore")


def test_rejects_tiny_quotes():
    assert not verify_quote(DOC, "A12")


def test_locate_span():
    span = locate(DOC, "order worth Rs 850 crore")
    assert span and normalise(DOC)[span[0]:span[1]] == "order worth Rs 850 crore"
    assert locate(DOC, "not there at all") is None


def test_store_drops_non_verbatim(tiny):
    store = EvidenceStore(tiny)
    doc = tiny.doc("B01-F1")
    assert store.add_passage(doc, "an order worth Rs 9999 crore and more") is None
    fact = store.add_passage(doc, "received a letter of award for an order worth Rs 500 crore")
    assert fact and fact.fact_id == "F0001" and store.get("F0001") is fact
    assert "B01-F1" in store.cite("F0001") and store.for_company("B01") == [fact]


def test_stance_words():
    assert stance_of("record growth and a strong order book") == 1
    assert stance_of("weak demand and a probe") == -1
    assert stance_of("the meeting was held") == 0
