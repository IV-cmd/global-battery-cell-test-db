# global-battery-cell-test-db

Battery-cycling data from different labs, loaded into one PostgreSQL schema, with a small Python client and notebooks to compare cells and flag data that looks wrong.

Labs publish cycling data in their own formats, units and test protocols. You can't compare cells across labs without cleaning each dataset by hand. This project does that cleaning once, records where every value came from, and refuses to load data it can't explain.

> **Sandia's [batteryarchive.org](https://www.batteryarchive.org) already does part of this job.** I couldn't reach it from the environment this was built in, so I have not compared features line by line and I make no claim about what it lacks. This project is a smaller, schema-first tool. The importers are written so they could be offered to batteryarchive.org.

## Status

| Part | State | Evidence |
|---|---|---|
| Schema, validation, unit conversion, idempotent loading | Done | 47 tests, 98% line coverage |
| CALCE importer (CS2_33 to CS2_38) | Done, run on real files | 4 real cells loaded, 3,546 cycles |
| Python client and checks | Done, run on real data | benchmarks below |
| Notebooks | Done, run on real data | screenshots below |
| NASA Ames importer | Written, **never run on a real NASA file** | tested only on files the tests build to the layout I expect |
| Severson et al. importer | **Not built** | the files could not be reached, and I did not want to guess the layout |
| JupyterHub on a cloud VM | **Not done** | no VM was available, so there are no untested deployment steps here |

## How it fits together

```mermaid
flowchart LR
  subgraph labs["Lab files (not in this repo)"]
    N["NASA Ames .mat<br/>untested on a real file"]
    C["CALCE zip of Arbin .xlsx<br/>real, tested"]
    S["Severson .mat<br/>not built"]
  end
  N --> IN["nasa.read"]
  C --> IC["calce.read"]
  S -.-> IS["severson.read (planned)"]
  IN --> B["Batch of Cycles<br/>(value, unit as the lab wrote it)"]
  IC --> B
  IS -.-> B
  B --> V["validate + convert to canonical units"]
  V --> L["load: one transaction per file"]
  L --> PG[("PostgreSQL")]
  V --> R["rejected_row + text report"]
  PG --> CL["client.py: DataFrames"]
  CL --> CK["checks.suspect: flag, never fix"]
  CL --> NB["Jupyter notebooks"]
  CK --> NB
  NB -.-> HUB["JupyterHub on one VM (planned)"]
```

An importer only translates one lab's format into a `Batch`. Validation, unit conversion and loading are written once and shared.

## What happens to a file

```mermaid
flowchart TD
  A["File or zip"] --> B["sha256 of the file"]
  B --> C{"same hash and importer version<br/>already loaded?"}
  C -- yes --> D["skip: the file is never read (about 0.5 s)"]
  C -- no --> E["importer.read gives a Batch<br/>(20 to 31 s for a CALCE cell)"]
  E --> F["load: BEGIN"]
  F --> G{"already loaded?<br/>checked again inside the transaction"}
  G -- yes --> D2["skip, nothing written"]
  G -- no --> H["delete rows from older importer versions of this file"]
  H --> I["validate each measurement:<br/>unit, finite, in range, cycle order"]
  I --> J["upsert lab, cell, protocol"]
  J --> K{"chemistry matches the stored cell?"}
  K -- no --> L["ConflictError: roll back, nothing written"]
  K -- yes --> M["insert source_file, cycles, measurements, rejected rows"]
  M --> N["COMMIT"]
  N --> O["Report: loaded N cycles, rejected M rows with reasons"]
```

A crash anywhere between `BEGIN` and `COMMIT` leaves nothing behind, and a second load of the same file does nothing. Both have tests.

## Schema

```mermaid
erDiagram
  lab ||--o{ cell : has
  cell ||--o{ protocol : "tested under"
  protocol ||--o{ cycle : contains
  cycle ||--o{ measurement : has
  quantity ||--o{ measurement : defines
  lab ||--o{ source_file : provides
  source_file ||--o{ cycle : produced
  source_file ||--o{ rejected_row : rejected
  lab {
    int id PK
    text name UK
    text country
  }
  cell {
    int id PK
    text label "unique per lab"
    text chemistry
    float rated_capacity_ah
  }
  protocol {
    int id PK
    text name
    float charge_c_rate
    float discharge_c_rate
  }
  source_file {
    int id PK
    text sha256 "unique with importer_version"
    text importer_version
  }
  cycle {
    int id PK
    int cycle_no "unique per protocol"
  }
  quantity {
    text name PK
    text unit "canonical unit"
    float min_value
    float max_value
  }
  measurement {
    text quantity FK
    float value "canonical unit"
    text orig_unit "unit the lab used"
  }
  rejected_row {
    text row_ref
    text reason
  }
```

Units are data, not assumptions: every value is stored in its quantity's canonical unit, and the lab's own unit is kept in `orig_unit`. The allowed range of each quantity lives in the `quantity` table, so validation has one source of truth. The schema is in [`cellbase/schema.sql`](cellbase/schema.sql).

## A researcher's flow

```mermaid
flowchart LR
  A["Download a lab file"] --> B["python -m cellbase.cli calce CS2_35.zip"]
  B --> C["Read the report"]
  C --> D["client.capacity(conn)"]
  D --> E["suspect(df)"]
  E --> F["Compare cells in a notebook"]
  C -.->|"rejected rows"| G["Check rejected_row, fix the source or the importer"]
  E -.->|"flagged cycles"| H["Judge each flagged cycle"]
```

```bash
pip install .
export CELLBASE_DSN="dbname=cellbase"      # an empty PostgreSQL database
python -m cellbase.cli init
python -m cellbase.cli calce CS2_35.zip    # a zip from CALCE's battery-data page
```

Real output for `CS2_35.zip` (25 daily Excel files), then the same command again:

```text
CS2_35.zip: loaded 932 cycles, rejected 8 rows
  cycle 98 capacity: out_of_range 0.0 Ah not in [0.001, 1000.0]
  cycle 98 energy: out_of_range 0.0 Wh not in [0.001, 10000.0]
  ...
CS2_35.zip: skipped: this file was already loaded by this importer version
```

```python
from cellbase import client
from cellbase.checks import suspect
from cellbase.db import connect

conn = connect()
df = client.capacity(conn)        # lab, cell, chemistry, cycle_no, capacity_ah, retention
suspect(df)                       # gaps, dips and over-rated capacity, each with a reason
```

## What the data looked like

I loaded four real cells from CALCE (University of Maryland), all LiCoO2 with a 1.1 Ah rating: CS2_33 and CS2_34 cycled at 0.5C discharge, CS2_35 and CS2_36 at 1C. That is 3,546 stored cycles, 7,092 measurements and 30 rejected rows.

![Capacity retention for four cells, with and without the flagged cycles](docs/img/fade_raw_vs_clean.png)

The raw curves are full of one-cycle drops of 10 to 30% that recover. They look like cycles cut short, and the data shows where they fall: the last cycle of a daily file is a spike 23% and 30% of the time in CS2_35 and CS2_36, against about 3% mid-file. About 80% of the spikes are mid-file, so dropping boundary cycles would not have been enough. I do not know what causes the mid-file ones.

| Cell | First cycle below 80% retention, all cycles | Ignoring flagged cycles |
|---|---|---|
| CS2_33 | 86 | 552 |
| CS2_34 | 274 | 530 |
| CS2_35 | 332 | 596 |
| CS2_36 | 97 | 538 |

Raw, one spike sets the number and the four near-identical cells look very different. With the flagged cycles ignored they land between 530 and 596. The 0.5C and 1C cells overlap until about cycle 600, so four cells say nothing about discharge rate.

### How the dip threshold was chosen

The first version flagged a cycle only if it was under 60% of both neighbours. It flagged 8 cycles of 3,546 and missed most spikes. The current rule compares each cycle to a rolling median of its cell, and the threshold comes from the data:

<p>
<img src="docs/img/ratio_histogram.png" width="48%" alt="Histogram of capacity divided by rolling median">
<img src="docs/img/threshold_curve.png" width="48%" alt="Cycles flagged against threshold">
</p>

Normal cycles sit within about 2% of their rolling median (5th to 95th percentile: 0.985 to 1.013). The number of flags barely moves between 0.95 (112) and 0.90 (104), then falls away, so `dip` is "under 90% of the rolling median over 11 cycles". It flags 104 cycles. Together with 15 gaps that is the 119 flagged rows. The threshold comes from four cells of one lab and one tester, so recheck it when another lab is loaded.

![Each cell with the cycles suspect() flags in red](docs/img/suspect_overlay.png)

### The notebooks, run

These are the two notebooks in [`notebooks/`](notebooks), executed against the database and rendered to a page. The project has no application UI, so this is what a user sees.

<p>
<img src="docs/img/notebook_capacity_fade.png" width="48%" alt="capacity_fade notebook after running">
<img src="docs/img/notebook_suspect_cells.png" width="48%" alt="suspect_cells notebook after running">
</p>

## Metrics

| | |
|---|---|
| Tests | 47 passing, 98% line coverage (`pytest --cov=cellbase`) |
| Python source | 387 lines in `cellbase/`, plus a 77-line schema |
| Test code | 444 lines |
| Real data loaded | 4 cells, 3,546 cycles, 7,092 measurements, 30 rejected rows (all `out_of_range`) |
| Database size | 9.1 MB for those 4 cells (`pg_database_size`) |

## Benchmarks

`python benchmarks/run.py CS2_33.zip CS2_34.zip CS2_35.zip CS2_36.zip` on an empty database. Machine: a 4-vCPU, 16 GB container, PostgreSQL 16 on the same machine, Python 3.13. Import times are one run each, not averaged, and the machine was doing other work at times, so read them as rough.

| File | Cycles stored | Read the zip | Load into Postgres | Load again (skipped) |
|---|---|---|---|---|
| CS2_33.zip | 866 | 30.8 s | 0.24 s | 0.000 s |
| CS2_34.zip | 775 | 28.4 s | 0.23 s | 0.001 s |
| CS2_35.zip | 932 | 24.4 s | 0.23 s | 0.001 s |
| CS2_36.zip | 973 | 20.8 s | 0.24 s | 0.001 s |

| Client call (median of 20 runs, 3,546 rows) | Time |
|---|---|
| `cells()` | 2.1 ms |
| `capacity()` | 12.7 ms |
| `suspect()` | 11.9 ms |

**Reading the Excel files is the bottleneck.** The database load is about 1% of a first import. The CLI therefore hashes the file and asks the database before reading it: repeating an import of the already-loaded CS2_35 takes 0.54 s end to end, including Python start-up (one run), against about 30 s when the file was read first. The check runs again inside the load transaction, so two imports racing on one file still write it once.

## Design decisions

| Decision | Chosen | Instead of | Why |
|---|---|---|---|
| Unit of import for CALCE | The zip (one cell) | One Excel file | `Cycle_Index` restarts at 1 in every daily file, so cycle numbers only exist after sorting files by date |
| Capacity per cycle | End-of-cycle running total minus the previous one | Reading the column as is | `Discharge_Capacity(Ah)` is a running total within a file (about 54 Ah at cycle 50 of a 1.1 Ah cell) |
| Units | Read from the column header, stored canonical, original kept | Assume Ah | A wrong unit can't be seen in the number |
| Bad data | Rejected with a reason, or flagged | Cleaned quietly | A researcher must be able to see what was dropped |
| Zero capacity | Rejected as "no discharge happened" | Stored as 0 | Four cycles in CS2_35 had exactly 0.0 Ah, which would have put false drops in every fade curve |
| Duplicates | File hash plus importer version, one transaction per file, hash checked before the file is read | Row-level upserts | A fixed importer replaces its old rows; a crash leaves nothing half-loaded; a repeat import costs half a second, not thirty |
| Allowed ranges | In the `quantity` table | In Python code | One source of truth, changeable without a code change |
| Dip check | Rolling median, threshold from the data | Compare with two neighbours | Catches runs of low cycles; see above |
| Raw time series | Not stored yet. Planned: Parquet files with a pointer row | All in Postgres | Severson alone is several GB of per-second data. Not built |
| JupyterHub | The Littlest JupyterHub on one VM, planned | Zero-to-JupyterHub | The same job without running Kubernetes. Not built |

```mermaid
flowchart TD
  Q["What is being stored?"] -->|"one value per cycle<br/>(capacity, energy)"| PG[("PostgreSQL, built")]
  Q -->|"raw curves, large"| PQ["Parquet file plus a pointer row<br/>(planned)"]
  Q2["A value looks wrong"] -->|"cannot be converted or is impossible<br/>(bad unit, NaN, out of range)"| RJ["Rejected at load, with a reason"]
  Q2 -->|"possible but suspicious<br/>(dip, gap, over rated)"| FL["Stored, and flagged on request"]
```

## What can go wrong, and what happens

| Failure | Result |
|---|---|
| Unknown unit, or a unit of the wrong kind (volts for capacity) | Measurement rejected, `bad_unit` |
| NaN or infinite value | Rejected, `not_finite` |
| Value outside the quantity's range | Rejected, `out_of_range` |
| Cycle number repeats or goes backwards | Cycle rejected, `cycle_order` |
| Unknown quantity name | Rejected, `unknown_quantity` |
| Crash while loading | Transaction rolls back, nothing written |
| Same file loaded twice | Second load skipped |
| Newer importer version, same file | Old rows replaced in the same transaction |
| Same cell stored with a different chemistry | `ConflictError`, nothing written |
| Unsupported CALCE cell, missing column, file name without a date | The file is refused with a clear error |

## Limits

- Only CALCE has been run on real files, and only CS2_35, 33, 34 and 36. CS2_37 and CS2_38 use the same layout on paper and are untested.
- The NASA importer's expected layout comes from my memory of the dataset. The CALCE work showed that memory was wrong in three places, so treat NASA output as untrusted until it has been run on a real file.
- No comparison across labs has been run on real data, because only one lab is loaded.
- A cycle cut in two by a file boundary shows as two low cycles. The dip check flags some of them, but the cause of the mid-file spikes is not known.
- Only CALCE types 1 and 2 (constant 0.5C or 1C cycling) are supported. Other CS2 cells use varying currents or partial cycles, so their per-cycle capacity isn't comparable, and the importer refuses them.
- Rated capacity, chemistry and charge rate are set in each importer from the lab's published description, not read from the files.

## Roadmap

1. Run the NASA importer on a real file and correct it.
2. Severson importer, with raw curves as Parquet.
3. Deploy on one VM with The Littlest JupyterHub, and write the steps down once they have been tested.
4. Recheck the dip threshold when a second lab is loaded.
5. Offer the converters to batteryarchive.org.

## Data and citation

No lab data is in this repository. CALCE's data and terms of use are at [calce.umd.edu/battery-data](https://calce.umd.edu/battery-data). They ask that publications using the data cite the CALCE articles listed on that page.

## Layout

```text
cellbase/            client, checks, loading, validation, units, schema.sql
cellbase/importers/  one file per lab: nasa.py, calce.py
notebooks/           capacity_fade, suspect_cells
benchmarks/run.py    import and query timings
docs/figures.py      draws the figures above from the database
docs/milestones/     what each stage covered and what it found
tests/               pytest, needs a PostgreSQL database (CELLBASE_TEST_DSN)
```

Run the tests with `CELLBASE_TEST_DSN="dbname=cellbase_test" pytest`.
