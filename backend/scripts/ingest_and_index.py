from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.logging import configure_logging, get_logger
from app.rag.index.build_index import build_or_update_index
from app.rag.ingest.chunk import chunk_documents
from app.rag.ingest.fetch import fetch_all_sources, load_sources_config
from app.rag.ingest.normalize import normalize_html_sections, normalize_pdf_pages, to_llama_documents
from app.rag.ingest.parse_html import parse_html_document
from app.rag.ingest.parse_pdf import parse_pdf_document

logger = get_logger(__name__)


def main() -> None:
    configure_logging()
    sources = load_sources_config()
    fetched_sources = fetch_all_sources(sources)

    normalized_records = []
    for fetched in fetched_sources:
        if fetched.source.type == "html":
            html_text = fetched.local_path.read_text(encoding="utf-8", errors="ignore")
            sections = parse_html_document(html_text)
            normalized_records.extend(normalize_html_sections(fetched, sections))
        elif fetched.source.type == "pdf":
            pages = parse_pdf_document(fetched.local_path.read_bytes())
            normalized_records.extend(normalize_pdf_pages(fetched, pages))
        else:
            logger.warning("unsupported_source_type", extra={"type": fetched.source.type})

    base_docs = to_llama_documents(normalized_records)
    chunked_docs = chunk_documents(base_docs)
    stats = build_or_update_index(chunked_docs, reset_collection=True)

    logger.info(
        "ingest_index_complete",
        extra={
            "sources": len(fetched_sources),
            "normalized_records": len(normalized_records),
            "chunked_docs": len(chunked_docs),
            **stats,
        },
    )
    print("Ingestion and indexing complete.")
    print(f"Sources fetched: {len(fetched_sources)}")
    print(f"Normalized records: {len(normalized_records)}")
    print(f"Chunks indexed: {len(chunked_docs)}")


if __name__ == "__main__":
    main()

