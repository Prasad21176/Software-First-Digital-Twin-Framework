"""Create synthetic demo patients and demo accounts (run automatically at startup).

Demo passwords come from env DEMO_PASSWORD (default 'ChangeMe!123') — change it,
and never reuse real passwords. All patients are SYNTHETIC."""
import os
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from .db import Patient, SessionLocal, User
from .app_helpers import hash_pw

def hm(minutes_from_now: int) -> str:
    """HH:MM (UTC) relative to now — so the demo shows all three adherence states right after first start."""
    t = datetime.now(timezone.utc) + timedelta(minutes=minutes_from_now)
    return f"{t.hour:02d}:{(t.minute // 5) * 5:02d}"


def demo_patients():
    return [
        ("Demo Patient 01", 34, 62, ["fast_medium", "slow_long"], [hm(0)]),                   # dose window open now -> 'Awaiting' until you simulate a swallow
        ("Demo Patient 02", 58, 81, ["medium_long", "fast_short", "slow_medium"], [hm(-300)]),  # dose long past, nothing taken -> 'Missed dose'
        ("Demo Patient 03", 71, 66, ["fast_long"], [hm(240)]),                                  # not due yet
        ("Demo Patient 04", 45, 95, ["mixed", "medium_short"], [hm(-20), hm(300)]),
        ("Demo Patient 05", 29, 54, ["slow_medium"], [hm(30)]),
        ("Demo Patient 06", 63, 74, ["fast_medium", "medium_long"], [hm(-400), hm(120)]),
    ]


def seed_demo():
    pw = os.getenv("DEMO_PASSWORD", "ChangeMe!123")
    with SessionLocal() as db:
        if db.scalar(select(Patient)):
            return
        made = []
        for i, (n, a, w, comps, times) in enumerate(demo_patients(), 1):
            p = Patient(display_name=n, age=a, weight_kg=w, components=comps, dose_times=times, chip_uid=f"0x{0x7F3900 + i:06X}")
            db.add(p); made.append(p)
        db.flush()
        db.add(User(username="pharmacist", password_hash=hash_pw(pw), role="pharmacist"))
        db.add(User(username="patient01", password_hash=hash_pw(pw), role="patient", patient_id=made[0].id))
        db.commit()
