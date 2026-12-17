# M2: NASA importer

## What this milestone is

The first real file format going through the M1 core. NASA Ames publishes
Li-ion aging data as `.mat` files (B0005, B0006, B0007, B0018, ...), each one
cell cycled to end of life.

## Why it comes first

It is small and well documented, so if the M1 schema is wrong it shows up
here cheaply, before CALCE and Severson.

## Pieces

- `cellbase/importers/nasa.py`: `read(path) -> Batch`. Keeps the discharge
  cycles and writes one row per cycle: `capacity` (Ah) and mean `temperature`
  (C). Charge and impedance cycles are skipped.
- `cellbase/cli.py`: `python -m cellbase.cli nasa FILE...` hashes the file,
  loads it, prints the report. Nothing else.
- Tests with a small `.mat` file built in the test to the same layout.

## Layout I am relying on (confirm on the real file before M2 is done)

The `.mat` holds one struct named after the file. Its `cycle` field is an
array; each element has `type` (`charge`, `discharge`, `impedance`),
`ambient_temperature` and a `data` struct. A discharge `data` has
`Capacity` (Ah) and `Temperature_measured` (C) arrays. The cycle number is
the position among discharge cycles.

## Rules

- A missing field or a file that is not a NASA struct fails the whole file
  with a clear error. Nothing is written.
- Cell label is the file name, lab is "NASA Ames", chemistry is LCO,
  rated capacity is 2.0 Ah. These are set in the importer, not guessed
  from the data.

## Budget

At most 5 commits including this doc, at most 350 added lines of code,
SQL, tests and CI. Planned: doc, importer, cli, tests, real-file check.

## Done when

- A real NASA cell loads, reloads as "skipped", and gives a rejects report.
- The real file's layout matches the one above, or this doc is corrected.

## Status

Closed without the real-file check. The importer is tested only on a small
`.mat` built in the tests to the layout above, which comes from the
dataset's documentation as I remember it. Nobody has run it on a real NASA
file yet. Do that before trusting any number it produces.

## Left out on purpose

Voltage and current curves, impedance cycles, charge cycles (raw series
is M4).

## Teaching

One adapter per source, shared pipeline.
