"""
ui/pages/mdp_stage_page.py

EM, NVT, NPT, and production MD pages share the same shape: a parameter
form, a "Write .mdp" step, then "grompp + mdrun" via the engine. This base
class owns that shared plumbing; each subclass only declares its fields and
how to turn them into a parameter dict for config/mdp_templates.py.
"""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QGroupBox, QLabel,
    QPushButton, QPlainTextEdit
)

from config.mdp_templates import GENERATORS
from ui.widgets.status_badge import StatusBadge
from core.project import StageStatus


class MdpStagePage(QWidget):
    STAGE_ID: str = ""
    MDP_KEY: str = ""       # "em" | "nvt" | "npt" | "md"
    TITLE: str = ""
    DESCRIPTION: str = ""

    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self._build_ui()

    # ---- subclasses implement these ----------------------------------

    def _build_fields(self, form: QFormLayout):
        raise NotImplementedError

    def _collect_params(self) -> dict:
        raise NotImplementedError

    # ---- shared layout -------------------------------------------------

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        header = QHBoxLayout()
        title = QLabel(self.TITLE)
        title.setStyleSheet("font-size: 18px; font-weight: 700;")
        header.addWidget(title)
        header.addStretch(1)
        self.badge = StatusBadge()
        header.addWidget(self.badge)
        layout.addLayout(header)

        if self.DESCRIPTION:
            desc = QLabel(self.DESCRIPTION)
            desc.setWordWrap(True)
            layout.addWidget(desc)

        params_box = QGroupBox("Parameters")
        form = QFormLayout(params_box)
        self._build_fields(form)
        layout.addWidget(params_box)

        actions = QHBoxLayout()
        gen_btn = QPushButton("Write .mdp")
        gen_btn.setProperty("secondary", True)
        gen_btn.clicked.connect(self._on_generate)
        self.run_btn = QPushButton(f"Run grompp + mdrun ({self.MDP_KEY})")
        self.run_btn.clicked.connect(self._on_run)
        actions.addWidget(gen_btn)
        actions.addWidget(self.run_btn)
        actions.addStretch(1)
        layout.addLayout(actions)

        preview_box = QGroupBox(f"{self.MDP_KEY}.mdp preview")
        preview_layout = QVBoxLayout(preview_box)
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setMaximumHeight(220)
        self.preview.setStyleSheet('font-family: "Consolas","Menlo","Monaco",monospace; font-size: 11px;')
        preview_layout.addWidget(self.preview)
        layout.addWidget(preview_box, 1)

    # ---- behaviour -------------------------------------------------------

    def refresh(self):
        project = self.main_window.project
        if project is None:
            self.badge.set_status(StageStatus.PENDING)
            return
        self.badge.set_status(project.status(self.STAGE_ID))
        mdp_path = getattr(project, f"{self.MDP_KEY}_mdp", None)
        if mdp_path is not None and mdp_path.exists():
            self.preview.setPlainText(mdp_path.read_text())

    def _generate_text(self) -> str:
        generator, _ = GENERATORS[self.MDP_KEY]
        return generator(self._collect_params())

    def _on_generate(self) -> bool:
        project = self.main_window.project
        if project is None:
            self.main_window.warn_no_project()
            return False
        text = self._generate_text()
        target = project.work_dir() / f"{self.MDP_KEY}.mdp"
        target.write_text(text)
        setattr(project, f"{self.MDP_KEY}_mdp", target)
        project.save()
        self.preview.setPlainText(text)
        return True

    def _on_run(self):
        project = self.main_window.project
        if project is None:
            self.main_window.warn_no_project()
            return
        if not self._on_generate():
            return
        self.run_btn.setEnabled(False)
        self.main_window.run_stage(self.STAGE_ID, on_finished=self._on_finished)

    def _on_finished(self, code: int):
        self.run_btn.setEnabled(True)
        self.refresh()
