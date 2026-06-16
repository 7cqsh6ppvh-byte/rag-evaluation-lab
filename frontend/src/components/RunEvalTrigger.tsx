"use client";

import { useState } from "react";
import { Play, Loader2 } from "lucide-react";
import { api } from "@/lib/api";
import type { EvalRunPayload } from "@/types";

interface Props {
  onComplete?: (run: EvalRunPayload) => void;
}

// "Run eval" trigger backed by POST /eval/run (falls back to a synthesized demo run
// when offline). Lets the user pick a strategy name and fires a run.
export default function RunEvalTrigger({ onComplete }: Props) {
  const [strategy, setStrategy] = useState("semantic-v3");
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastResult, setLastResult] = useState<EvalRunPayload | null>(null);

  async function handleRun() {
    setRunning(true);
    setError(null);
    try {
      const run = await api.runEval(strategy.trim() || "ad-hoc-run");
      setLastResult(run);
      onComplete?.(run);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Run failed");
    } finally {
      setRunning(false);
    }
  }

  return (
    <div className="card" data-testid="run-eval-trigger">
      <h2 className="text-sm font-semibold text-gray-900">Run a new evaluation</h2>
      <p className="mt-1 text-xs text-gray-500">
        Executes the golden-question suite under a named strategy via{" "}
        <code className="rounded bg-gray-100 px-1">POST /eval/run</code>.
      </p>
      <div className="mt-3 flex flex-col gap-2 sm:flex-row">
        <input
          aria-label="Strategy name"
          value={strategy}
          onChange={(e) => setStrategy(e.target.value)}
          placeholder="strategy name"
          className="flex-1 rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
        />
        <button onClick={handleRun} disabled={running} className="btn-primary">
          {running ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Running…
            </>
          ) : (
            <>
              <Play className="h-4 w-4" />
              Run eval
            </>
          )}
        </button>
      </div>
      {error && <p className="mt-2 text-xs text-red-600">{error}</p>}
      {lastResult && (
        <div
          data-testid="run-eval-result"
          className="mt-3 rounded-lg border border-green-200 bg-green-50 px-3 py-2 text-xs text-green-800"
        >
          Completed <span className="font-semibold">{lastResult.strategy}</span> —{" "}
          {lastResult.metrics.questions} questions, hit rate{" "}
          {(lastResult.metrics.avg_hit_rate * 100).toFixed(0)}%.
        </div>
      )}
    </div>
  );
}
