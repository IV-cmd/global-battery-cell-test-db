import pytest

from cellbase import client
from cellbase.load import load
from cellbase.model import Batch, Cycle


def put(conn, lab, cell, chemistry, rated, caps, sha):
    cycles = [Cycle(i, {"capacity": (c, "Ah")}) for i, c in enumerate(caps, start=1)]
    load(conn, Batch(lab=lab, cell=cell, chemistry=chemistry, protocol="p",
                     rated_capacity_ah=rated, cycles=cycles), f"{cell}.f", sha, "t", "1")


@pytest.fixture
def two_labs(conn):
    put(conn, "NASA Ames", "B0005", "LCO", 2.0, [1.8, 1.6], "h1")
    put(conn, "CALCE", "CS2_35", "LCO", 1.1, [1.1, 1.0, 0.9], "h2")
    put(conn, "Elsewhere", "X1", "LFP", None, [1.0], "h3")


def test_cells_lists_every_cell_with_its_cycle_count(conn, two_labs):
    df = client.cells(conn)
    assert list(df["cell"]) == ["CS2_35", "X1", "B0005"]
    assert list(df["cycles"]) == [3, 1, 2]


def test_capacity_has_one_row_per_cycle_and_retention_against_rating(conn, two_labs):
    df = client.capacity(conn, chemistry="LCO")
    assert len(df) == 5 and set(df["lab"]) == {"NASA Ames", "CALCE"}
    row = df[(df["cell"] == "CS2_35") & (df["cycle_no"] == 3)].iloc[0]
    assert row["capacity_ah"] == pytest.approx(0.9)
    assert row["retention"] == pytest.approx(0.9 / 1.1)


def test_filtering_by_lab_and_a_cell_without_rating(conn, two_labs):
    assert set(client.capacity(conn, lab="CALCE")["cell"]) == {"CS2_35"}
    assert client.capacity(conn, lab="Elsewhere")["retention"].isna().all()


def test_empty_database_gives_empty_frames(conn):
    assert client.capacity(conn).empty and client.cells(conn).empty
