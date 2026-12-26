"""PrivacyGuard - A Local Sensitive Information Filter for Generative AI.

Terminal UI built with Textual. This file only wires screens together;
all extraction and detection logic lives in extractors/ and detection/.

Run with:  python tui.py
"""
from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, DataTable, Footer, Header, Label, Static, TextArea

from detection import DetectionEngine, NERUnavailableError
from extractors import ExtractionError, extract_text
from report import count_by_source, display_value, source_label

# The engine is created once and reused (loading the spaCy model is the
# slow part, so we don't want to pay that cost on every analysis).
_ENGINE = DetectionEngine()


# ----------------------------------------------------------------------
# Main menu
# ----------------------------------------------------------------------
class MainMenu(Screen):
    """The application's home screen."""

    BINDINGS = [("q", "quit", "Quit")]

    def compose(self) -> ComposeResult:
        yield Header()
        yield Container(
            Static(
                "╔══════════════════════════════════════════════════════╗\n"
                "║                  PRIVACYGUARD                        ║\n"
                "║     Local Sensitive Information Filter               ║\n"
                "╚══════════════════════════════════════════════════════╝",
                id="banner",
            ),
            Static("PROCESSING MODE: LOCAL", id="mode-indicator"),
            Static(
                "All extraction and detection happens on this machine.\n"
                "Nothing is sent to a server or cloud API.",
                id="mode-detail",
            ),
            Horizontal(
                Button("[1] Analyze Text", id="analyze-text", variant="primary"),
                Button("[2] Analyze File", id="analyze-file", variant="primary"),
                Button("[Q] Quit", id="quit", variant="error"),
                id="menu-buttons",
            ),
            id="menu",
        )
        yield Footer()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "analyze-text":
            self.app.push_screen(TextInputScreen())
        elif event.button.id == "analyze-file":
            self.app.push_screen(FileInputScreen())
        elif event.button.id == "quit":
            self.app.exit()

    def action_quit(self) -> None:
        self.app.exit()


# ----------------------------------------------------------------------
# Text analysis
# ----------------------------------------------------------------------
class TextInputScreen(Screen):
    """Lets the user type or paste text, then runs the detection engine."""

    BINDINGS = [("escape", "back", "Back")]

    def compose(self) -> ComposeResult:
        yield Header()
        yield Container(
            Label("Enter text to analyze:", id="instructions"),
            TextArea(
                "My name is Rahul Sharma.\n"
                "I live in Chennai.\n"
                "My email is rahul.sharma@example.com.\n"
                "My phone number is 9876543210.\n"
                "I work at Example Technologies.",
                id="text-input",
            ),
            Static("", id="status"),
            Horizontal(
                Button("Analyze", id="analyze", variant="primary"),
                Button("Back", id="back"),
                id="text-buttons",
            ),
            id="text-screen",
        )
        yield Footer()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "analyze":
            self._analyze()
        elif event.button.id == "back":
            self.action_back()

    def _analyze(self) -> None:
        status = self.query_one("#status", Static)
        text = self.query_one("#text-input", TextArea).text

        if not text.strip():
            status.update("[ERROR] Please enter some text before analyzing.")
            return

        status.update("Running detection...")
        try:
            findings = _ENGINE.analyze(text)
        except NERUnavailableError as exc:
            status.update("")
            self.app.push_screen(ErrorScreen(str(exc)))
            return

        self.app.push_screen(FindingsScreen(findings, text, source_label="entered text"))

    def action_back(self) -> None:
        self.app.pop_screen()


# ----------------------------------------------------------------------
# File analysis
# ----------------------------------------------------------------------
class FileInputScreen(Screen):
    """Lets the user enter a file path, extracts it, and runs detection."""

    BINDINGS = [("escape", "back", "Back")]

    def compose(self) -> ComposeResult:
        from textual.widgets import Input

        yield Header()
        yield Container(
            Label("Enter a local file path (TXT, PDF, DOCX, CSV, JSON, PNG, JPG):"),
            Input(placeholder="~/Documents/resume.pdf", id="path-input"),
            VerticalScroll(Static("", id="progress"), id="progress-box"),
            Horizontal(
                Button("Analyze", id="analyze", variant="primary"),
                Button("Back", id="back"),
                id="file-buttons",
            ),
            id="file-screen",
        )
        yield Footer()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "analyze":
            self._analyze()
        elif event.button.id == "back":
            self.action_back()

    def on_input_submitted(self, event) -> None:
        self._analyze()

    def _analyze(self) -> None:
        from textual.widgets import Input

        progress = self.query_one("#progress", Static)
        path = self.query_one("#path-input", Input).value

        lines = []

        def show(line: str) -> None:
            lines.append(line)
            progress.update("\n".join(lines))

        if not path.strip():
            show("[ERROR] Please enter a file path.")
            return

        # Step 1: locate + validate the file.
        try:
            from extractors import locate_file
            found_path = locate_file(path)
        except ExtractionError as exc:
            show(f"[ERROR] {exc}")
            return
        show(f"[OK] File found: {found_path}")

        # Step 2: extract text.
        try:
            text = extract_text(found_path)
        except ExtractionError as exc:
            show(f"[ERROR] {exc}")
            return
        show(f"[OK] Text extracted ({len(text)} characters)")

        # Step 3: run detection.
        try:
            findings = _ENGINE.analyze(text)
        except NERUnavailableError as exc:
            show("[ERROR] Detection could not complete (see next screen).")
            self.app.push_screen(ErrorScreen(str(exc)))
            return
        show("[OK] Detection complete")

        self.app.push_screen(
            FindingsScreen(findings, text, source_label=str(found_path))
        )

    def action_back(self) -> None:
        self.app.pop_screen()


# ----------------------------------------------------------------------
# Findings + extracted text
# ----------------------------------------------------------------------
class FindingsScreen(Screen):
    """Shows the findings table, with a toggle to view the extracted text."""

    BINDINGS = [
        ("1", "show_findings", "Findings"),
        ("2", "show_text", "Extracted Text"),
        ("3", "back", "Back"),
        ("escape", "back", "Back"),
    ]

    def __init__(self, findings: list[dict], text: str, source_label: str):
        super().__init__()
        self.findings = findings
        self.text = text
        self.source_label_text = source_label

    def compose(self) -> ComposeResult:
        yield Header()
        yield Container(
            Static(self._summary_line(), id="findings-summary"),
            DataTable(id="findings-table"),
            VerticalScroll(Static(self.text, id="extracted-text"), id="text-box"),
            Horizontal(
                Button("[1] View Findings", id="view-findings"),
                Button("[2] View Extracted Text", id="view-text"),
                Button("[3] Back", id="back"),
                id="findings-buttons",
            ),
            id="findings-screen",
        )
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#findings-table", DataTable)
        table.add_columns("TYPE", "DETECTED VALUE", "METHOD")
        for f in self.findings:
            table.add_row(f["type"], display_value(f["value"]), source_label(f))
        # Start on the findings view; hide the extracted-text panel.
        self.query_one("#text-box", VerticalScroll).display = False

    def _summary_line(self) -> str:
        regex_count, ner_count = count_by_source(self.findings)
        return (
            f"Total findings: {len(self.findings)}   "
            f"(Regex findings: {regex_count}, NER findings: {ner_count})\n"
            f"Source: {self.source_label_text}"
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "view-findings":
            self.action_show_findings()
        elif event.button.id == "view-text":
            self.action_show_text()
        elif event.button.id == "back":
            self.action_back()

    def action_show_findings(self) -> None:
        self.query_one("#findings-table", DataTable).display = True
        self.query_one("#findings-summary", Static).display = True
        self.query_one("#text-box", VerticalScroll).display = False

    def action_show_text(self) -> None:
        self.query_one("#findings-table", DataTable).display = False
        self.query_one("#findings-summary", Static).display = False
        self.query_one("#text-box", VerticalScroll).display = True

    def action_back(self) -> None:
        # Pop back to the main menu (skip past the text/file input screen too).
        while not isinstance(self.app.screen, MainMenu):
            self.app.pop_screen()


# ----------------------------------------------------------------------
# Generic error screen
# ----------------------------------------------------------------------
class ErrorScreen(Screen):
    """Displays a clean error message instead of a traceback."""

    BINDINGS = [("escape", "back", "Back")]

    def __init__(self, message: str):
        super().__init__()
        self.message = message

    def compose(self) -> ComposeResult:
        yield Header()
        yield Container(
            Static("[ERROR]", id="error-title"),
            Static(self.message, id="error-message"),
            Button("Back", id="back", variant="primary"),
            id="error-screen",
        )
        yield Footer()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "back":
            self.action_back()

    def action_back(self) -> None:
        self.app.pop_screen()


# ----------------------------------------------------------------------
# App
# ----------------------------------------------------------------------
class PrivacyGuardApp(App):
    """PrivacyGuard: a local sensitive information filter for generative AI."""

    CSS_PATH = "tui.css"
    TITLE = "PrivacyGuard"

    def on_mount(self) -> None:
        self.push_screen(MainMenu())


if __name__ == "__main__":
    PrivacyGuardApp().run()
