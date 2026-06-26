# Personal Knowledge Base RAG Design

Date: 2026-06-27

## 1. Overview

This document defines the first-version design for a personal knowledge base RAG system. The system is intended to index and retrieve primarily Markdown notes, with some support for PDF and HTML, then answer questions, summarize topics, and compare related ideas across multiple notes.

The design is intentionally positioned between classic RAG and full GraphRAG:

- Use standard RAG as the backbone
- Add a lightweight relationship layer
- Avoid full knowledge-graph extraction in v1

The goal is to build a reliable, inspectable, local-first personal knowledge assistant that can evolve into a more graph-oriented system later.

## 2. Goals

The first version should:

- Ingest primarily Markdown notes, with optional PDF and HTML support
- Continuously watch the local knowledge directory and update indexes incrementally
- Support direct question answering with citations
- Support topic summarization across multiple notes
- Support cross-document comparison and relationship discovery
- Run with local indexes while allowing cloud model APIs for embeddings and answer generation
- Expose a simple web chat interface

## 3. Non-Goals

The first version will not include:

- Full GraphRAG with entity extraction and multi-hop graph reasoning as the default engine
- Multi-agent orchestration
- Complex permissions or multi-user collaboration
- Cloud-hosted vector database as a hard requirement
- OCR-first workflows for scanned PDFs
- Rich graph visualization as a primary UI feature

## 4. User Scenarios

The system is designed for a single user managing a personal note collection.

Primary use cases:

- Ask factual questions grounded in the user's notes
- Request a summary of a theme discussed across multiple notes
- Compare how two or more ideas are treated across different notes
- Discover related notes through links, tags, and local document relationships

Examples:

- "What have I written about retrieval quality in my notes?"
- "Summarize my notes about chunking strategies."
- "Compare how I discussed GraphRAG versus classic RAG."
- "What notes are most related to embedding model selection?"

## 5. Product Direction

The selected product direction is:

- Knowledge source: primarily Markdown, with some PDF and HTML
- Core tasks: question answering, summarization, and cross-note comparison
- Relationship model: lightweight relationship layer rather than full GraphRAG
- Deployment model: local indexing plus cloud model APIs
- Update model: automatic incremental updates based on directory watching
- UI model: simple web interface

This means the system should prioritize correctness, traceability, and relationship-aware retrieval over advanced autonomous behavior.

## 6. Architecture

The system has three main layers:

1. Local data layer
2. Cloud inference layer
3. Web interaction layer

### 6.1 Local Data Layer

Responsible for:

- Watching the note directory
- Parsing source files
- Cleaning and chunking content
- Extracting metadata and relationships
- Building and updating local indexes
- Persisting indexing state

### 6.2 Cloud Inference Layer

Responsible for:

- Embedding generation
- Optional query rewriting
- Optional reranking
- Final answer generation

### 6.3 Web Interaction Layer

Responsible for:

- Chat-style querying
- Displaying citations
- Showing matched notes and related notes
- Supporting follow-up questions

## 7. Core Components

The system should be broken into six clear units.

### 7.1 Ingestion Pipeline

Responsibilities:

- Read files from the knowledge directory
- Detect file type
- Parse Markdown, PDF, and HTML
- Extract document text and document-level metadata

Output:

- Normalized document objects

### 7.2 Chunking and Enrichment

Responsibilities:

- Split document content into retrieval units
- Preserve document structure
- Attach rich metadata to each chunk

Attached metadata should include:

- Document title
- Source path
- File type
- Heading path
- Tags
- Outgoing links
- Backlinks if derivable
- Local context window references
- Update timestamp

### 7.3 Index Layer

The system should maintain at least three indexes:

- Full-text index for lexical search such as BM25
- Vector index for semantic retrieval
- Relationship index for note-to-note and chunk-to-document expansion

These indexes should be maintained locally and updated incrementally.

### 7.4 Retrieval Orchestrator

Responsibilities:

- Classify the incoming query
- Rewrite or expand the query when useful
- Run initial retrieval
- Fuse retrieval results
- Apply reranking
- Expand context using relationships when appropriate
- Build final context for generation

### 7.5 Answer Engine

Responsibilities:

- Generate grounded answers
- Distinguish between quoted evidence and synthesized conclusions
- Attach citations to claims
- Refuse or hedge when evidence is insufficient

### 7.6 Web UI

Responsibilities:

- Accept user questions
- Show answer and sources
- Show the notes used
- Show related notes
- Support "compare" and "summarize" interactions

## 8. Data Model

The system should explicitly represent three levels of information:

- Document
- Chunk
- Relationship

### 8.1 Document

A document stores:

- Stable document ID
- Source path
- File type
- Title
- Tags
- Last modified time
- Content hash
- Parse status

### 8.2 Chunk

A chunk stores:

- Stable chunk ID
- Parent document ID
- Chunk text
- Heading path
- Chunk order
- Embedding reference
- Local overlap references
- Chunk metadata

### 8.3 Relationship

Relationships are lightweight edges, not a full ontology.

Supported edge types in v1:

- Links to another note
- Shared tags
- Same folder or notebook grouping
- Explicit citations or references
- Similarity-derived relatedness if added later

Each edge should record:

- Source node
- Target node
- Edge type
- Confidence or derivation type

## 9. Ingestion and Incremental Update Flow

The ingestion path should be automated and idempotent.

Flow:

1. Detect file create, modify, or delete event
2. Compute file hash and compare with stored state
3. Parse the file into normalized content
4. Rebuild chunks for that file only
5. Regenerate metadata and relationship edges for that file
6. Update full-text, vector, and relationship indexes
7. Mark the new processing version as active

Design constraints:

- Reprocessing one file should not require full reindex
- Failed parsing should not corrupt the active index
- Deleted files should remove obsolete chunks and edges

## 10. Chunking Strategy

Chunking is a central quality lever.

For Markdown-heavy notes, the system should prefer structure-aware chunking:

- Split first by heading hierarchy
- Use token-based fallback only when a section is too long
- Preserve moderate overlap between adjacent chunks
- Keep chunk boundaries aligned with semantic units where possible

This is preferred over naive fixed-size splitting because the system needs to support comparison and synthesis across notes, not only local fact lookup.

For PDF and HTML:

- Extract clean text first
- Reconstruct headings or sections when possible
- Fall back to paragraph-based chunking if document structure is weak

## 11. Query Types

The retrieval pipeline should classify each query into one of three main categories:

### 11.1 Factual QA

Examples:

- "What did I write about rerankers?"

Behavior:

- Optimize for precise chunk retrieval
- Prefer high-confidence evidence
- Use narrower context

### 11.2 Topic Summary

Examples:

- "Summarize my notes on chunking."

Behavior:

- Retrieve a broader set of relevant notes
- Aggregate evidence across documents
- Prefer diversity across sources

### 11.3 Cross-Document Comparison or Relationship Discovery

Examples:

- "Compare how I discussed GraphRAG and classic RAG."

Behavior:

- Retrieve core evidence first
- Expand through lightweight relationships
- Encourage multi-document coverage

## 12. Retrieval Strategy

The selected retrieval strategy is hybrid retrieval with lightweight relationship expansion.

### 12.1 Initial Retrieval

Use both:

- Lexical retrieval such as BM25
- Vector retrieval

This improves both exact keyword matching and semantic recall.

### 12.2 Fusion

Combine initial retrieval results using a fusion strategy such as Reciprocal Rank Fusion.

### 12.3 Reranking

Apply a reranker after fusion to improve final ordering and filter noise before generation.

### 12.4 Relationship Expansion

For summary and comparison queries, expand from retrieved chunks or documents using lightweight edges:

- Wikilinks or note links
- Shared tags
- Local notebook structure
- Explicit cross-note references

Expansion should be conservative:

- Limit to one or two hops
- Prefer one-hop expansion by default
- Apply only when it improves cross-document coverage

This preserves the benefit of relationship-aware retrieval without introducing the cost and fragility of full GraphRAG in v1.

## 13. Context Assembly

After reranking and optional relationship expansion, the system should build the final generation context.

Context assembly rules:

- Keep high-signal chunks
- Ensure source diversity for summary or comparison tasks
- Avoid duplicate chunks from the same local region
- Preserve chunk metadata for citation rendering
- Carry document title and heading path into the final prompt

The assembled context should make it easy for the generator to answer:

- What is directly supported by evidence
- What is a synthesis across sources
- What remains uncertain

## 14. Answer Generation Rules

The answer engine must be grounded and explicit.

Rules:

- Major claims should be tied to citations whenever possible
- Synthesized conclusions should be labeled as synthesis rather than direct quotation
- If evidence is weak or missing, the system should say so clearly
- Conflicting notes should be shown as conflict, not force-merged into a false consensus

Answer styles supported in v1:

- Direct answer with citations
- Topic summary with cited sources
- Side-by-side comparison across notes

## 15. Failure Handling

The system should expose uncertainty instead of hiding it.

Known failure modes:

- No relevant evidence retrieved
- Partial evidence only
- Conflicting sources across notes
- Parsing failures for PDF or HTML
- Incremental index update inconsistencies

Expected handling:

- Return "insufficient evidence" when needed
- Show competing evidence from different notes
- Mark parse failures and retry later
- Use versioned, idempotent index updates
- Log retrieval and generation pipeline stages for debugging

## 16. Evaluation Framework

Evaluation should use two layers:

- General RAG quality metrics
- Personal knowledge base task metrics

### 16.1 General RAG Metrics

These are the baseline evaluation metrics, inspired by the RAGAS framework:

- Faithfulness
- Answer Relevance
- Context Recall
- Context Precision

Definitions:

- Faithfulness: whether the answer is supported by the retrieved context and avoids unsupported claims
- Answer Relevance: whether the answer actually addresses the user's question
- Context Recall: whether the retrieved context covers the information needed to answer
- Context Precision: how much of the retrieved context is truly useful

### 16.2 Personal Knowledge Base Metrics

These metrics are added because the system is not a generic QA bot; it is a personal knowledge assistant.

- Citation Accuracy
- Cross-Document Synthesis
- Freshness

Definitions:

- Citation Accuracy: whether cited notes and chunks really support the answer's claims
- Cross-Document Synthesis: whether summary and comparison answers actually cover multiple relevant notes rather than overfitting to one source
- Freshness: how quickly newly added or edited notes become retrievable

### 16.3 Evaluation Dataset

The project should maintain a small but realistic evaluation set of around 20 to 50 questions.

Coverage should include:

- Direct factual questions
- Topic summaries
- Cross-note comparisons
- Relationship tracing questions
- Unanswerable questions

### 16.4 Success Criteria

The first version is successful if:

- New or updated Markdown notes become retrievable within a short and predictable time window
- Common questions return grounded answers with citations
- Comparison questions consistently use evidence from multiple relevant notes
- The system avoids confident hallucinations when evidence is weak

## 17. MVP Scope

The MVP should include:

- Local knowledge directory watcher
- Markdown ingestion
- Basic PDF and HTML ingestion
- Structure-aware chunking
- Hybrid retrieval
- Lightweight relationship expansion
- Citation-aware answer generation
- Simple web chat interface

The MVP should not expand scope beyond this unless the core quality targets are met.

## 18. Future Evolution

After the MVP is stable, likely next steps are:

- Better PDF and HTML normalization
- Relationship scoring improvements
- Automatic note clustering
- Selective graph-based reasoning
- Visual note relationship exploration

Full GraphRAG should be considered only after the lightweight relationship layer proves insufficient for real user questions.

## 19. Recommended Technology Stack

The selected implementation direction is a mixed stack:

- Python for ingestion, indexing, retrieval, and evaluation
- TypeScript for the web UI and API-facing interaction layer

This split matches the product goals:

- Python has a stronger RAG and document-processing ecosystem
- TypeScript provides a better path for a clean web chat experience
- The boundary between retrieval logic and UI stays explicit

### 19.1 Retrieval and Indexing Layer

Recommended stack:

- Python
- FastAPI for the local retrieval service
- watchdog for directory watching
- structure-aware Markdown parsing plus PDF and HTML extraction libraries

Responsibilities:

- File watching
- Parsing and normalization
- Chunking and enrichment
- Embedding generation
- Hybrid retrieval
- Reranking
- Relationship expansion
- Evaluation jobs

### 19.2 Web and Interaction Layer

Recommended stack:

- TypeScript
- Next.js for the web interface

Responsibilities:

- Chat interface
- Session handling
- Citation rendering
- Related-note display
- Compare and summarize workflows
- Calling the Python retrieval service

### 19.3 Storage and Indexing Choices

Recommended local-first storage choices:

- SQLite for metadata, relationship edges, job state, and ingestion bookkeeping
- FAISS for local vector retrieval in the first version
- SQLite FTS or another lightweight BM25-compatible approach for lexical retrieval

Rationale:

- SQLite keeps the system simple and easy to inspect locally
- FAISS is easy to run locally and sufficient for a personal knowledge base MVP
- A lightweight lexical index avoids premature infrastructure complexity

### 19.4 Model Access

Recommended direction:

- Cloud API for embeddings
- Cloud API for answer generation
- Optional cloud reranker if needed

This matches the chosen deployment model:

- Indexes remain local
- Model quality can improve independently of the local storage layer
- Sensitive raw note storage does not need to move into a managed database

### 19.5 Default Recommended v1 Stack

The default recommended v1 combination is:

- Python
- FastAPI
- watchdog
- SQLite
- FAISS
- SQLite FTS or equivalent lexical search
- Next.js
- Cloud embedding and generation APIs

This combination is recommended because it:

- Keeps local development simple
- Fits a single-user personal knowledge base well
- Leaves room to swap components later
- Avoids over-investing in infrastructure before retrieval quality is proven

### 19.6 Replaceable Components

The following components should remain replaceable during implementation planning:

- Embedding provider
- Answer model provider
- Reranker
- Vector index implementation
- Lexical retrieval implementation
- Frontend presentation details

Likely future upgrades include:

- Replacing FAISS with Qdrant if operational needs grow
- Replacing SQLite-only metadata storage with a larger relational store if needed
- Adding richer relationship scoring or graph-backed storage later

## 20. Summary

The selected design is a local-indexed, cloud-assisted personal knowledge base RAG system with:

- Markdown-first ingestion
- Incremental updates
- Hybrid retrieval
- Lightweight relationship-aware expansion
- Citation-grounded answers
- Web-based interaction

It is designed to solve the user's real tasks first, especially cross-document summary and comparison, while staying significantly simpler and safer than a full GraphRAG implementation in the first version.
