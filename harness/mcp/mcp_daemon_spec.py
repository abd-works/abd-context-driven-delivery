"""Stopping the cdd server, including one that holds its port and never answers, such as a deadlocked one.

The server's address and its port are stubbed at the boundaries *McpDaemon* asks them through, so
this spec opens no socket and starts and stops no process. ``mcp_daemon_heavy_spec.py`` states the same behaviors
against a real closed port and a real port that never answers. The cdd server process says in its log when it answers
and when it ends, so a server that stopped answering and was started again can be traced (issue 112)."""
import os
import shutil
from pathlib import Path
from types import SimpleNamespace

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.mcp.cdd_home import CddHome
from harness.mcp.mcp_address import RESTART_WAIT_SECONDS, McpAddress
from harness.mcp.mcp_daemon import McpDaemon, ServedCheckout, ServingProcess
from harness.mcp.mcp_daemon_doubles import BusyAddress, NoFrontDoor, PortStub, RecordingProcess, SilentAddress, StartedProcess
from space.session.spec_support.spec_folders import SPEC_FOLDERS

PORT = 47999
SERVED = Path("C:/dev/served")
PRIVATE_PORT = 63426


def _lines_logged(home: CddHome) -> list[str]:
    """The lines written to the server's log, each without the time it starts with."""
    return [line.split(" ", 1)[1] for line in home.log_path.read_text(encoding="utf-8").splitlines()]


with description("the cdd server stopped") as self:
    with before.each:
        self.address = SilentAddress(PORT)
        self.home = CddHome(SPEC_FOLDERS.made(prefix="home-"))

    with after.each:
        shutil.rmtree(self.home.folder, ignore_errors=True)

    def daemon_with(self, holder: RecordingProcess | None, started: RecordingProcess | None) -> McpDaemon:
        self.port_stub = PortStub(PORT, holder)
        daemon = McpDaemon(self.home, self.address, self.port_stub, NoFrontDoor())
        daemon.process = StartedProcess(started)
        return daemon

    with context("that holds its port without answering"):
        with it("should stop the process it started"):
            hung = RecordingProcess()
            self.daemon_with(hung, hung).stop()
            expect(hung.stopped).to(equal(True))

    # connect.py --start stopped whatever held the lane's port, even another program's server (failure 15).
    with context("whose port another program holds"):
        with it("should stop nothing"):
            other = RecordingProcess()
            self.daemon_with(other, None).stop()
            expect(other.stopped).to(equal(False))


# A repin or an install restarts the server; a call it is answering, such as a validate, must not be cut off half way. A
# server from before its lane had a front door is stopped once its calls end, and the front door takes the port.
with description("the cdd server restarted, from before its lane had a front door") as self:
    with before.each:
        self.home = CddHome(SPEC_FOLDERS.made(prefix="home-"))

    with after.each:
        shutil.rmtree(self.home.folder, ignore_errors=True)

    def restarted_with(self, calls_left: int | None) -> None:
        self.address = BusyAddress(PORT, calls_left)
        McpDaemon(self.home, self.address, PortStub(PORT, None), NoFrontDoor()).restart()

    with context("that answers calls"):
        with it("should wait no longer than thirty seconds, since a restart held up longer means something is stuck"):
            expect(RESTART_WAIT_SECONDS).to(equal(30))

        with it("should first wait for its calls to end, for thirty seconds at most"):
            self.restarted_with(0)
            expect(self.address.waits_asked).to(equal([RESTART_WAIT_SECONDS]))

        with it("should log nothing more about calls that all ended"):
            self.restarted_with(0)
            expect([line for line in _lines_logged(self.home) if "calls still running" in line]).to(equal([]))

    with context("with calls still running after the wait"):
        with it("should say in its log how many it restarted on"):
            self.restarted_with(2)
            expect([line for line in _lines_logged(self.home) if "calls still running" in line]).to(equal([f"restarting the cdd server at {self.address.url}, pid 0, with 2 calls still running after {RESTART_WAIT_SECONDS} seconds"]))

    # A server from before it could be asked to wait answers the question with no count.
    with context("that cannot be asked to wait for its calls"):
        with it("should restart as before"):
            self.restarted_with(None)
            expect(self.address.waits_asked).to(equal([RESTART_WAIT_SECONDS]))


with description("the cdd server process") as self:
    with before.each:
        self.home = CddHome(SPEC_FOLDERS.made(prefix="home-"))
        self.serving = ServingProcess(self.home, McpAddress(PORT))

    with after.each:
        shutil.rmtree(self.home.folder, ignore_errors=True)

    with context("that has published its address"):
        with before.each:
            # The listening socket the server claimed, which says only its private port.
            self.serving.publish(SERVED, SimpleNamespace(getsockname=lambda: (McpAddress.HOST, PRIVATE_PORT)))

        with it("should log that it answers, with its pid, its private port, the front door's port and the code it serves"):
            expect(_lines_logged(self.home)).to(equal([f"the cdd server, pid {os.getpid()}, answers on its private port {PRIVATE_PORT} behind "
                                                       f"the front door on port {PORT}, serving {SERVED}"]))

        with context("that has ended"):
            with before.each:
                self.serving.withdraw("its listener stopped")

            with it("should log that it ended, with its pid, its port and why"):
                expect(_lines_logged(self.home)[-1]).to(equal(f"the cdd server, pid {os.getpid()}, on port {PORT} ended: its listener stopped"))


# Card 703a6e508e51: an update of a pinned lane names the commit it pinned, with what the pin reported, such as an edit
# that clashed with the commit, and the server's status after its restart, which the install prints. The home and the
# server are doubles, so no build is made and no server restarts.
with description("a pinned lane brought up to date") as self:
    with before.each:
        self.pinned = []
        home = SimpleNamespace(CHECKOUT="checkout", mode="pinned", install=lambda checkout, script: None,
                               serve_current=lambda checkout, keeps_edits: self.pinned.append(keeps_edits) or "abc123def456; the new commit also changed notes.md")
        daemon = SimpleNamespace(home=home, restart=lambda: "restarted", status=lambda running: f"cdd server {running}")
        self.served = ServedCheckout(daemon, SERVED)

    with it("should answer the commit pinned, what the pin reported, then the server's status"):
        expect(self.served.update()).to(equal("pinned abc123def456; the new commit also changed notes.md; cdd server restarted"))

    with it("should keep the person's edits unless told otherwise"):
        self.served.update()
        expect(self.pinned).to(equal([True]))

    with it("should pass on being told to replace them"):
        self.served.update(keeps_edits=False)
        expect(self.pinned).to(equal([False]))
