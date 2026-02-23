# HR Policy RAG Starter (Python + LlamaIndex)

Production-quality starter repository for an HR policy Q&A chatbot that answers from handbook content (HTML + PDF) with citations.

## What this repo includes

- `backend/`: FastAPI API, ingestion pipeline, LlamaIndex retrieval, Chroma local vector store
- `frontend/`: React + Vite TypeScript chatbot UI with source panel
- Default local embeddings (`BAAI/bge-small-en-v1.5`)
- Default `mock` LLM mode (no paid API required)
- Optional OpenAI synthesis mode if `OPENAI_API_KEY` is set

## Repository Structure

```text
hr-policy-rag/
  backend/
  frontend/
```

## Quick Start (End-to-End)

### 1) Backend setup

#### Windows (PowerShell)

```powershell
cd hr-policy-rag\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

#### macOS / Linux

```bash
cd hr-policy-rag/backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### 2) Ingest data + build index

Run from `hr-policy-rag/backend`:

```bash
python scripts/ingest_and_index.py
```

This uses public sources defined in `backend/app/rag/ingest/sources.yaml` (1 HTML + 1 PDF starter source).

### 3) Start backend API

Run from `hr-policy-rag/backend`:

```bash
python scripts/run_dev.py
```

Backend endpoints:

- `GET /health`
- `POST /chat`
- `GET /chat/companies`
- Swagger docs: `http://localhost:8000/docs`

### 4) Frontend setup and run

#### Windows (PowerShell)

```powershell
cd ..\frontend
npm install
npm run dev
```

#### macOS / Linux

```bash
cd ../frontend
npm install
npm run dev
```

Frontend: `http://localhost:5173`

## API Contract

### `POST /chat`

Request:

```json
{
  "question": "What is the vacation policy?",
  "company": "ALL"
}
```

Response:

```json
{
  "answer": "...\n\nThis is not legal advice. Verify details in your handbook and check with HR.",
  "sources": [
    {
      "company": "GitLab",
      "source_url": "https://handbook.gitlab.com/handbook/",
      "section_title": "Time off",
      "page_range": null,
      "snippet": "..."
    }
  ]
}
```

## Config Notes

- Default `LLM_MODE=mock` so you can test retrieval/citations immediately.
- To enable OpenAI synthesis, set in `backend/.env`:
  - `LLM_MODE=openai`
  - `OPENAI_API_KEY=...`
- Chroma persists locally under `backend/app/.chroma`.

## Tests

Run from `hr-policy-rag/backend`:

```bash
pytest -q
```

## Extension Ideas (next)

1. Add recursive HTML crawling for handbook subpages.
2. Add metadata filters at retrieval time (server-side company filter).
3. Add reranking and confidence scoring calibration.
4. Add Docker Compose for backend + frontend + volume-mounted Chroma.
