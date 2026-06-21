"""
core/structure_io.py

A minimal, dependency-free .gro parser — just enough to drive a 3D preview
in the Workspace widget. Not a substitute for MDTraj/MDAnalysis if this app
later needs trajectory playback; this only ever reads a single coordinate
frame.

GRO fixed-column format (https://manual.gromacs.org/current/reference-manual/file-formats.html#gro):
  cols  0:5   residue number
  cols  5:10  residue name
  cols 10:15  atom name
  cols 15:20  atom number
  cols 20:28  x (nm)
  cols 28:36  y (nm)
  cols 36:44  z (nm)
  (velocities, if present, follow and are ignored here)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

ION_RESNAME_ELEMENT = {
    "NA": "Na", "CL": "Cl", "MG": "Mg", "CA": "Ca", "K": "K",
    "ZN": "Zn", "FE": "Fe", "MN": "Mn", "CU": "Cu",
}
SOLVENT_RESNAMES = {"SOL", "WAT", "HOH", "TIP3", "TIP3P", "TIP4", "TIP4P", "TIP5P", "SPC", "SPCE"}


@dataclass
class Atom:
    serial: int
    name: str
    resname: str
    resid: int
    x: float
    y: float
    z: float
    element: str

    @property
    def is_solvent(self) -> bool:
        return self.resname.strip().upper() in SOLVENT_RESNAMES

    @property
    def is_ion(self) -> bool:
        return self.resname.strip().upper() in ION_RESNAME_ELEMENT


def _guess_element(atom_name: str, resname: str) -> str:
    resname_u = resname.strip().upper()
    if resname_u in ION_RESNAME_ELEMENT:
        return ION_RESNAME_ELEMENT[resname_u]
    n = atom_name.strip().lstrip("0123456789")
    if not n:
        return "X"
    # Note: we deliberately do NOT match a 2-letter element off the atom
    # name alone here (e.g. "CA", "CD", "CE", "NE" are common protein
    # backbone/side-chain atom names that would collide with Ca/Cd/Ce/Ne).
    # The only reliable 2-letter signal is the ion-residue check above.
    first = n[0].upper()
    return first if first in "CNOSPH" else first


def parse_gro(path: str | Path) -> list[Atom]:
    path = Path(path)
    lines = path.read_text(errors="replace").splitlines()
    if len(lines) < 3:
        raise ValueError(f"{path} is too short to be a valid .gro file")

    try:
        natoms = int(lines[1].strip())
    except ValueError as exc:
        raise ValueError(f"{path}: could not read atom count from line 2") from exc

    atoms: list[Atom] = []
    # Scan forward collecting up to `natoms` successfully-parsed atoms,
    # rather than assuming a rigid lines[2:2+natoms] window — a single
    # malformed/extra line no longer silently drops a real trailing atom.
    idx = 2
    while idx < len(lines) and len(atoms) < natoms:
        line = lines[idx]
        idx += 1
        if len(line) < 44:
            continue  # malformed/truncated line — skip rather than crash the viewer
        try:
            resid = int(line[0:5])
            resname = line[5:10].strip()
            name = line[10:15].strip()
            serial = int(line[15:20])
            x = float(line[20:28])
            y = float(line[28:36])
            z = float(line[36:44])
        except ValueError:
            continue
        atoms.append(Atom(
            serial=serial, name=name, resname=resname, resid=resid,
            x=x, y=y, z=z, element=_guess_element(name, resname),
        ))
    return atoms


def visible_atoms(atoms: list[Atom], show_solvent: bool = False, max_atoms: int = 6000):
    """Filter for display: solvent hidden by default (mirrors Maestro/PyMOL
    convention of not cluttering the workspace with thousands of waters).
    Returns (filtered_atoms, truncated: bool)."""
    filtered = atoms if show_solvent else [a for a in atoms if not a.is_solvent]
    if len(filtered) > max_atoms:
        return filtered[:max_atoms], True
    return filtered, False


def infer_bonds(atoms: list[Atom], cutoff_nm: float = 0.19) -> list[tuple[int, int]]:
    """Distance-only bond perception (no valence/chemistry awareness) —
    fine for a quick ball-and-stick preview, not for anything chemistry-
    sensitive. Returns index pairs into the given `atoms` list. Skipped
    automatically by the viewer above a size threshold (see structure_viewer.py)
    since this is O(n^2)."""
    n = len(atoms)
    bonds: list[tuple[int, int]] = []
    cutoff_sq = cutoff_nm * cutoff_nm
    for i in range(n):
        ai = atoms[i]
        for j in range(i + 1, n):
            aj = atoms[j]
            dx = ai.x - aj.x
            dy = ai.y - aj.y
            dz = ai.z - aj.z
            if dx * dx + dy * dy + dz * dz <= cutoff_sq:
                bonds.append((i, j))
    return bonds
