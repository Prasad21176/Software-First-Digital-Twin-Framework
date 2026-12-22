import numpy as np
from bisc.simulator import SwallowingSimulator, ALL_KINDS


def test_event_shapes_and_labels():
    sim = SwallowingSimulator(seed=1)
    for kind in ALL_KINDS:
        ev = sim.generate_event(kind)
        assert ev["accel"].shape == (300, 3) and ev["gyro"].shape == (300, 3)
        assert len(ev["temp"]) == len(ev["pressure"]) == len(ev["humidity"]) == 300
        assert ev["label"] == (1 if kind == "swallow" else 0)


def test_swallow_matches_literature_ranges():
    sim = SwallowingSimulator(seed=2)
    f = np.array([sim.features(sim.generate_event("swallow")) for _ in range(800)])
    assert abs(f[:, 0].mean() - 5.0) < 0.5          # accel ~5 g
    assert abs(f[:, 2].mean() - 0.7) < 0.1          # temp rise ~0.7 C
    assert 400 <= f[:, 3].mean() <= 600             # pressure 400-600 Pa


def test_dataset_is_reproducible_with_seed():
    a = SwallowingSimulator(seed=5).generate_dataset(50, 10)[0]
    b = SwallowingSimulator(seed=5).generate_dataset(50, 10)[0]
    assert np.allclose(a, b)
