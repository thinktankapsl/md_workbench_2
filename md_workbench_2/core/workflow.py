"""
core/workflow.py

Defines the pipeline as an ordered list of Stage objects with explicit
dependencies. This is the same 11-stage pipeline as complete_simulation.sh,
just made introspectable so the GUI can show status, enforce ordering, and
let a user run one stage, several, or all of them.

Adding OpenMM later means adding a second list of Stage objects (or reusing
this one, since stage *meaning* doesn't change, only how each stage is
executed) — see engines/base.py.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Stage:
    id: str
    name: str
    description: str
    depends_on: Optional[str] = None  # id of prerequisite stage, or None


PIPELINE: list[Stage] = [
    Stage(
        id="make_index",
        name="1. Generate Index File",
        description="Create index.ndx, merging protein+ligand and water+ion groups.",
        depends_on=None,
    ),
    Stage(
        id="energy_minimization",
        name="2. Energy Minimization",
        description="Steepest-descent minimization of the solvated system.",
        depends_on="make_index",
    ),
    Stage(
        id="nvt_equilibration",
        name="3. NVT Equilibration",
        description="Constant volume/temperature equilibration with position restraints.",
        depends_on="energy_minimization",
    ),
    Stage(
        id="npt_equilibration",
        name="4. NPT Equilibration",
        description="Constant pressure/temperature equilibration.",
        depends_on="nvt_equilibration",
    ),
    Stage(
        id="production_md",
        name="5. Production MD",
        description="Production run using the equilibrated system.",
        depends_on="npt_equilibration",
    ),
    Stage(
        id="trajectory_processing",
        name="6. Trajectory Processing",
        description="PBC correction, clustering, centering -> final_pbc.xtc.",
        depends_on="production_md",
    ),
    Stage(
        id="analysis_rmsd",
        name="7a. RMSD",
        description="Backbone/ligand RMSD vs. the reference structure.",
        depends_on="trajectory_processing",
    ),
    Stage(
        id="analysis_rmsf",
        name="7b. RMSF",
        description="Per-residue/atom fluctuation.",
        depends_on="trajectory_processing",
    ),
    Stage(
        id="analysis_sasa",
        name="7c. SASA",
        description="Solvent-accessible surface area over time.",
        depends_on="trajectory_processing",
    ),
    Stage(
        id="analysis_hbond",
        name="7d. Hydrogen Bonds",
        description="H-bond count between two selected groups over time.",
        depends_on="trajectory_processing",
    ),
    Stage(
        id="analysis_gyrate",
        name="7e. Radius of Gyration",
        description="Compactness of the selected group over time.",
        depends_on="trajectory_processing",
    ),
]

_BY_ID = {s.id: s for s in PIPELINE}


def get_stage(stage_id: str) -> Stage:
    return _BY_ID[stage_id]


def dependency_satisfied(stage: Stage, project) -> bool:
    """A stage is runnable if it has no dependency, or its dependency is DONE."""
    if stage.depends_on is None:
        return True
    from core.project import StageStatus
    return project.status(stage.depends_on) == StageStatus.DONE


def next_runnable_stages(project) -> list[Stage]:
    """All stages whose dependencies are satisfied and that aren't already done."""
    from core.project import StageStatus
    runnable = []
    for stage in PIPELINE:
        if project.status(stage.id) == StageStatus.DONE:
            continue
        if dependency_satisfied(stage, project):
            runnable.append(stage)
    return runnable
