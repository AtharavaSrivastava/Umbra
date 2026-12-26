# PrivacyGuard

**A Local Sensitive Information Filter for Generative AI**

## Purpose

PrivacyGuard is a terminal application that scans text — typed directly or
extracted from a local file — for information that might be sensitive to
share with a generative AI tool (names, emails, phone numbers, IP addresses,
URLs, API keys, passwords, connection strings, card-like numbers, and other
named entities). It shows you what it finds so you can decide what to redact
before pasting something into a chatbot.

**Everything runs on your machine.** There are no network calls, no cloud
APIs, and no telemetry. Text extraction uses local libraries; entity
recognition uses a local spaCy model; OCR uses a local Tesseract install.

## Architecture

```
User Input (typed text or a file)
        │
        ▼
Input Processing  →  extractors/   (per-format text extraction)
        │
        ▼
Detection Engine   →  detection/   (regex rules + local spaCy NER, merged)
        │
        ▼
    Findings       →  tui.py       (Textual screens display the results)
```

The three layers are independent Python packages:

- **`extractors/`** — one module per file type, each exposing a function
  that takes a path and returns extracted text (or raises `ExtractionError`
  with a message meant to be shown to the user).
- **`detection/`** — `RegexDetector`, `NERDetector`, and `DetectionEngine`,
  which runs both and merges their findings. This code has no dependency on
  the terminal UI, so it can be tested and reused on its own.
- **`tui.py`** — Textual screens (`MainMenu`, `TextInputScreen`,
  `FileInputScreen`, `FindingsScreen`, `ErrorScreen`) that call into the two
  layers above and display the results. No extraction or detection logic
  lives here.

```
privacyguard/
├── tui.py                  # Textual app (screens/UI only)
├── tui.css                 # Textual styling
├── report.py                # small display-formatting helpers (used by tui.py)
├── requirements.txt
├── README.md
├── sample_data/             # fictional example inputs, one per format
├── extractors/
│   ├── __init__.py          # extract_text(): dispatches by file extension
│   ├── errors.py             # ExtractionError
│   ├── text.py / pdf.py / docx.py / csv.py / json_parser.py / image.py
├── detection/
│   ├── __init__.py
│   ├── regex_detector.py     # rule-based detection
│   ├── ner_detector.py       # local spaCy NER
│   └── engine.py             # DetectionEngine, merge_findings
└── tests/
    ├── test_regex_detector.py
    ├── test_ner_detector.py
    ├── test_engine.py
    └── make_fixtures.py      # builds the PDF/DOCX/PNG sample files
```

## Supported input formats

| Format | Library used |
|---|---|
| Typed / pasted text | — |
| `.txt` | built-in file reading |
| `.pdf` | pdfplumber (text-based PDFs; scanned PDFs are not OCR'd) |
| `.docx` | python-docx (paragraphs, tables, headers/footers) |
| `.csv` | pandas |
| `.json` | built-in `json` (recursively walks all string/number values) |
| `.png`, `.jpg`, `.jpeg` | Pillow + pytesseract (local Tesseract OCR) |

## Detection methods

**1. Rule-based (regex) detection** — `detection/regex_detector.py`
Conservative, deterministic patterns for: email addresses, phone numbers
(Indian mobile, international, US-style), IPv4 addresses, URLs, known
API-key/token formats plus generic `key = "value"` assignments, password
assignments, database connection strings, and credit/debit-card-like number
sequences (validated with a Luhn checksum to cut down on false positives).

These patterns are **not exhaustive**. They will miss secrets, tokens, or
identifiers that don't match a known shape, and they are not a substitute
for a real secret-scanning tool.

**2. Local NER detection** — `detection/ner_detector.py`
Uses spaCy's local `en_core_web_sm` model to tag `PERSON`, `ORG`, `GPE`,
`LOC`, `DATE`, and `FAC` entities. spaCy does not provide confidence scores,
so none are shown or invented.

**Merging** — `detection/engine.py`
`DetectionEngine.analyze(text)` runs both detectors and merges the results:
exact duplicate spans are shown once, and an NER entity that falls entirely
inside a regex match (e.g. a domain name tagged `ORG` inside an already
detected e-mail address) is dropped in favor of the more specific regex
finding.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### Tesseract OCR (required for PNG/JPG analysis)

- **Arch Linux:** `sudo pacman -S tesseract tesseract-data-eng`
- **Debian/Ubuntu:** `sudo apt install tesseract-ocr`
- **macOS (Homebrew):** `brew install tesseract`
- **Windows:** install from the [UB-Mannheim Tesseract build](https://github.com/UB-Mannheim/tesseract/wiki) and ensure `tesseract.exe` is on your `PATH`.

If Tesseract is missing, PrivacyGuard shows an in-app error with these
instructions rather than crashing — text/PDF/DOCX/CSV/JSON analysis all work
fine without it.

## How to run

```bash
python tui.py
```

From the main menu:

- **[1] Analyze Text** — type or paste text, then choose **Analyze**.
- **[2] Analyze File** — enter a path (e.g. `~/Documents/resume.pdf`),
  then choose **Analyze**. Progress is shown as each step succeeds:
  `[OK] File found` → `[OK] Text extracted` → `[OK] Detection complete`.
- On the findings screen: **[1] View Findings**, **[2] View Extracted Text**,
  **[3] Back**. `Esc` also goes back on any screen.

## Example usage

Using the bundled sample (`sample_data/sample_text.txt`):

```
My name is Rahul Sharma.
I live in Chennai.
My email is rahul.sharma@example.com.
My phone number is 9876543210.
I work at Example Technologies.
The server is running at 192.168.1.10.
```

produces findings such as:

```
TYPE       DETECTED VALUE                  METHOD
--------------------------------------------------------
PERSON     Rahul Sharma                   NER
GPE        Chennai                        NER
EMAIL      rahul.sharma@example.com       Regex
PHONE      9876543210                     Regex
ORG        Example Technologies           NER
IPV4       192.168.1.10                   Regex
```

`sample_data/sample_config.txt` demonstrates the credential-pattern rules
(`API_KEY`, `PASSWORD`, `DB_CONNECTION`) using clearly fake values.
`sample_data/sample.csv` and `sample_data/sample.json` are ready-made inputs
for **Analyze File**. Run `python -m tests.make_fixtures` to (re)generate
`sample.pdf`, `sample.docx`, and `sample.png` from the same fictional lines.

## Testing

```bash
pytest tests/
```

Covers: email, phone, IPv4, URL, API-key-like, password-assignment, and
connection-string regex detection; PERSON/ORG NER; multiple findings in one
text; duplicate-finding removal; and empty input. The NER tests are skipped
automatically (not failed) if spaCy or the `en_core_web_sm` model isn't
installed, with a message saying so.

## Known limitations

- The regex rules are deliberately conservative; they will **not** catch
  every possible secret, credential, or identifier — only ones matching a
  recognized shape (a labeled `password =`, a known token prefix, a
  connection-string scheme, etc.).
- Card-number detection uses a Luhn checksum to reduce false positives, which
  also means it can miss malformed or non-standard card-like numbers.
- Phone-number patterns are tuned for Indian mobile numbers, common
  international `+CC ...` formats, and US-style numbers; other national
  formats may be missed or partially matched.
- PDF extraction only handles text-based PDFs; scanned/image-only PDFs
  extract no text (OCR is only applied to PNG/JPG images, not to PDF pages).
- OCR quality depends entirely on Tesseract and the input image — low
  resolution, unusual fonts, or noisy backgrounds will reduce accuracy (in
  testing, Tesseract occasionally misread a capital "I" as "|", for example).
- spaCy's `en_core_web_sm` is a small, general-purpose English model. It can
  miss entities, mislabel them, or not recognize non-English text.
- Regex and NER findings are merged by simple span rules (drop exact
  duplicates; drop an NER span fully inside a regex span) — it is not a
  general conflict-resolution system for every possible overlap.
- This is a detection/awareness tool, not a redaction or DLP (data-loss
  prevention) product: it flags text but does not remove, block, or encrypt
  it.
