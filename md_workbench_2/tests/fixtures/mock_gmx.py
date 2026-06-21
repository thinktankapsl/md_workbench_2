#!/usr/bin/env python3
"""
Minimal stand-in for `gmx` used only to integration-test the job-running
pipeline (stdin handling, multi-step sequencing, output parsing) without a
real GROMACS install. Not shipped with the app — test fixture only.
"""
import sys
from pathlib import Path

cmd = sys.argv[1] if len(sys.argv) > 1 else ""
args = sys.argv[2:]


def _arg_after(flag):
    return args[args.index(flag) + 1] if flag in args else None


if cmd == "make_ndx":
    stdin_data = sys.stdin.read()
    out = _arg_after("-o") or "index.ndx"
    Path(out).write_text("; mock index file\n")
    print("Reading structure file")
    print("  0 System              : 50000 atoms")
    print("  1 Protein              :  1245 atoms")
    print(" 13 LIG                  :    45 atoms")
    print(" 14 SOL                  : 48000 atoms")
    print(" 15 NA                   :    20 atoms")
    print(" 16 CL                   :    18 atoms")
    print(f"[mock make_ndx] stdin was: {stdin_data!r}")

elif cmd == "grompp":
    out = _arg_after("-o") or "topol.tpr"
    Path(out).write_text("mock tpr\n")
    print(f"[mock grompp] wrote {out}")

elif cmd == "mdrun":
    deffnm = _arg_after("-deffnm") or "md"
    Path(f"{deffnm}.gro").write_text("mock gro\n")
    Path(f"{deffnm}.cpt").write_text("mock cpt\n")
    Path(f"{deffnm}.xtc").write_text("mock xtc\n")
    Path(f"{deffnm}.edr").write_text("mock edr\n")
    Path(f"{deffnm}.log").write_text("mock log\n")
    print(f"[mock mdrun] produced {deffnm}.gro/.cpt/.xtc")

elif cmd == "trjconv":
    sys.stdin.read()
    out = _arg_after("-o") or "out.xtc"
    Path(out).write_text("mock xtc\n")
    print(f"[mock trjconv] wrote {out}")

elif cmd in ("rms", "rmsf", "sasa", "gyrate"):
    stdin_data = sys.stdin.read()
    out = _arg_after("-o") or f"{cmd}.xvg"
    Path(out).write_text(
        '@    title "mock"\n@    xaxis label "Time (ps)"\n@    yaxis label "value"\n'
        '@ s0 legend "series"\n0.0 0.1\n1.0 0.2\n2.0 0.15\n'
    )
    print(f"[mock {cmd}] groups={stdin_data!r} -> {out}")

elif cmd == "hbond":
    stdin_data = sys.stdin.read()
    out = _arg_after("-num") or "hbond.xvg"
    Path(out).write_text(
        '@    title "mock hbond"\n@    xaxis label "Time (ns)"\n@    yaxis label "count"\n'
        '@ s0 legend "hbonds"\n0.0 3\n1.0 4\n2.0 2\n'
    )
    print(f"[mock hbond] groups={stdin_data!r} -> {out}")

else:
    print(f"[mock gmx] unhandled subcommand: {cmd}", file=sys.stderr)
    sys.exit(1)

sys.exit(0)
