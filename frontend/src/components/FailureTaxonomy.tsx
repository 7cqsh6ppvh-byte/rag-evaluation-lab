"use client";

import clsx from "clsx";
import { CheckCircle2, FileX2, Ghost, SearchX, SplitSquareHorizontal } from "lucide-react";
import type { FailureBucket } from "@/types";

const ICONS: Record<string, typeof SearchX> = {
  retrieval_miss: SearchX,
  partial_retrieval: SplitSquareHorizontal,
  hallucination: Ghost,
  missing_citations: FileX2,
  clean: CheckCircle2,
};

const TONE: Record<string, string> = {
  retrieval_miss: "border-red-200 bg-red-50 text-red-700",
  partial_retrieval: "border-amber-200 bg-amber-50 text-amber-700",
  hallucination: "border-purple-200 bg-purple-50 text-purple-700",
  missing_citations: "border-orange-200 bg-orange-50 text-orange-700",
  clean: "border-green-200 bg-green-50 text-green-700",
};

// Failure-taxonomy breakdown: how many questions fall into each failure mode, with the
// dominant cause surfaced so you can see *why* a run loses quality.
export default function FailureTaxonomy({
  buckets,
  total,
}: {
  buckets: FailureBucket[];
  total: number;
}) {
  return (
    <div className="card" data-testid="failure-taxonomy">
      <h2 className="text-sm font-semibold text-gray-900">Failure taxonomy</h2>
      <p className="mt-1 text-xs text-gray-500">
        {total} question{total === 1 ? "" : "s"} classified by dominant failure mode.
      </p>
      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        {buckets.map((b) => {
          const Icon = ICONS[b.category] ?? SearchX;
          const share = total ? Math.round((b.count / total) * 100) : 0;
          return (
            <div
              key={b.category}
              data-testid={`taxonomy-${b.category}`}
              className={clsx(
                "rounded-lg border p-3",
                b.count > 0 ? TONE[b.category] : "border-gray-200 bg-gray-50 text-gray-400",
              )}
            >
              <div className="flex items-center justify-between">
                <Icon className="h-4 w-4" />
                <span className="text-lg font-bold">{b.count}</span>
              </div>
              <div className="mt-1 text-xs font-semibold">{b.label}</div>
              <div className="mt-0.5 text-[11px] opacity-80">{share}% of run</div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
