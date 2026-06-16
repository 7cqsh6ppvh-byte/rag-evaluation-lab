"use client";

import { Coins, Crosshair, FileCheck2, Gauge, Timer } from "lucide-react";
import type { EvalRunRecord } from "@/types";
import {
  computeFailureTaxonomy,
  computeGate,
  formatCost,
  formatDate,
  metricsFromPayload,
  pct1,
} from "@/lib/metrics";
import MetricStat from "./MetricStat";
import MetricBarChart from "./charts/MetricBarChart";
import MetricRadarChart from "./charts/MetricRadarChart";
import QuestionResultsTable from "./QuestionResultsTable";
import GateBadge from "./GateBadge";
import FailureTaxonomy from "./FailureTaxonomy";

// Full detail view for a single eval run record (GET /eval/results/{id}). Renders
// aggregate metrics, recharts bar + radar, the CI gate verdict, the failure taxonomy,
// and the per-question table.
export default function RunDetail({ record }: { record: EvalRunRecord }) {
  const payload = record.payload;
  const m = payload.metrics;
  const t = payload.telemetry;
  const current = metricsFromPayload(payload);
  const gate = computeGate(current);
  const taxonomy = computeFailureTaxonomy(payload.results);

  const bars = [
    { name: "Hit rate", value: m.avg_hit_rate },
    { name: "Groundedness", value: m.avg_groundedness },
    { name: "Citations", value: m.avg_citation_coverage },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-3 text-sm text-gray-500">
        <span className="rounded-full bg-gray-100 px-2.5 py-0.5 font-mono text-xs text-gray-600">
          {record.id}
        </span>
        <span>{formatDate(record.created_at)}</span>
        <GateBadge passed={gate.passed} />
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <MetricStat
          label="Hit rate"
          value={pct1(m.avg_hit_rate)}
          icon={Crosshair}
          accent="brand"
        />
        <MetricStat
          label="Groundedness"
          value={pct1(m.avg_groundedness)}
          icon={Gauge}
          accent="green"
        />
        <MetricStat
          label="Citation cov."
          value={pct1(m.avg_citation_coverage)}
          icon={FileCheck2}
          accent="amber"
        />
        <MetricStat
          label="Est. cost"
          value={formatCost(t.estimated_cost)}
          hint={`${t.total_requests} requests`}
          icon={Coins}
          accent="gray"
        />
        <MetricStat
          label="Avg latency"
          value={`${t.average_latency_ms.toFixed(0)} ms`}
          hint={t.p95_latency_ms ? `p95 ${t.p95_latency_ms.toFixed(0)} ms` : undefined}
          icon={Timer}
          accent="gray"
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card">
          <h2 className="mb-3 text-sm font-semibold text-gray-900">
            Aggregate metrics
          </h2>
          <MetricBarChart data={bars} />
        </div>
        <div className="card">
          <h2 className="mb-3 text-sm font-semibold text-gray-900">Metric profile</h2>
          <MetricRadarChart
            axes={[
              { key: "avg_hit_rate", label: "Hit rate" },
              { key: "avg_groundedness", label: "Groundedness" },
              { key: "avg_citation_coverage", label: "Citations" },
            ]}
            series={[
              {
                name: payload.strategy,
                color: "#4f46e5",
                values: current,
              },
            ]}
          />
        </div>
      </div>

      <FailureTaxonomy buckets={taxonomy} total={payload.results.length} />

      <div>
        <h2 className="mb-3 text-sm font-semibold text-gray-900">
          Per-question results
        </h2>
        <QuestionResultsTable results={payload.results} />
      </div>
    </div>
  );
}
