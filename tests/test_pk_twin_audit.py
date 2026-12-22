import numpy as np
from bisc.pk import make_dataset, pk_curve, predict_polypill, T_HOURS
from bisc.twin import DigitalTwin, GDF
from bisc import audit


def test_pk_curves_normalised_and_meal_delays_tmax():
    X, Y = make_dataset(200, 0)
    assert Y.max() <= 1.0 + 1e-6 and Y.min() >= 0
    rng = lambda: np.random.default_rng(0)
    fasted = pk_curve("fast_short", 40, 70, 0.0, 2.0, rng())[0]
    fed = pk_curve("fast_short", 40, 70, 1.0, 2.0, rng())[0]
    assert T_HOURS[fed.argmax()] > T_HOURS[fasted.argmax()]


def test_polypill_returns_independent_curves():
    out = predict_polypill(["fast_short", "slow_long"], 50, 70, 0.0, 2.0)
    a, b = np.array(out["curves"]["fast_short"]), np.array(out["curves"]["slow_long"])
    assert T_HOURS[a.argmax()] < T_HOURS[b.argmax()]


def test_twin_monotone_and_meal_delay():
    pos = DigitalTwin(seed=1).level2("fasted")["position_cm"]
    assert np.all(np.diff(pos) >= -1e-9)
    stomach = lambda m: [s for s in DigitalTwin(seed=1).level2(m)["segments"] if s["segment"] == "stomach"][0]
    assert stomach("high_fat_meal")["leave_h"] > stomach("fasted")["leave_h"]


def test_level2_drives_level3():
    tw = DigitalTwin(seed=1)
    shallow, deep = tw.level3(5, 30), tw.level3(12, 30)
    assert deep["packet_loss_rate"] > shallow["packet_loss_rate"]
    assert deep["projected_life_h"] < shallow["projected_life_h"]


def test_audit_chain_detects_tampering():
    es, prev = [], audit.GENESIS
    for i in range(4):
        ts, p = f"t{i}", {"i": i}; h = audit.entry_hash(i, ts, p, prev)
        es.append({"index": i, "ts": ts, "payload": p, "prev_hash": prev, "hash": h}); prev = h
    assert audit.verify(es)["ok"]
    es[2]["payload"] = {"i": 999}
    r = audit.verify(es); assert not r["ok"] and r["first_bad_index"] == 2
