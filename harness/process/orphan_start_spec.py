"""Specs for an orphan start: a server started by a short-lived Python that exits at once, so the process that asked for
it is not its parent and ending that process's whole tree leaves the server running.

The short-lived Python is stubbed at the call that runs it, so this spec starts no process; orphan_start_heavy_spec.py
starts a real one and ends its starter's tree."""
import subprocess
from pathlib import Path

from expects import be_a, contain, equal, expect, raise_error
from mamba import before, context, description, it

from harness.process.orphan_start import ORPHAN_STARTER, OrphanNotStarted, OrphanStart
from harness.process.process import RunningProcess


class StarterRuns:
    """The call that runs the short-lived Python, stubbed: each command it was given written down, answering what the
    real starter prints, the started process's id, or its failure."""

    def __init__(self, code: int = 0, stdout: str = "4242\n", stderr: str = "") -> None:
        self.calls: list[list[str]] = []
        self._answer = (code, stdout, stderr)

    def __call__(self, command: list[str], **options) -> subprocess.CompletedProcess:
        self.calls.append(command)
        code, stdout, stderr = self._answer
        return subprocess.CompletedProcess(command, code, stdout, stderr)


with description("an orphan start") as self:
    with context("of a server's command in its folder"):
        with before.each:
            self.runs = StarterRuns()
            self.started = OrphanStart("python", self.runs).start(["node", "serve.js"], Path("app"))

        with it("should start it through the short-lived Python, never as the caller's own child"):
            expect(self.runs.calls[0][:3]).to(equal(["python", "-I", str(ORPHAN_STARTER)]))

        with it("should give the short-lived Python the folder and then the command"):
            expect(self.runs.calls[0][3:]).to(equal([str(Path("app")), "node", "serve.js"]))

        with it("should answer the process the short-lived Python started"):
            expect(self.started).to(be_a(RunningProcess))
            expect(self.started.pid).to(equal(4242))

    with context("that the short-lived Python could not make"):
        with it("should refuse, naming the command and what the starter said"):
            start = OrphanStart("python", StarterRuns(code=1, stdout="", stderr="FileNotFoundError: node"))
            expect(lambda: start.start(["node", "serve.js"], Path("app"))).to(
                raise_error(OrphanNotStarted, contain("node serve.js", "FileNotFoundError: node")))

        with it("should refuse as an OSError, as a start that could not run is"):
            expect(issubclass(OrphanNotStarted, OSError)).to(equal(True))
