"use client";

import { useParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/useApi";
import PageHeader from "@/components/PageHeader";
import RunDetail from "@/components/RunDetail";
import { ErrorState, LoadingSkeleton } from "@/components/StateViews";

export default function RunDetailPage() {
  const params = useParams<{ runId: string }>();
  const runId = params?.runId ?? "";
  const { data, loading, error, reload } = useApi(() => api.getRun(runId), [runId]);

  return (
    <div>
      <Link
        href="/runs"
        className="mb-4 inline-flex items-center gap-1 text-sm font-medium text-gray-500 hover:text-brand-600"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to runs
      </Link>

      <PageHeader
        title={data ? `Run: ${data.strategy}` : "Run detail"}
        subtitle="Per-question hit rate, groundedness and citation coverage."
      />

      {loading && <LoadingSkeleton rows={5} />}
      {!loading && error && <ErrorState message={error} onRetry={reload} />}
      {!loading && !error && data && <RunDetail record={data} />}
    </div>
  );
}
