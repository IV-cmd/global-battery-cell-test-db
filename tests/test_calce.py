import io
import zipfile

import openpyxl
import pytest

from cellbase.importers.calce import read

HEADER = ["Cycle_Index", "Discharge_Capacity(Ah)", "Discharge_Energy(Wh)", "Voltage(V)"]


def daily_file(rows, header=HEADER):
    wb = openpyxl.Workbook()
    wb.active.title = "Info"
    ws = wb.create_sheet("Channel_1-008")
    ws.append(header)
    for r in rows:
        ws.append(r)
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def make_zip(tmp_path, files, cell="CS2_35"):
    path = tmp_path / f"{cell}.zip"
    with zipfile.ZipFile(path, "w") as z:
        for name, data in files.items():
            z.writestr(f"{cell}/{name}", data)
    return path


# two cycles per file, running totals as the Arbin log writes them
DAY1 = [[1, 0.5, 1.8, 3.9], [1, 1.1, 4.0, 3.0], [2, 1.6, 5.8, 3.9], [2, 2.1, 7.6, 3.0]]
DAY2 = [[1, 1.0, 3.6, 3.0], [2, 1.9, 6.8, 3.0]]


def test_cycles_continue_across_files_in_date_order_and_use_per_cycle_values(tmp_path):
    # the later file comes first in the zip on purpose
    path = make_zip(tmp_path, {"CS2_35_2_4_11.xlsx": daily_file(DAY2),
                               "CS2_35_10_15_10.xlsx": daily_file(DAY1)})
    batch = read(path)
    assert [c.cycle_no for c in batch.cycles] == [1, 2, 3, 4]
    caps = [c.values["capacity"][0] for c in batch.cycles]
    assert caps == pytest.approx([1.1, 1.0, 1.0, 0.9])
    assert batch.cycles[0].values["capacity"][1] == "Ah"
    assert batch.cell == "CS2_35" and batch.discharge_c_rate == 1.0


def test_unit_comes_from_the_column_header(tmp_path):
    header = ["Cycle_Index", "Discharge_Capacity(mAh)", "Discharge_Energy(Wh)"]
    path = make_zip(tmp_path, {"CS2_35_1_1_11.xlsx": daily_file([[1, 1100, 4.0]], header)})
    assert read(path).cycles[0].values["capacity"] == (1100, "mAh")


def test_cell_with_varying_test_type_is_refused(tmp_path):
    path = make_zip(tmp_path, {"CS2_3_1_1_11.xlsx": daily_file(DAY1)}, cell="CS2_3")
    with pytest.raises(ValueError, match="not a supported CALCE cell"):
        read(path)


def test_missing_column_is_refused(tmp_path):
    path = make_zip(tmp_path, {"CS2_35_1_1_11.xlsx": daily_file([[1, 1.0]], ["Cycle_Index", "Voltage(V)"])})
    with pytest.raises(ValueError, match="not found"):
        read(path)


def test_file_without_a_date_in_its_name_is_refused(tmp_path):
    path = make_zip(tmp_path, {"notes.xlsx": daily_file(DAY1)})
    with pytest.raises(ValueError, match="test date"):
        read(path)
