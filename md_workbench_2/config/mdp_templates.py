"""
config/mdp_templates.py

The bundled config/default_mdp/*.mdp files are static references for what
"reasonable defaults" look like. These functions are what the GUI actually
calls: each takes a dict of the parameters exposed on its page, fills in
sane defaults for anything not given, and returns ready-to-write .mdp text.

Defaults follow common GROMACS protein-in-water tutorial conventions
(Verlet cutoff scheme, PME electrostatics, LINCS constraints on h-bonds).
They are starting points, not a substitute for choosing settings appropriate
to a given system and force field.
"""

from __future__ import annotations


def _coupling_groups(tc_grps: str, value):
    """Repeat a single tau_t/ref_t value once per coupling group, since
    GROMACS expects one number per group in tc-grps."""
    n = max(1, len(tc_grps.split()))
    return "   ".join([str(value)] * n)


DEFAULT_EM = dict(
    integrator="steep",
    emtol=1000.0,
    emstep=0.01,
    nsteps=50000,
    rcoulomb=1.0,
    rvdw=1.0,
    nstlist=10,
)


def generate_em_mdp(params: dict | None = None) -> str:
    p = {**DEFAULT_EM, **(params or {})}
    return f"""; Energy Minimization
integrator      = {p['integrator']}
emtol           = {p['emtol']}
emstep          = {p['emstep']}
nsteps          = {p['nsteps']}

nstlist         = {p['nstlist']}
cutoff-scheme   = Verlet
ns_type         = grid
coulombtype     = PME
rcoulomb        = {p['rcoulomb']}
rvdw            = {p['rvdw']}
pbc             = xyz
"""


DEFAULT_NVT = dict(
    nsteps=50000,
    dt=0.002,
    temperature=300,
    thermostat="V-rescale",
    tau_t=0.1,
    tc_grps="Protein water_ions",
    rcoulomb=1.0,
    rvdw=1.0,
    nstlist=10,
    gen_seed=-1,
    posres=True,
    nstxout=500,
)


def generate_nvt_mdp(params: dict | None = None) -> str:
    p = {**DEFAULT_NVT, **(params or {})}
    define_line = "define          = -DPOSRES\n" if p["posres"] else ""
    tau_t = _coupling_groups(p["tc_grps"], p["tau_t"])
    ref_t = _coupling_groups(p["tc_grps"], p["temperature"])
    return f"""; NVT Equilibration
{define_line}integrator      = md
nsteps          = {p['nsteps']}
dt              = {p['dt']}

nstxout         = {p['nstxout']}
nstvout         = {p['nstxout']}
nstenergy       = {p['nstxout']}
nstlog          = {p['nstxout']}

continuation    = no
constraint_algorithm = lincs
constraints     = h-bonds

cutoff-scheme   = Verlet
ns_type         = grid
nstlist         = {p['nstlist']}
rcoulomb        = {p['rcoulomb']}
rvdw            = {p['rvdw']}
coulombtype     = PME

tcoupl          = {p['thermostat']}
tc-grps         = {p['tc_grps']}
tau_t           = {tau_t}
ref_t           = {ref_t}

pcoupl          = no
pbc             = xyz

gen_vel         = yes
gen_temp        = {p['temperature']}
gen_seed        = {p['gen_seed']}
"""


DEFAULT_NPT = dict(
    nsteps=50000,
    dt=0.002,
    temperature=300,
    pressure=1.0,
    thermostat="V-rescale",
    barostat="Parrinello-Rahman",
    tau_t=0.1,
    tau_p=2.0,
    compressibility=4.5e-5,
    tc_grps="Protein water_ions",
    rcoulomb=1.0,
    rvdw=1.0,
    nstlist=10,
    posres=True,
    nstxout=500,
)


def generate_npt_mdp(params: dict | None = None) -> str:
    p = {**DEFAULT_NPT, **(params or {})}
    define_line = "define          = -DPOSRES\n" if p["posres"] else ""
    tau_t = _coupling_groups(p["tc_grps"], p["tau_t"])
    ref_t = _coupling_groups(p["tc_grps"], p["temperature"])
    return f"""; NPT Equilibration
{define_line}integrator      = md
nsteps          = {p['nsteps']}
dt              = {p['dt']}

nstxout         = {p['nstxout']}
nstvout         = {p['nstxout']}
nstenergy       = {p['nstxout']}
nstlog          = {p['nstxout']}

continuation    = yes
constraint_algorithm = lincs
constraints     = h-bonds

cutoff-scheme   = Verlet
ns_type         = grid
nstlist         = {p['nstlist']}
rcoulomb        = {p['rcoulomb']}
rvdw            = {p['rvdw']}
coulombtype     = PME

tcoupl          = {p['thermostat']}
tc-grps         = {p['tc_grps']}
tau_t           = {tau_t}
ref_t           = {ref_t}

pcoupl          = {p['barostat']}
pcoupltype      = isotropic
tau_p           = {p['tau_p']}
ref_p           = {p['pressure']}
compressibility = {p['compressibility']}

pbc             = xyz
gen_vel         = no
"""


DEFAULT_MD = dict(
    nsteps=5000000,
    dt=0.002,
    temperature=300,
    pressure=1.0,
    thermostat="V-rescale",
    barostat="Parrinello-Rahman",
    tau_t=0.1,
    tau_p=2.0,
    compressibility=4.5e-5,
    tc_grps="Protein water_ions",
    rcoulomb=1.0,
    rvdw=1.0,
    nstlist=10,
    nstxout_compressed=5000,
)


def generate_md_mdp(params: dict | None = None) -> str:
    p = {**DEFAULT_MD, **(params or {})}
    tau_t = _coupling_groups(p["tc_grps"], p["tau_t"])
    ref_t = _coupling_groups(p["tc_grps"], p["temperature"])
    return f"""; Production MD
integrator      = md
nsteps          = {p['nsteps']}
dt              = {p['dt']}

nstxout-compressed = {p['nstxout_compressed']}
nstenergy       = {p['nstxout_compressed']}
nstlog          = {p['nstxout_compressed']}

continuation    = yes
constraint_algorithm = lincs
constraints     = h-bonds

cutoff-scheme   = Verlet
ns_type         = grid
nstlist         = {p['nstlist']}
rcoulomb        = {p['rcoulomb']}
rvdw            = {p['rvdw']}
coulombtype     = PME

tcoupl          = {p['thermostat']}
tc-grps         = {p['tc_grps']}
tau_t           = {tau_t}
ref_t           = {ref_t}

pcoupl          = {p['barostat']}
pcoupltype      = isotropic
tau_p           = {p['tau_p']}
ref_p           = {p['pressure']}
compressibility = {p['compressibility']}

pbc             = xyz
gen_vel         = no
"""


GENERATORS = {
    "em": (generate_em_mdp, DEFAULT_EM),
    "nvt": (generate_nvt_mdp, DEFAULT_NVT),
    "npt": (generate_npt_mdp, DEFAULT_NPT),
    "md": (generate_md_mdp, DEFAULT_MD),
}
