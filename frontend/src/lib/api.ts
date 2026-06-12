import type { Alert, AlertStatus, PipelineRun, PipelineType, Site, SiteDetail, WeatherSystem } from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(`API ${path} failed: ${res.status} ${await res.text()}`);
  }
  return res.json() as Promise<T>;
}

export function getSites(): Promise<Site[]> {
  return apiFetch("/sites");
}

export function getSite(id: number, days = 90): Promise<SiteDetail> {
  return apiFetch(`/sites/${id}?days=${days}`);
}

export interface HeatmapResponse extends GeoJSON.FeatureCollection {
  observed_at?: string;
}

export function getSiteHeatmap(id: number, date?: string): Promise<HeatmapResponse> {
  const suffix = date ? `?date=${date}` : "";
  return apiFetch(`/sites/${id}/heatmap${suffix}`);
}

export function getAlerts(params?: {
  site_id?: number;
  type?: string;
  level?: string;
  status?: string;
  limit?: number;
}): Promise<Alert[]> {
  const qs = new URLSearchParams();
  if (params?.site_id) qs.set("site_id", String(params.site_id));
  if (params?.type) qs.set("type", params.type);
  if (params?.level) qs.set("level", params.level);
  if (params?.status) qs.set("status", params.status);
  if (params?.limit) qs.set("limit", String(params.limit));
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return apiFetch(`/alerts${suffix}`);
}

export function updateAlert(id: number, payload: { status?: AlertStatus; notes?: string }): Promise<Alert> {
  return apiFetch(`/alerts/${id}`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function getActiveWeather(): Promise<WeatherSystem[]> {
  return apiFetch("/weather/active");
}

export function getPipelineRuns(): Promise<PipelineRun[]> {
  return apiFetch("/pipeline/runs");
}

export function runPipeline(type: PipelineType, siteId?: number): Promise<PipelineRun> {
  return apiFetch(`/pipeline/run/${type.toLowerCase()}`, {
    method: "POST",
    body: JSON.stringify({ site_id: siteId ?? null }),
  });
}

export function createAoi(payload: {
  name: string;
  lat: number;
  lon: number;
  k_threshold: number;
  weather_warning_km: number;
  weather_critical_km: number;
  aoi_geojson: GeoJSON.Polygon;
}): Promise<Site> {
  return apiFetch("/aoi", { method: "POST", body: JSON.stringify(payload) });
}

export function updateAoi(
  id: number,
  payload: Partial<{
    name: string;
    k_threshold: number;
    weather_warning_km: number;
    weather_critical_km: number;
    aoi_geojson: GeoJSON.Polygon;
  }>
): Promise<Site> {
  return apiFetch(`/aoi/${id}`, { method: "PATCH", body: JSON.stringify(payload) });
}

export function deleteAoi(id: number): Promise<{ deleted: number }> {
  return apiFetch(`/aoi/${id}`, { method: "DELETE" });
}

export function exportAlertsUrl(): string {
  return `${API_BASE}/alerts/export`;
}

export const LEVEL_COLORS: Record<string, string> = {
  CRITICAL: "#dc2626",
  WARNING: "#ca8a04",
  NORMAL: "#16a34a",
  NO_DATA: "#6b7280",
};

export const LEVEL_LABELS: Record<string, string> = {
  CRITICAL: "Kritis",
  WARNING: "Waspada",
  NORMAL: "Normal",
  NO_DATA: "Tidak Ada Data",
};
