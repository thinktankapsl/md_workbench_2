"""
ui/widgets/status_badge.py

A QLabel whose text/QSS "role" property reflects a StageStatus, so pages
don't each hand-roll status coloring. Call set_status() whenever a stage's
state changes; the QSS in ui/theme.py keys off the `role` dynamic property.
"""

from __future__ import annotations

from PyQt6.QtWidgets import QLabel
from core.project import StageStatus

_TEXT = {
    StageStatus.PENDING: "Pending",
    StageStatus.RUNNING: "Running…",
    StageStatus.DONE: "Done",
    StageStatus.FAILED: "Failed",
    StageStatus.SKIPPED: "Skipped",
}


class StatusBadge(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.set_status(StageStatus.PENDING)

    def set_status(self, status: StageStatus):
        self.setText(_TEXT.get(status, status.value.title()))
        self.setProperty("role", f"status-{status.value}")
        style = self.style()
        if style is not None:
            style.unpolish(self)
            style.polish(self)
