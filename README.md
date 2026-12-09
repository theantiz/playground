# Playground — FastAPI + Next.js RAG Workspace

A full-stack Retrieval-Augmented Generation (RAG) workspace built with a monochrome light & grey UI:

- **Backend (`backend/`)**: FastAPI, LangChain, ChromaDB (persistent local vector store), Google Gemini (`langchain-google-genai` / `google-genai`), and document parsers (`pypdf`, `pymupdf`, `python-docx`).
- **Frontend (`frontend/`)**: Next.js (App Router, TypeScript), Tailwind CSS, `lucide-react`, and `react-markdown`.

## Prerequisites

- Python 3.14 (using `backend/.venv`)
- Node.js 24+ and npm
- A Google Gemini API key

## 1. Backend Setup (FastAPI + RAG)

Create `backend/.env` from the example file and add your Gemini API key:

```powershell
Copy-Item backend\.env.example backend\.env
```

Edit `backend/.env` and set `GOOGLE_API_KEY=...`.

Run the FastAPI development server from `backend/`:

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

API endpoints:
- `GET /api/health` — Backend status, configured models, and indexed chunk count
- `GET /api/documents` — List indexed documents and chunk counts
- `POST /api/documents/upload` — Upload and index `.pdf`, `.txt`, `.md`, or `.docx` files
- `DELETE /api/documents/{doc_id}` — Remove a document's chunks from ChromaDB
- `POST /api/chat` — Query indexed documents and return an answer with source citations

Interactive API docs are available at `http://localhost:8000/docs`.

## 2. Frontend Setup (Next.js)

`frontend/.env.local` is preconfigured with `NEXT_PUBLIC_API_URL=http://localhost:8000`.

Run the Next.js development server from `frontend/`:

```powershell
cd frontend
npm run dev
```

Open `http://localhost:3000` in your browser.
