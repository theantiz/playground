# Playground — FastAPI + Next.js RAG Workspace

A full-stack Retrieval-Augmented Generation (RAG) workspace built with a monochrome light & grey UI:

- **Backend (`backend/`)**: FastAPI, LangChain, ChromaDB (persistent local vector store), Google Gemini (`langchain-google-genai` / `google-genai`), and document parsers (`pypdf`, `pymupdf`, `python-docx`).
- **Frontend (`frontend/`)**: Next.js (App Router, TypeScript), Tailwind CSS (monochrome theme tokens in `frontend/src/app/globals.css`), `lucide-react`, and `react-markdown`.

## Prerequisites

- Python 3.12+ (tested on Python 3.14.4)
- Node.js 24+ and npm
- A Google Gemini API key

## Clone

```bash
git clone https://github.com/theantiz/playground.git
cd playground
```

## 1. Backend Setup (FastAPI + RAG)

Create a virtual environment, install dependencies, and configure your Gemini API key:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` and set `GOOGLE_API_KEY=...`.

Run the FastAPI development server:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

### API Endpoints

- `GET /api/health` — Backend status, configured models, and indexed document count
- `GET /api/documents` — List indexed documents and chunk counts
- `POST /api/documents/upload` — Upload and index `.pdf`, `.txt`, `.md`, or `.docx` files
- `DELETE /api/documents/{doc_id}` — Remove a document's chunks from ChromaDB
- `POST /api/chat` — Query indexed documents and return an answer with source citations

Interactive OpenAPI docs are available at `http://localhost:8000/docs`.

## 2. Frontend Setup (Next.js)

From `frontend/`, copy the environment template, install dependencies, and start the dev server:

```powershell
cd frontend
Copy-Item .env.example .env.local
npm install
npm run dev
```

Open `http://localhost:3000` in your browser.

## 3. Running Tests & Checks

Backend unit/API tests (`backend/`):

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Frontend lint and production build (`frontend/`):

```powershell
npm run lint
npm run build
```

## Project Structure

```text
playground/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entrypoint & CORS setup
│   │   ├── config.py            # Environment-backed settings
│   │   ├── dependencies.py      # Service dependency providers
│   │   ├── schemas.py           # Pydantic request/response models
│   │   ├── routers/             # health, documents, chat endpoints
│   │   └── services/rag_service.py  # Extraction, chunking, ChromaDB & Gemini Q&A
│   ├── tests/test_api.py
│   ├── .env.example
│   └── requirements.txt
└── frontend/
    ├── src/app/globals.css      # Monochrome light & grey CSS theme tokens
    ├── src/app/layout.tsx
    ├── src/app/page.tsx
    ├── src/components/RagWorkspace.tsx
    ├── src/lib/api.ts
    └── .env.example
```
