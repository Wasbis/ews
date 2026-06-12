from fastapi import APIRouter, Depends, HTTPException
from geoalchemy2.shape import from_shape
from shapely.geometry import shape
from sqlalchemy.orm import Session

from app.db import get_db
from app.api.sites import site_to_out
from app.models import Site
from app.schemas import SiteCreate, SiteOut, SiteUpdate

router = APIRouter(prefix="/aoi", tags=["aoi"])


@router.get("", response_model=list[SiteOut])
def list_aoi(db: Session = Depends(get_db)):
    sites = db.query(Site).order_by(Site.id).all()
    return [site_to_out(db, s) for s in sites]


@router.post("", response_model=SiteOut)
def create_aoi(payload: SiteCreate, db: Session = Depends(get_db)):
    polygon = shape(payload.aoi_geojson)
    site = Site(
        name=payload.name,
        lat=payload.lat,
        lon=payload.lon,
        aoi_polygon=from_shape(polygon, srid=4326),
        k_threshold=payload.k_threshold,
        weather_warning_km=payload.weather_warning_km,
        weather_critical_km=payload.weather_critical_km,
    )
    db.add(site)
    db.commit()
    db.refresh(site)
    return site_to_out(db, site)


@router.patch("/{site_id}", response_model=SiteOut)
def update_aoi(site_id: int, payload: SiteUpdate, db: Session = Depends(get_db)):
    site = db.query(Site).filter(Site.id == site_id).first()
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")

    if payload.name is not None:
        site.name = payload.name
    if payload.k_threshold is not None:
        site.k_threshold = payload.k_threshold
    if payload.weather_warning_km is not None:
        site.weather_warning_km = payload.weather_warning_km
    if payload.weather_critical_km is not None:
        site.weather_critical_km = payload.weather_critical_km
    if payload.aoi_geojson is not None:
        site.aoi_polygon = from_shape(shape(payload.aoi_geojson), srid=4326)

    db.commit()
    db.refresh(site)
    return site_to_out(db, site)


@router.delete("/{site_id}")
def delete_aoi(site_id: int, db: Session = Depends(get_db)):
    site = db.query(Site).filter(Site.id == site_id).first()
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    db.delete(site)
    db.commit()
    return {"deleted": site_id}
