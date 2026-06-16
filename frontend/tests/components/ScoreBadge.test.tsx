import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import ScoreBadge from "@/components/ScoreBadge";

describe("ScoreBadge", () => {
  it("renders the score as a percentage", () => {
    render(<ScoreBadge score={0.92} />);
    expect(screen.getByText("92%")).toBeInTheDocument();
  });

  it("uses the green tier for high scores", () => {
    const { container } = render(<ScoreBadge score={0.85} />);
    expect(container.querySelector(".text-green-600")).toBeInTheDocument();
  });

  it("uses the amber tier for mid scores", () => {
    const { container } = render(<ScoreBadge score={0.6} />);
    expect(container.querySelector(".text-amber-600")).toBeInTheDocument();
  });

  it("uses the red tier for low scores", () => {
    const { container } = render(<ScoreBadge score={0.3} />);
    expect(container.querySelector(".text-red-600")).toBeInTheDocument();
  });

  it("renders an optional label", () => {
    render(<ScoreBadge score={0.5} label="hit" />);
    expect(screen.getByText("hit")).toBeInTheDocument();
  });
});
