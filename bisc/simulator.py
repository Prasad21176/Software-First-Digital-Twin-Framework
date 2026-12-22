"""Layer 1 — Multi-sensor swallowing simulator (Objective 1).

Generates synthetic 5-sensor traces (accelerometer, gyroscope, temperature,
pressure, humidity) for genuine swallows and for sham/fraud events.

IMPORTANT
---------
Every number in ``SimParams`` is a *configurable assumption* taken from the
ranges quoted in the research plan (acceleration 5.0±0.8 g, temperature rise
~0.7 °C, oesophageal pressure peaks 400–600 Pa). Replace/calibrate them with
the values you extract from your cited papers (refs 1, 3, 4, 6) and record
the final values in your methodology. Detection accuracy measured on data from
this simulator is *simulation-validated only*, not clinical evidence.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import numpy as np

SENSOR_NAMES = ["accelerometer", "gyroscope", "temperature", "pressure", "humidity"]
FRAUD_KINDS = ["shake_dry", "drop", "warm_water_shake", "hand_hold", "finger_squeeze"]
ALL_KINDS = ["swallow"] + FRAUD_KINDS


@dataclass
class EventProfile:
    """(mean, sd) of the per-event feature values for one event kind."""
    accel_g: tuple
    gyro_dps: tuple
    temp_delta_c: tuple
    pressure_pa: tuple
    humidity_delta: tuple


@dataclass
class SimParams:
    fs: int = 100                 # sampling rate (Hz)
    duration_s: float = 3.0       # window length
    baseline_temp_c: float = 36.3
    baseline_humidity: float = 55.0
    gravity_g: float = 1.0
    profiles: dict = field(default_factory=lambda: {
        # genuine swallow — headline values from the research plan
        "swallow":          EventProfile((5.0, 0.8), (180, 60), (0.7, 0.2), (500, 75), (25, 8)),
        # sham events — ASSUMPTIONS with deliberate overlap with real swallows;
        # justify/calibrate these in your methodology (no single sensor should be perfect)
        "shake_dry":        EventProfile((7.0, 2.5), (400, 130), (0.05, 0.12), (60, 50), (1.5, 2.5)),
        "drop":             EventProfile((11.0, 3.5), (300, 160), (0.0, 0.10), (120, 80), (1.0, 2.0)),
        "warm_water_shake": EventProfile((4.6, 1.6), (290, 110), (0.8, 0.3), (160, 110), (27, 9)),
        "hand_hold":        EventProfile((1.6, 0.8), (50, 30), (0.5, 0.25), (60, 50), (9, 5)),
        "finger_squeeze":   EventProfile((2.0, 1.0), (80, 40), (0.45, 0.25), (380, 130), (10, 6)),
    })
    fraud_mix: dict = field(default_factory=lambda: {
        "shake_dry": 0.20, "drop": 0.10, "warm_water_shake": 0.30,
        "hand_hold": 0.15, "finger_squeeze": 0.25})
    noise: dict = field(default_factory=lambda: {
        "accel": 0.15, "gyro": 8.0, "temp": 0.02, "pressure": 6.0, "humidity": 0.6})


class SwallowingSimulator:
    def __init__(self, seed: int | None = None, params: SimParams | None = None):
        self.p = params or SimParams()
        self.rng = np.random.default_rng(seed)
        self.n = int(self.p.fs * self.p.duration_s)
        self.t = np.arange(self.n) / self.p.fs

    # ------------------------------------------------------------------ raw
    def _pulse(self, t0: float, width: float) -> np.ndarray:
        return np.exp(-0.5 * ((self.t - t0) / width) ** 2)

    def _step(self, t0: float, tau: float) -> np.ndarray:
        return 1.0 / (1.0 + np.exp(-(self.t - t0) / tau))

    def _draw(self, mean_sd: tuple, lo: float | None = None, hi: float | None = None) -> float:
        v = self.rng.normal(*mean_sd)
        if lo is not None or hi is not None:
            v = float(np.clip(v, lo, hi))
        return float(v)

    def generate_event(self, kind: str = "swallow") -> dict:
        """Return one event: raw traces + label (1 = genuine swallow, 0 = sham)."""
        if kind not in self.p.profiles:
            raise ValueError(f"unknown event kind: {kind}")
        pr, rng, p = self.p.profiles[kind], self.rng, self.p
        t0 = float(rng.uniform(0.8, 1.6))

        accel_peak = max(0.2, self._draw(pr.accel_g))
        gyro_peak = max(1.0, self._draw(pr.gyro_dps))
        temp_d = self._draw(pr.temp_delta_c)
        pres_pk = max(0.0, self._draw(pr.pressure_pa))
        if kind == 'swallow':
            pres_pk = max(pres_pk, 150.0)   # a genuine swallow always produces a measurable squeeze
        hum_d = max(0.0, self._draw(pr.humidity_delta))

        # accelerometer: gravity + burst along a random direction
        u = rng.normal(size=3); u /= np.linalg.norm(u)
        burst = self._pulse(t0, 0.12)[:, None] * u[None, :] * accel_peak
        accel = burst + np.array([0, 0, p.gravity_g]) + rng.normal(0, p.noise["accel"], (self.n, 3))
        # gyroscope: burst around random axis
        w = rng.normal(size=3); w /= np.linalg.norm(w)
        gyro = self._pulse(t0 + 0.05, 0.15)[:, None] * w[None, :] * gyro_peak + rng.normal(0, p.noise["gyro"], (self.n, 3))
        # temperature / humidity: slow steps (humidity lags a little)
        temp = p.baseline_temp_c + temp_d * self._step(t0, 0.25) + rng.normal(0, p.noise["temp"], self.n)
        hum = p.baseline_humidity + hum_d * self._step(t0 + 0.1, 0.20) + rng.normal(0, p.noise["humidity"], self.n)
        # pressure: squeeze pulse right after contact (genuine) or small artefacts (sham)
        pres = pres_pk * self._pulse(t0 + 0.30, 0.18) + rng.normal(0, p.noise["pressure"], self.n)

        return {
            "kind": kind,
            "label": 1 if kind == "swallow" else 0,
            "t": self.t.copy(),
            "accel": accel, "gyro": gyro, "temp": temp, "pressure": pres, "humidity": hum,
        }

    # ------------------------------------------------------------- features
    @staticmethod
    def features(ev: dict) -> np.ndarray:
        """Five features, one per sensor: [accel_peak_g, gyro_peak_dps,
        temp_delta_c, pressure_peak_pa, humidity_delta]."""
        n = len(ev["t"]); k = max(5, n // 6)
        acc = np.linalg.norm(ev["accel"] - np.median(ev["accel"], axis=0), axis=1)  # gravity removed
        accel_peak = float(np.max(acc))
        gyro_peak = float(np.max(np.linalg.norm(ev["gyro"], axis=1)))
        temp_d = float(np.mean(ev["temp"][-k:]) - np.mean(ev["temp"][:k]))
        pres_pk = float(np.max(ev["pressure"]) - np.median(ev["pressure"]))
        hum_d = float(np.mean(ev["humidity"][-k:]) - np.mean(ev["humidity"][:k]))
        return np.array([accel_peak, gyro_peak, temp_d, pres_pk, hum_d])

    # -------------------------------------------------------------- dataset
    def sample_fraud_kind(self) -> str:
        kinds = list(self.p.fraud_mix); probs = np.array(list(self.p.fraud_mix.values()))
        return str(self.rng.choice(kinds, p=probs / probs.sum()))

    def generate_dataset(self, n_normal: int = 5000, n_fraud: int = 1000):
        """Return X (n,5), y (n,), kinds (n,). y=1 genuine swallow, y=0 sham."""
        X, y, kinds = [], [], []
        for _ in range(n_normal):
            ev = self.generate_event("swallow"); X.append(self.features(ev)); y.append(1); kinds.append("swallow")
        for _ in range(n_fraud):
            k = self.sample_fraud_kind(); ev = self.generate_event(k)
            X.append(self.features(ev)); y.append(0); kinds.append(k)
        X, y, kinds = np.array(X), np.array(y), np.array(kinds)
        idx = self.rng.permutation(len(y))
        return X[idx], y[idx], kinds[idx]
