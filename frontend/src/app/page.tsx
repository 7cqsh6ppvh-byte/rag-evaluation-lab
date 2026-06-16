"use client";

import { ListChecks } from "lucide-react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/useApi";
import PageHeader from "@/components/PageHeader";
import Overview from "@/components/Overview";
import { CardSkeleton, EmptyState, ErrorState } from "@/components/StateViews";

export default function OverviewPage() {
  const { data: runs, loading, error, reload } = useApi(() => api.listRuns(), []);

  return (
    <div>
      <PageHeader
        title="Overview"
        subtitle="RAG evaluation quality at a glance — runs, hit-rate trend, and the latest CI gate."
      />

      {loading && <CardSkeleton count={4} />}
      {!loading && error && <ErrorState message={error} onRetry={reload} />}
      {!loading && !error && runs && runs.length === 0 && (
        <EmptyState
          title="No evaluation runs yet"
          message="Head to Eval Runs to trigger your first run. The overview populates from persisted runs."
          icon={<ListChecks className="h-10 w-10" />}
        />
      )}
      {!loading && !error && runs && runs.length > 0 && <Overview runs={runs} />}
    </div>
  );
}
