"""Layer 3 — LSTM pharmacokinetic predictor + TensorFlow Lite export (Objective 4, H3).

Many-to-many LSTM: for every 15-minute step it receives [time, age, weight, meal,
pH, drug one-hot] and outputs the peak-normalised concentration (0..1).
"""
from __future__ import annotations

import os
import time
import numpy as np

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
import tensorflow as tf  # noqa: E402

from .pk import T_HOURS, N_DRUGS, make_dataset  # noqa: E402

N_STEPS, N_FEATURES = len(T_HOURS), 5 + N_DRUGS


def build_model(units: int = 16, lr: float = 3e-3, batch_size=None) -> tf.keras.Model:
    inp = tf.keras.Input(shape=(N_STEPS, N_FEATURES), batch_size=batch_size)
    x = tf.keras.layers.LSTM(units, return_sequences=True)(inp)
    out = tf.keras.layers.Dense(1, activation="sigmoid")(x)
    m = tf.keras.Model(inp, out)
    m.compile(optimizer=tf.keras.optimizers.Adam(lr), loss="mae", metrics=["mae"])
    return m


def train(n_samples: int = 10000, units: int = 16, epochs: int = 30, batch: int = 64, seed: int = 0, lr: float = 3e-3):
    """Train and return (model, metrics). 80/10/10 split."""
    tf.keras.utils.set_random_seed(seed)
    X, Y = make_dataset(n_samples, seed)
    a, b = int(0.8 * len(X)), int(0.9 * len(X))
    m = build_model(units, lr)
    cb = [tf.keras.callbacks.EarlyStopping(patience=5, restore_best_weights=True, monitor="val_loss")]
    m.fit(X[:a], Y[:a], validation_data=(X[a:b], Y[a:b]), epochs=epochs, batch_size=batch, verbose=0, callbacks=cb)
    test_mae = float(np.mean(np.abs(m.predict(X[b:], verbose=0) - Y[b:])))
    return m, {"test_mae": test_mae, "n_train": a, "n_test": len(X) - b, "units": units,
               "params": int(m.count_params())}, (X[b:], Y[b:])


def export_tflite(model: tf.keras.Model, path: str, quantize: str = "dynamic") -> dict:
    """Export a batch-size-1 copy of ``model`` to TFLite.

    quantize: 'none' | 'dynamic' (int8 weights) | 'float16'
    """
    units = model.layers[1].units
    fixed = build_model(units, batch_size=1)
    fixed.set_weights(model.get_weights())
    conv = tf.lite.TFLiteConverter.from_keras_model(fixed)
    if quantize == "dynamic":
        conv.optimizations = [tf.lite.Optimize.DEFAULT]
    elif quantize == "float16":
        conv.optimizations = [tf.lite.Optimize.DEFAULT]
        conv.target_spec.supported_types = [tf.float16]
    blob = conv.convert()
    with open(path, "wb") as f:
        f.write(blob)
    return {"path": path, "bytes": len(blob), "kb": round(len(blob) / 1024, 2), "quantize": quantize}


def tflite_predict(path: str, X: np.ndarray) -> np.ndarray:
    it = tf.lite.Interpreter(model_path=path)
    it.allocate_tensors()
    i, o = it.get_input_details()[0], it.get_output_details()[0]
    out = []
    for x in X:
        it.set_tensor(i["index"], x[None].astype(np.float32))
        it.invoke()
        out.append(it.get_tensor(o["index"])[0])
    return np.array(out)


def compare_tflite(model, tflite_path: str, X: np.ndarray, n: int = 200) -> dict:
    """Cloud-model vs TFLite agreement + CPU latency (PC latency only — NOT nRF52840 latency)."""
    X = X[:n]
    ref = model.predict(X, verbose=0)
    lite = tflite_predict(tflite_path, X)
    t0 = time.perf_counter(); tflite_predict(tflite_path, X[:50]); dt = (time.perf_counter() - t0) / 50 * 1000
    return {"max_abs_diff": float(np.max(np.abs(ref - lite))), "mean_abs_diff": float(np.mean(np.abs(ref - lite))),
            "pc_latency_ms_per_inference": round(dt, 3)}


def tune_with_optuna(n_trials: int = 12, n_samples: int = 4000):
    """Hyper-parameter search (units, learning rate) minimising validation MAE."""
    import optuna
    X, Y = make_dataset(n_samples, 1)
    a = int(0.8 * len(X))

    def objective(trial):
        units = trial.suggest_categorical("units", [8, 12, 16, 24])
        lr = trial.suggest_float("lr", 1e-3, 1e-2, log=True)
        m = build_model(units, lr)
        m.fit(X[:a], Y[:a], epochs=10, batch_size=64, verbose=0)
        return float(np.mean(np.abs(m.predict(X[a:], verbose=0) - Y[a:])))

    st = optuna.create_study(direction="minimize")
    st.optimize(objective, n_trials=n_trials)
    return st.best_params, st.best_value
