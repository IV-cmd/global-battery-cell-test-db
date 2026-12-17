"""Time the CALCE import and the client queries.

    CELLBASE_DSN=... python benchmarks/run.py CS2_33.zip CS2_34.zip ...

Use an empty database: the script loads the files itself.
"""
import statistics
import sys
import time

from cellbase import client
from cellbase.checks import suspect
from cellbase.db import connect, create_schema
from cellbase.importers import calce
from cellbase.load import file_sha256, load


def seconds(fn, repeat=1):
    runs = []
    for _ in range(repeat):
        start = time.perf_counter()
        result = fn()
        runs.append(time.perf_counter() - start)
    return statistics.median(runs), result


def main(paths):
    conn = connect()
    create_schema(conn)
    print("file | cycles | read s | load s | skip s")
    for path in paths:
        read_s, batch = seconds(lambda: calce.read(path))
        sha = file_sha256(path)
        load_s, report = seconds(lambda: load(conn, batch, path, sha, "calce", calce.VERSION))
        skip_s, _ = seconds(lambda: load(conn, batch, path, sha, "calce", calce.VERSION))
        print(f"{path.split('/')[-1]} | {report.cycles} | {read_s:.1f} | {load_s:.2f} | {skip_s:.3f}")
    cells_s, _ = seconds(lambda: client.cells(conn), repeat=20)
    cap_s, df = seconds(lambda: client.capacity(conn), repeat=20)
    sus_s, flagged = seconds(lambda: suspect(df), repeat=20)
    size = conn.execute("SELECT pg_size_pretty(pg_database_size(current_database()))").fetchone()[0]
    print(f"cells() {cells_s * 1000:.1f} ms | capacity() {cap_s * 1000:.1f} ms for {len(df)} rows | "
          f"suspect() {sus_s * 1000:.1f} ms ({len(flagged)} flagged) | database {size}")


if __name__ == "__main__":
    main(sys.argv[1:])
