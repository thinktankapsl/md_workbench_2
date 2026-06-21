"""
ui/pages/analysis_page.py

The five analysis tools from complete_simulation.sh (rms, rmsf, sasa, hbond,
gyrate), each as a tab: pick the index group(s) from a dropdown populated by
whatever make_ndx actually discovered (not hardcoded numbers), run it, and
plot the resulting .xvg inline.
"""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QPushButton,
    QComboBox, QTabWidget, QGroupBox
)

from ui.widgets.status_badge import StatusBadge
from ui.widgets.plot_widget import PlotWidget
from core.project import StageStatus
from analysis.xvg import parse_xvg


class AnalysisToolPanel(QWidget):
    def __init__(self, main_window, stage_id: str, title: str, description: str,
                 group_fields: list[tuple[str, str, int]], xvg_filename: str):
        """group_fields: list of (form label, analysis_group_choices key, default group id)."""
        super().__init__()
        self.main_window = main_window
        self.stage_id = stage_id
        self.title = title
        self.xvg_filename = xvg_filename
        self.group_fields = group_fields
        self._combos: dict[str, QComboBox] = {}
        self._build_ui(description)

    def _build_ui(self, description: str):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        header = QHBoxLayout()
        header.addWidget(QLabel(f"<b>{self.title}</b>"))
        header.addStretch(1)
        self.badge = StatusBadge()
        header.addWidget(self.badge)
        layout.addLayout(header)

        if description:
            desc = QLabel(description)
            desc.setWordWrap(True)
            layout.addWidget(desc)

        groups_box = QGroupBox("Index group selection")
        form = QFormLayout(groups_box)
        for label, key, default in self.group_fields:
            combo = QComboBox()
            combo.addItem(f"(default group {default})", default)
            form.addRow(label, combo)
            self._combos[key] = combo
        layout.addWidget(groups_box)

        run_row = QHBoxLayout()
        self.run_btn = QPushButton(f"Run {self.title}")
        self.run_btn.clicked.connect(self._run)
        run_row.addWidget(self.run_btn)
        run_row.addStretch(1)
        layout.addLayout(run_row)

        self.plot = PlotWidget()
        layout.addWidget(self.plot, 1)

    def refresh_groups(self):
        project = self.main_window.project
        for label, key, default in self.group_fields:
            combo = self._combos[key]
            current = combo.currentData()
            combo.clear()
            if project is None or not project.index_groups:
                combo.addItem(f"(default group {default})", default)
                continue
            select_idx = 0
            for i, g in enumerate(project.index_groups):
                combo.addItem(g.label(), g.gid)
                if g.gid == (current if current is not None else default):
                    select_idx = i
            combo.setCurrentIndex(select_idx)

    def refresh_status(self):
        project = self.main_window.project
        self.badge.set_status(project.status(self.stage_id) if project else StageStatus.PENDING)
        if project is not None:
            xvg_path = project.work_dir() / self.xvg_filename
            if xvg_path.exists():
                try:
                    self.plot.plot_xvg(parse_xvg(xvg_path), fallback_title=self.title)
                except Exception:  # noqa: BLE001 — a malformed xvg shouldn't crash the page
                    pass

    def _run(self):
        project = self.main_window.project
        if project is None:
            self.main_window.warn_no_project()
            return
        if project.status("trajectory_processing") != StageStatus.DONE:
            self.main_window.show_error(
                "Run Trajectory Post-Processing first — analysis tools read final_pbc.xtc."
            )
            return
        for label, key, default in self.group_fields:
            combo = self._combos[key]
            project.analysis_group_choices[key] = combo.currentData() if combo.currentData() is not None else default
        self.run_btn.setEnabled(False)
        self.main_window.run_stage(self.stage_id, on_finished=self._on_finished)

    def _on_finished(self, code: int):
        self.run_btn.setEnabled(True)
        self.refresh_status()


class AnalysisPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.panels: list[AnalysisToolPanel] = []
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 12)
        layout.setSpacing(10)

        title = QLabel("7. Analysis")
        title.setStyleSheet("font-size: 18px; font-weight: 700;")
        layout.addWidget(title)

        tabs = QTabWidget()

        rmsd = AnalysisToolPanel(
            self.main_window, "analysis_rmsd", "RMSD",
            "Backbone RMSD vs. the reference structure (gmx rms).",
            [("Fit group", "rmsd_fit", 4), ("Calculation group", "rmsd_calc", 13)],
            "rmsd.xvg",
        )
        rmsf = AnalysisToolPanel(
            self.main_window, "analysis_rmsf", "RMSF",
            "Per-atom positional fluctuation (gmx rmsf).",
            [("Group", "rmsf", 4)],
            "rmsf.xvg",
        )
        sasa = AnalysisToolPanel(
            self.main_window, "analysis_sasa", "SASA",
            "Solvent-accessible surface area over time (gmx sasa).",
            [("Group", "sasa", 1)],
            "sasa.xvg",
        )
        hbond = AnalysisToolPanel(
            self.main_window, "analysis_hbond", "Hydrogen Bonds",
            "H-bond count between two groups over time (gmx hbond, 0.35 nm / 120°).",
            [("Group A", "hbond_a", 1), ("Group B", "hbond_b", 13)],
            "hbond.xvg",
        )
        gyrate = AnalysisToolPanel(
            self.main_window, "analysis_gyrate", "Radius of Gyration",
            "Compactness of the selected group over time (gmx gyrate).",
            [("Group", "gyrate", 1)],
            "gyrate.xvg",
        )

        for panel in [rmsd, rmsf, sasa, hbond, gyrate]:
            tabs.addTab(panel, panel.title)
            self.panels.append(panel)

        layout.addWidget(tabs, 1)

    def refresh(self):
        for panel in self.panels:
            panel.refresh_groups()
            panel.refresh_status()
