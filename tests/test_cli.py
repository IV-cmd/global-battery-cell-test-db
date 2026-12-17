import numpy as np
import pytest
from scipy.io import savemat

from cellbase.cli import IMPORTERS, main, run
from cellbase.importers import nasa


def make_file(tmp_path):
    path = tmp_path / "B0005.mat"
    cycles = [{"type": "discharge", "ambient_temperature": 24,
               "data": {"Capacity": cap, "Temperature_measured": np.array([24.0])}}
              for cap in (1.85, -1.0)]  # negative capacity is impossible
    savemat(path, {"B0005": {"cycle": np.array(cycles, dtype=object).reshape(1, -1)}})
    return str(path)


def test_import_twice_then_report(conn, tmp_path, capsys):
    path = make_file(tmp_path)
    run(conn, "nasa", [path])
    run(conn, "nasa", [path])
    out = capsys.readouterr().out
    assert "loaded 2 cycles, rejected 1 rows" in out
    assert "cycle 2 capacity: out_of_range" in out
    assert "skipped" in out
    assert conn.execute("SELECT count(*) FROM measurement").fetchone()[0] == 3


def test_init_creates_the_schema_and_can_run_twice(conn, dsn, monkeypatch):
    monkeypatch.setenv("CELLBASE_DSN", dsn)
    conn.execute("DROP SCHEMA public CASCADE")
    conn.execute("CREATE SCHEMA public")
    conn.commit()
    main(["cli", "init"])
    main(["cli", "init"])
    assert conn.execute("SELECT count(*) FROM quantity").fetchone()[0] == 5


def test_unknown_command_exits_with_usage():
    with pytest.raises(SystemExit, match="usage"):
        main(["cli", "nope", "file"])


def test_a_file_already_loaded_is_not_read_again(conn, tmp_path, monkeypatch):
    reads = []

    def counting_read(path):
        reads.append(path)
        return nasa.read(path)

    monkeypatch.setitem(IMPORTERS, "nasa", (counting_read, nasa.VERSION))
    path = make_file(tmp_path)
    run(conn, "nasa", [path])
    run(conn, "nasa", [path])
    assert len(reads) == 1
