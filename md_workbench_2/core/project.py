"""
core/project.py

Holds all state for a single MD project: input file paths, working directory,
per-stage status, and the index groups discovered after `make_ndx` runs.

This is deliberately engine-agnostic — a Project doesn't know whether it's
being driven by GROMACS or (in a future version) OpenMM. Engines read from
and write to a Project; they never own the state themselves.
"""

from __future__ import annotations

import json
import dataclasses
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
from enum import Enum


class StageStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class IndexGroup:
    """One group as reported by `gmx make_ndx` (e.g. '4  Backbone  : 1245 atoms')."""
    gid: int
    name: str
    natoms: Optional[int] = None

    def label(self) -> str:
        suffix = f" ({self.natoms} atoms)" if self.natoms is not None else ""
        return f"[{self.gid}] {self.name}{suffix}"


@dataclass
class Project:
    name: str
    root_dir: Path

    # Inputs — user-provided
    gro_file: Optional[Path] = None
    top_file: Optional[Path] = None

    # mdp files — default to bundled templates, user can override
    em_mdp: Optional[Path] = None
    nvt_mdp: Optional[Path] = None
    npt_mdp: Optional[Path] = None
    md_mdp: Optional[Path] = None

    # Engine config
    gmx_bin: str = "gmx"
    maxwarn_nvt: int = 2
    maxwarn_npt: int = 3
    maxwarn_md: int = 1
    maxwarn_index: int = 1

    # Free-form extra flags appended to every `gmx mdrun` call, e.g.
    # "-ntmpi 1 -ntomp 8 -nb gpu -pme gpu" for a single-GPU workstation.
    # Kept as one shlex-parsed string rather than a dozen individual GUI
    # fields, since hardware mapping is workstation-specific and GROMACS
    # already exposes this as flags, not mdp parameters.
    mdrun_extra_args: str = ""

    # Discovered at runtime after make_index stage runs
    index_groups: list[IndexGroup] = field(default_factory=list)

    # Per-stage user choices for analysis tools (group ids), since these are
    # entirely system-dependent and must NOT be hardcoded — the original
    # script hardcodes "4" / "13" which only happens to be correct for one
    # specific topology.
    analysis_group_choices: dict = field(default_factory=dict)
    # e.g. {"rmsd_fit": 4, "rmsd_calc": 13, "rmsf": 4, "sasa": 1,
    #       "hbond_a": 1, "hbond_b": 13, "gyrate": 1}

    # Stage status tracking, keyed by stage id
    stage_status: dict = field(default_factory=dict)

    def __post_init__(self):
        self.root_dir = Path(self.root_dir)
        self.work_dir().mkdir(parents=True, exist_ok=True)
        self.logs_dir().mkdir(parents=True, exist_ok=True)

    def work_dir(self) -> Path:
        return self.root_dir / "run"

    def logs_dir(self) -> Path:
        return self.root_dir / "logs"

    def status(self, stage_id: str) -> StageStatus:
        return StageStatus(self.stage_status.get(stage_id, StageStatus.PENDING.value))

    def set_status(self, stage_id: str, status: StageStatus):
        self.stage_status[stage_id] = status.value

    def save(self):
        """Persist project metadata (not trajectory/output data) as JSON."""
        data = {
            "name": self.name,
            "root_dir": str(self.root_dir),
            "gro_file": str(self.gro_file) if self.gro_file else None,
            "top_file": str(self.top_file) if self.top_file else None,
            "em_mdp": str(self.em_mdp) if self.em_mdp else None,
            "nvt_mdp": str(self.nvt_mdp) if self.nvt_mdp else None,
            "npt_mdp": str(self.npt_mdp) if self.npt_mdp else None,
            "md_mdp": str(self.md_mdp) if self.md_mdp else None,
            "gmx_bin": self.gmx_bin,
            "maxwarn_nvt": self.maxwarn_nvt,
            "maxwarn_npt": self.maxwarn_npt,
            "maxwarn_md": self.maxwarn_md,
            "maxwarn_index": self.maxwarn_index,
            "mdrun_extra_args": self.mdrun_extra_args,
            "index_groups": [dataclasses.asdict(g) for g in self.index_groups],
            "analysis_group_choices": self.analysis_group_choices,
            "stage_status": self.stage_status,
        }
        with open(self.root_dir / "project.json", "w") as f:
            json.dump(data, f, indent=2)

    @classmethod
    def load(cls, project_json_path: Path) -> "Project":
        with open(project_json_path) as f:
            data = json.load(f)

        def _p(key):
            return Path(data[key]) if data.get(key) else None

        proj = cls(name=data["name"], root_dir=Path(data["root_dir"]))
        proj.gro_file = _p("gro_file")
        proj.top_file = _p("top_file")
        proj.em_mdp = _p("em_mdp")
        proj.nvt_mdp = _p("nvt_mdp")
        proj.npt_mdp = _p("npt_mdp")
        proj.md_mdp = _p("md_mdp")
        proj.gmx_bin = data.get("gmx_bin", "gmx")
        proj.maxwarn_nvt = data.get("maxwarn_nvt", 2)
        proj.maxwarn_npt = data.get("maxwarn_npt", 3)
        proj.maxwarn_md = data.get("maxwarn_md", 1)
        proj.maxwarn_index = data.get("maxwarn_index", 1)
        proj.mdrun_extra_args = data.get("mdrun_extra_args", "")
        proj.index_groups = [IndexGroup(**g) for g in data.get("index_groups", [])]
        proj.analysis_group_choices = data.get("analysis_group_choices", {})
        proj.stage_status = data.get("stage_status", {})
        return proj

    def index_ndx_path(self) -> Path:
        return self.work_dir() / "index.ndx"
