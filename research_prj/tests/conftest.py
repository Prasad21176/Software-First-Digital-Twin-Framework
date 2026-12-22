import os, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DATABASE_URL", f"sqlite:///{ROOT / 'test_bisc.db'}")
os.environ.setdefault("DEMO_PASSWORD", "TestPass!123")
os.environ.setdefault("PHARMACIST_INVITE_CODE", "invite-123")
os.environ.setdefault("DETECTOR_PATH", str(ROOT / "models" / "does_not_exist.joblib"))
db = ROOT / "test_bisc.db"
if db.exists():
    db.unlink()
