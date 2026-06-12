import Link from "next/link";
import { getActiveWeather, getAlerts, getSites } from "@/lib/api";
import OverviewMap from "@/components/OverviewMap";
import StatusBadge from "@/components/StatusBadge";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

async function getCombinedHeatmap(siteIds: number[]): Promise<GeoJSON.FeatureCollection> {
  const features: GeoJSON.Feature[] = [];
  for (const id of siteIds) {
    try {
      const res = await fetch(`${API_BASE}/sites/${id}/heatmap`, { cache: "no-store" });
      if (!res.ok) continue;
      const data = await res.json();
      features.push(...(data.features || []));
    } catch {
      // ignore individual site failures
    }
  }
  return { type: "FeatureCollection", features };
}

export default async function OverviewPage() {
  const [sites, alerts, weather] = await Promise.all([
    getSites().catch(() => []),
    getAlerts({ limit: 5 }).catch(() => []),
    getActiveWeather().catch(() => []),
  ]);

  const heatmap = await getCombinedHeatmap(sites.map((s) => s.id));

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-gray-900">Peta Overview</h1>
          <p className="text-sm text-gray-500">
            Status seluruh site dipantau berdasarkan deteksi anomali CH4 dan EWS cuaca ekstrem.
          </p>
        </div>
        <p className="text-sm text-gray-400">Terakhir diperbarui: {new Date().toLocaleString("id-ID")}</p>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-4">
        <div className="lg:col-span-3">
          <OverviewMap sites={sites} weatherSystems={weather} heatmap={heatmap} />
        </div>

        <div className="space-y-4">
          <div className="rounded-lg border border-gray-200 bg-white p-4">
            <h2 className="mb-2 text-sm font-semibold text-gray-700">Status Site</h2>
            <ul className="space-y-2">
              {sites.map((site) => (
                <li key={site.id}>
                  <Link
                    href={`/sites/${site.id}`}
                    className="flex items-center justify-between rounded-md px-2 py-1.5 hover:bg-gray-50"
                  >
                    <span className="text-sm text-gray-800">{site.name}</span>
                    <StatusBadge level={site.status} />
                  </Link>
                </li>
              ))}
              {sites.length === 0 && <p className="text-sm text-gray-400">Belum ada site dikonfigurasi.</p>}
            </ul>
          </div>

          <div className="rounded-lg border border-gray-200 bg-white p-4">
            <div className="mb-2 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-gray-700">Alert Terbaru</h2>
              <Link href="/alerts" className="text-xs text-blue-600 hover:underline">
                Lihat semua
              </Link>
            </div>
            <ul className="space-y-2">
              {alerts.map((alert) => (
                <li key={alert.id} className="rounded-md border border-gray-100 p-2">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium text-gray-800">{alert.site_name}</span>
                    <StatusBadge level={alert.level} />
                  </div>
                  <p className="mt-1 text-xs text-gray-500">{alert.message}</p>
                  <p className="mt-1 text-xs text-gray-400">
                    {new Date(alert.detected_at).toLocaleString("id-ID")}
                  </p>
                </li>
              ))}
              {alerts.length === 0 && <p className="text-sm text-gray-400">Belum ada alert.</p>}
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
