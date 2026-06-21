"""
tests/test_workflow.py
"""

from core.project import Project, StageStatus
from core.workflow import PIPELINE, dependency_satisfied, next_runnable_stages, get_stage


def test_pipeline_has_eleven_stages_matching_the_script():
    # 1 index + 4 MD stages (EM/NVT/NPT/production) + 1 post-processing + 5 analysis tools
    assert len(PIPELINE) == 11


def test_first_stage_has_no_dependency(tmp_path):
    project = Project(name="t", root_dir=tmp_path)
    first = PIPELINE[0]
    assert first.depends_on is None
    assert dependency_satisfied(first, project)


def test_dependent_stage_blocked_until_prerequisite_done(tmp_path):
    project = Project(name="t", root_dir=tmp_path)
    em_stage = get_stage("energy_minimization")
    assert dependency_satisfied(em_stage, project) is False

    project.set_status("make_index", StageStatus.DONE)
    assert dependency_satisfied(em_stage, project) is True


def test_analysis_stages_all_depend_on_trajectory_processing():
    analysis_ids = [s.id for s in PIPELINE if s.id.startswith("analysis_")]
    assert len(analysis_ids) == 5
    for sid in analysis_ids:
        assert get_stage(sid).depends_on == "trajectory_processing"


def test_next_runnable_stages_excludes_done(tmp_path):
    project = Project(name="t", root_dir=tmp_path)
    project.set_status("make_index", StageStatus.DONE)
    runnable_ids = [s.id for s in next_runnable_stages(project)]
    assert "make_index" not in runnable_ids
    assert "energy_minimization" in runnable_ids
