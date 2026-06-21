"""
engines/gromacs_engine.py

This is complete_simulation.sh, restructured: every `gmx` invocation from
the original script appears here, but:

  - paths are parameterized from the Project instead of hardcoded
    (gromacs.gro, gromacs.top, ...)
  - maxwarn values are configurable per project instead of fixed
    (1 / 2 / 3 in the original)
  - analysis tool group selections (the "4", "13", "1" piped into
    rms/rmsf/sasa/hbond/gyrate) are read from `project.analysis_group_choices`
    instead of being hardcoded. Those numbers are specific to whatever
    index.ndx groups exist for a *particular* system — hardcoding them is
    the single most fragile part of the original script, since group 13
    being "the ligand" is true only for the system it was written against.
    This engine parses the real group list after make_index runs and the
    GUI lets the user pick from it.
"""

from __future__ import annotations

import re
import shlex
from pathlib import Path

from engines.base import SimulationEngine, JobSpec, Step
from core.project import IndexGroup


class GromacsEngine(SimulationEngine):
    name = "gromacs"

    # ---- helpers -----------------------------------------------------

    def _gmx(self, project) -> str:
        return project.gmx_bin or "gmx"

    def _cwd(self, project) -> Path:
        return project.work_dir()

    def _mdrun_cmd(self, project, deffnm: str, extra: list[str] | None = None) -> list[str]:
        cmd = [self._gmx(project), "mdrun", "-deffnm", deffnm]
        if extra:
            cmd += extra
        if project.mdrun_extra_args.strip():
            cmd += shlex.split(project.mdrun_extra_args)
        return cmd

    def _group_choice(self, project, key: str, default: int) -> int:
        return int(project.analysis_group_choices.get(key, default))

    # ---- main dispatch -------------------------------------------------

    def build_job(self, stage_id: str, project) -> JobSpec:
        builder = getattr(self, f"_stage_{stage_id}", None)
        if builder is None:
            raise ValueError(f"GromacsEngine has no builder for stage '{stage_id}'")
        return builder(project)

    # ---- stage 1: index file -------------------------------------------

    def _stage_make_index(self, project) -> JobSpec:
        gmx = self._gmx(project)
        gro = str(project.gro_file)
        ndx = str(project.index_ndx_path())

        step1 = Step(
            cmd=[gmx, "make_ndx", "-f", gro, "-o", ndx],
            stdin_text="1 | 13\nq\n",
            cwd=self._cwd(project),
            label="make_ndx (1/2): merge protein + ligand group",
        )
        step2 = Step(
            cmd=[gmx, "make_ndx", "-f", gro, "-n", ndx, "-o", ndx],
            stdin_text="14 | 15 | 16\nname 20 water_ions\nq\n",
            cwd=self._cwd(project),
            label="make_ndx (2/2): merge water + ion groups, rename",
        )
        return JobSpec(steps=[step1, step2])

    # ---- stage 2-5: EM / NVT / NPT / production ------------------------

    def _stage_energy_minimization(self, project) -> JobSpec:
        gmx = self._gmx(project)
        cwd = self._cwd(project)
        grompp = Step(
            cmd=[
                gmx, "grompp",
                "-f", str(project.em_mdp),
                "-c", str(project.gro_file),
                "-p", str(project.top_file),
                "-o", "em.tpr",
                "-maxwarn", str(project.maxwarn_index),
            ],
            cwd=cwd,
            label="grompp (em)",
        )
        mdrun = Step(
            cmd=self._mdrun_cmd(project, "em", extra=["-v"]),
            cwd=cwd,
            label="mdrun (em)",
        )
        return JobSpec(steps=[grompp, mdrun])

    def _stage_nvt_equilibration(self, project) -> JobSpec:
        gmx = self._gmx(project)
        cwd = self._cwd(project)
        grompp = Step(
            cmd=[
                gmx, "grompp",
                "-f", str(project.nvt_mdp),
                "-c", "em.gro",
                "-r", "em.gro",
                "-p", str(project.top_file),
                "-n", str(project.index_ndx_path()),
                "-o", "nvt.tpr",
                "-maxwarn", str(project.maxwarn_nvt),
            ],
            cwd=cwd,
            label="grompp (nvt)",
        )
        mdrun = Step(cmd=self._mdrun_cmd(project, "nvt"), cwd=cwd, label="mdrun (nvt)")
        return JobSpec(steps=[grompp, mdrun])

    def _stage_npt_equilibration(self, project) -> JobSpec:
        gmx = self._gmx(project)
        cwd = self._cwd(project)
        grompp = Step(
            cmd=[
                gmx, "grompp",
                "-f", str(project.npt_mdp),
                "-c", "nvt.gro",
                "-t", "nvt.cpt",
                "-r", "nvt.gro",
                "-p", str(project.top_file),
                "-n", str(project.index_ndx_path()),
                "-o", "npt.tpr",
                "-maxwarn", str(project.maxwarn_npt),
            ],
            cwd=cwd,
            label="grompp (npt)",
        )
        mdrun = Step(cmd=self._mdrun_cmd(project, "npt"), cwd=cwd, label="mdrun (npt)")
        return JobSpec(steps=[grompp, mdrun])

    def _stage_production_md(self, project) -> JobSpec:
        gmx = self._gmx(project)
        cwd = self._cwd(project)
        grompp = Step(
            cmd=[
                gmx, "grompp",
                "-f", str(project.md_mdp),
                "-c", "npt.gro",
                "-t", "npt.cpt",
                "-p", str(project.top_file),
                "-n", str(project.index_ndx_path()),
                "-o", "md.tpr",
                "-maxwarn", str(project.maxwarn_md),
            ],
            cwd=cwd,
            label="grompp (md)",
        )
        mdrun = Step(cmd=self._mdrun_cmd(project, "md"), cwd=cwd, label="mdrun (md)")
        return JobSpec(steps=[grompp, mdrun])

    # ---- stage 6: trajectory post-processing ----------------------------

    def _stage_trajectory_processing(self, project) -> JobSpec:
        gmx = self._gmx(project)
        cwd = self._cwd(project)
        topol, traj, prefix = "md.tpr", "md.xtc", "fixed"

        steps = [
            Step(
                cmd=[gmx, "trjconv", "-s", topol, "-f", traj,
                     "-o", f"{prefix}_whole.xtc", "-pbc", "whole"],
                stdin_text="0\n",
                cwd=cwd, label="trjconv: -pbc whole",
            ),
            Step(
                cmd=[gmx, "trjconv", "-s", topol, "-f", f"{prefix}_whole.xtc",
                     "-o", f"{prefix}_cluster.xtc", "-pbc", "cluster"],
                stdin_text="1\n0\n",
                cwd=cwd, label="trjconv: -pbc cluster",
            ),
            Step(
                cmd=[gmx, "trjconv", "-s", topol, "-f", f"{prefix}_cluster.xtc",
                     "-o", f"{prefix}_cluster_nojump.xtc", "-pbc", "nojump"],
                stdin_text="0\n",
                cwd=cwd, label="trjconv: -pbc nojump",
            ),
            Step(
                cmd=[gmx, "trjconv", "-s", topol, "-f", f"{prefix}_cluster_nojump.xtc",
                     "-o", f"{prefix}_center.xtc", "-center"],
                stdin_text="1\n0\n",
                cwd=cwd, label="trjconv: -center",
            ),
            Step(
                cmd=[gmx, "trjconv", "-s", topol, "-f", f"{prefix}_center.xtc",
                     "-o", "final_pbc.xtc", "-pbc", "mol", "-ur", "compact"],
                stdin_text="0\n",
                cwd=cwd, label="trjconv: -pbc mol -ur compact",
            ),
        ]
        return JobSpec(steps=steps)

    # ---- stage 7: analysis ----------------------------------------------
    # Defaults mirror the original script (4/13/1) but are overridable via
    # project.analysis_group_choices, and the GUI populates real options
    # from the parsed index group list rather than asking the user to
    # guess at numbers.

    def _stage_analysis_rmsd(self, project) -> JobSpec:
        gmx = self._gmx(project)
        fit = self._group_choice(project, "rmsd_fit", 4)
        calc = self._group_choice(project, "rmsd_calc", 13)
        step = Step(
            cmd=[gmx, "rms", "-s", "md.tpr", "-f", "final_pbc.xtc", "-o", "rmsd.xvg"],
            stdin_text=f"{fit}\n{calc}\n",
            cwd=self._cwd(project),
            label=f"gmx rms (fit group {fit}, calc group {calc})",
        )
        return JobSpec(steps=[step])

    def _stage_analysis_rmsf(self, project) -> JobSpec:
        gmx = self._gmx(project)
        group = self._group_choice(project, "rmsf", 4)
        step = Step(
            cmd=[gmx, "rmsf", "-s", "md.tpr", "-f", "final_pbc.xtc", "-o", "rmsf.xvg"],
            stdin_text=f"{group}\n",
            cwd=self._cwd(project),
            label=f"gmx rmsf (group {group})",
        )
        return JobSpec(steps=[step])

    def _stage_analysis_sasa(self, project) -> JobSpec:
        gmx = self._gmx(project)
        group = self._group_choice(project, "sasa", 1)
        step = Step(
            cmd=[gmx, "sasa", "-s", "md.tpr", "-f", "final_pbc.xtc", "-o", "sasa.xvg"],
            stdin_text=f"{group}\n",
            cwd=self._cwd(project),
            label=f"gmx sasa (group {group})",
        )
        return JobSpec(steps=[step])

    def _stage_analysis_hbond(self, project) -> JobSpec:
        gmx = self._gmx(project)
        a = self._group_choice(project, "hbond_a", 1)
        b = self._group_choice(project, "hbond_b", 13)
        step = Step(
            cmd=[gmx, "hbond", "-s", "md.tpr", "-f", "final_pbc.xtc",
                 "-num", "hbond.xvg", "-r", "0.35", "-a", "120", "-tu", "ns"],
            stdin_text=f"{a}\n{b}\n",
            cwd=self._cwd(project),
            label=f"gmx hbond (groups {a}, {b})",
        )
        return JobSpec(steps=[step])

    def _stage_analysis_gyrate(self, project) -> JobSpec:
        gmx = self._gmx(project)
        group = self._group_choice(project, "gyrate", 1)
        step = Step(
            cmd=[gmx, "gyrate", "-s", "md.tpr", "-f", "final_pbc.xtc", "-o", "gyrate.xvg"],
            stdin_text=f"{group}\n",
            cwd=self._cwd(project),
            label=f"gmx gyrate (group {group})",
        )
        return JobSpec(steps=[step])

    # ---- index group parsing --------------------------------------------

    # Matches lines like:
    #  4 Backbone             :   1245 atoms
    # 13 LIG                  :     45 atoms
    _GROUP_LINE_RE = re.compile(
        r"^\s*(\d+)\s+([A-Za-z0-9_\-\+]+)\s*:\s*(\d+)\s+atoms", re.MULTILINE
    )

    def parse_index_groups(self, output_text: str) -> list[IndexGroup]:
        groups = []
        seen = set()
        for m in self._GROUP_LINE_RE.finditer(output_text):
            gid, gname, natoms = int(m.group(1)), m.group(2), int(m.group(3))
            if gid in seen:
                continue
            seen.add(gid)
            groups.append(IndexGroup(gid=gid, name=gname, natoms=natoms))
        return sorted(groups, key=lambda g: g.gid)
