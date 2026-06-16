// Client-side derived analytics over eval-run payloads. The backend exposes the gate
// logic (rag_lab.gate.check_regression) and failure semantics (per-question judges) but
// not as HTTP endpoints, so the dashboard derives them from the run payload it already
// has — keeping the math identical to the Python implementation.

import type {
  EvalRunPayload,
  FailureBucket,
  GateMetric,
  GateResult,
  QuestionResult,
} from "@/types";
import { BASELINE_METRICS } from "./mockData";

export const TRACKED_METRICS = [
  "avg_hit_rate",
  "avg_groundedness",
  "avg_citation_coverage",
] as const;

const METRIC_LABELS: Record<string, string> = {
  avg_hit_rate: "Hit rate",
  avg_groundedness: "Groundedness",
  avg_citation_coverage: "Citation coverage",
};

export function metricLabel(key: string): string {
  return METRIC_LABELS[key] ?? key;
}

// Mirrors rag_lab.gate.check_regression: a metric regresses when
// current < baseline - threshold.
export function computeGate(
  current: Record<string, number>,
  baseline: Record<string, number> = BASELINE_METRICS,
  threshold = 0.05,
): GateResult {
  const metrics: GateMetric[] = [];
  for (const key of TRACKED_METRICS) {
    if (!(key in baseline) || current[key] === undefined) continue;
    const base = Number(baseline[key]);
    const cur = Number(current[key]);
    const delta = round6(cur - base);
    metrics.push({
      metric: key,
      baseline: base,
      current: cur,
      delta,
      regressed: cur < base - threshold,
    });
  }
  const regressions = metrics.filter((m) => m.regressed);
  return { passed: regressions.length === 0, threshold, metrics, regressions };
}

// Failure taxonomy: classify each question by its dominant failure mode so the
// dashboard can show *why* a run loses quality, not just the aggregate number.
const TAXONOMY: { category: string; label: string; description: string }[] = [
  {
    category: "retrieval_miss",
    label: "Retrieval miss",
    description: "The gold context was not among the retrieved chunks (hit rate = 0).",
  },
  {
    category: "partial_retrieval",
    label: "Partial retrieval",
    description: "Some but not all gold contexts were retrieved (0 < hit rate < 1).",
  },
  {
    category: "hallucination",
    label: "Low groundedness",
    description: "The answer drifts from the retrieved sources (groundedness below 0.7).",
  },
  {
    category: "missing_citations",
    label: "Missing citations",
    description: "The answer lacks citations that trace back to retrieved chunks.",
  },
  {
    category: "clean",
    label: "Passing",
    description: "All judges passed for this question.",
  },
];

function classify(q: QuestionResult): string {
  if (q.hit_rate <= 0) return "retrieval_miss";
  if (q.hit_rate < 1) return "partial_retrieval";
  if (q.groundedness < 0.7) return "hallucination";
  if (q.citation_coverage < 0.5) return "missing_citations";
  return "clean";
}

export function computeFailureTaxonomy(results: QuestionResult[]): FailureBucket[] {
  const buckets: Record<string, string[]> = {};
  for (const q of results) {
    const cat = classify(q);
    (buckets[cat] ??= []).push(q.query);
  }
  return TAXONOMY.map((t) => ({
    category: t.category,
    label: t.label,
    description: t.description,
    count: buckets[t.category]?.length ?? 0,
    queries: buckets[t.category] ?? [],
  }));
}

export function metricsFromPayload(payload: EvalRunPayload): Record<string, number> {
  return {
    avg_hit_rate: payload.metrics.avg_hit_rate,
    avg_groundedness: payload.metrics.avg_groundedness,
    avg_citation_coverage: payload.metrics.avg_citation_coverage,
  };
}

export function pct(value: number): string {
  return `${Math.round(value * 100)}%`;
}

export function pct1(value: number): string {
  return `${(value * 100).toFixed(1)}%`;
}

export function formatCost(usd: number): string {
  if (usd === 0) return "$0.00";
  if (usd < 0.01) return `$${usd.toFixed(6)}`;
  return `$${usd.toFixed(4)}`;
}

export function formatDate(iso: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

// Color tier for a 0..1 score (shared by badges across the app).
export type ScoreTier = "high" | "mid" | "low";

export function scoreTier(score: number): ScoreTier {
  if (score >= 0.8) return "high";
  if (score >= 0.5) return "mid";
  return "low";
}

function round6(n: number): number {
  return Math.round(n * 1e6) / 1e6;
}
