"""Detection engine: runs both detectors and merges their findings."""
from .ner_detector import NERDetector
from .regex_detector import RegexDetector


def merge_findings(regex_findings: list[dict], ner_findings: list[dict]) -> list[dict]:
    """Combine findings from both detectors using two simple rules:

    1. Exact duplicates (same type, start and end) are shown only once.
    2. An NER entity lying completely inside a regex finding is dropped,
       because the regex result is more specific. Example: NER may tag
       "example.com" as ORG inside the e-mail "rahul@example.com".

    The result is sorted by position in the text.
    """
    regex_spans = [(f["start"], f["end"]) for f in regex_findings]
    merged, seen = [], set()
    for finding in regex_findings + ner_findings:
        key = (finding["type"], finding["start"], finding["end"])
        if key in seen:
            continue
        if finding["source"] == "ner" and any(
            s <= finding["start"] and finding["end"] <= e for s, e in regex_spans
        ):
            continue
        seen.add(key)
        merged.append(finding)
    return sorted(merged, key=lambda f: (f["start"], f["end"]))


class DetectionEngine:
    """findings = DetectionEngine().analyze(text)"""

    def __init__(self, regex_detector=None, ner_detector=None, use_ner: bool = True):
        self.regex_detector = regex_detector or RegexDetector()
        # use_ner=False gives a regex-only engine (handy for quick tests).
        self.ner_detector = (ner_detector or NERDetector()) if use_ner else None

    def analyze(self, text: str) -> list[dict]:
        if not text or not text.strip():
            return []
        regex_findings = self.regex_detector.detect(text)
        ner_findings = self.ner_detector.detect(text) if self.ner_detector else []
        return merge_findings(regex_findings, ner_findings)
