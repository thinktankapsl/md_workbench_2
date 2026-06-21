"""
ui/widgets/molecule_viewer.py

A persistent 3D "Workspace" (Maestro's term) showing whatever structure the
project has most recently produced. Wraps QWebEngineView pointed at
ui/assets/viewer.html, which embeds a fully self-contained, locally bundled
copy of NGL.js (ui/assets/vendor/ngl.js) — no CDN, no internet connection
needed at runtime.
"""

from __future__ import annotations

from pathlib import Path
import json

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtCore import QUrl, pyqtSignal

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
_VIEWER_HTML = _ASSETS_DIR / "viewer.html"

# Extensions NGL can parse natively that this app might hand it.
_SUPPORTED_EXTENSIONS = {"gro", "pdb", "pdbqt", "cif", "mol2", "sdf", "xyz"}


class MoleculeViewer(QWidget):
    webgl_status_known = pyqtSignal(bool)  # emitted once, after first load, with WebGL availability

    def __init__(self, parent=None):
        super().__init__(parent)
        self._ready = False
        self._pending_load: tuple[str, str] | None = None
        self._current_label = "No structure loaded"
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(10, 8, 10, 8)
        toolbar.setSpacing(6)

        self.title_label = QLabel("Workspace — no structure loaded")
        self.title_label.setStyleSheet("font-weight: 600;")
        toolbar.addWidget(self.title_label)
        toolbar.addStretch(1)

        for label, kind in [
            ("Cartoon", "cartoon"),
            ("Ball+Stick", "ball+stick"),
            ("Line", "line"),
            ("Surface", "surface"),
        ]:
            btn = QPushButton(label)
            btn.setProperty("secondary", True)
            btn.clicked.connect(lambda _checked, k=kind: self.set_representation(k))
            toolbar.addWidget(btn)

        reset_btn = QPushButton("Reset View")
        reset_btn.setProperty("secondary", True)
        reset_btn.clicked.connect(self.reset_view)
        toolbar.addWidget(reset_btn)

        layout.addLayout(toolbar)

        self.view = QWebEngineView()
        self.view.loadFinished.connect(self._on_load_finished)
        self.view.setUrl(QUrl.fromLocalFile(str(_VIEWER_HTML)))
        layout.addWidget(self.view, 1)

    # ---- public API -----------------------------------------------------

    def load_structure_file(self, path: Path | str, label: str | None = None):
        path = Path(path)
        ext = path.suffix.lstrip(".").lower()
        if ext not in _SUPPORTED_EXTENSIONS:
            ext = "pdb"  # best-effort fallback; NGL will report a parse error if wrong
        try:
            text = path.read_text(errors="replace")
        except OSError:
            return
        self._current_label = label or path.name
        self.title_label.setText(f"Workspace — {self._current_label}")
        self._load_text(text, ext)

    def set_representation(self, kind: str):
        self._run_js(f"window.setRepresentation({json.dumps(kind)});")

    def reset_view(self):
        self._run_js("window.resetView();")

    def clear(self):
        self._current_label = "No structure loaded"
        self.title_label.setText("Workspace — no structure loaded")
        self._run_js("window.clearStructure();")

    # ---- internals -----------------------------------------------------

    def _load_text(self, text: str, ext: str):
        if not self._ready:
            self._pending_load = (text, ext)
            return
        js = f"window.loadStructureFromText({json.dumps(text)}, {json.dumps(ext)});"
        self._run_js(js)

    def _on_load_finished(self, ok: bool):
        self._ready = ok
        if ok and self._pending_load is not None:
            text, ext = self._pending_load
            self._pending_load = None
            self._load_text(text, ext)
        if ok:
            self.view.page().runJavaScript(
                "!!(window.stage && window.stage.viewer && window.stage.viewer.renderer);",
                self._on_webgl_check,
            )

    def _on_webgl_check(self, available: bool):
        self.webgl_status_known.emit(bool(available))

    def _run_js(self, script: str):
        if self._ready:
            self.view.page().runJavaScript(script)
