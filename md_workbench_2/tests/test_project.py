"""
tests/test_project.py
"""

from pathlib import Path

from core.project import Project, IndexGroup, StageStatus


def test_save_and_load_round_trip(tmp_path):
    project = Project(name="lysozyme_run", root_dir=tmp_path)
    project.gro_file = project.work_dir() / "gromacs.gro"
    project.top_file = project.work_dir() / "gromacs.top"
    project.mdrun_extra_args = "-ntmpi 1 -nb gpu"
    project.maxwarn_npt = 4
    project.index_groups = [IndexGroup(gid=4, name="Backbone", natoms=1245)]
    project.analysis_group_choices = {"rmsd_fit": 4, "rmsd_calc": 13}
    project.set_status("make_index", StageStatus.DONE)
    project.save()

    reloaded = Project.load(tmp_path / "project.json")

    assert reloaded.name == "lysozyme_run"
    assert reloaded.mdrun_extra_args == "-ntmpi 1 -nb gpu"
    assert reloaded.maxwarn_npt == 4
    assert reloaded.index_groups[0].name == "Backbone"
    assert reloaded.analysis_group_choices["rmsd_calc"] == 13
    assert reloaded.status("make_index") == StageStatus.DONE
    assert reloaded.status("nvt_equilibration") == StageStatus.PENDING


def test_index_group_label_formats_atom_count():
    g = IndexGroup(gid=13, name="LIG", natoms=45)
    assert g.label() == "[13] LIG (45 atoms)"


def test_work_dir_and_logs_dir_created(tmp_path):
    project = Project(name="t", root_dir=tmp_path)
    assert project.work_dir().exists()
    assert project.logs_dir().exists()
    assert project.index_ndx_path() == project.work_dir() / "index.ndx"
