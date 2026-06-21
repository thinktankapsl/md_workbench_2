"""
ui/widgets/log_console.py

A single shared, dockable console all stages write into — mirrors watching
stdout scroll by when running complete_simulation.sh directly, except it's
attributable (each step prints a label line first) and stays color-coded.
"""

from __future__ import annotations

from PyQt6.QtWidgets import QPlainTextEdit
from PyQt6.QtGui import QTextCharFormat, QColor, QTextCursor, QFont
from PyQt6.QtCore import Qt


class LogConsole(QPlainTextEdit):
    LABEL_COLOR = QColor("#5fb0ff")
    ERROR_COLOR = QColor("#ef5a5a")
    OK_COLOR = QColor("#3ecf8e")
    DEFAULT_COLOR = QColor("#d8dce3")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("logConsole")
        self.setReadOnly(True)
        self.setMaximumBlockCount(20000)
        self.setFont(QFont("Consolas", 10))
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)

    def _append(self, text: str, color: QColor, bold: bool = False):
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        fmt = QTextCharFormat()
        fmt.setForeground(color)
        if bold:
            f = fmt.font()
            f.setBold(True)
            fmt.setFont(f)
        cursor.setCharFormat(fmt)
        cursor.insertText(text)
        self.setTextCursor(cursor)
        self.ensureCursorVisible()

    def append_label(self, text: str):
        """A step header, e.g. 'grompp (em)'."""
        self._append(f"\n>>> {text}\n", self.LABEL_COLOR, bold=True)

    def append_text(self, text: str):
        lowered = text.lower()
        if "fatal error" in lowered or "error" in lowered and "0 errors" not in lowered:
            self._append(text, self.ERROR_COLOR)
        else:
            self._append(text, self.DEFAULT_COLOR)

    def append_success(self, text: str):
        self._append(f"{text}\n", self.OK_COLOR, bold=True)

    def append_failure(self, text: str):
        self._append(f"{text}\n", self.ERROR_COLOR, bold=True)
