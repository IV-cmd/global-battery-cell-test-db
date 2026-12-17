# M3: CALCE importer

## What this milestone is

The second lab's format, written against a real file this time:
`CS2_35.zip` from CALCE (University of Maryland), downloaded and read before
any code was written.

## What the real data looks like

- A cell is a zip of one Excel file per test day (`CS2_35_10_15_10.xlsx`,
  month_day_year). Each file has an `Info` sheet, a `Channel_...` sheet with
  the Arbin tester log, and sometimes a `Statistics_...` sheet.
- `Cycle_Index` restarts at 1 in every daily file. A cell's real cycle number
  only exists once the files are put in date order.
- `Discharge_Capacity(Ah)` and `Discharge_Energy(Wh)` are running totals
  within a file, not per-cycle values (about 54 Ah at cycle 50 of a 1.1 Ah
  cell). One cycle's capacity is the total at its end minus the total at the
  end of the cycle before.
- Each column header carries its unit in brackets, so the unit is read from
  the file instead of assumed.

## Decisions

- The unit of import is the zip. One cell, one hash, one transaction, and
  cycle numbers come out right.
- Only CS2_33 to CS2_38 are supported: CALCE types 1 and 2, constant
  0.5C or 1C cycling, the same full discharge every cycle (from CALCE's
  page). Other cells use varying currents or partial cycles, so their
  per-cycle capacity is not comparable; the importer refuses them.
- Lab "CALCE", chemistry LCO, rated 1.1 Ah, charge 0.5C, discharge 0.5C or
  1C, taken from CALCE's page and set in the importer.
- Quantities stored: capacity and energy.

## Known limits

- A cycle cut in two by a file boundary shows up as one low capacity and one
  low capacity after it. Not detected here; the anomaly check in a later
  milestone should flag it.
- CS2_35's last two files (`2_4_11`, `2_10_11`) show the same capacity at
  cycle 50 (18.114 Ah running total) with different file hashes. Not
  investigated; both are loaded as they are.

## Budget

At most 5 commits including this doc, at most 350 added lines of code and
tests. Planned: doc, importer with tests, cli entry, real-file run.

## Done when

- The real `CS2_35.zip` loads, reloads as skipped, and its capacities start
  near 1.1 Ah and fall off.
- An unsupported cell or a changed column name is refused with a clear error.

## Status

Checked on the real `CS2_35.zip` (25 daily files): 936 cycles read, capacity
1.138 Ah at cycle 1 falling to 0.30 Ah. Four cycles (98, 474, 649, 836) have
exactly zero discharge, so capacity and energy for them are rejected with
a reason and those cycle numbers are missing in the database (932 cycles,
8 rejected rows). A second load is skipped. Reading the zip takes about 30
seconds, and a repeat load still reads it before skipping.

## Teaching

Units as data.
