"""
tests/test_mdp_templates.py
"""

from config.mdp_templates import (
    generate_em_mdp, generate_nvt_mdp, generate_npt_mdp, generate_md_mdp
)


def test_em_mdp_uses_overrides():
    text = generate_em_mdp({"nsteps": 12345, "integrator": "cg"})
    assert "integrator      = cg" in text
    assert "nsteps          = 12345" in text


def test_em_mdp_defaults_when_no_overrides():
    text = generate_em_mdp()
    assert "integrator      = steep" in text


def test_nvt_mdp_posres_toggle():
    with_posres = generate_nvt_mdp({"posres": True})
    without_posres = generate_nvt_mdp({"posres": False})
    assert "-DPOSRES" in with_posres
    assert "-DPOSRES" not in without_posres


def test_nvt_mdp_repeats_temperature_per_coupling_group():
    text = generate_nvt_mdp({"tc_grps": "Protein water_ions", "temperature": 310})
    assert "ref_t           = 310   310" in text


def test_npt_mdp_includes_barostat_settings():
    text = generate_npt_mdp({"barostat": "Berendsen", "pressure": 1.5})
    assert "pcoupl          = Berendsen" in text
    assert "ref_p           = 1.5" in text
    assert "continuation    = yes" in text  # NPT continues from NVT, unlike NVT itself


def test_md_mdp_has_no_position_restraints_block():
    text = generate_md_mdp()
    assert "define" not in text
    assert "gen_vel         = no" in text


def test_md_mdp_long_run_steps_propagate():
    text = generate_md_mdp({"nsteps": 25_000_000, "dt": 0.002})
    assert "nsteps          = 25000000" in text
