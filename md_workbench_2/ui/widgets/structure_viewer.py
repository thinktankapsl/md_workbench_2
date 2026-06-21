"""
ui/widgets/structure_viewer.py

A scoped stand-in for Maestro's 3D Workspace: renders atom positions from
a .gro file as a matplotlib 3D scatter, color-coded by guessed element,
with a dropdown to pick which pipeline output to look at (input structure,
post-EM, post-NVT, ...) and a toggle to hide solvent/ions. Deliberately not
a full molecular renderer — no bonds, cartoons, or surfaces — in exchange
for having zero heavy/native dependencies (matplotlib only, already used
elsewhere in the app) and working identically on every platform.
"""

from __future__ import annotations

from pathlib import Path

import mpl_toolkits.mplot3d  # noqa: F401 — registers the '3d' projection
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QCheckBox
)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

from core.gro_reader import parse_gro, ELEMENT_COLORS

MAX_ATOMS_RENDERED = 4000


class StructureViewer(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_path: Path | None = None
        self._available_paths: dict[str, Path] = {}

        self.figure = Figure(figsize=(3.6, 3.6), tight_layout=True)
        self.canvas = FigureCanvasQTAgg(self.figure)
        self._ax = self.figure.add_subplot(111, projection="3d")

        header = QHBoxLayout()
        title = QLabel("Workspace")
        title.setStyleSheet("font-weight: 700;")
        header.addWidget(title)
        header.addStretch(1)

        self.source_combo = QComboBox()
        self.source_combo.setMinimumWidth(150)
        self.source_combo.currentIndexChanged.connect(self._on_source_changed)

        opts_row = QHBoxLayout()
        opts_row.addWidget(QLabel("Structure:"))
        opts_row.addWidget(self.source_combo, 1)

        self.solvent_checkbox = QCheckBox("Show solvent / ions")
        self.solvent_checkbox.stateChanged.connect(lambda _: self._render())

        self.info_label = QLabel("No structure available yet.")
        self.info_label.setWordWrap(True)
        self.info_label.setStyleSheet("font-size: 11px; color: #8a93a6;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(6)
        layout.addLayout(header)
        layout.addLayout(opts_row)
        layout.addWidget(self.solvent_checkbox)
        layout.addWidget(self.canvas, 1)
        layout.addWidget(self.info_label)

    def set_available_structures(self, named_paths: dict[str, Path]):
        """named_paths: e.g. {'gromacs.gro (input)': Path(...), 'em.gro (after EM)': Path(...)}.
        Only entries whose file currently exists should be passed in."""
        previous_selection = self.source_combo.currentText()
        self._available_paths = dict(named_paths)

        self.source_combo.blockSignals(True)
        self.source_combo.clear()
        self.source_combo.addItems(list(self._available_paths.keys()))
        if previous_selection in self._available_paths:
            self.source_combo.setCurrentIndex(self.source_combo.findText(previous_selection))
        elif self.source_combo.count():
            self.source_combo.setCurrentIndex(self.source_combo.count() - 1)  # default to most-recent stage
        self.source_combo.blockSignals(False)

        self._on_source_changed()

    def _on_source_changed(self, *_):
        name = self.source_combo.currentText()
        self._current_path = self._available_paths.get(name)
        self._render()

    def _render(self):
        self._ax.clear()
        if self._current_path is None or not self._current_path.exists():
            self.canvas.draw_idle()
            self.info_label.setText("No structure available yet — run a stage that produces a .gro file.")
            return

        try:
            atoms, _box = parse_gro(self._current_path)
        except Exception as exc:  # noqa: BLE001 — a bad/partial file shouldn't crash the panel
            self.canvas.draw_idle()
            self.info_label.setText(f"Could not read {self._current_path.name}: {exc}")
            return

        show_solvent = self.solvent_checkbox.isChecked()
        visible = atoms if show_solvent else [a for a in atoms if not a.is_solvent_or_ion]
        if not visible:
            visible = atoms  # an ion-only or solvent-only file would otherwise render nothing

        total = len(visible)
        step = max(1, total // MAX_ATOMS_RENDERED)
        sampled = visible[::step]

        by_element: dict[str, list] = {}
        for a in sampled:
            by_element.setdefault(a.element, []).append(a)
        for element, atom_list in by_element.items():
            xs = [a.x for a in atom_list]
            ys = [a.y for a in atom_list]
            zs = [a.z for a in atom_list]
            self._ax.scatter(
                xs, ys, zs, s=5, color=ELEMENT_COLORS.get(element, ELEMENT_COLORS["Other"]),
                label=element, depthshade=True, linewidths=0,
            )

        self._ax.set_xlabel("x (nm)", fontsize=7, labelpad=-4)
        self._ax.set_ylabel("y (nm)", fontsize=7, labelpad=-4)
        self._ax.set_zlabel("z (nm)", fontsize=7, labelpad=-4)
        self._ax.tick_params(labelsize=6, pad=0)
        if by_element:
            self._ax.legend(fontsize=6, loc="upper right", framealpha=0.6)
        self.canvas.draw_idle()

        suffix = "" if step == 1 else f" (1 in {step} shown for performance)"
        solvent_note = "" if show_solvent else " — solvent/ions hidden"
        self.info_label.setText(
            f"{self._current_path.name}: {len(atoms)} atoms total, {total} plotted{suffix}{solvent_note}."
        )
