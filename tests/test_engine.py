from detection.engine import DetectionEngine, merge_findings


def test_empty_input_returns_no_findings():
    assert DetectionEngine(use_ner=False).analyze("") == []
    assert DetectionEngine(use_ner=False).analyze("   ") == []


def test_multiple_findings_regex_only_engine():
    text = "My email is rahul.sharma@example.com. My phone number is 9876543210."
    findings = DetectionEngine(use_ner=False).analyze(text)
    types = {f["type"] for f in findings}
    assert {"EMAIL", "PHONE"}.issubset(types)


def test_engine_output_is_sorted_by_position():
    text = "Phone 9876543210, then email rahul.sharma@example.com."
    findings = DetectionEngine(use_ner=False).analyze(text)
    starts = [f["start"] for f in findings]
    assert starts == sorted(starts)


def test_merge_removes_exact_duplicates():
    a = [{"type": "PERSON", "value": "Rahul", "start": 0, "end": 5, "source": "regex"}]
    b = [{"type": "PERSON", "value": "Rahul", "start": 0, "end": 5, "source": "ner"}]
    merged = merge_findings(a, b)
    assert len(merged) == 1


def test_merge_drops_ner_entity_inside_regex_span():
    # NER might tag "example.com" as ORG inside an e-mail regex already found.
    regex_findings = [{"type": "EMAIL", "value": "a@example.com",
                        "start": 0, "end": 13, "source": "regex"}]
    ner_findings = [{"type": "ORG", "value": "example.com",
                      "start": 2, "end": 13, "source": "ner"}]
    merged = merge_findings(regex_findings, ner_findings)
    assert merged == regex_findings


def test_merge_keeps_distinct_findings():
    regex_findings = [{"type": "EMAIL", "value": "a@example.com",
                        "start": 0, "end": 13, "source": "regex"}]
    ner_findings = [{"type": "PERSON", "value": "Rahul Sharma",
                      "start": 20, "end": 32, "source": "ner"}]
    merged = merge_findings(regex_findings, ner_findings)
    assert len(merged) == 2
