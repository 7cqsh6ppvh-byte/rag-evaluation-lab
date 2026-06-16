import { describe, it, expect } from "vitest";
import {
  computeFailureTaxonomy,
  computeGate,
  scoreTier,
} from "@/lib/metrics";
import { mockGetRun } from "@/lib/mockData";
import type { QuestionResult } from "@/types";

describe("computeGate", () => {
  it("passes when no metric drops below baseline - threshold", () => {
    const gate = computeGate(
      { avg_hit_rate: 0.9, avg_groundedness: 0.9, avg_citation_coverage: 0.9 },
      { avg_hit_rate: 0.9, avg_groundedness: 0.9, avg_citation_coverage: 0.9 },
      0.05,
    );
    expect(gate.passed).toBe(true);
    expect(gate.regressions).toHaveLength(0);
    expect(gate.metrics).toHaveLength(3);
  });

  it("flags a regression below the threshold (mirrors gate.check_regression)", () => {
    const gate = computeGate(
      { avg_hit_rate: 0.5, avg_groundedness: 0.9, avg_citation_coverage: 0.9 },
      { avg_hit_rate: 0.9, avg_groundedness: 0.9, avg_citation_coverage: 0.9 },
      0.05,
    );
    expect(gate.passed).toBe(false);
    expect(gate.regressions.map((r) => r.metric)).toContain("avg_hit_rate");
  });

  it("does not flag a drop within the threshold", () => {
    const gate = computeGate(
      { avg_hit_rate: 0.87, avg_groundedness: 0.9, avg_citation_coverage: 0.9 },
      { avg_hit_rate: 0.9, avg_groundedness: 0.9, avg_citation_coverage: 0.9 },
      0.05,
    );
    expect(gate.passed).toBe(true);
  });
});

describe("computeFailureTaxonomy", () => {
  it("classifies each question into exactly one bucket", () => {
    const record = mockGetRun("run_fixed_regress")!;
    const buckets = computeFailureTaxonomy(record.payload.results);
    const total = buckets.reduce((a, b) => a + b.count, 0);
    expect(total).toBe(record.payload.results.length);
  });

  it("buckets a clear retrieval miss as retrieval_miss", () => {
    const results: QuestionResult[] = [
      {
        query: "q",
        hit_rate: 0,
        groundedness: 0.9,
        citation_coverage: 0,
        answer: "",
        citations: [],
        retrieved: [],
        judges: {},
      },
    ];
    const buckets = computeFailureTaxonomy(results);
    const miss = buckets.find((b) => b.category === "retrieval_miss");
    expect(miss?.count).toBe(1);
  });
});

describe("scoreTier", () => {
  it("maps scores to tiers", () => {
    expect(scoreTier(0.95)).toBe("high");
    expect(scoreTier(0.6)).toBe("mid");
    expect(scoreTier(0.2)).toBe("low");
  });
});
