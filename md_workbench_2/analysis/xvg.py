"""
analysis/xvg.py

Parser for GROMACS .xvg output (rmsd.xvg, rmsf.xvg, sasa.xvg, hbond.xvg,
gyrate.xvg). These are whitespace-delimited data files with '#' comment
lines and '@' grace/xmgrace directive lines that carry the title and axis
labels we want for plotting.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re


@dataclass
class XvgData:
    title: str = ""
    xlabel: str = ""
    ylabel: str = ""
    legends: list[str] = field(default_factory=list)
    columns: list[list[float]] = field(default_factory=list)  # columns[0] is x

    def column_count(self) -> int:
        return len(self.columns)

    def y_series(self) -> list[list[float]]:
        """All columns except the first (x axis)."""
        return self.columns[1:]


_LEGEND_RE = re.compile(r'@\s*s(\d+)\s+legend\s+"([^"]*)"')
_TITLE_RE = re.compile(r'@\s*title\s+"([^"]*)"')
_XLABEL_RE = re.compile(r'@\s*xaxis\s+label\s+"([^"]*)"')
_YLABEL_RE = re.compile(r'@\s*yaxis\s+label\s+"([^"]*)"')


def parse_xvg(path: str | Path) -> XvgData:
    result = XvgData()
    legend_map: dict[int, str] = {}
    rows: list[list[float]] = []

    with open(path, "r", errors="replace") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line.strip():
                continue
            if line.startswith("#"):
                continue
            if line.startswith("@"):
                m = _TITLE_RE.search(line)
                if m:
                    result.title = m.group(1)
                    continue
                m = _XLABEL_RE.search(line)
                if m:
                    result.xlabel = m.group(1)
                    continue
                m = _YLABEL_RE.search(line)
                if m:
                    result.ylabel = m.group(1)
                    continue
                m = _LEGEND_RE.search(line)
                if m:
                    legend_map[int(m.group(1))] = m.group(2)
                    continue
                continue
            # data row
            parts = line.split()
            try:
                rows.append([float(x) for x in parts])
            except ValueError:
                continue

    if not rows:
        return result

    ncols = max(len(r) for r in rows)
    columns: list[list[float]] = [[] for _ in range(ncols)]
    for r in rows:
        if len(r) != ncols:
            continue  # skip malformed/short row rather than crash a whole plot
        for i, v in enumerate(r):
            columns[i].append(v)
    result.columns = columns

    n_series = ncols - 1
    result.legends = [legend_map.get(i, f"series {i + 1}") for i in range(n_series)]
    return result
