from typing import Literal

from pydantic import BaseModel, Field


class Citation(BaseModel):
    document_id: str
    title: str
    path: str
    heading: str
    excerpt: str
    score: float


class ChatRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)


class ChatResponse(BaseModel):
    answer: str
    query_type: Literal["factual_qa", "topic_summary", "comparison"]
    retrieval_mode: Literal["lexical", "hybrid_semantic"]
    citations: list[Citation]
    related_notes: list[str]


class IndexStats(BaseModel):
    documents: int
    chunks: int
    relationships: int


class IndexResponse(BaseModel):
    status: str
    stats: IndexStats
