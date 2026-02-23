# Backend

FastAPI + LlamaIndex + Chroma backend for HR policy Q&A with citations.

## Setup

### Windows (PowerShell)

```powershell
cd hr-policy-rag\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

### macOS / Linux

```bash
cd hr-policy-rag/backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Ingest + build index

```bash
python scripts/ingest_and_index.py
```

## Run API

```bash
python scripts/run_dev.py
```

API docs: `http://localhost:8000/docs`

## LLM Modes

- `LLM_MODE=mock` (default): returns top retrieved context snippets.
- `LLM_MODE=openai`: uses OpenAI synthesis when `OPENAI_API_KEY` is set.

## Tests

```bash
pytest -q
```
