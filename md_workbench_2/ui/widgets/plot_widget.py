"""
ui/widgets/plot_widget.py

Embeds a matplotlib figure in a QWidget with a navigation toolbar (pan/zoom/
save-as-png), and knows how to plot a parsed XvgData directly so analysis
pages don't each reimplement plotting.
"""

from __future__ import annotations

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt6.QtCore import Qt
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure

from analysis.xvg import XvgData


class PlotWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.figure = Figure(figsize=(5, 3.2), tight_layout=True)
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.toolbar = NavigationToolbar2QT(self.canvas, self)
        self._ax = self.figure.add_subplot(111)

        self._empty_label = QLabel("No data yet — run this analysis to see a plot.")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas)
        layout.addWidget(self._empty_label)
        self._set_has_data(False)

    def _set_has_data(self, has_data: bool):
        self.canvas.setVisible(has_data)
        self.toolbar.setVisible(has_data)
        self._empty_label.setVisible(not has_data)

    def clear(self):
        self._ax.clear()
        self.canvas.draw_idle()
        self._set_has_data(False)

    def plot_xvg(self, data: XvgData, fallback_title: str = ""):
        self._ax.clear()
        if not data.columns or len(data.columns) < 2:
            self._set_has_data(False)
            return

        x = data.columns[0]
        for series, legend in zip(data.y_series(), data.legends):
            self._ax.plot(x, series, linewidth=1.4, label=legend)

        if data.title or fallback_title:
            self._ax.set_title(data.title or fallback_title, fontsize=10)
        if data.xlabel:
            self._ax.set_xlabel(data.xlabel, fontsize=9)
        if data.ylabel:
            self._ax.set_ylabel(data.ylabel, fontsize=9)
        if len(data.legends) > 1:
            self._ax.legend(fontsize=8)
        self._ax.tick_params(labelsize=8)
        self._ax.grid(True, alpha=0.25)

        self.canvas.draw_idle()
        self._set_has_data(True)
