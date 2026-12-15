"""Infrastructure spec: a page's connection hears a graph load's progress (ryder-03).

The Graph app's server reaches the cdd server through *CddConnection* (``cdd-connection.ts``), which posts each call and
reads its answer as a stream of events, and opens no stream of its own for the server to send on. The page shows the
newest step the load reported (``/api/cdd/progress``), so each progress report must come on the stream that answers the
call it belongs to. This spec starts a real cdd server and calls a graph load the way that connection does."""

import json
import shutil
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import httpx
from expects import be_empty, contain, equal, expect
from mamba import after, before, description, it

from harness.mcp.mcp_address import PROJECT_HEADER
from harness.mcp.spec_support import SpecServer
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_TOOLSETS = ("cdd_guidance.practices.clean_engineering.clean_engineering:CleanEngineering", "harness.graph.graph:Graph")
_PROTOCOL = "2025-03-26"
_SECONDS = 300
_LOAD = 7


class PageConnection:
    """A connection as the page's CddConnection makes one: every message a POST, each call read as the stream of events
    that answers it, and no stream opened for the server to send anything else on."""

    def __init__(self, url: str, project: Path) -> None:
        self._url = url
        self._client = httpx.Client(timeout=_SECONDS)
        headers = {PROJECT_HEADER: str(project), "accept": "application/json, text/event-stream", "content-type": "application/json", "mcp-protocol-version": _PROTOCOL}
        opening = {"protocolVersion": _PROTOCOL, "capabilities": {}, "clientInfo": {"name": "page", "version": "1"}}
        opened = self._client.post(url, headers=headers, json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": opening})
        self._headers = {**headers, "mcp-session-id": opened.headers["mcp-session-id"]}
        self._client.post(url, headers=self._headers, json={"jsonrpc": "2.0", "method": "notifications/initialized"})

    def events(self, tool: str, arguments: dict, asks_progress: bool) -> list[dict]:
        """Every message on the stream that answers the call, its reply last."""
        params = {"name": tool, "arguments": arguments, **({"_meta": {"progressToken": _LOAD}} if asks_progress else {})}
        heard = []
        # Sent and closed by hand: Mamba reads every with-statement in a spec file as an example group.
        request = self._client.build_request("POST", self._url, headers=self._headers, json={"jsonrpc": "2.0", "id": _LOAD, "method": "tools/call", "params": params})
        response = self._client.send(request, stream=True)
        try:
            for line in response.iter_lines():
                if line.startswith("data:"):
                    heard.append(json.loads(line[5:]))
                    if heard[-1].get("id") == _LOAD:
                        break
        finally:
            response.close()
        return heard

    def close(self) -> None:
        self._client.close()


def _steps(events: list[dict]) -> list[str]:
    return [event["params"]["message"] for event in events if event.get("method") == "notifications/progress"]


with description("a graph load called by a page's connection, which opens no stream of its own") as self:
    with before.all:
        self.server = SpecServer(_TOOLSETS)
        self.server.start()
        self.project = Path(SPEC_FOLDERS.made(prefix="page-"))
        self.page = PageConnection(self.server.url, self.project)
        folder = str(_REPO_ROOT / "cdd_guidance" / "practices" / "clean_engineering" / "model")
        self.arguments = {"folder": folder, "practices": ["clean_engineering"], "files": ["concept.py", "concepts.py"]}

    with after.all:
        self.page.close()
        self.server.stop()
        shutil.rmtree(self.project, ignore_errors=True)

    with description("that asks for its progress"):
        with before.all:
            self.heard = self.page.events("graph.load_files", self.arguments, asks_progress=True)

        with it("should hear the steps of the load on the stream that answers the call"):
            expect(_steps(self.heard)).to(contain("Reading the edited files"))

        with it("should hear each step under the call's own progress token"):
            tokens = {event["params"]["progressToken"] for event in self.heard if event.get("method") == "notifications/progress"}
            expect(tokens).to(equal({_LOAD}))

        with it("should hear the reply last"):
            expect(self.heard[-1].get("id")).to(equal(_LOAD))

    with description("that asks for no progress"):
        with it("should hear only the reply"):
            expect(_steps(self.page.events("graph.load_files", self.arguments, asks_progress=False))).to(be_empty)

    with description("for files that are not there"):
        with it("should hear the failure as the reply"):
            heard = self.page.events("graph.load_files", {**self.arguments, "files": ["not-there.py"]}, asks_progress=True)
            expect(heard[-1].get("id")).to(equal(_LOAD))
