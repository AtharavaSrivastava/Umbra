"""Local Named Entity Recognition with spaCy's en_core_web_sm model.

Runs entirely on this machine: spaCy loads the model from disk and never
contacts a server. spaCy does not give per-entity confidence scores, so none
are reported.
"""
MODEL_NAME = "en_core_web_sm"
ENTITY_LABELS = {"PERSON", "ORG", "GPE", "LOC", "DATE", "FAC"}
CHUNK_SIZE = 100_000  # characters; keeps us far below spaCy's 1,000,000 limit

MODEL_MISSING_MESSAGE = (
    f"spaCy model '{MODEL_NAME}' is not installed.\n\n"
    "Install it with:\n\n"
    f"python -m spacy download {MODEL_NAME}"
)
SPACY_MISSING_MESSAGE = (
    "spaCy is not installed.\n\n"
    "Install the project requirements with:\n\n"
    "pip install -r requirements.txt\n"
    f"python -m spacy download {MODEL_NAME}"
)


class NERUnavailableError(Exception):
    """spaCy or its model is missing. The message is safe to show to users."""


def _chunks(text: str, size: int = CHUNK_SIZE):
    """Yield (offset, chunk). Splits at line breaks where possible so an
    entity is unlikely to be cut in half; offsets keep positions exact."""
    pos = 0
    while pos < len(text):
        end = min(pos + size, len(text))
        if end < len(text):
            newline = text.rfind("\n", pos, end)
            if newline > pos:
                end = newline + 1
        yield pos, text[pos:end]
        pos = end


class NERDetector:
    def __init__(self, model_name: str = MODEL_NAME):
        self.model_name = model_name
        self._nlp = None  # loaded lazily: loading takes about a second

    def _load(self):
        if self._nlp is None:
            try:
                import spacy
            except ImportError as exc:
                raise NERUnavailableError(SPACY_MISSING_MESSAGE) from exc
            try:
                self._nlp = spacy.load(self.model_name)
            except OSError as exc:  # spaCy raises OSError for a missing model
                raise NERUnavailableError(MODEL_MISSING_MESSAGE) from exc
        return self._nlp

    def detect(self, text: str) -> list[dict]:
        nlp = self._load()
        findings = []
        for offset, chunk in _chunks(text):
            for ent in nlp(chunk).ents:
                if ent.label_ in ENTITY_LABELS:
                    findings.append({
                        "type": ent.label_,
                        "value": ent.text,
                        "start": offset + ent.start_char,
                        "end": offset + ent.end_char,
                        "source": "ner",
                    })
        return findings
