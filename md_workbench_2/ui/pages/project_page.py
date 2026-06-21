"""
ui/pages/project_page.py

Where a session starts: pick a working directory and the two real inputs
GROMACS needs (a .gro coordinate file and a .top topology), point at a gmx
binary, and either create a fresh Project or reload one from project.json.
"""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QFormLayout, QGroupBox, QLineEdit, QPushButton,
    QHBoxLayout, QFileDialog, QSpinBox, QLabel, QMessageBox
)

from core.project import Project


class ProjectPage(QWidget):
    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        title = QLabel("Project")
        title.setStyleSheet("font-size: 18px; font-weight: 700;")
        layout.addWidget(title)
        subtitle = QLabel(
            "Set up a working directory and inputs, then move through the "
            "pipeline using the list on the left."
        )
        subtitle.setWordWrap(True)
        layout.addWidget(subtitle)

        # --- basics ---
        basics = QGroupBox("Project Basics")
        form = QFormLayout(basics)
        self.name_edit = QLineEdit("md_run_1")
        self.root_dir_edit, root_browse = self._dir_row(self._pick_root_dir)
        form.addRow("Project name", self.name_edit)
        form.addRow("Working directory", root_browse)
        layout.addWidget(basics)

        # --- inputs ---
        inputs = QGroupBox("Input Files")
        iform = QFormLayout(inputs)
        self.gro_edit, gro_row = self._file_row(self._pick_gro, "*.gro")
        self.top_edit, top_row = self._file_row(self._pick_top, "*.top")
        iform.addRow("Coordinate file (.gro)", gro_row)
        iform.addRow("Topology file (.top)", top_row)
        layout.addWidget(inputs)

        # --- engine config ---
        engine = QGroupBox("GROMACS Engine")
        eform = QFormLayout(engine)
        self.gmx_bin_edit = QLineEdit("gmx")
        eform.addRow("gmx executable / module", self.gmx_bin_edit)

        self.maxwarn_index = self._spin(0, 20, 1)
        self.maxwarn_nvt = self._spin(0, 20, 2)
        self.maxwarn_npt = self._spin(0, 20, 3)
        self.maxwarn_md = self._spin(0, 20, 1)
        eform.addRow("maxwarn — index/EM", self.maxwarn_index)
        eform.addRow("maxwarn — NVT", self.maxwarn_nvt)
        eform.addRow("maxwarn — NPT", self.maxwarn_npt)
        eform.addRow("maxwarn — production MD", self.maxwarn_md)

        self.mdrun_extra_edit = QLineEdit("")
        self.mdrun_extra_edit.setPlaceholderText("e.g. -ntmpi 1 -ntomp 8 -nb gpu -pme gpu")
        eform.addRow("Extra mdrun flags (GPU/threads)", self.mdrun_extra_edit)
        layout.addWidget(engine)

        # --- actions ---
        actions = QHBoxLayout()
        create_btn = QPushButton("Create / Update Project")
        create_btn.clicked.connect(self._create_project)
        open_btn = QPushButton("Open Existing Project…")
        open_btn.setProperty("secondary", True)
        open_btn.clicked.connect(self._open_project)
        actions.addWidget(create_btn)
        actions.addWidget(open_btn)
        actions.addStretch(1)
        layout.addLayout(actions)

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        layout.addStretch(1)

    # ---- small UI builders -------------------------------------------

    def _spin(self, lo, hi, val):
        s = QSpinBox()
        s.setRange(lo, hi)
        s.setValue(val)
        return s

    def _dir_row(self, on_browse):
        edit = QLineEdit(str(Path.cwd() / "md_project"))
        btn = QPushButton("Browse…")
        btn.setProperty("secondary", True)
        btn.clicked.connect(on_browse)
        row = QWidget()
        h = QHBoxLayout(row)
        h.setContentsMargins(0, 0, 0, 0)
        h.addWidget(edit)
        h.addWidget(btn)
        return edit, row

    def _file_row(self, on_browse, filter_str):
        edit = QLineEdit("")
        btn = QPushButton("Browse…")
        btn.setProperty("secondary", True)
        btn.clicked.connect(lambda: on_browse(edit, filter_str))
        row = QWidget()
        h = QHBoxLayout(row)
        h.setContentsMargins(0, 0, 0, 0)
        h.addWidget(edit)
        h.addWidget(btn)
        return edit, row

    # ---- handlers -------------------------------------------------------

    def _pick_root_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Choose working directory")
        if d:
            self.root_dir_edit.setText(d)

    def _pick_gro(self, edit, _filter):
        f, _ = QFileDialog.getOpenFileName(self, "Choose .gro file", "", "GRO files (*.gro);;All files (*)")
        if f:
            edit.setText(f)

    def _pick_top(self, edit, _filter):
        f, _ = QFileDialog.getOpenFileName(self, "Choose .top file", "", "Topology files (*.top);;All files (*)")
        if f:
            edit.setText(f)

    def _create_project(self):
        name = self.name_edit.text().strip()
        root = self.root_dir_edit.text().strip()
        if not name or not root:
            QMessageBox.warning(self, "Missing info", "Project name and working directory are required.")
            return

        project = Project(name=name, root_dir=Path(root))
        gro = self.gro_edit.text().strip()
        top = self.top_edit.text().strip()
        project.gro_file = Path(gro) if gro else None
        project.top_file = Path(top) if top else None
        project.gmx_bin = self.gmx_bin_edit.text().strip() or "gmx"
        project.maxwarn_index = self.maxwarn_index.value()
        project.maxwarn_nvt = self.maxwarn_nvt.value()
        project.maxwarn_npt = self.maxwarn_npt.value()
        project.maxwarn_md = self.maxwarn_md.value()
        project.mdrun_extra_args = self.mdrun_extra_edit.text().strip()

        # Copy inputs into the run directory so every later stage can refer
        # to them by a short, predictable, in-project path.
        try:
            project.work_dir().mkdir(parents=True, exist_ok=True)
            if project.gro_file and project.gro_file.exists():
                target = project.work_dir() / "gromacs.gro"
                target.write_bytes(project.gro_file.read_bytes())
                project.gro_file = target
            if project.top_file and project.top_file.exists():
                target = project.work_dir() / "gromacs.top"
                target.write_bytes(project.top_file.read_bytes())
                project.top_file = target
        except OSError as exc:
            QMessageBox.critical(self, "Could not copy inputs", str(exc))
            return

        project.save()
        self.main_window.set_project(project)
        self.status_label.setText(f"Project ready at {project.root_dir}")

    def _open_project(self):
        f, _ = QFileDialog.getOpenFileName(self, "Open project.json", "", "Project files (project.json)")
        if not f:
            return
        try:
            project = Project.load(Path(f))
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "Could not load project", str(exc))
            return
        self.main_window.set_project(project)
        self.name_edit.setText(project.name)
        self.root_dir_edit.setText(str(project.root_dir))
        self.gro_edit.setText(str(project.gro_file or ""))
        self.top_edit.setText(str(project.top_file or ""))
        self.gmx_bin_edit.setText(project.gmx_bin)
        self.maxwarn_index.setValue(project.maxwarn_index)
        self.maxwarn_nvt.setValue(project.maxwarn_nvt)
        self.maxwarn_npt.setValue(project.maxwarn_npt)
        self.maxwarn_md.setValue(project.maxwarn_md)
        self.mdrun_extra_edit.setText(project.mdrun_extra_args)
        self.status_label.setText(f"Loaded project from {f}")
