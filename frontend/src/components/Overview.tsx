"use client";

import Link from "next/link";
import {
  Activity,
  Coins,
  Crosshair,
  ListChecks,
  ShieldCheck,
} from "lucide-react";
import type { EvalRunSummary } from "@/types";
import { computeGate, formatCost, pct1 } from "@/lib/metrics";
import MetricStat from "./MetricStat";
import GateBadge from "./GateBadge";
import ScoreBadge from "./ScoreBadge";
import MetricBarChart from "./charts/MetricBarChart";

// Overview dashboard composed from the run summaries (GET /eval/results). Pure so it can
// be unit-tested with mock data.
export default function Overview({ runs }: { runs: EvalRunSummary[] }) {
  const latest = runs[0];
  const totalRuns = runs.length;
  const avgHit = runs.reduce((a, r) => a + r.avg_hit_rate, 0) / (totalRuns || 1);
  const totalCost = runs.reduce((a, r) => a + r.estimated_cost_usd, 0);
  const latestGate = latest
    ? computeGate({
        avg_hit_rate: latest.avg_hit_rate,
        avg_groundedness: latest.avg_groundedness,
        avg_citation_coverage: latest.avg_citation_coverage,
      })
    : null;

  // Hit-rate trend across the recorded runs (oldest -> newest).
  const trend = [...runs]
    .reverse()
    .map((r) => ({ name: r.strategy, value: r.avg_hit_rate }));

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricStat
          label="Total runs"
          value={String(totalRuns)}
          icon={ListChecks}
          accent="brand"
        />
        <MetricStat
          label="Avg hit rate"
          value={pct1(avgHit)}
          icon={Crosshair}
          accent="green"
        />
        <MetricStat
          label="Total est. cost"
          value={formatCost(totalCost)}
          icon={Coins}
          accent="gray"
        />
        <div className="card flex flex-col justify-between">
          <div className="text-xs font-medium uppercase tracking-wide text-gray-500">
            Latest gate
          </div>
          <div className="mt-2">
            {latestGate ? (
              <GateBadge passed={latestGate.passed} />
            ) : (
              <span className="text-sm text-gray-400">No runs</span>
            )}
          </div>
          <Link
            href="/gate"
            className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-brand-600 hover:text-brand-700"
          >
            <ShieldCheck className="h-3.5 w-3.5" />
            View CI gate
          </Link>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-5">
        <div className="card lg:col-span-3">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-gray-900">
            <Activity className="h-4 w-4 text-brand-600" />
            Hit-rate trend
          </h2>
          <MetricBarChart data={trend} />
        </div>

        <div className="card lg:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-gray-900">Recent runs</h2>
            <Link
              href="/runs"
              className="text-xs font-medium text-brand-600 hover:text-brand-700"
            >
              View all
            </Link>
          </div>
          <ul className="space-y-2">
            {runs.slice(0, 5).map((r) => (
              <li key={r.id}>
                <Link
                  href={`/runs/${r.id}`}
                  className="flex items-center justify-between rounded-lg border border-gray-100 px-3 py-2 transition-colors hover:bg-brand-50/40"
                >
                  <span className="truncate text-sm font-medium text-gray-800">
                    {r.strategy}
                  </span>
                  <ScoreBadge score={r.avg_hit_rate} label="hit" />
                </Link>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
