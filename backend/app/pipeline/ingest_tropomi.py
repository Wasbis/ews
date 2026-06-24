"""TROPOMI / Sentinel-5P L2 CH4 ingestion.

Primary path: Google Earth Engine `COPERNICUS/S5P/OFFL/L3_CH4` collection,
sampled on a regular grid over each site's AOI (FR-01, FR-08, FR-09).

Requires `earthengine-api` + a one-time `earthengine authenticate` (or a
service account JSON via GEE_SERVICE_ACCOUNT_JSON) plus GEE_PROJECT_ID set
in .env. Until that's configured, set USE_SYNTHETIC_TROPOMI=true (default)
to seed `ch4_observations` with statistically realistic data so the rest of
the pipeline (baseline, anomaly detection, dashboard) can run end-to-end.
"""

import random
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.config import settings
from app.models import Ch4Observation, Site
from app.pipeline.grid import aoi_grid_points

# Background atmospheric XCH4 is currently ~1900-1950 ppb and rising ~10 ppb/year
SYNTHETIC_BASELINE_PPB = 1920.0
SYNTHETIC_NOISE_STD = 8.0


def _synthetic_observations(site: Site, start: datetime, end: datetime, anomaly_on_last_day: bool) -> list[dict]:
    points = aoi_grid_points(site)
    rng = random.Random(f"tropomi-{site.id}")

    rows: list[dict] = []
    day = start
    days_total = (end - start).days
    while day <= end:
        is_last_day = (end - day).days == 0
        # ~60% of days have decent coverage (cloud cover knocks out the rest)
        cloud_factor = rng.random()
        if is_last_day:
            cloud_factor = 1.0  # force clear sky on last day so anomaly detection always has valid pixels
        for lat, lon in points:
            qa = round(min(1.0, max(0.0, rng.gauss(0.75, 0.2) - (0.5 if cloud_factor < 0.35 else 0))), 2)
            value = rng.gauss(SYNTHETIC_BASELINE_PPB, SYNTHETIC_NOISE_STD)

            if anomaly_on_last_day and is_last_day and qa >= 0.5:
                # Inject an elevated-CH4 plume over a sub-cluster of pixels
                if rng.random() < 0.5:
                    value += rng.uniform(40, 90)  # ~+2.5 to +6 sigma vs baseline std

            rows.append(
                {
                    "site_id": site.id,
                    "pixel_lat": lat,
                    "pixel_lon": lon,
                    "xch4_value": round(value, 2),
                    "qa_value": qa,
                    "observed_at": day,
                    "source_file": "synthetic",
                }
            )
        day += timedelta(days=1)

    return rows


def _gee_observations(site: Site, start: datetime, end: datetime) -> list[dict]:
    import ee  # imported lazily - only needed for the real data path

    if settings.gee_service_account_json:
        credentials = ee.ServiceAccountCredentials(None, settings.gee_service_account_json)
        ee.Initialize(credentials, project=settings.gee_project_id or None)
    else:
        ee.Initialize(project=settings.gee_project_id or None)

    points = aoi_grid_points(site)
    fc = ee.FeatureCollection(
        [ee.Feature(ee.Geometry.Point([lon, lat]), {"pixel_lat": lat, "pixel_lon": lon}) for lat, lon in points]
    )

    # COPERNICUS/S5P/OFFL/L3_CH4 is a gridded, already-quality-filtered product
    # (the per-pixel `qa_value` field only exists on the L2 swath product), so
    # any sample we get back is treated as qa_value=1.0.
    collection = (
        ee.ImageCollection("COPERNICUS/S5P/OFFL/L3_CH4")
        .filterDate(start.strftime("%Y-%m-%d"), (end + timedelta(days=1)).strftime("%Y-%m-%d"))
        .select("CH4_column_volume_mixing_ratio_dry_air")
    )

    def _sample_image(image):
        sampled = image.sampleRegions(collection=fc, scale=7000, geometries=False)
        return sampled.map(lambda f: f.set("img_time", image.get("system:time_start")))

    samples = collection.map(_sample_image).flatten().getInfo()

    rows: list[dict] = []
    for feature in samples.get("features", []):
        props = feature["properties"]
        xch4 = props.get("CH4_column_volume_mixing_ratio_dry_air")
        if xch4 is None:
            continue
        observed_at = datetime.fromtimestamp(props["img_time"] / 1000, tz=timezone.utc)
        rows.append(
            {
                "site_id": site.id,
                "pixel_lat": props["pixel_lat"],
                "pixel_lon": props["pixel_lon"],
                "xch4_value": float(xch4),
                "qa_value": 1.0,
                "observed_at": observed_at.replace(tzinfo=None),
                "source_file": "gee:COPERNICUS/S5P/OFFL/L3_CH4",
            }
        )

    return rows


def ingest_tropomi_for_site(db: Session, site: Site, days: int = 90, inject_demo_anomaly: bool = False) -> int:
    """Ingest `days` days of TROPOMI CH4 history for a site. Returns rows inserted."""
    end = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    start = end - timedelta(days=days)

    if settings.use_synthetic_tropomi:
        rows = _synthetic_observations(site, start, end, anomaly_on_last_day=inject_demo_anomaly)
    else:
        rows = _gee_observations(site, start, end)

    # Idempotent: skip rows we've already ingested for this site/date/pixel
    existing = {
        (o.pixel_lat, o.pixel_lon, o.observed_at.date())
        for o in db.query(Ch4Observation).filter(Ch4Observation.site_id == site.id).all()
    }

    inserted = 0
    for row in rows:
        key = (row["pixel_lat"], row["pixel_lon"], row["observed_at"].date() if hasattr(row["observed_at"], "date") else row["observed_at"])
        if key in existing:
            continue
        from geoalchemy2.shape import from_shape
        from shapely.geometry import Point

        obs = Ch4Observation(
            site_id=row["site_id"],
            pixel_lat=row["pixel_lat"],
            pixel_lon=row["pixel_lon"],
            pixel_geom=from_shape(Point(row["pixel_lon"], row["pixel_lat"]), srid=4326),
            xch4_value=row["xch4_value"],
            qa_value=row["qa_value"],
            observed_at=row["observed_at"],
            source_file=row["source_file"],
        )
        db.add(obs)
        existing.add(key)
        inserted += 1

    db.commit()
    return inserted


def run(site_ids: list[int] | None = None, days: int = 90, inject_demo_anomaly_site_id: int | None = None):
    from app.db import SessionLocal

    db = SessionLocal()
    try:
        query = db.query(Site)
        if site_ids:
            query = query.filter(Site.id.in_(site_ids))
        sites = query.all()

        total = 0
        for site in sites:
            inject = site.id == inject_demo_anomaly_site_id
            n = ingest_tropomi_for_site(db, site, days=days, inject_demo_anomaly=inject)
            print(f"[ingest_tropomi] site={site.name} inserted={n} rows")
            total += n
        return total
    finally:
        db.close()


if __name__ == "__main__":
    run()
