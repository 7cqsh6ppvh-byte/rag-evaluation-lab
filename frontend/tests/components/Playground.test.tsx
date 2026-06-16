import { describe, it, expect, beforeEach, afterEach, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import Playground from "@/components/Playground";

// With no backend, ingesting and querying must still work via the demo-mode fallback.
describe("Playground (offline / demo mode)", () => {
  const originalFetch = global.fetch;

  beforeEach(() => {
    global.fetch = vi.fn(() => Promise.reject(new TypeError("Failed to fetch"))) as any;
  });

  afterEach(() => {
    global.fetch = originalFetch;
    vi.restoreAllMocks();
  });

  it("renders ingest and query panels", () => {
    render(<Playground />);
    expect(screen.getByLabelText("Documents")).toBeInTheDocument();
    expect(screen.getByLabelText("Query")).toBeInTheDocument();
  });

  it("ingests documents and shows a result", async () => {
    const user = userEvent.setup();
    render(<Playground />);
    await user.click(screen.getByRole("button", { name: /ingest documents/i }));
    await waitFor(() =>
      expect(screen.getByTestId("ingest-result")).toBeInTheDocument(),
    );
    expect(screen.getByTestId("ingest-result")).toHaveTextContent(/chunks indexed/i);
  });

  it("answers a query with retrieved chunks", async () => {
    const user = userEvent.setup();
    render(<Playground />);
    const buttons = screen.getAllByRole("button");
    // The query submit button is the second button (after ingest).
    await user.click(buttons[buttons.length - 1]);
    await waitFor(() =>
      expect(screen.getByTestId("query-result")).toBeInTheDocument(),
    );
    expect(screen.getByText(/Retrieved chunks/i)).toBeInTheDocument();
  });
});
