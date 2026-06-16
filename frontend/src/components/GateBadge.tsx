import clsx from "clsx";
import { ShieldAlert, ShieldCheck } from "lucide-react";

// CI-gate status pill: green PASSED / red FAILED.
export default function GateBadge({ passed }: { passed: boolean }) {
  return (
    <span
      data-testid="gate-badge"
      className={clsx(
        "inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-bold uppercase tracking-wide",
        passed
          ? "border-green-200 bg-green-50 text-green-700"
          : "border-red-200 bg-red-50 text-red-700",
      )}
    >
      {passed ? <ShieldCheck className="h-4 w-4" /> : <ShieldAlert className="h-4 w-4" />}
      {passed ? "Gate passed" : "Gate failed"}
    </span>
  );
}
