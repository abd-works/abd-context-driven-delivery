"""The connect script a chat's start runs, while another program's web server holds the cdd server's port and answers
404: the start refuses loudly, naming the port, and leaves that program running. Heavy: runs the connect script as a
process against a real web server."""

import os
import shutil
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.mcp.mcp_address import McpAddress
from harness.mcp.spec_support import SpecServer
from space.session.spec_support.spec_folders import SPEC_FOLDERS


class _NotFoundPage(BaseHTTPRequestHandler):
    """Another program's web server, which has no ``/ping`` and answers every request 404."""

    def do_GET(self) -> None:  # noqa: N802 - the name http.server calls
        body = b"not found"
        self.send_response(404)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args) -> None:
        pass


def _ping_status(port: int) -> int:
    # Mamba reads every with statement in a spec file as an example group, so the reply is closed by hand.
    try:
        reply = urllib.request.urlopen(f"http://{McpAddress.HOST}:{port}/ping", timeout=5)
        reply.close()
        return reply.status
    except urllib.error.HTTPError as refused:
        return refused.code


with description("the cdd connect script, while another program answers 404 on the server's port") as self:
    with before.all:
        self.page = HTTPServer((McpAddress.HOST, 0), _NotFoundPage)
        threading.Thread(target=self.page.serve_forever, daemon=True).start()
        self.port = self.page.server_address[1]
        self.server = SpecServer(port=self.port)
        self.server.install()
        self.project = Path(SPEC_FOLDERS.made(prefix="connect-foreign-")).resolve()
        self.done = subprocess.run(
            [sys.executable, str(self.server.home.connect_script), "--start"],
            cwd=self.project, capture_output=True, text=True, timeout=120,
            env={name: value for name, value in os.environ.items() if name != "CLAUDE_CODE_SESSION_ID"},
        )

    with after.all:
        self.page.shutdown()
        self.page.server_close()
        self.server.home.connect_script.unlink(missing_ok=True)
        try:
            self.server.stop()
        except Exception:  # noqa: BLE001 - the port is free by now; nothing of the spec's is left to stop
            pass
        shutil.rmtree(self.project, ignore_errors=True)

    with context("with a chat starting"):
        with it("should fail the start"):
            expect(self.done.returncode).not_to(equal(0))

        with it("should name the port and the status the program answered"):
            expect(self.done.stderr).to(contain(f"port {self.port}", "status 404"))

        with it("should leave the program answering on its port"):
            expect(_ping_status(self.port)).to(equal(404))
