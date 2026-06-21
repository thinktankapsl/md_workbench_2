"""
ui/pages/postprocess_page.py

Runs the five chained `gmx trjconv` calls from complete_simulation.sh:
whole -> cluster -> nojump -> center -> mol/compact, producing final_pbc.xtc,
which every analysis tool downstream reads from.
"""

from __future__ import annotations

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton

from ui.widgets.status_badge import StatusBadge
from core.project import StageStatus


class PostProcessPage(QWidget):
    STAGE_ID = "trajectory_processing"

    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        header = QHBoxLayout()
        title = QLabel("6. Trajectory Post-Processing")
        title.setStyleSheet("font-size: 18px; font-weight: 700;")
        header.addWidget(title)
        header.addStretch(1)
        self.badge = StatusBadge()
        header.addWidget(self.badge)
        layout.addLayout(header)

        desc = QLabel(
            "Chains five `gmx trjconv` calls in the same order as the original "
            "script: -pbc whole, -pbc cluster, -pbc nojump, -center, then "
            "-pbc mol -ur compact -> final_pbc.xtc. Group 0 (System) is used "
            "for whole/nojump/mol steps and 1|0 (Protein, then System) for "
            "cluster/center, matching the script's piped selections."
        )
        desc.setWordWrap(True)
        layout.addWidget(desc)

        steps = QLabel(
            "1. fixed_whole.xtc  →  2. fixed_cluster.xtc  →  3. fixed_cluster_nojump.xtc  "
            "→  4. fixed_center.xtc  →  5. final_pbc.xtc"
        )
        steps.setStyleSheet("color: #9fb4e0; font-family: monospace;")
        steps.setWordWrap(True)
        layout.addWidget(steps)

        run_row = QHBoxLayout()
        self.run_btn = QPushButton("Run trajectory post-processing")
        self.run_btn.clicked.connect(self._run)
        run_row.addWidget(self.run_btn)
        run_row.addStretch(1)
        layout.addLayout(run_row)
        layout.addStretch(1)

    def refresh(self):
        project = self.main_window.project
        self.badge.set_status(project.status(self.STAGE_ID) if project else StageStatus.PENDING)

    def _run(self):
        if self.main_window.project is None:
            self.main_window.warn_no_project()
            return
        self.run_btn.setEnabled(False)
        self.main_window.run_stage(self.STAGE_ID, on_finished=self._on_finished)

    def _on_finished(self, code: int):
        self.run_btn.setEnabled(True)
        self.refresh()
