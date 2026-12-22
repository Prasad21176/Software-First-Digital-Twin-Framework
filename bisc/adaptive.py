"""Self-calibrating wrapper: bounded, gated drift compensation (calibration drift is a documented
failure mode of ingestible sensors).

Sensor drift is modelled physically: MEMS/piezo sensors (accelerometer, gyroscope, pressure) drift
in GAIN; thermistor/humidity sensors drift in OFFSET.  The wrapper estimates one gain or offset per
sensor from events the detector itself accepted, and divides/subtracts it before scoring.

Safety mechanisms (each one is switchable so the evidence scripts can ablate it):
  * gating  — OPTIONAL (off by default): an event may update the baseline only if every available sensor is
              individually plausible. The evidence scripts show it does NOT help against the tested attacker;
  * alert   — when any compensation reaches 80 % of its bound the device raises a service alert and (with
              freeze_on_alert) stops adapting until a supervised ``reset()``;
  * bounds  — gains are limited to [0.75, 1.33], offsets to +-2 genuine SDs (configurable); adaptation cannot run away;
  * slew    — each micro-batch can move a gain by <= 0.02 and an offset by <= 0.25 SD.
"""
from __future__ import annotations

import numpy as np

GAIN_IDX = (0, 1, 3)      # accelerometer, gyroscope, pressure
OFFSET_IDX = (2, 4)       # temperature, humidity


class SelfCalibratingDetector:
    def __init__(self, base, lam: float = 0.15, gated: bool = False, bounded: bool = True, gate: float = 0.15, min_batch: int = 3,
                 gain_bounds=(0.75, 1.33), offset_bound_sd: float = 2.0, freeze_on_alert: bool = False, alert_fraction: float = 0.8):
        self.base, self.lam, self.gated, self.bounded, self.gate, self.min_batch = base, lam, gated, bounded, gate, min_batch
        self.gain_bounds, self.offset_bound_sd = gain_bounds, offset_bound_sd
        self.freeze_on_alert, self.alert_fraction = freeze_on_alert, alert_fraction
        self.reset()

    def reset(self):
        """Re-anchor the device (e.g. after a pharmacist-supervised recalibration)."""
        self.gain = np.ones(5); self.offset = np.zeros(5); self.updates = 0

    # ------------------------------------------------------------------- alert
    def alert_reasons(self) -> list:
        """Sensors whose compensation is close to its bound — drift this large is either a failing
        sensor or an attempt to steer the baseline, so the device should be serviced/re-anchored."""
        out = []
        lo, hi = self.gain_bounds
        for i in GAIN_IDX:
            if self.gain[i] <= 1 - self.alert_fraction * (1 - lo) or self.gain[i] >= 1 + self.alert_fraction * (hi - 1):
                out.append(f"gain[{i}]={self.gain[i]:.3f}")
        sd0 = self.base.sd_
        for i in OFFSET_IDX:
            if abs(self.offset[i]) >= self.alert_fraction * self.offset_bound_sd * sd0[i]:
                out.append(f"offset[{i}]={self.offset[i]:.3f}")
        return out

    @property
    def alert(self) -> bool:
        return len(self.alert_reasons()) > 0

    # ---------------------------------------------------------------- transform
    def compensate(self, X) -> np.ndarray:
        X = np.atleast_2d(np.asarray(X, float)).copy()
        for i in GAIN_IDX: X[:, i] = X[:, i] / self.gain[i]
        for i in OFFSET_IDX: X[:, i] = X[:, i] - self.offset[i]
        return X

    def score(self, X) -> np.ndarray:
        return self.base.score(self.compensate(X))

    def predict(self, X) -> np.ndarray:
        return self.base.predict(self.compensate(X))

    # ---------------------------------------------------------------- learning
    def process(self, X, update: bool = True) -> np.ndarray:
        """Decide on a micro-batch of raw events, then (optionally) adapt. Returns accept flags."""
        X = np.atleast_2d(np.asarray(X, float))
        Xc = self.compensate(X)
        acc = self.base.predict(Xc).astype(bool)
        if update and not (self.freeze_on_alert and self.alert):
            use = acc.copy()
            if self.gated:
                mem = np.exp(-0.5 * ((Xc - self.base.mu_) / (self.base.width * self.base.sd_)) ** 2)
                use &= np.all(np.where(np.isnan(Xc), 1.0, mem) >= self.gate, axis=1)
            if use.sum() >= self.min_batch:
                m = np.nanmean(X[use], axis=0); mu0, sd0 = self.base.mu_, self.base.sd_
                for i in GAIN_IDX:
                    step = self.lam * (m[i] / mu0[i] - self.gain[i])
                    step = np.clip(step, -0.02, 0.02) if self.bounded else step
                    self.gain[i] = np.clip(self.gain[i] + step, *self.gain_bounds) if self.bounded else self.gain[i] + step
                for i in OFFSET_IDX:
                    step = self.lam * ((m[i] - mu0[i]) - self.offset[i])
                    step = np.clip(step, -0.25 * sd0[i], 0.25 * sd0[i]) if self.bounded else step
                    self.offset[i] = np.clip(self.offset[i] + step, -self.offset_bound_sd * sd0[i], self.offset_bound_sd * sd0[i]) if self.bounded else self.offset[i] + step
                self.updates += 1
        return acc

    def state(self) -> dict:
        return {"gain": [round(float(g), 4) for g in self.gain], "offset": [round(float(o), 4) for o in self.offset],
                "updates": self.updates, "alert": self.alert, "alert_reasons": self.alert_reasons(), "frozen": bool(self.freeze_on_alert and self.alert)}
