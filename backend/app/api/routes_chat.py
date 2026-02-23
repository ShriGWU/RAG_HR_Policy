from time import perf_counter

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core.logging import get_logger
from app.rag.query.chat_engine import get_chat_service

router = APIRouter(tags=["chat"])
logger = get_logger(__name__)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    company: str | None = Field(default="ALL")


class SourceItem(BaseModel):
    company: str
    source_url: str
    section_title: str | None = None
    page_range: str | None = None
    snippet: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceItem]


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest) -> ChatResponse:
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    service = get_chat_service()
    started = perf_counter()
    result = service.answer_question(question=question, company=payload.company or "ALL")
    latency_ms = round((perf_counter() - started) * 1000, 2)
    logger.info(
        "chat_request_completed",
        extra={
            "company": payload.company or "ALL",
            "latency_ms": latency_ms,
            "sources_count": len(result.get("sources", [])),
        },
    )
    return ChatResponse(**result)


@router.get("/chat/companies")
def list_companies() -> dict[str, list[str]]:
    return {"companies": get_chat_service().list_companies()}

