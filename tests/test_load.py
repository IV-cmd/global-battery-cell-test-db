import pytest

from cellbase import load as load_mod
from cellbase.load import ConflictError, load
from cellbase.model import Batch, Cycle


def batch(**kw):
    cycles = kw.pop("cycles", [Cycle(1, {"capacity": (2000, "mAh")}),
                               Cycle(2, {"capacity": (1900, "mAh")})])
    return Batch(lab="nasa", cell="B0005", chemistry="LCO", protocol="room-temp", cycles=cycles, **kw)


def count(conn, table):
    return conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


def counts(conn):
    return [count(conn, t) for t in ("lab", "cell", "protocol", "source_file", "cycle", "measurement")]


def test_loading_converts_to_canonical_and_keeps_original_unit(conn):
    report = load(conn, batch(), "a.mat", "h1", "nasa", "1")
    assert report.cycles == 2
    value, unit = conn.execute("SELECT value, orig_unit FROM measurement m JOIN cycle c ON c.id = m.cycle_id "
                               "WHERE c.cycle_no = 1").fetchone()
    assert value == pytest.approx(2.0) and unit == "mAh"


def test_loading_the_same_file_twice_adds_nothing(conn):
    load(conn, batch(), "a.mat", "h1", "nasa", "1")
    before = counts(conn)
    report = load(conn, batch(), "a.mat", "h1", "nasa", "1")
    assert report.skipped
    assert counts(conn) == before


def test_newer_importer_version_replaces_rows(conn):
    load(conn, batch(), "a.mat", "h1", "nasa", "1")
    fixed = batch(cycles=[Cycle(1, {"capacity": (2100, "mAh")})])
    load(conn, fixed, "a.mat", "h1", "nasa", "2")
    assert count(conn, "cycle") == 1 and count(conn, "source_file") == 1
    assert conn.execute("SELECT value FROM measurement").fetchone()[0] == pytest.approx(2.1)


def test_rejects_are_stored_with_reason(conn):
    bad = batch(cycles=[Cycle(1, {"capacity": (1, "furlong")}), Cycle(2, {"capacity": (1, "Ah")})])
    report = load(conn, bad, "a.mat", "h1", "nasa", "1")
    assert [r.reason for r in report.rejects] == ["bad_unit"]
    assert conn.execute("SELECT reason, row_ref FROM rejected_row").fetchall() == [("bad_unit", "cycle 1 capacity")]
    assert "bad_unit" in report.text()


def test_crash_midway_leaves_nothing(conn, monkeypatch):
    def boom(*a):
        raise RuntimeError("disk full")
    monkeypatch.setattr(load_mod, "_insert_cycle", boom)
    with pytest.raises(RuntimeError):
        load(conn, batch(), "a.mat", "h1", "nasa", "1")
    assert counts(conn) == [0, 0, 0, 0, 0, 0]


def test_cell_stored_with_another_chemistry_is_a_conflict(conn):
    load(conn, batch(), "a.mat", "h1", "nasa", "1")
    other = batch()
    other.chemistry = "NMC"
    with pytest.raises(ConflictError):
        load(conn, other, "b.mat", "h2", "nasa", "1")
    assert count(conn, "source_file") == 1


def test_cycle_with_no_discharge_is_rejected_not_stored_as_zero(conn):
    report = load(conn, batch(cycles=[Cycle(1, {"capacity": (0.0, "Ah")})]), "a.mat", "h1", "nasa", "1")
    assert report.cycles == 0
    assert [r.reason for r in report.rejects] == ["out_of_range"]
    assert count(conn, "measurement") == 0
