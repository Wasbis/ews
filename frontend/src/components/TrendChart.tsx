"use client";

import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { MouseHandlerDataParam } from "recharts/types/synchronisation/types";
import type { TrendPoint } from "@/lib/types";

interface Props {
  trend: TrendPoint[];
  selectedDate?: string | null;
  onPointSelect?: (isoDate: string) => void;
}

export default function TrendChart({ trend, selectedDate, onPointSelect }: Props) {
  const data = trend.map((point) => ({
    isoDate: point.date.slice(0, 10),
    date: new Date(point.date).toLocaleDateString("id-ID", { day: "2-digit", month: "short" }),
    pct_vs_baseline: Math.round(point.pct_vs_baseline * 10) / 10,
    valid_pixel_fraction: Math.round(point.valid_pixel_fraction * 100),
  }));

  if (data.length === 0) {
    return <p className="text-sm text-gray-400">Belum ada data tren.</p>;
  }

  const selectedIndex = selectedDate ? data.findIndex((d) => d.isoDate === selectedDate) : -1;

  const handleClick = (state: MouseHandlerDataParam) => {
    if (!onPointSelect || typeof state.activeTooltipIndex !== "number") return;
    const point = data[state.activeTooltipIndex];
    if (point) onPointSelect(point.isoDate);
  };

  return (
    <div>
      <ResponsiveContainer width="100%" height={280}>
        <LineChart
          data={data}
          margin={{ top: 10, right: 16, left: 0, bottom: 0 }}
          onClick={handleClick}
          style={{ cursor: onPointSelect ? "pointer" : "default" }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
          <XAxis dataKey="date" tick={{ fontSize: 12 }} />
          <YAxis tick={{ fontSize: 12 }} unit="%" />
          <Tooltip formatter={(value: number) => [`${value}%`, "vs baseline"]} />
          <ReferenceLine y={0} stroke="#9ca3af" strokeDasharray="2 2" />
          <ReferenceLine y={20} stroke="#ca8a04" strokeDasharray="2 2" label={{ value: "Waspada", fontSize: 11, fill: "#ca8a04" }} />
          <ReferenceLine y={40} stroke="#dc2626" strokeDasharray="2 2" label={{ value: "Kritis", fontSize: 11, fill: "#dc2626" }} />
          <Line type="monotone" dataKey="pct_vs_baseline" stroke="#2563eb" strokeWidth={2} dot={false} name="% vs baseline" />
          {selectedIndex >= 0 && (
            <ReferenceLine x={data[selectedIndex].date} stroke="#2563eb" strokeWidth={2} />
          )}
        </LineChart>
      </ResponsiveContainer>
      {onPointSelect && (
        <p className="mt-1 text-center text-xs text-gray-400">Klik titik pada grafik untuk melihat heatmap di tanggal tersebut</p>
      )}
    </div>
  );
}
