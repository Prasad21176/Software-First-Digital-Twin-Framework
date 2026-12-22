"""Runtime PK inference: TFLite LSTM if available, else the analytic Bateman prior.

A TFLite interpreter is NOT thread-safe; FastAPI runs sync endpoints in a thread pool, so
every access is serialised with a lock (found by the k6 load test: without it ~8% of
concurrent /api/pk calls failed with 'reference to internal data')."""
from __future__ import annotations

import os
import threading
import numpy as np

from .pk import T_HOURS, encode, predict_polypill

_lock = threading.Lock()
_interps: dict = {}


def _load(path: str):
    if path in _interps:
        return _interps[path]
    try:
        try:
            from ai_edge_litert.interpreter import Interpreter  # lightweight runtime
        except Exception:
            import tensorflow as tf
            Interpreter = tf.lite.Interpreter
        it = Interpreter(model_path=path)
        it.allocate_tensors()
        _interps[path] = it
    except Exception:
        _interps[path] = False
    return _interps[path]


def predict_components(components, age, weight_kg, meal, ph, tflite_path="models/pk_lstm.tflite") -> dict:
    """Return {'t_hours':[...], 'curves':{drug:[...]}, 'engine':'lstm-tflite'|'analytic-prior'}."""
    with _lock:
        it = _load(tflite_path) if os.path.exists(tflite_path) else False
        if not it:
            out = predict_polypill(components, age, weight_kg, meal, ph)
            out["engine"] = "analytic-prior"
            return out
        inp, outp = it.get_input_details()[0], it.get_output_details()[0]
        curves = {}
        for d in components:
            it.set_tensor(inp["index"], encode(d, age, weight_kg, meal, ph)[None].astype(np.float32))
            it.invoke()
            curves[d] = [round(float(v), 4) for v in it.get_tensor(outp["index"]).copy()[0, :, 0]]
    return {"t_hours": [round(float(v), 2) for v in T_HOURS], "curves": curves, "engine": "lstm-tflite"}
