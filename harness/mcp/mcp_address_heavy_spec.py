"""The cdd server's port reached for real: a port where another program answers the ping with text that is not JSON, one
where nothing listens for a tool call the other lane hands it, and one whose server resets the connection while answering,
as a server restarting under a call does."""
import asyncio
import socket
import struct
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.mcp.mcp_address import LaneConnectionReset, LaneUnreachable, McpAddress, PingReplyUnreadable


class _PlainTextPage(BaseHTTPRequestHandler):
    """Another program's web page, answering every request with a page of plain text."""

    def do_GET(self) -> None:  # noqa: N802 - the name http.server calls
        body = b"hello from another program"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args) -> None:
        pass


class _NotFoundPage(_PlainTextPage):
    """Another program's web server, which has no ``/ping`` and answers every request 404."""

    def do_GET(self) -> None:  # noqa: N802 - the name http.server calls
        body = b"not found"
        self.send_response(404)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class _JsonPage(_PlainTextPage):
    """Another program's web service, answering every request with JSON that is no cdd server's ping."""

    def do_GET(self) -> None:  # noqa: N802 - the name http.server calls
        body = b'{"status": "fine"}'
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _serving(page: type) -> HTTPServer:
    server = HTTPServer((McpAddress.HOST, 0), page)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class _ResettingServer:
    """A server that takes one tool call and resets its connection without answering, as a cdd server killed for a
    restart does: closing with a zero linger sends a reset, not an orderly close."""

    def __init__(self) -> None:
        self.listener = socket.create_server((McpAddress.HOST, 0))
        self.port = self.listener.getsockname()[1]
        threading.Thread(target=self._reset_one, daemon=True).start()

    def _reset_one(self) -> None:
        connection, _ = self.listener.accept()
        connection.recv(65536)
        connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        connection.close()

    def close(self) -> None:
        self.listener.close()


class _SentCall:
    """A tool call one lane hands the other, as it writes itself."""

    def as_sent(self) -> dict:
        return {"tool": "cdd.ping", "arguments": {}}


with description("the cdd server's port reached") as self:
    with context("pinged, while another program holds it and answers with text that is not JSON"):
        with before.each:
            self.page = HTTPServer((McpAddress.HOST, 0), _PlainTextPage)
            threading.Thread(target=self.page.serve_forever, daemon=True).start()
            self.address = McpAddress(self.page.server_address[1])

        with after.each:
            self.page.shutdown()
            self.page.server_close()

        with it("should refuse the reply, naming the port and the text it sent"):
            expect(lambda: self.address.ping_answer(2.0)).to(
                raise_error(PingReplyUnreadable, contain(f"port {self.address.port}", "hello from another program"))
            )

    with context("pinged, while another program holds it and answers 404"):
        with before.each:
            self.page = _serving(_NotFoundPage)
            self.address = McpAddress(self.page.server_address[1])

        with after.each:
            self.page.shutdown()
            self.page.server_close()

        with it("should refuse the reply, naming the port, the status and the text it sent"):
            expect(lambda: self.address.ping_answer(2.0)).to(
                raise_error(PingReplyUnreadable, contain(f"port {self.address.port}", "status 404", "not found"))
            )

    with context("pinged, while another program holds it and answers JSON that does not say ok"):
        with before.each:
            self.page = _serving(_JsonPage)
            self.address = McpAddress(self.page.server_address[1])

        with after.each:
            self.page.shutdown()
            self.page.server_close()

        with it("should refuse the reply, naming the port and the text it sent"):
            expect(lambda: self.address.ping_answer(2.0)).to(
                raise_error(PingReplyUnreadable, contain(f"port {self.address.port}", '"status": "fine"'))
            )

    with context("pinged, while nothing listens there"):
        with it("should answer that nothing answers"):
            with socket.socket() as probe:
                probe.bind((McpAddress.HOST, 0))
                address = McpAddress(probe.getsockname()[1])
            expect(address.ping_answer(2.0)).to(equal(None))

    with context("that the other lane's server is meant to answer, while nothing listens there"):
        with before.each:
            with socket.socket() as probe:
                probe.bind((McpAddress.HOST, 0))
                self.address = McpAddress(probe.getsockname()[1])

        with it("should refuse a tool call handed to it, naming the port"):
            expect(lambda: asyncio.run(self.address.lane_call(_SentCall(), 2.0, lambda: None))).to(raise_error(LaneUnreachable, contain(f"port {self.address.port}")))

    with context("that the other lane's server is meant to answer, while it resets the connection answering"):
        with before.each:
            self.server = _ResettingServer()
            self.address = McpAddress(self.server.port)

        with after.each:
            self.server.close()

        with it("should refuse the tool call at once, naming the port and that the server restarted or stopped"):
            expect(lambda: asyncio.run(self.address.lane_call(_SentCall(), 5.0, lambda: None))).to(
                raise_error(LaneConnectionReset, contain(f"port {self.address.port}", "restarted or stopped"))
            )
