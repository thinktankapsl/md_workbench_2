"""
core/job_runner.py

Two execution paths, because the two engines this app will eventually
support don't run the same way:

- GROMACS is invoked as external subprocesses (gmx ...). SubprocessJobRunner
  wraps QProcess, streams stdout/stderr live, and can feed scripted stdin
  (the same way the original bash script piped answers via heredocs/echo).

- OpenMM (planned, not implemented in this version) runs in-process via its
  Python API — there's no subprocess to manage. CallableJobRunner exists so
  that engine can plug into the exact same GUI/job-queue machinery later by
  handing the GUI a Python callable instead of a command list.

Both runners report through the same two Qt signals (output, finished) so
the rest of the UI doesn't need to know which kind of job is running.
"""

from __future__ import annotations

from PyQt6.QtCore import QObject, QProcess, pyqtSignal, QThread
from pathlib import Path
from typing import Optional, Callable


class SubprocessJobRunner(QObject):
    output_received = pyqtSignal(str)
    finished = pyqtSignal(int)  # exit code

    def __init__(self, parent=None):
        super().__init__(parent)
        self._process: Optional[QProcess] = None
        self._stdin_text: Optional[str] = None

    def run(self, cmd: list[str], cwd: Path, stdin_text: Optional[str] = None):
        """Launch cmd[0] with cmd[1:] as args. stdin_text, if given, is written
        to the process's stdin then the channel is closed (equivalent to the
        bash heredocs / `echo "..." | gmx ...` patterns in the original script)."""
        self._stdin_text = stdin_text
        self._process = QProcess(self)
        self._process.setWorkingDirectory(str(cwd))
        self._process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self._process.readyReadStandardOutput.connect(self._on_ready_read)
        self._process.finished.connect(self._on_finished)
        self._process.errorOccurred.connect(self._on_error)

        program, args = cmd[0], cmd[1:]
        self._process.start(program, args)

        if stdin_text is not None:
            if self._process.waitForStarted(5000):
                self._process.write(stdin_text.encode("utf-8"))
                self._process.closeWriteChannel()

    def _on_ready_read(self):
        data = bytes(self._process.readAllStandardOutput()).decode("utf-8", errors="replace")
        if data:
            self.output_received.emit(data)

    def _on_finished(self, exit_code: int, _exit_status):
        self.finished.emit(exit_code)

    def _on_error(self, error):
        # Most commonly: gmx binary not found on PATH.
        self.output_received.emit(f"\n[process error] {error}\n")
        self.finished.emit(-1)

    def kill(self):
        if self._process is not None and self._process.state() != QProcess.ProcessState.NotRunning:
            self._process.kill()


class _CallableWorker(QThread):
    output_received = pyqtSignal(str)
    finished = pyqtSignal(int)

    def __init__(self, fn: Callable[[Callable[[str], None]], int], parent=None):
        super().__init__(parent)
        self._fn = fn

    def run(self):
        try:
            code = self._fn(lambda msg: self.output_received.emit(msg))
        except Exception as exc:  # noqa: BLE001 — surface any engine error to the log
            self.output_received.emit(f"\n[engine error] {exc!r}\n")
            code = -1
        self.finished.emit(code)


class CallableJobRunner(QObject):
    """For future in-process engines (e.g. OpenMM). `fn` receives a single
    `log(str)` callback and should return a process-style exit code (0 = ok)."""

    output_received = pyqtSignal(str)
    finished = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker: Optional[_CallableWorker] = None

    def run(self, fn: Callable[[Callable[[str], None]], int]):
        self._worker = _CallableWorker(fn, self)
        self._worker.output_received.connect(self.output_received.emit)
        self._worker.finished.connect(self.finished.emit)
        self._worker.start()
