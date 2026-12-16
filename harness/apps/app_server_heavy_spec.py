"""An app's server restarted after an install: a server keeps the code it started with, so an install restarts each
running one on the code it just wrote. These start real node servers on free ports."""
import shutil
import socket
import subprocess
import time
from urllib.request import urlopen
from pathlib import Path

from expects import be_false, be_none, be_true, equal, expect
from mamba import after, before, context, description, it

from harness.apps.app import AppServer, NodeScript, PortProbe
from harness.process.process import ExclusivePort
from space.session.spec_support.spec_folders import SPEC_FOLDERS

STARTED_WITHIN_SECONDS = 15


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def page_on(port: int) -> str:
    with urlopen(f"http://127.0.0.1:{port}/", timeout=5) as answer:
        return answer.read().decode()


def answering(port: int) -> None:
    """Wait until something answers on port, asking the machine itself: a server keeps what it last found on its ports
    until it is started or stopped, and this one was started by hand."""
    deadline = time.monotonic() + STARTED_WITHIN_SECONDS
    while not PortProbe().answers(port) and time.monotonic() < deadline:
        time.sleep(0.1)


with description("an app's server") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made())
        self.port = free_port()
        # The server reads the version it serves once, when it starts, as a built server keeps the code it started with.
        (self.folder / "serve.js").write_text(
            "const version = require('fs').readFileSync('version.txt', 'utf8')\n"
            f"require('http').createServer((_request, response) => response.end(version)).listen({self.port}, '127.0.0.1')\n",
            encoding="utf-8",
        )
        (self.folder / "version.txt").write_text("old", encoding="utf-8")
        self.server = AppServer(NodeScript(self.folder, "serve.js"), (self.port,))

    with after.each:
        listening = ExclusivePort("127.0.0.1", self.port).holder()
        if listening is not None:
            listening.stop(5)
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that is not running"):
        # The unit specs stub the machine's ports; this probes a real closed port, which on Windows waits out the
        # probe's whole timeout.
        with it("should answer no port, probing its closed port for real"):
            expect(self.server.port).to(be_none)

        with it("should not restart, leaving it for the chat that opens its app"):
            expect(self.server.restart()).to(be_false)

    with context("that is running on the code it started with, after an install wrote new code"):
        with before.each:
            self.first = subprocess.Popen(["node", "serve.js"], cwd=self.folder, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            answering(self.port)
            (self.folder / "version.txt").write_text("new", encoding="utf-8")

        with after.each:
            self.first.kill()

        with it("should serve the old code until it is restarted"):
            expect(page_on(self.port)).to(equal("old"))

        with it("should answer that it restarted"):
            expect(self.server.restart()).to(be_true)

        with it("should serve the new code once restarted"):
            self.server.restart()
            expect(page_on(self.port)).to(equal("new"))

        with it("should stop the process that served the old code"):
            self.server.restart()
            expect(self.first.wait(timeout=5) is not None).to(be_true)

    # After a repin the board's server went on serving the build the lane had left, half deleted, while app.open
    # answered "running" (card 11caa2a0a4c0, 2026-12-16): a server answering on its port is kept only when it was
    # written down as started in the folder this one runs in.
    with context("that runs from another folder, where nobody wrote down starting it"):
        with before.each:
            self.other = Path(SPEC_FOLDERS.made())
            shutil.copyfile(self.folder / "serve.js", self.other / "serve.js")
            (self.other / "version.txt").write_text("left", encoding="utf-8")
            self.first = subprocess.Popen(["node", "serve.js"], cwd=self.other, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            answering(self.port)

        with after.each:
            self.first.kill()
            shutil.rmtree(self.other, ignore_errors=True)

        with it("should serve from its own folder once started"):
            self.server.start()
            expect(page_on(self.port)).to(equal("old"))

        with it("should stop the server running from the other folder"):
            self.server.start()
            expect(self.first.wait(timeout=5) is not None).to(be_true)

        with it("should keep the server it started when started again"):
            self.server.start()
            started = ExclusivePort("127.0.0.1", self.port).holder().pid
            self.server.start()
            expect(ExclusivePort("127.0.0.1", self.port).holder().pid).to(equal(started))
