"""
tests/test_gro_to_pdb.py
"""

import pytest
from pathlib import Path

from core.gro_to_pdb import gro_to_pdb, atom_count, _guess_element


FIXTURE = Path(__file__).parent / "fixtures" / "sample_system.gro"


def test_atom_count_matches_declared_header():
    text = FIXTURE.read_text()
    assert atom_count(text) == 145


def test_converts_expected_number_of_atom_records():
    text = FIXTURE.read_text()
    pdb = gro_to_pdb(text)
    atom_lines = [l for l in pdb.splitlines() if l.startswith("ATOM")]
    assert len(atom_lines) == 145


def test_ends_with_ter_and_end():
    pdb = gro_to_pdb(FIXTURE.read_text())
    lines = pdb.strip().splitlines()
    assert lines[-1] == "END"
    assert lines[-2] == "TER"


def test_nm_to_angstrom_conversion():
    gro = "title\n1\n    1MET      N    1   1.000   2.000   3.000\n   3.0 3.0 3.0\n"
    pdb = gro_to_pdb(gro)
    line = [l for l in pdb.splitlines() if l.startswith("ATOM")][0]
    x, y, z = float(line[30:38]), float(line[38:46]), float(line[46:54])
    assert x == pytest.approx(10.0)
    assert y == pytest.approx(20.0)
    assert z == pytest.approx(30.0)


def test_alpha_carbon_is_not_misread_as_calcium():
    assert _guess_element("CA", "MET") == "C"


def test_real_calcium_ion_residue_is_recognized():
    assert _guess_element("CA", "CA") == "Ca"


def test_sodium_and_chloride_ions_recognized():
    assert _guess_element("NA", "NA") == "Na"
    assert _guess_element("CL", "CL") == "Cl"


def test_malformed_atom_count_raises():
    with pytest.raises(ValueError):
        gro_to_pdb("title\nnot a number\n   1MET N 1 0 0 0\n")


def test_short_lines_are_skipped_not_crashed_on():
    gro = "title\n2\n    1MET      N    1   1.000   2.000   3.000\ntoo short\n   3.0 3.0 3.0\n"
    pdb = gro_to_pdb(gro)
    atom_lines = [l for l in pdb.splitlines() if l.startswith("ATOM")]
    assert len(atom_lines) == 1
