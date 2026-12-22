"""Database layer. SQLite by default; set DATABASE_URL to PostgreSQL/TimescaleDB."""
import os
import uuid
from datetime import datetime, timezone

from sqlalchemy import (JSON, Column, DateTime, Float, ForeignKey, Integer, String, Text,
                        create_engine, text)
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./bisc.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
Base = declarative_base()


def now_utc():
    return datetime.now(timezone.utc)


def new_id():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    password_hash = Column(String(128), nullable=False)
    role = Column(String(16), nullable=False)            # pharmacist | patient
    patient_id = Column(String(36), ForeignKey("patients.id"), nullable=True)


class Patient(Base):
    """SYNTHETIC patient profile — never store real patient data in this prototype."""
    __tablename__ = "patients"
    id = Column(String(36), primary_key=True, default=new_id)
    display_name = Column(String(64), nullable=False)
    age = Column(Integer, nullable=False)
    weight_kg = Column(Float, nullable=False)
    components = Column(JSON, nullable=False)            # list of drug archetype names (polypill)
    dose_times = Column(JSON, nullable=False)            # ["08:00", "20:00"]
    chip_uid = Column(String(16), nullable=False)


class SensorReading(Base):
    """Time-series table. Composite PK (ts, id) so it can become a TimescaleDB hypertable."""
    __tablename__ = "sensor_readings"
    ts = Column(DateTime(timezone=True), primary_key=True, default=now_utc)
    id = Column(String(36), primary_key=True, default=new_id)
    patient_id = Column(String(36), ForeignKey("patients.id"), index=True, nullable=False)
    chip_uid = Column(String(16), nullable=False)
    accel_g = Column(Float); gyro_dps = Column(Float); temp_delta_c = Column(Float)
    pressure_pa = Column(Float); humidity_delta = Column(Float)


class IngestionEvent(Base):
    __tablename__ = "ingestion_events"
    id = Column(String(36), primary_key=True, default=new_id)
    ts = Column(DateTime(timezone=True), default=now_utc, index=True)
    patient_id = Column(String(36), ForeignKey("patients.id"), index=True, nullable=False)
    verdict = Column(String(16), nullable=False)         # verified | fraud_suspected
    confidence = Column(Float, nullable=False)
    simulated_kind = Column(String(24))                  # ground truth label from the simulator
    explanation = Column(JSON)


class AuditEntry(Base):
    __tablename__ = "audit_log"
    index = Column(Integer, primary_key=True, autoincrement=False)
    ts = Column(String(40), nullable=False)
    payload = Column(Text, nullable=False)               # canonical JSON string
    prev_hash = Column(String(64), nullable=False)
    hash = Column(String(64), nullable=False)


def init_db():
    Base.metadata.create_all(engine)
    if engine.dialect.name == "postgresql":              # optional: TimescaleDB hypertable
        try:
            with engine.begin() as c:
                c.execute(text("SELECT create_hypertable('sensor_readings','ts', if_not_exists => TRUE)"))
        except Exception as e:                           # plain PostgreSQL without the extension
            print("TimescaleDB hypertable not created:", e)
