import numpy as np
from bisc.adaptive import SelfCalibratingDetector
from bisc.gmd import GenuineManifoldDetector
from bisc.simulator import SwallowingSimulator
from sklearn.metrics import roc_auc_score


def _data(seed=3, n=6000, m=1200):
    sim = SwallowingSimulator(seed=seed)
    X, y, k = sim.generate_dataset(n, m)
    return sim, X, y, k


def test_gmd_needs_no_sham_labels_and_hits_target_acceptance():
    sim, X, y, _ = _data()
    G = X[y == 1]; k = int(.6 * len(G))
    d = GenuineManifoldDetector().fit(G[:k], G[k:int(.8 * len(G))])
    held = G[int(.8 * len(G)):]
    assert abs(d.predict(held).mean() - 0.95) < 0.03          # label-free operating point
    assert roc_auc_score(y, d.score(X)) > 0.97


def test_gmd_literature_prior_only_works_without_patient_data():
    sim, X, y, _ = _data()
    p = sim.p.profiles["swallow"]
    mu = [p.accel_g[0], p.gyro_dps[0], p.temp_delta_c[0], p.pressure_pa[0], p.humidity_delta[0]]
    sd = [p.accel_g[1], p.gyro_dps[1], p.temp_delta_c[1], p.pressure_pa[1], p.humidity_delta[1]]
    d = GenuineManifoldDetector().fit_from_prior(mu, sd)
    assert roc_auc_score(y, d.score(X)) > 0.97


def test_gmd_keeps_acceptance_when_a_sensor_fails():
    sim, X, y, _ = _data()
    G = X[y == 1]; d = GenuineManifoldDetector().fit(G[: int(.6 * len(G))], G[int(.6 * len(G)): int(.8 * len(G))])
    held = G[int(.8 * len(G)):].copy(); held[:, 4] = np.nan                        # humidity dead
    assert abs(d.predict(held).mean() - 0.95) < 0.04
    e = d.explain(held[0]); assert e["failed_sensors"] == ["humidity"] and abs(sum(e["contribution_pct"]) - 100) < 0.5


def test_self_calibration_recovers_from_gain_drift_and_alerts_on_attack():
    sim, X, y, _ = _data()
    G = X[y == 1]; base = GenuineManifoldDetector().fit(G)
    gen = np.array([sim.features(sim.generate_event("swallow")) for _ in range(1500)])
    drift = np.ones(5); drift[3] = 0.85; drift[0] = 1.12
    meas = gen * drift
    cal = SelfCalibratingDetector(base, freeze_on_alert=True)
    static = base.predict(meas[-300:]).mean()
    for i in range(0, 1200, 20):
        cal.process(meas[i:i + 20])
    assert cal.predict(meas[-300:]).mean() > static + 0.05
    assert not cal.alert
    # adaptive attacker lowers pressure -> the baseline hits its bound -> service alert + freeze
    f = 1.0
    for _ in range(300):
        batch = gen[np.random.default_rng(0).integers(0, len(gen), 20)].copy(); batch[:, 3] *= f
        acc = cal.process(batch); f = max(0.25, f - 0.01) if acc.mean() >= 0.8 else min(1.0, f + 0.005)
    assert cal.alert and cal.state()["frozen"]
    cal.reset(); assert not cal.alert and cal.updates == 0


def test_benchmarks_run_and_have_expected_shape():
    from bisc import benchmarks as B
    r = B.unseen_sham(seeds=range(1), n_genuine=1500, n_each=300)
    assert "GMD (genuine-only, no sham labels)" in r and 0.5 < r["GMD (genuine-only, no sham labels)"]["mean_over_kinds"]["mean"] <= 1.0
    d = B.drift(seeds=range(1), T=800)
    assert "self-calibrating, bounded + alert-freeze (proposed)" in d
