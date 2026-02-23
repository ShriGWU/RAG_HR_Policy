from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

from pypdf import PdfReader


@dataclass(slots=True)
class PdfPageText:
    page_number: int
    text: str


def parse_pdf_document(pdf_bytes: bytes) -> list[PdfPageText]:
    reader = PdfReader(BytesIO(pdf_bytes))
    pages: list[PdfPageText] = []
    for idx, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append(PdfPageText(page_number=idx, text=text))
    return pages

