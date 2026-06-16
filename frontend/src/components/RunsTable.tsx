import Link from "next/link";
import { ChevronRight } from "lucide-react";
import type { EvalRunSummary } from "@/types";
import { formatCost, formatDate } from "@/lib/metrics";
import ScoreBadge from "./ScoreBadge";

// Pure presentational table of eval-run summaries (GET /eval/results). Each row links
// to the run detail page.
export default function RunsTable({ runs }: { runs: EvalRunSummary[] }) {
  return (
    <div className="overflow-hidden rounded-xl border border-gray-200 bg-white shadow-sm">
      <table className="min-w-full divide-y divide-gray-200 text-sm">
        <thead className="bg-gray-50 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">
          <tr>
            <th className="px-4 py-3">Strategy</th>
            <th className="px-4 py-3">Questions</th>
            <th className="px-4 py-3">Hit rate</th>
            <th className="px-4 py-3">Groundedness</th>
            <th className="px-4 py-3">Citations</th>
            <th className="px-4 py-3">Cost</th>
            <th className="hidden px-4 py-3 md:table-cell">When</th>
            <th className="px-4 py-3" />
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {runs.map((run) => (
            <tr key={run.id} className="group transition-colors hover:bg-brand-50/40">
              <td className="px-4 py-3">
                <Link
                  href={`/runs/${run.id}`}
                  className="font-semibold text-gray-900 hover:text-brand-700"
                >
                  {run.strategy}
                </Link>
                <div className="text-xs text-gray-400">{run.id}</div>
              </td>
              <td className="px-4 py-3 text-gray-700">{run.questions}</td>
              <td className="px-4 py-3">
                <ScoreBadge score={run.avg_hit_rate} />
              </td>
              <td className="px-4 py-3">
                <ScoreBadge score={run.avg_groundedness} />
              </td>
              <td className="px-4 py-3">
                <ScoreBadge score={run.avg_citation_coverage} />
              </td>
              <td className="px-4 py-3 text-gray-600">
                {formatCost(run.estimated_cost_usd)}
              </td>
              <td className="hidden px-4 py-3 text-gray-500 md:table-cell">
                {formatDate(run.created_at)}
              </td>
              <td className="px-4 py-3 text-right">
                <Link
                  href={`/runs/${run.id}`}
                  aria-label={`View ${run.strategy}`}
                  className="inline-flex text-gray-300 transition-colors group-hover:text-brand-600"
                >
                  <ChevronRight className="h-5 w-5" />
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
