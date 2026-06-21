"""
ui/pages/em_page.py
"""

from __future__ import annotations

from PyQt6.QtWidgets import QComboBox, QSpinBox, QDoubleSpinBox

from ui.pages.mdp_stage_page import MdpStagePage
from config.mdp_templates import DEFAULT_EM


class EMPage(MdpStagePage):
    STAGE_ID = "energy_minimization"
    MDP_KEY = "em"
    TITLE = "2. Energy Minimization"
    DESCRIPTION = (
        "Steepest-descent (or conjugate-gradient) minimization of the "
        "solvated system before any dynamics run."
    )

    def _build_fields(self, form):
        self.integrator = QComboBox()
        self.integrator.addItems(["steep", "cg"])
        form.addRow("Algorithm", self.integrator)

        self.nsteps = QSpinBox()
        self.nsteps.setRange(100, 10_000_000)
        self.nsteps.setSingleStep(1000)
        self.nsteps.setValue(DEFAULT_EM["nsteps"])
        form.addRow("Maximum steps", self.nsteps)

        self.emtol = QDoubleSpinBox()
        self.emtol.setRange(1.0, 100000.0)
        self.emtol.setDecimals(1)
        self.emtol.setValue(DEFAULT_EM["emtol"])
        form.addRow("Energy tolerance (emtol, kJ/mol/nm)", self.emtol)

        self.emstep = QDoubleSpinBox()
        self.emstep.setRange(0.0001, 1.0)
        self.emstep.setDecimals(4)
        self.emstep.setSingleStep(0.001)
        self.emstep.setValue(DEFAULT_EM["emstep"])
        form.addRow("Initial step size (emstep, nm)", self.emstep)

        self.rcoulomb = QDoubleSpinBox()
        self.rcoulomb.setRange(0.5, 3.0)
        self.rcoulomb.setDecimals(2)
        self.rcoulomb.setValue(DEFAULT_EM["rcoulomb"])
        form.addRow("Coulomb cutoff (nm)", self.rcoulomb)

        self.rvdw = QDoubleSpinBox()
        self.rvdw.setRange(0.5, 3.0)
        self.rvdw.setDecimals(2)
        self.rvdw.setValue(DEFAULT_EM["rvdw"])
        form.addRow("Van der Waals cutoff (nm)", self.rvdw)

        self.nstlist = QSpinBox()
        self.nstlist.setRange(1, 100)
        self.nstlist.setValue(DEFAULT_EM["nstlist"])
        form.addRow("Neighbor list update frequency (nstlist)", self.nstlist)

    def _collect_params(self) -> dict:
        return dict(
            integrator=self.integrator.currentText(),
            nsteps=self.nsteps.value(),
            emtol=self.emtol.value(),
            emstep=self.emstep.value(),
            rcoulomb=self.rcoulomb.value(),
            rvdw=self.rvdw.value(),
            nstlist=self.nstlist.value(),
        )
