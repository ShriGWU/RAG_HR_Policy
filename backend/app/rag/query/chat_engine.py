from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from time import perf_counter
from typing import Any

from llama_index.core.llms import ChatMessage

from app.core.config import get_settings
from app.core.logging import get_logger
from app.rag.index.load_index import load_index
from app.rag.ingest.fetch import load_sources_config
from app.rag.query.prompts import build_context_prompt
from app.rag.query.safety import append_disclaimer, prefix_for_question

logger = get_logger(__name__)


@dataclass(slots=True)
class RetrievedChunk:
    score: float | None
    text: str
    metadata: dict[str, Any]


class HRPolicyChatService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def list_companies(self) -> list[str]:
        names = sorted({s.company for s in load_sources_config()})
        return ["ALL", *names]

    def _retrieve(self, question: str) -> list[RetrievedChunk]:
        loaded = load_index()
        if loaded.index is None:
            return []
        retriever = loaded.index.as_retriever(similarity_top_k=self.settings.top_k)
        results = retriever.retrieve(question)
        chunks: list[RetrievedChunk] = []
        for item in results:
            node = getattr(item, "node", item)
            chunks.append(
                RetrievedChunk(
                    score=getattr(item, "score", None),
                    text=node.get_content(),
                    metadata=dict(getattr(node, "metadata", {}) or {}),
                )
            )
        return chunks

    def _filter_company(self, chunks: list[RetrievedChunk], company: str) -> list[RetrievedChunk]:
        if not company or company.upper() == "ALL":
            return chunks
        return [c for c in chunks if str(c.metadata.get("company", "")).lower() == company.lower()]

    def _is_low_confidence(self, chunks: list[RetrievedChunk]) -> bool:
        if not chunks:
            return True
        scored = [c.score for c in chunks if c.score is not None]
        if not scored:
            return False
        return max(scored) < self.settings.retrieval_score_threshold

    def _source_item(self, chunk: RetrievedChunk) -> dict[str, Any]:
        meta = chunk.metadata
        p1, p2 = meta.get("page_start"), meta.get("page_end")
        if p1 and p2:
            page_range = f"p. {p1}" if p1 == p2 else f"p. {p1}-{p2}"
        else:
            page_range = None
        snippet = " ".join(chunk.text.split())
        if len(snippet) > 240:
            snippet = snippet[:237] + "..."
        return {
            "company": str(meta.get("company", "")),
            "source_url": str(meta.get("source_url", "")),
            "section_title": meta.get("section_title"),
            "page_range": page_range,
            "snippet": snippet,
        }

    def _mock_answer(self, chunks: list[RetrievedChunk]) -> str:
        if not chunks:
            return "I couldn't find that in the handbook(s)."
        lines = []
        for i, chunk in enumerate(chunks[:3], start=1):
            snippet = " ".join(chunk.text.split())
            if len(snippet) > 220:
                snippet = snippet[:217] + "..."
            lines.append(f"[S{i}] {snippet}")
        return (
            "Mock mode is enabled, so this response shows the top retrieved handbook excerpts instead of a generated summary.\n\n"
            + "\n".join(lines)
        )

    def _openai_answer(self, question: str, chunks: list[RetrievedChunk]) -> str:
        from llama_index.llms.openai import OpenAI

        llm = OpenAI(
            model=self.settings.openai_model,
            api_key=self.settings.openai_api_key,
            timeout=self.settings.request_timeout_seconds,
        )
        context_blocks = []
        for i, chunk in enumerate(chunks, start=1):
            src = self._source_item(chunk)
            context_blocks.append(
                f"[S{i}] company={src['company']}; section={src['section_title']}; page={src['page_range']}; url={src['source_url']}\n{chunk.text}"
            )
        prompt = build_context_prompt(question, context_blocks)
        response = llm.chat([ChatMessage(role="user", content=prompt)])
        return str(response.message.content or "").strip()

    def answer_question(self, question: str, company: str = "ALL") -> dict[str, Any]:
        started = perf_counter()
        prefix = prefix_for_question(question)
        chunks = self._filter_company(self._retrieve(question), company)
        sources = [self._source_item(c) for c in chunks]

        if self._is_low_confidence(chunks):
            answer = "I couldn't find that in the handbook(s)."
        elif self.settings.llm_mode == "openai" and self.settings.openai_api_key:
            try:
                answer = self._openai_answer(question, chunks)
            except Exception as exc:
                logger.exception("openai_answer_failed")
                answer = f"OpenAI mode failed ({exc.__class__.__name__}); falling back to mock mode.\n\n{self._mock_answer(chunks)}"
        else:
            answer = self._mock_answer(chunks)

        final_answer = append_disclaimer(prefix + answer)
        logger.info(
            "question_answered",
            extra={"latency_ms": round((perf_counter() - started) * 1000, 2), "retrieved_chunks": len(chunks)},
        )
        return {"answer": final_answer, "sources": sources}


@lru_cache(maxsize=1)
def get_chat_service() -> HRPolicyChatService:
    return HRPolicyChatService()
