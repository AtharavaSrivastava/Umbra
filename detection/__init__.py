"""Detection layer: regex rules + local spaCy NER, merged by the engine."""
from .engine import DetectionEngine, merge_findings
from .ner_detector import NERDetector, NERUnavailableError
from .regex_detector import RegexDetector

__all__ = [
    "DetectionEngine", "merge_findings", "NERDetector",
    "NERUnavailableError", "RegexDetector",
]
