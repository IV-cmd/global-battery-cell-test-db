import io
import re
import zipfile
from pathlib import Path

import openpyxl

from cellbase.model import Batch, Cycle

VERSION = "1"
# CS2 types 1 and 2 only: the same full discharge every cycle (CALCE battery-data page)
DISCHARGE_C = {"CS2_33": 0.5, "CS2_34": 0.5, "CS2_35": 1.0, "CS2_36": 1.0, "CS2_37": 1.0, "CS2_38": 1.0}
COLUMNS = {"capacity": "Discharge_Capacity", "energy": "Discharge_Energy"}


def _when(member):
    m = re.search(r"_(\d{1,2})_(\d{1,2})_(\d{2})\.xlsx$", member)
    if not m:
        raise ValueError(f"cannot read a test date from {member!r}")
    month, day, year = map(int, m.groups())
    return year, month, day


def _column(header, name):
    for i, h in enumerate(header):
        m = re.fullmatch(rf"{name}\((.+)\)", str(h))
        if m:
            return i, m.group(1)
    raise ValueError(f"column {name!r} not found")


def _per_cycle(sheet):
    """Running totals reset per file, so a cycle's value is its end total minus the one before."""
    rows = sheet.iter_rows(values_only=True)
    header = next(rows)
    cols = {q: _column(header, name) for q, name in COLUMNS.items()}
    cycle_at = header.index("Cycle_Index")
    ends = {}
    for r in rows:
        if r[cycle_at] is not None:
            ends[r[cycle_at]] = {q: r[i] for q, (i, _) in cols.items()}
    prev = dict.fromkeys(COLUMNS, 0.0)
    for index in sorted(ends):
        yield {q: (ends[index][q] - prev[q], cols[q][1]) for q in COLUMNS}
        prev = ends[index]


def read(path):
    """One CALCE CS2 zip -> one Batch; cycles numbered across the daily files in date order."""
    cell = Path(path).stem
    if cell not in DISCHARGE_C:
        raise ValueError(f"{cell!r} is not a supported CALCE cell: {sorted(DISCHARGE_C)}")
    cycles = []
    with zipfile.ZipFile(path) as z:
        members = [n for n in z.namelist() if n.endswith(".xlsx") and not Path(n).name.startswith(".")]
        for member in sorted(members, key=_when):
            wb = openpyxl.load_workbook(io.BytesIO(z.read(member)), read_only=True, data_only=True)
            sheets = [s for s in wb.worksheets if s.title.startswith("Channel")]
            if len(sheets) != 1:
                raise ValueError(f"{member}: expected one Channel sheet, found {len(sheets)}")
            cycles += [Cycle(len(cycles) + 1 + i, v) for i, v in enumerate(_per_cycle(sheets[0]))]
    return Batch(lab="CALCE", country="USA", cell=cell, chemistry="LCO", rated_capacity_ah=1.1,
                 protocol=f"0.5C charge, {DISCHARGE_C[cell]}C discharge",
                 charge_c_rate=0.5, discharge_c_rate=DISCHARGE_C[cell], cycles=cycles)
