import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import Overview from "@/components/Overview";
import { mockListRuns } from "@/lib/mockData";

vi.mock("@/components/charts/MetricBarChart", () => ({
  default: () => <div data-testid="metric-bar-chart" />,
}));

describe("Overview", () => {
  it("summarizes total runs and surfaces the latest gate", () => {
    const runs = mockListRuns();
    render(<Overview runs={runs} />);
    expect(screen.getByText("Total runs")).toBeInTheDocument();
    expect(screen.getByText(String(runs.length))).toBeInTheDocument();
    expect(screen.getByText("Latest gate")).toBeInTheDocument();
    expect(screen.getByTestId("gate-badge")).toBeInTheDocument();
  });

  it("lists recent runs linking to detail pages", () => {
    const runs = mockListRuns();
    render(<Overview runs={runs} />);
    expect(screen.getByText("Recent runs")).toBeInTheDocument();
    expect(screen.getAllByText("semantic-v3").length).toBeGreaterThan(0);
  });
});
