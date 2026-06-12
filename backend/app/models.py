import enum
from datetime import datetime

from geoalchemy2 import Geometry
from sqlalchemy import (
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.db import Base


class AlertType(str, enum.Enum):
    CH4 = "CH4"
    WEATHER = "WEATHER"


class AlertLevel(str, enum.Enum):
    NORMAL = "NORMAL"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"
    NO_DATA = "NO_DATA"


class AlertStatus(str, enum.Enum):
    OPEN = "OPEN"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    RESOLVED = "RESOLVED"


class PipelineType(str, enum.Enum):
    CH4 = "CH4"
    WEATHER = "WEATHER"


class PipelineStatus(str, enum.Enum):
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class Site(Base):
    __tablename__ = "sites"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, unique=True)
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)
    aoi_polygon = Column(Geometry(geometry_type="POLYGON", srid=4326), nullable=False)
    k_threshold = Column(Float, nullable=False, default=2.5)
    weather_warning_km = Column(Float, nullable=False, default=100.0)
    weather_critical_km = Column(Float, nullable=False, default=50.0)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    baselines = relationship("Ch4PixelBaseline", back_populates="site", cascade="all, delete-orphan")
    observations = relationship("Ch4Observation", back_populates="site", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="site", cascade="all, delete-orphan")


class Ch4PixelBaseline(Base):
    __tablename__ = "ch4_pixel_baseline"
    __table_args__ = (UniqueConstraint("site_id", "pixel_lat", "pixel_lon", name="uq_baseline_pixel"),)

    id = Column(Integer, primary_key=True, index=True)
    site_id = Column(Integer, ForeignKey("sites.id", ondelete="CASCADE"), nullable=False)
    pixel_lat = Column(Float, nullable=False)
    pixel_lon = Column(Float, nullable=False)
    pixel_geom = Column(Geometry(geometry_type="POINT", srid=4326), nullable=False)
    baseline_value = Column(Float, nullable=False)
    baseline_std = Column(Float, nullable=False)
    window_days = Column(Integer, nullable=False, default=60)
    sample_count = Column(Integer, nullable=False, default=0)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    site = relationship("Site", back_populates="baselines")


class Ch4Observation(Base):
    __tablename__ = "ch4_observations"

    id = Column(Integer, primary_key=True, index=True)
    site_id = Column(Integer, ForeignKey("sites.id", ondelete="CASCADE"), nullable=False)
    pixel_lat = Column(Float, nullable=False)
    pixel_lon = Column(Float, nullable=False)
    pixel_geom = Column(Geometry(geometry_type="POINT", srid=4326), nullable=False)
    xch4_value = Column(Float, nullable=False)
    qa_value = Column(Float, nullable=False)
    observed_at = Column(DateTime, nullable=False)
    ingested_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    source_file = Column(String(255), nullable=True)

    site = relationship("Site", back_populates="observations")


class WeatherSystem(Base):
    __tablename__ = "weather_systems"

    id = Column(Integer, primary_key=True, index=True)
    geom = Column(Geometry(geometry_type="POINT", srid=4326), nullable=False)
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)
    tbb_value = Column(Float, nullable=False)
    observed_at = Column(DateTime, nullable=False)
    source = Column(String(50), nullable=False, default="HIMAWARI9")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    projections = relationship("WeatherProjection", back_populates="weather_system", cascade="all, delete-orphan")


class WeatherProjection(Base):
    __tablename__ = "weather_projections"

    id = Column(Integer, primary_key=True, index=True)
    weather_system_id = Column(Integer, ForeignKey("weather_systems.id", ondelete="CASCADE"), nullable=False)
    projected_path = Column(Geometry(geometry_type="LINESTRING", srid=4326), nullable=False)
    pos_6h_lat = Column(Float, nullable=False)
    pos_6h_lon = Column(Float, nullable=False)
    pos_12h_lat = Column(Float, nullable=False)
    pos_12h_lon = Column(Float, nullable=False)
    pos_24h_lat = Column(Float, nullable=False)
    pos_24h_lon = Column(Float, nullable=False)
    confidence = Column(Float, nullable=False, default=1.0)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    weather_system = relationship("WeatherSystem", back_populates="projections")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    site_id = Column(Integer, ForeignKey("sites.id", ondelete="CASCADE"), nullable=False)
    type = Column(Enum(AlertType, name="alert_type"), nullable=False)
    level = Column(Enum(AlertLevel, name="alert_level"), nullable=False)
    confidence = Column(Float, nullable=False, default=0.0)
    geom = Column(Geometry(geometry_type="GEOMETRY", srid=4326), nullable=True)
    anomaly_fraction = Column(Float, nullable=True)
    distance_km = Column(Float, nullable=True)
    eta_hours = Column(Float, nullable=True)
    detected_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    satellite_timestamp = Column(DateTime, nullable=False)
    status = Column(Enum(AlertStatus, name="alert_status"), nullable=False, default=AlertStatus.OPEN)
    notes = Column(Text, nullable=True)
    message = Column(String(500), nullable=True)

    site = relationship("Site", back_populates="alerts")


class PipelineRun(Base):
    __tablename__ = "pipeline_runs"

    id = Column(Integer, primary_key=True, index=True)
    type = Column(Enum(PipelineType, name="pipeline_type"), nullable=False)
    status = Column(Enum(PipelineStatus, name="pipeline_status"), nullable=False, default=PipelineStatus.RUNNING)
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    finished_at = Column(DateTime, nullable=True)
    log_summary = Column(Text, nullable=True)
