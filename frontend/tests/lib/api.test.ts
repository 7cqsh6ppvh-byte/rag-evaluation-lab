import { describe, it, expect, beforeEach, afterEach, vi } from "vitest";
import { api } from "@/lib/api";
import { isDemoMode } from "@/lib/demoMode";

// The API client must fall back to bundled mock data (and flip on demo mode) when the
// network is unreachable, so the whole UI works offline with NO backend.
describe("api demo-mode fallback", () => {
  const originalFetch = global.fetch;

  beforeEach(() => {
    global.fetch = vi.fn(() => Promise.reject(new TypeError("Failed to fetch"))) as any;
  });

  afterEach(() => {
    global.fetch = originalFetch;
    vi.restoreAllMocks();
  });

  it("falls back to mock runs and sets demo mode on network error", async () => {
    const runs = await api.listRuns();
    expect(runs.length).toBeGreaterThan(0);
    expect(runs[0]).toHaveProperty("strategy");
    expect(isDemoMode()).toBe(true);
  });

  it("falls back to a mock run detail", async () => {
    const record = await api.getRun("run_semantic_v3");
    expect(record.strategy).toBe("semantic-v3");
    expect(record.payload.results.length).toBeGreaterThan(0);
  });

  it("falls back to a mock comparison with a winner", async () => {
    const cmp = await api.compare("semantic", "fixed");
    expect(cmp.baseline.strategy).toBe("semantic");
    expect(cmp.candidate.strategy).toBe("fixed");
    expect(cmp.winner).toBe("semantic");
  });

  it("falls back to a mock query response", async () => {
    const res = await api.query("What is RAG?");
    expect(res.answer).toContain("Based on retrieved sources");
    expect(res.retrieved_chunks.length).toBeGreaterThan(0);
  });

  it("falls back to a mock ingest response", async () => {
    const res = await api.ingest([{ content: "doc one" }, { content: "doc two" }]);
    expect(res.status).toBe("ingested");
    expect(res.total_chunks).toBeGreaterThan(0);
  });
});

describe("api live success", () => {
  const originalFetch = global.fetch;

  afterEach(() => {
    global.fetch = originalFetch;
    vi.restoreAllMocks();
  });

  it("returns live data and clears demo mode when the API responds", async () => {
    global.fetch = vi.fn(() =>
      Promise.resolve({
        ok: true,
        json: () => Promise.resolve({ runs: [{ id: "live-1", strategy: "live" }] }),
      }),
    ) as any;
    const runs = await api.listRuns();
    expect(runs[0].id).toBe("live-1");
    expect(isDemoMode()).toBe(false);
  });
});
