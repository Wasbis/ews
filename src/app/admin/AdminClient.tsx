"use client";

import { useState } from "react";
import {
  createAoi,
  deleteAoi,
  getPipelineRuns,
  getSites,
  runPipeline,
  updateAoi,
} from "@/lib/api";
import StatusBadge from "@/components/StatusBadge";
import type { PipelineRun, Site } from "@/lib/types";

interface Props {
  initialSites: Site[];
  initialRuns: PipelineRun[];
}

const EMPTY_FORM = {
  name: "",
  lat: "",
  lon: "",
  half_size_deg: "0.1",
  k_threshold: "2.5",
  weather_warning_km: "100",
  weather_critical_km: "50",
};

function buildBoundingBoxPolygon(lat: number, lon: number, halfSize: number): GeoJSON.Polygon {
  return {
    type: "Polygon",
    coordinates: [
      [
        [lon - halfSize, lat - halfSize],
        [lon + halfSize, lat - halfSize],
        [lon + halfSize, lat + halfSize],
        [lon - halfSize, lat + halfSize],
        [lon - halfSize, lat - halfSize],
      ],
    ],
  };
}

export default function AdminClient({ initialSites, initialRuns }: Props) {
  const [sites, setSites] = useState<Site[]>(initialSites);
  const [runs, setRuns] = useState<PipelineRun[]>(initialRuns);
  const [form, setForm] = useState(EMPTY_FORM);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [pipelineStatus, setPipelineStatus] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    const [s, r] = await Promise.all([getSites(), getPipelineRuns()]);
    setSites(s);
    setRuns(r);
  }

  function startEdit(site: Site) {
    setEditingId(site.id);
    setForm({
      name: site.name,
      lat: String(site.lat),
      lon: String(site.lon),
      half_size_deg: "0.1",
      k_threshold: String(site.k_threshold),
      weather_warning_km: String(site.weather_warning_km),
      weather_critical_km: String(site.weather_critical_km),
    });
  }

  function resetForm() {
    setEditingId(null);
    setForm(EMPTY_FORM);
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    const lat = Number(form.lat);
    const lon = Number(form.lon);
    const halfSize = Number(form.half_size_deg);
    const k_threshold = Number(form.k_threshold);
    const weather_warning_km = Number(form.weather_warning_km);
    const weather_critical_km = Number(form.weather_critical_km);

    try {
      if (editingId) {
        await updateAoi(editingId, {
          name: form.name,
          k_threshold,
          weather_warning_km,
          weather_critical_km,
          aoi_geojson: buildBoundingBoxPolygon(lat, lon, halfSize),
        });
      } else {
        await createAoi({
          name: form.name,
          lat,
          lon,
          k_threshold,
          weather_warning_km,
          weather_critical_km,
          aoi_geojson: buildBoundingBoxPolygon(lat, lon, halfSize),
        });
      }
      resetForm();
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menyimpan AOI");
    }
  }

  async function handleDelete(id: number) {
    if (!confirm("Hapus site ini beserta seluruh data terkait?")) return;
    await deleteAoi(id);
    await refresh();
  }

  async function handleRunPipeline(type: "CH4" | "WEATHER") {
    setPipelineStatus((prev) => ({ ...prev, [type]: "Menjalankan..." }));
    try {
      const run = await runPipeline(type);
      setPipelineStatus((prev) => ({ ...prev, [type]: `Selesai: ${run.status}` }));
      await refresh();
    } catch (err) {
      setPipelineStatus((prev) => ({ ...prev, [type]: `Gagal: ${err instanceof Error ? err.message : "error"}` }));
    }
  }

  const totalQualityValid = sites.length; // placeholder summary based on sites count

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold text-gray-900">Admin Panel</h1>
        <p className="text-sm text-gray-500">Konfigurasi AOI/site, jalankan pipeline manual, dan pantau riwayat run.</p>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {/* Pipeline trigger */}
        <div className="rounded-lg border border-gray-200 bg-white p-4">
          <h2 className="mb-3 text-sm font-semibold text-gray-700">Jalankan Pipeline</h2>
          <div className="flex flex-wrap gap-3">
            <div>
              <button
                onClick={() => handleRunPipeline("CH4")}
                className="rounded-md bg-gray-900 px-3 py-2 text-sm font-medium text-white hover:bg-gray-700"
              >
                Run Pipeline CH4
              </button>
              {pipelineStatus.CH4 && <p className="mt-1 text-xs text-gray-500">{pipelineStatus.CH4}</p>}
            </div>
            <div>
              <button
                onClick={() => handleRunPipeline("WEATHER")}
                className="rounded-md bg-gray-900 px-3 py-2 text-sm font-medium text-white hover:bg-gray-700"
              >
                Run Pipeline Cuaca
              </button>
              {pipelineStatus.WEATHER && <p className="mt-1 text-xs text-gray-500">{pipelineStatus.WEATHER}</p>}
            </div>
          </div>

          <h3 className="mb-2 mt-4 text-xs font-semibold uppercase tracking-wide text-gray-400">Riwayat Run</h3>
          <div className="max-h-64 overflow-y-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="text-xs uppercase tracking-wide text-gray-400">
                  <th className="py-1 pr-2">Tipe</th>
                  <th className="py-1 pr-2">Status</th>
                  <th className="py-1 pr-2">Mulai</th>
                  <th className="py-1 pr-2">Ringkasan</th>
                </tr>
              </thead>
              <tbody>
                {runs.map((run) => (
                  <tr key={run.id} className="border-t border-gray-100">
                    <td className="py-1 pr-2 text-gray-700">{run.type}</td>
                    <td className="py-1 pr-2 text-gray-700">{run.status}</td>
                    <td className="py-1 pr-2 text-gray-500">{new Date(run.started_at).toLocaleString("id-ID")}</td>
                    <td className="py-1 pr-2 text-gray-500">{run.log_summary}</td>
                  </tr>
                ))}
                {runs.length === 0 && (
                  <tr>
                    <td colSpan={4} className="py-2 text-center text-gray-400">
                      Belum ada riwayat pipeline.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Site/AOI form */}
        <div className="rounded-lg border border-gray-200 bg-white p-4">
          <h2 className="mb-3 text-sm font-semibold text-gray-700">{editingId ? "Edit Site/AOI" : "Tambah Site/AOI"}</h2>
          {error && <p className="mb-2 text-sm text-red-600">{error}</p>}
          <form onSubmit={handleSubmit} className="grid grid-cols-2 gap-2">
            <label className="col-span-2 text-xs text-gray-500">
              Nama Site
              <input
                required
                value={form.name}
                onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
                className="mt-1 w-full rounded-md border border-gray-300 px-2 py-1.5 text-sm"
              />
            </label>
            <label className="text-xs text-gray-500">
              Latitude
              <input
                required
                disabled={!!editingId}
                type="number"
                step="any"
                value={form.lat}
                onChange={(e) => setForm((f) => ({ ...f, lat: e.target.value }))}
                className="mt-1 w-full rounded-md border border-gray-300 px-2 py-1.5 text-sm disabled:bg-gray-100"
              />
            </label>
            <label className="text-xs text-gray-500">
              Longitude
              <input
                required
                disabled={!!editingId}
                type="number"
                step="any"
                value={form.lon}
                onChange={(e) => setForm((f) => ({ ...f, lon: e.target.value }))}
                className="mt-1 w-full rounded-md border border-gray-300 px-2 py-1.5 text-sm disabled:bg-gray-100"
              />
            </label>
            <label className="text-xs text-gray-500">
              Ukuran AOI (derajat, setengah-sisi)
              <input
                required
                type="number"
                step="any"
                value={form.half_size_deg}
                onChange={(e) => setForm((f) => ({ ...f, half_size_deg: e.target.value }))}
                className="mt-1 w-full rounded-md border border-gray-300 px-2 py-1.5 text-sm"
              />
            </label>
            <label className="text-xs text-gray-500">
              Threshold k (CH4)
              <input
                required
                type="number"
                step="any"
                value={form.k_threshold}
                onChange={(e) => setForm((f) => ({ ...f, k_threshold: e.target.value }))}
                className="mt-1 w-full rounded-md border border-gray-300 px-2 py-1.5 text-sm"
              />
            </label>
            <label className="text-xs text-gray-500">
              Radius Waspada Cuaca (km)
              <input
                required
                type="number"
                step="any"
                value={form.weather_warning_km}
                onChange={(e) => setForm((f) => ({ ...f, weather_warning_km: e.target.value }))}
                className="mt-1 w-full rounded-md border border-gray-300 px-2 py-1.5 text-sm"
              />
            </label>
            <label className="text-xs text-gray-500">
              Radius Kritis Cuaca (km)
              <input
                required
                type="number"
                step="any"
                value={form.weather_critical_km}
                onChange={(e) => setForm((f) => ({ ...f, weather_critical_km: e.target.value }))}
                className="mt-1 w-full rounded-md border border-gray-300 px-2 py-1.5 text-sm"
              />
            </label>

            <div className="col-span-2 mt-1 flex gap-2">
              <button type="submit" className="rounded-md bg-gray-900 px-3 py-1.5 text-sm font-medium text-white hover:bg-gray-700">
                {editingId ? "Simpan Perubahan" : "Tambah Site"}
              </button>
              {editingId && (
                <button
                  type="button"
                  onClick={resetForm}
                  className="rounded-md border border-gray-300 px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
                >
                  Batal
                </button>
              )}
            </div>
          </form>
        </div>
      </div>

      {/* Site list */}
      <div className="rounded-lg border border-gray-200 bg-white p-4">
        <h2 className="mb-3 text-sm font-semibold text-gray-700">Daftar Site ({totalQualityValid})</h2>
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="text-xs uppercase tracking-wide text-gray-400">
              <th className="py-1 pr-2">Nama</th>
              <th className="py-1 pr-2">Lat / Lon</th>
              <th className="py-1 pr-2">k</th>
              <th className="py-1 pr-2">Radius Cuaca (waspada/kritis)</th>
              <th className="py-1 pr-2">Status</th>
              <th className="py-1 pr-2">Aksi</th>
            </tr>
          </thead>
          <tbody>
            {sites.map((site) => (
              <tr key={site.id} className="border-t border-gray-100">
                <td className="py-1 pr-2 text-gray-700">{site.name}</td>
                <td className="py-1 pr-2 text-gray-500">
                  {site.lat.toFixed(4)}, {site.lon.toFixed(4)}
                </td>
                <td className="py-1 pr-2 text-gray-500">{site.k_threshold}</td>
                <td className="py-1 pr-2 text-gray-500">
                  {site.weather_warning_km} / {site.weather_critical_km} km
                </td>
                <td className="py-1 pr-2">
                  <StatusBadge level={site.status} />
                </td>
                <td className="py-1 pr-2">
                  <button onClick={() => startEdit(site)} className="mr-2 text-blue-600 hover:underline">
                    Edit
                  </button>
                  <button onClick={() => handleDelete(site.id)} className="text-red-600 hover:underline">
                    Hapus
                  </button>
                </td>
              </tr>
            ))}
            {sites.length === 0 && (
              <tr>
                <td colSpan={6} className="py-2 text-center text-gray-400">
                  Belum ada site.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
