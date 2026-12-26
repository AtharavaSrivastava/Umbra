"""Builds small PDF / DOCX / PNG fixtures containing ONLY fictional data.

Used by test_extractors.py, and runnable directly to (re)create the files in
sample_data/:   python -m tests.make_fixtures
"""
from pathlib import Path

SAMPLE_LINES = [
    "My name is Rahul Sharma.",
    "I live in Chennai.",
    "My email is rahul.sharma@example.com.",
    "My phone number is 9876543210.",
    "I work at Example Technologies.",
    "The server is running at 192.168.1.10.",
]


def make_pdf(path, lines=SAMPLE_LINES):
    """Write a minimal one-page text PDF by hand (no extra library needed)."""
    def esc(s):
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    content = "BT /F1 12 Tf 72 720 Td 16 TL\n"
    content += "".join(f"({esc(line)}) Tj T*\n" for line in lines) + "ET"
    stream = content.encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % off for off in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objects) + 1, xref)
    Path(path).write_bytes(out)


def make_docx(path, lines=SAMPLE_LINES):
    from docx import Document
    doc = Document()
    for line in lines[:4]:
        doc.add_paragraph(line)
    table = doc.add_table(rows=1, cols=2)
    table.rows[0].cells[0].text = lines[4]
    table.rows[0].cells[1].text = lines[5]
    doc.save(str(path))


def make_png(path, lines=SAMPLE_LINES):
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.load_default(size=28)
    img = Image.new("RGB", (1100, 60 + 50 * len(lines)), "white")
    draw = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        draw.text((30, 30 + 50 * i), line, fill="black", font=font)
    img.save(str(path))


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "sample_data"
    out.mkdir(exist_ok=True)
    make_pdf(out / "sample.pdf")
    make_docx(out / "sample.docx")
    make_png(out / "sample.png")
    print("Wrote sample.pdf, sample.docx, sample.png to", out)
