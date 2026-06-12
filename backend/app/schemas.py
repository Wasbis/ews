from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models import AlertLevel, AlertStatus, AlertType, PipelineStatus, PipelineType


# ---------- Sites / AOI ----------

class SiteBase(BaseModel):
    name: str
    lat: float
    lon: float
    k_threshold: float = 2.5
    weather_warning_km: float = 100.0
    weather_critical_km: float = 50.0


class SiteCreate(SiteBase):
    aoi_geojson: dict  # GeoJSON Polygon


class SiteUpdate(BaseModel):
    name: Optional[str] = None
    k_threshold: Optional[float] = None
    weather_warning_km: Optional[float] = None
    weather_critical_km: Optional[float] = None
    aoi_geojson: Optional[dict] = None


class SiteOut(SiteBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: AlertLevel
    last_alert_at: Optional[datetime] = None
    aoi_geojson: Optional[dict] = None


# ---------- Alerts ----------

class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    site_id: int
    site_name: Optional[str] = None
    type: AlertType
    level: AlertLevel
    confidence: float
    anomaly_fraction: Optional[float] = None
    distance_km: Optional[float] = None
    eta_hours: Optional[float] = None
    detected_at: datetime
    satellite_timestamp: datetime
    status: AlertStatus
    notes: Optional[str] = None
    message: Optional[str] = None
    geom_geojson: Optional[dict] = None


class AlertUpdate(BaseModel):
    status: Optional[AlertStatus] = None
    notes: Optional[str] = None


# ---------- Trend / heatmap ----------

class TrendPoint(BaseModel):
    date: datetime
    pct_vs_baseline: float
    valid_pixel_fraction: float


class SiteDetailOut(SiteOut):
    trend: list[TrendPoint] = []
    data_quality_days_valid: int = 0
    data_quality_days_total: int = 0


# ---------- Weather ----------

class WeatherSystemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lat: float
    lon: float
    tbb_value: float
    observed_at: datetime
    projected_path_geojson: Optional[dict] = None
    confidence: Optional[float] = None
    nearest_site_id: Optional[int] = None
    nearest_site_name: Optional[str] = None
    nearest_distance_km: Optional[float] = None


# ---------- Pipeline ----------

class PipelineRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: PipelineType
    status: PipelineStatus
    started_at: datetime
    finished_at: Optional[datetime] = None
    log_summary: Optional[str] = None


class PipelineRunRequest(BaseModel):
    site_id: Optional[int] = None
