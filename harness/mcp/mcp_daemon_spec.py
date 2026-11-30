"""Stopping the cdd server, including one that holds its port and never answers, such as a deadlocked one.

The server's address and its port are stubbed at the boundaries *McpDaemon* asks them through, so
this spec opens no socket and starts and stops no process. ``mcp_daemon_heavy_spec.py`` states the same behaviors
against a real closed port and a real port that never answers. The cdd server process says in its log when it answers
and when it ends, so a server that stopped answering and was started again can be traced (issue 112)."""
import os
import shutil
import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.mcp.cdd_home import CddHome
from harness.mcp.mcp_address import McpAddress
from harness.mcp.mcp_daemon import McpDaemon, ServingProcess
from harness.mcp.mcp_daemon_doubles import PortStub, RecordingProcess, SilentAddress

PORT = 47999
SERVED = Path("C:/dev/served")


def _lines_logged(home: CddHome) -> list[str]:
    """The lines written to the server's log, each without the time it starts with."""
    return [line.split(" ", 1)[1] for line in home.log_path.read_text(encoding="utf-8").splitlines()]


with description("the cdd server stopped") as self:
    with before.each:
        self.address = SilentAddress(PORT)
        self.home = CddHome(tempfile.mkdtemp(prefix="cdd-home-"))

    with after.each:
        shutil.rmtree(self.home.folder, ignore_errors=True)

    def daemon_with(self, holder: RecordingProcess | None) -> McpDaemon:
        self.port_stub = PortStub(PORT, holder)
        return McpDaemon(self.home, self.address, self.port_stub)

    with context("that holds its port without answering"):
        with it("should stop the process listening on its port"):
            hung = RecordingProcess()
            self.daemon_with(hung).stop()
            expect((hung.stopped, self.port_stub.asked)).to(equal((True, [PORT])))

    with context("that is not running at all"):
        with it("should stop nothing"):
            self.daemon_with(None).stop()
            expect(self.port_stub.asked).to(equal([PORT]))


with description("the cdd server process") as self:
    with before.each:
        self.home = CddHome(tempfile.mkdtemp(prefix="cdd-home-"))
        self.serving = ServingProcess(self.home, McpAddress(PORT))

    with after.each:
        shutil.rmtree(self.home.folder, ignore_errors=True)

    with context("that has published its address"):
        with before.each:
            self.serving.publish(SERVED)

        with it("should log that it answers, with its pid, its port and the code it serves"):
            expect(_lines_logged(self.home)).to(equal([f"the cdd server, pid {os.getpid()}, answers on port {PORT}, serving {SERVED}"]))

        with context("that has ended"):
            with before.each:
                self.serving.withdraw("its listener stopped")

            with it("should log that it ended, with its pid, its port and why"):
                expect(_lines_logged(self.home)[-1]).to(equal(f"the cdd server, pid {os.getpid()}, on port {PORT} ended: its listener stopped"))
