// Types mirroring the rag_lab FastAPI response shapes (see src/rag_lab/main.py,
// runner.py, store.py, generation.py, gate.py).

export interface RetrievalConfig {
  name: string;
  chunk_strategy: string;
  chunk_size: number;
  overlap: number;
  top_k: number;
}

export interface RetrievedChunk {
  id: string;
  content: string;
  score: number;
  metadata?: Record<string, unknown>;
}

export interface JudgeResult {
  passed: boolean;
  score: number;
  reason: string;
}

export interface QuestionResult {
  query: string;
  hit_rate: number;
  groundedness: number;
  citation_coverage: number;
  answer: string;
  citations: string[];
  retrieved: RetrievedChunk[];
  judges: Record<string, JudgeResult>;
}

export interface RunMetrics {
  avg_hit_rate: number;
  avg_groundedness: number;
  avg_citation_coverage: number;
  questions: number;
}

export interface Telemetry {
  total_requests: number;
  total_tokens?: number;
  input_tokens?: number;
  output_tokens?: number;
  estimated_cost: number;
  average_latency_ms: number;
  p50_latency_ms?: number;
  p95_latency_ms?: number;
  p99_latency_ms?: number;
  error_rate?: number;
  cost_by_model?: Record<string, number>;
  cost_by_prompt_version?: Record<string, number>;
}

// Full payload from EvalRun.to_dict() (POST /eval/run, also nested under a record's
// `payload` and inside compare baseline/candidate).
export interface EvalRunPayload {
  strategy: string;
  config: RetrievalConfig | Record<string, unknown>;
  results: QuestionResult[];
  metrics: RunMetrics;
  telemetry: Telemetry;
  report?: string;
  id?: string;
}

// A flat run summary returned by GET /eval/results (store.list_runs) and the top-level
// record from GET /eval/results/{id} (which additionally carries `payload`).
export interface EvalRunSummary {
  id: string;
  created_at: string | null;
  strategy: string;
  questions: number;
  avg_hit_rate: number;
  avg_groundedness: number;
  avg_citation_coverage: number;
  estimated_cost_usd: number;
  avg_latency_ms: number;
  config: RetrievalConfig | Record<string, unknown>;
}

export interface EvalRunRecord extends EvalRunSummary {
  payload: EvalRunPayload;
}

export interface ResultsListResponse {
  runs: EvalRunSummary[];
}

// GET /eval/compare and POST /eval/compare -> StrategyComparison.to_dict()
export interface StrategyComparison {
  baseline: EvalRunPayload;
  candidate: EvalRunPayload;
  deltas: {
    avg_hit_rate: number;
    avg_groundedness: number;
    avg_citation_coverage: number;
  };
  winner: string;
}

// POST /ingest
export interface IngestRequestDoc {
  content: string;
  id?: string;
  source?: string;
}

export interface IngestResponse {
  status: string;
  total_chunks: number;
  documents?: number;
  chunks?: number;
  [key: string]: unknown;
}

// POST /query
export interface QueryResponse {
  query: string;
  answer: string;
  citations: string[];
  retrieved_chunks: RetrievedChunk[];
  telemetry?: Telemetry | null;
}

// GET /health
export interface HealthCheck {
  status: string;
  service: string;
  dependencies: Record<string, string>;
}

// Client-side derived: CI regression gate (mirrors rag_lab.gate.check_regression).
export interface GateComparison {
  baseline: number;
  current: number;
  delta: number;
}

export interface GateMetric extends GateComparison {
  metric: string;
  regressed: boolean;
}

export interface GateResult {
  passed: boolean;
  threshold: number;
  metrics: GateMetric[];
  regressions: GateMetric[];
}

// Client-side derived: failure taxonomy bucket.
export interface FailureBucket {
  category: string;
  label: string;
  count: number;
  description: string;
  queries: string[];
}
