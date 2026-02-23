from __future__ import annotations

from dataclasses import dataclass

import chromadb
from llama_index.core import VectorStoreIndex
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore

from app.core.config import get_settings


@dataclass(slots=True)
class LoadedIndex:
    index: VectorStoreIndex | None
    collection_count: int


def _get_embed_model() -> HuggingFaceEmbedding:
    settings = get_settings()
    return HuggingFaceEmbedding(model_name=settings.embedding_model_name)


def load_index() -> LoadedIndex:
    settings = get_settings()
    settings.chroma_path.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(settings.chroma_path))
    collection = client.get_or_create_collection(settings.chroma_collection)
    count = collection.count()
    if count == 0:
        return LoadedIndex(index=None, collection_count=0)

    vector_store = ChromaVectorStore(chroma_collection=collection)
    index = VectorStoreIndex.from_vector_store(
        vector_store=vector_store,
        embed_model=_get_embed_model(),
    )
    return LoadedIndex(index=index, collection_count=count)
