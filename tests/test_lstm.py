import pytest
tf = pytest.importorskip("tensorflow")
from bisc import lstm_model as L


def test_train_export_and_match(tmp_path):
    model, metrics, (Xt, Yt) = L.train(n_samples=2500, units=8, epochs=12)
    assert metrics["test_mae"] < 0.10                      # loose bound for the quick CI run
    out = L.export_tflite(model, str(tmp_path / "m.tflite"), "none")
    assert out["kb"] < 20
    cmp = L.compare_tflite(model, out["path"], Xt, n=50)
    assert cmp["max_abs_diff"] < 1e-4                      # float32 export must match the Keras model


def test_concurrent_inference_is_thread_safe(tmp_path):
    """Regression: the shared TFLite interpreter must survive concurrent requests (found by k6)."""
    from concurrent.futures import ThreadPoolExecutor
    from bisc.pk_infer import predict_components
    model, _, _ = L.train(n_samples=800, units=8, epochs=3)
    path = str(tmp_path / "m.tflite"); L.export_tflite(model, path, "none")
    with ThreadPoolExecutor(8) as ex:
        outs = list(ex.map(lambda i: predict_components(["fast_short", "slow_long"], 40 + i, 70, 0.0, 2.0, tflite_path=path), range(60)))
    assert all(o["engine"] == "lstm-tflite" and len(o["curves"]) == 2 for o in outs)
