"use client";

import { useState } from "react";
import { ChevronDown, ChevronRight } from "lucide-react";
import clsx from "clsx";
import type { QuestionResult } from "@/types";
import ScoreBadge from "./ScoreBadge";

// Per-question breakdown with an expandable row revealing the answer, citations and
// retrieved chunks.
export default function QuestionResultsTable({
  results,
}: {
  results: QuestionResult[];
}) {
  const [open, setOpen] = useState<number | null>(null);

  return (
    <div className="overflow-hidden rounded-xl border border-gray-200 bg-white shadow-sm">
      <table className="min-w-full divide-y divide-gray-200 text-sm">
        <thead className="bg-gray-50 text-left text-xs font-semibold uppercase tracking-wide text-gray-500">
          <tr>
            <th className="px-4 py-3">Question</th>
            <th className="px-4 py-3">Hit rate</th>
            <th className="px-4 py-3">Groundedness</th>
            <th className="px-4 py-3">Citation cov.</th>
            <th className="px-4 py-3" />
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {results.map((q, i) => {
            const expanded = open === i;
            return (
              <>
                <tr
                  key={`row-${i}`}
                  className={clsx(
                    "cursor-pointer transition-colors hover:bg-brand-50/40",
                    expanded && "bg-brand-50/40",
                  )}
                  onClick={() => setOpen(expanded ? null : i)}
                >
                  <td className="px-4 py-3 font-medium text-gray-900">{q.query}</td>
                  <td className="px-4 py-3">
                    <ScoreBadge score={q.hit_rate} />
                  </td>
                  <td className="px-4 py-3">
                    <ScoreBadge score={q.groundedness} />
                  </td>
                  <td className="px-4 py-3">
                    <ScoreBadge score={q.citation_coverage} />
                  </td>
                  <td className="px-4 py-3 text-right text-gray-400">
                    {expanded ? (
                      <ChevronDown className="h-4 w-4" />
                    ) : (
                      <ChevronRight className="h-4 w-4" />
                    )}
                  </td>
                </tr>
                {expanded && (
                  <tr key={`detail-${i}`} className="bg-gray-50">
                    <td colSpan={5} className="px-4 py-4">
                      <div className="space-y-3 text-xs">
                        <div>
                          <div className="font-semibold uppercase tracking-wide text-gray-500">
                            Answer
                          </div>
                          <p className="mt-1 text-gray-800">{q.answer}</p>
                        </div>
                        <div>
                          <div className="font-semibold uppercase tracking-wide text-gray-500">
                            Citations ({q.citations.length})
                          </div>
                          {q.citations.length ? (
                            <ul className="mt-1 list-disc space-y-0.5 pl-5 text-gray-700">
                              {q.citations.map((c, ci) => (
                                <li key={ci}>{c}</li>
                              ))}
                            </ul>
                          ) : (
                            <p className="mt-1 italic text-gray-400">No citations.</p>
                          )}
                        </div>
                        <div>
                          <div className="font-semibold uppercase tracking-wide text-gray-500">
                            Retrieved chunks ({q.retrieved.length})
                          </div>
                          <ul className="mt-1 space-y-1">
                            {q.retrieved.map((r, ri) => (
                              <li
                                key={ri}
                                className="rounded border border-gray-200 bg-white px-2 py-1 text-gray-700"
                              >
                                <span className="mr-2 rounded bg-brand-50 px-1.5 py-0.5 font-mono text-[10px] text-brand-700">
                                  {(r.score * 100).toFixed(0)}%
                                </span>
                                {r.content.slice(0, 140)}
                                {r.content.length > 140 ? "…" : ""}
                              </li>
                            ))}
                          </ul>
                        </div>
                      </div>
                    </td>
                  </tr>
                )}
              </>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
