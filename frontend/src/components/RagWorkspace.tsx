"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  AlertCircle,
  BookOpen,
  ChevronDown,
  ChevronUp,
  FileText,
  Loader2,
  Send,
  Sparkles,
  Trash2,
  Upload,
} from "lucide-react";
import {
  checkHealth,
  deleteDocument,
  DocumentItem,
  HealthStatus,
  listDocuments,
  sendChatMessage,
  SourceChunk,
  uploadDocument,
} from "@/lib/api";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: SourceChunk[];
  error?: boolean;
}

export default function RagWorkspace() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [backendError, setBackendError] = useState<string | null>(null);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [expandedSources, setExpandedSources] = useState<Record<string, boolean>>({});

  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const chatEndRef = useRef<HTMLDivElement | null>(null);

  const refreshStatus = useCallback(async () => {
    try {
      const [h, docs] = await Promise.all([checkHealth(), listDocuments()]);
      setHealth(h);
      setDocuments(docs);
      setBackendError(null);
    } catch (err) {
      setHealth(null);
      setBackendError(
        err instanceof Error ? err.message : "Cannot reach FastAPI backend"
      );
    }
  }, []);

  useEffect(() => {
    refreshStatus();
  }, [refreshStatus]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isSending]);

  async function handleFileSelect(files: FileList | null) {
    if (!files || files.length === 0) return;
    setIsUploading(true);
    setUploadError(null);
    try {
      for (const file of Array.from(files)) {
        await uploadDocument(file);
      }
      await refreshStatus();
    } catch (err) {
      setUploadError(
        err instanceof Error ? err.message : "Failed to upload document"
      );
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  async function handleDelete(docId: string) {
    try {
      await deleteDocument(docId);
      await refreshStatus();
    } catch (err) {
      setUploadError(
        err instanceof Error ? err.message : "Failed to delete document"
      );
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || isSending) return;

    const userMsg: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: trimmed,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setIsSending(true);

    try {
      const res = await sendChatMessage(trimmed);
      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: res.answer,
          sources: res.sources,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content:
            err instanceof Error
              ? err.message
              : "Something went wrong querying the RAG backend.",
          error: true,
        },
      ]);
    } finally {
      setIsSending(false);
    }
  }

  function toggleSources(messageId: string) {
    setExpandedSources((prev) => ({ ...prev, [messageId]: !prev[messageId] }));
  }

  return (
    <div className="flex h-screen flex-col bg-canvas text-ink md:flex-row">
      {/* Sidebar: Knowledge Base */}
      <aside className="flex w-full shrink-0 flex-col border-b border-border bg-surface p-4 md:w-80 md:border-b-0 md:border-r">
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent text-accent-fg">
              <BookOpen className="h-4 w-4" />
            </div>
            <div>
              <h1 className="text-base font-semibold leading-tight tracking-tight text-ink">
                Playground
              </h1>
              <p className="text-[11px] font-medium text-subtle">
                RAG Knowledge Base
              </p>
            </div>
          </div>
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border border-border-strong px-2.5 py-0.5 text-xs font-medium ${
              health
                ? "bg-surface-subtle text-ink"
                : "bg-surface-hover/70 text-muted"
            }`}
          >
            <span
              className={`h-1.5 w-1.5 rounded-full ${
                health ? "bg-accent" : "bg-placeholder"
              }`}
            />
            {health ? "API Online" : "Offline"}
          </span>
        </div>

        {health && !health.api_key_configured && (
          <div className="mb-4 flex items-start gap-2 rounded-lg border border-border-strong bg-surface-subtle p-3 text-xs text-ink-secondary">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-muted" />
            <div>
              Set <code className="font-mono font-semibold">GOOGLE_API_KEY</code>{" "}
              in <code className="font-mono">backend/.env</code> to enable
              Gemini embeddings and chat.
            </div>
          </div>
        )}

        {backendError && (
          <div className="mb-4 flex items-start gap-2 rounded-lg border border-border-strong bg-surface-subtle p-3 text-xs text-ink-secondary">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-muted" />
            <div>
              <p className="font-medium text-ink">Backend unreachable</p>
              <p className="mt-0.5 text-muted">{backendError}</p>
            </div>
          </div>
        )}

        {/* Upload */}
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.txt,.md,.docx"
          className="hidden"
          onChange={(e) => handleFileSelect(e.target.files)}
        />
        <button
          type="button"
          onClick={() => fileInputRef.current?.click()}
          disabled={isUploading}
          className="flex w-full items-center justify-center gap-2 rounded-lg border border-dashed border-border-strong bg-surface-muted px-4 py-3 text-sm font-medium text-ink-secondary transition hover:border-border-focus hover:bg-surface-subtle hover:text-ink disabled:opacity-50"
        >
          {isUploading ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin text-ink-secondary" />
              Indexing document...
            </>
          ) : (
            <>
              <Upload className="h-4 w-4 text-muted" />
              Upload PDF, TXT, MD, DOCX
            </>
          )}
        </button>

        {uploadError && (
          <p className="mt-2 rounded-md border border-border-strong bg-surface-subtle px-2.5 py-1.5 text-xs text-ink-secondary">
            {uploadError}
          </p>
        )}

        {/* Document List */}
        <div className="mt-5 flex-1 overflow-y-auto">
          <div className="mb-2 flex items-center justify-between text-xs font-medium uppercase tracking-wider text-subtle">
            <span>Indexed Documents</span>
            <span>{documents.length}</span>
          </div>

          {documents.length === 0 ? (
            <p className="rounded-lg border border-border bg-surface-muted p-3 text-xs text-subtle">
              No documents indexed yet. Upload a file to populate ChromaDB.
            </p>
          ) : (
            <ul className="space-y-2">
              {documents.map((doc) => (
                <li
                  key={doc.doc_id}
                  className="flex items-center justify-between gap-2 rounded-lg border border-border bg-surface-muted px-3 py-2 text-sm transition hover:border-border-strong"
                >
                  <div className="flex min-w-0 items-center gap-2">
                    <FileText className="h-4 w-4 shrink-0 text-subtle" />
                    <div className="min-w-0">
                      <p className="truncate font-medium text-ink">
                        {doc.filename}
                      </p>
                      <p className="text-xs text-subtle">
                        {doc.chunk_count} chunks
                      </p>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleDelete(doc.doc_id)}
                    aria-label={`Delete ${doc.filename}`}
                    className="rounded p-1 text-placeholder transition hover:bg-surface-hover hover:text-ink"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>

        {health && (
          <div className="mt-4 space-y-0.5 border-t border-border pt-3 text-xs text-subtle">
            <div>Chat: {health.chat_model}</div>
            <div>Embed: {health.embedding_model}</div>
            <div>Vector DB: {health.vector_store}</div>
          </div>
        )}
      </aside>

      {/* Main Chat Panel */}
      <main className="flex flex-1 flex-col overflow-hidden bg-surface-muted">
        <div className="flex-1 overflow-y-auto p-4 md:p-6">
          {messages.length === 0 ? (
            <div className="mx-auto flex h-full max-w-2xl flex-col items-center justify-center text-center">
              <div className="mb-4 rounded-2xl border border-border bg-surface p-3.5 text-ink shadow-2xs">
                <Sparkles className="h-7 w-7" />
              </div>
              <h2 className="text-xl font-semibold tracking-tight text-ink">
                Playground RAG Assistant
              </h2>
              <p className="mt-2 max-w-md text-sm text-muted">
                Powered by FastAPI, LangChain, ChromaDB, and Google Gemini.
                Upload documents on the left and ask questions below.
              </p>
            </div>
          ) : (
            <div className="mx-auto max-w-3xl space-y-5">
              {messages.map((msg) => {
                const isOpen = !!expandedSources[msg.id];
                return (
                  <div
                    key={msg.id}
                    className={`flex flex-col ${
                      msg.role === "user" ? "items-end" : "items-start"
                    }`}
                  >
                    <div
                      className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                        msg.role === "user"
                          ? "bg-accent text-accent-fg"
                          : msg.error
                            ? "border border-border-strong bg-surface-subtle text-ink"
                            : "border border-border bg-surface text-ink shadow-2xs"
                      }`}
                    >
                      {msg.role === "user" ? (
                        <p className="whitespace-pre-wrap">{msg.content}</p>
                      ) : (
                        <div className="markdown-body">
                          <ReactMarkdown remarkPlugins={[remarkGfm]}>
                            {msg.content}
                          </ReactMarkdown>
                        </div>
                      )}
                    </div>

                    {msg.sources && msg.sources.length > 0 && (
                      <div className="mt-2 max-w-[85%]">
                        <button
                          type="button"
                          onClick={() => toggleSources(msg.id)}
                          className="inline-flex items-center gap-1 text-xs font-medium text-subtle hover:text-ink"
                        >
                          {isOpen ? (
                            <ChevronUp className="h-3.5 w-3.5" />
                          ) : (
                            <ChevronDown className="h-3.5 w-3.5" />
                          )}
                          {msg.sources.length} retrieved source
                          {msg.sources.length === 1 ? "" : "s"}
                        </button>

                        {isOpen && (
                          <div className="mt-2 space-y-2">
                            {msg.sources.map((src, idx) => (
                              <div
                                key={`${msg.id}-src-${idx}`}
                                className="rounded-lg border border-border bg-surface p-2.5 text-xs"
                              >
                                <div className="mb-1 font-medium text-ink-secondary">
                                  {src.filename}
                                  {src.page != null ? ` (page ${src.page})` : ""}
                                </div>
                                <p className="text-muted">{src.snippet}</p>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}

              {isSending && (
                <div className="flex items-center gap-2 text-sm text-subtle">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Searching ChromaDB & generating answer...
                </div>
              )}
              <div ref={chatEndRef} />
            </div>
          )}
        </div>

        {/* Input Form */}
        <form
          onSubmit={handleSubmit}
          className="border-t border-border bg-surface p-4"
        >
          <div className="mx-auto flex max-w-3xl items-center gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a question about your uploaded documents..."
              disabled={isSending}
              className="flex-1 rounded-xl border border-border-strong bg-surface-muted px-4 py-2.5 text-sm text-ink placeholder:text-placeholder outline-none transition focus:border-border-focus focus:bg-surface"
            />
            <button
              type="submit"
              disabled={isSending || !input.trim()}
              className="inline-flex items-center gap-1.5 rounded-xl bg-accent px-4 py-2.5 text-sm font-medium text-accent-fg transition hover:bg-accent-hover disabled:opacity-40"
            >
              <Send className="h-4 w-4" />
              Send
            </button>
          </div>
        </form>
      </main>
    </div>
  );
}
