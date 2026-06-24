from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import alerts, aoi, pipeline, sites, weather


def _run_ch4():
    from app.db import SessionLocal
    from app.models import Site
    from app.pipeline import detect_ch4, ingest_tropomi

    db = SessionLocal()
    try:
        for site in db.query(Site).all():
            ingest_tropomi.ingest_tropomi_for_site(db, site)
            result = detect_ch4.build_baseline(db, site)
            if result["status"] == "ok":
                detect_ch4.detect_anomalies_for_site(db, site)
    finally:
        db.close()


def _run_weather():
    from app.db import SessionLocal
    from app.pipeline import track_weather

    db = SessionLocal()
    try:
        track_weather.run(db)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = BackgroundScheduler()
    scheduler.add_job(_run_ch4, "interval", hours=12, id="ch4")
    scheduler.add_job(_run_weather, "interval", hours=6, id="weather")
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(title="EWS HSSE Satelit - Mockup API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(sites.router)
app.include_router(alerts.router)
app.include_router(aoi.router)
app.include_router(pipeline.router)
app.include_router(weather.router)


@app.get("/health")
def health():
    return {"status": "ok"}
