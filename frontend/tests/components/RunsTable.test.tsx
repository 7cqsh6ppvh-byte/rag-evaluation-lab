import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import RunsTable from "@/components/RunsTable";
import { mockListRuns } from "@/lib/mockData";

describe("RunsTable", () => {
  it("renders a row per run with its strategy name", () => {
    const runs = mockListRuns();
    render(<RunsTable runs={runs} />);
    expect(screen.getByText("semantic-v3")).toBeInTheDocument();
    expect(screen.getByText("fixed-256")).toBeInTheDocument();
    // Every run links to its detail page.
    const links = screen.getAllByRole("link");
    expect(links.length).toBeGreaterThanOrEqual(runs.length);
  });

  it("renders metric percentages for the first run", () => {
    const runs = mockListRuns();
    render(<RunsTable runs={[runs[0]]} />);
    const hitPct = `${Math.round(runs[0].avg_hit_rate * 100)}%`;
    expect(screen.getAllByText(hitPct).length).toBeGreaterThan(0);
  });
});
