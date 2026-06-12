import Link from "next/link";
import { notFound } from "next/navigation";
import { getAlerts, getSite, getSiteHeatmap, type HeatmapResponse } from "@/lib/api";
import StatusBadge from "@/components/StatusBadge";
import Ch4Explorer from "@/components/Ch4Explorer";

export default async function SiteDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const siteId = Number(id);

  let site;
  try {
    site = await getSite(siteId, 1100);
  } catch {
    notFound();
  }

  const [heatmap, alerts] = await Promise.all([
    getSiteHeatmap(siteId).catch((): HeatmapResponse => ({ type: "FeatureCollection", features: [] })),
    getAlerts({ site_id: siteId, limit: 20 }).catch(() => []),
  ]);

  const anomalyZone =
    alerts.find((a) => a.type === "CH4" && a.geom_geojson)?.geom_geojson ?? null;

  const dataQualityPct =
    site.data_quality_days_total > 0
      ? Math.round((site.data_quality_days_valid / site.data_quality_days_total) * 100)
      : 0;

  return (
    <div className="space-y-4">
      <div>
        <Link href="/" className="text-sm text-blue-600 hover:underline">
          ← Kembali ke Peta Overview
        </Link>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-semibold text-gray-900">{site.name}</h1>
          <p className="text-sm text-gray-500">
            Lat {site.lat.toFixed(4)}, Lon {site.lon.toFixed(4)} · k threshold {site.k_threshold}
          </p>
        </div>
        <StatusBadge level={site.status} />
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <div className="rounded-lg border border-gray-200 bg-white p-4">
          <p className="text-xs uppercase tracking-wide text-gray-400">Status terkini</p>
          <div className="mt-2">
            <StatusBadge level={site.status} />
          </div>
          {site.last_alert_at && (
            <p className="mt-2 text-xs text-gray-500">
              Alert terakhir: {new Date(site.last_alert_at).toLocaleString("id-ID")}
            </p>
          )}
        </div>

        <div className="rounded-lg border border-gray-200 bg-white p-4">
          <p className="text-xs uppercase tracking-wide text-gray-400">Kualitas Data</p>
          <p className="mt-2 text-2xl font-semibold text-gray-900">{dataQualityPct}%</p>
          <p className="mt-1 text-xs text-gray-500">
            {site.data_quality_days_valid} dari {site.data_quality_days_total} hari memiliki data valid (qa ≥ 0.5)
          </p>
        </div>

        <div className="rounded-lg border border-gray-200 bg-white p-4">
          <p className="text-xs uppercase tracking-wide text-gray-400">Threshold Cuaca</p>
          <p className="mt-2 text-sm text-gray-700">Waspada &lt; {site.weather_warning_km} km</p>
          <p className="text-sm text-gray-700">Kritis &lt; {site.weather_critical_km} km</p>
        </div>
      </div>

      <Ch4Explorer
        site={site}
        trend={site.trend}
        initialHeatmap={heatmap}
        initialDate={heatmap.observed_at ?? null}
        anomalyZone={anomalyZone}
      />

      <div className="rounded-lg border border-gray-200 bg-white p-4">
        <h2 className="mb-2 text-sm font-semibold text-gray-700">Riwayat Alert</h2>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[600px] text-left text-sm">
            <thead>
              <tr className="border-b border-gray-200 text-xs uppercase tracking-wide text-gray-400">
                <th className="py-2 pr-4">Waktu</th>
                <th className="py-2 pr-4">Tipe</th>
                <th className="py-2 pr-4">Level</th>
                <th className="py-2 pr-4">Confidence</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2 pr-4">Pesan</th>
              </tr>
            </thead>
            <tbody>
              {alerts.map((alert) => (
                <tr key={alert.id} className="border-b border-gray-100">
                  <td className="py-2 pr-4 text-gray-600">{new Date(alert.detected_at).toLocaleString("id-ID")}</td>
                  <td className="py-2 pr-4 text-gray-600">{alert.type === "CH4" ? "CH4" : "Cuaca"}</td>
                  <td className="py-2 pr-4">
                    <StatusBadge level={alert.level} />
                  </td>
                  <td className="py-2 pr-4 text-gray-600">{Math.round(alert.confidence * 100)}%</td>
                  <td className="py-2 pr-4 text-gray-600">{alert.status}</td>
                  <td className="py-2 pr-4 text-gray-600">{alert.message}</td>
                </tr>
              ))}
              {alerts.length === 0 && (
                <tr>
                  <td colSpan={6} className="py-4 text-center text-sm text-gray-400">
                    Belum ada alert untuk site ini.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
