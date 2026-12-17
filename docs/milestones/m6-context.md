# M6: README, benchmarks and figures

## What this milestone is

The README a stranger reads first: what the project is, how it fits
together, what it measured, and what it has not done. Everything in it comes
from a run: the benchmarks, the figures and the numbers.

## Pieces

- `benchmarks/run.py`: times import (read, load, skip) and the client queries.
- `docs/figures.py`: draws the README graphs from the database.
- `docs/img/`: the figures, plus two screenshots of the notebooks rendered
  after running them. These are notebook pages, not an application UI;
  the project has no application UI.
- `README.md`: diagrams in mermaid (architecture, import flow, schema, user
  flow, where data lives), design decisions, metrics, benchmarks, limits.
- `python -m cellbase.cli init`, so the README does not need a Python one-liner
  to create the schema.

## Rules

- No number in the README that was not measured. Where something was not
  measured, the README says so.
- Planned work is marked as planned, in the diagrams as well as the text.
- No lab data is committed. CALCE asks for citations and has its own terms
  of use; the README links to them.

## Not done

- JupyterHub deployment on a VM: there is no VM in the build environment,
  so no deployment steps are written, because they could not be tested.
- Comparison with batteryarchive.org: the site could not be reached from the
  build environment, so the README says so and compares nothing.

## Budget

At most 5 commits including this doc, at most 350 added lines of code.
Planned: doc, init command, benchmark and figure scripts with images, README.

## Done when

- Every mermaid block renders.
- Every image path in the README exists and every number in it traces to a
  run recorded in `benchmarks/run.py` output or the test suite.
