from __future__ import annotations

import json
from datetime import datetime, timezone

import chromadb
from llama_index.core import StorageContext, VectorStoreIndex
from llama_index.core.schema import BaseNode
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def _embed_model() -> HuggingFaceEmbedding:
    settings = get_settings()
    return HuggingFaceEmbedding(model_name=settings.embedding_model_name)


def build_or_update_index(nodes: list[BaseNode], reset_collection: bool = True) -> dict[str, object]:
    settings = get_settings()
    settings.chroma_path.mkdir(parents=True, exist_ok=True)
    settings.index_meta_path.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(path=str(settings.chroma_path))
    if reset_collection:
        try:
            client.delete_collection(settings.chroma_collection)
        except Exception:
            pass

    collection = client.get_or_create_collection(settings.chroma_collection)
    vector_store = ChromaVectorStore(chroma_collection=collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    if nodes:
        index = VectorStoreIndex(nodes=[], storage_context=storage_context, embed_model=_embed_model())
        index.insert_nodes(nodes)

    metadata = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "collection": settings.chroma_collection,
        "node_count": len(nodes),
        "chroma_count": collection.count(),
        "embedding_model": settings.embedding_model_name,
        "reset_collection": reset_collection,
        "companies": sorted(
            {str((node.metadata or {}).get("company", "")) for node in nodes if getattr(node, "metadata", None)}
        ),
    }
    (settings.index_meta_path / "index_version.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    logger.info("index_built", extra=metadata)
    return metadata

