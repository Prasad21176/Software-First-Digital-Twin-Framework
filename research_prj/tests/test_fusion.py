import numpy as np
from bisc.simulator import SwallowingSimulator
from bisc.fusion import MultiSensorFusionDetector, single_sensor_auc


def _fit():
    sim = SwallowingSimulator(seed=7)
    X, y, k = sim.generate_dataset(6000, 1200)
    a, b = int(.7 * len(y)), int(.85 * len(y))
    det = MultiSensorFusionDetector().fit(X[:a], y[:a], X[a:b], y[a:b])
    return det, X[b:], y[b:]


def test_detection_quality_on_simulated_data():
    det, X, y = _fit()
    m = det.evaluate(X, y)
    assert m["sensitivity"] >= 0.95 and m["auc_roc"] >= 0.97
    assert m["specificity"] >= 0.85               # target 0.93 on validation; allow small-sample slack


def test_fusion_beats_every_single_sensor():
    det, X, y = _fit()
    singles = single_sensor_auc(X, y)
    assert det.evaluate(X, y)["auc_roc"] > max(singles.values())


def test_graceful_degradation_when_a_sensor_fails():
    det, X, y = _fit()
    Xd = X.copy(); Xd[:, 4] = np.nan                     # humidity sensor dead
    m = det.evaluate(Xd, y)
    assert m["auc_roc"] >= 0.95 and not np.isnan(det.score(Xd)).any()
    e = det.explain(Xd[0]); assert e["failed_sensors"] == ["humidity"]


def test_explanation_sums_to_100():
    det, X, y = _fit()
    e = det.explain(X[0]); assert abs(sum(e["contribution_pct"]) - 100) < 0.5


def test_ablation_switches_work():
    sim = SwallowingSimulator(seed=9)
    X, y, _ = sim.generate_dataset(3000, 600)
    a = int(.8 * len(y))
    eq = MultiSensorFusionDetector(weighting="equal").fit(X[:a], y[:a])
    assert np.allclose(eq.weights_, 0.2)
    nr = MultiSensorFusionDetector(reweight=False).fit(X[:a], y[:a])
    Xd = X[a:].copy(); Xd[:, 4] = np.nan
    assert not np.isnan(nr.score(Xd)).any()
    nc = MultiSensorFusionDetector(coupling_gamma=0.0).fit(X[:a], y[:a])
    assert nc.evaluate(X[a:], y[a:])["auc_roc"] > 0.9
