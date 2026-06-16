import clsx from "clsx";
import { scoreTier } from "@/lib/metrics";

interface Props {
  score: number;
  label?: string;
  className?: string;
}

const TIER_STYLES: Record<string, string> = {
  high: "bg-green-50 text-green-700 border-green-200",
  mid: "bg-amber-50 text-amber-700 border-amber-200",
  low: "bg-red-50 text-red-700 border-red-200",
};

// A 0..1 score rendered as a color-tiered percentage badge. The percentage text uses
// `text-{green,amber,red}-600` markers so tests can assert tier color.
export default function ScoreBadge({ score, label, className }: Props) {
  const tier = scoreTier(score);
  const pctText = `${Math.round(score * 100)}%`;
  const colorText =
    tier === "high" ? "text-green-600" : tier === "mid" ? "text-amber-600" : "text-red-600";
  return (
    <span
      className={clsx(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold",
        TIER_STYLES[tier],
        className,
      )}
    >
      {label && <span className="font-medium opacity-80">{label}</span>}
      <span className={colorText}>{pctText}</span>
    </span>
  );
}
