# Milestones

Cycle for each milestone: write its detailed context, implement it, finish
it, then write the next one. This file holds the overall context of all six.

## M1: schema and shared core

Context: every importer needs the same place to write and the same rules
for what a valid row is. If each importer invents its own, the data can't be
compared. This milestone builds that place and those rules, with no lab
data in it yet.
Covers: `cellbase/schema.sql`, `db.py`, `units.py`, `validate.py`, `load.py`.
Done when: loading a hand-made file twice leaves the same rows; a bad row
lands in `rejected_row` with a reason; a crash mid-load leaves nothing behind.
Concept taught: idempotent import and transactions.

## M2: NASA importer

Context: NASA Ames data is small and well known, so it tests the schema
cheaply. It is the first real file format going through the shared core.
Covers: `importers/nasa.py`, validation report, a small fixture file.
Done when: a real NASA cell loads, re-loads without duplicates, and
produces a readable rejected-rows report.
Concept taught: adapter per source, shared pipeline.

## M3: CALCE importer

Context: CALCE uses different files, units (mAh vs Ah) and protocol
names. If it needs schema changes, this is where we find out.
Covers: `importers/calce.py`, unit conversion cases, tests.
Done when: a CALCE cell loads next to a NASA cell and both can be queried
in one unit.
Concept taught: units as data.

## M4: Severson importer and raw series

Context: this dataset is large, so it forces the decision to keep raw
time-series as Parquet files outside Postgres.
Covers: `importers/severson.py`, `raw_series` table, Parquet writing.
Done when: summaries are in Postgres, raw curves are readable through
their pointer, and memory stays bounded while reading the large file.
Concept taught: where to draw the line between database and files.

## M5: client and notebooks

Context: the database is only useful if a researcher can ask questions
without writing SQL. The client returns DataFrames; the notebooks show
capacity fade across labs and chemistries and flag suspect cells.
Covers: `client.py`, packaging, two notebooks, anomaly checks.
Done when: `pip install` in a clean environment works and both notebooks
run top to bottom against the loaded data.
Concept taught: what makes data "look wrong" (physical limits, jumps).

## M6: deploy, docs and contribution

Context: nobody else can use it until it runs somewhere shared and
the README says honestly where batteryarchive.org already covers this.
Covers: one VM with Postgres and The Littlest JupyterHub, README, schema
diagram, converters offered to batteryarchive.org.
Done when: a second person can log in to the hub and run a notebook.
Concept taught: deploying a small stateful service.
