"use client";

import { useState } from "react";
import { AlertTriangle } from "lucide-react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/useApi";
import { computeFailureTaxonomy } from "@/lib/metrics";
import PageHeader from "@/components/PageHeader";
import FailureTaxonomy from "@/components/FailureTaxonomy";
import { EmptyState, ErrorState, LoadingSkeleton } from "@/components/StateViews";

export default function FailuresPage() {
  const { data: runs, loading, error, reload } = useApi(() => api.listRuns(), []);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const targetId = selectedId ?? runs?.[0]?.id ?? "";
  const {
    data: record,
    loading: detailLoading,
    error: detailError,
    reload: reloadDetail,
  } = useApi(() => api.getRun(targetId), [targetId]);

  const buckets = record ? computeFailureTaxonomy(record.payload.results) : [];

  // Surface the questions behind the non-clean buckets.
  const failingBuckets = buckets.filter((b) => b.category !== "clean" && b.count > 0);

  return (
    <div>
      <PageHeader
        title="Failure Taxonomy"
        subtitle="Every question classified by its dominant failure mode for a run."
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
          title="No runs to analyze"
          message="Run an evaluation to see where it fails: retrieval misses, low groundedness, or missing citations."
          icon={<AlertTriangle className="h-10 w-10" />}
        />
      )}

      {!loading && !error && runs && runs.length > 0 && (
        <div className="space-y-6">
          {detailLoading && <LoadingSkeleton rows={2} />}
          {!detailLoading && detailError && (
            <ErrorState message={detailError} onRetry={reloadDetail} />
          )}
          {!detailLoading && !detailError && record && (
            <>
              <FailureTaxonomy buckets={buckets} total={record.payload.results.length} />

              {failingBuckets.length === 0 ? (
                <EmptyState
                  title="Clean run"
                  message="Every question passed all judges — no failure modes to break down."
                />
              ) : (
                <div className="space-y-4">
                  {failingBuckets.map((b) => (
                    <div key={b.category} className="card">
                      <div className="flex items-center justify-between">
                        <h3 className="text-sm font-semibold text-gray-900">
                          {b.label}{" "}
                          <span className="ml-1 text-xs font-normal text-gray-400">
                            ({b.count})
                          </span>
                        </h3>
                      </div>
                      <p className="mt-1 text-xs text-gray-500">{b.description}</p>
                      <ul className="mt-3 space-y-1 text-sm text-gray-700">
                        {b.queries.map((q) => (
                          <li
                            key={q}
                            className="rounded-lg border border-gray-100 bg-gray-50 px-3 py-1.5"
                          >
                            {q}
                          </li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              )}
            </>
          )}
        </div>
      )}
    </div>
  );
}
