"""
ui/pages/nvt_page.py
"""

from __future__ import annotations

from PyQt6.QtWidgets import QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit, QCheckBox

from ui.pages.mdp_stage_page import MdpStagePage
from config.mdp_templates import DEFAULT_NVT


class NVTPage(MdpStagePage):
    STAGE_ID = "nvt_equilibration"
    MDP_KEY = "nvt"
    TITLE = "3. NVT Equilibration"
    DESCRIPTION = (
        "Constant volume/temperature equilibration with position restraints "
        "on the solute, starting from generated velocities."
    )

    def _build_fields(self, form):
        self.nsteps = QSpinBox()
        self.nsteps.setRange(100, 50_000_000)
        self.nsteps.setSingleStep(1000)
        self.nsteps.setValue(DEFAULT_NVT["nsteps"])
        form.addRow("Steps", self.nsteps)

        self.dt = QDoubleSpinBox()
        self.dt.setRange(0.0001, 0.01)
        self.dt.setDecimals(4)
        self.dt.setSingleStep(0.0005)
        self.dt.setValue(DEFAULT_NVT["dt"])
        form.addRow("Time step dt (ps)", self.dt)

        self.temperature = QDoubleSpinBox()
        self.temperature.setRange(0.0, 500.0)
        self.temperature.setDecimals(1)
        self.temperature.setValue(DEFAULT_NVT["temperature"])
        form.addRow("Reference temperature (K)", self.temperature)

        self.thermostat = QComboBox()
        self.thermostat.addItems(["V-rescale", "Nose-Hoover", "Berendsen"])
        form.addRow("Thermostat", self.thermostat)

        self.tau_t = QDoubleSpinBox()
        self.tau_t.setRange(0.01, 10.0)
        self.tau_t.setDecimals(2)
        self.tau_t.setValue(DEFAULT_NVT["tau_t"])
        form.addRow("Coupling time tau_t (ps)", self.tau_t)

        self.tc_grps = QLineEdit(DEFAULT_NVT["tc_grps"])
        form.addRow("Temperature coupling groups (space-separated)", self.tc_grps)

        self.posres = QCheckBox("Apply position restraints (-DPOSRES)")
        self.posres.setChecked(DEFAULT_NVT["posres"])
        form.addRow("", self.posres)

        self.gen_seed = QSpinBox()
        self.gen_seed.setRange(-1, 2_147_483_647)
        self.gen_seed.setValue(DEFAULT_NVT["gen_seed"])
        form.addRow("Velocity generation seed (-1 = random)", self.gen_seed)

        self.rcoulomb = QDoubleSpinBox()
        self.rcoulomb.setRange(0.5, 3.0)
        self.rcoulomb.setDecimals(2)
        self.rcoulomb.setValue(DEFAULT_NVT["rcoulomb"])
        form.addRow("Coulomb cutoff (nm)", self.rcoulomb)

        self.rvdw = QDoubleSpinBox()
        self.rvdw.setRange(0.5, 3.0)
        self.rvdw.setDecimals(2)
        self.rvdw.setValue(DEFAULT_NVT["rvdw"])
        form.addRow("Van der Waals cutoff (nm)", self.rvdw)

        self.nstxout = QSpinBox()
        self.nstxout.setRange(1, 1_000_000)
        self.nstxout.setValue(DEFAULT_NVT["nstxout"])
        form.addRow("Output frequency (nstxout/energy/log)", self.nstxout)

    def _collect_params(self) -> dict:
        return dict(
            nsteps=self.nsteps.value(),
            dt=self.dt.value(),
            temperature=self.temperature.value(),
            thermostat=self.thermostat.currentText(),
            tau_t=self.tau_t.value(),
            tc_grps=self.tc_grps.text().strip() or DEFAULT_NVT["tc_grps"],
            posres=self.posres.isChecked(),
            gen_seed=self.gen_seed.value(),
            rcoulomb=self.rcoulomb.value(),
            rvdw=self.rvdw.value(),
            nstxout=self.nstxout.value(),
        )
