from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.models import ChatRequest, ChatResponse, IndexResponse, IndexStats
from app.services.knowledge_base import KnowledgeBase


kb = KnowledgeBase()


@asynccontextmanager
async def lifespan(_: FastAPI):
    kb.rebuild()
    kb.start_watcher()
    yield
    kb.stop_watcher()


app = FastAPI(
    title="Personal KB RAG API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/healthz")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/index", response_model=IndexResponse)
def rebuild_index() -> IndexResponse:
    kb.rebuild()
    documents, chunks, relationships = kb.stats()
    return IndexResponse(
        status="rebuilt",
        stats=IndexStats(
            documents=documents,
            chunks=chunks,
            relationships=relationships,
        ),
    )


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    answer, citations, related_notes, retrieval_mode = kb.search(request.question)
    return ChatResponse(
        answer=answer,
        query_type=kb._classify_query(request.question),
        retrieval_mode=retrieval_mode,
        citations=citations,
        related_notes=related_notes,
    )
