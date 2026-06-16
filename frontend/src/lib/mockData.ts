// Bundled mock data so every view is fully explorable with NO backend running.
// Shapes mirror the rag_lab FastAPI responses exactly (see src/types/index.ts).

import type {
  EvalRunPayload,
  EvalRunRecord,
  EvalRunSummary,
  HealthCheck,
  IngestResponse,
  QueryResponse,
  QuestionResult,
  RetrievedChunk,
  StrategyComparison,
} from "@/types";

const GOLDENS: { query: string; gold: string }[] = [
  {
    query: "What is RAG?",
    gold:
      "Retrieval-Augmented Generation (RAG) is a technique that enhances LLM outputs by retrieving relevant documents before generating responses.",
  },
  {
    query: "How does vector search work?",
    gold:
      "Vector search converts text into high-dimensional embeddings and finds nearest neighbors using cosine similarity or Euclidean distance.",
  },
  {
    query: "What is pgvector?",
    gold:
      "pgvector is a PostgreSQL extension that adds vector similarity search capabilities, supporting IVFFlat and HNSW indexes.",
  },
  {
    query: "Explain chunking strategies",
    gold:
      "Chunking strategies include fixed-size sliding windows, sentence-based splitting, paragraph-based splitting, and recursive character splitting.",
  },
  {
    query: "What is a hallucination in LLMs?",
    gold:
      "Hallucination occurs when an LLM generates factually incorrect or unsupported information not present in its training data or retrieval context.",
  },
  {
    query: "How do embeddings work?",
    gold:
      "Embeddings are dense vector representations of text where semantically similar texts map to nearby points in the vector space.",
  },
  {
    query: "What is hybrid search?",
    gold:
      "Hybrid search combines keyword-based retrieval (BM25) with vector similarity search to improve recall for both exact matches and semantic similarity.",
  },
  {
    query: "Explain cosine similarity",
    gold:
      "Cosine similarity measures the cosine of the angle between two vectors, ranging from -1 to 1, with 1 indicating identical direction.",
  },
  {
    query: "What is a citation in RAG?",
    gold:
      "A citation in RAG is a reference to the source document or chunk that supports an LLM's generated answer, enabling users to verify factual claims.",
  },
  {
    query: "How to evaluate RAG systems?",
    gold:
      "RAG systems are evaluated on retrieval quality (hit rate, MRR), answer groundedness, citation accuracy, faithfulness, and relevance.",
  },
];

function clamp01(n: number): number {
  return Math.max(0, Math.min(1, Math.round(n * 1e6) / 1e6));
}

function buildChunk(content: string, score: number, id: string): RetrievedChunk {
  return { id, content, score: Math.round(score * 1e6) / 1e6, metadata: { source: "sample_corpus" } };
}

// Deterministic per-question result builder; `quality` (0..1) shifts the scores so
// strategies feel distinct.
function buildQuestion(
  index: number,
  quality: number,
  strategyName: string,
): QuestionResult {
  const g = GOLDENS[index];
  // Seeded pseudo-variation so different questions look different but stay stable.
  const seed = (index * 7 + strategyName.length * 3) % 11;
  const hit = clamp01(quality * (0.55 + (seed % 5) * 0.11));
  const grounded = clamp01(0.62 + quality * 0.3 - (seed % 3) * 0.04);
  const hasCitations = hit > 0.2;
  const citationCoverage = hasCitations ? clamp01(0.5 + quality * 0.45 - (seed % 4) * 0.05) : 0;
  const retrieved: RetrievedChunk[] = [
    buildChunk(g.gold, 0.6 + quality * 0.35, `${g.query.slice(0, 6)}-0`),
    buildChunk(
      "Related background context about retrieval pipelines and embeddings.",
      0.4 + quality * 0.2,
      `${g.query.slice(0, 6)}-1`,
    ),
    buildChunk(
      "Supplementary note on evaluation harnesses and metrics.",
      0.3 + quality * 0.15,
      `${g.query.slice(0, 6)}-2`,
    ),
  ];
  const answer =
    hit > 0.2
      ? `Based on retrieved sources: ${g.gold.slice(0, 80)}...`
      : "I do not have sufficient information.";
  const citations = hasCitations ? retrieved.map((r) => r.content.slice(0, 30)) : [];
  return {
    query: g.query,
    hit_rate: hit,
    groundedness: grounded,
    citation_coverage: citationCoverage,
    answer,
    citations,
    retrieved,
    judges: {
      retrieval_hit_rate: {
        passed: hit >= 0.5,
        score: hit,
        reason: `hit_rate=${hit.toFixed(3)} over 1 gold context(s)`,
      },
      answer_groundedness: {
        passed: grounded >= 0.7,
        score: grounded,
        reason: `groundedness=${grounded.toFixed(3)}`,
      },
      citation_coverage: {
        passed: hasCitations && citationCoverage >= 0.5,
        score: citationCoverage,
        reason: `coverage=${citationCoverage.toFixed(3)}, citations=${citations.length}, has_markers=${hasCitations}`,
      },
    },
  };
}

function avg(nums: number[]): number {
  if (!nums.length) return 0;
  return Math.round((nums.reduce((a, b) => a + b, 0) / nums.length) * 1e6) / 1e6;
}

function buildPayload(
  strategyName: string,
  chunkStrategy: string,
  quality: number,
  count = GOLDENS.length,
): EvalRunPayload {
  const results = Array.from({ length: count }, (_, i) =>
    buildQuestion(i, quality, strategyName),
  );
  const metrics = {
    avg_hit_rate: avg(results.map((r) => r.hit_rate)),
    avg_groundedness: avg(results.map((r) => r.groundedness)),
    avg_citation_coverage: avg(results.map((r) => r.citation_coverage)),
    questions: results.length,
  };
  const requests = count;
  const cost = Math.round(requests * 0.00012 * 1e6) / 1e6;
  return {
    strategy: strategyName,
    config: {
      name: strategyName,
      chunk_strategy: chunkStrategy,
      chunk_size: chunkStrategy === "fixed" ? 256 : 512,
      overlap: 64,
      top_k: 3,
    },
    results,
    metrics,
    telemetry: {
      total_requests: requests,
      total_tokens: requests * 180,
      input_tokens: requests * 140,
      output_tokens: requests * 40,
      estimated_cost: cost,
      average_latency_ms: Math.round((120 + quality * 40) * 100) / 100,
      p50_latency_ms: 110,
      p95_latency_ms: Math.round((180 + quality * 30) * 100) / 100,
      p99_latency_ms: 240,
      error_rate: 0,
      cost_by_model: { "gpt-4o-mini": cost },
      cost_by_prompt_version: { unversioned: cost },
    },
  };
}

function summaryFromPayload(
  id: string,
  createdAt: string,
  payload: EvalRunPayload,
): EvalRunSummary {
  return {
    id,
    created_at: createdAt,
    strategy: payload.strategy,
    questions: payload.metrics.questions,
    avg_hit_rate: payload.metrics.avg_hit_rate,
    avg_groundedness: payload.metrics.avg_groundedness,
    avg_citation_coverage: payload.metrics.avg_citation_coverage,
    estimated_cost_usd: payload.telemetry.estimated_cost,
    avg_latency_ms: payload.telemetry.average_latency_ms,
    config: payload.config,
  };
}

// A small history of runs demonstrating improvement, a regression, and a fix.
const RUN_DEFS: { id: string; daysAgo: number; strategy: string; chunk: string; quality: number }[] = [
  { id: "run_semantic_v3", daysAgo: 0, strategy: "semantic-v3", chunk: "semantic", quality: 0.92 },
  { id: "run_recursive", daysAgo: 1, strategy: "recursive-512", chunk: "recursive", quality: 0.86 },
  { id: "run_fixed_regress", daysAgo: 2, strategy: "fixed-256", chunk: "fixed", quality: 0.58 },
  { id: "run_semantic_v2", daysAgo: 4, strategy: "semantic-v2", chunk: "semantic", quality: 0.81 },
  { id: "run_baseline", daysAgo: 7, strategy: "baseline", chunk: "fixed", quality: 0.74 },
];

function isoDaysAgo(days: number): string {
  const d = new Date("2026-06-15T12:00:00.000Z");
  d.setUTCDate(d.getUTCDate() - days);
  return d.toISOString();
}

export const MOCK_RECORDS: EvalRunRecord[] = RUN_DEFS.map((def) => {
  const payload = buildPayload(def.strategy, def.chunk, def.quality);
  payload.id = def.id;
  payload.report = buildReport(payload);
  const createdAt = isoDaysAgo(def.daysAgo);
  return { ...summaryFromPayload(def.id, createdAt, payload), payload };
});

function buildReport(payload: EvalRunPayload): string {
  const m = payload.metrics;
  const t = payload.telemetry;
  const rows = payload.results
    .map(
      (r) =>
        `| ${r.query} | ${r.hit_rate.toFixed(2)} | ${r.groundedness.toFixed(2)} | ${r.citation_coverage.toFixed(2)} |`,
    )
    .join("\n");
  return [
    `# RAG Evaluation Run: ${payload.strategy}`,
    "",
    "## Aggregate Metrics",
    "",
    `- Questions: ${m.questions}`,
    `- Avg hit rate: ${m.avg_hit_rate.toFixed(3)}`,
    `- Avg groundedness: ${m.avg_groundedness.toFixed(3)}`,
    `- Avg citation coverage: ${m.avg_citation_coverage.toFixed(3)}`,
    "",
    "## Cost & Latency",
    "",
    `- Total requests: ${t.total_requests}`,
    `- Estimated cost (USD): ${t.estimated_cost.toFixed(6)}`,
    `- Avg latency (ms): ${t.average_latency_ms.toFixed(2)}`,
    `- p95 latency (ms): ${(t.p95_latency_ms ?? 0).toFixed(2)}`,
    "",
    "## Per-Question Results",
    "",
    "| Query | Hit Rate | Groundedness | Citation Coverage |",
    "|---|---|---|---|",
    rows,
  ].join("\n");
}

export function mockListRuns(): EvalRunSummary[] {
  return MOCK_RECORDS.map(({ payload: _payload, ...summary }) => summary);
}

export function mockGetRun(runId: string): EvalRunRecord | null {
  return MOCK_RECORDS.find((r) => r.id === runId) ?? null;
}

// Compare two built-in strategies (mirrors GET /eval/compare).
export function mockCompare(strategyA = "semantic", strategyB = "fixed"): StrategyComparison {
  const qualityFor = (name: string) =>
    name === "semantic" ? 0.9 : name === "recursive" ? 0.84 : name === "sentence" ? 0.8 : 0.62;
  const baseline = buildPayload(strategyA, strategyA, qualityFor(strategyA));
  const candidate = buildPayload(strategyB, strategyB, qualityFor(strategyB));
  const deltas = {
    avg_hit_rate: round6(candidate.metrics.avg_hit_rate - baseline.metrics.avg_hit_rate),
    avg_groundedness: round6(candidate.metrics.avg_groundedness - baseline.metrics.avg_groundedness),
    avg_citation_coverage: round6(
      candidate.metrics.avg_citation_coverage - baseline.metrics.avg_citation_coverage,
    ),
  };
  const scoreA =
    baseline.metrics.avg_hit_rate +
    baseline.metrics.avg_groundedness +
    baseline.metrics.avg_citation_coverage;
  const scoreB =
    candidate.metrics.avg_hit_rate +
    candidate.metrics.avg_groundedness +
    candidate.metrics.avg_citation_coverage;
  const winner = scoreB > scoreA ? strategyB : scoreA > scoreB ? strategyA : "tie";
  return { baseline, candidate, deltas, winner };
}

function round6(n: number): number {
  return Math.round(n * 1e6) / 1e6;
}

export function mockRunEval(strategyName = "ad-hoc-run"): EvalRunPayload {
  const payload = buildPayload(strategyName, "semantic", 0.88);
  payload.id = `run_${Date.now().toString(36)}`;
  payload.report = buildReport(payload);
  return payload;
}

export function mockQuery(query: string): QueryResponse {
  const match = GOLDENS.find((g) => g.query.toLowerCase() === query.toLowerCase());
  const content =
    match?.gold ??
    "Retrieval-Augmented Generation grounds an LLM in retrieved source passages, reducing hallucination by citing evidence.";
  const retrieved: RetrievedChunk[] = [
    buildChunk(content, 0.91, "demo-0"),
    buildChunk("Vector embeddings map semantically similar text to nearby points.", 0.74, "demo-1"),
    buildChunk("Evaluation harnesses score hit rate, groundedness and citation coverage.", 0.68, "demo-2"),
  ];
  return {
    query,
    answer: `Based on retrieved sources: ${content.slice(0, 80)}...`,
    citations: retrieved.map((r) => r.content.slice(0, 30)),
    retrieved_chunks: retrieved,
    telemetry: {
      total_requests: 1,
      estimated_cost: 0.00012,
      average_latency_ms: 132.4,
      p95_latency_ms: 132.4,
      input_tokens: 140,
      output_tokens: 40,
    },
  };
}

export function mockIngest(docCount: number): IngestResponse {
  return {
    status: "ingested",
    documents: docCount,
    chunks: docCount * 4,
    total_chunks: docCount * 4,
  };
}

export const MOCK_HEALTH: HealthCheck = {
  status: "degraded",
  service: "RAG Evaluation Lab",
  dependencies: { database: "offline", redis: "offline" },
};

export const BASELINE_METRICS = {
  avg_hit_rate: 0.4,
  avg_groundedness: 0.807266,
  avg_citation_coverage: 1.0,
};
