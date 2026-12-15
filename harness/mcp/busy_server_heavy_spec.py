"""A busy cdd server, asked by a connect whether it is there: a real server process answering a ping while a chat's
first call makes its project's toolsets, and real pings to a port whose holder answers late or never. Only who holds
the port and the start of a new server stay stubbed, so the spec never stops or starts a process of the person's."""

import asyncio
import json
import shutil
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be_true, contain, equal, expect
from mamba import after, before, context, description, it

from harness.mcp.cdd_home import CddHome
from harness.mcp.mcp_address import McpAddress
from harness.mcp.mcp_daemon import McpDaemon
from harness.mcp.mcp_daemon_doubles import PortStub, RecordingProcess, StartedProcess
from harness.mcp.spec_support import SpecServer
from harness.process.process import RunningProcess
from harness.process.server_daemon import ServerDidNotStart
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# The wait the connect script gives a ping before it takes the server for gone.
_CONNECT_PING_SECONDS = 2
# A ping reply that comes after the connect script's wait, and the longer wait the spec gives a busy server.
_LATE_REPLY_SECONDS = 2.5
_BUSY_SECONDS = 4
_TOOLSETS = ("harness.mcp._examples.hosting_demo.hosting_demo:HostingDemo", "harness.mcp._examples.hosting_demo.hosting_demo:SlowToMake")


def _list_tools(server: SpecServer, project: Path) -> None:
    """List the tools as a chat working on project does first, which makes that project's toolsets."""

    async def listing() -> None:
        async with server.chat(project) as session:
            await session.list_tools()

    asyncio.run(listing())


class _LateServer:
    """A cdd server's ping, answered only after a delay, as a server whose event loop is held up answers it."""

    def __init__(self, delay: float) -> None:
        class _Late(BaseHTTPRequestHandler):
            def do_GET(handler) -> None:
                time.sleep(delay)
                body = json.dumps({"ok": True, "pid": 0, "source": "", "projects": []}).encode("utf-8")
                handler.send_response(200)
                handler.send_header("Content-Type", "application/json")
                handler.send_header("Content-Length", str(len(body)))
                handler.end_headers()
                handler.wfile.write(body)

            def log_message(handler, *_arguments) -> None:
                pass

        class _Quiet(ThreadingHTTPServer):
            def handle_error(server, request, client_address) -> None:
                """A ping that gave up before the late reply closed its connection; nothing to report."""

        self.http = _Quiet((McpAddress.HOST, 0), _Late)
        self.http.daemon_threads = True
        self.port = self.http.server_address[1]
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def close(self) -> None:
        self.http.shutdown()
        self.http.server_close()


class _StartsRecorded(McpDaemon):
    """The cdd server's daemon on a port the spec holds, in a throwaway home, recording each start of a new server
    instead of running one, which then never answers."""

    def __init__(self, port: int, holder: RecordingProcess) -> None:
        self.home_folder = Path(SPEC_FOLDERS.made(prefix="busy-home-"))
        super().__init__(CddHome(self.home_folder), McpAddress(port), PortStub(port, holder))
        self.process = StartedProcess(holder)
        self.BUSY_SECONDS = _BUSY_SECONDS
        self.START_SECONDS = 0
        self.spawned = 0

    def spawn(self) -> RunningProcess:
        self.spawned += 1
        return RunningProcess(0)

    def ensured(self) -> None:
        try:
            self.ensure()
        except ServerDidNotStart:
            pass

    def remove_home(self) -> None:
        shutil.rmtree(self.home_folder, ignore_errors=True)


with description("a busy cdd server, asked by a connect whether it is there") as self:
    with context("that is making a new project's toolsets for a chat's first call"):
        with before.all:
            self.server = SpecServer(_TOOLSETS)
            self.server.start()
            self.project = Path(SPEC_FOLDERS.made(prefix="busy-project-"))
            self.first_call = threading.Thread(target=_list_tools, args=(self.server, self.project), daemon=True)
            self.first_call.start()
            self.answers = []
            while self.first_call.is_alive():
                self.answers.append(self.server.daemon.address.ping_answer(_CONNECT_PING_SECONDS))

        with after.all:
            self.first_call.join()
            self.server.stop()
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should answer every ping within the connect script's wait"):
            expect([answer is not None for answer in self.answers]).not_to(contain(False))

    with context("that answers a ping only after the connect script's wait"):
        with before.all:
            self.late = _LateServer(_LATE_REPLY_SECONDS)
            self.holder = RecordingProcess()
            self.daemon = _StartsRecorded(self.late.port, self.holder)
            self.daemon.ensured()

        with after.all:
            self.late.close()
            self.daemon.remove_home()

        with it("should be left running"):
            expect(self.holder.stopped).to(equal(False))

        with it("should not have a second server started"):
            expect(self.daemon.spawned).to(equal(0))

    with context("that holds its port and never answers"):
        with before.all:
            self.hung_socket = socket.socket()
            self.hung_socket.bind((McpAddress.HOST, 0))
            self.hung_socket.listen()
            self.holder = RecordingProcess()
            self.daemon = _StartsRecorded(self.hung_socket.getsockname()[1], self.holder)
            self.daemon.ensured()

        with after.all:
            self.hung_socket.close()
            self.daemon.remove_home()

        with it("should be stopped"):
            expect(self.holder.stopped).to(be_true)

        with it("should have a new server started in its place"):
            expect(self.daemon.spawned).to(equal(1))
