from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.geo_utils import geom_to_geojson
from app.models import Site, WeatherProjection, WeatherSystem
from app.pipeline.track_weather import haversine_km
from app.schemas import WeatherSystemOut

router = APIRouter(prefix="/weather", tags=["weather"])


@router.get("/active", response_model=list[WeatherSystemOut])
def active_weather(hours: int = 6, db: Session = Depends(get_db)):
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    systems = (
        db.query(WeatherSystem)
        .filter(WeatherSystem.observed_at >= cutoff)
        .order_by(WeatherSystem.observed_at.desc())
        .all()
    )

    sites = db.query(Site).all()

    results = []
    for system in systems:
        projection = (
            db.query(WeatherProjection)
            .filter(WeatherProjection.weather_system_id == system.id)
            .order_by(WeatherProjection.created_at.desc())
            .first()
        )

        nearest_site = None
        nearest_distance = None
        for site in sites:
            d = haversine_km(system.lat, system.lon, site.lat, site.lon)
            if nearest_distance is None or d < nearest_distance:
                nearest_distance = d
                nearest_site = site

        results.append(
            WeatherSystemOut(
                id=system.id,
                lat=system.lat,
                lon=system.lon,
                tbb_value=system.tbb_value,
                observed_at=system.observed_at,
                projected_path_geojson=geom_to_geojson(projection.projected_path) if projection else None,
                confidence=projection.confidence if projection else None,
                nearest_site_id=nearest_site.id if nearest_site else None,
                nearest_site_name=nearest_site.name if nearest_site else None,
                nearest_distance_km=round(nearest_distance, 1) if nearest_distance is not None else None,
            )
        )

    return results
