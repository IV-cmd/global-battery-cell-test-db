# M5: notebooks

## What this milestone is

Two Jupyter notebooks that use the client the way a researcher would, on
real data.

- `notebooks/capacity_fade.ipynb`: loads the cells, plots capacity retention
  against cycle number, one line per cell, and prints a short table of
  cycles to 80% retention.
- `notebooks/suspect_cells.ipynb`: runs `suspect()`, lists what it flags, and
  marks the flagged cycles on the curves so a person can judge each one.

## Why

The database is only useful if the first question a researcher asks can be
answered in a few lines. The notebooks are also the check that the client
reads naturally.

## Data

Four real CALCE cells, loaded with the CLI: CS2_33 and CS2_34 (0.5C
discharge) and CS2_35 and CS2_36 (1C discharge). All are LCO, so the
comparison is discharge rate within one lab, not across labs. A comparison
across labs and chemistries needs NASA or another lab loaded from a real
file, and that has not happened yet. The notebooks use `capacity()`, which
already spans labs, so they will show other labs without edits.

## Rules

- Notebooks hold no logic of their own beyond plotting; everything else is
  the client or the checks.
- The database address comes from `CELLBASE_DSN`, never written in a notebook.
- Committed notebooks have their outputs cleared.
- Each notebook runs top to bottom with no errors against the loaded data.

## Budget

At most 5 commits including this doc, at most 350 added lines.

## Done when

- Both notebooks execute without errors against the four-cell database.
- The fade plot shows the cells separating by discharge rate, or the doc
  records that they did not.

## Status

Both notebooks run top to bottom on four real CALCE cells (866, 775, 932
and 973 stored cycles). What the plots show, and what they don't:

- The cells do not separate by discharge rate. The 0.5C cells (CS2_33, 34)
  and the 1C cells (CS2_35, 36) fade along the same band until about cycle
  600, then spread. Four cells are too few to say anything about rate.
- The curves are full of one-cycle downward spikes of 10 to 30%. They look
  like cycles cut by a file boundary or an interrupted test. `suspect()` only
  flags the worst of them (dips under 60%) and the cycle after each gap, so
  most spikes are not flagged. The 60% threshold is too loose for this data
  and needs tuning, or a better rule.
- Because of the spikes, "first cycle below 80%" is not a trustworthy
  number here: CS2_33 reads 86 and CS2_36 reads 97, both set by a spike and
  not by fade.
- `docs/img/capacity_fade.png` is the fade plot from the first notebook.

## Teaching

Reading a result before trusting it: what the plot does and doesn't show.
