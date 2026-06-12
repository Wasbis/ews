import traceback
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import PipelineRun, PipelineStatus, PipelineType, Site
from app.pipeline import detect_ch4, ingest_tropomi, track_weather
from app.schemas import PipelineRunOut, PipelineRunRequest

router = APIRouter(prefix="/pipeline", tags=["pipeline"])


@router.get("/runs", response_model=list[PipelineRunOut])
def list_runs(limit: int = 50, db: Session = Depends(get_db)):
    return (
        db.query(PipelineRun)
        .order_by(PipelineRun.started_at.desc())
        .limit(limit)
        .all()
    )


@router.post("/run/ch4", response_model=PipelineRunOut)
def run_ch4_pipeline(payload: PipelineRunRequest, db: Session = Depends(get_db)):
    run_record = PipelineRun(type=PipelineType.CH4, status=PipelineStatus.RUNNING)
    db.add(run_record)
    db.commit()
    db.refresh(run_record)

    try:
        site_ids = [payload.site_id] if payload.site_id else None

        sites = db.query(Site).filter(Site.id.in_(site_ids)).all() if site_ids else db.query(Site).all()
        if not sites:
            raise HTTPException(status_code=404, detail="No sites configured")

        log_lines = []
        for site in sites:
            n_obs = db.query(detect_ch4.Ch4Observation).filter(detect_ch4.Ch4Observation.site_id == site.id).count()
            if n_obs == 0:
                ingest_days = 90 if settings.use_synthetic_tropomi else 270
                inserted = ingest_tropomi.ingest_tropomi_for_site(
                    db, site, days=ingest_days, inject_demo_anomaly=settings.use_synthetic_tropomi
                )
                log_lines.append(f"{site.name}: ingested {inserted} historical observations")

            baseline_result = detect_ch4.build_baseline(db, site)
            if baseline_result["status"] == "ok":
                alert = detect_ch4.detect_anomalies_for_site(db, site)
                log_lines.append(f"{site.name}: baseline OK ({baseline_result['pixels']} pixels), alert={alert.level.value}")
            else:
                log_lines.append(f"{site.name}: data_accumulation ({baseline_result['days_available']}/30 days)")

        run_record.status = PipelineStatus.SUCCESS
        run_record.log_summary = "\n".join(log_lines)
    except Exception as exc:
        run_record.status = PipelineStatus.FAILED
        run_record.log_summary = f"{exc}\n{traceback.format_exc()}"
    finally:
        run_record.finished_at = datetime.utcnow()
        db.commit()
        db.refresh(run_record)

    return run_record


@router.post("/run/weather", response_model=PipelineRunOut)
def run_weather_pipeline(payload: PipelineRunRequest, db: Session = Depends(get_db)):
    run_record = PipelineRun(type=PipelineType.WEATHER, status=PipelineStatus.RUNNING)
    db.add(run_record)
    db.commit()
    db.refresh(run_record)

    try:
        alerts = track_weather.run(db)
        if alerts:
            summary = "\n".join(f"{a.site.name}: {a.level.value} ({a.distance_km} km, ETA {a.eta_hours}h)" for a in alerts)
        else:
            summary = "No active convective system within alert range of configured sites."
        run_record.status = PipelineStatus.SUCCESS
        run_record.log_summary = summary
    except Exception as exc:
        run_record.status = PipelineStatus.FAILED
        run_record.log_summary = f"{exc}\n{traceback.format_exc()}"
    finally:
        run_record.finished_at = datetime.utcnow()
        db.commit()
        db.refresh(run_record)

    return run_record
