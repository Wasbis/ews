from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db import get_db
from app.geo_utils import geom_to_geojson
from app.models import Alert, AlertLevel, Ch4Observation, Ch4PixelBaseline, Site
from app.schemas import SiteDetailOut, SiteOut, TrendPoint

router = APIRouter(prefix="/sites", tags=["sites"])

LEVEL_PRIORITY = {
    AlertLevel.CRITICAL: 3,
    AlertLevel.WARNING: 2,
    AlertLevel.NORMAL: 1,
    AlertLevel.NO_DATA: 0,
}


def compute_site_status(db: Session, site_id: int) -> tuple[AlertLevel, datetime | None]:
    """Status = highest-priority alert level among alerts detected in the last 24h."""
    cutoff = datetime.utcnow() - timedelta(hours=24)
    recent_alerts = (
        db.query(Alert)
        .filter(Alert.site_id == site_id, Alert.detected_at >= cutoff)
        .all()
    )
    if not recent_alerts:
        return AlertLevel.NO_DATA, None

    best = max(recent_alerts, key=lambda a: LEVEL_PRIORITY[a.level])
    last_alert_at = max(a.detected_at for a in recent_alerts)
    return best.level, last_alert_at


def site_to_out(db: Session, site: Site, with_aoi: bool = True) -> SiteOut:
    status, last_alert_at = compute_site_status(db, site.id)
    return SiteOut(
        id=site.id,
        name=site.name,
        lat=site.lat,
        lon=site.lon,
        k_threshold=site.k_threshold,
        weather_warning_km=site.weather_warning_km,
        weather_critical_km=site.weather_critical_km,
        status=status,
        last_alert_at=last_alert_at,
        aoi_geojson=geom_to_geojson(site.aoi_polygon) if with_aoi else None,
    )


@router.get("", response_model=list[SiteOut])
def list_sites(db: Session = Depends(get_db)):
    sites = db.query(Site).order_by(Site.id).all()
    return [site_to_out(db, s) for s in sites]


@router.get("/{site_id}", response_model=SiteDetailOut)
def get_site(site_id: int, days: int = 90, db: Session = Depends(get_db)):
    site = db.query(Site).filter(Site.id == site_id).first()
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")

    base = site_to_out(db, site)

    cutoff = datetime.utcnow() - timedelta(days=days)

    observations = (
        db.query(Ch4Observation)
        .filter(Ch4Observation.site_id == site_id, Ch4Observation.observed_at >= cutoff)
        .all()
    )

    avg_baseline = (
        db.query(func.avg(Ch4PixelBaseline.baseline_value))
        .filter(Ch4PixelBaseline.site_id == site_id)
        .scalar()
    )

    by_date: dict = {}
    for obs in observations:
        d = obs.observed_at.date()
        bucket = by_date.setdefault(d, {"xch4": [], "total": 0, "valid": 0})
        bucket["total"] += 1
        if obs.qa_value >= 0.5:
            bucket["valid"] += 1
            bucket["xch4"].append(obs.xch4_value)

    trend: list[TrendPoint] = []
    days_valid = 0
    for d in sorted(by_date.keys()):
        bucket = by_date[d]
        valid_fraction = (bucket["valid"] / bucket["total"]) if bucket["total"] else 0.0
        if valid_fraction >= 0.3:
            days_valid += 1
        pct = 0.0
        if avg_baseline and bucket["xch4"]:
            avg_xch4 = sum(bucket["xch4"]) / len(bucket["xch4"])
            pct = ((avg_xch4 - avg_baseline) / avg_baseline) * 100
        trend.append(
            TrendPoint(
                date=datetime.combine(d, datetime.min.time()),
                pct_vs_baseline=round(pct, 2),
                valid_pixel_fraction=round(valid_fraction, 2),
            )
        )

    return SiteDetailOut(
        **base.model_dump(),
        trend=trend,
        data_quality_days_valid=days_valid,
        data_quality_days_total=len(by_date),
    )


@router.get("/{site_id}/heatmap")
def get_site_heatmap(site_id: int, date: Optional[str] = None, db: Session = Depends(get_db)):
    """XCH4 observations for a given day (default: latest) as a GeoJSON FeatureCollection (FR-23)."""
    site = db.query(Site).filter(Site.id == site_id).first()
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")

    if date:
        try:
            target_date = datetime.strptime(date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="date must be in YYYY-MM-DD format")
    else:
        latest = (
            db.query(Ch4Observation)
            .filter(Ch4Observation.site_id == site_id)
            .order_by(Ch4Observation.observed_at.desc())
            .first()
        )
        if not latest:
            return {"type": "FeatureCollection", "features": []}
        target_date = latest.observed_at.date()

    observations = (
        db.query(Ch4Observation)
        .filter(Ch4Observation.site_id == site_id)
        .all()
    )
    observations = [o for o in observations if o.observed_at.date() == target_date and o.qa_value >= 0.5]

    avg_baseline = (
        db.query(func.avg(Ch4PixelBaseline.baseline_value))
        .filter(Ch4PixelBaseline.site_id == site_id)
        .scalar()
    )

    features = []
    for obs in observations:
        pct = ((obs.xch4_value - avg_baseline) / avg_baseline * 100) if avg_baseline else 0.0
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [obs.pixel_lon, obs.pixel_lat]},
                "properties": {
                    "xch4_value": obs.xch4_value,
                    "pct_vs_baseline": round(pct, 2),
                    "qa_value": obs.qa_value,
                },
            }
        )

    return {"type": "FeatureCollection", "features": features, "observed_at": target_date.isoformat()}
