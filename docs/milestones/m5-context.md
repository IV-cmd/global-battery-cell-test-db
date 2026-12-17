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

## Teaching

Reading a result before trusting it: what the plot does and doesn't show.
