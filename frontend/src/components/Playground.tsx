"use client";

import { useState } from "react";
import { Database, Loader2, Search, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import type { IngestResponse, QueryResponse } from "@/types";

const SAMPLE_DOCS = `Retrieval-Augmented Generation (RAG) enhances LLM outputs by retrieving relevant documents before generating responses.
Vector search converts text into high-dimensional embeddings and finds nearest neighbors using cosine similarity.
pgvector is a PostgreSQL extension that adds vector similarity search, supporting IVFFlat and HNSW indexes.`;

// Ingest + query playground: paste documents (one per line) to ingest, then ask a
// question and inspect the grounded answer, citations and retrieved chunks.
export default function Playground() {
  const [docsText, setDocsText] = useState(SAMPLE_DOCS);
  const [ingesting, setIngesting] = useState(false);
  const [ingestResult, setIngestResult] = useState<IngestResponse | null>(null);
  const [ingestError, setIngestError] = useState<string | null>(null);

  const [queryText, setQueryText] = useState("What is RAG?");
  const [querying, setQuerying] = useState(false);
  const [queryResult, setQueryResult] = useState<QueryResponse | null>(null);
  const [queryError, setQueryError] = useState<string | null>(null);

  async function handleIngest() {
    setIngesting(true);
    setIngestError(null);
    try {
      const documents = docsText
        .split("\n")
        .map((line) => line.trim())
        .filter(Boolean)
        .map((content, i) => ({ content, id: `doc-${i + 1}` }));
      const result = await api.ingest(documents);
      setIngestResult(result);
    } catch (err) {
      setIngestError(err instanceof Error ? err.message : "Ingest failed");
    } finally {
      setIngesting(false);
    }
  }

  async function handleQuery() {
    setQuerying(true);
    setQueryError(null);
    try {
      const result = await api.query(queryText.trim());
      setQueryResult(result);
    } catch (err) {
      setQueryError(err instanceof Error ? err.message : "Query failed");
    } finally {
      setQuerying(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2" data-testid="playground">
      <section className="card">
        <h2 className="flex items-center gap-2 text-sm font-semibold text-gray-900">
          <Database className="h-4 w-4 text-brand-600" />
          Ingest
        </h2>
        <p className="mt-1 text-xs text-gray-500">
          One document per line. Chunked &amp; embedded via{" "}
          <code className="rounded bg-gray-100 px-1">POST /ingest</code>.
        </p>
        <textarea
          aria-label="Documents"
          value={docsText}
          onChange={(e) => setDocsText(e.target.value)}
          rows={7}
          className="mt-3 w-full resize-y rounded-lg border border-gray-300 p-3 text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
        />
        <button onClick={handleIngest} disabled={ingesting} className="btn-primary mt-3">
          {ingesting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Ingesting…
            </>
          ) : (
            <>
              <Database className="h-4 w-4" />
              Ingest documents
            </>
          )}
        </button>
        {ingestError && <p className="mt-2 text-xs text-red-600">{ingestError}</p>}
        {ingestResult && (
          <div
            data-testid="ingest-result"
            className="mt-3 rounded-lg border border-green-200 bg-green-50 px-3 py-2 text-xs text-green-800"
          >
            {ingestResult.status} — {ingestResult.total_chunks} total chunks indexed.
          </div>
        )}
      </section>

      <section className="card">
        <h2 className="flex items-center gap-2 text-sm font-semibold text-gray-900">
          <Search className="h-4 w-4 text-brand-600" />
          Query
        </h2>
        <p className="mt-1 text-xs text-gray-500">
          Retrieve chunks and generate a grounded answer via{" "}
          <code className="rounded bg-gray-100 px-1">POST /query</code>.
        </p>
        <div className="mt-3 flex gap-2">
          <input
            aria-label="Query"
            value={queryText}
            onChange={(e) => setQueryText(e.target.value)}
            placeholder="Ask a question…"
            className="flex-1 rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
          />
          <button onClick={handleQuery} disabled={querying} className="btn-primary">
            {querying ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Search className="h-4 w-4" />
            )}
          </button>
        </div>
        {queryError && <p className="mt-2 text-xs text-red-600">{queryError}</p>}
        {queryResult && (
          <div data-testid="query-result" className="mt-4 space-y-3">
            <div className="rounded-lg border border-brand-100 bg-brand-50 p-3">
              <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-brand-700">
                <Sparkles className="h-3.5 w-3.5" />
                Answer
              </div>
              <p className="mt-1 text-sm text-gray-800">{queryResult.answer}</p>
            </div>
            <div>
              <div className="text-xs font-semibold uppercase tracking-wide text-gray-500">
                Retrieved chunks ({queryResult.retrieved_chunks.length})
              </div>
              <ul className="mt-1 space-y-1 text-xs">
                {queryResult.retrieved_chunks.map((c) => (
                  <li
                    key={c.id}
                    className="rounded border border-gray-200 bg-white px-2 py-1.5 text-gray-700"
                  >
                    <span className="mr-2 rounded bg-brand-50 px-1.5 py-0.5 font-mono text-[10px] text-brand-700">
                      {(c.score * 100).toFixed(0)}%
                    </span>
                    {c.content}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
