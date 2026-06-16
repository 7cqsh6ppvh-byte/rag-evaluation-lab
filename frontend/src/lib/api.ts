// Typed API client for the RAG Evaluation Lab FastAPI backend.
//
// Demo mode (critical): every method targets the live API first, and on ANY network /
// fetch failure transparently falls back to bundled mock data so the whole UI is
// explorable offline. A successful live call clears demo mode; a fallback sets it, and
// the visible "Demo mode" indicator (see DemoModeBadge) reacts to that state.

import type {
  EvalRunPayload,
  EvalRunRecord,
  EvalRunSummary,
  HealthCheck,
  IngestRequestDoc,
  IngestResponse,
  QueryResponse,
  ResultsListResponse,
  StrategyComparison,
} from "@/types";
import { setDemoMode } from "./demoMode";
import {
  MOCK_HEALTH,
  mockCompare,
  mockGetRun,
  mockIngest,
  mockListRuns,
  mockQuery,
  mockRunEval,
} from "./mockData";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// Short timeout so an unreachable backend fails fast and we fall back to demo data.
const REQUEST_TIMEOUT_MS = 4000;

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function rawRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    const response = await fetch(`${API_BASE}${path}`, {
      headers: { "Content-Type": "application/json", ...options.headers },
      signal: controller.signal,
      ...options,
    });
    if (!response.ok) {
      const body = await response
        .json()
        .catch(() => ({ detail: response.statusText }));
      throw new ApiError(body.detail || `API error: ${response.status}`, response.status);
    }
    return (await response.json()) as T;
  } finally {
    clearTimeout(timer);
  }
}

// Run `live`; on network/timeout failure use `fallback` and flip on demo mode. A
// genuine API error (4xx/5xx) is rethrown so callers can show real error states.
async function withFallback<T>(
  live: () => Promise<T>,
  fallback: () => T,
): Promise<T> {
  try {
    const result = await live();
    setDemoMode(false);
    return result;
  } catch (err) {
    if (err instanceof ApiError) {
      // The backend answered with an error — surface it, stay in live mode.
      throw err;
    }
    // Network error, timeout, abort, or CORS — fall back to bundled demo data.
    setDemoMode(true);
    return fallback();
  }
}

export const api = {
  baseUrl: API_BASE,

  async listRuns(): Promise<EvalRunSummary[]> {
    const data = await withFallback(
      () => rawRequest<ResultsListResponse>("/eval/results"),
      () => ({ runs: mockListRuns() }),
    );
    return data.runs ?? [];
  },

  async getRun(runId: string): Promise<EvalRunRecord> {
    return withFallback(
      () => rawRequest<EvalRunRecord>(`/eval/results/${encodeURIComponent(runId)}`),
      () => {
        const run = mockGetRun(runId);
        if (!run) throw new ApiError(`Run '${runId}' not found`, 404);
        return run;
      },
    );
  },

  async compare(strategyA = "semantic", strategyB = "fixed"): Promise<StrategyComparison> {
    const params = new URLSearchParams({ strategy_a: strategyA, strategy_b: strategyB });
    return withFallback(
      () => rawRequest<StrategyComparison>(`/eval/compare?${params}`),
      () => mockCompare(strategyA, strategyB),
    );
  },

  async runEval(strategyName: string): Promise<EvalRunPayload> {
    const body = JSON.stringify({
      // Empty queries -> the live backend loads its bundled golden dataset + sample
      // corpus and evaluates those (see POST /eval/run). When the backend is
      // unreachable, withFallback flips on demo mode and mockRunEval serves the run.
      queries: [],
      strategy_name: strategyName,
      persist: true,
    });
    return withFallback(
      () => rawRequest<EvalRunPayload>("/eval/run", { method: "POST", body }),
      () => mockRunEval(strategyName),
    );
  },

  async query(query: string, k = 3): Promise<QueryResponse> {
    return withFallback(
      () =>
        rawRequest<QueryResponse>("/query", {
          method: "POST",
          body: JSON.stringify({ query, k }),
        }),
      () => mockQuery(query),
    );
  },

  async ingest(documents: IngestRequestDoc[]): Promise<IngestResponse> {
    return withFallback(
      () =>
        rawRequest<IngestResponse>("/ingest", {
          method: "POST",
          body: JSON.stringify({ documents, strategy: "semantic", reset: true }),
        }),
      () => mockIngest(documents.length),
    );
  },

  async health(): Promise<HealthCheck> {
    return withFallback(
      () => rawRequest<HealthCheck>("/health"),
      () => MOCK_HEALTH,
    );
  },
};
