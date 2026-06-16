import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import RunDetail from "@/components/RunDetail";
import { mockGetRun } from "@/lib/mockData";

// recharts uses ResponsiveContainer which needs a non-zero layout size in jsdom; stub
// the container so charts render in tests without measuring the DOM.
vi.mock("@/components/charts/MetricBarChart", () => ({
  default: () => <div data-testid="metric-bar-chart" />,
}));
vi.mock("@/components/charts/MetricRadarChart", () => ({
  default: () => <div data-testid="metric-radar-chart" />,
}));

describe("RunDetail", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("renders aggregate metrics, charts, gate, taxonomy and per-question table", () => {
    const record = mockGetRun("run_semantic_v3")!;
    render(<RunDetail record={record} />);

    // Run id chip.
    expect(screen.getByText(record.id)).toBeInTheDocument();
    // Metric stat labels (these strings appear in multiple spots, so assert presence).
    expect(screen.getAllByText("Hit rate").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Groundedness").length).toBeGreaterThan(0);
    // Charts (mocked) present.
    expect(screen.getByTestId("metric-bar-chart")).toBeInTheDocument();
    expect(screen.getByTestId("metric-radar-chart")).toBeInTheDocument();
    // Failure taxonomy and gate present.
    expect(screen.getByTestId("failure-taxonomy")).toBeInTheDocument();
    expect(screen.getByTestId("gate-badge")).toBeInTheDocument();
    // First golden question appears in the per-question table.
    expect(screen.getByText("What is RAG?")).toBeInTheDocument();
  });
});
