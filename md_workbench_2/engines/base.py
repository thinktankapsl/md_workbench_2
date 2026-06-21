"""
engines/base.py

The plugin interface every simulation engine implements. A GUI page never
calls `gmx` directly — it asks the active engine "what's the command (or
callable) for stage X", and the engine answers. Swapping GROMACS for OpenMM
later is a matter of writing a new class here, not touching the UI.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Callable


@dataclass
class Step:
    """One subprocess call. Several Steps in sequence make up a stage
    (e.g. `make_index` is two separate `gmx make_ndx` invocations, exactly
    as in the original script)."""
    cmd: list[str]
    stdin_text: Optional[str] = None
    cwd: Optional[Path] = None
    label: Optional[str] = None  # shown above this step's output in the log


@dataclass
class JobSpec:
    """What a stage resolves to. Either `steps` (subprocess-based, run in
    order, abort on first non-zero exit) or `callable` is used — not both.

    `steps` is how GROMACS works today. `callable` exists for a future
    in-process engine (OpenMM has no executable to shell out to — it's a
    Python API) to plug into the same job-runner machinery."""
    steps: list[Step] = field(default_factory=list)
    callable: Optional[Callable[[Callable[[str], None]], int]] = None


class SimulationEngine(ABC):
    """Implemented per-backend. GROMACS today; OpenMM is the obvious next one."""

    name: str = "base"

    @abstractmethod
    def build_job(self, stage_id: str, project) -> JobSpec:
        """Translate a workflow stage into something a JobRunner can execute."""
        raise NotImplementedError

    @abstractmethod
    def parse_index_groups(self, output_text: str) -> list:
        """Parse this engine's index/group listing output (used to populate
        analysis group dropdowns instead of hardcoding group numbers)."""
        raise NotImplementedError
