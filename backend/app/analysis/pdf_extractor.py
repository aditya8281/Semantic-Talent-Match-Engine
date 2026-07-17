import logging
import io
from pypdf import PdfReader

logger = logging.getLogger(__name__)


class PdfExtractor:
    """Extracts text content from PDF resume bytes."""

    @staticmethod
    def extract(pdf_bytes: bytes) -> str:
        """Read PDF bytes and return extracted text as a single string."""
        try:
            reader = PdfReader(io.BytesIO(pdf_bytes))
        except Exception as e:
            logger.error("Failed to open PDF: %s", e)
            raise ValueError(f"Could not read PDF file: {e}") from e

        pages: list[str] = []
        for i, page in enumerate(reader.pages):
            try:
                text = page.extract_text()
                if text and text.strip():
                    pages.append(text.strip())
            except Exception as e:
                logger.warning("Failed to extract text from page %d: %s", i, e)

        result = "\n".join(pages).strip()
        if not result:
            raise ValueError("No extractable text found in PDF (scanned document?)")

        logger.info("Extracted %d chars from %d PDF pages", len(result), len(reader.pages))
        return result
