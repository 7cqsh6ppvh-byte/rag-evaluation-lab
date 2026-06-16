import { describe, it, expect } from "vitest";
import { render, screen, within } from "@testing-library/react";
import ComparisonView from "@/components/ComparisonView";
import { mockCompare } from "@/lib/mockData";
import type { StrategyComparison } from "@/types";

describe("ComparisonView", () => {
  it("renders both strategy names and highlights the winner", () => {
    const comparison = mockCompare("semantic", "fixed");
    render(<ComparisonView comparison={comparison} />);
    expect(screen.getByTestId("strategy-card-Baseline (A)")).toBeInTheDocument();
    expect(screen.getByTestId("strategy-card-Candidate (B)")).toBeInTheDocument();
    // semantic beats fixed in the mock, so the winner banner names it.
    expect(comparison.winner).toBe("semantic");
    expect(screen.getByText(/wins on aggregate retrieval quality/i)).toBeInTheDocument();
  });

  it("renders a delta row for each tracked metric", () => {
    const comparison = mockCompare("semantic", "fixed");
    render(<ComparisonView comparison={comparison} />);
    expect(screen.getByTestId("delta-avg_hit_rate")).toBeInTheDocument();
    expect(screen.getByTestId("delta-avg_groundedness")).toBeInTheDocument();
    expect(screen.getByTestId("delta-avg_citation_coverage")).toBeInTheDocument();
  });

  it("highlights only one side when both configs share a strategy name", () => {
    // Regression: winner was discriminated by strategy-name equality, so two
    // configs sharing a name both got the Winner ring. Discriminate by SIDE.
    const make = (name: string, hit: number): StrategyComparison["baseline"] => ({
      strategy: name,
      config: { name, chunk_strategy: "semantic", chunk_size: 512, overlap: 64, top_k: 3 },
      results: [],
      metrics: {
        avg_hit_rate: hit,
        avg_groundedness: 0.5,
        avg_citation_coverage: 0.5,
        questions: 1,
      },
      telemetry: {
        total_requests: 1,
        estimated_cost: 0,
        average_latency_ms: 0,
      },
    });
    const comparison: StrategyComparison = {
      baseline: make("semantic", 0.4),
      candidate: make("semantic", 0.9), // same name, higher score -> candidate wins
      deltas: { avg_hit_rate: 0.5, avg_groundedness: 0, avg_citation_coverage: 0 },
      winner: "semantic",
    };
    render(<ComparisonView comparison={comparison} />);
    const cardA = screen.getByTestId("strategy-card-Baseline (A)");
    const cardB = screen.getByTestId("strategy-card-Candidate (B)");
    // Exactly one Winner badge, on the candidate (B) card.
    expect(within(cardA).queryByText("Winner")).not.toBeInTheDocument();
    expect(within(cardB).getByText("Winner")).toBeInTheDocument();
    expect(screen.getByText(/semantic \(B\)/)).toBeInTheDocument();
  });
});
