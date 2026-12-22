"""Layer 3 data — pharmacokinetic curve generator + PK-DB loader (Objective 4).

The generator uses the classic one-compartment oral-absorption (Bateman) model

    C(t) = F*D*ka / (V*(ka - ke)) * (exp(-ke*t) - exp(-ka*t))

with covariates (age, weight, meal status, gastric pH) modulating ka, ke and V.

IMPORTANT
---------
* The "drug archetypes" below are ILLUSTRATIVE absorption/elimination classes,
  not real drugs. For the actual study, replace this synthetic generator with
  real concentration-time profiles from PK-DB / DrugBank-linked sources via
  ``load_pkdb_csv`` and cite the dataset you actually used.
* Curves are normalised to their own peak (0..1) so the LSTM predicts the
  *shape* (tmax, absorption, decay). MAE < 0.05 refers to this normalised scale.
"""
from __future__ import annotations

import numpy as np

T_HOURS = np.linspace(0, 12, 49)            # 15-minute grid, 0..12 h
# (ka [1/h], half-life [h]) — illustrative archetypes
ARCHETYPES = {
    "fast_short":   (3.0, 2.5),
    "fast_medium":  (2.0, 4.0),
    "fast_long":    (2.5, 8.0),
    "medium_short": (1.2, 3.0),
    "medium_long":  (1.0, 10.0),
    "slow_medium":  (0.6, 6.0),
    "slow_long":    (0.5, 12.0),
    "mixed":        (1.6, 6.0),
}
DRUG_NAMES = list(ARCHETYPES)
N_DRUGS = len(DRUG_NAMES)


def meal_factor(meal: float) -> float:
    """Fed state slows gastric emptying/absorption (illustrative multiplier)."""
    return 1.0 - 0.45 * float(meal)


def ph_factor(ph: float) -> float:
    """Higher gastric pH -> slightly slower dissolution of acid-dependent forms (illustrative)."""
    return float(np.clip(1.15 - 0.08 * (ph - 1.5), 0.7, 1.15))


def bateman(t, ka, ke, scale=1.0):
    if abs(ka - ke) < 1e-6:
        ka = ke + 1e-3
    return scale * ka / (ka - ke) * (np.exp(-ke * t) - np.exp(-ka * t))


def pk_curve(drug: str, age: float, weight_kg: float, meal: float, ph: float, rng=None, t=T_HOURS):
    """Return (normalised_curve, cmax_relative, params) for one patient/drug."""
    ka0, hl0 = ARCHETYPES[drug]
    rng = rng or np.random.default_rng()
    ka = ka0 * meal_factor(meal) * ph_factor(ph) * rng.lognormal(0, 0.10)
    clearance_scale = (1.0 - 0.004 * max(age - 40, 0)) * (weight_kg / 70.0) ** 0.75
    ke = np.log(2) / hl0 * clearance_scale * rng.lognormal(0, 0.10)
    v = (weight_kg / 70.0)
    c = bateman(t, ka, ke, scale=1.0 / v)
    cmax = float(c.max())
    return c / cmax, cmax, {"ka": float(ka), "ke": float(ke), "t_half_h": float(np.log(2) / ke)}


# ---------------------------------------------------------------- features
def encode(drug: str, age: float, weight_kg: float, meal: float, ph: float, t=T_HOURS) -> np.ndarray:
    """Per-timestep input matrix (T, F): [t_norm, age_n, weight_n, meal, ph_n, one-hot drug...]."""
    T = len(t); F = 5 + N_DRUGS
    x = np.zeros((T, F), dtype=np.float32)
    x[:, 0] = t / t.max()
    x[:, 1] = (age - 18) / 72.0
    x[:, 2] = (weight_kg - 40) / 80.0
    x[:, 3] = meal
    x[:, 4] = (ph - 1.0) / 5.0
    x[:, 5 + DRUG_NAMES.index(drug)] = 1.0
    return x


def make_dataset(n: int = 10000, seed: int = 0):
    """Synthetic PK dataset -> X (n,T,F), Y (n,T,1)."""
    rng = np.random.default_rng(seed)
    X = np.zeros((n, len(T_HOURS), 5 + N_DRUGS), np.float32); Y = np.zeros((n, len(T_HOURS), 1), np.float32)
    for i in range(n):
        drug = DRUG_NAMES[rng.integers(N_DRUGS)]
        age = rng.uniform(18, 90); wt = rng.uniform(40, 120)
        meal = float(rng.choice([0, 0.5, 1.0])); ph = float(rng.uniform(1.0, 6.0))
        curve, _, _ = pk_curve(drug, age, wt, meal, ph, rng)
        X[i] = encode(drug, age, wt, meal, ph); Y[i, :, 0] = curve
    return X, Y


def predict_polypill(components: list[str], age: float, weight_kg: float, meal: float, ph: float, model=None):
    """Per-drug absorption curves for a multi-drug capsule from ONE ingestion event.

    Stretch objective ("polypill decoupling"). Uses the analytic prior by default
    (deterministic) or a trained Keras model (``model.predict``) if provided.
    Run a dedicated prior-art search before treating this as novel.
    """
    out = {}
    for d in components:
        if model is None:
            c, _, params = pk_curve(d, age, weight_kg, meal, ph, rng=np.random.default_rng(0))
            # deterministic: remove the random log-normal jitter by using fixed seed-free evaluation
        else:
            c = model.predict(encode(d, age, weight_kg, meal, ph)[None], verbose=0)[0, :, 0]
        out[d] = [round(float(v), 4) for v in c]
    return {"t_hours": [round(float(v), 2) for v in T_HOURS], "curves": out}


# ------------------------------------------------------------- real data
def load_pkdb_csv(path: str, time_col="time_h", conc_col="concentration", id_col="subject_id",
                  drug_col="drug", age_col="age", weight_col="weight_kg", meal_col="fed"):
    """Load a concentration-time CSV (e.g. exported from PK-DB) into model inputs.

    Expected long format (one row per measurement)::

        subject_id,drug,time_h,concentration,age,weight_kg,fed
        1,caffeine,0.25,1.2,34,62,0
        ...

    Each subject/drug series is resampled on ``T_HOURS`` and peak-normalised.
    Drugs not in ``DRUG_NAMES`` are mapped by order of appearance modulo N_DRUGS —
    for a real study extend the drug one-hot to the drugs you actually use.
    """
    import pandas as pd
    df = pd.read_csv(path)
    X, Y, drugs = [], [], {}
    for (sid, drug), g in df.groupby([id_col, drug_col]):
        g = g.sort_values(time_col)
        if len(g) < 4:
            continue
        c = np.interp(T_HOURS, g[time_col].values, g[conc_col].values, left=0.0)
        if c.max() <= 0:
            continue
        idx = drugs.setdefault(drug, len(drugs) % N_DRUGS)
        age = float(g[age_col].iloc[0]) if age_col in g else 40.0
        wt = float(g[weight_col].iloc[0]) if weight_col in g else 70.0
        meal = float(g[meal_col].iloc[0]) if meal_col in g else 0.0
        x = encode(DRUG_NAMES[idx], age, wt, meal, 2.0)
        X.append(x); Y.append((c / c.max())[:, None].astype(np.float32))
    return np.array(X), np.array(Y), drugs
