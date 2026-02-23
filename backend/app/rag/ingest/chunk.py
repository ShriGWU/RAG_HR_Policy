from __future__ import annotations

import hashlib
from typing import Any

from llama_index.core import Document

from app.core.config import get_settings


def _chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]
    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(len(cleaned), start + chunk_size)
        chunks.append(cleaned[start:end].strip())
        if end >= len(cleaned):
            break
        start = max(0, end - overlap)
    return [c for c in chunks if c]


def _stable_chunk_id(text: str, metadata: dict[str, Any], idx: int) -> str:
    seed = "|".join(
        [
            str(metadata.get("company", "")),
            str(metadata.get("source_url", "")),
            str(metadata.get("section_title", "")),
            str(metadata.get("page_start", "")),
            str(metadata.get("page_end", "")),
            str(idx),
            text[:200],
        ]
    )
    return f"chunk_{hashlib.sha256(seed.encode('utf-8')).hexdigest()[:16]}"


def chunk_documents(documents: list[Document]) -> list[Document]:
    settings = get_settings()
    chunked: list[Document] = []
    for doc in documents:
        metadata = dict(doc.metadata or {})
        strategy = "pdf_page_then_size" if metadata.get("doc_type") == "pdf" else "html_section_then_size"
        for i, text_chunk in enumerate(
            _chunk_text(doc.text, settings.chunk_size_chars, settings.chunk_overlap_chars)
        ):
            chunk_meta = dict(metadata)
            chunk_meta["chunk_index"] = i
            chunk_meta["chunk_strategy"] = strategy
            chunked.append(
                Document(
                    text=text_chunk,
                    metadata=chunk_meta,
                    id_=_stable_chunk_id(text_chunk, chunk_meta, i),
                )
            )
    return chunked
