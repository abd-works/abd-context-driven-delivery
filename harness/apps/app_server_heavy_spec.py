"""An app's server restarted after an install: a server keeps the code it started with, so an install restarts each
running one on the code it just wrote. These start real node servers on free ports."""
import os
import shutil
import socket
import subprocess
import threading
import time
from urllib.request import urlopen
from pathlib import Path

from expects import be_false, be_none, be_true, equal, expect
from mamba import after, before, context, description, it

from harness.apps.app import AppServer, AppServerStarts, NodeScript, PortProbe
from harness.mcp.server_lanes import ServerLane
from harness.process.orphan_start import OrphanStart
from harness.process.process import ExclusivePort, RunningProcess
from space.session.spec_support.spec_folders import SPEC_FOLDERS

STARTED_WITHIN_SECONDS = 15
# The packages the board's server runs with, tsx among them, which a TypeScript server here borrows.
BOARD_PACKAGES = Path(__file__).resolve().parents[2] / "space" / "kanban" / "app" / "node_modules"


class CountedStarts(OrphanStart):
    """Orphan starts as the server makes them, counted, so two openers at once can be seen to start one server."""

    def __init__(self) -> None:
        super().__init__()
        self.count = 0
        self._counting = threading.Lock()

    def start(self, command: list[str], folder: Path) -> RunningProcess:
        with self._counting:
            self.count += 1
        return super().start(command, folder)


def borrow_packages(folder: Path) -> None:
    """Link folder's node_modules to the board's, so node --import tsx finds tsx there; a junction on Windows."""
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(BOARD_PACKAGES), str(folder / "node_modules"))
        return
    (folder / "node_modules").symlink_to(BOARD_PACKAGES, target_is_directory=True)


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def page_on(port: int) -> str:
    with urlopen(f"http://127.0.0.1:{port}/", timeout=5) as answer:
        return answer.read().decode()


def written_down(port: int, process: subprocess.Popen, folder: Path) -> None:
    """Write down in this lane's record that process was started in folder, as a cdd server of this lane did before a
    pin moved the lane to another build."""
    AppServerStarts(Path(ServerLane.from_home().home.folder)).started(port, RunningProcess(process.pid), folder.as_posix())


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
    # answered "running" (card 11caa2a0a4c0, 2026-12-16): a server its lane wrote down as started in another folder
    # is started again in the folder this one runs in.
    with context("that runs from another folder, where its lane wrote down starting it"):
        with before.each:
            self.other = Path(SPEC_FOLDERS.made())
            shutil.copyfile(self.folder / "serve.js", self.other / "serve.js")
            (self.other / "version.txt").write_text("left", encoding="utf-8")
            self.first = subprocess.Popen(["node", "serve.js"], cwd=self.other, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            answering(self.port)
            written_down(self.port, self.first, self.other)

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

    # The board's and the Graph app's servers are TypeScript, run by node --import tsx, whose command line names the
    # script by its path from the folder (review of card 11caa2a0a4c0).
    with context("that is a TypeScript server, started the way the board's is"):
        with before.each:
            (self.folder / "serve.ts").write_text(
                "import { createServer } from 'node:http'\n"
                f"createServer((_request, response) => response.end('typescript')).listen({self.port}, '127.0.0.1')\n",
                encoding="utf-8",
            )
            borrow_packages(self.folder)
            self.server = AppServer(NodeScript(self.folder, "serve.ts"), (self.port,))

        with after.each:
            os.unlink(self.folder / "node_modules")

        with it("should answer once started"):
            self.server.start()
            expect(page_on(self.port)).to(equal("typescript"))

        with it("should keep the server it started when started again"):
            self.server.start()
            started = ExclusivePort("127.0.0.1", self.port).holder().pid
            self.server.start()
            expect(ExclusivePort("127.0.0.1", self.port).holder().pid).to(equal(started))

        with context("and that a chat started by hand, where nobody wrote it down"):
            with before.each:
                self.first = subprocess.Popen(["node", "--import", "tsx", "serve.ts"], cwd=self.folder, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                answering(self.port)

            with after.each:
                self.first.kill()

            with it("should stop it, since its command line runs this app's script"):
                self.server.start()
                expect(self.first.wait(timeout=5) is not None).to(be_true)

    # Another project's server of a script of the same name, such as the Graph app's start.ts, is somebody else's, and
    # stopping it would end their page (review of card 978e80c04a20).
    with context("that a server of a script of its name answers on its port from another project's folder, where nobody wrote it down"):
        with before.each:
            self.other = Path(SPEC_FOLDERS.made())
            shutil.copyfile(self.folder / "serve.js", self.other / "serve.js")
            (self.other / "version.txt").write_text("other project", encoding="utf-8")
            self.first = subprocess.Popen(["node", "serve.js"], cwd=self.other, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            answering(self.port)

        with after.each:
            self.first.kill()
            shutil.rmtree(self.other, ignore_errors=True)

        with it("should leave it running"):
            self.server.start()
            expect(self.first.poll()).to(be_none)

        with it("should leave its page answering on the port"):
            self.server.start()
            expect(page_on(self.port)).to(equal("other project"))

    # Two chats opening one app at once each saw nothing written down, started a server, and stopped the other's.
    with context("that two openers open at once, while a server its lane wrote down in another folder answers on its port"):
        with before.each:
            self.other = Path(SPEC_FOLDERS.made())
            shutil.copyfile(self.folder / "serve.js", self.other / "serve.js")
            (self.other / "version.txt").write_text("left", encoding="utf-8")
            self.first = subprocess.Popen(["node", "serve.js"], cwd=self.other, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            answering(self.port)
            written_down(self.port, self.first, self.other)
            self.starts = CountedStarts()
            openers = [AppServer(NodeScript(self.folder, "serve.js"), (self.port,), starter=self.starts) for _ in range(2)]
            self.answered: list[int] = []
            opening = [threading.Thread(target=lambda opener=opener: self.answered.append(opener.start())) for opener in openers]
            for each in opening:
                each.start()
            for each in opening:
                each.join()

        with after.each:
            self.first.kill()
            shutil.rmtree(self.other, ignore_errors=True)

        with it("should start one server between them"):
            expect(self.starts.count).to(equal(1))

        with it("should both answer its port"):
            expect(self.answered).to(equal([self.port, self.port]))

        with it("should serve from its own folder"):
            expect(page_on(self.port)).to(equal("old"))
