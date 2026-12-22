"""Does the conclusion survive wrong assumptions?  (answers the 'circular simulator' objection)

Draws N random 'worlds': every sham-event profile (means and SDs) is multiplied by a random factor in
[1-r, 1+r] (default r = 0.30) and the genuine-swallow profile by [1-r/3, 1+r/3]; then re-runs the
unseen-sham benchmark. Reports in how many worlds GMD is at least as good as each supervised baseline.

    python scripts/robustness.py --worlds 8 --spread 0.3
"""
import argparse, copy, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from bisc import benchmarks as B
from bisc.simulator import SimParams, EventProfile

ap = argparse.ArgumentParser(); ap.add_argument("--worlds", type=int, default=8); ap.add_argument("--spread", type=float, default=0.30)
a = ap.parse_args()
rng = np.random.default_rng(12345)


def world():
    p = SimParams()
    for k, pr in p.profiles.items():
        r = a.spread if k != "swallow" else a.spread / 3
        f = lambda ms: (ms[0] * rng.uniform(1 - r, 1 + r), ms[1] * rng.uniform(1 - r, 1 + r))
        p.profiles[k] = EventProfile(f(pr.accel_g), f(pr.gyro_dps), f(pr.temp_delta_c), f(pr.pressure_pa), f(pr.humidity_delta))
    return p


rows = []; t0 = time.time()
for w in range(a.worlds):
    r = B.unseen_sham(seeds=[w], n_genuine=3000, n_each=500, params=world())
    rows.append({n: v["mean_over_kinds"]["mean"] for n, v in r.items()})
    print(f"world {w + 1}/{a.worlds} done ({time.time() - t0:.0f}s)", flush=True)
names = list(rows[0]); gmd = "GMD (genuine-only, no sham labels)"
out = {"worlds": a.worlds, "spread": a.spread, "mean_rejection": {n: float(np.mean([r[n] for r in rows])) for n in names},
       "worst_world_rejection": {n: float(np.min([r[n] for r in rows])) for n in names},
       "gmd_at_least_as_good_as_in_fraction_of_worlds": {n: float(np.mean([rows[i][gmd] >= rows[i][n] - 1e-9 for i in range(len(rows))])) for n in names if n != gmd}}
os.makedirs("evidence", exist_ok=True); json.dump(out, open("evidence/robustness.json", "w"), indent=2)
print(json.dumps(out, indent=2))
