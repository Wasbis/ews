"use client";

import { useState } from "react";
import TrendChart from "@/components/TrendChart";
import SiteMap from "@/components/SiteMap";
import { getSiteHeatmap } from "@/lib/api";
import type { Site, TrendPoint } from "@/lib/types";

interface Props {
  site: Site;
  trend: TrendPoint[];
  initialHeatmap: GeoJSON.FeatureCollection;
  initialDate: string | null;
  anomalyZone: GeoJSON.Geometry | null;
}

export default function Ch4Explorer({ site, trend, initialHeatmap, initialDate, anomalyZone }: Props) {
  const [heatmap, setHeatmap] = useState(initialHeatmap);
  const [selectedDate, setSelectedDate] = useState<string | null>(initialDate);
  const [loading, setLoading] = useState(false);

  async function handlePointSelect(isoDate: string) {
    if (isoDate === selectedDate) return;
    setSelectedDate(isoDate);
    setLoading(true);
    try {
      const data = await getSiteHeatmap(site.id, isoDate);
      setHeatmap(data);
    } catch {
      setHeatmap({ type: "FeatureCollection", features: [] });
    } finally {
      setLoading(false);
    }
  }

  // Anomaly sector is tied to the latest detection run - only show it
  // when viewing the latest (most recent) date.
  const isLatest = selectedDate === initialDate;

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <div className="rounded-lg border border-gray-200 bg-white p-4">
        <h2 className="mb-2 text-sm font-semibold text-gray-700">Tren XCH4 (% vs baseline)</h2>
        <TrendChart trend={trend} selectedDate={selectedDate} onPointSelect={handlePointSelect} />
      </div>
      <div className="rounded-lg border border-gray-200 bg-white p-4">
        <div className="mb-2 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-gray-700">Peta AOI &amp; Heatmap</h2>
          <p className="text-xs text-gray-400">
            {loading ? "Memuat..." : selectedDate ? `Tanggal: ${selectedDate}` : "Belum ada data"}
          </p>
        </div>
        <SiteMap site={site} heatmap={heatmap} anomalyZone={isLatest ? anomalyZone : null} />
      </div>
    </div>
  );
}
