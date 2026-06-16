"use client";

import {
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";

export interface RadarSeries {
  name: string;
  color: string;
  values: Record<string, number>;
}

interface Props {
  axes: { key: string; label: string }[];
  series: RadarSeries[];
}

// Radar chart comparing one or two metric series across the eval axes.
export default function MetricRadarChart({ axes, series }: Props) {
  const data = axes.map((axis) => {
    const row: Record<string, number | string> = { axis: axis.label };
    series.forEach((s) => {
      row[s.name] = s.values[axis.key] ?? 0;
    });
    return row;
  });

  return (
    <div className="h-72 w-full" data-testid="metric-radar-chart">
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart data={data} outerRadius="72%">
          <PolarGrid stroke="#e5e7eb" />
          <PolarAngleAxis dataKey="axis" tick={{ fontSize: 12, fill: "#6b7280" }} />
          <PolarRadiusAxis
            domain={[0, 1]}
            tickFormatter={(v: number) => `${Math.round(v * 100)}%`}
            tick={{ fontSize: 10, fill: "#9ca3af" }}
          />
          {series.map((s) => (
            <Radar
              key={s.name}
              name={s.name}
              dataKey={s.name}
              stroke={s.color}
              fill={s.color}
              fillOpacity={0.25}
            />
          ))}
          <Tooltip
            formatter={(v: number) => `${(v * 100).toFixed(1)}%`}
            contentStyle={{ borderRadius: 8, fontSize: 12, border: "1px solid #e5e7eb" }}
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}
