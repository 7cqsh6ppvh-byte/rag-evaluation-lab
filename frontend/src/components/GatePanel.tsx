"use client";

import clsx from "clsx";
import { ShieldAlert, ShieldCheck } from "lucide-react";
import type { GateResult } from "@/types";
import { metricLabel } from "@/lib/metrics";

// CI-gate status indicator + per-metric baseline/current/delta table. Mirrors
// rag_lab.gate.check_regression (regress when current < baseline - threshold).
export default function GatePanel({
  gate,
  runLabel,
}: {
  gate: GateResult;
  runLabel?: string;
}) {
  const { passed, threshold, metrics, regressions } = gate;

  return (
    <div className="space-y-5" data-testid="gate-panel">
      <div
        data-testid="gate-status"
        className={clsx(
          "flex items-center gap-4 rounded-xl border p-5",
          passed
            ? "border-green-200 bg-green-50"
            : "border-red-200 bg-red-50",
        )}
      >
        <span
          className={clsx(
            "flex h-12 w-12 items-center justify-center rounded-xl",
            passed ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700",
          )}
        >
          {passed ? (
            <ShieldCheck className="h-6 w-6" />
          ) : (
            <ShieldAlert className="h-6 w-6" />
          )}
        </span>
        <div>
          <div
            className={clsx(
              "text-lg font-bold",
              passed ? "text-green-800" : "text-red-800",
            )}
          >
            {passed ? "PASSED" : "FAILED"}
          </div>
          <p className={clsx("text-sm", passed ? "text-green-700" : "text-red-700")}>
            {passed
              ? "No tracked metric regressed beyond the threshold."
              : `${regressions.length} metric${regressions.length === 1 ? "" : "s"} regressed beyond the threshold.`}
            {runLabel ? ` Evaluated run: ${runLabel}.` : ""}
          </p>
        </div>
        <div className="ml-auto text-right text-xs text-gray-500">
          <div className="font-semibold uppercase tracking-wide">Threshold</div>
          <div className="text-base font-bold text-gray-700">
            −{(threshold * 100).toFixed(0)}%
          </div>
        </div>
      </div>

      <div className="overflow-hidden rounded-xl border border-gray-200 bg-white shadow-sm">
        <table className="min-w-full divide-y divide-gray-200 text-sm">
          <thead className="bg-gray-50 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">
            <tr>
              <th className="px-4 py-3">Metric</th>
              <th className="px-4 py-3">Baseline</th>
              <th className="px-4 py-3">Current</th>
              <th className="px-4 py-3">Delta</th>
              <th className="px-4 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {metrics.map((m) => (
              <tr key={m.metric} data-testid={`gate-row-${m.metric}`}>
                <td className="px-4 py-3 font-medium text-gray-900">
                  {metricLabel(m.metric)}
                </td>
                <td className="px-4 py-3 text-gray-600">
                  {(m.baseline * 100).toFixed(1)}%
                </td>
                <td className="px-4 py-3 text-gray-900">
                  {(m.current * 100).toFixed(1)}%
                </td>
                <td
                  className={clsx(
                    "px-4 py-3 font-semibold",
                    m.delta > 0 ? "text-green-600" : m.delta < 0 ? "text-red-600" : "text-gray-400",
                  )}
                >
                  {m.delta > 0 ? "+" : ""}
                  {(m.delta * 100).toFixed(1)}%
                </td>
                <td className="px-4 py-3">
                  <span
                    className={clsx(
                      "rounded-full px-2 py-0.5 text-xs font-semibold",
                      m.regressed
                        ? "bg-red-100 text-red-700"
                        : "bg-green-100 text-green-700",
                    )}
                  >
                    {m.regressed ? "regression" : "ok"}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
