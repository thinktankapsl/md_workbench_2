"""
tests/test_gromacs_engine.py

Checks that every stage builds the same gmx invocations as
complete_simulation.sh (same flags, same stdin), parameterized instead of
hardcoded, plus that user-supplied group choices and mdrun hardware flags
are actually respected.
"""

import tempfile
from pathlib import Path

import pytest

from core.project import Project
from engines.gromacs_engine import GromacsEngine


@pytest.fixture
def project(tmp_path):
    p = Project(name="test", root_dir=tmp_path)
    p.gro_file = p.work_dir() / "gromacs.gro"
    p.top_file = p.work_dir() / "gromacs.top"
    return p


@pytest.fixture
def engine():
    return GromacsEngine()


def test_make_index_matches_script(engine, project):
    job = engine.build_job("make_index", project)
    assert len(job.steps) == 2
    assert job.steps[0].cmd[:3] == ["gmx", "make_ndx", "-f"]
    assert job.steps[0].stdin_text == "1 | 13\nq\n"
    assert job.steps[1].stdin_text == "14 | 15 | 16\nname 20 water_ions\nq\n"
    assert "-n" in job.steps[1].cmd


def test_em_uses_configured_maxwarn(engine, project):
    project.maxwarn_index = 5
    job = engine.build_job("energy_minimization", project)
    grompp_cmd = job.steps[0].cmd
    assert "-maxwarn" in grompp_cmd
    assert grompp_cmd[grompp_cmd.index("-maxwarn") + 1] == "5"
    assert job.steps[1].cmd[:2] == ["gmx", "mdrun"]
    assert "-deffnm" in job.steps[1].cmd and "em" in job.steps[1].cmd


def test_mdrun_extra_args_applied_to_every_stage(engine, project):
    project.mdrun_extra_args = "-ntmpi 1 -ntomp 8 -nb gpu -pme gpu"
    for stage_id in ("energy_minimization", "nvt_equilibration", "npt_equilibration", "production_md"):
        job = engine.build_job(stage_id, project)
        mdrun_step = job.steps[-1]
        for flag in ["-ntmpi", "1", "-ntomp", "8", "-nb", "gpu", "-pme", "gpu"]:
            assert flag in mdrun_step.cmd, f"{flag} missing from {stage_id} mdrun command"


def test_trajectory_processing_chains_five_trjconv_calls(engine, project):
    job = engine.build_job("trajectory_processing", project)
    assert len(job.steps) == 5
    assert job.steps[-1].cmd[-4:] == ["-pbc", "mol", "-ur", "compact"]
    assert "final_pbc.xtc" in job.steps[-1].cmd
    assert job.steps[0].stdin_text == "0\n"
    assert job.steps[1].stdin_text == "1\n0\n"


def test_analysis_uses_default_groups_when_unset(engine, project):
    job = engine.build_job("analysis_rmsd", project)
    assert job.steps[0].stdin_text == "4\n13\n"


def test_analysis_uses_overridden_groups(engine, project):
    project.analysis_group_choices = {"rmsd_fit": 1, "rmsd_calc": 7}
    job = engine.build_job("analysis_rmsd", project)
    assert job.steps[0].stdin_text == "1\n7\n"


def test_analysis_hbond_flags_match_script(engine, project):
    job = engine.build_job("analysis_hbond", project)
    cmd = job.steps[0].cmd
    assert "-r" in cmd and cmd[cmd.index("-r") + 1] == "0.35"
    assert "-a" in cmd and cmd[cmd.index("-a") + 1] == "120"
    assert "-tu" in cmd and cmd[cmd.index("-tu") + 1] == "ns"


def test_parse_index_groups_extracts_gid_name_atoms(engine):
    sample_output = """
Reading structure file
  0 System              : 50000 atoms
  1 Protein             :  1245 atoms
 13 LIG                 :    45 atoms
 14 SOL                 : 48000 atoms
"""
    groups = engine.parse_index_groups(sample_output)
    by_gid = {g.gid: g for g in groups}
    assert by_gid[1].name == "Protein"
    assert by_gid[1].natoms == 1245
    assert by_gid[13].name == "LIG"
    assert by_gid[13].natoms == 45


def test_unknown_stage_raises(engine, project):
    with pytest.raises(ValueError):
        engine.build_job("not_a_real_stage", project)
