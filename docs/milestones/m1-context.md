# M1: schema and shared core

## What this milestone is

The place every importer writes to, and the rules for what counts as a valid
row. No lab data yet. Tested with small hand-made batches.

## Why first

The NASA, CALCE and Severson files all look different. If each importer
invented its own checks and its own way of avoiding duplicates, the
results could not be compared. So the checking, unit conversion and loading
are written once here, and an importer only has to produce a `Batch`.

## Pieces

- `cellbase/schema.sql`: tables from the design, plus a `quantity` table that
  holds each quantity's canonical unit and its allowed range. Validation
  reads the ranges from there, so they live in one place.
- `cellbase/units.py`: converts a (value, unit) pair to the canonical unit.
  Unknown unit or wrong kind of unit raises `UnitError`.
- `cellbase/model.py`: `Batch` and `Cycle`, the shape an importer returns.
- `cellbase/validate.py`: splits a batch into good measurements and rejects,
  each reject with a reason code.
- `cellbase/load.py`: writes one file in one transaction and returns a `Report`.
- `cellbase/db.py`: connection and schema setup.

## Rules

- Values are stored in the quantity's canonical unit. The unit the lab used
  is kept in `orig_unit`.
- A bad measurement is rejected and listed. It is never fixed quietly.
- Same file hash and same importer version: skipped.
  Same hash, newer importer version: old rows for that file are replaced.
- A file either loads completely or leaves nothing behind.

## Failure points covered

| Failure | What happens |
|---|---|
| unknown unit, or a unit of the wrong kind | measurement rejected, `bad_unit` |
| NaN or infinite value | rejected, `not_finite` |
| value outside the quantity's range | rejected, `out_of_range` |
| cycle number repeats or goes backwards | cycle rejected, `cycle_order` |
| unknown quantity name | rejected, `unknown_quantity` |
| crash while loading | transaction rolls back, nothing written |
| same file loaded twice | second load skipped |

## Done when

- Loading a hand-made batch twice leaves the same row counts.
- Every failure above has a test that checks the stored result.
- A newer importer version replaces the old rows and does not add to them.

## Left out on purpose

Bulk-insert speed (one row at a time is fine for M1), raw time-series
(M4), any real lab format (M2 onwards).

## Teaching

Idempotent import and transactions.
