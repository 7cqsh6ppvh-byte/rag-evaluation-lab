import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import GatePanel from "@/components/GatePanel";
import { computeGate, metricsFromPayload } from "@/lib/metrics";
import { mockGetRun } from "@/lib/mockData";

describe("GatePanel", () => {
  it("shows PASSED when every metric clears the baseline", () => {
    const gate = computeGate(
      { avg_hit_rate: 0.95, avg_groundedness: 0.9, avg_citation_coverage: 1.0 },
      { avg_hit_rate: 0.4, avg_groundedness: 0.8, avg_citation_coverage: 1.0 },
      0.05,
    );
    render(<GatePanel gate={gate} runLabel="semantic-v3" />);
    expect(gate.passed).toBe(true);
    expect(screen.getByText("PASSED")).toBeInTheDocument();
  });

  it("renders a comparison row per tracked metric", () => {
    const record = mockGetRun("run_semantic_v3")!;
    const gate = computeGate(metricsFromPayload(record.payload));
    render(<GatePanel gate={gate} />);
    expect(screen.getByTestId("gate-row-avg_hit_rate")).toBeInTheDocument();
    expect(screen.getByTestId("gate-row-avg_groundedness")).toBeInTheDocument();
    expect(screen.getByTestId("gate-row-avg_citation_coverage")).toBeInTheDocument();
  });

  it("flags a regression when current drops below baseline - threshold", () => {
    const gate = computeGate(
      { avg_hit_rate: 0.1, avg_groundedness: 0.1, avg_citation_coverage: 0.1 },
      { avg_hit_rate: 0.9, avg_groundedness: 0.9, avg_citation_coverage: 0.9 },
      0.05,
    );
    render(<GatePanel gate={gate} />);
    expect(gate.passed).toBe(false);
    expect(screen.getByText("FAILED")).toBeInTheDocument();
  });
});
