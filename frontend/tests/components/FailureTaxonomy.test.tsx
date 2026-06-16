import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import FailureTaxonomy from "@/components/FailureTaxonomy";
import { computeFailureTaxonomy } from "@/lib/metrics";
import { mockGetRun } from "@/lib/mockData";

describe("FailureTaxonomy", () => {
  it("renders a tile for every taxonomy category", () => {
    const record = mockGetRun("run_fixed_regress")!;
    const buckets = computeFailureTaxonomy(record.payload.results);
    render(<FailureTaxonomy buckets={buckets} total={record.payload.results.length} />);
    expect(screen.getByTestId("taxonomy-retrieval_miss")).toBeInTheDocument();
    expect(screen.getByTestId("taxonomy-partial_retrieval")).toBeInTheDocument();
    expect(screen.getByTestId("taxonomy-hallucination")).toBeInTheDocument();
    expect(screen.getByTestId("taxonomy-missing_citations")).toBeInTheDocument();
    expect(screen.getByTestId("taxonomy-clean")).toBeInTheDocument();
  });

  it("shows the classified question count", () => {
    const record = mockGetRun("run_semantic_v3")!;
    const buckets = computeFailureTaxonomy(record.payload.results);
    render(<FailureTaxonomy buckets={buckets} total={record.payload.results.length} />);
    expect(
      screen.getByText(`${record.payload.results.length} questions classified by dominant failure mode.`),
    ).toBeInTheDocument();
  });
});
