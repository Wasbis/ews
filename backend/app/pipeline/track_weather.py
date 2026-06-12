"""Extreme weather tracking via optical flow (PRD section 11.3, UC-02).

1. Identify active convective systems: TBB < 235K
2. Optical flow (Farneback) between two consecutive frames (t-10min, t)
3. Extrapolate position +6h / +12h / +24h
4. Distance from projected path to each site -> WARNING (<100km) / CRITICAL (<50km)
"""

import math
from datetime import datetime, timedelta

import cv2
import numpy as np
from geoalchemy2.shape import from_shape
from shapely.geometry import LineString, Point
from sqlalchemy.orm import Session

from app.models import Alert, AlertLevel, AlertType, Site, WeatherProjection, WeatherSystem
from app.pipeline.ingest_himawari import fetch_himawari_frames

TBB_CONVECTIVE_THRESHOLD_K = 235.0
FRAMES_PER_HOUR = 6  # Himawari full-disk every 10 minutes


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _grid_to_latlon(row: float, col: float, meta: dict) -> tuple[float, float]:
    lat = meta["lat_max"] - row * meta["res_deg"]
    lon = meta["lon_min"] + col * meta["res_deg"]
    return lat, lon


def _normalize_frame(frame: np.ndarray) -> np.ndarray:
    norm = (frame - frame.min()) / max(frame.max() - frame.min(), 1e-6)
    return (norm * 255).astype(np.uint8)


def run(db: Session) -> list[Alert]:
    meta = fetch_himawari_frames()
    frame_prev = meta["frame_t_minus_10"]
    frame_curr = meta["frame_t"]
    observed_at = meta["observed_at"]

    mask_curr = frame_curr < TBB_CONVECTIVE_THRESHOLD_K
    if not mask_curr.any():
        print("[track_weather] no active convective system detected (TBB < 235K)")
        return []

    img_prev = _normalize_frame(frame_prev)
    img_curr = _normalize_frame(frame_curr)

    flow = cv2.calcOpticalFlowFarneback(
        img_prev, img_curr, None, pyr_scale=0.5, levels=3, winsize=9, iterations=3, poly_n=5, poly_sigma=1.1, flags=0
    )

    rows, cols = np.where(mask_curr)
    centroid_row, centroid_col = float(np.mean(rows)), float(np.mean(cols))

    flow_row = float(np.mean(flow[rows, cols, 1]))  # row displacement per frame (10 min)
    flow_col = float(np.mean(flow[rows, cols, 0]))  # col displacement per frame (10 min)

    min_tbb = float(frame_curr[rows, cols].min())
    centroid_lat, centroid_lon = _grid_to_latlon(centroid_row, centroid_col, meta)

    weather_system = WeatherSystem(
        geom=from_shape(Point(centroid_lon, centroid_lat), srid=4326),
        lat=centroid_lat,
        lon=centroid_lon,
        tbb_value=round(min_tbb, 1),
        observed_at=observed_at,
        source=meta["source"],
    )
    db.add(weather_system)
    db.flush()

    # Confidence: optical flow assumes consistent linear motion. Large
    # direction changes between frames would lower this; for the mockup we
    # use flow magnitude consistency as a proxy.
    speed = math.hypot(flow_row, flow_col)
    confidence = 1.0 if speed > 0.05 else 0.5

    path_points = [(centroid_lat, centroid_lon)]
    projections_hours = {}
    for hours, frames in [(6, 6 * FRAMES_PER_HOUR), (12, 12 * FRAMES_PER_HOUR), (24, 24 * FRAMES_PER_HOUR)]:
        proj_row = centroid_row + flow_row * frames
        proj_col = centroid_col + flow_col * frames
        proj_lat, proj_lon = _grid_to_latlon(proj_row, proj_col, meta)
        path_points.append((proj_lat, proj_lon))
        projections_hours[hours] = (proj_lat, proj_lon)

    line = LineString([(lon, lat) for lat, lon in path_points])
    projection = WeatherProjection(
        weather_system_id=weather_system.id,
        projected_path=from_shape(line, srid=4326),
        pos_6h_lat=projections_hours[6][0],
        pos_6h_lon=projections_hours[6][1],
        pos_12h_lat=projections_hours[12][0],
        pos_12h_lon=projections_hours[12][1],
        pos_24h_lat=projections_hours[24][0],
        pos_24h_lon=projections_hours[24][1],
        confidence=confidence,
    )
    db.add(projection)

    alerts: list[Alert] = []
    sites = db.query(Site).all()
    for site in sites:
        # Minimum distance between the projected path and the site,
        # checking current position + each projected timestep
        candidates = path_points
        distances = [haversine_km(lat, lon, site.lat, site.lon) for lat, lon in candidates]
        min_distance = min(distances)
        eta_index = distances.index(min_distance)
        eta_hours = [0, 6, 12, 24][eta_index]

        if min_distance < site.weather_critical_km:
            level = AlertLevel.CRITICAL
            message = f"Sistem cuaca ekstrem (TBB {min_tbb:.0f}K) diproyeksikan mendekati {site.name} dalam radius {min_distance:.0f} km (~{eta_hours} jam). Siapkan protokol darurat."
        elif min_distance < site.weather_warning_km:
            level = AlertLevel.WARNING
            message = f"Sistem cuaca ekstrem (TBB {min_tbb:.0f}K) terdeteksi dalam radius {min_distance:.0f} km dari {site.name} (~{eta_hours} jam). Tingkatkan kesiagaan."
        else:
            continue  # no alert for sites far from any projected path

        alert = Alert(
            site_id=site.id,
            type=AlertType.WEATHER,
            level=level,
            confidence=round(confidence, 2),
            geom=from_shape(line, srid=4326),
            distance_km=round(min_distance, 1),
            eta_hours=float(eta_hours),
            satellite_timestamp=observed_at,
            message=message,
        )
        db.add(alert)
        alerts.append(alert)

    db.commit()
    print(f"[track_weather] system @ ({centroid_lat:.2f},{centroid_lon:.2f}) TBB={min_tbb:.0f}K -> {len(alerts)} alert(s)")
    return alerts


if __name__ == "__main__":
    from app.db import SessionLocal

    session = SessionLocal()
    try:
        run(session)
    finally:
        session.close()
