"""Export a digital-twin run as JSON for the Unity scene (same shape as GET /api/twin).

    python scripts/export_twin_json.py --meal high_fat_meal --seed 3
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bisc.twin import DigitalTwin, GDF

ap = argparse.ArgumentParser(); ap.add_argument("--meal", default="fasted", choices=list(GDF)); ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--hours", type=float, default=8.0); ap.add_argument("--out", default="unity/Assets/StreamingAssets/twin.json")
a = ap.parse_args()
r = DigitalTwin(seed=a.seed).run(a.meal, a.hours); l2 = r["level2"]; k = max(1, len(l2["t_s"]) // 240)
payload = {"meal": a.meal, "gdf": l2["gdf"], "segments": l2["segments"],
           "t_h": [round(float(v) / 3600, 4) for v in l2["t_s"][::k]], "position_cm": [round(float(v), 2) for v in l2["position_cm"][::k]],
           "segment_index": [int(v) for v in l2["segment_index"][::k]], "pressure_pa": [round(float(v), 1) for v in l2["pressure_pa"][::k]],
           "ph": [round(float(v), 2) for v in l2["ph"][::k]]}
os.makedirs(os.path.dirname(a.out), exist_ok=True); json.dump(payload, open(a.out, "w"))
print("wrote", a.out, len(payload["t_h"]), "samples")
