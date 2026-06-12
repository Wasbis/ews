"""Seed the 3 demo AOIs (PRD FR-07): Cilacap, Balikpapan, Balongan refineries."""

from geoalchemy2.shape import from_shape
from shapely.geometry import box

from app.db import SessionLocal
from app.models import Site

# Center coordinates approximate Pertamina refinery locations (public knowledge),
# AOI = ~0.15deg bounding box (~16km) around the center, large enough to cover
# several TROPOMI pixels (~7.5km each).
SITES = [
    {"name": "Kilang Cilacap (RU IV)", "lat": -7.6298, "lon": 109.0064},
    {"name": "Kilang Balikpapan (RU V)", "lat": -1.2289, "lon": 116.8529},
    {"name": "Kilang Balongan (RU VI)", "lat": -6.3617, "lon": 108.3961},
]

AOI_HALF_SIZE_DEG = 0.1


def run():
    db = SessionLocal()
    try:
        for cfg in SITES:
            existing = db.query(Site).filter(Site.name == cfg["name"]).first()
            if existing:
                print(f"[seed] {cfg['name']} already exists, skipping")
                continue

            lat, lon = cfg["lat"], cfg["lon"]
            polygon = box(lon - AOI_HALF_SIZE_DEG, lat - AOI_HALF_SIZE_DEG, lon + AOI_HALF_SIZE_DEG, lat + AOI_HALF_SIZE_DEG)

            site = Site(
                name=cfg["name"],
                lat=lat,
                lon=lon,
                aoi_polygon=from_shape(polygon, srid=4326),
                k_threshold=2.5,
                weather_warning_km=100.0,
                weather_critical_km=50.0,
            )
            db.add(site)
            print(f"[seed] created {cfg['name']}")

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    run()
