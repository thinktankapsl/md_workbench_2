"""
core/gro_reader.py

Minimal .gro coordinate file reader used only by the lightweight Workspace
viewer (ui/widgets/structure_viewer.py). Returns atom positions plus a
coarse element guess from the atom name, so the viewer can color-code
without needing a full topology/force field.

Element guessing is two-tier because atom *names* are ambiguous on their
own: "CA" means the protein alpha-carbon in a standard amino acid, but
means the calcium ion when it's a standalone ion residue. So: inside a
recognized amino acid/nucleotide residue, the element is just the first
letter of the atom name (the standard PDB/GRO convention); outside one
(ligands, ions, cofactors), we match against full element symbols.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ELEMENT_COLORS = {
    "C": "#909090", "N": "#3050F8", "O": "#FF0D0D", "S": "#FFD700",
    "P": "#FF8000", "H": "#D9D9D9", "Na": "#AB5CF2", "Cl": "#1FAA1F",
    "K": "#8F40D4", "Ca": "#3DBF00", "Mg": "#8AC700", "Fe": "#E06633",
    "Zn": "#7D80B0", "Other": "#B388FF",
}

_SOLVENT_RESNAMES = {"SOL", "WAT", "HOH", "TIP3", "TIP4", "TIP4P", "TIP5P", "SPC", "SPCE", "SPC/E"}
_ION_RESNAMES = {"NA", "CL", "K", "CA", "MG", "ZN", "FE", "NA+", "CL-", "NA+1", "CL-1"}

_STANDARD_RESNAMES = {
    "ALA", "ARG", "ASN", "ASP", "CYS", "GLN", "GLU", "GLY", "HIS", "HSD", "HSE", "HSP",
    "ILE", "LEU", "LYS", "MET", "PHE", "PRO", "SER", "THR", "TRP", "TYR", "VAL",
    "DA", "DC", "DG", "DT", "DU", "A", "C", "G", "U", "RA", "RC", "RG", "RU",
}

_ELEMENT_GUESS_ORDER = ["Cl", "Na", "Mg", "Ca", "Zn", "Fe", "C", "N", "O", "S", "P", "H", "K"]


def guess_element(atom_name: str, resname: str = "") -> str:
    stripped = atom_name.strip().lstrip("0123456789")
    if not stripped:
        return "Other"
    if resname.strip().upper() in _STANDARD_RESNAMES:
        first = stripped[0].upper()
        return first if first in ("C", "N", "O", "S", "P", "H") else "Other"
    upper = stripped.upper()
    for el in _ELEMENT_GUESS_ORDER:
        if upper.startswith(el.upper()):
            return el
    return "Other"


@dataclass
class Atom:
    resid: int
    resname: str
    atom_name: str
    serial: int
    x: float
    y: float
    z: float
    element: str
    is_solvent_or_ion: bool


def parse_gro(path: str | Path) -> tuple[list[Atom], tuple[float, float, float]]:
    path = Path(path)
    lines = path.read_text(errors="replace").splitlines()
    if len(lines) < 3:
        raise ValueError("File too short to be a valid .gro")

    try:
        n_atoms = int(lines[1].strip())
    except ValueError as exc:
        raise ValueError("Second line is not an atom count — not a valid .gro file") from exc

    atoms: list[Atom] = []
    for line in lines[2:2 + n_atoms]:
        # Fixed-width .gro format: resid(5) resname(5) atomname(5) serial(5) x(8.3) y(8.3) z(8.3) ...
        if len(line) < 44:
            continue
        try:
            resid = int(line[0:5])
            resname = line[5:10].strip()
            atom_name = line[10:15].strip()
            serial = int(line[15:20])
            x = float(line[20:28])
            y = float(line[28:36])
            z = float(line[36:44])
        except ValueError:
            continue
        element = guess_element(atom_name, resname)
        upper_res = resname.upper()
        is_solvent = upper_res in _SOLVENT_RESNAMES or upper_res in _ION_RESNAMES
        atoms.append(Atom(resid, resname, atom_name, serial, x, y, z, element, is_solvent))

    box = (0.0, 0.0, 0.0)
    if len(lines) > 2 + n_atoms:
        box_parts = lines[2 + n_atoms].split()
        if len(box_parts) >= 3:
            try:
                box = (float(box_parts[0]), float(box_parts[1]), float(box_parts[2]))
            except ValueError:
                pass

    return atoms, box
