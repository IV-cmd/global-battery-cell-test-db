# Global battery-cell test database: design

Status: draft, waiting for owner approval.

## Why

Labs publish battery-cycling data in their own formats, units and test
protocols (NASA Ames, CALCE, Severson et al. 2019). Cells can't be compared
across labs without cleaning each dataset by hand. This project puts them in
one PostgreSQL schema, with a Python client and notebooks on top, so a
researcher can ask "how does capacity fade compare across chemistries?"
and trust the answer.

Users: battery and EV groups at NIT Trichy, IIT Delhi, IISc. Sandia's
batteryarchive.org already covers part of this; the README says so, and the
converters are offered to them as a contribution.

## Goals

- One schema: lab -> cell -> protocol -> cycle -> measurement.
- Units are stored as data, never assumed.
- Every row records its source file (hash) and importer version.
- Re-importing a file never creates duplicates.
- One converter per lab; rejected rows go to a table and a text report with a reason.
- pip-installable client returning pandas DataFrames.
- Notebooks: capacity fade across labs/chemistries, and flags for suspect cells.
- Runs on one cloud VM (Postgres + JupyterHub).

## Non-goals

- No web UI, no upload portal, no auth system beyond JupyterHub login.
- No automatic scraping of lab websites; files are downloaded by hand.
- No Kubernetes, no message queue, no ORM.
- Not a replacement for batteryarchive.org.

## Anti-goals

- Silent cleaning. A bad row is rejected and reported, never "fixed" quietly.
- Mixed units in one column without the unit recorded.

## Approaches considered

1. **Everything in Postgres, raw time-series included.** Simplest to query,
   but Severson alone is tens of GB of per-second data.
2. **Cycle-level summaries in Postgres, raw time-series as Parquet files with
   a pointer row.** Small database, fast comparisons, raw data still available.
3. **Parquet only, no database.** Loses constraints, provenance joins and
   idempotent re-import.

Recommended: **2**. Comparisons across labs happen at cycle level (capacity,
energy, resistance, temperature), which fits Postgres. Raw curves are only
needed for a few cells at a time.

## Schema (first cut)

- `lab(id, name, country, url)`
- `cell(id, lab_id, label, chemistry, maker, rated_capacity_ah, UNIQUE(lab_id, label))`
- `protocol(id, cell_id, kind, charge_c_rate, discharge_c_rate, temp_c, notes)`
- `source_file(id, lab_id, path, sha256, importer, importer_version, imported_at, UNIQUE(sha256, importer_version))`
- `cycle(id, protocol_id, cycle_no, source_file_id, UNIQUE(protocol_id, cycle_no))`
- `measurement(cycle_id, quantity, value, unit, UNIQUE(cycle_id, quantity))`
  with `quantity` and `unit` from lookup tables, so "capacity in Ah" and
  "capacity in mAh" can't be confused.
- `rejected_row(source_file_id, row_ref, reason_code, detail)`
- `raw_series(cycle_id, parquet_path)`

Re-import: each file loads in one transaction. Same hash and importer version
= skipped. New importer version = old rows for that file replaced in the same
transaction.

## Layout

```
cellbase/            # python package: client + shared load/validate code
  db.py  units.py  validate.py  load.py  client.py
  importers/nasa.py calce.py severson.py
cellbase/schema.sql
notebooks/
tests/
```

Each importer only translates its lab's format to a common list of cycle
records. Validation and loading are shared (DRY).

## Failure points covered

- Unreadable or truncated file: file rejected, nothing written.
- Unknown or missing unit: row rejected with reason.
- Values out of physical range (voltage, negative capacity, non-monotonic
  cycle number): row rejected with reason.
- Duplicate import / crash mid-import: transaction + unique keys.
- Same cell under two names: unique (lab, label), flagged in the report.

## Order of work

1. Schema + load/validate core + tests.
2. NASA importer.
3. CALCE importer.
4. Severson importer.
5. Client package.
6. Notebooks (fade comparison, anomaly flags).
7. Deploy: one VM, Postgres, The Littlest JupyterHub; README with
   batteryarchive.org comparison.

## Calls I made (change any)

- The Littlest JupyterHub instead of Zero-to-JupyterHub (single VM, no Kubernetes).
- Raw curves as Parquet outside Postgres.
- Python 3.11+, psycopg 3, pandas, pytest. No ORM.
- First datasets: NASA, CALCE, Severson, in that order.

## Open for the builder

- Exact column set for `measurement.quantity` (start with capacity, energy,
  mean voltage, internal resistance, temperature).
- Where the VM runs and who pays for it.
