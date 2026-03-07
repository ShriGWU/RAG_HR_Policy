from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from llama_index.core import Document

from app.rag.ingest.fetch import FetchedSource
from app.rag.ingest.parse_html import HtmlSection
from app.rag.ingest.parse_pdf import PdfPageText


@dataclass(slots=True)
class NormalizedRecord:
    text: str
    metadata: dict[str, Any]


def normalize_html_sections(fetched: FetchedSource, sections: list[HtmlSection]) -> list[NormalizedRecord]:
    return [
        NormalizedRecord(
            text=section.text,
            metadata={
                "company": fetched.source.company,
                "source_url": fetched.resolved_url,
                "doc_type": "html",
                "section_title": section.section_title,
                "heading_level": section.heading_level,
                "page_start": None,
                "page_end": None,
                "fetched_at": fetched.fetched_at,
            },
        )
        for section in sections
    ]


def normalize_pdf_pages(fetched: FetchedSource, pages: list[PdfPageText]) -> list[NormalizedRecord]:
    return [
        NormalizedRecord(
            text=page.text,
            metadata={
                "company": fetched.source.company,
                "source_url": fetched.source.url,
                "doc_type": "pdf",
                "section_title": f"Page {page.page_number}",
                "page_start": page.page_number,
                "page_end": page.page_number,
                "fetched_at": fetched.fetched_at,
            },
        )
        for page in pages
    ]


def to_llama_documents(records: list[NormalizedRecord]) -> list[Document]:
    return [Document(text=rec.text, metadata=rec.metadata) for rec in records]
