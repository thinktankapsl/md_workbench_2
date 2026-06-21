"""
ui/main_window.py

Owns the one Project in memory, the GromacsEngine, the shared LogConsole,
and the job-execution loop every stage page calls into via run_stage().
Pages never talk to QProcess directly — they ask the engine for a JobSpec
and hand it to this window, which is the only place that knows how to walk
a list of Steps, stream their output, and update stage status.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Callable

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QTreeWidget, QTreeWidgetItem,
    QStackedWidget, QDockWidget, QToolBar, QMessageBox, QStatusBar, QLabel,
    QApplication, QSplitter, QTabWidget
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QFont

from core.project import Project, StageStatus
from core.job_runner import SubprocessJobRunner
from core.workflow import PIPELINE, get_stage
from engines.gromacs_engine import GromacsEngine
from ui.theme import DARK_QSS, LIGHT_QSS
from ui.widgets.log_console import LogConsole
from ui.widgets.structure_viewer import StructureViewer
from ui.widgets.entries_table import EntriesTable

from ui.pages.project_page import ProjectPage
from ui.pages.index_page import IndexPage
from ui.pages.em_page import EMPage
from ui.pages.nvt_page import NVTPage
from ui.pages.npt_page import NPTPage
from ui.pages.md_page import MDPage
from ui.pages.postprocess_page import PostProcessPage
from ui.pages.analysis_page import AnalysisPage


# A hierarchical task tree, in the spirit of choosing a product/task from
# Maestro's Applications menu — grouped by what kind of operation it is
# rather than presented as one flat list.
NAV_GROUPS = [
    ("Build & Prepare", [
        ("project", "Project"),
        ("make_index", "1. Index / Groups"),
    ]),
    ("Simulate", [
        ("energy_minimization", "2. Energy Minimization"),
        ("nvt_equilibration", "3. NVT Equilibration"),
        ("npt_equilibration", "4. NPT Equilibration"),
        ("production_md", "5. Production MD"),
    ]),
    ("Process & Analyze", [
        ("trajectory_processing", "6. Post-Processing"),
        ("analysis", "7. Analysis"),
    ]),
]
# Flattened (key, label) pairs in display order — several places just need
# "every leaf page", not the grouping.
NAV_ITEMS = [leaf for _group, leaves in NAV_GROUPS for leaf in leaves]

# Stages that genuinely need both inputs present before grompp can run.
_REQUIRES_INPUTS = {
    "make_index", "energy_minimization", "nvt_equilibration",
    "npt_equilibration", "production_md",
}


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.project: Optional[Project] = None
        self.engine = GromacsEngine()
        self._dark = False
        self._active_runner: Optional[SubprocessJobRunner] = None
        self._stage_output_buffer = ""
        self._pipeline_stop_requested = False

        self.setWindowTitle("MD Workbench — GROMACS")
        self.resize(1500, 900)

        self._build_pages()
        self._build_ui()
        self.apply_theme(dark=False)

    # ---- construction --------------------------------------------------

    def _build_pages(self):
        self.project_page = ProjectPage(self)
        self.index_page = IndexPage(self)
        self.em_page = EMPage(self)
        self.nvt_page = NVTPage(self)
        self.npt_page = NPTPage(self)
        self.md_page = MDPage(self)
        self.post_page = PostProcessPage(self)
        self.analysis_page = AnalysisPage(self)

        self._pages_by_key = {
            "project": self.project_page,
            "make_index": self.index_page,
            "energy_minimization": self.em_page,
            "nvt_equilibration": self.nvt_page,
            "npt_equilibration": self.npt_page,
            "production_md": self.md_page,
            "trajectory_processing": self.post_page,
            "analysis": self.analysis_page,
        }

    def _build_ui(self):
        self.sidebar = QTreeWidget()
        self.sidebar.setFixedWidth(230)
        self.sidebar.setHeaderHidden(True)
        self._nav_items_by_key: dict[str, QTreeWidgetItem] = {}
        for group_label, leaves in NAV_GROUPS:
            group_item = QTreeWidgetItem([group_label])
            group_font = QFont()
            group_font.setBold(True)
            group_font.setPointSize(group_font.pointSize() - 1)
            group_item.setFont(0, group_font)
            group_item.setFlags(Qt.ItemFlag.ItemIsEnabled)  # header row: not selectable
            self.sidebar.addTopLevelItem(group_item)
            for key, label in leaves:
                leaf_item = QTreeWidgetItem([label])
                leaf_item.setData(0, Qt.ItemDataRole.UserRole, key)
                group_item.addChild(leaf_item)
                self._nav_items_by_key[key] = leaf_item
        self.sidebar.expandAll()
        self.sidebar.currentItemChanged.connect(self._on_nav_changed)

        self.stack = QStackedWidget()
        for key, _ in NAV_ITEMS:
            self.stack.addWidget(self._pages_by_key[key])

        workspace_dock = self._build_workspace_dock()

        central = QWidget()
        h = QHBoxLayout(central)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        h.addWidget(self.sidebar)
        h.addWidget(self.stack, 1)
        self.setCentralWidget(central)

        self.log_console = LogConsole()
        log_dock = QDockWidget("Job Log", self)
        log_dock.setWidget(self.log_console)
        log_dock.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetMovable
            | QDockWidget.DockWidgetFeature.DockWidgetFloatable
        )
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, log_dock)
        self.resizeDocks([log_dock], [200], Qt.Orientation.Vertical)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, workspace_dock)
        self.resizeDocks([workspace_dock], [380], Qt.Orientation.Horizontal)

        toolbar = QToolBar("Main")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        theme_action = QAction("Toggle Theme", self)
        theme_action.triggered.connect(self._toggle_theme)
        toolbar.addAction(theme_action)

        save_action = QAction("Save Project", self)
        save_action.triggered.connect(self._save_project)
        toolbar.addAction(save_action)

        toolbar.addSeparator()

        self.run_all_action = QAction("Run Full Pipeline", self)
        self.run_all_action.triggered.connect(self._run_full_pipeline)
        toolbar.addAction(self.run_all_action)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_message = QLabel("No project loaded — start on the Project page.")
        self.status_bar.addWidget(self.status_message)

        self.sidebar.setCurrentItem(self._nav_items_by_key["project"])

    def _build_workspace_dock(self) -> QDockWidget:
        """The Maestro-inspired pairing of a 3D Workspace with a Project-
        Table-style entries list, docked together on the right so they're
        visible alongside whichever stage form is active in the center.

        The Workspace itself is two interchangeable tabs: a real
        interactive NGL.js renderer (cartoon/ball+stick/surface, like
        Maestro's own representations) when PyQt6-WebEngine + WebGL are
        available, and a dependency-light matplotlib scatter fallback for
        environments without GPU acceleration — common when GROMACS is run
        over a remote/HPC X11 connection, which is exactly this app's
        likely deployment context.
        """
        self.molecule_viewer = None
        self.structure_viewer = StructureViewer()
        self.entries_table = EntriesTable()
        self.entries_table.row_activated.connect(self.goto)

        viewer_tabs = QTabWidget()
        viewer_tabs.setDocumentMode(True)

        self.workspace_banner = QLabel("")
        self.workspace_banner.setWordWrap(True)
        self.workspace_banner.setStyleSheet(
            "color: #b8860b; font-size: 11px; padding: 4px 10px; background: rgba(184,134,11,0.08);"
        )
        self.workspace_banner.hide()

        try:
            from ui.widgets.molecule_viewer import MoleculeViewer
            self.molecule_viewer = MoleculeViewer()
            self.molecule_viewer.webgl_status_known.connect(self._on_webgl_status_known)
            viewer_tabs.addTab(self.molecule_viewer, "Interactive (3D)")
        except ImportError:
            pass  # PyQt6-WebEngine not installed — Lightweight tab below still works fully

        viewer_tabs.addTab(self.structure_viewer, "Lightweight")

        viewer_wrap = QWidget()
        vw = QVBoxLayout(viewer_wrap)
        vw.setContentsMargins(0, 0, 0, 0)
        vw.setSpacing(0)
        vw.addWidget(self.workspace_banner)
        vw.addWidget(viewer_tabs, 1)

        container = QSplitter(Qt.Orientation.Vertical)
        container.addWidget(viewer_wrap)

        entries_wrap = QWidget()
        ev = QVBoxLayout(entries_wrap)
        ev.setContentsMargins(10, 8, 10, 8)
        ev.setSpacing(6)
        entries_title = QLabel("Project Table")
        entries_title.setStyleSheet("font-weight: 700;")
        ev.addWidget(entries_title)
        ev.addWidget(self.entries_table, 1)
        container.addWidget(entries_wrap)
        container.setStretchFactor(0, 3)
        container.setStretchFactor(1, 2)

        dock = QDockWidget("Workspace", self)
        dock.setWidget(container)
        dock.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetMovable
            | QDockWidget.DockWidgetFeature.DockWidgetFloatable
        )
        return dock

    def _on_webgl_status_known(self, available: bool):
        if not available:
            self.workspace_banner.setText(
                "Hardware-accelerated 3D isn't available in this session (no WebGL) — "
                "use the Lightweight tab instead. This is common over remote/X11 connections."
            )
            self.workspace_banner.show()
        else:
            self.workspace_banner.hide()

    # ---- theme -----------------------------------------------------------

    def apply_theme(self, dark: bool):
        self._dark = dark
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(DARK_QSS if dark else LIGHT_QSS)

    def _toggle_theme(self):
        self.apply_theme(dark=not self._dark)

    # ---- navigation --------------------------------------------------------

    def _on_nav_changed(self, current: Optional[QTreeWidgetItem], _previous):
        if current is None:
            return
        key = current.data(0, Qt.ItemDataRole.UserRole)
        if key is None:
            return  # a group header row — not a real page, ignore
        page = self._pages_by_key[key]
        self.stack.setCurrentWidget(page)
        if hasattr(page, "refresh"):
            page.refresh()

    def goto(self, stage_id_or_key: str):
        key = "analysis" if stage_id_or_key.startswith("analysis_") else stage_id_or_key
        item = self._nav_items_by_key.get(key)
        if item is not None:
            self.sidebar.setCurrentItem(item)

    # ---- project lifecycle --------------------------------------------------

    def set_project(self, project: Project):
        self.project = project
        self.status_message.setText(f"Project: {project.name}  —  {project.root_dir}")
        self._refresh_all_pages()

    def warn_no_project(self):
        QMessageBox.warning(self, "No project", "Create or open a project on the Project page first.")

    def show_error(self, message: str):
        QMessageBox.critical(self, "Error", message)

    def _save_project(self):
        if self.project is None:
            self.warn_no_project()
            return
        self.project.save()
        self.status_message.setText(f"Saved project.json in {self.project.root_dir}")

    def _refresh_all_pages(self):
        for page in self._pages_by_key.values():
            if hasattr(page, "refresh"):
                page.refresh()
        self._refresh_workspace()

    def _refresh_workspace(self):
        """Keeps the Workspace 3D viewer and Project Table dock in sync —
        called any time stage status or the active project changes."""
        if self.project is None:
            self.structure_viewer.set_available_structures({})
            self.entries_table.refresh(None)
            return

        work_dir = self.project.work_dir()
        named_structures: dict[str, Path] = {}
        if self.project.gro_file is not None and self.project.gro_file.exists():
            named_structures["gromacs.gro (input)"] = self.project.gro_file
        for label, filename in [
            ("em.gro (after EM)", "em.gro"),
            ("nvt.gro (after NVT)", "nvt.gro"),
            ("npt.gro (after NPT)", "npt.gro"),
            ("md.gro (after production)", "md.gro"),
        ]:
            candidate = work_dir / filename
            if candidate.exists():
                named_structures[label] = candidate
        self.structure_viewer.set_available_structures(named_structures)
        self.entries_table.refresh(self.project)

        if self.molecule_viewer is not None and named_structures:
            # Most-recently-produced structure (dict preserves insertion order, which
            # follows pipeline order above) is the most useful default to show.
            latest_label = list(named_structures.keys())[-1]
            self.molecule_viewer.load_structure_file(named_structures[latest_label], label=latest_label)

    # ---- job execution (shared by every stage page) --------------------------

    def run_stage(self, stage_id: str, on_finished: Optional[Callable[[int], None]] = None):
        if self.project is None:
            self.warn_no_project()
            if on_finished:
                on_finished(-1)
            return

        if stage_id in _REQUIRES_INPUTS and (self.project.gro_file is None or self.project.top_file is None):
            self.show_error("Set both the .gro and .top input files on the Project page first.")
            if on_finished:
                on_finished(-1)
            return

        try:
            job = self.engine.build_job(stage_id, self.project)
        except Exception as exc:  # noqa: BLE001 — surface any builder bug to the user, not a crash
            self.show_error(f"Could not build job for stage '{stage_id}':\n{exc}")
            if on_finished:
                on_finished(-1)
            return

        self.project.set_status(stage_id, StageStatus.RUNNING)
        self._refresh_all_pages()
        self._stage_output_buffer = ""
        self._run_job_steps(stage_id, job.steps, 0, on_finished)

    def _run_job_steps(self, stage_id, steps, idx, on_finished):
        if idx >= len(steps):
            self.project.set_status(stage_id, StageStatus.DONE)
            if stage_id == "make_index":
                self.project.index_groups = self.engine.parse_index_groups(self._stage_output_buffer)
            self.project.save()
            self.log_console.append_success(f"\u2713 {get_stage(stage_id).name} completed.")
            self._refresh_all_pages()
            if on_finished:
                on_finished(0)
            return

        step = steps[idx]
        self.log_console.append_label(step.label or f"{stage_id} step {idx + 1}")

        runner = SubprocessJobRunner(self)
        self._active_runner = runner  # hold a reference so Qt doesn't garbage-collect it mid-run

        def _on_output(text: str):
            self._stage_output_buffer += text
            self.log_console.append_text(text)

        def _on_finished_step(code: int):
            if code != 0:
                self.project.set_status(stage_id, StageStatus.FAILED)
                self.project.save()
                self.log_console.append_failure(f"\u2717 {step.label or stage_id} exited with code {code}.")
                self._refresh_all_pages()
                self.show_error(
                    f"'{step.label or stage_id}' failed (exit code {code}).\n"
                    "Check the Job Log panel for the full GROMACS output."
                )
                if on_finished:
                    on_finished(code)
                return
            self._run_job_steps(stage_id, steps, idx + 1, on_finished)

        runner.output_received.connect(_on_output)
        runner.finished.connect(_on_finished_step)
        runner.run(step.cmd, step.cwd or self.project.work_dir(), step.stdin_text)

    # ---- full pipeline (mirrors complete_simulation.sh end-to-end) -----------

    def _run_full_pipeline(self):
        if self.project is None:
            self.warn_no_project()
            return
        stage_ids = [s.id for s in PIPELINE]
        self.run_all_action.setEnabled(False)
        self.log_console.append_label("Running full pipeline (all 11 stages)…")
        self._run_pipeline_from(stage_ids, 0)

    def _run_pipeline_from(self, stage_ids, idx):
        if idx >= len(stage_ids):
            self.run_all_action.setEnabled(True)
            self.log_console.append_success("\U0001F389 Full pipeline completed successfully!")
            return

        def _next(code):
            if code == 0:
                self._run_pipeline_from(stage_ids, idx + 1)
            else:
                self.run_all_action.setEnabled(True)
                self.log_console.append_failure(
                    f"Pipeline stopped at '{get_stage(stage_ids[idx]).name}'."
                )

        self.run_stage(stage_ids[idx], on_finished=_next)
