from detection.regex_detector import RegexDetector


def types(findings):
    return {f["type"] for f in findings}


def test_email_detection():
    findings = RegexDetector().detect("Contact me at rahul.sharma@example.com please.")
    assert any(f["type"] == "EMAIL" and f["value"] == "rahul.sharma@example.com"
               for f in findings)


def test_phone_detection():
    findings = RegexDetector().detect("My phone number is 9876543210.")
    assert any(f["type"] == "PHONE" and f["value"] == "9876543210" for f in findings)


def test_ipv4_detection():
    findings = RegexDetector().detect("The server is running at 192.168.1.10.")
    assert any(f["type"] == "IPV4" and f["value"] == "192.168.1.10" for f in findings)


def test_ipv4_ignores_invalid_octets():
    # 999 is not a valid octet, so this should NOT be flagged as an IPv4.
    findings = RegexDetector().detect("Not an IP: 999.999.999.999")
    assert "IPV4" not in types(findings)


def test_url_detection():
    findings = RegexDetector().detect("Visit https://example.com/docs for more info.")
    assert any(f["type"] == "URL" and f["value"] == "https://example.com/docs"
               for f in findings)


def test_api_key_like_detection():
    findings = RegexDetector().detect('API_KEY="example-secret-value-123456"')
    assert any(f["type"] == "API_KEY" and f["value"] == "example-secret-value-123456"
               for f in findings)


def test_api_key_known_format():
    findings = RegexDetector().detect("token: sk-" + "a" * 32)
    assert any(f["type"] == "API_KEY" for f in findings)


def test_password_assignment_detection():
    findings = RegexDetector().detect('PASSWORD="example-password"')
    assert any(f["type"] == "PASSWORD" and f["value"] == "example-password"
               for f in findings)


def test_connection_string_detection():
    text = "DB_CONNECTION=postgres://demo_user:demo_pass@localhost:5432/demo_db"
    findings = RegexDetector().detect(text)
    assert any(
        f["type"] == "CONNECTION_STRING"
        and f["value"] == "postgres://demo_user:demo_pass@localhost:5432/demo_db"
        for f in findings
    )


def test_credit_card_like_detection():
    # 4111 1111 1111 1111 passes the Luhn check (standard test card number).
    findings = RegexDetector().detect("Card number: 4111 1111 1111 1111")
    assert any(f["type"] == "CREDIT_CARD" for f in findings)


def test_credit_card_rejects_non_luhn_numbers():
    findings = RegexDetector().detect("Reference number: 1234 5678 9012 3456")
    assert "CREDIT_CARD" not in types(findings)


def test_positions_match_original_text():
    text = "Email rahul.sharma@example.com is mine."
    for f in RegexDetector().detect(text):
        assert text[f["start"]:f["end"]] == f["value"]


def test_empty_input_returns_no_findings():
    assert RegexDetector().detect("") == []
    assert RegexDetector().detect("   \n  ") == []


def test_multiple_findings_in_one_text():
    text = (
        "My email is rahul.sharma@example.com. "
        "My phone number is 9876543210. "
        "The server is running at 192.168.1.10."
    )
    found = types(RegexDetector().detect(text))
    assert {"EMAIL", "PHONE", "IPV4"}.issubset(found)
