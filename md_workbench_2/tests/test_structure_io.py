"""
tests/test_structure_io.py
"""

from core.structure_io import parse_gro, visible_atoms, infer_bonds, _guess_element

# Minimal valid .gro: 2-residue toy "protein" (4 atoms) + 1 water molecule.
SAMPLE_GRO = """Toy system
5
    1ALA      N    1   1.000   1.000   1.000
    1ALA     CA    2   1.100   1.000   1.000
    1ALA      C    3   1.200   1.000   1.000
    2GLY      N    4   1.300   1.000   1.000
    3SOL     OW    5   5.000   5.000   5.000
   3.00000   3.00000   3.00000
"""


def test_parse_gro_atom_count(tmp_path):
    f = tmp_path / "toy.gro"
    f.write_text(SAMPLE_GRO)
    atoms = parse_gro(f)
    assert len(atoms) == 5
    assert atoms[0].name == "N"
    assert atoms[0].resname == "ALA"
    assert atoms[0].resid == 1
    assert atoms[1].element == "C"  # 'CA' in a protein residue -> carbon, not calcium


def test_solvent_classification(tmp_path):
    f = tmp_path / "toy.gro"
    f.write_text(SAMPLE_GRO)
    atoms = parse_gro(f)
    assert atoms[-1].is_solvent is True
    assert atoms[0].is_solvent is False


def test_visible_atoms_hides_solvent_by_default(tmp_path):
    f = tmp_path / "toy.gro"
    f.write_text(SAMPLE_GRO)
    atoms = parse_gro(f)
    shown, truncated = visible_atoms(atoms, show_solvent=False)
    assert len(shown) == 4
    assert truncated is False

    shown_all, _ = visible_atoms(atoms, show_solvent=True)
    assert len(shown_all) == 5


def test_ion_resname_overrides_atom_name_heuristic():
    # A lone "CA" atom in a "CA" residue should resolve to the calcium ion,
    # not be guessed as a protein alpha-carbon.
    assert _guess_element("CA", "CA") == "Ca"
    assert _guess_element("CA", "ALA") == "C"


def test_infer_bonds_finds_backbone_connections(tmp_path):
    f = tmp_path / "toy.gro"
    f.write_text(SAMPLE_GRO)
    atoms = parse_gro(f)
    protein_atoms = [a for a in atoms if not a.is_solvent]  # N-CA-C-N chain, 0.1nm apart
    bonds = infer_bonds(protein_atoms, cutoff_nm=0.15)
    assert (0, 1) in bonds
    assert (1, 2) in bonds
    assert (2, 3) in bonds


def test_parse_gro_skips_malformed_lines(tmp_path):
    text = SAMPLE_GRO.replace(
        "    1ALA      N    1   1.000   1.000   1.000\n",
        "    1ALA      N    1   1.000   1.000   1.000\ngarbage\n",
    )
    f = tmp_path / "toy2.gro"
    f.write_text(text)
    atoms = parse_gro(f)
    assert len(atoms) >= 5  # garbage line ignored, real atoms still parsed
