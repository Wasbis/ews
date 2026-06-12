"""Himawari-9 Band 13 (IR, 10.4um) ingestion from AWS Open Data (FR-02).

Downloads the two most recent available full-disk Band 13 segment listings
from `s3://noaa-himawari9/AHI-L1b-FLDK/` (public, no auth) so the raw-file
ingestion step is real and idempotent (file keys are recorded).

Decoding the HSD binary format into a brightness-temperature grid normally
requires `satpy`. Until that's wired up, set USE_SYNTHETIC_HIMAWARI=true
(default) to generate a synthetic TBB grid pair (t and t-10min) over the
Indonesia region with a moving convective cell, so optical flow tracking
can run end-to-end.
"""

import random
from datetime import datetime, timedelta

import boto3
import numpy as np
from botocore import UNSIGNED
from botocore.config import Config

from app.config import settings

BUCKET = "noaa-himawari9"
PREFIX = "AHI-L1b-FLDK"

# Synthetic grid covering the Indonesia region
GRID_LAT_MIN, GRID_LAT_MAX = -12.0, 8.0
GRID_LON_MIN, GRID_LON_MAX = 93.0, 142.0
GRID_RES_DEG = 0.5  # ~55km per cell


def list_latest_band13_keys(max_timestamps: int = 2) -> list[dict]:
    """List the most recent timestamps that have Band 13 segment files."""
    s3 = boto3.client("s3", config=Config(signature_version=UNSIGNED))

    now = datetime.utcnow()
    found: list[dict] = []
    for hours_back in range(0, 6):
        ts = now - timedelta(hours=hours_back)
        prefix = f"{PREFIX}/{ts:%Y/%m/%d}/{ts:%H}"
        try:
            resp = s3.list_objects_v2(Bucket=BUCKET, Prefix=prefix, MaxKeys=50)
        except Exception as exc:  # pragma: no cover - network dependent
            print(f"[ingest_himawari] list error for prefix {prefix}: {exc}")
            continue

        for obj in resp.get("Contents", []):
            key = obj["Key"]
            if "B13" in key:
                found.append({"key": key, "size": obj["Size"], "last_modified": obj["LastModified"]})

        if len(found) >= max_timestamps:
            break

    return found[:max_timestamps]


def _grid_shape() -> tuple[int, int]:
    n_lat = int((GRID_LAT_MAX - GRID_LAT_MIN) / GRID_RES_DEG)
    n_lon = int((GRID_LON_MAX - GRID_LON_MIN) / GRID_RES_DEG)
    return n_lat, n_lon


def _synthetic_tbb_frame(center_row: float, center_col: float, radius: float) -> np.ndarray:
    n_lat, n_lon = _grid_shape()
    rows, cols = np.meshgrid(np.arange(n_lat), np.arange(n_lon), indexing="ij")
    dist = np.sqrt((rows - center_row) ** 2 + (cols - center_col) ** 2)

    background = 285.0  # warm clear-sky brightness temperature (K)
    storm_min = 200.0  # cold convective core
    tbb = background - (background - storm_min) * np.exp(-(dist ** 2) / (2 * radius ** 2))
    tbb += np.random.normal(0, 1.5, size=tbb.shape)
    return tbb


def fetch_himawari_frames() -> dict:
    """Return two consecutive TBB grids (t-10min, t) plus grid metadata."""
    raw_files = list_latest_band13_keys()
    print(f"[ingest_himawari] found {len(raw_files)} raw Band13 listing(s) on S3")

    n_lat, n_lon = _grid_shape()

    if settings.use_synthetic_himawari or len(raw_files) < 2:
        rng = random.Random("himawari-demo")
        # Storm somewhere over the Java/Kalimantan sea, drifting west-northwest
        center_row0 = rng.uniform(n_lat * 0.3, n_lat * 0.7)
        center_col0 = rng.uniform(n_lon * 0.4, n_lon * 0.8)
        velocity = (-0.4, -0.6)  # rows, cols per 10-min frame
        radius = 4.0

        frame_t_minus_10 = _synthetic_tbb_frame(center_row0, center_col0, radius)
        frame_t = _synthetic_tbb_frame(center_row0 + velocity[0], center_col0 + velocity[1], radius)

        return {
            "frame_t_minus_10": frame_t_minus_10,
            "frame_t": frame_t,
            "lat_min": GRID_LAT_MIN,
            "lat_max": GRID_LAT_MAX,
            "lon_min": GRID_LON_MIN,
            "lon_max": GRID_LON_MAX,
            "res_deg": GRID_RES_DEG,
            "n_lat": n_lat,
            "n_lon": n_lon,
            "observed_at": datetime.utcnow(),
            "source": "synthetic",
        }

    # Real decoding path would use satpy here to read raw_files into TBB grids.
    raise NotImplementedError("Real Himawari HSD decoding (satpy) not yet wired up")


if __name__ == "__main__":
    result = fetch_himawari_frames()
    print(f"[ingest_himawari] grid shape: {result['n_lat']}x{result['n_lon']}, source={result['source']}")
