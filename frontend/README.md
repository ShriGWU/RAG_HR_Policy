# Frontend

React + Vite TypeScript chat UI for the HR Policy RAG backend.

## Setup

### Windows (PowerShell)

```powershell
cd hr-policy-rag\frontend
npm install
```

### macOS / Linux

```bash
cd hr-policy-rag/frontend
npm install
```

## Run

```bash
npm run dev
```

Default backend API URL is `http://localhost:8000`.

Optional override:

### Windows (PowerShell)

```powershell
$env:VITE_API_BASE_URL="http://localhost:8000"
npm run dev
```

### macOS / Linux

```bash
VITE_API_BASE_URL=http://localhost:8000 npm run dev
```
