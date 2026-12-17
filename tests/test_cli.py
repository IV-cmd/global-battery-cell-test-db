import numpy as np
from scipy.io import savemat

from cellbase.cli import run


def make_file(tmp_path):
    path = tmp_path / "B0005.mat"
    cycles = [{"type": "discharge", "ambient_temperature": 24,
               "data": {"Capacity": cap, "Temperature_measured": np.array([24.0])}}
              for cap in (1.85, 99.0)]  # 99 Ah is impossible for this cell family
    savemat(path, {"B0005": {"cycle": np.array(cycles, dtype=object).reshape(1, -1)}})
    return str(path)


def test_import_twice_then_report(conn, tmp_path, capsys):
    path = make_file(tmp_path)
    run(conn, "nasa", [path])
    run(conn, "nasa", [path])
    out = capsys.readouterr().out
    assert "loaded 1 cycles, rejected 1 rows" in out
    assert "cycle 2 capacity: out_of_range" in out
    assert "skipped" in out
    assert conn.execute("SELECT count(*) FROM cycle").fetchone()[0] == 1
