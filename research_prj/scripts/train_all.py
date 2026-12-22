"""Train everything, export the models and write models/metrics.json.

    python scripts/train_all.py                 # full run (plan sizes)
    python scripts/train_all.py --quick         # small/fast run
    python scripts/train_all.py --tune          # + Optuna hyper-parameter search
    python scripts/train_all.py --pk-csv data/pkdb.csv   # train the LSTM on a real PK-DB export

Every number written to metrics.json is MEASURED on simulator-generated (or the
CSV you supply) data — report it as such. Never copy 'target' values into results.
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
import joblib
import numpy as np

from bisc.simulator import SwallowingSimulator, SENSOR_NAMES
from bisc.fusion import MultiSensorFusionDetector, single_sensor_auc, isolation_forest_only
from bisc.twin import DigitalTwin, level1_logic_check, h1_fidelity

ap = argparse.ArgumentParser()
ap.add_argument("--quick", action="store_true"); ap.add_argument("--tune", action="store_true")
ap.add_argument("--pk-csv"); ap.add_argument("--seed", type=int, default=2026)
a = ap.parse_args()
os.makedirs("models", exist_ok=True)
R = {"seed": a.seed, "data_source": "simulator-generated (simulation-validated only)"}

# ---------------------------------------------------------------- H2: detector (label-free GMD)
from bisc.gmd import GenuineManifoldDetector
n_norm, n_fraud = (6000, 1200) if a.quick else (50000, 5000)         # sizes quoted in the research plan
t0 = time.time(); sim = SwallowingSimulator(seed=a.seed)
X, y, kinds = sim.generate_dataset(n_norm, n_fraud)
n = len(y); i1, i2 = int(0.7 * n), int(0.9 * n)                      # 70/20/10 split
G_train = X[:i1][y[:i1] == 1]; G_cal = X[i1:i2][y[i1:i2] == 1]       # ONLY genuine events are used to fit/calibrate
det = GenuineManifoldDetector(seed=a.seed).fit(G_train, G_cal)
test = det.evaluate(X[i2:], y[i2:])                                  # labels used here for evaluation only
pred = det.predict(X[i2:]); kk = kinds[i2:]
Xd = X[i2:].copy(); Xd[:, 4] = np.nan
R["detector"] = {
    "model": "GenuineManifoldDetector (no sham labels used for fitting or calibration)",
    "n_train_genuine/cal_genuine/test": [len(G_train), len(G_cal), n - i2],
    "test": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in test.items()},
    "single_sensor_auc": {k: round(v, 4) for k, v in single_sensor_auc(X[i2:], y[i2:]).items()},
    "isolation_forest_only": isolation_forest_only(X[:i1], y[:i1], X[i2:], y[i2:]),
    "false_accept_rate_by_sham_kind": {k: round(float(pred[kk == k].mean()), 4) for k in sorted(set(kk)) if k != "swallow"},
    "humidity_sensor_failed": {k: round(v, 4) for k, v in det.evaluate(Xd, y[i2:]).items() if k in ("sensitivity", "specificity", "auc_roc")},
}
joblib.dump(det, "models/gmd.joblib")
R["detector"]["seconds"] = round(time.time() - t0, 1)

# ---------------------------------------------------------------- twin checks
R["twin"] = {"level1_logic_check": {k: round(v, 4) for k, v in level1_logic_check(det, SwallowingSimulator(seed=a.seed + 1)).items() if isinstance(v, float)},
             "h1_fidelity_pct_deviation (CIRCULAR w/ default reference!)": {k: float(v) for k, v in h1_fidelity(SwallowingSimulator(seed=3)).items()},
             "segments_fasted": DigitalTwin(seed=1).level2("fasted")["segments"]}

# ---------------------------------------------------------------- H3: LSTM
from bisc import lstm_model as L
t0 = time.time()
units, n_samples, epochs = 16, (3000 if a.quick else 10000), (12 if a.quick else 30)
if a.tune:
    best, val = L.tune_with_optuna(n_trials=6 if a.quick else 12); units = best["units"]; R["optuna_best"] = {**best, "val_mae": round(val, 4)}
model, met, (Xt, Yt) = L.train(n_samples=n_samples, units=units, epochs=epochs, seed=a.seed)
model.save("models/pk_lstm.keras")
exports = {q: L.export_tflite(model, f"models/pk_lstm_{q}.tflite", q) for q in ("none", "dynamic", "float16")}
chosen = "dynamic" if exports["dynamic"]["kb"] <= 20 else "none"
os.replace(exports[chosen]["path"], "models/pk_lstm.tflite")
R["lstm"] = {**met, "tflite_exports_kb": {q: e["kb"] for q, e in exports.items()}, "deployed_variant": chosen,
             "tflite_vs_keras": L.compare_tflite(model, "models/pk_lstm.tflite", Xt),
             "note": "Latency is PC CPU latency, NOT nRF52840 latency. Model file size is not total RAM/flash footprint.",
             "seconds": round(time.time() - t0, 1)}
# MCU-oriented variant: TensorFlow Lite Micro runs float32 or full-int8 kernels; the dynamic-range
# (int8-weight / float-activation) model above is for phone/PC runtimes. Keep a small float32 model for the board.
mcu_model, mcu_met, (Xm, Ym) = L.train(n_samples=n_samples, units=8, epochs=epochs, seed=a.seed)
mcu = L.export_tflite(mcu_model, "models/pk_lstm_mcu.tflite", "none")
R["lstm_mcu_float32"] = {**mcu_met, "tflite_kb": mcu["kb"], "tflite_vs_keras": L.compare_tflite(mcu_model, mcu["path"], Xm),
                         "note": "Use this file for TensorFlow Lite Micro on nRF52840 (float32 ops). Verify arena size on the board/Renode."}
from bisc.export_c import export_lstm_header
R["firmware_c_kernel"] = export_lstm_header(mcu_model, "firmware/pk_lstm/pk_lstm_weights.h")
R["firmware_c_kernel"]["note"] = ("Portable C inference verified against Keras on the PC (tests/test_firmware_c.py). "
                                  "On-device latency/RAM must be MEASURED on the nRF52840 or in Renode; MAC count is exact, any time estimate is not.")
if a.pk_csv:
    from bisc.pk import load_pkdb_csv
    Xr, Yr, drugs = load_pkdb_csv(a.pk_csv)
    R["lstm"]["real_data_eval_mae"] = round(float(np.mean(np.abs(model.predict(Xr, verbose=0) - Yr))), 4)
    R["lstm"]["real_data_drugs"] = drugs

json.dump(R, open("models/metrics.json", "w"), indent=2, default=str)
print(json.dumps({"detector_test": R["detector"]["test"], "single_sensor_auc": R["detector"]["single_sensor_auc"],
                  "lstm_mae": R["lstm"]["test_mae"], "tflite_kb": R["lstm"]["tflite_exports_kb"],
                  "tflite_vs_keras": R["lstm"]["tflite_vs_keras"],
                  "mcu_float32": {"mae": R["lstm_mcu_float32"]["test_mae"], "kb": R["lstm_mcu_float32"]["tflite_kb"], "max_diff": R["lstm_mcu_float32"]["tflite_vs_keras"]["max_abs_diff"]}}, indent=2))
