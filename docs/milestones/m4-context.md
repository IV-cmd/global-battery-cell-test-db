# M4: client and data checks

## What this milestone is

The part a researcher touches: a small Python client that returns pandas
DataFrames, and a set of checks that flag cells whose data looks wrong.
Notebooks and the deployment come after this.

## Why now

NASA and CALCE are both in the database, so a comparison across labs can
be asked for. Severson is not (see below), and the client does not depend
on it: any lab that loads through `load()` shows up automatically.

## Pieces

- `cellbase/client.py`:
  - `cells(conn)`: one row per cell with lab, chemistry, rating, cycle count.
  - `capacity(conn, lab=None, chemistry=None)`: one row per cycle with
    capacity in Ah and `retention`, capacity divided by the rated capacity.
- `cellbase/checks.py`: `suspect(df)` takes the output of `capacity` and
  returns the rows that look wrong, each with a reason:
  - `gap`: cycle numbers are missing before this cycle.
  - `dip`: capacity is under 90% of the cell's rolling median over 11
    cycles (a cycle cut short, or a bad reading). Needs at least 6 cycles to
    judge.
  - `over_rated`: capacity is over 1.5 times the rated capacity.
- Packaging: `pip install .` in a clean environment works and the client
  can be imported.

## Rules

- The client only reads. It never changes data.
- Checks flag, they never drop or fix anything.
- Stored values are already in canonical units, so no conversion happens
  in the client.

## Not done: Severson importer

The Severson (MIT/Stanford/Toyota) files could not be reached from the
build environment, and each batch file is several GB. No importer was
written because the layout would have been guessed. It can be added later
as one more file in `importers/` without changing the client.

## Budget

At most 5 commits including this doc, at most 350 added lines of code and
tests. Planned: doc, client, checks, packaging check on the real database.

## Done when

- `capacity()` on the real CS2_35 data returns 932 rows and `suspect()`
  flags the four gaps from the zero-discharge cycles.
- A fresh virtual environment can `pip install .` and import `cellbase.client`.

## Teaching

Why the client does not hide what the data looks like (flag, don't fix).
