"use client";

import { useState } from "react";
import { GitCompareArrows } from "lucide-react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/useApi";
import PageHeader from "@/components/PageHeader";
import ComparisonView from "@/components/ComparisonView";
import { ErrorState, LoadingSkeleton } from "@/components/StateViews";

const STRATEGIES = ["semantic", "fixed", "recursive", "sentence"];

export default function ComparePage() {
  const [strategyA, setStrategyA] = useState("semantic");
  const [strategyB, setStrategyB] = useState("fixed");

  const { data, loading, error, reload } = useApi(
    () => api.compare(strategyA, strategyB),
    [strategyA, strategyB],
  );

  const selector = (
    value: string,
    onChange: (v: string) => void,
    label: string,
  ) => (
    <label className="flex items-center gap-2 text-sm">
      <span className="text-gray-500">{label}</span>
      <select
        aria-label={label}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="rounded-lg border border-gray-300 px-2 py-1.5 text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
      >
        {STRATEGIES.map((s) => (
          <option key={s} value={s}>
            {s}
          </option>
        ))}
      </select>
    </label>
  );

  return (
    <div>
      <PageHeader
        title="Strategy Comparison"
        subtitle="Two chunk strategies over the same goldens (GET /eval/compare), winner highlighted."
        actions={
          <div className="flex flex-wrap items-center gap-3">
            {selector(strategyA, setStrategyA, "A")}
            <GitCompareArrows className="h-4 w-4 text-gray-300" />
            {selector(strategyB, setStrategyB, "B")}
          </div>
        }
      />

      {loading && <LoadingSkeleton rows={3} />}
      {!loading && error && <ErrorState message={error} onRetry={reload} />}
      {!loading && !error && data && <ComparisonView comparison={data} />}
    </div>
  );
}
