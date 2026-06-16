"use client";

import clsx from "clsx";
import { ArrowDownRight, ArrowUpRight, Minus, Trophy } from "lucide-react";
import type { StrategyComparison } from "@/types";
import { metricLabel, metricsFromPayload } from "@/lib/metrics";
import MetricRadarChart from "./charts/MetricRadarChart";

const METRIC_KEYS = [
  "avg_hit_rate",
  "avg_groundedness",
  "avg_citation_coverage",
] as const;

// Side-by-side strategy comparison (GET /eval/compare). Highlights the winner and the
// per-metric deltas (candidate minus baseline).
export default function ComparisonView({
  comparison,
}: {
  comparison: StrategyComparison;
}) {
  const { baseline, candidate, deltas, winner } = comparison;
  const baselineName = baseline.strategy;
  const candidateName = candidate.strategy;

  // Discriminate the winner by SIDE, not by strategy name: two configs can share a
  // name, in which case `winner === name` would light up both cards. Compare the
  // aggregate scores directly so exactly one side (or neither, on a tie) wins.
  const aggregate = (m: typeof baseline.metrics) =>
    m.avg_hit_rate + m.avg_groundedness + m.avg_citation_coverage;
  const scoreA = aggregate(baseline.metrics);
  const scoreB = aggregate(candidate.metrics);
  const tie = scoreA === scoreB;
  const baselineWins = scoreA > scoreB;
  const candidateWins = scoreB > scoreA;

  // Label the winner by its side so the banner stays unambiguous even when the two
  // configs share a strategy name.
  const winnerLabel = baselineWins
    ? `${baselineName} (A)`
    : candidateWins
      ? `${candidateName} (B)`
      : winner;

  const StrategyCard = ({
    payload,
    isWinner,
    side,
  }: {
    payload: typeof baseline;
    isWinner: boolean;
    side: string;
  }) => (
    <div
      data-testid={`strategy-card-${side}`}
      className={clsx(
        "card relative",
        isWinner ? "border-brand-300 ring-2 ring-brand-200" : "border-gray-200",
      )}
    >
      {isWinner && (
        <span className="absolute -top-3 left-4 inline-flex items-center gap-1 rounded-full bg-brand-600 px-2.5 py-0.5 text-xs font-semibold text-white">
          <Trophy className="h-3.5 w-3.5" />
          Winner
        </span>
      )}
      <div className="text-xs font-medium uppercase tracking-wide text-gray-400">
        {side}
      </div>
      <div className="mt-0.5 text-lg font-bold text-gray-900">{payload.strategy}</div>
      <dl className="mt-4 space-y-2">
        {METRIC_KEYS.map((key) => (
          <div key={key} className="flex items-center justify-between text-sm">
            <dt className="text-gray-500">{metricLabel(key)}</dt>
            <dd className="font-semibold text-gray-900">
              {(payload.metrics[key] * 100).toFixed(1)}%
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );

  return (
    <div className="space-y-6" data-testid="comparison-view">
      <div
        className={clsx(
          "flex items-center gap-2 rounded-lg border px-4 py-3 text-sm font-medium",
          tie
            ? "border-gray-200 bg-gray-50 text-gray-600"
            : "border-brand-200 bg-brand-50 text-brand-800",
        )}
      >
        <Trophy className="h-4 w-4" />
        {tie ? (
          <span>Strategies tied across the aggregate metrics.</span>
        ) : (
          <span>
            <span className="font-bold">{winnerLabel}</span> wins on aggregate
            retrieval quality.
          </span>
        )}
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <StrategyCard
          payload={baseline}
          isWinner={baselineWins}
          side="Baseline (A)"
        />
        <StrategyCard
          payload={candidate}
          isWinner={candidateWins}
          side="Candidate (B)"
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card">
          <h2 className="mb-3 text-sm font-semibold text-gray-900">
            Metric deltas (B − A)
          </h2>
          <ul className="space-y-2">
            {METRIC_KEYS.map((key) => {
              const d = deltas[key];
              const positive = d > 0;
              const negative = d < 0;
              return (
                <li
                  key={key}
                  data-testid={`delta-${key}`}
                  className="flex items-center justify-between rounded-lg border border-gray-100 bg-gray-50 px-3 py-2 text-sm"
                >
                  <span className="text-gray-600">{metricLabel(key)}</span>
                  <span
                    className={clsx(
                      "inline-flex items-center gap-1 font-semibold",
                      positive ? "text-green-600" : negative ? "text-red-600" : "text-gray-400",
                    )}
                  >
                    {positive ? (
                      <ArrowUpRight className="h-4 w-4" />
                    ) : negative ? (
                      <ArrowDownRight className="h-4 w-4" />
                    ) : (
                      <Minus className="h-4 w-4" />
                    )}
                    {d > 0 ? "+" : ""}
                    {(d * 100).toFixed(1)}%
                  </span>
                </li>
              );
            })}
          </ul>
        </div>

        <div className="card">
          <h2 className="mb-3 text-sm font-semibold text-gray-900">
            Profile overlay
          </h2>
          <MetricRadarChart
            axes={[
              { key: "avg_hit_rate", label: "Hit rate" },
              { key: "avg_groundedness", label: "Groundedness" },
              { key: "avg_citation_coverage", label: "Citations" },
            ]}
            series={[
              { name: baselineName, color: "#94a3b8", values: metricsFromPayload(baseline) },
              { name: candidateName, color: "#4f46e5", values: metricsFromPayload(candidate) },
            ]}
          />
        </div>
      </div>
    </div>
  );
}
