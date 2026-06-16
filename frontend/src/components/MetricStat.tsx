import clsx from "clsx";
import type { LucideIcon } from "lucide-react";

interface Props {
  label: string;
  value: string;
  icon?: LucideIcon;
  hint?: string;
  trend?: number; // signed delta vs. some baseline, optional
  accent?: "brand" | "green" | "amber" | "red" | "gray";
}

const ACCENT: Record<string, string> = {
  brand: "text-brand-600 bg-brand-50",
  green: "text-green-600 bg-green-50",
  amber: "text-amber-600 bg-amber-50",
  red: "text-red-600 bg-red-50",
  gray: "text-gray-600 bg-gray-100",
};

export default function MetricStat({
  label,
  value,
  icon: Icon,
  hint,
  trend,
  accent = "brand",
}: Props) {
  return (
    <div className="card flex items-start justify-between gap-3 p-5">
      <div>
        <div className="text-xs font-medium uppercase tracking-wide text-gray-500">
          {label}
        </div>
        <div className="mt-1 text-2xl font-bold text-gray-900">{value}</div>
        {hint && <div className="mt-1 text-xs text-gray-400">{hint}</div>}
        {trend !== undefined && (
          <div
            className={clsx(
              "mt-1 text-xs font-medium",
              trend > 0 ? "text-green-600" : trend < 0 ? "text-red-600" : "text-gray-400",
            )}
          >
            {trend > 0 ? "▲" : trend < 0 ? "▼" : "—"} {Math.abs(trend * 100).toFixed(1)}%
          </div>
        )}
      </div>
      {Icon && (
        <span
          className={clsx(
            "flex h-10 w-10 items-center justify-center rounded-lg",
            ACCENT[accent],
          )}
        >
          <Icon className="h-5 w-5" />
        </span>
      )}
    </div>
  );
}
