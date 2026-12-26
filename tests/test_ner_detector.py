import pytest

from detection.ner_detector import NERDetector, NERUnavailableError


def _spacy_available():
    try:
        import spacy  # noqa: F401
        spacy.load("en_core_web_sm")
        return True
    except Exception:
        return False


NER_READY = _spacy_available()
SKIP_REASON = "spaCy or the en_core_web_sm model is not installed in this environment"


@pytest.mark.skipif(not NER_READY, reason=SKIP_REASON)
def test_person_ner():
    findings = NERDetector().detect("My name is Rahul Sharma.")
    assert any(f["type"] == "PERSON" for f in findings)


@pytest.mark.skipif(not NER_READY, reason=SKIP_REASON)
def test_org_ner():
    findings = NERDetector().detect("I work at Example Technologies.")
    assert any(f["type"] == "ORG" for f in findings)


@pytest.mark.skipif(not NER_READY, reason=SKIP_REASON)
def test_positions_match_original_text():
    text = "Rahul Sharma lives in Chennai."
    for f in NERDetector().detect(text):
        assert text[f["start"]:f["end"]] == f["value"]


@pytest.mark.skipif(not NER_READY, reason=SKIP_REASON)
def test_empty_input_returns_no_findings():
    assert NERDetector().detect("") == []


def test_missing_model_raises_clean_error(monkeypatch):
    """Simulate a missing model without requiring spaCy to be absent."""
    pytest.importorskip("spacy")
    import spacy

    def fake_load(name):
        raise OSError("model not found")

    monkeypatch.setattr(spacy, "load", fake_load)
    with pytest.raises(NERUnavailableError):
        NERDetector().detect("some text")
