import hashlib
from dataclasses import dataclass, field

from cellbase.validate import validate


class ConflictError(ValueError):
    pass


@dataclass
class Report:
    skipped: bool = False
    cycles: int = 0
    rejects: list = field(default_factory=list)

    def text(self):
        if self.skipped:
            return "skipped: this file was already loaded by this importer version"
        lines = [f"loaded {self.cycles} cycles, rejected {len(self.rejects)} rows"]
        lines += [f"  {r.row_ref}: {r.reason} {r.detail}".rstrip() for r in self.rejects]
        return "\n".join(lines)


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _id(conn, sql, params):
    return conn.execute(sql, params).fetchone()[0]


def _ensure_cell(conn, lab_id, b):
    # the no-op update is only there so RETURNING works on an existing row
    cell_id, chemistry = conn.execute(
        "INSERT INTO cell (lab_id, label, chemistry, maker, rated_capacity_ah) "
        "VALUES (%s, %s, %s, %s, %s) "
        "ON CONFLICT (lab_id, label) DO UPDATE SET label = EXCLUDED.label "
        "RETURNING id, chemistry",
        (lab_id, b.cell, b.chemistry, b.maker, b.rated_capacity_ah)).fetchone()
    if chemistry != b.chemistry:
        raise ConflictError(f"cell {b.cell!r} is stored as {chemistry!r}, file says {b.chemistry!r}")
    return cell_id


def _insert_cycle(conn, protocol_id, cycle_no, file_id, values):
    cycle_id = _id(conn, "INSERT INTO cycle (protocol_id, cycle_no, source_file_id) "
                         "VALUES (%s, %s, %s) RETURNING id", (protocol_id, cycle_no, file_id))
    conn.cursor().executemany(
        "INSERT INTO measurement (cycle_id, quantity, value, orig_unit) VALUES (%s, %s, %s, %s)",
        [(cycle_id, q, v, u) for q, (v, u) in values.items()])


def already_loaded(conn, sha256, version):
    return conn.execute("SELECT 1 FROM source_file WHERE sha256 = %s AND importer_version = %s",
                        (sha256, version)).fetchone() is not None


def load(conn, batch, path, sha256, importer, version):
    """Write one file in one transaction. Same file and version is skipped;
    a newer importer version replaces what the file produced before."""
    with conn.transaction():
        if already_loaded(conn, sha256, version):
            return Report(skipped=True)
        conn.execute("DELETE FROM source_file WHERE sha256 = %s", (sha256,))

        quantities = {n: (u, lo, hi) for n, u, lo, hi in conn.execute(
            "SELECT name, unit, min_value, max_value FROM quantity")}
        good, rejects = validate(batch.cycles, quantities)

        lab_id = _id(conn, "INSERT INTO lab (name, country) VALUES (%s, %s) "
                           "ON CONFLICT (name) DO UPDATE SET name = EXCLUDED.name RETURNING id",
                     (batch.lab, batch.country))
        cell_id = _ensure_cell(conn, lab_id, batch)
        protocol_id = _id(conn, "INSERT INTO protocol (cell_id, name, charge_c_rate, discharge_c_rate, temp_c) "
                                "VALUES (%s, %s, %s, %s, %s) "
                                "ON CONFLICT (cell_id, name) DO UPDATE SET name = EXCLUDED.name RETURNING id",
                          (cell_id, batch.protocol, batch.charge_c_rate, batch.discharge_c_rate, batch.temp_c))
        file_id = _id(conn, "INSERT INTO source_file (lab_id, path, sha256, importer, importer_version) "
                            "VALUES (%s, %s, %s, %s, %s) RETURNING id",
                      (lab_id, str(path), sha256, importer, version))

        for cycle_no, values in good:
            _insert_cycle(conn, protocol_id, cycle_no, file_id, values)
        conn.cursor().executemany(
            "INSERT INTO rejected_row (source_file_id, row_ref, reason, detail) VALUES (%s, %s, %s, %s)",
            [(file_id, r.row_ref, r.reason, r.detail) for r in rejects])
    return Report(cycles=len(good), rejects=rejects)
