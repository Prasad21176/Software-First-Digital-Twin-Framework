"""Ablation study — the evidence for 'technical effect' (patent) and for hypothesis H2.

Runs the fusion detector with each inventive ingredient switched off, over several random
seeds, on clean data and with the humidity sensor failed. Writes models/ablation.csv and
models/ablation.md (mean ± sd).   python scripts/ablation.py --seeds 5
All numbers are simulator-based; say so wherever you quote them.
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import pandas as pd

from bisc.simulator import SwallowingSimulator
from bisc.fusion import MultiSensorFusionDetector, single_sensor_auc

ap = argparse.ArgumentParser(); ap.add_argument("--seeds", type=int, default=5)
ap.add_argument("--normal", type=int, default=6000); ap.add_argument("--fraud", type=int, default=1200)
a = ap.parse_args()

VARIANTS = {
    "FULL (fused + coupling + IF + learned weights + re-weighting)": dict(),
    "no humidity-pressure coupling": dict(coupling_gamma=0.0),
    "no Isolation Forest (fusion only)": dict(alpha=1.0),
    "Isolation Forest only": dict(alpha=0.0),
    "equal weights (no learned weights)": dict(weighting="equal"),
    "no re-weighting when a sensor fails": dict(reweight=False),
}
rows = []
for seed in range(a.seeds):
    X, y, _ = SwallowingSimulator(seed=100 + seed).generate_dataset(a.normal, a.fraud)
    n = len(y); i1, i2 = int(.7 * n), int(.9 * n)
    Xt, yt = X[i2:], y[i2:]
    Xf = Xt.copy(); Xf[:, 4] = np.nan                                  # humidity sensor failed
    for name, kw in VARIANTS.items():
        det = MultiSensorFusionDetector(**kw).fit(X[:i1], y[:i1], X[i1:i2], y[i1:i2])
        for cond, Xe in (("all sensors OK", Xt), ("humidity sensor failed", Xf)):
            m = det.evaluate(Xe, yt)
            rows.append(dict(seed=seed, variant=name, condition=cond, sensitivity=m["sensitivity"], specificity=m["specificity"], auc=m["auc_roc"]))
    for sname, auc in single_sensor_auc(Xt, yt).items():
        rows.append(dict(seed=seed, variant=f"single sensor: {sname}", condition="all sensors OK", sensitivity=np.nan, specificity=np.nan, auc=auc))

df = pd.DataFrame(rows)
g = df.groupby(["variant", "condition"], sort=False).agg(["mean", "std"])
os.makedirs("models", exist_ok=True); df.to_csv("models/ablation.csv", index=False)
lines = ["| Variant | Condition | Sensitivity | Specificity | AUC-ROC |", "|---|---|---|---|---|"]
for (v, c), r in g.iterrows():
    f = lambda k: ("—" if np.isnan(r[(k, "mean")]) else f"{r[(k, 'mean')]:.3f} ± {r[(k, 'std')]:.3f}")
    lines.append(f"| {v} | {c} | {f('sensitivity')} | {f('specificity')} | {f('auc')} |")
open("models/ablation.md", "w").write(f"Seeds: {a.seeds} · events/seed: {a.normal}+{a.fraud} · simulator-generated data (mean ± sd over seeds)\n\n" + "\n".join(lines) + "\n")
print("\n".join(lines))
