"""Genuine-Manifold Detector (GMD) — label-free, mask-aware ingestion verification.

Design idea (the part to document as YOUR mechanism)
----------------------------------------------------
Fraud is adversarial and sham events are rare, risky and expensive to collect, so a
detector should not need to *see* sham events to reject them.  GMD therefore models only
what a genuine swallow looks like (a physiology prior) and rejects everything that does not
lie on that manifold:

  1. per-sensor membership in the genuine-swallow distribution (Gaussian, width in SDs);
  2. equal-weight fusion over the sensors that are *available* (graceful degradation);
  3. humidity<->pressure consistency factor (optional, ablated in the evidence scripts);
  4. an Isolation Forest trained on genuine swallows only;
  5. a LABEL-FREE operating point: the acceptance threshold is the genuine-score quantile
     that gives the wanted genuine-acceptance rate (default 95 %) — computed *separately for
     every sensor-failure mask* on a held-out genuine calibration set, so the false-rejection
     rate stays at target when a sensor fails.

It can be fitted from patient-free literature values (``fit_from_prior``) or from recorded
genuine events (``fit``).  No sham label is ever used for training or calibration.
"""
from __future__ import annotations

import numpy as np
from sklearn.ensemble import IsolationForest

from .simulator import SENSOR_NAMES

PRESSURE_IDX, HUMIDITY_IDX = 3, 4


class GenuineManifoldDetector:
    def __init__(self, alpha: float = 0.6, width: float = 2.5, target_acceptance: float = 0.95,
                 coupling_gamma: float = 1.0, mask_aware: bool = True, seed: int = 0):
        self.alpha, self.width, self.target_acceptance = alpha, width, target_acceptance
        self.coupling_gamma, self.mask_aware, self.seed = coupling_gamma, mask_aware, seed
        self.mu_ = self.sd_ = None
        self._train = self._cal = None
        self._if: dict = {}
        self._thr: dict = {}

    # ---------------------------------------------------------------- fitting
    def fit(self, X_genuine, X_cal=None):
        """Fit from recorded GENUINE events only. X_cal (held-out genuine) calibrates thresholds."""
        Xg = np.asarray(X_genuine, float)
        if X_cal is None:
            k = int(0.7 * len(Xg)); Xg, X_cal = Xg[:k], Xg[k:]
        self._train, self._cal = Xg, np.asarray(X_cal, float)
        self.mu_, self.sd_ = Xg.mean(0), Xg.std(0) + 1e-9
        self._if.clear(); self._thr.clear()
        return self

    def fit_from_prior(self, mu, sd, n: int = 6000):
        """Fit with NO patient data from literature means/SDs (one value per sensor feature)."""
        rng = np.random.default_rng(self.seed)
        G = rng.normal(np.asarray(mu, float), np.asarray(sd, float), size=(n, len(mu)))
        return self.fit(G)

    # ---------------------------------------------------------------- scoring
    @staticmethod
    def _avail(row_mask) -> tuple:
        return tuple(i for i, bad in enumerate(row_mask) if not bad)

    def _iforest(self, avail: tuple):
        if avail not in self._if:
            f = IsolationForest(n_estimators=200, random_state=self.seed).fit(self._train[:, list(avail)])
            sc = f.score_samples(self._train[:, list(avail)])
            self._if[avail] = (f, np.percentile(sc, 1), np.percentile(sc, 99))
        return self._if[avail]

    def _score_group(self, Z: np.ndarray, avail: tuple) -> np.ndarray:
        if len(avail) < 2:
            return np.zeros(len(Z))
        cols = list(avail)
        S = np.exp(-0.5 * ((Z[:, cols] - self.mu_[cols]) / (self.width * self.sd_[cols])) ** 2)
        fused = S.mean(1)                                            # equal weights over available sensors
        if PRESSURE_IDX in avail and HUMIDITY_IDX in avail and self.coupling_gamma > 0:
            sp, sh = S[:, avail.index(PRESSURE_IDX)], S[:, avail.index(HUMIDITY_IDX)]
            coupling = np.clip(np.minimum(sp, 1.0) / np.maximum(np.maximum(sp, sh), 1e-6), 0, 1) ** self.coupling_gamma
            fused = fused * (0.4 + 0.6 * coupling)
        f, lo, hi = self._iforest(avail)
        ifn = np.clip((f.score_samples(Z[:, cols]) - lo) / (hi - lo), 0, 1)
        return self.alpha * fused + (1 - self.alpha) * ifn

    def _groups(self, X: np.ndarray):
        masks = np.isnan(X)
        if not self.mask_aware:                                     # ablation: treat NaN as the genuine mean
            X = np.where(masks, self.mu_, X); masks = np.zeros_like(masks)
        groups = {}
        for i, m in enumerate(masks):
            groups.setdefault(self._avail(m), []).append(i)
        return X, groups

    def score(self, X) -> np.ndarray:
        X = np.atleast_2d(np.asarray(X, float))
        X, groups = self._groups(X)
        out = np.zeros(len(X))
        for avail, idx in groups.items():
            out[idx] = self._score_group(X[idx], avail)
        return out

    def threshold(self, avail: tuple = (0, 1, 2, 3, 4)) -> float:
        """Label-free threshold: genuine-score quantile for this sensor mask (cached)."""
        if not self.mask_aware:
            avail = (0, 1, 2, 3, 4)
        if avail not in self._thr:
            sc = self._score_group(self._cal[:, list(range(self._cal.shape[1]))] if len(avail) == 5 else
                                   self._mask_cal(avail), avail)
            self._thr[avail] = float(np.quantile(sc, 1 - self.target_acceptance))
        return self._thr[avail]

    def _mask_cal(self, avail: tuple) -> np.ndarray:
        Z = self._cal.copy()
        drop = [i for i in range(Z.shape[1]) if i not in avail]
        Z[:, drop] = np.nan
        return Z

    def _thr_vector(self, X: np.ndarray) -> np.ndarray:
        X2, groups = self._groups(X)
        t = np.zeros(len(X))
        for avail, idx in groups.items():
            t[idx] = self.threshold(avail)
        return t

    def predict(self, X) -> np.ndarray:
        X = np.atleast_2d(np.asarray(X, float))
        return (self.score(X) >= self._thr_vector(X)).astype(int)

    def confidence(self, X) -> np.ndarray:
        X = np.atleast_2d(np.asarray(X, float))
        return 1 / (1 + np.exp(-12 * (self.score(X) - self._thr_vector(X))))

    # ------------------------------------------------------------- explanation
    def explain(self, x) -> dict:
        x = np.asarray(x, float).reshape(1, -1)
        ok = ~np.isnan(x[0])
        S = np.where(ok, np.exp(-0.5 * ((np.nan_to_num(x[0]) - self.mu_) / (self.width * self.sd_)) ** 2), np.nan)
        share = np.where(ok, S, 0.0); share = share / share.sum() if share.sum() > 0 else share
        avail = self._avail(~ok)
        return {
            "sensors": SENSOR_NAMES,
            "membership": [None if np.isnan(v) else round(float(v), 4) for v in S],
            "weight": [round(float(1 / max(ok.sum(), 1)) if o else 0.0, 4) for o in ok],
            "contribution_pct": [round(float(100 * v), 1) for v in share],
            "humidity_pressure_consistency": round(float(
                np.clip(min(S[PRESSURE_IDX], 1) / max(S[PRESSURE_IDX], S[HUMIDITY_IDX], 1e-6), 0, 1)) if ok[PRESSURE_IDX] and ok[HUMIDITY_IDX] else 1.0, 4),
            "fused_score": round(float(np.nanmean(S)), 4),
            "isolation_forest_normality": round(float(np.clip((self._iforest(avail)[0].score_samples(x[:, list(avail)])[0] - self._iforest(avail)[1]) /
                                                              (self._iforest(avail)[2] - self._iforest(avail)[1]), 0, 1)), 4) if len(avail) >= 2 else 0.0,
            "final_score": round(float(self.score(x)[0]), 4),
            "threshold": round(float(self._thr_vector(x)[0]), 4),
            "failed_sensors": [SENSOR_NAMES[i] for i in range(len(ok)) if not ok[i]],
        }

    # -------------------------------------------------------------- evaluation
    def evaluate(self, X, y) -> dict:
        """Benchmark-only helper (labels are used here, never for fitting/calibration)."""
        from sklearn.metrics import roc_auc_score
        y = np.asarray(y); s = self.score(X); pred = self.predict(X)
        tp = int(((pred == 1) & (y == 1)).sum()); fn = int(((pred == 0) & (y == 1)).sum())
        tn = int(((pred == 0) & (y == 0)).sum()); fp = int(((pred == 1) & (y == 0)).sum())
        return {"sensitivity": tp / max(tp + fn, 1), "specificity": tn / max(tn + fp, 1),
                "accuracy": (tp + tn) / len(y), "auc_roc": float(roc_auc_score(y, s)), "tp": tp, "fn": fn, "tn": tn, "fp": fp,
                "threshold": float(self.threshold())}
