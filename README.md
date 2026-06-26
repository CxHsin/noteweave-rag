# Personal KB RAG

First-pass implementation of a local-first personal knowledge base RAG system.

## Structure

- `backend/`: FastAPI retrieval service
- `frontend/`: Next.js chat interface
- `data/knowledge/`: local notes to ingest
- `docs/spark/`: design documents

## Backend

Install:

```powershell
cd backend
python -m pip install -e .
```

Run:

```powershell
cd backend
python -m uvicorn app.main:app --reload
```

Default API base: `http://127.0.0.1:8000`

Useful endpoints:

- `GET /healthz`
- `POST /api/index`
- `POST /api/chat`

## Frontend

Install:

```powershell
cd frontend
pnpm install
```

Run:

```powershell
cd frontend
pnpm dev
```

Default app URL: `http://127.0.0.1:3000`

If the backend is not running on `127.0.0.1:8000`, set:

```powershell
$env:NEXT_PUBLIC_API_URL="http://127.0.0.1:8000"
```

## Notes

- The current answer engine is retrieval-first and deterministic.
- Sample notes are auto-created inside `data/knowledge/` if the folder is empty.
- The backend watches `data/knowledge/` and rebuilds the local index when supported files change.
- Supported source types in the current backend are `Markdown`, `HTML`, and text-extractable `PDF`.
- If `OPENAI_API_KEY` is set, the backend enables OpenAI embeddings and switches to hybrid semantic retrieval.
- Without `OPENAI_API_KEY`, the system stays on lexical retrieval and keeps the same API/UI contract.
- This is a scaffold for the approved architecture, not yet the final production retrieval pipeline.
