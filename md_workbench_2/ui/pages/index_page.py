"""
ui/pages/index_page.py

Runs the two `gmx make_ndx` calls from complete_simulation.sh (merge
protein+ligand, then merge water+ions and rename the result). After it
succeeds, the parsed group list is shown here and feeds every group-choice
dropdown on the Analysis page — nothing downstream has to guess at numbers.
"""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QListWidget, QGroupBox
)

from ui.widgets.status_badge import StatusBadge
from core.project import StageStatus


class IndexPage(QWidget):
    STAGE_ID = "make_index"

    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        header = QHBoxLayout()
        title = QLabel("1. Index File / Groups")
        title.setStyleSheet("font-size: 18px; font-weight: 700;")
        header.addWidget(title)
        header.addStretch(1)
        self.badge = StatusBadge()
        header.addWidget(self.badge)
        layout.addLayout(header)

        desc = QLabel(
            "Builds index.ndx: merges the protein and ligand groups (1 | 13), "
            "then merges water and ions into a single 'water_ions' group — "
            "exactly the two steps complete_simulation.sh runs before grompp."
        )
        desc.setWordWrap(True)
        layout.addWidget(desc)

        run_row = QHBoxLayout()
        self.run_btn = QPushButton("Run make_ndx")
        self.run_btn.clicked.connect(self._run)
        run_row.addWidget(self.run_btn)
        run_row.addStretch(1)
        layout.addLayout(run_row)

        groups_box = QGroupBox("Discovered groups (after running)")
        gbox_layout = QVBoxLayout(groups_box)
        self.groups_list = QListWidget()
        gbox_layout.addWidget(self.groups_list)
        layout.addWidget(groups_box, 1)

    def refresh(self):
        project = self.main_window.project
        if project is None:
            self.badge.set_status(StageStatus.PENDING)
            self.groups_list.clear()
            return
        self.badge.set_status(project.status(self.STAGE_ID))
        self.groups_list.clear()
        for g in project.index_groups:
            self.groups_list.addItem(g.label())

    def _run(self):
        if self.main_window.project is None:
            self.main_window.warn_no_project()
            return
        if self.main_window.project.gro_file is None:
            self.main_window.show_error("No .gro file set on the Project page.")
            return
        self.run_btn.setEnabled(False)
        self.main_window.run_stage(self.STAGE_ID, on_finished=self._on_finished)

    def _on_finished(self, code: int):
        self.run_btn.setEnabled(True)
        self.refresh()
