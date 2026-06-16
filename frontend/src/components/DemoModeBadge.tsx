"use client";

import { useEffect, useState } from "react";
import { FlaskConical, Wifi } from "lucide-react";
import { isDemoMode, subscribeDemoMode } from "@/lib/demoMode";

// Visible indicator of whether the UI is serving bundled demo data (API unreachable)
// or live data from the backend. Subscribes to the global demo-mode store.
export default function DemoModeBadge() {
  const [demo, setDemo] = useState<boolean | null>(null);

  useEffect(() => {
    setDemo(isDemoMode());
    return subscribeDemoMode(setDemo);
  }, []);

  // Until the first request resolves we don't know the mode; render neutral.
  if (demo === null) {
    return (
      <span
        data-testid="demo-badge-pending"
        className="inline-flex items-center gap-1.5 rounded-full border border-gray-200 bg-gray-50 px-3 py-1 text-xs font-medium text-gray-400"
      >
        <span className="h-2 w-2 rounded-full bg-gray-300" />
        Checking API…
      </span>
    );
  }

  if (demo) {
    return (
      <span
        data-testid="demo-badge"
        title="The backend was unreachable — showing bundled demo data."
        className="inline-flex items-center gap-1.5 rounded-full border border-amber-300 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-700"
      >
        <FlaskConical className="h-3.5 w-3.5" />
        Demo mode
      </span>
    );
  }

  return (
    <span
      data-testid="live-badge"
      title="Connected to the live RAG Evaluation Lab API."
      className="inline-flex items-center gap-1.5 rounded-full border border-emerald-300 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700"
    >
      <Wifi className="h-3.5 w-3.5" />
      Live API
    </span>
  );
}
