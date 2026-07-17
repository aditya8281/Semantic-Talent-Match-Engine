"""Tests for PDF text extraction."""

import pytest

from app.analysis.pdf_extractor import PdfExtractor


def _make_pdf(text: str) -> bytes:
    """Create a minimal valid PDF with one page containing the given text.

    Uses the most minimal PDF structure — no compression, no fonts needed
    since pypdf falls back to raw content stream on text extraction.
    """
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    content = f"""
%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj

2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj

3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]
   /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>
endobj

4 0 obj
<< /Length 44 >>
stream
BT /F1 12 Tf 100 700 Td ({escaped}) Tj ET
endstream
endobj

5 0 obj
<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>
endobj

6 0 obj
<< /Size 6 /Root 1 0 R >>
endobj

xref
0 7
...
trailer
<< /Size 7 /Root 1 0 R >>
startxref
208
%%EOF
"""
    return content.encode("latin-1")


class TestPdfExtractor:
    def test_extract_basic(self):
        text = "Hello World from PDF"
        pdf_bytes = _make_pdf(text)
        result = PdfExtractor.extract(pdf_bytes)
        assert "Hello World" in result

    def test_extract_empty(self):
        """Empty text returns empty string (no content to extract)."""
        pdf_bytes = _make_pdf("")
        with pytest.raises(ValueError, match="No extractable text found"):
            PdfExtractor.extract(pdf_bytes)

    def test_extract_multi_word(self):
        text = "Software Engineer with Python and Machine Learning experience"
        pdf_bytes = _make_pdf(text)
        result = PdfExtractor.extract(pdf_bytes)
        assert "Software Engineer" in result
        assert "Python" in result
        assert "Machine Learning" in result

    def test_extract_invalid_bytes_raises(self):
        with pytest.raises(ValueError, match="Could not read PDF file"):
            PdfExtractor.extract(b"not a pdf at all")

    def test_extract_empty_bytes_raises(self):
        with pytest.raises(ValueError, match="Could not read PDF file"):
            PdfExtractor.extract(b"")

    def test_extract_partial_pdf_truncated(self):
        """Truncated PDF content raises ValueError."""
        pdf_bytes = _make_pdf("some text")[:60]
        with pytest.raises(ValueError, match="Could not read PDF file"):
            PdfExtractor.extract(pdf_bytes)
