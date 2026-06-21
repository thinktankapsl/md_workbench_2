"""
ui/theme.py

Two flat QSS stylesheets. Kept deliberately simple (no gradients/shadows
that Qt's CSS subset renders inconsistently across platforms) so the app
looks clean on Windows, macOS, and Linux alike.
"""

DARK_QSS = """
QMainWindow, QWidget { background-color: #1e2228; color: #e6e9ef; font-size: 13px; }
QListWidget { background-color: #161a1f; border: none; outline: 0; padding: 6px; }
QListWidget::item { padding: 10px 12px; border-radius: 6px; margin: 2px 0; }
QListWidget::item:selected { background-color: #2f6fed; color: #ffffff; }
QListWidget::item:hover:!selected { background-color: #262b33; }

QTreeWidget { background-color: #161a1f; border: none; outline: 0; padding: 6px; }
QTreeWidget::item { padding: 7px 8px; border-radius: 6px; margin: 1px 0; }
QTreeWidget::item:selected { background-color: #2f6fed; color: #ffffff; }
QTreeWidget::item:hover:!selected { background-color: #262b33; }
QTreeWidget::branch { background: transparent; }

QTableWidget { background-color: #161a1f; border: none; gridline-color: #2a2f38; }
QTableWidget::item { padding: 4px 6px; }
QTableWidget::item:selected { background-color: #2f6fed; color: #ffffff; }
QHeaderView::section { background-color: #1e2228; color: #9fb4e0; border: none; padding: 6px; font-weight: 600; }

QGroupBox { border: 1px solid #333944; border-radius: 8px; margin-top: 14px; padding-top: 10px; font-weight: 600; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; color: #9fb4e0; }

QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QPlainTextEdit, QTextEdit {
  background-color: #262b33; border: 1px solid #3a4150; border-radius: 5px;
  padding: 5px 7px; color: #e6e9ef; selection-background-color: #2f6fed;
}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border: 1px solid #2f6fed; }

QPushButton {
  background-color: #2f6fed; color: white; border: none; border-radius: 6px;
  padding: 8px 16px; font-weight: 600;
}
QPushButton:hover { background-color: #2a63d6; }
QPushButton:pressed { background-color: #2455bd; }
QPushButton:disabled { background-color: #3a4150; color: #80879a; }
QPushButton[secondary="true"] { background-color: #2f343d; color: #e6e9ef; }
QPushButton[secondary="true"]:hover { background-color: #3a4150; }
QPushButton[danger="true"] { background-color: #c0392b; }
QPushButton[danger="true"]:hover { background-color: #a93226; }

QPlainTextEdit#logConsole { background-color: #11141a; font-family: "Consolas","Menlo","Monaco",monospace; }

QDockWidget { titlebar-close-icon: none; color: #e6e9ef; }
QDockWidget::title { background-color: #161a1f; padding: 6px; }

QLabel[role="status-pending"] { color: #80879a; font-weight: 600; }
QLabel[role="status-running"] { color: #e8b339; font-weight: 600; }
QLabel[role="status-done"] { color: #3ecf8e; font-weight: 600; }
QLabel[role="status-failed"] { color: #ef5a5a; font-weight: 600; }

QScrollBar:vertical { background: #1e2228; width: 10px; }
QScrollBar::handle:vertical { background: #3a4150; border-radius: 5px; min-height: 24px; }
QSplitter::handle { background-color: #11141a; }
QToolBar { background-color: #161a1f; border: none; spacing: 6px; padding: 4px; }
"""

LIGHT_QSS = """
QMainWindow, QWidget { background-color: #f5f6f8; color: #1c2128; font-size: 13px; }
QListWidget { background-color: #ffffff; border: 1px solid #dde1e8; outline: 0; padding: 6px; }
QListWidget::item { padding: 10px 12px; border-radius: 6px; margin: 2px 0; }
QListWidget::item:selected { background-color: #2f6fed; color: #ffffff; }
QListWidget::item:hover:!selected { background-color: #eef1f7; }

QTreeWidget { background-color: #ffffff; border: 1px solid #dde1e8; outline: 0; padding: 6px; }
QTreeWidget::item { padding: 7px 8px; border-radius: 6px; margin: 1px 0; }
QTreeWidget::item:selected { background-color: #2f6fed; color: #ffffff; }
QTreeWidget::item:hover:!selected { background-color: #eef1f7; }
QTreeWidget::branch { background: transparent; }

QTableWidget { background-color: #ffffff; border: 1px solid #dde1e8; gridline-color: #eef1f7; }
QTableWidget::item { padding: 4px 6px; }
QTableWidget::item:selected { background-color: #2f6fed; color: #ffffff; }
QHeaderView::section { background-color: #f5f6f8; color: #2f6fed; border: none; border-bottom: 1px solid #dde1e8; padding: 6px; font-weight: 600; }

QGroupBox { border: 1px solid #dde1e8; border-radius: 8px; margin-top: 14px; padding-top: 10px; font-weight: 600; background: #ffffff; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; color: #2f6fed; }

QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QPlainTextEdit, QTextEdit {
  background-color: #ffffff; border: 1px solid #c7cdd9; border-radius: 5px;
  padding: 5px 7px; color: #1c2128; selection-background-color: #2f6fed; selection-color: white;
}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border: 1px solid #2f6fed; }

QPushButton {
  background-color: #2f6fed; color: white; border: none; border-radius: 6px;
  padding: 8px 16px; font-weight: 600;
}
QPushButton:hover { background-color: #2a63d6; }
QPushButton:pressed { background-color: #2455bd; }
QPushButton:disabled { background-color: #c7cdd9; color: #80879a; }
QPushButton[secondary="true"] { background-color: #eef1f7; color: #1c2128; }
QPushButton[secondary="true"]:hover { background-color: #dde1e8; }
QPushButton[danger="true"] { background-color: #c0392b; }
QPushButton[danger="true"]:hover { background-color: #a93226; }

QPlainTextEdit#logConsole { background-color: #11141a; color: #d8dce3; font-family: "Consolas","Menlo","Monaco",monospace; }

QDockWidget { titlebar-close-icon: none; }
QDockWidget::title { background-color: #ffffff; padding: 6px; border-bottom: 1px solid #dde1e8; }

QLabel[role="status-pending"] { color: #80879a; font-weight: 600; }
QLabel[role="status-running"] { color: #b8860b; font-weight: 600; }
QLabel[role="status-done"] { color: #1d8a55; font-weight: 600; }
QLabel[role="status-failed"] { color: #c0392b; font-weight: 600; }

QSplitter::handle { background-color: #dde1e8; }
QToolBar { background-color: #ffffff; border-bottom: 1px solid #dde1e8; spacing: 6px; padding: 4px; }
"""
