"""FastAPI backend: auth (bcrypt + JWT, role-based), simulation, detection, PK, twin,
tamper-evident audit log and differential-privacy statistics.

Run:  uvicorn backend.app:app --reload --port 8000
Docs: http://localhost:8000/docs
"""
from __future__ import annotations

import json
import os
import secrets
import threading
import zlib
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

import jwt
import numpy as np
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import select, desc

from bisc import audit as audit_lib
from bisc.adaptive import SelfCalibratingDetector
from bisc.fusion import single_sensor_auc
from bisc.gmd import GenuineManifoldDetector
from bisc.pk import DRUG_NAMES
from bisc.pk_infer import predict_components
from bisc.simulator import ALL_KINDS, FRAUD_KINDS, SENSOR_NAMES, SwallowingSimulator
from bisc.twin import DigitalTwin, GDF
from .app_helpers import check_pw, hash_pw
from .db import (AuditEntry, IngestionEvent, Patient, SensorReading, SessionLocal, User, init_db, now_utc)

load_dotenv()                                                   # reads .env if present
SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)   # set SECRET_KEY in .env for stable tokens
TOKEN_MINUTES = int(os.getenv("TOKEN_MINUTES", "60"))
PHARMACIST_INVITE = os.getenv("PHARMACIST_INVITE_CODE", "")     # required to self-register a pharmacist
DP_EPSILON = float(os.getenv("DP_EPSILON", "1.0"))
MODEL_VERSION = "gmd-0.2"
THERAPEUTIC_FLOOR = 0.30                                        # dotted threshold = 30% of peak (illustrative)

@asynccontextmanager
async def lifespan(_app):
    init_db()
    from .seed import seed_demo
    seed_demo()
    yield


app = FastAPI(title="BISC Digital Twin API", version="0.1.0", lifespan=lifespan,
              description="Preclinical, in-silico research prototype. Not a medical device.")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
bearer = HTTPBearer(auto_error=False)
_audit_lock = threading.Lock()
_state: dict = {}


# ----------------------------------------------------------------- models
def get_detector() -> GenuineManifoldDetector:
    """Label-free Genuine-Manifold Detector. Loads models/gmd.joblib (from scripts/train_all.py) or
    fits itself on simulated GENUINE swallows at first use (no sham labels are ever used)."""
    if "det" in _state:
        return _state["det"]
    import joblib
    path = os.getenv("DETECTOR_PATH", "models/gmd.joblib")
    if os.path.exists(path):
        _state["det"] = joblib.load(path)
    else:
        sim = SwallowingSimulator(seed=11)
        G = np.array([sim.features(sim.generate_event("swallow")) for _ in range(5000)])
        _state["det"] = GenuineManifoldDetector().fit(G)
    return _state["det"]


class Device:
    """Per-chip self-calibration state (in memory; documented limitation: lost on restart)."""
    def __init__(self, base: GenuineManifoldDetector):
        self.cal = SelfCalibratingDetector(base, freeze_on_alert=True)
        self.pending: list = []
        self.alert_logged = False
        self.lock = threading.Lock()


_devices: dict = {}


def get_device(patient_id: str) -> Device:
    if patient_id not in _devices:
        _devices[patient_id] = Device(get_detector())
    return _devices[patient_id]


def drift_vectors(patient_id: str, drift: float, sd: np.ndarray):
    """Deterministic per-patient calibration drift: GAIN drift on accel/gyro/pressure, OFFSET drift on temp/humidity."""
    rng = np.random.default_rng(zlib.crc32(patient_id.encode()))
    gain = np.ones(5); off = np.zeros(5)
    gain[[0, 1, 3]] = 1 + rng.choice([-1, 1], 3) * rng.uniform(0.08, 0.18, 3) * drift
    off[[2, 4]] = rng.choice([-1, 1], 2) * rng.uniform(0.5, 1.0, 2) * sd[[2, 4]] * drift
    return gain, off


def get_sim() -> SwallowingSimulator:
    return _state.setdefault("sim", SwallowingSimulator())


# ------------------------------------------------------------------- auth
def make_token(user: User) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_MINUTES)
    return jwt.encode({"sub": user.username, "role": user.role, "pid": user.patient_id, "exp": exp}, SECRET_KEY, "HS256")


def current_user(cred: HTTPAuthorizationCredentials = Depends(bearer)) -> dict:
    if cred is None:
        raise HTTPException(401, "Not authenticated")
    try:
        return jwt.decode(cred.credentials, SECRET_KEY, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Invalid or expired token")


def require_pharmacist(u: dict = Depends(current_user)) -> dict:
    if u["role"] != "pharmacist":
        raise HTTPException(403, "Pharmacist role required")
    return u


def can_access(u: dict, patient_id: str):
    if u["role"] != "pharmacist" and u.get("pid") != patient_id:
        raise HTTPException(403, "You can only access your own record")


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=8, max_length=72)


class RegisterBody(Credentials):
    role: str = Field(pattern="^(patient|pharmacist)$")
    patient_id: str | None = None
    invite_code: str | None = None


@app.post("/api/auth/register", status_code=201)
def register(b: RegisterBody):
    if b.role == "pharmacist" and (not PHARMACIST_INVITE or b.invite_code != PHARMACIST_INVITE):
        raise HTTPException(403, "Pharmacist registration requires a valid invite code")
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.username == b.username)):
            raise HTTPException(409, "Username already taken")
        if b.role == "patient" and not (b.patient_id and db.get(Patient, b.patient_id)):
            raise HTTPException(400, "Patients must link to an existing (synthetic) patient_id")
        db.add(User(username=b.username, password_hash=hash_pw(b.password), role=b.role,
                    patient_id=b.patient_id if b.role == "patient" else None))
        db.commit()
    return {"ok": True}


@app.post("/api/auth/login")
def login(b: Credentials):
    with SessionLocal() as db:
        u = db.scalar(select(User).where(User.username == b.username))
        if not u or not check_pw(b.password, u.password_hash):
            raise HTTPException(401, "Incorrect username or password")
        return {"access_token": make_token(u), "token_type": "bearer", "role": u.role,
                "patient_id": u.patient_id, "username": u.username}


@app.get("/api/me")
def me(u: dict = Depends(current_user)):
    return {"username": u["sub"], "role": u["role"], "patient_id": u.get("pid")}


# ---------------------------------------------------------------- helpers
def parse_hm(s: str) -> tuple[int, int]:
    h, m = s.split(":"); return int(h), int(m)


def adherence_for(patient: Patient, events: list[IngestionEvent], now: datetime | None = None) -> dict:
    """Missed-dose logic: a dose is taken if a *verified* event falls in [dose-1h, dose+2h]."""
    now = now or now_utc()
    today = now.date()
    due = taken = 0
    missed = []
    for t in patient.dose_times:
        h, m = parse_hm(t)
        dose = datetime(today.year, today.month, today.day, h, m, tzinfo=timezone.utc)
        if now < dose - timedelta(hours=1):
            continue                                              # not due yet
        ok = any(e.verdict == "verified" and dose - timedelta(hours=1) <= _aware(e.ts) <= dose + timedelta(hours=2) for e in events)
        if ok:
            due += 1; taken += 1
        elif now > dose + timedelta(hours=2):
            due += 1; missed.append(t)
        else:
            due += 0
    last = max((e for e in events if e.verdict == "verified"), key=lambda e: e.ts, default=None)
    status = "Missed dose" if missed else ("Dose taken" if taken else "Awaiting dose")
    return {"status": status, "due": due, "taken": taken, "missed_times": missed,
            "adherence_pct": round(100 * taken / due, 1) if due else None,
            "last_verified": _aware(last.ts).isoformat() if last else None}


def _aware(ts: datetime) -> datetime:
    return ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)


def patient_dict(p: Patient, db) -> dict:
    evs = db.scalars(select(IngestionEvent).where(IngestionEvent.patient_id == p.id).order_by(desc(IngestionEvent.ts)).limit(200)).all()
    return {"id": p.id, "name": p.display_name, "age": p.age, "weight_kg": p.weight_kg, "components": p.components,
            "dose_times": p.dose_times, "chip_uid": p.chip_uid, "adherence": adherence_for(p, evs),
            "device": ({"alert": _devices[p.id].cal.alert, "updates": _devices[p.id].cal.updates} if p.id in _devices else {"alert": False, "updates": 0}),
            "last_event": ({"ts": _aware(evs[0].ts).isoformat(), "verdict": evs[0].verdict, "confidence": evs[0].confidence} if evs else None)}


def audit_append(db, payload: dict):
    with _audit_lock:
        last = db.scalar(select(AuditEntry).order_by(desc(AuditEntry.index)).limit(1))
        idx = (last.index + 1) if last else 0
        prev = last.hash if last else audit_lib.GENESIS
        ts = now_utc().isoformat()
        body = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        h = audit_lib.entry_hash(idx, ts, body, prev)
        db.add(AuditEntry(index=idx, ts=ts, payload=body, prev_hash=prev, hash=h))
        db.commit()


# -------------------------------------------------------------- endpoints
@app.get("/api/health")
def health():
    return {"status": "ok", "model": MODEL_VERSION, "scope": "preclinical in-silico prototype — not a medical device"}


@app.get("/api/patients")
def patients(u: dict = Depends(current_user)):
    with SessionLocal() as db:
        if u["role"] == "pharmacist":
            return [patient_dict(p, db) for p in db.scalars(select(Patient).order_by(Patient.display_name)).all()]
        p = db.get(Patient, u.get("pid"))
        return [patient_dict(p, db)] if p else []


class SimBody(BaseModel):
    patient_id: str
    kind: str = Field(default="swallow")                 # swallow | random_fraud | <fraud kind>
    drift: float = Field(default=0.0, ge=0.0, le=1.0)    # simulated sensor-calibration drift severity (0 = none, 1 = in-spec end of life)


@app.post("/api/simulate")
def simulate(b: SimBody, u: dict = Depends(current_user)):
    can_access(u, b.patient_id)
    sim, det = get_sim(), get_detector()
    kind = sim.sample_fraud_kind() if b.kind == "random_fraud" else b.kind
    if kind not in ALL_KINDS:
        raise HTTPException(400, f"kind must be one of {ALL_KINDS + ['random_fraud']}")
    with SessionLocal() as db:
        p = db.get(Patient, b.patient_id)
        if not p:
            raise HTTPException(404, "Unknown patient")
        ev = sim.generate_event(kind)
        x_true = sim.features(ev)
        gain, off = drift_vectors(p.id, b.drift, det.sd_)
        x = x_true * gain + off                                       # what the drifting sensors actually report
        dev = get_device(p.id)
        static_conf = float(det.confidence(x)[0]); static_ok = bool(det.predict(x)[0])
        with dev.lock:
            xc = dev.cal.compensate(x)
            conf = float(det.confidence(xc)[0]); ok = bool(det.predict(xc)[0])
            dev.pending.append(x)
            if len(dev.pending) >= 5:                                  # adapt in micro-batches (as in the benchmarks)
                dev.cal.process(np.array(dev.pending)); dev.pending = []
            cal = dev.cal.state()
        verdict = "verified" if ok else "fraud_suspected"
        expl = det.explain(xc)
        ts = now_utc()
        db.add(SensorReading(ts=ts, patient_id=p.id, chip_uid=p.chip_uid, accel_g=float(x[0]), gyro_dps=float(x[1]),
                             temp_delta_c=float(x[2]), pressure_pa=float(x[3]), humidity_delta=float(x[4])))
        row = IngestionEvent(ts=ts, patient_id=p.id, verdict=verdict, confidence=conf, simulated_kind=kind, explanation=expl)
        db.add(row); db.commit()
        audit_append(db, {"event_id": row.id, "patient_id": p.id, "verdict": verdict, "confidence": round(conf, 4),
                          "model": MODEL_VERSION, "actor": u["sub"]})
        if cal["alert"] and not dev.alert_logged:
            dev.alert_logged = True
            audit_append(db, {"patient_id": p.id, "event": "device_service_alert", "reasons": cal["alert_reasons"], "model": MODEL_VERSION, "actor": "system"})
        step = 5
        trace = {"t": [round(float(v), 3) for v in ev["t"][::step]],
                 "accel": [round(float(v), 3) for v in np.linalg.norm(ev["accel"] - np.median(ev["accel"], 0), axis=1)[::step]],
                 "gyro": [round(float(v), 1) for v in np.linalg.norm(ev["gyro"], axis=1)[::step]],
                 "temp": [round(float(v), 3) for v in ev["temp"][::step]],
                 "pressure": [round(float(v), 1) for v in ev["pressure"][::step]],
                 "humidity": [round(float(v), 2) for v in ev["humidity"][::step]]}
        return {"event_id": row.id, "ts": ts.isoformat(), "simulated_kind": kind, "verdict": verdict,
                "confidence": round(conf, 4), "features": dict(zip(SENSOR_NAMES, [round(float(v), 3) for v in x])),
                "static_detector": {"verdict": "verified" if static_ok else "fraud_suspected", "confidence": round(static_conf, 4)},
                "drift_applied": b.drift, "calibration": cal,
                "explanation": expl, "trace": trace}


@app.get("/api/device/{patient_id}")
def device_state(patient_id: str, u: dict = Depends(current_user)):
    can_access(u, patient_id)
    return get_device(patient_id).cal.state()


@app.post("/api/device/{patient_id}/reset")
def device_reset(patient_id: str, u: dict = Depends(require_pharmacist)):
    """Supervised re-anchoring of a device's calibration (pharmacist only, audited)."""
    with SessionLocal() as db:
        if not db.get(Patient, patient_id):
            raise HTTPException(404, "Unknown patient")
        dev = get_device(patient_id)
        with dev.lock:
            dev.cal.reset(); dev.pending = []; dev.alert_logged = False
        audit_append(db, {"patient_id": patient_id, "event": "device_recalibrated", "actor": u["sub"], "model": MODEL_VERSION})
    return dev.cal.state()


@app.get("/api/events")
def events(patient_id: str, limit: int = 30, u: dict = Depends(current_user)):
    can_access(u, patient_id)
    with SessionLocal() as db:
        rows = db.scalars(select(IngestionEvent).where(IngestionEvent.patient_id == patient_id)
                          .order_by(desc(IngestionEvent.ts)).limit(min(limit, 200))).all()
        return [{"id": r.id, "ts": _aware(r.ts).isoformat(), "verdict": r.verdict, "confidence": r.confidence,
                 "simulated_kind": r.simulated_kind} for r in rows]


@app.get("/api/pk/{patient_id}")
def pk(patient_id: str, meal: str = "fasted", u: dict = Depends(current_user)):
    can_access(u, patient_id)
    if meal not in GDF:
        raise HTTPException(400, f"meal must be one of {list(GDF)}")
    with SessionLocal() as db:
        p = db.get(Patient, patient_id)
        if not p:
            raise HTTPException(404, "Unknown patient")
        meal_flag = {"fasted": 0.0, "light_meal": 0.5, "high_fat_meal": 1.0}[meal]
        ph = 1.8 if meal == "fasted" else 4.5
        out = predict_components(p.components, p.age, p.weight_kg, meal_flag, ph)
        out.update({"meal": meal, "gastric_ph": ph, "therapeutic_floor": THERAPEUTIC_FLOOR,
                    "unit": "fraction of each drug's own peak (normalised)"})
        return out


@app.get("/api/alerts")
def alerts(u: dict = Depends(require_pharmacist)):
    with SessionLocal() as db:
        out = []
        for p in db.scalars(select(Patient)).all():
            d = patient_dict(p, db)
            if d["adherence"]["missed_times"]:
                out.append({"patient_id": p.id, "name": p.display_name, "missed_times": d["adherence"]["missed_times"]})
        return out


@app.get("/api/twin")
def twin(meal: str = "fasted", seed: int = 1, horizon_h: float = 8.0, u: dict = Depends(current_user)):
    if meal not in GDF:
        raise HTTPException(400, f"meal must be one of {list(GDF)}")
    r = DigitalTwin(seed=seed).run(meal, min(max(horizon_h, 1.0), 24.0))
    l2 = r["level2"]; k = max(1, len(l2["t_s"]) // 240)
    return {"meal": meal, "gdf": l2["gdf"], "segments": l2["segments"],
            "t_h": [round(float(v) / 3600, 4) for v in l2["t_s"][::k]],
            "position_cm": [round(float(v), 2) for v in l2["position_cm"][::k]],
            "pressure_pa": [round(float(v), 1) for v in l2["pressure_pa"][::k]],
            "ph": [round(float(v), 2) for v in l2["ph"][::k]],
            "segment_index": [int(v) for v in l2["segment_index"][::k]],
            "level3_by_segment": r["level3_by_segment"],
            "assumption_notice": "All twin constants are assumptions pending calibration against published motility data."}


@app.get("/api/audit")
def audit_list(limit: int = 50, u: dict = Depends(require_pharmacist)):
    with SessionLocal() as db:
        rows = db.scalars(select(AuditEntry).order_by(desc(AuditEntry.index)).limit(min(limit, 500))).all()
        return [{"index": r.index, "ts": r.ts, "payload": json.loads(r.payload), "prev_hash": r.prev_hash, "hash": r.hash} for r in rows]


@app.get("/api/audit/verify")
def audit_verify(u: dict = Depends(require_pharmacist)):
    with SessionLocal() as db:
        rows = db.scalars(select(AuditEntry).order_by(AuditEntry.index)).all()
        return audit_lib.verify([{"index": r.index, "ts": r.ts, "payload": r.payload, "prev_hash": r.prev_hash, "hash": r.hash} for r in rows])


def laplace_count(n: int, epsilon: float, rng=None) -> float:
    """epsilon-differentially-private count (sensitivity 1)."""
    rng = rng or np.random.default_rng()
    return float(n + rng.laplace(0, 1.0 / epsilon))


@app.get("/api/privacy")
def privacy(u: dict = Depends(current_user)):
    return {"differential_privacy": {"enabled": True, "mechanism": "Laplace", "epsilon": DP_EPSILON},
            "transport": "TLS required in deployment (terminate HTTPS at the load balancer)",
            "passwords": "bcrypt", "tokens": "JWT HS256, short-lived", "audit_log": "SHA-256 hash chain",
            "data": "synthetic patients only"}


@app.get("/api/stats/adherence")
def stats(u: dict = Depends(require_pharmacist)):
    with SessionLocal() as db:
        rows = db.scalars(select(IngestionEvent)).all()
        ver = sum(1 for r in rows if r.verdict == "verified"); fr = len(rows) - ver
        return {"epsilon": DP_EPSILON, "note": "counts are Laplace-noised (epsilon-DP)",
                "verified_events": round(laplace_count(ver, DP_EPSILON)), "fraud_flags": round(laplace_count(fr, DP_EPSILON)),
                "true_counts_hidden": True}


@app.get("/api/model/info")
def model_info(u: dict = Depends(require_pharmacist)):
    """Fresh-simulation check of the detector + the saved evidence tables (scripts/evidence.py)."""
    if "info" in _state:
        return _state["info"]
    sim = SwallowingSimulator(seed=2026)
    X, y, _ = sim.generate_dataset(4000, 800)
    det = get_detector()
    ev = det.evaluate(X, y)
    evidence = {}
    for name in ("unseen", "drift", "poisoning", "failure", "plentiful", "gmdabl"):
        path = os.path.join("evidence", f"{name}.json")
        if os.path.exists(path):
            evidence[name] = json.load(open(path))
    _state["info"] = {"fused": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in ev.items()},
                      "single_sensor_auc": {k: round(v, 4) for k, v in single_sensor_auc(X, y).items()},
                      "weights": dict(zip(SENSOR_NAMES, [round(1 / len(SENSOR_NAMES), 4)] * len(SENSOR_NAMES))),
                      "evidence": evidence,
                      "caveat": "Measured on simulator-generated data only (simulation-validated, not clinical)."}
    return _state["info"]