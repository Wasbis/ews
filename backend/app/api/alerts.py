import csv
import io
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db import get_db
from app.geo_utils import geom_to_geojson
from app.models import Alert, AlertLevel, AlertStatus, AlertType, Site
from app.schemas import AlertOut, AlertUpdate

router = APIRouter(prefix="/alerts", tags=["alerts"])


def alert_to_out(alert: Alert, site_name: str | None = None) -> AlertOut:
    return AlertOut(
        id=alert.id,
        site_id=alert.site_id,
        site_name=site_name,
        type=alert.type,
        level=alert.level,
        confidence=alert.confidence,
        anomaly_fraction=alert.anomaly_fraction,
        distance_km=alert.distance_km,
        eta_hours=alert.eta_hours,
        detected_at=alert.detected_at,
        satellite_timestamp=alert.satellite_timestamp,
        status=alert.status,
        notes=alert.notes,
        message=alert.message,
        geom_geojson=geom_to_geojson(alert.geom),
    )


@router.get("", response_model=list[AlertOut])
def list_alerts(
    site_id: Optional[int] = None,
    type: Optional[AlertType] = None,
    level: Optional[AlertLevel] = None,
    status: Optional[AlertStatus] = None,
    since: Optional[datetime] = None,
    limit: int = Query(default=100, le=1000),
    db: Session = Depends(get_db),
):
    q = db.query(Alert, Site.name).join(Site, Alert.site_id == Site.id)

    if site_id is not None:
        q = q.filter(Alert.site_id == site_id)
    if type is not None:
        q = q.filter(Alert.type == type)
    if level is not None:
        q = q.filter(Alert.level == level)
    if status is not None:
        q = q.filter(Alert.status == status)
    if since is not None:
        q = q.filter(Alert.detected_at >= since)

    rows = q.order_by(Alert.detected_at.desc()).limit(limit).all()
    return [alert_to_out(alert, site_name) for alert, site_name in rows]


@router.get("/export")
def export_alerts(db: Session = Depends(get_db)):
    rows = (
        db.query(Alert, Site.name)
        .join(Site, Alert.site_id == Site.id)
        .order_by(Alert.detected_at.desc())
        .all()
    )

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "id",
            "site",
            "type",
            "level",
            "confidence",
            "anomaly_fraction",
            "distance_km",
            "eta_hours",
            "detected_at",
            "satellite_timestamp",
            "status",
            "notes",
            "message",
        ]
    )
    for alert, site_name in rows:
        writer.writerow(
            [
                alert.id,
                site_name,
                alert.type.value,
                alert.level.value,
                alert.confidence,
                alert.anomaly_fraction,
                alert.distance_km,
                alert.eta_hours,
                alert.detected_at.isoformat(),
                alert.satellite_timestamp.isoformat(),
                alert.status.value,
                alert.notes or "",
                alert.message or "",
            ]
        )

    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=alerts_export.csv"},
    )


@router.patch("/{alert_id}", response_model=AlertOut)
def update_alert(alert_id: int, payload: AlertUpdate, db: Session = Depends(get_db)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    if payload.status is not None:
        alert.status = payload.status
    if payload.notes is not None:
        alert.notes = payload.notes

    db.commit()
    db.refresh(alert)

    site_name = db.query(Site.name).filter(Site.id == alert.site_id).scalar()
    return alert_to_out(alert, site_name)
