"""RAG document management and chatbot schemas."""

from typing import Optional
from pydantic import BaseModel, Field


class RagDocumentInfo(BaseModel):
    doc_id: str
    file_name: str
    scope: str
    chunk_count: int
    uploaded_at: Optional[str] = None


class RagUploadResponse(BaseModel):
    doc_id: str
    file_name: str
    chunk_count: int
    message: str


class RagChatRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=2000)
    top_k: int = Field(default=4, ge=1, le=8)


class RagSourceCitation(BaseModel):
    file_name: str
    scope: str
    page: Optional[int] = None
    excerpt: str
    relevance_score: float


class RagChatResponse(BaseModel):
    question: str
    answer: str
    sufficient_context: bool
    sources: list[RagSourceCitation]
