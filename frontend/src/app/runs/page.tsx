"use client";

import { ListChecks } from "lucide-react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/useApi";
import type { EvalRunPayload } from "@/types";
import PageHeader from "@/components/PageHeader";
import RunsTable from "@/components/RunsTable";
import RunEvalTrigger from "@/components/RunEvalTrigger";
import { EmptyState, ErrorState, LoadingSkeleton } from "@/components/StateViews";

export default function RunsPage() {
  const { data: runs, loading, error, reload } = useApi(() => api.listRuns(), []);

  function handleRunComplete(_run: EvalRunPayload) {
    reload();
  }

  return (
    <div>
      <PageHeader
        title="Evaluation Runs"
        subtitle="Every persisted run from GET /eval/results, newest first."
      />

      <div className="mb-6">
        <RunEvalTrigger onComplete={handleRunComplete} />
      </div>

      {loading && <LoadingSkeleton rows={4} />}

      {!loading && error && <ErrorState message={error} onRetry={reload} />}

      {!loading && !error && runs && runs.length === 0 && (
        <EmptyState
          title="No evaluation runs yet"
          message="Trigger a run above to populate the history. Runs persist to the backend store and appear here newest-first."
          icon={<ListChecks className="h-10 w-10" />}
        />
      )}

      {!loading && !error && runs && runs.length > 0 && <RunsTable runs={runs} />}
    </div>
  );
}
