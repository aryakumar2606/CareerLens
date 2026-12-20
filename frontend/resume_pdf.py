"""Read small searchable PDF resumes and return actionable upload errors."""
from io import BytesIO

from pypdf import PdfReader
from pypdf.errors import PyPdfError


def read_resume_pdf(data):
    if len(data) > 5 * 1024 * 1024:
        raise ValueError("Choose a PDF under 5 MB.")
    if not data.startswith(b"%PDF-"):
        raise ValueError("This file is not a PDF.")
    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted:
            raise ValueError("Remove the PDF password before uploading.")
        if len(reader.pages) > 12:
            raise ValueError("Choose a resume with 12 pages or fewer.")
        text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    except (PyPdfError, TypeError, KeyError, IndexError, RecursionError, OverflowError) as exc:
        raise ValueError("This PDF could not be read. Export a new copy or paste the text.") from exc
    if not text:
        raise ValueError("This PDF has no searchable text. Paste the text or run OCR first.")
    if len(text) > 30000:
        raise ValueError("Shorten the resume to 30,000 characters or fewer.")
    return text
