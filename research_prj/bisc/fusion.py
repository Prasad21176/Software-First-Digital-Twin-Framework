"""Layer 1/2 — Multi-sensor fusion detector (Objective 2, hypothesis H2).

Pipeline
--------
1. Per-sensor *membership score* s_i in [0,1]: how closely feature i matches the
   reference genuine-swallow distribution (Gaussian membership).
2. Weighted fusion: weights w_i from a Fisher-style discriminability measure,
   so the weighting is explainable and re-computable. Missing/failed sensors
   (NaN) are dropped and the remaining weights re-normalised -> graceful
   degradation (risk-mitigation row of the research plan).
3. Cross-sensor consistency: a humidity rise *without* a matching pressure
   squeeze is the signature of a warm-water/shaking sham event -> the fused
   score is attenuated.
4. Isolation Forest trained on genuine swallows only -> normality score.
5. Final confidence = alpha * fused + (1-alpha) * isolation-forest normality.
   The decision threshold is chosen on validation data to reach a target
   specificity (default 0.93, as in H2).

This is a transparent *baseline* implementation. The specific weighting and
consistency formulas are the part of your work that you must design, justify
and document yourself (and compare against single-sensor and IF-only baselines).
"""
from __future__ import annotations

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import roc_auc_score

from .simulator import SENSOR_NAMES

PRESSURE_IDX, HUMIDITY_IDX = 3, 4


class MultiSensorFusionDetector:
    def __init__(self, alpha: float = 0.6, target_specificity: float = 0.93,
                 width: float = 2.5, coupling_gamma: float = 1.0, seed: int = 0,
                 weighting: str = "fisher", reweight: bool = True):
        self.alpha = alpha
        self.target_specificity = target_specificity
        self.width = width                  # membership width in genuine-swallow SDs
        self.coupling_gamma = coupling_gamma
        self.seed = seed
        self.weighting = weighting          # 'fisher' (learned) | 'equal'   (ablation switch)
        self.reweight = reweight            # True: drop failed sensors & renormalise | False: failed sensor counts as 0
        self.mu_ = self.sd_ = self.weights_ = None
        self.iforest_ = None
        self.if_lo_ = self.if_hi_ = None
        self.threshold_ = 0.5

    # ------------------------------------------------------------ internals
    def _membership(self, X: np.ndarray) -> np.ndarray:
        z = (X - self.mu_) / (self.width * self.sd_)
        return np.exp(-0.5 * z ** 2)        # NaN stays NaN

    def _fuse(self, S: np.ndarray, w: np.ndarray | None = None) -> np.ndarray:
        w = self.weights_ if w is None else w
        if not self.reweight:
            S = np.where(np.isnan(S), 0.0, S)
        ok = ~np.isnan(S)
        num = np.nansum(S * w, axis=1)
        den = np.sum(ok * w, axis=1)
        fused = np.where(den > 0, num / np.where(den > 0, den, 1), 0.0)
        # cross-sensor consistency (humidity <-> pressure)
        sp, sh = S[:, PRESSURE_IDX], S[:, HUMIDITY_IDX]
        both = ~np.isnan(sp) & ~np.isnan(sh)
        coupling = np.ones(len(S))
        coupling[both] = np.minimum(sp[both], 1.0) / np.maximum(np.maximum(sp[both], sh[both]), 1e-6)
        coupling = np.clip(coupling, 0, 1) ** self.coupling_gamma
        return fused * (0.4 + 0.6 * coupling), coupling

    def _if_norm(self, X: np.ndarray) -> np.ndarray:
        Xf = np.where(np.isnan(X), self.mu_, X)      # impute failed sensors with genuine mean
        raw = self.iforest_.score_samples(Xf)
        return np.clip((raw - self.if_lo_) / (self.if_hi_ - self.if_lo_), 0, 1)

    # ------------------------------------------------------------------ API
    def fit(self, X: np.ndarray, y: np.ndarray, X_val=None, y_val=None):
        X, y = np.asarray(X, float), np.asarray(y)
        pos, neg = X[y == 1], X[y == 0]
        self.mu_, self.sd_ = pos.mean(0), pos.std(0) + 1e-9
        Sp, Sn = self._membership(pos), self._membership(neg)
        d = (Sp.mean(0) - Sn.mean(0)) ** 2 / (Sp.var(0) + Sn.var(0) + 1e-9)
        self.weights_ = np.full(len(d), 1.0 / len(d)) if self.weighting == "equal" else d / d.sum()
        self.iforest_ = IsolationForest(n_estimators=200, random_state=self.seed).fit(pos)
        sc = self.iforest_.score_samples(pos)
        self.if_lo_, self.if_hi_ = np.percentile(sc, 1), np.percentile(sc, 99)
        Xv, yv = (X, y) if X_val is None else (np.asarray(X_val, float), np.asarray(y_val))
        self._choose_threshold(Xv, yv)
        return self

    def score(self, X: np.ndarray) -> np.ndarray:
        X = np.atleast_2d(np.asarray(X, float))
        fused, _ = self._fuse(self._membership(X))
        return self.alpha * fused + (1 - self.alpha) * self._if_norm(X)

    def _choose_threshold(self, X, y):
        s = self.score(X)
        neg = np.sort(s[y == 0])
        # smallest threshold that keeps specificity >= target
        k = int(np.ceil(self.target_specificity * len(neg))) - 1
        self.threshold_ = float(neg[min(max(k, 0), len(neg) - 1)]) + 1e-9

    def predict(self, X) -> np.ndarray:
        return (self.score(X) >= self.threshold_).astype(int)

    def confidence(self, X) -> np.ndarray:
        """Map score to a 0..1 'genuine' confidence centred on the threshold."""
        s = self.score(X)
        return 1 / (1 + np.exp(-12 * (s - self.threshold_)))

    def explain(self, x) -> dict:
        """Per-sensor contribution to the fused score (feeds the XAI panel)."""
        x = np.asarray(x, float).reshape(1, -1)
        S = self._membership(x)[0]
        ok = ~np.isnan(S)
        w = np.where(ok, self.weights_, 0.0); w = w / w.sum() if w.sum() > 0 else w
        contrib = np.where(ok, w * S, 0.0)
        fused, coupling = self._fuse(self._membership(x))
        total = contrib.sum() or 1.0
        return {
            "sensors": SENSOR_NAMES,
            "membership": [None if np.isnan(v) else round(float(v), 4) for v in S],
            "weight": [round(float(v), 4) for v in w],
            "contribution_pct": [round(float(100 * c / total), 1) for c in contrib],
            "humidity_pressure_consistency": round(float(coupling[0]), 4),
            "fused_score": round(float(fused[0]), 4),
            "isolation_forest_normality": round(float(self._if_norm(x)[0]), 4),
            "final_score": round(float(self.score(x)[0]), 4),
            "threshold": round(self.threshold_, 4),
            "failed_sensors": [SENSOR_NAMES[i] for i in range(len(S)) if not ok[i]],
        }

    # ------------------------------------------------------------ evaluation
    def evaluate(self, X, y) -> dict:
        y = np.asarray(y); s = self.score(X); pred = (s >= self.threshold_).astype(int)
        tp = int(((pred == 1) & (y == 1)).sum()); fn = int(((pred == 0) & (y == 1)).sum())
        tn = int(((pred == 0) & (y == 0)).sum()); fp = int(((pred == 1) & (y == 0)).sum())
        return {
            "sensitivity": tp / max(tp + fn, 1), "specificity": tn / max(tn + fp, 1),
            "accuracy": (tp + tn) / len(y), "auc_roc": float(roc_auc_score(y, s)),
            "tp": tp, "fn": fn, "tn": tn, "fp": fp, "threshold": self.threshold_,
        }


def single_sensor_auc(X, y) -> dict:
    """AUC of each sensor on its own — compare against the fused model for H2."""
    X = np.asarray(X, float); y = np.asarray(y)
    pos = X[y == 1]; mu, sd = pos.mean(0), pos.std(0) + 1e-9
    out = {}
    for i, name in enumerate(SENSOR_NAMES):
        s = np.exp(-0.5 * ((X[:, i] - mu[i]) / (2.5 * sd[i])) ** 2)
        out[name] = float(roc_auc_score(y, s))
    return out


def isolation_forest_only(X_train, y_train, X_test, y_test, seed: int = 0) -> dict:
    """Baseline: Isolation Forest alone on the 5 features."""
    X_train, y_train = np.asarray(X_train, float), np.asarray(y_train)
    f = IsolationForest(n_estimators=200, random_state=seed).fit(X_train[y_train == 1])
    return {"auc_roc": float(roc_auc_score(y_test, f.score_samples(X_test)))}
