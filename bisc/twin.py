"""Layer 2 — Three-level GI-transit digital twin (Objective 3, H1).

Level 1  logic validation   : detector vs simulator  (``level1_logic_check``)
Level 2  physics-based motion: capsule position along oesophagus -> stomach ->
                               small intestine -> colon with peristaltic kinematics
Level 3  virtual chip        : battery drain + BLE link in 10 ms steps, *driven by
                               Level 2* (tissue depth -> path loss -> RSSI -> packet
                               loss -> retries -> energy).  This Level2->Level3 link
                               is the coupling mechanism to document carefully.

Every constant in ``TwinParams`` is an ASSUMPTION to be replaced by values
extracted from motility studies and the cited peristalsis model (ref. 6).
"""
from __future__ import annotations

from dataclasses import dataclass, field
import numpy as np

SEGMENTS = ["oesophagus", "stomach", "small_intestine", "colon"]
GDF = {"fasted": 1.0, "light_meal": 1.8, "high_fat_meal": 3.0}   # Gastric Delay Factor (assumption)


@dataclass
class TwinParams:
    length_cm: dict = field(default_factory=lambda: {"oesophagus": 25, "stomach": 20, "small_intestine": 600, "colon": 150})
    # median transit time per segment at GDF=1 (hours) — assumptions
    median_transit_h: dict = field(default_factory=lambda: {"oesophagus": 0.0025, "stomach": 1.0, "small_intestine": 3.0, "colon": 20.0})
    sigma_log: dict = field(default_factory=lambda: {"oesophagus": 0.2, "stomach": 0.35, "small_intestine": 0.25, "colon": 0.3})
    contractions_per_min: dict = field(default_factory=lambda: {"oesophagus": 6, "stomach": 3, "small_intestine": 10, "colon": 2})
    wave_amplitude: dict = field(default_factory=lambda: {"oesophagus": 0.8, "stomach": 0.6, "small_intestine": 0.5, "colon": 0.4})  # velocity modulation (<=1)
    ph: dict = field(default_factory=lambda: {"oesophagus": 6.5, "stomach_fasted": 1.8, "stomach_fed": 4.5, "small_intestine": 6.5, "colon": 6.8})
    pressure_peak_pa: dict = field(default_factory=lambda: {"oesophagus": 500, "stomach": 300, "small_intestine": 200, "colon": 150})
    depth_cm: dict = field(default_factory=lambda: {"oesophagus": 5, "stomach": 8, "small_intestine": 10, "colon": 12})
    # virtual chip (Level 3)
    battery_mah: float = 1.5
    i_sleep_ua: float = 2.0
    i_sense_ua: float = 150.0
    i_tx_ma: float = 8.0
    tx_ms: float = 3.0
    packet_interval_s: float = 1.0
    tx_power_dbm: float = -8.0
    pl_1m_db: float = 40.0
    pl_exp: float = 2.0
    antenna_loss_db: float = 24.0        # small in-body antenna inefficiency (assumption)
    body_atten_db_per_cm: float = 2.6
    shadow_sigma_db: float = 4.0
    sensitivity_dbm: float = -95.0
    max_retries: int = 3


class DigitalTwin:
    def __init__(self, params: TwinParams | None = None, seed: int | None = None):
        self.p = params or TwinParams()
        self.rng = np.random.default_rng(seed)

    # ------------------------------------------------------------- Level 2
    def level2(self, meal: str = "fasted", horizon_h: float = 8.0, dt_s: float = 10.0) -> dict:
        p, rng = self.p, self.rng
        gdf = GDF[meal]
        n = int(horizon_h * 3600 / dt_s) + 1
        t = np.arange(n) * dt_s
        pos = np.zeros(n); seg_idx = np.zeros(n, int); pres = np.zeros(n); ph = np.zeros(n)
        start_cm = 0.0; t_cursor = 0.0
        segments_log = []
        for si, seg in enumerate(SEGMENTS):
            med = p.median_transit_h[seg] * (gdf if seg == "stomach" else 1.0)
            T = float(rng.lognormal(np.log(med), p.sigma_log[seg])) * 3600.0     # seconds in segment
            L = p.length_cm[seg]
            k = max(1, int(round(T / 60.0 * p.contractions_per_min[seg])))        # integer wave count
            A = p.wave_amplitude[seg]
            m = (t >= t_cursor) & (t < t_cursor + T)
            tau = (t[m] - t_cursor) / T
            prog = tau + (A / (2 * np.pi * k)) * (1 - np.cos(2 * np.pi * k * tau))  # monotone, ends at 1
            pos[m] = start_cm + L * np.clip(prog, 0, 1)
            seg_idx[m] = si
            wave = 0.5 * (1 + np.sin(2 * np.pi * k * tau))
            pres[m] = p.pressure_peak_pa[seg] * wave + rng.normal(0, 8, m.sum())
            if seg == "stomach":
                base = p.ph["stomach_fed"] if meal != "fasted" else p.ph["stomach_fasted"]
                ph[m] = base + (p.ph["small_intestine"] - base) * 0.3 * tau  # drifts as chyme empties
            else:
                ph[m] = p.ph[seg]
            segments_log.append({"segment": seg, "enter_h": round(t_cursor / 3600, 3), "leave_h": round((t_cursor + T) / 3600, 3)})
            start_cm += L; t_cursor += T
            if t_cursor >= t[-1]:
                break
        last = np.where(t >= t_cursor)[0]
        if len(last):
            pos[last] = start_cm; seg_idx[last] = min(len(SEGMENTS) - 1, si)
        temp = 37.0 + rng.normal(0, 0.05, n)
        return {"t_s": t, "position_cm": pos, "segment_index": seg_idx, "pressure_pa": pres, "ph": ph,
                "temperature_c": temp, "segments": segments_log, "meal": meal, "gdf": gdf}

    # ------------------------------------------------------------- Level 3
    def level3(self, depth_cm: float, duration_s: float = 30.0, dt_ms: float = 10.0) -> dict:
        """Virtual BISC in 10 ms steps at a given tissue depth (from Level 2)."""
        p, rng = self.p, self.rng
        n = int(duration_s * 1000 / dt_ms)
        step_s = dt_ms / 1000.0
        pl_db = p.pl_1m_db + p.antenna_loss_db + 10 * p.pl_exp * np.log10(max(depth_cm / 100.0, 0.05) + 1.0) + p.body_atten_db_per_cm * depth_cm
        pkt_every = int(p.packet_interval_s / step_s)
        used_uah = 0.0; sent = lost = consecutive_fail = 0
        battery = np.zeros(n); rssi_log = []; state = np.zeros(n, int)   # 0 sleep/adv, 1 connected, 2 reconnecting
        connected = True; reconnect_left = 0
        for i in range(n):
            ua = p.i_sleep_ua + p.i_sense_ua * 0.1          # duty-cycled sensing
            if reconnect_left > 0:
                reconnect_left -= 1; state[i] = 2; ua += 400.0
            elif i % pkt_every == 0:
                attempts = 0; ok = False
                while attempts <= p.max_retries and not ok:
                    attempts += 1
                    rssi = p.tx_power_dbm - pl_db + rng.normal(0, p.shadow_sigma_db)
                    rssi_log.append(rssi)
                    ok = rng.random() < 1 / (1 + np.exp(-(rssi - p.sensitivity_dbm) / 2.5))
                    ua += p.i_tx_ma * 1000 * (p.tx_ms / dt_ms)      # energy of this tx burst in this step
                sent += 1
                if ok:
                    consecutive_fail = 0
                else:
                    lost += 1; consecutive_fail += 1
                    if consecutive_fail >= 5:
                        reconnect_left = int(2.0 / step_s); consecutive_fail = 0
                state[i] = 1 if ok else 0
            else:
                state[i] = state[i - 1] if i else 1
            used_uah += ua * step_s / 3600.0
            battery[i] = max(0.0, 100.0 * (1 - used_uah / (p.battery_mah * 1000)))
        rate_uah_h = used_uah / (duration_s / 3600.0)
        return {
            "depth_cm": depth_cm, "path_loss_db": float(pl_db),
            "packet_loss_rate": lost / max(sent, 1), "packets_sent": sent,
            "mean_rssi_dbm": float(np.mean(rssi_log)) if rssi_log else None,
            "battery_used_uah": used_uah, "battery_pct_end": float(battery[-1]),
            "projected_life_h": float(p.battery_mah * 1000 / rate_uah_h) if rate_uah_h > 0 else None,
            "battery_pct_series": battery[::100], "state_series": state[::100],
        }

    # ------------------------------------------------------------ coupling
    def run(self, meal: str = "fasted", horizon_h: float = 8.0) -> dict:
        """Run Level 2, then evaluate Level 3 at the mid-point of each visited segment."""
        l2 = self.level2(meal, horizon_h)
        ble = []
        for s in l2["segments"]:
            mid = 0.5 * (s["enter_h"] + min(s["leave_h"], horizon_h))
            depth = self.p.depth_cm[s["segment"]]
            r = self.level3(depth, duration_s=20.0)
            ble.append({"segment": s["segment"], "at_h": round(mid, 3), "depth_cm": depth,
                        "path_loss_db": round(r["path_loss_db"], 1), "mean_rssi_dbm": round(r["mean_rssi_dbm"], 1) if r["mean_rssi_dbm"] else None,
                        "packet_loss_rate": round(r["packet_loss_rate"], 3),
                        "projected_life_h": round(r["projected_life_h"], 1) if r["projected_life_h"] else None})
        return {"level2": l2, "level3_by_segment": ble}


# ------------------------------------------------------------- validation
def level1_logic_check(detector, simulator, n_normal: int = 2000, n_fraud: int = 400) -> dict:
    """Level 1: logic validation of detector against freshly simulated events."""
    X, y, _ = simulator.generate_dataset(n_normal, n_fraud)
    return detector.evaluate(X, y)


def h1_fidelity(simulator, reference: dict | None = None, n: int = 1000) -> dict:
    """Mean absolute deviation (%) of simulated swallow features vs reference means.

    WARNING: with the default reference (the same numbers used to parameterise the
    simulator) this check is circular. For H1, pass an INDEPENDENT reference table
    extracted from different published in-vivo studies.
    """
    ref = reference or {"accel_g": 5.0, "temp_delta_c": 0.7, "pressure_pa": 500.0}
    feats = np.array([simulator.features(simulator.generate_event("swallow")) for _ in range(n)])
    sim = {"accel_g": feats[:, 0].mean(), "temp_delta_c": feats[:, 2].mean(), "pressure_pa": feats[:, 3].mean()}
    return {k: round(abs(sim[k] - v) / v * 100, 2) for k, v in ref.items()}
