"""
ui/widgets/entries_table.py

A scoped adaptation of Maestro's Project Table. In Maestro each row is a
chemical structure entry, because a Maestro project can hold many
structures (a docking library, say). This app's "project" is a single
GROMACS run, so the natural row unit here is a pipeline stage instead —
each row is effectively a single entry's worth of output at that point in
the pipeline. Columns mirror the spirit of the original (status, the
output file an entry produced) without the multi-entry grouping/selection
machinery Maestro needs and this app doesn't.

Double-clicking a row jumps the main window to that stage's page, the
closest analogue to Maestro's "select an entry to act on it."
"""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView

from core.workflow import PIPELINE
from core.project import StageStatus

_STATUS_COLORS = {
    StageStatus.PENDING: "#8a93a6",
    StageStatus.RUNNING: "#b8860b",
    StageStatus.DONE: "#1d8a55",
    StageStatus.FAILED: "#c0392b",
    StageStatus.SKIPPED: "#8a93a6",
}

# Not stored on Stage itself (core/workflow.py stays engine-agnostic) — this
# is purely a display-layer mapping of "what file would I expect to see".
_EXPECTED_OUTPUT = {
    "make_index": "index.ndx",
    "energy_minimization": "em.gro",
    "nvt_equilibration": "nvt.gro",
    "npt_equilibration": "npt.gro",
    "production_md": "md.xtc",
    "trajectory_processing": "final_pbc.xtc",
    "analysis_rmsd": "rmsd.xvg",
    "analysis_rmsf": "rmsf.xvg",
    "analysis_sasa": "sasa.xvg",
    "analysis_hbond": "hbond.xvg",
    "analysis_gyrate": "gyrate.xvg",
}


class EntriesTable(QTableWidget):
    row_activated = pyqtSignal(str)  # emits stage_id on double-click

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setColumnCount(3)
        self.setHorizontalHeaderLabels(["Entry", "Status", "Output"])
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.verticalHeader().setVisible(False)
        header = self.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.setRowCount(len(PIPELINE))
        for row, stage in enumerate(PIPELINE):
            name_item = QTableWidgetItem(stage.name)
            name_item.setToolTip(stage.id)
            self.setItem(row, 0, name_item)
        self.cellDoubleClicked.connect(self._on_cell_double_clicked)

    def _on_cell_double_clicked(self, row: int, _col: int):
        if 0 <= row < len(PIPELINE):
            self.row_activated.emit(PIPELINE[row].id)

    def refresh(self, project):
        for row, stage in enumerate(PIPELINE):
            status = project.status(stage.id) if project is not None else StageStatus.PENDING
            status_item = QTableWidgetItem(status.value.replace("_", " ").title())
            status_item.setForeground(QColor(_STATUS_COLORS.get(status, "#8a93a6")))
            self.setItem(row, 1, status_item)

            expected = _EXPECTED_OUTPUT.get(stage.id, "")
            output_item = QTableWidgetItem(expected)
            if project is not None and expected:
                exists = (project.work_dir() / expected).exists()
                output_item.setForeground(QColor("#1d8a55" if exists else "#8a93a6"))
            self.setItem(row, 2, output_item)
