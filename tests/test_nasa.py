import numpy as np
import pytest
from scipy.io import savemat

from cellbase.importers.nasa import read


def cycle(kind, **data):
    return {"type": kind, "ambient_temperature": 24, "data": data}


def write(tmp_path, cycles, name="B0005"):
    path = tmp_path / f"{name}.mat"
    savemat(path, {name: {"cycle": np.array(cycles, dtype=object).reshape(1, -1)}})
    return path


def discharge(cap, temps=(24.0, 26.0)):
    return cycle("discharge", Capacity=cap, Temperature_measured=np.array(temps))


def test_only_discharge_cycles_are_kept_and_numbered_in_order(tmp_path):
    path = write(tmp_path, [cycle("charge", Voltage_measured=np.ones(3)), discharge(1.85),
                            cycle("impedance", Re=0.1), discharge(1.80)])
    batch = read(path)
    assert batch.cell == "B0005" and batch.chemistry == "LCO"
    assert [c.cycle_no for c in batch.cycles] == [1, 2]
    assert batch.cycles[0].values == {"capacity": (1.85, "Ah"), "temperature": (25.0, "C")}


def test_single_discharge_cycle_still_works(tmp_path):
    batch = read(write(tmp_path, [discharge(1.9)]))
    assert len(batch.cycles) == 1


def test_file_with_a_different_layout_is_refused(tmp_path):
    path = tmp_path / "B0005.mat"
    savemat(path, {"something_else": np.ones(3)})
    with pytest.raises(ValueError, match="not a NASA battery file"):
        read(path)


def test_discharge_without_capacity_is_refused(tmp_path):
    path = write(tmp_path, [cycle("discharge", Temperature_measured=np.ones(2))])
    with pytest.raises(ValueError, match="not a NASA battery file"):
        read(path)
