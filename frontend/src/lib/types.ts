export type AlertLevel = "NORMAL" | "WARNING" | "CRITICAL" | "NO_DATA";
export type AlertType = "CH4" | "WEATHER";
export type AlertStatus = "OPEN" | "ACKNOWLEDGED" | "RESOLVED";
export type PipelineType = "CH4" | "WEATHER";
export type PipelineStatus = "RUNNING" | "SUCCESS" | "FAILED";

export interface Site {
  id: number;
  name: string;
  lat: number;
  lon: number;
  k_threshold: number;
  weather_warning_km: number;
  weather_critical_km: number;
  status: AlertLevel;
  last_alert_at: string | null;
  aoi_geojson: GeoJSON.Polygon | null;
}

export interface TrendPoint {
  date: string;
  pct_vs_baseline: number;
  valid_pixel_fraction: number;
}

export interface SiteDetail extends Site {
  trend: TrendPoint[];
  data_quality_days_valid: number;
  data_quality_days_total: number;
}

export interface Alert {
  id: number;
  site_id: number;
  site_name: string | null;
  type: AlertType;
  level: AlertLevel;
  confidence: number;
  anomaly_fraction: number | null;
  distance_km: number | null;
  eta_hours: number | null;
  detected_at: string;
  satellite_timestamp: string;
  status: AlertStatus;
  notes: string | null;
  message: string | null;
  geom_geojson: GeoJSON.Geometry | null;
}

export interface WeatherSystem {
  id: number;
  lat: number;
  lon: number;
  tbb_value: number;
  observed_at: string;
  projected_path_geojson: GeoJSON.LineString | null;
  confidence: number | null;
  nearest_site_id: number | null;
  nearest_site_name: string | null;
  nearest_distance_km: number | null;
}

export interface PipelineRun {
  id: number;
  type: PipelineType;
  status: PipelineStatus;
  started_at: string;
  finished_at: string | null;
  log_summary: string | null;
}
