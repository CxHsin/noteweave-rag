from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from html import unescape
from pathlib import Path
from threading import Lock
import math
import re
from typing import Iterable

from bs4 import BeautifulSoup
from pypdf import PdfReader
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from app.config import KNOWLEDGE_DIR
from app.models import Citation
from app.services.embeddings import EmbeddingService, cosine_similarity


WORD_RE = re.compile(r"[A-Za-z0-9_]{2,}")
WIKILINK_RE = re.compile(r"\[\[([^\]]+)\]\]")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")


@dataclass
class Chunk:
    chunk_id: str
    document_id: str
    title: str
    path: str
    heading: str
    text: str
    terms: Counter[str]
    embedding: list[float] = field(default_factory=list)


@dataclass
class Document:
    document_id: str
    title: str
    path: str
    tags: set[str] = field(default_factory=set)
    links: set[str] = field(default_factory=set)


class KnowledgeBase:
    def __init__(self, knowledge_dir: Path | None = None) -> None:
        self.knowledge_dir = knowledge_dir or KNOWLEDGE_DIR
        self.documents: dict[str, Document] = {}
        self.chunks: list[Chunk] = []
        self.relationships: dict[str, set[str]] = defaultdict(set)
        self.doc_freq: Counter[str] = Counter()
        self._lock = Lock()
        self._observer: Observer | None = None
        self.embedding_service = EmbeddingService()

    def ensure_sample_notes(self) -> None:
        self.knowledge_dir.mkdir(parents=True, exist_ok=True)
        sample_files = {
            "rag-basics.md": """# RAG Basics

Tags: #rag #retrieval

## Retrieval pipeline
Classic RAG usually combines chunking, retrieval, reranking, and grounded answer generation.
Hybrid retrieval is often more robust than pure vector search because lexical search can recover exact terms.

## Evaluation
Useful RAG evaluation dimensions include faithfulness, answer relevance, context recall, and context precision.
""",
            "graph-rag-notes.md": """# GraphRAG Notes

Tags: #graphrag #knowledge-graph

## When GraphRAG helps
Graph-oriented retrieval can help when the question depends on explicit relationships across notes.
For a personal knowledge base, a lightweight relationship layer is often enough for v1.

## Tradeoffs
Full GraphRAG adds extraction, graph storage, and maintenance complexity.
See also [[RAG Basics]]
""",
            "chunking-strategies.md": """# Chunking Strategies

Tags: #chunking #rag

## Markdown-first chunking
Heading-aware chunking works well for personal notes because it preserves note structure.

## Comparison
Fixed-size chunks are simple, but structure-aware chunks are better for summaries and cross-note comparison.
""",
        }
        for name, content in sample_files.items():
            path = self.knowledge_dir / name
            if not path.exists():
                path.write_text(content, encoding="utf-8")

    def rebuild(self) -> None:
        with self._lock:
            self.ensure_sample_notes()
            self.documents.clear()
            self.chunks.clear()
            self.relationships.clear()
            self.doc_freq.clear()

            for path in sorted(self.knowledge_dir.rglob("*")):
                if not path.is_file() or path.suffix.lower() not in {".md", ".html", ".htm", ".pdf"}:
                    continue
                document = self._parse_document(path)
                self.documents[document.document_id] = document
                self.relationships[document.document_id].update(document.links)
                for chunk in self._build_chunks(path, document):
                    self.chunks.append(chunk)
                    for term in chunk.terms:
                        self.doc_freq[term] += 1

            for document in self.documents.values():
                for tag in document.tags:
                    for peer in self.documents.values():
                        if peer.document_id != document.document_id and tag in peer.tags:
                            self.relationships[document.document_id].add(peer.document_id)

            self._hydrate_embeddings()

    def stats(self) -> tuple[int, int, int]:
        with self._lock:
            relationship_count = sum(len(items) for items in self.relationships.values())
            return len(self.documents), len(self.chunks), relationship_count

    def search(self, question: str, limit: int = 4) -> tuple[str, list[Citation], list[str], str]:
        with self._lock:
            query_terms = self._tokenize(question)
            if not query_terms:
                return (
                    "I could not find enough query terms to search the knowledge base.",
                    [],
                    [],
                    "lexical",
                )

            query_type = self._classify_query(question)
            retrieval_mode = "hybrid_semantic" if self._semantic_ready() else "lexical"
            scored = []
            total_chunks = max(len(self.chunks), 1)
            query_embedding = self._embed_query(question) if retrieval_mode == "hybrid_semantic" else []

            for chunk in self.chunks:
                lexical_score = self._bm25_like_score(query_terms, chunk, total_chunks)
                semantic_score = (
                    cosine_similarity(query_embedding, chunk.embedding)
                    if query_embedding and chunk.embedding
                    else 0.0
                )
                relationship_boost = 0.0
                if query_type == "comparison" and self.relationships.get(chunk.document_id):
                    relationship_boost = 0.15
                retrieval_score = (
                    (0.45 * lexical_score) + (0.55 * max(semantic_score, 0.0))
                    if retrieval_mode == "hybrid_semantic"
                    else lexical_score
                )
                rerank_score = self._rerank_score(question, query_terms, chunk, query_type)
                total_score = retrieval_score + relationship_boost + rerank_score
                if total_score > 0:
                    scored.append((total_score, chunk))

            scored.sort(key=lambda item: item[0], reverse=True)
            top_chunks = [chunk for _, chunk in scored[:limit]]

            citations = [
                Citation(
                    document_id=chunk.document_id,
                    title=chunk.title,
                    path=chunk.path,
                    heading=chunk.heading,
                    excerpt=self._trim(chunk.text, 220),
                    score=round(score, 3),
                )
                for score, chunk in scored[:limit]
            ]

            related_notes = self._related_notes(top_chunks)
            answer = self._compose_answer(question, query_type, top_chunks, related_notes)
            return answer, citations, related_notes, retrieval_mode

    def start_watcher(self) -> None:
        if self._observer is not None:
            return
        handler = KnowledgeBaseWatcher(self)
        observer = Observer()
        observer.schedule(handler, str(self.knowledge_dir), recursive=True)
        observer.daemon = True
        observer.start()
        self._observer = observer

    def stop_watcher(self) -> None:
        if self._observer is None:
            return
        self._observer.stop()
        self._observer.join(timeout=3)
        self._observer = None

    def _parse_document(self, path: Path) -> Document:
        raw = self._read_text(path)
        title = path.stem.replace("-", " ").title()
        if path.suffix.lower() in {".html", ".htm"}:
            soup = BeautifulSoup(raw, "html.parser")
            text = soup.get_text("\n")
            heading = soup.find(["h1", "title"])
            if heading and heading.get_text(strip=True):
                title = heading.get_text(strip=True)
            raw = text
        else:
            for line in raw.splitlines():
                if line.startswith("# "):
                    title = line[2:].strip()
                    break

        tags = {token[1:] for token in raw.split() if token.startswith("#") and len(token) > 1}
        links = {
            self._normalize_doc_id(match.group(1))
            for match in WIKILINK_RE.finditer(raw)
        }
        return Document(
            document_id=self._normalize_doc_id(title),
            title=title,
            path=str(path),
            tags=tags,
            links=links,
        )

    def _build_chunks(self, path: Path, document: Document) -> Iterable[Chunk]:
        raw = self._read_text(path)
        if path.suffix.lower() in {".html", ".htm"}:
            raw = BeautifulSoup(raw, "html.parser").get_text("\n")

        sections: list[tuple[str, list[str]]] = []
        current_heading = document.title
        current_lines: list[str] = []

        for line in raw.splitlines():
            heading_match = HEADING_RE.match(line.strip())
            if heading_match:
                if current_lines:
                    sections.append((current_heading, current_lines))
                current_heading = heading_match.group(2).strip()
                current_lines = []
                continue
            current_lines.append(line)

        if current_lines:
            sections.append((current_heading, current_lines))

        for index, (heading, lines) in enumerate(sections):
            text = unescape(" ".join(part.strip() for part in lines if part.strip()))
            if not text:
                continue
            yield Chunk(
                chunk_id=f"{document.document_id}:{index}",
                document_id=document.document_id,
                title=document.title,
                path=document.path,
                heading=heading,
                text=text,
                terms=Counter(self._tokenize(text)),
            )

    def _classify_query(self, question: str) -> str:
        lowered = question.lower()
        if any(token in lowered for token in ("compare", "difference", "versus", "vs", "relation")):
            return "comparison"
        if any(token in lowered for token in ("summarize", "summary", "overview")):
            return "topic_summary"
        return "factual_qa"

    def _bm25_like_score(self, query_terms: list[str], chunk: Chunk, total_chunks: int) -> float:
        score = 0.0
        length_norm = 1 + (sum(chunk.terms.values()) / 80)
        for term in query_terms:
            term_freq = chunk.terms.get(term, 0)
            if term_freq == 0:
                continue
            doc_freq = self.doc_freq.get(term, 1)
            inverse_doc_freq = math.log(1 + (total_chunks - doc_freq + 0.5) / (doc_freq + 0.5))
            score += (term_freq / length_norm) * inverse_doc_freq
        return score

    def _related_notes(self, top_chunks: list[Chunk]) -> list[str]:
        seen = []
        for chunk in top_chunks:
            for related in sorted(self.relationships.get(chunk.document_id, set())):
                if related not in seen and related in self.documents:
                    seen.append(related)
        return [self.documents[item].title for item in seen[:5]]

    def _compose_answer(
        self,
        question: str,
        query_type: str,
        top_chunks: list[Chunk],
        related_notes: list[str],
    ) -> str:
        if not top_chunks:
            return (
                "I could not find enough evidence in the local knowledge base to answer that yet. "
                "Try adding more notes or rephrasing the question."
            )

        lead = {
            "comparison": "Here is a comparison grounded in your notes:",
            "topic_summary": "Here is a summary based on the most relevant notes:",
            "factual_qa": "Here is the best grounded answer from your notes:",
        }[query_type]

        bullet_lines = []
        for chunk in top_chunks[:3]:
            bullet_lines.append(
                f"- {chunk.title} / {chunk.heading}: {self._trim(chunk.text, 180)}"
            )

        related_line = ""
        if related_notes:
            related_line = "\nRelated notes: " + ", ".join(related_notes)

        return f"{lead}\nQuestion: {question}\n" + "\n".join(bullet_lines) + related_line

    def _tokenize(self, text: str) -> list[str]:
        return [match.group(0).lower() for match in WORD_RE.finditer(text)]

    def _semantic_ready(self) -> bool:
        return self.embedding_service.enabled and any(chunk.embedding for chunk in self.chunks)

    def _hydrate_embeddings(self) -> None:
        if not self.embedding_service.enabled or not self.chunks:
            for chunk in self.chunks:
                chunk.embedding = []
            return

        texts = [f"{chunk.title}\n{chunk.heading}\n{chunk.text}" for chunk in self.chunks]
        try:
            embeddings = self.embedding_service.embed_texts(texts)
            for chunk, embedding in zip(self.chunks, embeddings):
                chunk.embedding = embedding
        except Exception:
            for chunk in self.chunks:
                chunk.embedding = []

    def _embed_query(self, question: str) -> list[float]:
        if not self.embedding_service.enabled:
            return []
        try:
            embeddings = self.embedding_service.embed_texts([question])
            return embeddings[0] if embeddings else []
        except Exception:
            return []

    def _rerank_score(
        self,
        question: str,
        query_terms: list[str],
        chunk: Chunk,
        query_type: str,
    ) -> float:
        lowered_question = question.lower()
        heading_bonus = 0.18 if any(term in chunk.heading.lower() for term in query_terms[:4]) else 0.0
        title_bonus = 0.12 if any(term in chunk.title.lower() for term in query_terms[:4]) else 0.0
        exact_phrase_bonus = 0.22 if self._contains_phrase(lowered_question, chunk.text.lower()) else 0.0
        comparison_bonus = (
            0.14
            if query_type == "comparison"
            and any(term in chunk.text.lower() for term in ("compare", "difference", "tradeoff"))
            else 0.0
        )
        return heading_bonus + title_bonus + exact_phrase_bonus + comparison_bonus

    def _contains_phrase(self, question: str, chunk_text: str) -> bool:
        meaningful_terms = [term for term in self._tokenize(question) if len(term) > 3]
        if not meaningful_terms:
            return False
        phrase = " ".join(meaningful_terms[:3])
        return phrase in chunk_text

    def _read_text(self, path: Path) -> str:
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            try:
                reader = PdfReader(str(path))
                return "\n".join((page.extract_text() or "") for page in reader.pages)
            except Exception:
                return ""
        return path.read_text(encoding="utf-8")

    def _normalize_doc_id(self, value: str) -> str:
        return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")

    def _trim(self, text: str, length: int) -> str:
        if len(text) <= length:
            return text
        return text[: length - 3].rstrip() + "..."


class KnowledgeBaseWatcher(FileSystemEventHandler):
    def __init__(self, kb: KnowledgeBase) -> None:
        self.kb = kb

    def on_any_event(self, event) -> None:
        if event.is_directory:
            return
        src_path = Path(event.src_path)
        if src_path.suffix.lower() not in {".md", ".html", ".htm", ".pdf"}:
            return
        self.kb.rebuild()
