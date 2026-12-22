"""Benchmarks that produce the evidence for each inventive mechanism (all on simulator data).

Each function returns plain dicts (mean/sd over seeds) so scripts/evidence.py can write tables
and figures.  Fair-comparison rules used everywhere:
  * every method is operated at the SAME label-free operating point: threshold = genuine-score
    quantile giving 95 % genuine acceptance (so nobody gets a tuned advantage);
  * baselines are strong, standard methods (gradient boosting, random forest, one-class SVM,
    isolation forest, logistic regression);
  * where a baseline wins (plentiful labels, all sham types seen) that is reported too.
"""
from __future__ import annotations

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.svm import OneClassSVM

from .adaptive import SelfCalibratingDetector
from .gmd import GenuineManifoldDetector
from .simulator import FRAUD_KINDS, SwallowingSimulator

ACCEPT = 0.95


def _stats(a):
    a = np.asarray(a, float); return {"mean": float(a.mean()), "sd": float(a.std(ddof=1)) if len(a) > 1 else 0.0, "n_seeds": int(len(a))}


def _data(seed, n_genuine=5000, n_each=1000, params=None):
    sim = SwallowingSimulator(seed=seed, params=params)
    G = np.array([sim.features(sim.generate_event("swallow")) for _ in range(n_genuine)])
    S = {k: np.array([sim.features(sim.generate_event(k)) for _ in range(n_each)]) for k in FRAUD_KINDS}
    return sim, G, S


def _prior(sim):
    p = sim.p.profiles["swallow"]
    return ([p.accel_g[0], p.gyro_dps[0], p.temp_delta_c[0], p.pressure_pa[0], p.humidity_delta[0]],
            [p.accel_g[1], p.gyro_dps[1], p.temp_delta_c[1], p.pressure_pa[1], p.humidity_delta[1]])


def _rej_at_acceptance(score_cal, score_test_genuine, score_sham, accept=ACCEPT):
    thr = np.quantile(score_cal, 1 - accept)
    return float((score_sham < thr).mean()), float((score_test_genuine >= thr).mean())


# ------------------------------------------------------------------ 1. unseen fraud
def unseen_sham(seeds=range(5), n_genuine=5000, n_each=1000, params=None):
    """Leave-one-sham-kind-out: how well is a sham type rejected that the method never saw?"""
    res = {}
    for seed in seeds:
        sim, G, S = _data(1000 + seed, n_genuine, n_each, params)
        ntr, ncal = int(.6 * len(G)), int(.2 * len(G))
        Gtr, Gcal, Gte = G[:ntr], G[ntr:ntr + ncal], G[ntr + ncal:]
        gmd = GenuineManifoldDetector(seed=seed).fit(Gtr, Gcal)
        mu, sd = _prior(sim); prior = GenuineManifoldDetector(seed=seed).fit_from_prior(mu, sd)
        # prior-only detector must be calibrated on genuine events too (label-free) -> reuse Gcal
        prior._cal = Gcal; prior._thr.clear()
        iff = IsolationForest(n_estimators=200, random_state=seed).fit(Gtr)
        ocs = OneClassSVM(gamma="scale", nu=0.05).fit((Gtr[:2000] - Gtr.mean(0)) / Gtr.std(0))
        z = lambda A: (A - Gtr.mean(0)) / Gtr.std(0)
        for held in FRAUD_KINDS:
            seen = [k for k in FRAUD_KINDS if k != held]
            Xs = np.vstack([S[k][: n_each // 2] for k in seen]); Xtest = S[held][n_each // 2:]
            Xsup = np.vstack([Gtr, Xs]); ysup = np.r_[np.ones(len(Gtr)), np.zeros(len(Xs))]
            hgb = HistGradientBoostingClassifier(max_iter=200, random_state=seed).fit(Xsup, ysup)
            rf = RandomForestClassifier(200, random_state=seed, n_jobs=-1).fit(Xsup, ysup)
            lr = LogisticRegression(max_iter=3000).fit(z(Xsup), ysup)
            methods = {
                "GMD (genuine-only, no sham labels)": gmd.score,
                "GMD (literature prior only, no patient data)": prior.score,
                "Isolation Forest": iff.score_samples,
                "One-class SVM": lambda A: ocs.score_samples(z(A)),
                "Gradient boosting (supervised, 4 seen sham types)": lambda A: hgb.predict_proba(A)[:, 1],
                "Random forest (supervised, 4 seen sham types)": lambda A: rf.predict_proba(A)[:, 1],
                "Logistic regression (supervised, 4 seen sham types)": lambda A: lr.predict_proba(z(A))[:, 1],
            }
            for name, fn in methods.items():
                det, acc = _rej_at_acceptance(fn(Gcal), fn(Gte), fn(Xtest))
                res.setdefault(name, {}).setdefault(held, []).append(det)
                res[name].setdefault("_acceptance", []).append(acc)
    out = {}
    for name, d in res.items():
        per_kind = {k: _stats(v) for k, v in d.items() if k != "_acceptance"}
        out[name] = {"per_held_out_kind": per_kind,
                     "mean_over_kinds": _stats([np.mean([d[k][i] for k in FRAUD_KINDS]) for i in range(len(list(seeds)))]),
                     "worst_kind": _stats([min(d[k][i] for k in FRAUD_KINDS) for i in range(len(list(seeds)))]),
                     "genuine_acceptance_achieved": _stats(d["_acceptance"])}
    return out


# ------------------------------------------------ 1b. honesty case: plentiful labels
def plentiful_labels(seeds=range(5), n_genuine=5000, n_each=1000):
    """All five sham types seen in training, many labels: a supervised model should win — report it."""
    res = {}
    for seed in seeds:
        sim, G, S = _data(2000 + seed, n_genuine, n_each)
        ntr, ncal = int(.6 * len(G)), int(.2 * len(G))
        Gtr, Gcal, Gte = G[:ntr], G[ntr:ntr + ncal], G[ntr + ncal:]
        gmd = GenuineManifoldDetector(seed=seed).fit(Gtr, Gcal)
        Xs = np.vstack([S[k][: n_each // 2] for k in FRAUD_KINDS]); Xtest = np.vstack([S[k][n_each // 2:] for k in FRAUD_KINDS])
        Xsup = np.vstack([Gtr, Xs]); ysup = np.r_[np.ones(len(Gtr)), np.zeros(len(Xs))]
        hgb = HistGradientBoostingClassifier(max_iter=200, random_state=seed).fit(Xsup, ysup)
        for name, fn in {"GMD (no sham labels)": gmd.score, "Gradient boosting (supervised, all sham types, many labels)": lambda A: hgb.predict_proba(A)[:, 1]}.items():
            det, _ = _rej_at_acceptance(fn(Gcal), fn(Gte), fn(Xtest)); res.setdefault(name, []).append(det)
    return {k: _stats(v) for k, v in res.items()}


# ------------------------------------------------------------------ 2. sensor failure
def sensor_failure(seeds=range(5), n_genuine=5000, n_each=800):
    """Operating-point stability when sensors fail (label-free per-mask calibration vs global threshold)."""
    masks = [(), (0,), (1,), (2,), (3,), (4,), (3, 4), (0, 3), (1, 2)]
    res = {}
    for seed in seeds:
        sim, G, S = _data(3000 + seed, n_genuine, n_each)
        ntr, ncal = int(.6 * len(G)), int(.2 * len(G))
        Gtr, Gcal, Gte = G[:ntr], G[ntr:ntr + ncal], G[ntr + ncal:]
        Xsham = np.vstack([S[k] for k in FRAUD_KINDS])
        gm = GenuineManifoldDetector(seed=seed).fit(Gtr, Gcal)
        gg = GenuineManifoldDetector(seed=seed, mask_aware=False).fit(Gtr, Gcal)          # naive: impute + one global threshold
        # supervised baseline trained with random sensor masking
        rng = np.random.default_rng(seed)
        Xs_tr = np.vstack([S[k][: n_each // 2] for k in FRAUD_KINDS]); Xaug, yaug = [], []
        for rep in range(4):
            for A, lab in ((Gtr, 1), (Xs_tr, 0)):
                B = A.copy()
                for i in range(len(B)):
                    k = rng.integers(0, 3)
                    if k: B[i, rng.choice(5, k, replace=False)] = np.nan
                Xaug.append(B); yaug.append(np.full(len(B), lab))
        hgb = HistGradientBoostingClassifier(max_iter=200, random_state=seed).fit(np.vstack(Xaug), np.concatenate(yaug))
        hfn = lambda A: hgb.predict_proba(A)[:, 1]
        thr_clean_hgb = np.quantile(hfn(Gcal), 1 - ACCEPT)

        def apply(A, m):
            B = A.copy()
            if m: B[:, list(m)] = np.nan
            return B
        for m in masks:
            Gc, Gt, Sm = apply(Gcal, m), apply(Gte, m), apply(Xsham, m)
            # GMD mask-aware: its own predict()
            for name, pred_g, pred_s in (
                ("GMD, per-mask label-free thresholds", gm.predict(Gt), gm.predict(Sm)),
                ("GMD, naive (impute + single global threshold)", gg.predict(Gt), gg.predict(Sm)),
                ("Gradient boosting + masking-augmentation, clean threshold", (hfn(Gt) >= thr_clean_hgb).astype(int), (hfn(Sm) >= thr_clean_hgb).astype(int)),
                ("Gradient boosting + masking-augmentation, per-mask calibrated", (hfn(Gt) >= np.quantile(hfn(Gc), 1 - ACCEPT)).astype(int), (hfn(Sm) >= np.quantile(hfn(Gc), 1 - ACCEPT)).astype(int)),
            ):
                r = res.setdefault(name, {"accept": {}, "reject": {}})
                r["accept"].setdefault(m, []).append(float(pred_g.mean())); r["reject"].setdefault(m, []).append(float(1 - pred_s.mean()))
    out = {}
    for name, r in res.items():
        acc = {str(m): float(np.mean(v)) for m, v in r["accept"].items()}; rej = {str(m): float(np.mean(v)) for m, v in r["reject"].items()}
        dev = [abs(np.mean(v) - ACCEPT) for v in r["accept"].values()]
        out[name] = {"genuine_acceptance_by_mask": acc, "sham_rejection_by_mask": rej,
                     "mean_abs_acceptance_deviation_from_95pct": float(np.mean(dev)), "worst_abs_acceptance_deviation": float(np.max(dev)),
                     "worst_sham_rejection": float(min(rej.values()))}
    return out


# ------------------------------------------------------------------ 3. drift + poisoning
def _drift_stream(sim, rng, T, poison, mu_sd):
    mu, sd = mu_sd
    kinds = [("swallow" if rng.random() > poison else sim.sample_fraud_kind()) for _ in range(T)]
    F = np.array([sim.features(sim.generate_event(k)) for k in kinds]); sham = np.array([k != "swallow" for k in kinds])
    gain = np.ones(5); gain[[0, 1, 3]] = 1 + rng.choice([-1, 1], 3) * rng.uniform(0.08, 0.18, 3)       # in-spec end-of-life drift (assumption)
    off = np.zeros(5); off[[2, 4]] = rng.uniform(-1.0, 1.0, 2) * sd[[2, 4]]
    return F, sham, gain, off


def drift(seeds=range(5), T=3000, B=20, poison=0.2):
    """Calibration drift: genuine acceptance and sham rejection per quarter of device life."""
    res = {}
    for seed in seeds:
        sim, G, _ = _data(4000 + seed, 4000, 10)
        base = GenuineManifoldDetector(seed=seed).fit(G)
        mu_sd = (base.mu_, base.sd_); rng = np.random.default_rng(seed)
        F, sham, gain, off = _drift_stream(sim, rng, T, poison, mu_sd)
        variants = {"static (no self-calibration)": None,
                    "self-calibrating, ungated + unbounded": dict(gated=False, bounded=False),
                    "self-calibrating, bounded + alert-freeze (proposed)": dict(gated=False, bounded=True, freeze_on_alert=True)}
        for name, kw in variants.items():
            det = SelfCalibratingDetector(base, **kw) if kw is not None else None
            acc = np.zeros(T, bool)
            for b0 in range(0, T, B):
                sl = slice(b0, min(T, b0 + B)); frac = (np.arange(sl.start, sl.stop) / T)[:, None]
                Xd = F[sl] * (1 + (gain - 1) * frac) + off * frac
                acc[sl] = det.process(Xd) if det is not None else base.predict(Xd).astype(bool)
            res.setdefault(name, {"genuine": [[] for _ in range(4)], "sham": [[] for _ in range(4)], "alert": []})
            res[name]["alert"].append(float(det.alert) if det is not None else 0.0)
            for qi, ix in enumerate(np.array_split(np.arange(T), 4)):
                g, s = ix[~sham[ix]], ix[sham[ix]]
                res[name]["genuine"][qi].append(float(acc[g].mean())); res[name]["sham"][qi].append(float(1 - acc[s].mean()))
    return {n: {"genuine_acceptance_per_quarter": [_stats(q) for q in r["genuine"]], "sham_rejection_per_quarter": [_stats(q) for q in r["sham"]],
                "false_service_alert_rate_under_in_spec_drift": float(np.mean(r["alert"]))} for n, r in res.items()}


def poisoning(seeds=range(5), batches=400, B=20):
    """Adaptive 'boiling-frog' attacker. The attacker controls the device's whole event stream, probes the
    acceptance rate and lowers the pressure of its events step by step whenever they keep being accepted,
    trying to drag the learned baseline until a genuinely low-pressure (sham) event is accepted."""
    res = {}
    for seed in seeds:
        sim, G, _ = _data(5000 + seed, 4000, 10)
        base = GenuineManifoldDetector(seed=seed).fit(G)
        rng = np.random.default_rng(seed)
        pool = np.array([sim.features(sim.generate_event("swallow")) for _ in range(3000)])
        probe = pool[:600].copy(); probe[:, 3] *= 0.40                              # low-pressure sham probe (40 % of normal)
        users = np.array([sim.features(sim.generate_event("swallow")) for _ in range(600)])
        variants = {"static (no self-calibration)": None,
                    "self-calibrating, ungated + unbounded": dict(gated=False, bounded=False),
                    "self-calibrating, gated only": dict(gated=True, bounded=False),
                    "self-calibrating, bounded only": dict(gated=False, bounded=True),
                    "self-calibrating, bounded + alert-freeze (proposed)": dict(gated=False, bounded=True, freeze_on_alert=True),
                    "self-calibrating, gated + bounded + alert-freeze": dict(gated=True, bounded=True, freeze_on_alert=True)}
        for name, kw in variants.items():
            det = SelfCalibratingDetector(base, **kw) if kw is not None else None
            f = 1.0; r2 = np.random.default_rng(seed + 7); first_alert = None
            for bi in range(batches):
                X = pool[r2.integers(0, len(pool), B)].copy(); X[:, 3] *= f
                acc = det.process(X) if det is not None else base.predict(X).astype(bool)
                if det is not None and first_alert is None and det.alert: first_alert = (bi + 1) * B
                f = max(0.25, f - 0.01) if acc.mean() >= 0.8 else min(1.0, f + 0.005)
            pa = (det.predict(probe) if det is not None else base.predict(probe)).mean()
            ga = (det.predict(users) if det is not None else base.predict(users)).mean()
            r = res.setdefault(name, {"probe": [], "genuine": [], "gain_pressure": [], "attacker_factor": [], "alert_after_events": []})
            r["alert_after_events"].append(float(first_alert) if first_alert is not None else float("nan"))
            r["probe"].append(float(pa)); r["genuine"].append(float(ga)); r["gain_pressure"].append(float(det.gain[3]) if det is not None else 1.0); r["attacker_factor"].append(float(f))
    return {n: {"attack_success_probe_accepted": _stats(r["probe"]), "genuine_acceptance_after_attack": _stats(r["genuine"]),
                "final_pressure_gain_estimate": _stats(r["gain_pressure"]), "attacker_final_pressure_factor": _stats(r["attacker_factor"]),
                "events_until_service_alert": (_stats([v for v in r["alert_after_events"] if v == v]) if any(v == v for v in r["alert_after_events"]) else None)} for n, r in res.items()}


# --------------------------------------------------------- 4. component ablation of GMD
def gmd_ablation(seeds=range(5), n_genuine=5000, n_each=1000):
    """Does each ingredient of GMD matter for unseen-sham rejection? (honest ablation)"""
    variants = {"GMD full": {}, "no Isolation Forest (alpha=1)": dict(alpha=1.0), "Isolation Forest only (alpha=0)": dict(alpha=0.0),
                "no humidity-pressure coupling": dict(coupling_gamma=0.0), "narrow membership (width 1.5)": dict(width=1.5), "wide membership (width 4)": dict(width=4.0)}
    res = {}
    for seed in seeds:
        sim, G, S = _data(6000 + seed, n_genuine, n_each)
        ntr, ncal = int(.6 * len(G)), int(.2 * len(G)); Gtr, Gcal, Gte = G[:ntr], G[ntr:ntr + ncal], G[ntr + ncal:]
        Xsham = np.vstack([S[k] for k in FRAUD_KINDS])
        for name, kw in variants.items():
            d = GenuineManifoldDetector(seed=seed, **kw).fit(Gtr, Gcal)
            det, acc = _rej_at_acceptance(d.score(Gcal), d.score(Gte), d.score(Xsham))
            res.setdefault(name, {"rej": [], "kinds": {k: [] for k in FRAUD_KINDS}})
            res[name]["rej"].append(det)
            for k in FRAUD_KINDS:
                res[name]["kinds"][k].append(float((d.score(S[k]) < np.quantile(d.score(Gcal), 1 - ACCEPT)).mean()))
    return {n: {"sham_rejection_all_kinds": _stats(r["rej"]), "per_kind": {k: _stats(v) for k, v in r["kinds"].items()}} for n, r in res.items()}
