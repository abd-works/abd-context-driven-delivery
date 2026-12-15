"""Server health as the tool the band calls (cdd MCP), for servers it reaches over real sockets. Heavy: each report
checks every registered app's ports, and Windows waits out each check of a port nothing listens on.

The chat bar draws this report as its server health mark, panel and toasts (`harness/chat-ui/pane/hooks/health/`), which
have no plugin test yet: the TypeScript tests of the same names were removed in 8c56ab052."""
import json
import shutil
import socket
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

from harness.apps.app import APPS, App, AppPackage, AppPage, AppServer, NodeScript  # noqa: E402
from harness.diagnostics.server_health import ServerHealth  # noqa: E402
from harness.installation.data_class import data_of  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402


def closed_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


with description("server health") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="server-health-"))

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    # Each app registers itself; the report lists every one, read as it is now, so the status row shows each.
    with context("with an app registered and answering on the second of its ports"):
        with before.each:
            self.held = APPS.registered
            self.listener = socket.socket()
            self.listener.bind(("127.0.0.1", 0))
            self.listener.listen()
            self.port = self.listener.getsockname()[1]
            (self.root / "package.json").write_text("{}", encoding="utf-8")
            (self.root / "node_modules").mkdir()
            App("Graph", AppPackage(self.root), AppPage(AppServer(NodeScript(self.root, "serve.js"), (closed_port(), self.port)))).register()

        with after.each:
            self.listener.close()
            for app in self.held:
                app.register()

        with it("should list the app with its status and the port it answers on"):
            graph = next(app for app in data_of(ServerHealth(self.root).report())["apps"] if app["label"] == "Graph")
            expect((graph["status"], graph["port"])).to(equal(("running", self.port)))

    with context("called through the MCP server for the project the call names"):
        with before.each:
            self.server = ProjectToolsets(project=self.root)
            self.server.start((ToolsetReference.parsed("harness.diagnostics.server_health:ServerHealth"),))

        with it("should answer the band's call with every part"):
            result = self.server.invoke("server-health.report", {})
            answer = json.loads(json.dumps(result, default=data_of))
            expect(sorted(answer)).to(equal(["apps", "e2e_review", "test_runs"]))
