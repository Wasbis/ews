"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  exportAlertsUrl,
  getAlerts,
  getSites,
  LEVEL_LABELS,
  updateAlert,
} from "@/lib/api";
import StatusBadge from "@/components/StatusBadge";
import type { Alert, AlertStatus, AlertType, Site } from "@/lib/types";

const TYPE_OPTIONS: { value: "" | AlertType; label: string }[] = [
  { value: "", label: "Semua Tipe" },
  { value: "CH4", label: "CH4" },
  { value: "WEATHER", label: "Cuaca" },
];
const LEVEL_OPTIONS = [
  { value: "", label: "Semua Level" },
  { value: "CRITICAL", label: LEVEL_LABELS.CRITICAL },
  { value: "WARNING", label: LEVEL_LABELS.WARNING },
  { value: "NORMAL", label: LEVEL_LABELS.NORMAL },
  { value: "NO_DATA", label: LEVEL_LABELS.NO_DATA },
];

const STATUS_OPTIONS = [
  { value: "", label: "Semua Status" },
  { value: "OPEN", label: "Open" },
  { value: "ACKNOWLEDGED", label: "Acknowledged" },
  { value: "RESOLVED", label: "Resolved" },
];

export default function AlertFeedClient({
  initialAlerts,
  sites,
}: {
  initialAlerts: Alert[];
  sites: Site[];
}) {
  const [alerts, setAlerts] = useState<Alert[]>(initialAlerts);
  const [siteId, setSiteId] = useState("");
  const [type, setType] = useState("");
  const [level, setLevel] = useState("");
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);
  const [noteDrafts, setNoteDrafts] = useState<Record<number, string>>({});

  async function reload() {
    setLoading(true);
    try {
      const data = await getAlerts({
        site_id: siteId ? Number(siteId) : undefined,
        type: type || undefined,
        level: level || undefined,
        status: status || undefined,
        limit: 100,
      });
      setAlerts(data);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    reload();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [siteId, type, level, status]);

  async function handleStatusChange(alertId: number, newStatus: AlertStatus) {
    await updateAlert(alertId, { status: newStatus });
    reload();
  }

  async function handleSaveNote(alertId: number) {
    const note = noteDrafts[alertId];
    if (note === undefined) return;
    await updateAlert(alertId, { notes: note });
    reload();
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-semibold text-gray-900">Alert Feed</h1>
          <p className="text-sm text-gray-500">
            Daftar seluruh alert dari pipeline CH4 dan cuaca.
          </p>
        </div>
        <a
          href={exportAlertsUrl()}
          className="rounded-md border border-gray-300 bg-white px-3 py-1.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
        >
          Export CSV
        </a>
      </div>

      <div className="flex flex-wrap gap-2 rounded-lg border border-gray-200 bg-white p-3">
        <select
          value={siteId}
          onChange={(e) => setSiteId(e.target.value)}
          className="rounded-md border border-gray-300 px-2 py-1.5 text-sm"
        >
          <option value="">Semua Site</option>
          {sites.map((s) => (
            <option key={s.id} value={s.id}>
              {s.name}
            </option>
          ))}
        </select>
        <select
          value={type}
          onChange={(e) => setType(e.target.value)}
          className="rounded-md border border-gray-300 px-2 py-1.5 text-sm"
        >
          {TYPE_OPTIONS.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
        <select
          value={level}
          onChange={(e) => setLevel(e.target.value)}
          className="rounded-md border border-gray-300 px-2 py-1.5 text-sm"
        >
          {LEVEL_OPTIONS.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="rounded-md border border-gray-300 px-2 py-1.5 text-sm"
        >
          {STATUS_OPTIONS.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
        {loading && (
          <span className="self-center text-xs text-gray-400">Memuat...</span>
        )}
      </div>

      <div className="space-y-3">
        {alerts.map((alert) => (
          <div
            key={alert.id}
            className="rounded-lg border border-gray-200 bg-white p-4"
          >
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <div className="flex items-center gap-2">
                  <StatusBadge level={alert.level} />
                  <span className="text-sm font-semibold text-gray-900">
                    {alert.type === "CH4"
                      ? "Anomali CH4"
                      : "Sistem Cuaca Ekstrem"}
                  </span>
                  {alert.site_id ? (
                    <Link
                      href={`/sites/${alert.site_id}`}
                      className="text-sm text-blue-600 hover:underline"
                    >
                      {alert.site_name}
                    </Link>
                  ) : (
                    <span className="text-sm text-gray-500">
                      {alert.site_name}
                    </span>
                  )}
                </div>
                <p className="mt-1 text-sm text-gray-600">{alert.message}</p>
                <p className="mt-1 text-xs text-gray-400">
                  Terdeteksi:{" "}
                  {new Date(alert.detected_at).toLocaleString("id-ID")} ·
                  Confidence: {Math.round(alert.confidence * 100)}%
                  {alert.distance_km != null &&
                    ` · Jarak: ${alert.distance_km.toFixed(1)} km`}
                  {alert.eta_hours != null &&
                    ` · ETA: ${alert.eta_hours.toFixed(1)} jam`}
                </p>
              </div>

              <select
                value={alert.status}
                onChange={(e) =>
                  handleStatusChange(alert.id, e.target.value as AlertStatus)
                }
                className="rounded-md border border-gray-300 px-2 py-1 text-sm"
              >
                <option value="OPEN">Open</option>
                <option value="ACKNOWLEDGED">Acknowledged</option>
                <option value="RESOLVED">Resolved</option>
              </select>
            </div>

            <div className="mt-3 flex gap-2">
              <input
                type="text"
                placeholder="Tambahkan catatan..."
                defaultValue={alert.notes ?? ""}
                onChange={(e) =>
                  setNoteDrafts((prev) => ({
                    ...prev,
                    [alert.id]: e.target.value,
                  }))
                }
                className="flex-1 rounded-md border border-gray-300 px-2 py-1 text-sm"
              />
              <button
                onClick={() => handleSaveNote(alert.id)}
                className="rounded-md bg-gray-900 px-3 py-1 text-sm font-medium text-white hover:bg-gray-700"
              >
                Simpan Catatan
              </button>
            </div>
          </div>
        ))}

        {alerts.length === 0 && !loading && (
          <div className="rounded-lg border border-gray-200 bg-white p-6 text-center text-sm text-gray-400">
            Tidak ada alert dengan filter ini.
          </div>
        )}
      </div>
    </div>
  );
}
