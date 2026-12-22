import numpy as np
import pytest
from fastapi.testclient import TestClient
from backend.app import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def login(c, u="pharmacist", p="TestPass!123"):
    r = c.post("/api/auth/login", json={"username": u, "password": p}); assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_health_and_auth_required(client):
    assert client.get("/api/health").json()["status"] == "ok"
    assert client.get("/api/patients").status_code == 401
    assert client.post("/api/auth/login", json={"username": "pharmacist", "password": "wrong-pass-1"}).status_code == 401


def test_simulation_flow_audit_and_rbac(client):
    ph = login(client)
    pts = client.get("/api/patients", headers=ph).json()
    assert len(pts) == 6
    pid = pts[0]["id"]
    r = client.post("/api/simulate", headers=ph, json={"patient_id": pid, "kind": "swallow"}); assert r.status_code == 200
    body = r.json(); assert body["verdict"] in ("verified", "fraud_suspected") and len(body["trace"]["t"]) == 60
    assert abs(sum(body["explanation"]["contribution_pct"]) - 100) < 0.5
    for _ in range(5):
        client.post("/api/simulate", headers=ph, json={"patient_id": pid, "kind": "random_fraud"})
    assert len(client.get("/api/events", params={"patient_id": pid}, headers=ph).json()) == 6
    v = client.get("/api/audit/verify", headers=ph).json(); assert v["ok"] and v["checked"] >= 6
    # patient role: own record only, no pharmacist endpoints
    pt = login(client, "patient01")
    assert client.post("/api/simulate", headers=pt, json={"patient_id": pts[1]["id"], "kind": "swallow"}).status_code == 403
    assert client.get("/api/audit", headers=pt).status_code == 403
    assert len(client.get("/api/patients", headers=pt).json()) == 1


def test_pk_twin_privacy_model_info(client):
    ph = login(client); pid = client.get("/api/patients", headers=ph).json()[1]["id"]
    pk = client.get(f"/api/pk/{pid}", headers=ph, params={"meal": "high_fat_meal"}).json()
    assert len(pk["curves"]) == 3 and pk["engine"] in ("analytic-prior", "lstm-tflite")
    tw = client.get("/api/twin", headers=ph, params={"meal": "light_meal"}).json()
    assert tw["segments"][0]["segment"] == "oesophagus" and len(tw["level3_by_segment"]) >= 3
    assert client.get("/api/privacy", headers=ph).json()["differential_privacy"]["enabled"]
    assert "verified_events" in client.get("/api/stats/adherence", headers=ph).json()
    mi = client.get("/api/model/info", headers=ph).json(); assert mi["fused"]["auc_roc"] > max(mi["single_sensor_auc"].values())


def test_registration_rules(client):
    assert client.post("/api/auth/register", json={"username": "evilpharm", "password": "Passw0rd!!", "role": "pharmacist"}).status_code == 403
    assert client.post("/api/auth/register", json={"username": "evilpharm", "password": "Passw0rd!!", "role": "pharmacist", "invite_code": "invite-123"}).status_code == 201
    assert client.post("/api/auth/register", json={"username": "x", "password": "short", "role": "patient"}).status_code == 422


def test_drift_self_calibration_and_device_reset(client):
    import backend.app as appmod
    from bisc.simulator import SwallowingSimulator
    appmod._state["sim"] = SwallowingSimulator(seed=7)          # deterministic stream -> deterministic test
    ph = login(client)
    pts = client.get("/api/patients", headers=ph).json()
    gains = []
    for p in pts:
        client.post(f"/api/device/{p['id']}/reset", headers=ph)
        st = sc = 0
        for i in range(60):
            r = client.post("/api/simulate", headers=ph, json={"patient_id": p["id"], "kind": "swallow", "drift": 1.0}).json()
            if i >= 25:
                st += r["static_detector"]["verdict"] == "verified"; sc += r["verdict"] == "verified"
        gains.append((st / 35, sc / 35))
    assert np.mean([g[1] for g in gains]) >= np.mean([g[0] for g in gains])          # self-calibration never hurts on average
    assert max(g[1] - g[0] for g in gains) >= 0.10                                    # and clearly helps on the worst-drifted device
    pt = login(client, "patient01")
    assert client.post(f"/api/device/{pts[0]['id']}/reset", headers=pt).status_code == 403
    assert client.get(f"/api/device/{pts[0]['id']}", headers=pt).status_code == 200
