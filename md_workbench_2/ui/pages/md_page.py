"""
ui/pages/md_page.py
"""

from __future__ import annotations

from PyQt6.QtWidgets import QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit, QLabel

from ui.pages.mdp_stage_page import MdpStagePage
from config.mdp_templates import DEFAULT_MD


class MDPage(MdpStagePage):
    STAGE_ID = "production_md"
    MDP_KEY = "md"
    TITLE = "5. Production MD"
    DESCRIPTION = (
        "The main simulation run, continuing from the NPT checkpoint with "
        "restraints lifted. Length here is what determines wall-clock time — "
        "use the maxwarn / hardware fields on the Project page for GPU and "
        "thread settings."
    )

    def _build_fields(self, form):
        self.nsteps = QSpinBox()
        self.nsteps.setRange(1000, 2_000_000_000)
        self.nsteps.setSingleStep(10000)
        self.nsteps.setValue(DEFAULT_MD["nsteps"])
        form.addRow("Steps", self.nsteps)

        self.dt = QDoubleSpinBox()
        self.dt.setRange(0.0001, 0.01)
        self.dt.setDecimals(4)
        self.dt.setSingleStep(0.0005)
        self.dt.setValue(DEFAULT_MD["dt"])
        form.addRow("Time step dt (ps)", self.dt)

        self.length_label = QLabel("")
        form.addRow("≈ simulated time", self.length_label)
        self.nsteps.valueChanged.connect(self._update_length_label)
        self.dt.valueChanged.connect(self._update_length_label)
        self._update_length_label()

        self.temperature = QDoubleSpinBox()
        self.temperature.setRange(0.0, 500.0)
        self.temperature.setDecimals(1)
        self.temperature.setValue(DEFAULT_MD["temperature"])
        form.addRow("Reference temperature (K)", self.temperature)

        self.pressure = QDoubleSpinBox()
        self.pressure.setRange(0.0, 10000.0)
        self.pressure.setDecimals(2)
        self.pressure.setValue(DEFAULT_MD["pressure"])
        form.addRow("Reference pressure (bar)", self.pressure)

        self.thermostat = QComboBox()
        self.thermostat.addItems(["V-rescale", "Nose-Hoover", "Berendsen"])
        form.addRow("Thermostat", self.thermostat)

        self.barostat = QComboBox()
        self.barostat.addItems(["Parrinello-Rahman", "Berendsen", "C-rescale"])
        form.addRow("Barostat", self.barostat)

        self.tau_t = QDoubleSpinBox()
        self.tau_t.setRange(0.01, 10.0)
        self.tau_t.setDecimals(2)
        self.tau_t.setValue(DEFAULT_MD["tau_t"])
        form.addRow("Coupling time tau_t (ps)", self.tau_t)

        self.tau_p = QDoubleSpinBox()
        self.tau_p.setRange(0.1, 20.0)
        self.tau_p.setDecimals(2)
        self.tau_p.setValue(DEFAULT_MD["tau_p"])
        form.addRow("Coupling time tau_p (ps)", self.tau_p)

        self.compressibility = QLineEdit(str(DEFAULT_MD["compressibility"]))
        form.addRow("Compressibility (bar^-1)", self.compressibility)

        self.tc_grps = QLineEdit(DEFAULT_MD["tc_grps"])
        form.addRow("Temperature coupling groups (space-separated)", self.tc_grps)

        self.rcoulomb = QDoubleSpinBox()
        self.rcoulomb.setRange(0.5, 3.0)
        self.rcoulomb.setDecimals(2)
        self.rcoulomb.setValue(DEFAULT_MD["rcoulomb"])
        form.addRow("Coulomb cutoff (nm)", self.rcoulomb)

        self.rvdw = QDoubleSpinBox()
        self.rvdw.setRange(0.5, 3.0)
        self.rvdw.setDecimals(2)
        self.rvdw.setValue(DEFAULT_MD["rvdw"])
        form.addRow("Van der Waals cutoff (nm)", self.rvdw)

        self.nstxout_compressed = QSpinBox()
        self.nstxout_compressed.setRange(1, 1_000_000)
        self.nstxout_compressed.setValue(DEFAULT_MD["nstxout_compressed"])
        form.addRow("Trajectory output frequency (nstxout-compressed)", self.nstxout_compressed)

    def _update_length_label(self):
        ns = self.nsteps.value() * self.dt.value() / 1000.0
        self.length_label.setText(f"{ns:,.2f} ns")

    def _collect_params(self) -> dict:
        try:
            compressibility = float(self.compressibility.text())
        except ValueError:
            compressibility = DEFAULT_MD["compressibility"]
        return dict(
            nsteps=self.nsteps.value(),
            dt=self.dt.value(),
            temperature=self.temperature.value(),
            pressure=self.pressure.value(),
            thermostat=self.thermostat.currentText(),
            barostat=self.barostat.currentText(),
            tau_t=self.tau_t.value(),
            tau_p=self.tau_p.value(),
            compressibility=compressibility,
            tc_grps=self.tc_grps.text().strip() or DEFAULT_MD["tc_grps"],
            rcoulomb=self.rcoulomb.value(),
            rvdw=self.rvdw.value(),
            nstxout_compressed=self.nstxout_compressed.value(),
        )
