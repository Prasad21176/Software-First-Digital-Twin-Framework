import shutil, subprocess
import numpy as np
import pytest

pytest.importorskip("tensorflow")
pytestmark = pytest.mark.skipif(shutil.which("gcc") is None, reason="gcc not available")
from bisc import lstm_model as L
from bisc.export_c import export_lstm_header, numpy_forward
from bisc.pk import make_dataset


def test_c_kernel_matches_keras(tmp_path):
    model, _, _ = L.train(n_samples=1500, units=8, epochs=6)
    info = export_lstm_header(model, "firmware/pk_lstm/pk_lstm_weights.h")
    assert info["weight_bytes_float32"] < 4096
    subprocess.run(["gcc", "-O2", "-Ifirmware/pk_lstm", "firmware/pk_lstm/pk_lstm.c", "firmware/pk_lstm/host_test.c",
                    "-o", str(tmp_path / "t"), "-lm"], check=True)
    X, _ = make_dataset(5, seed=42)
    for x in X:
        (tmp_path / "in.bin").write_bytes(x.astype("<f4").tobytes())
        raw = subprocess.run([str(tmp_path / "t"), str(tmp_path / "in.bin")], capture_output=True, check=True).stdout
        c_out = np.frombuffer(raw, dtype="<f4")
        keras_out = model.predict(x[None], verbose=0)[0, :, 0]
        assert np.max(np.abs(c_out - keras_out)) < 1e-4
        assert np.max(np.abs(numpy_forward(model, x) - keras_out)) < 1e-4
