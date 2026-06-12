"""CH4 anomaly detection — statistical baseline method (PRD section 11.1).

Step 1: rolling baseline (median/std) per pixel over a configurable window
         (default 60 days, minimum 30 days of valid data required).
Step 2: anomaly_score = (xch4_today - baseline) / std ; anomalous if > k
Step 3: anomaly_fraction = anomalous_pixels / valid_pixels -> level
Step 4: confidence score based on anomaly_fraction and data quality
"""

from datetime import datetime, timedelta

from geoalchemy2.shape import from_shape
from shapely.geometry import MultiPoint, Point
from sqlalchemy.orm import Session

from app.models import Alert, AlertLevel, AlertType, Ch4Observation, Ch4PixelBaseline, Site

# Real TROPOMI L3 CH4 coverage at a single ~7km AOI pixel is sparse (cloud
# cover, orbit gaps): typically only 5-15 valid samples per pixel over a
# 270-day window, vs near-daily coverage for the synthetic generator. So
# baseline readiness is judged per-pixel (enough samples to estimate a
# median/std for THAT pixel) rather than requiring N distinct site-wide days.
MIN_SAMPLES_PER_PIXEL = 5
DEFAULT_WINDOW_DAYS = 270


def build_baseline(db: Session, site: Site, window_days: int = DEFAULT_WINDOW_DAYS) -> dict:
    """(Re)build the rolling baseline for a site from valid historical observations."""
    cutoff = datetime.utcnow() - timedelta(days=window_days)

    observations = (
        db.query(Ch4Observation)
        .filter(
            Ch4Observation.site_id == site.id,
            Ch4Observation.qa_value >= 0.5,
            Ch4Observation.observed_at >= cutoff,
        )
        .all()
    )

    by_pixel: dict[tuple[float, float], list[float]] = {}
    distinct_days: set = set()
    for obs in observations:
        key = (obs.pixel_lat, obs.pixel_lon)
        by_pixel.setdefault(key, []).append(obs.xch4_value)
        distinct_days.add(obs.observed_at.date())

    max_samples = max((len(v) for v in by_pixel.values()), default=0)
    by_pixel = {k: v for k, v in by_pixel.items() if len(v) >= MIN_SAMPLES_PER_PIXEL}

    if not by_pixel:
        return {
            "status": "data_accumulation",
            "days_available": len(distinct_days),
            "pixels": 0,
            "max_samples_per_pixel": max_samples,
        }

    # Wipe and rebuild this site's baseline
    db.query(Ch4PixelBaseline).filter(Ch4PixelBaseline.site_id == site.id).delete()

    for (lat, lon), values in by_pixel.items():
        sorted_vals = sorted(values)
        n = len(sorted_vals)
        median = sorted_vals[n // 2] if n % 2 == 1 else (sorted_vals[n // 2 - 1] + sorted_vals[n // 2]) / 2
        mean = sum(values) / n
        variance = sum((v - mean) ** 2 for v in values) / n
        std = max(variance ** 0.5, 1e-6)

        db.add(
            Ch4PixelBaseline(
                site_id=site.id,
                pixel_lat=lat,
                pixel_lon=lon,
                pixel_geom=from_shape(Point(lon, lat), srid=4326),
                baseline_value=round(median, 3),
                baseline_std=round(std, 3),
                window_days=window_days,
                sample_count=n,
            )
        )

    db.commit()
    return {"status": "ok", "days_available": len(distinct_days), "pixels": len(by_pixel)}


def detect_anomalies_for_site(db: Session, site: Site, target_date=None) -> Alert:
    """Run anomaly detection for the most recent (or given) observation date."""
    baselines = {
        (b.pixel_lat, b.pixel_lon): b
        for b in db.query(Ch4PixelBaseline).filter(Ch4PixelBaseline.site_id == site.id).all()
    }

    if not baselines:
        alert = Alert(
            site_id=site.id,
            type=AlertType.CH4,
            level=AlertLevel.NO_DATA,
            confidence=0.0,
            satellite_timestamp=datetime.utcnow(),
            message="Baseline belum terbentuk - sistem masih mengumpulkan data historis (minimum 30 hari).",
        )
        db.add(alert)
        db.commit()
        db.refresh(alert)
        return alert

    if target_date is None:
        latest = (
            db.query(Ch4Observation)
            .filter(Ch4Observation.site_id == site.id)
            .order_by(Ch4Observation.observed_at.desc())
            .first()
        )
        if latest is None:
            target_date = datetime.utcnow().date()
        else:
            target_date = latest.observed_at.date()

    observations = (
        db.query(Ch4Observation)
        .filter(Ch4Observation.site_id == site.id)
        .all()
    )
    today_obs = [o for o in observations if o.observed_at.date() == target_date]

    total_pixels = len(today_obs)
    valid_obs = [o for o in today_obs if o.qa_value >= 0.5]
    valid_fraction = (len(valid_obs) / total_pixels) if total_pixels else 0.0

    if valid_fraction < 0.3:
        alert = Alert(
            site_id=site.id,
            type=AlertType.CH4,
            level=AlertLevel.NO_DATA,
            confidence=0.0,
            satellite_timestamp=datetime.combine(target_date, datetime.min.time()),
            message="Data tidak tersedia hari ini karena tutupan awan (cloud cover tinggi).",
        )
        db.add(alert)
        db.commit()
        db.refresh(alert)
        return alert

    anomalous_pixels = []
    for obs in valid_obs:
        baseline = baselines.get((obs.pixel_lat, obs.pixel_lon))
        if baseline is None:
            continue
        anomaly_score = (obs.xch4_value - baseline.baseline_value) / baseline.baseline_std
        if anomaly_score > site.k_threshold:
            anomalous_pixels.append(obs)

    anomaly_fraction = (len(anomalous_pixels) / len(valid_obs)) if valid_obs else 0.0

    if anomaly_fraction >= 0.40:
        level = AlertLevel.CRITICAL
        message = f"Anomali konsentrasi CH4 terdeteksi di {site.name}: {anomaly_fraction*100:.0f}% area melebihi baseline normal. Eskalasi ke tim HSSE direkomendasikan."
    elif anomaly_fraction >= 0.20:
        level = AlertLevel.WARNING
        message = f"Konsentrasi CH4 di {site.name} mulai menyimpang dari normal ({anomaly_fraction*100:.0f}% area). Tingkatkan monitoring."
    else:
        level = AlertLevel.NORMAL
        message = f"Konsentrasi CH4 di {site.name} dalam batas normal."

    if valid_fraction >= 0.7:
        data_quality_factor = 1.0
    else:
        data_quality_factor = 0.75
    confidence = min(anomaly_fraction * 2.5, 1.0) * data_quality_factor

    geom = None
    if anomalous_pixels:
        points = MultiPoint([(o.pixel_lon, o.pixel_lat) for o in anomalous_pixels])
        geom = from_shape(points.convex_hull if len(anomalous_pixels) >= 3 else points, srid=4326)

    alert = Alert(
        site_id=site.id,
        type=AlertType.CH4,
        level=level,
        confidence=round(confidence, 2),
        anomaly_fraction=round(anomaly_fraction, 3),
        geom=geom,
        satellite_timestamp=datetime.combine(target_date, datetime.min.time()),
        message=message,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


def run(site_ids: list[int] | None = None, baseline_window_days: int = DEFAULT_WINDOW_DAYS):
    from app.db import SessionLocal

    db = SessionLocal()
    try:
        query = db.query(Site)
        if site_ids:
            query = query.filter(Site.id.in_(site_ids))
        sites = query.all()

        results = []
        for site in sites:
            baseline_result = build_baseline(db, site, window_days=baseline_window_days)
            print(f"[detect_ch4] site={site.name} baseline={baseline_result}")

            if baseline_result["status"] == "ok":
                alert = detect_anomalies_for_site(db, site)
                print(f"[detect_ch4] site={site.name} alert level={alert.level.value} confidence={alert.confidence}")
                results.append({"site": site.name, "level": alert.level.value})
            else:
                results.append({"site": site.name, "level": "DATA_ACCUMULATION"})

        return results
    finally:
        db.close()


if __name__ == "__main__":
    run()
