#!/usr/bin/env python3
"""
main.py — entry point for MD Workbench.

Run with:
    python main.py

Requires PyQt6 and matplotlib (see requirements.txt), and a working `gmx`
on PATH — or a full path / module-load wrapper script set as the "gmx
executable" on the Project page. This GUI orchestrates GROMACS; it does not
bundle, install, or compile GROMACS itself.
"""

import sys

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from ui.main_window import MainWindow


def main() -> int:
    # Must be set before QApplication is constructed — required for the
    # optional NGL.js-based 3D Workspace tab (PyQt6-WebEngine) to initialize
    # correctly. Harmless no-op if that optional dependency isn't installed.
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)

    app = QApplication(sys.argv)
    app.setApplicationName("MD Workbench")
    app.setOrganizationName("MD Workbench")

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
