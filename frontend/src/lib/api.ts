export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/+$/, "") ||
  "http://localhost:8000";

export interface HealthStatus {
  status: string;
  api_key_configured: boolean;
  chat_model: string;
  embedding_model: string;
  vector_store: string;
  document_count: number;
}

export interface DocumentItem {
  doc_id: string;
  filename: string;
  chunk_count: number;
}

export interface UploadResponse {
  doc_id: string;
  filename: string;
  chunk_count: number;
  message: string;
}

export interface SourceChunk {
  doc_id: string;
  filename: string;
  page?: number | null;
  snippet: string;
}

export interface ChatResponse {
  answer: string;
  sources: SourceChunk[];
}

async function parseError(res: Response): Promise<string> {
  try {
    const data = await res.json();
    if (typeof data?.detail === "string") return data.detail;
  } catch {
    // Fall back to status text when body is not JSON.
  }
  return `Request failed (${res.status} ${res.statusText})`;
}

export async function checkHealth(): Promise<HealthStatus> {
  const res = await fetch(`${API_BASE_URL}/api/health`, { cache: "no-store" });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function listDocuments(): Promise<DocumentItem[]> {
  const res = await fetch(`${API_BASE_URL}/api/documents`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(await parseError(res));
  const data = await res.json();
  return data.documents ?? [];
}

export async function uploadDocument(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${API_BASE_URL}/api/documents/upload`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}

export async function deleteDocument(docId: string): Promise<void> {
  const res = await fetch(
    `${API_BASE_URL}/api/documents/${encodeURIComponent(docId)}`,
    { method: "DELETE" }
  );
  if (!res.ok) throw new Error(await parseError(res));
}

export async function sendChatMessage(
  question: string,
  topK = 4
): Promise<ChatResponse> {
  const res = await fetch(`${API_BASE_URL}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, top_k: topK }),
  });
  if (!res.ok) throw new Error(await parseError(res));
  return res.json();
}
