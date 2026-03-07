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
python -m playwright install chromium
```

### macOS / Linux

```bash
cd hr-policy-rag/backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m playwright install chromium
```

## Ingest + build index

```bash
python scripts/ingest_and_index.py
```

HTML crawling now supports three modes:

- `HTML_CRAWL_RENDER_MODE=auto` (default): use normal HTTP fetches, then fall back to a headless browser when the page looks JS-rendered.
- `HTML_CRAWL_RENDER_MODE=never`: static HTML only.
- `HTML_CRAWL_RENDER_MODE=always`: always render HTML pages in Chromium before parsing.

Sitemap discovery is enabled by default with `HTML_USE_SITEMAPS=true`.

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
