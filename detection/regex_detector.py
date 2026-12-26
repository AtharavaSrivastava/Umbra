"""Rule-based detection using regular expressions.

The patterns are deliberately conservative (few false positives) and
therefore NOT exhaustive: they will miss many real secrets and identifiers.
"""
import re
from dataclasses import dataclass
from typing import Callable, Optional


@dataclass(frozen=True)
class Rule:
    type: str
    pattern: re.Pattern
    # Named groups holding the value to report (first one that matched).
    # Empty tuple = report the whole match.
    groups: tuple = ()
    # Optional extra check on the value (e.g. Luhn for card numbers).
    validator: Optional[Callable[[str], bool]] = None


def _luhn_ok(value: str) -> bool:
    """Luhn checksum: filters out most random digit runs that are not cards."""
    digits = [int(c) for c in value if c.isdigit()]
    if not 13 <= len(digits) <= 19 or len(set(digits)) == 1:
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def _has_digit(value: str) -> bool:
    """Secret-looking values usually contain a digit; plain long words don't."""
    return any(c.isdigit() for c in value)


_I = re.IGNORECASE
_OCTET = r"(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)"
_URL_END = r"[^\s<>\"'.,;:!?)\]]"  # a URL should not end in punctuation

# ORDER MATTERS: earlier rules win when two matches overlap
# (e.g. the e-mail inside a connection string is not reported separately).
RULES = [
    Rule("CONNECTION_STRING", re.compile(
        r"\b(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|rediss?|amqps?|"
        r"mssql|sqlserver|oracle|jdbc:[a-z]+)://[^\s\"'<>]*" + _URL_END, _I)),

    Rule("URL", re.compile(
        r"\b(?:https?://|www\.)[^\s<>\"']*" + _URL_END, _I)),

    Rule("EMAIL", re.compile(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")),

    # Known token formats: OpenAI-style sk-, AWS access key id, GitHub tokens,
    # Slack tokens, Google API keys, JWTs.
    Rule("API_KEY", re.compile(
        r"\b(?:sk-[A-Za-z0-9_\-]{20,}|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36,}|"
        r"xox[abprs]-[A-Za-z0-9\-]{10,}|AIza[0-9A-Za-z_\-]{35}|"
        r"eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,})")),

    # key = "value" style assignments with a long, secret-looking value.
    Rule("API_KEY", re.compile(
        r"(?:api[_-]?key|secret[_-]?key|access[_-]?key|access[_-]?token|"
        r"auth[_-]?token|client[_-]?secret|token|secret)[\"']?[ \t]*[:=][ \t]*"
        r"[\"']?(?P<v>[A-Za-z0-9_\-./+=]{16,})[\"']?", _I),
        groups=("v",), validator=_has_digit),

    # password = "value"  /  password: value  (also JSON-ish "password": "x")
    Rule("PASSWORD", re.compile(
        r"(?<![A-Za-z])(?:password|passwd|pwd)[\"']?[ \t]*[:=][ \t]*"
        r"(?:(?P<q>[\"'])(?P<v>.+?)(?P=q)|(?P<u>[^\s\"',;]+))", _I),
        groups=("v", "u")),

    # 13-19 digits (plain, or grouped 4-4-4-4 / Amex 4-6-5), Luhn-checked.
    Rule("CREDIT_CARD", re.compile(
        r"(?<![\d-])(?:\d{4}(?:[ -]\d{4}){3}(?:[ -]\d{1,3})?|"
        r"\d{4}[ -]\d{6}[ -]\d{5}|\d{13,19})(?!\d)"),
        validator=_luhn_ok),

    Rule("IPV4", re.compile(
        rf"(?<![\d.])(?:{_OCTET}\.){{3}}{_OCTET}(?!\d|\.\d)")),

    # Indian mobile numbers, international (+CC ...) and US-style numbers.
    Rule("PHONE", re.compile(
        r"(?<![\d.])(?:\+91[ \-]?|0)?[6-9]\d{4}[ \-]?\d{5}(?!\d)")),
    Rule("PHONE", re.compile(
        r"(?<![\w.])\+(?!91)\d{1,3}[ \-]?\(?\d{1,4}\)?(?:[ \-]?\d{2,4}){2,3}(?!\d)")),
    Rule("PHONE", re.compile(
        r"(?<![\d.\-])(?:\(\d{3}\) ?|\d{3}[-. ])\d{3}[-. ]\d{4}(?!\d)")),
]


class RegexDetector:
    """Runs every rule over the text and returns findings as dicts."""

    def detect(self, text: str) -> list[dict]:
        candidates = []  # (rule_priority, start, end, type, value)
        for priority, rule in enumerate(RULES):
            for match in rule.pattern.finditer(text):
                span = self._value_span(match, rule.groups)
                if span is None:
                    continue
                start, end = span
                value = text[start:end]
                if rule.validator and not rule.validator(value):
                    continue
                candidates.append((priority, start, end, rule.type, value))

        # Resolve overlaps: best (earliest) rule wins; among matches from the
        # same rule, the longer one wins. Anything overlapping a kept match
        # is discarded.
        kept = []
        for cand in sorted(candidates, key=lambda c: (c[0], -(c[2] - c[1]), c[1])):
            if any(cand[1] < k[2] and k[1] < cand[2] for k in kept):
                continue
            kept.append(cand)

        kept.sort(key=lambda c: (c[1], c[2]))
        return [
            {"type": t, "value": v, "start": s, "end": e, "source": "regex"}
            for _, s, e, t, v in kept
        ]

    @staticmethod
    def _value_span(match: re.Match, groups: tuple):
        if not groups:
            return match.start(), match.end()
        for name in groups:
            if match.start(name) != -1:  # this group took part in the match
                return match.start(name), match.end(name)
        return None
