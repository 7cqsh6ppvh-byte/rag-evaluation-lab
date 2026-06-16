"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/useApi";
import { computeGate, metricsFromPayload } from "@/lib/metrics";
import PageHeader from "@/components/PageHeader";
import GatePanel from "@/components/GatePanel";
import { EmptyState, ErrorState, LoadingSkeleton } from "@/components/StateViews";
import { ShieldCheck } from "lucide-react";

export default function GatePage() {
  const { data: runs, loading, error, reload } = useApi(() => api.listRuns(), []);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  // Pick the chosen run (or default to the newest) and load its full payload to
  // compute the gate against the saved baseline metrics.
  const targetId = selectedId ?? runs?.[0]?.id ?? "";
  const {
    data: record,
    loading: detailLoading,
    error: detailError,
    reload: reloadDetail,
  } = useApi(() => api.getRun(targetId), [targetId]);

  return (
    <div>
      <PageHeader
        title="CI Regression Gate"
        subtitle="Blocks merges when retrieval quality drops below the saved baseline (threshold −5%)."
        actions={
          runs && runs.length > 0 ? (
            <label className="flex items-center gap-2 text-sm">
              <span className="text-gray-500">Run</span>
              <select
                aria-label="Run"
                value={targetId}
                onChange={(e) => setSelectedId(e.target.value)}
                className="rounded-lg border border-gray-300 px-2 py-1.5 text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
              >
                {runs.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.strategy}
                  </option>
                ))}
              </select>
            </label>
          ) : undefined
        }
      />

      {loading && <LoadingSkeleton rows={2} />}
      {!loading && error && <ErrorState message={error} onRetry={reload} />}
      {!loading && !error && runs && runs.length === 0 && (
        <EmptyState
          title="No runs to gate"
          message="Run an evaluation first; the gate compares its metrics against the saved baseline."
          icon={<ShieldCheck className="h-10 w-10" />}
        />
      )}

      {!loading && !error && runs && runs.length > 0 && (
        <>
          {detailLoading && <LoadingSkeleton rows={2} />}
          {!detailLoading && detailError && (
            <ErrorState message={detailError} onRetry={reloadDetail} />
          )}
          {!detailLoading && !detailError && record && (
            <GatePanel
              gate={computeGate(metricsFromPayload(record.payload))}
              runLabel={record.strategy}
            />
          )}
        </>
      )}
    </div>
  );
}
