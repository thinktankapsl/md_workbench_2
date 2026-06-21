"""
core/gro_to_pdb.py

A small, deliberately permissive GROMACS .gro -> PDB converter, used only
to feed the Workspace 3D viewer (3Dmol.js reads PDB natively; the .gro
format is GROMACS-specific). This is NOT a general-purpose, scientifically
exhaustive converter — it ignores velocities, box vectors beyond a CRYST1
record, and insertion codes. It exists purely so the structure can be
*looked at*; every actual simulation step still operates on the original
.gro/.top files untouched.

.gro fixed-width record layout (coordinates in nm):
    columns 1-5   residue number
    columns 6-10  residue name
    columns 11-15 atom name
    columns 16-20 atom number
    columns 21-28 x (nm)
    columns 29-36 y (nm)
    columns 37-44 z (nm)
    (velocities, if present, follow and are ignored here)

PDB ATOM record layout (coordinates in Angstrom):
    columns 1-6   "ATOM  "
    columns 7-11  atom serial number
    columns 13-16 atom name
    columns 18-20 residue name
    columns 22    chain ID
    columns 23-26 residue sequence number
    columns 31-38 x (Angstrom)
    columns 39-46 y (Angstrom)
    columns 47-54 z (Angstrom)
    columns 55-60 occupancy
    columns 61-66 temperature factor
    columns 77-78 element symbol
"""

from __future__ import annotations

NM_TO_ANGSTROM = 10.0

# Ion / monatomic residue names commonly seen in GROMACS topologies, where
# the atom name itself doubles as a two-letter element symbol. Outside this
# list we fall back to a one-letter guess, since "CA" almost always means
# alpha-carbon, not calcium, in a protein context.
_KNOWN_ION_ELEMENTS = {
    "NA": "Na", "CL": "Cl", "MG": "Mg", "CA": "Ca", "ZN": "Zn",
    "K": "K", "FE": "Fe", "MN": "Mn", "CU": "Cu", "LI": "Li",
}


def _guess_element(atom_name: str, residue_name: str) -> str:
    stripped = "".join(ch for ch in atom_name if not ch.isdigit()).strip().upper()
    resname_upper = residue_name.strip().upper()
    # Only trust a 2-letter element match when the *residue* is a standalone
    # ion (GROMACS' NA/CL/MG/CA/ZN/K residues) — matching on the atom name
    # alone would misread a protein alpha-carbon named "CA" as calcium.
    if resname_upper in _KNOWN_ION_ELEMENTS:
        return _KNOWN_ION_ELEMENTS[resname_upper]
    return stripped[:1] if stripped else "C"


def gro_to_pdb(gro_text: str, title: str = "STRUCTURE") -> str:
    """Convert .gro file contents to a minimal, valid PDB string."""
    lines = gro_text.splitlines()
    if len(lines) < 3:
        raise ValueError("Not a valid .gro file: expected a title, atom count, and at least one atom line.")

    try:
        natoms = int(lines[1].strip())
    except ValueError as exc:
        raise ValueError(f"Could not parse atom count from .gro line 2: {lines[1]!r}") from exc

    atom_lines = lines[2:2 + natoms]
    if len(atom_lines) < natoms:
        raise ValueError(
            f".gro declares {natoms} atoms but only {len(atom_lines)} atom lines were found."
        )

    pdb_lines = [f"REMARK   1 Converted from .gro for visualization only: {title}"]
    serial = 0
    for line in atom_lines:
        if len(line) < 44:
            continue  # malformed/short line — skip rather than crash the whole viewer
        serial += 1
        resnum = line[0:5].strip()
        resname = line[5:10].strip()
        atomname = line[10:15].strip()
        try:
            x_nm = float(line[20:28])
            y_nm = float(line[28:36])
            z_nm = float(line[36:44])
        except ValueError:
            continue

        x = x_nm * NM_TO_ANGSTROM
        y = y_nm * NM_TO_ANGSTROM
        z = z_nm * NM_TO_ANGSTROM
        element = _guess_element(atomname, resname)

        resnum_i = int(resnum) % 10000 if resnum.isdigit() else 1
        serial_i = serial % 100000

        pdb_lines.append(
            "ATOM  {serial:>5d} {atom:<4s} {res:<3s} A{resnum:>4d}    "
            "{x:8.3f}{y:8.3f}{z:8.3f}{occ:6.2f}{temp:6.2f}          {elem:>2s}".format(
                serial=serial_i,
                atom=_format_atom_name(atomname, element),
                res=resname[:3] or "UNK",
                resnum=resnum_i,
                x=x, y=y, z=z,
                occ=1.00, temp=0.00,
                elem=element,
            )
        )

    pdb_lines.append("TER")
    pdb_lines.append("END")
    return "\n".join(pdb_lines) + "\n"


def _format_atom_name(atom_name: str, element: str) -> str:
    """PDB atom-name column has odd alignment rules: 2-letter elements start
    at column 1, 1-letter elements are indented one space, by convention."""
    name = atom_name[:4]
    if len(element) == 1 and len(name) < 4:
        return f" {name}".ljust(4)
    return name.ljust(4)


def atom_count(gro_text: str) -> int:
    lines = gro_text.splitlines()
    if len(lines) < 2:
        return 0
    try:
        return int(lines[1].strip())
    except ValueError:
        return 0
