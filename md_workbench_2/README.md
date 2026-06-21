# MD Workbench

A desktop GUI (PyQt6) that wraps a GROMACS molecular dynamics workflow —
index/group setup, energy minimization, NVT/NPT equilibration, production
MD, trajectory post-processing, and a five-tool analysis suite (RMSD, RMSF,
SASA, hydrogen bonds, radius of gyration) — so the whole pipeline from
`complete_simulation.sh` can be configured, run, and monitored without
hand-editing shell scripts or `.mdp` files.

It is not a simulator. It shells out to a real `gmx` install, streams its
output live, and parses its results. **GROMACS itself is not bundled** —
install it separately and point the app at it.

## What this fixes vs. the original script

The original `complete_simulation.sh` works, but hardcodes several things
that are specific to one particular system: index group numbers (`4`, `13`,
`1`) piped into `rms`/`rmsf`/`sasa`/`hbond`/`gyrate`, fixed `maxwarn` values,
and `.mdp` parameters baked into static files. This app keeps the same
11-stage pipeline and the same `gmx` invocations, but:

- runs `make_ndx` once and parses its real group list, so every analysis
  tool's dropdown shows actual group names/atom counts instead of asking
  you to guess numbers;
- exposes every `.mdp` parameter that's reasonable to change per-run
  (steps, dt, temperature, pressure, thermostat, barostat, cutoffs, restraint
  toggle) as form fields, regenerating the `.mdp` file before each `grompp`;
- makes `maxwarn` and GPU/thread `mdrun` flags (`-ntmpi`, `-ntomp`, `-nb gpu`,
  `-pme gpu`, …) per-project settings instead of constants;
- tracks stage status (pending/running/done/failed) with dependency
  ordering, so a stage cannot be run before its prerequisite has succeeded;
- saves all of this as `project.json`, so a project can be closed and
  reopened mid-pipeline.

## Requirements

- Python 3.10+
- [GROMACS](https://www.gromacs.org/) installed separately, with `gmx` on
  your `PATH` (or point the "gmx executable" field at a full path / a small
  wrapper script that does `module load gromacs; exec gmx "$@"` on an HPC
  system)
- `pip install -r requirements.txt` (PyQt6, matplotlib)

## Running it

```bash
pip install -r requirements.txt
python main.py
```

## Using it

1. **Project** — set a working directory, point at your `.gro` and `.top`
   files, set the `gmx` executable/wrapper, and `maxwarn` per stage. Inputs
   are copied into the project's `run/` directory as `gromacs.gro` /
   `gromacs.top` so every later command can refer to them by a short,
   predictable path.
2. **Index / Groups** — runs the two `make_ndx` calls from the script
   (merge protein+ligand, merge water+ions). The discovered groups then
   populate every dropdown on the Analysis page.
3. **Energy Minimization / NVT / NPT / Production MD** — each page is a
   parameter form; "Write .mdp" regenerates the file, "Run" does
   `grompp` + `mdrun` and streams output to the Job Log dock at the bottom.
4. **Post-Processing** — the five `trjconv` calls (whole → cluster →
   nojump → center → mol/compact) producing `final_pbc.xtc`.
5. **Analysis** — five tabs (RMSD/RMSF/SASA/H-bonds/Rg), each with its own
   group-selection dropdown(s) and an embedded, zoomable plot of the
   resulting `.xvg`.

The toolbar's **Run Full Pipeline** button runs all eleven stages in order
using whatever group/parameter choices are currently set, stopping at the
first failure.

## Architecture

```
main.py                  entry point
core/
  project.py              Project state (paths, status, index groups, project.json persistence)
  workflow.py              the 11-stage pipeline as an explicit dependency graph
  job_runner.py             QProcess wrapper (subprocess) + a callable-based runner for future in-process engines
engines/
  base.py                  SimulationEngine plugin interface (Step/JobSpec)
  gromacs_engine.py         every `gmx` invocation, parameterized from Project
config/
  mdp_templates.py          parameterized .mdp generators
  default_mdp/               static reference .mdp files
analysis/
  xvg.py                    .xvg parser (title/labels/legends/columns)
ui/
  main_window.py             navigation, theming, the shared job-execution loop
  theme.py                   dark/light QSS
  pages/                     one file per pipeline stage
  widgets/                   log console, plot widget, status badge
tests/                      pytest unit tests for the backend (no GUI/display needed)
```

The GUI never calls `gmx` directly — every page asks `engine.build_job(stage_id, project)`
for a `JobSpec` (a list of `Step`s: command + stdin + label), and hands it to
`MainWindow.run_stage()`, which runs each step through `SubprocessJobRunner`,
streams output to the shared log, and updates `project.stage_status`. Adding
a second engine (OpenMM is the obvious next one — see `engines/base.py`)
means writing a new `SimulationEngine` subclass and using
`core/job_runner.py`'s `CallableJobRunner` instead of the subprocess one,
without touching any page.

## Testing

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Tests cover the engine's command-building (every `gmx` call matches the
original script's flags/stdin, with overrides respected), `.mdp` generation,
`.xvg` parsing, the workflow dependency graph, and `Project` save/load —
all pure Python, no display required. GUI wiring itself was checked with a
headless integration run (`QT_QPA_PLATFORM=offscreen`) against a mock `gmx`
binary, exercising the full 11-stage pipeline including index-group
discovery feeding the Analysis page dropdowns; that script isn't part of
the test suite since it depends on a fake binary rather than asserting
behavior, but the same approach is a reasonable way to dry-run the app
without a GROMACS install.

## Known limitations / next steps

- GROMACS only; the OpenMM engine described in the original feature list is
  not implemented, though `engines/base.py` and `core/job_runner.py` are
  structured so it can be added without restructuring the GUI.
- No structure preparation (PDBFixer/Open Babel/RDKit), topology generation,
  solvation, or ion-addition modules — this app starts from an
  already-solvated, already-topologized `.gro`/`.top` pair, same as
  `complete_simulation.sh` does.
- No embedded molecular viewer (NGL/py3Dmol) yet.
- No PDF/HTML report generation yet — plots can be saved as PNG from the
  toolbar on each plot widget.
- Single GROMACS job at a time; no job queue for running multiple
  projects concurrently.
- Packaging (PyInstaller/etc. for distributable binaries) isn't set up —
  currently run from source with `python main.py`.
