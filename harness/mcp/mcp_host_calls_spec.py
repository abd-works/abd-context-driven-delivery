"""How the cdd server answers a chat's tool calls: the answer, a failure the chat can tell from an answer, and how long
the chat waits."""
import asyncio
import json
import logging
import os
import re
import shutil
import socket
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Callable
from unittest.mock import patch

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

import mcp.types as types
from mcp.server.lowlevel.server import request_ctx
from mcp.shared.context import RequestContext
from expects import be_above, contain, equal, expect, raise_error
from mamba import after, before, context, description, it
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject

from harness.git.checkout import Checkout
from harness.mcp.cdd_home import CddHome
from harness.mcp.front_door import CALLER_PORT_HEADER
from harness.mcp.mcp_address import CHAT_HEADER, CHAT_PROCESS_HEADER, PROJECT_HEADER, VIEW_HEADER
from harness.mcp.mcp_address import LONG_CALL_SECONDS, McpAddress
from harness.mcp.mcp_server import CALL_SECONDS, ChatProtocol, McpHost, ProjectToolsets, ToolNotEnrolled
from harness.mcp.server_lanes import ServerLanes
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_CALL_OUTCOMES = "harness.mcp._examples.call_outcomes.call_outcomes:CallOutcomes"
_MOVED_CHAT = "7a2d9c4e-1111-2222-3333-444455556666"
_CHAT_PROCESS = "40364"


def _call(chat: ChatProtocol, name: str, project: Path, chat_id: str = "", chat_process: str = "", client: tuple[str, int] | None = None, view: bool = False) -> types.CallToolResult:
    """Send one tools/call request to the host's protocol handler, as a chat that started on project sends it; with
    chat_id, as the Claude Code chat of that id; with chat_process, from the Claude Code process of that id; with
    client, over the connection whose caller's end is that address, as the lane's front door names its port; with view,
    from a view, as the generated CddConnection marks its calls."""
    handler = chat.protocol.request_handlers[types.CallToolRequest]
    request = types.CallToolRequest(method="tools/call", params=types.CallToolRequestParams(name=name, arguments={}))
    headers = {
        PROJECT_HEADER: str(project),
        **({CHAT_HEADER: chat_id} if chat_id else {}),
        **({CHAT_PROCESS_HEADER: chat_process} if chat_process else {}),
        **({CALLER_PORT_HEADER: str(client[1])} if client else {}),
        **({VIEW_HEADER: "true"} if view else {}),
    }
    chat = SimpleNamespace(headers=headers)
    token = request_ctx.set(RequestContext(request_id=1, meta=None, session=None, lifespan_context=None, request=chat))
    try:
        return asyncio.run(handler(request)).root
    finally:
        request_ctx.reset(token)


class _FailuresLogged(logging.Handler):
    """The failures the cdd server logs while it is kept, counted."""

    def __init__(self) -> None:
        super().__init__()
        self.lines = 0
        logging.getLogger("harness.mcp.mcp_server").addHandler(self)

    def emit(self, record: logging.LogRecord) -> None:
        if "failed" in record.getMessage():
            self.lines += 1

    def stop(self) -> None:
        logging.getLogger("harness.mcp.mcp_server").removeHandler(self)


def _reads_of_lanes_and_git(calls: Callable[[], object]) -> dict[str, int]:
    """How often calls read git for the commit a checkout has out, and read a lane's runtime record, held or not."""
    reads = {"git": 0, "runtime records": 0}
    commit, runtime = Checkout.commit, CddHome._runtime

    def git_read(checkout: Checkout) -> str:
        reads["git"] += 1
        return commit.fget(checkout)

    def record_read(home: CddHome) -> dict[str, str]:
        reads["runtime records"] += 1
        return runtime(home)

    with patch.object(Checkout, "commit", property(git_read)), patch.object(CddHome, "_runtime", record_read):
        calls()
    return reads


class _PanelReads:
    """The reads the Graph app's page sends again when they get no answer (READ_ROUTES in page-api.ts), and the tools its
    server serves the page, each as the tool its route names: a route names its tool's toolset first and its operation
    last, as the same verb runs from page to domain (``/session/:session/graph-trees`` is ``session.graph_trees``)."""

    _APP = _REPO / "space" / "guidance_panel" / "app"

    def __init__(self) -> None:
        listed = re.search(r"const READ_ROUTES = \[(.*?)\];", (self._APP / "page-api.ts").read_text(encoding="utf-8"), re.S)
        self.routes = re.findall(r"'([^']+)'", listed.group(1)) if listed else []
        self._servers = [(self._APP / "server.ts").read_text(encoding="utf-8"), (self._APP / "server" / "files-routes.ts").read_text(encoding="utf-8")]

    @property
    def tools(self) -> list[str]:
        return [self.tool_of(route) for route in self.routes]

    def tool_of(self, route: str) -> str:
        parts = route.strip("/").split("/")
        return f"{parts[0]}.{parts[-1].replace('-', '_')}"

    def served(self, tool: str) -> bool:
        """Whether the page's server serves tool's route: its toolset's routes are imported there, and, where only some
        of them are served (``chatRoutes.filter(route => CHAT_ROUTES.includes(route.path))``), its route is one of those."""
        toolset = tool.split(".")[0]
        for server in self._servers:
            for names in re.findall(r"import \{([^}]*)\} from '@cdd/", server):
                for name in re.findall(r"\b(\w+)Routes\b", names):
                    if re.sub(r"(?<!^)([A-Z])", r"-\1", name).lower() == toolset:
                        return self._passes_filter(f"{name}Routes", tool, server)
        return False

    def _passes_filter(self, routes: str, tool: str, server: str) -> bool:
        kept = re.search(rf"{routes}\.filter\(\(?route\)? => (\w+)\.includes\(route\.path\)\)", server)
        if kept is None:
            return True
        listed = re.search(rf"const {kept.group(1)} = \[(.*?)\]", server, re.S)
        return tool in [self.tool_of(route) for route in re.findall(r"'([^']+)'", listed.group(1) if listed else "")]


def _pin(home: CddHome, branch: str, commit: str) -> None:
    """Have home's lane serve commit of branch, as a pin records it."""
    home.folder.mkdir(parents=True, exist_ok=True)
    home.runtime_record.write_text(json.dumps({"source": str(home.folder), "mode": "pinned", "branch": branch, "commit": commit}), encoding="utf-8")


def _list(chat: ChatProtocol) -> list[str]:
    handler = chat.protocol.request_handlers[types.ListToolsRequest]
    return [tool.name for tool in asyncio.run(handler(types.ListToolsRequest(method="tools/list"))).root.tools]


with description("a cdd server answering a chat's tool calls") as self:
    # A call logs to the session open in its project, so each example works on its own project. A chat's transcript is
    # looked up in Claude Code's settings folder, so each example has an empty one of its own, never the person's.
    with before.each:
        self.project = ThrowawayProject().root
        self.host = McpHost.from_refs((_CALL_OUTCOMES,), repo=str(_REPO), project=str(self.project))
        self.chat = ChatProtocol(self.host)
        self.own_config = os.environ.get("CLAUDE_CONFIG_DIR")
        os.environ["CLAUDE_CONFIG_DIR"] = SPEC_FOLDERS.made()

    with after.each:
        OPEN_PROJECTS.close_all()
        shutil.rmtree(os.environ["CLAUDE_CONFIG_DIR"], ignore_errors=True)
        if self.own_config is None:
            os.environ.pop("CLAUDE_CONFIG_DIR", None)
        else:
            os.environ["CLAUDE_CONFIG_DIR"] = self.own_config

    with context("with a tool that answers"):
        with it("should answer with what the tool returned"):
            expect(_call(self.chat, "cdd.ping", self.project).content[0].text).to(equal("pong"))

    # Card 354188e4ae03: every node tool answers its whole story map, so one story.edit_description sent a chat 879,054
    # characters; a chat is sent what the answer offers it (for_chat), a view the whole model it reads back.
    with context("with an edit tool whose answer offers a chat only what the call edited"):
        with it("should send a chat only that"):
            expect(json.loads(_call(self.chat, "call-outcomes.correct_entry", self.project).content[0].text)).to(equal({"entry": 7, "amount": 10}))

        with it("should send a view the whole answer"):
            expect(len(json.loads(_call(self.chat, "call-outcomes.correct_entry", self.project, view=True).content[0].text)["entries"])).to(equal(7))

    with context("from a chat that started on the project"):
        with it("should work on that project"):
            expect(_call(self.chat, "call-outcomes.ledger_folder", self.project).content[0].text).to(equal(str(self.project.resolve())))

    with context("from a Claude Code chat that moved to another checkout after it started"):
        with before.each:
            self.config = Path(SPEC_FOLDERS.made())
            self.prior_config = os.environ.get("CLAUDE_CONFIG_DIR")
            os.environ["CLAUDE_CONFIG_DIR"] = str(self.config)
            self.moved_to = ThrowawayProject().root
            transcript = self.config / "projects" / "C--spare" / f"{_MOVED_CHAT}.jsonl"
            transcript.parent.mkdir(parents=True)
            events = ({"type": "user", "cwd": str(folder)} for folder in (self.project, self.moved_to))
            transcript.write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")

        with after.each:
            if self.prior_config is None:
                os.environ.pop("CLAUDE_CONFIG_DIR", None)
            else:
                os.environ["CLAUDE_CONFIG_DIR"] = self.prior_config

        with it("should work on the checkout the chat moved to"):
            answer = _call(self.chat, "call-outcomes.ledger_folder", self.project, _MOVED_CHAT).content[0].text
            expect(answer).to(equal(str(self.moved_to.resolve())))

    with context("from a Claude Code chat process whose session moved out of the spare folder it started in"):
        with before.each:
            self.config = Path(SPEC_FOLDERS.made())
            self.prior_config = os.environ.get("CLAUDE_CONFIG_DIR")
            os.environ["CLAUDE_CONFIG_DIR"] = str(self.config)
            self.moved_to = ThrowawayProject().root
            session_file = self.config / "sessions" / f"{_CHAT_PROCESS}.json"
            session_file.parent.mkdir(parents=True)
            session_file.write_text(json.dumps({"pid": int(_CHAT_PROCESS), "sessionId": _MOVED_CHAT, "cwd": str(self.moved_to)}), encoding="utf-8")

        with after.each:
            if self.prior_config is None:
                os.environ.pop("CLAUDE_CONFIG_DIR", None)
            else:
                os.environ["CLAUDE_CONFIG_DIR"] = self.prior_config

        with it("should work on the folder the session works in now, though the chat names no transcript"):
            answer = _call(self.chat, "call-outcomes.ledger_folder", self.project, "unnamed", _CHAT_PROCESS).content[0].text
            expect(answer).to(equal(str(self.moved_to.resolve())))

        with it("should answer for the session that process runs now"):
            expect(_call(self.chat, "call-outcomes.clerk", self.project, "unnamed", _CHAT_PROCESS).content[0].text).to(equal(_MOVED_CHAT))

    # Right after the desktop app moves a chat, its process can still record the spare folder while its transcript
    # already records the folder it moved to.
    with context("from a Claude Code chat process still recorded in a desktop spare folder"):
        with before.each:
            self.config = Path(SPEC_FOLDERS.made())
            self.prior_config = os.environ.get("CLAUDE_CONFIG_DIR")
            os.environ["CLAUDE_CONFIG_DIR"] = str(self.config)
            self.spare = self.config / "spares" / "spare-AbCdEf"
            self.spare.mkdir(parents=True)
            self.moved_to = ThrowawayProject().root
            session_file = self.config / "sessions" / f"{_CHAT_PROCESS}.json"
            session_file.parent.mkdir(parents=True)
            session_file.write_text(json.dumps({"pid": int(_CHAT_PROCESS), "sessionId": _MOVED_CHAT, "cwd": str(self.spare)}), encoding="utf-8")
            transcript = self.config / "projects" / "C--moved" / f"{_MOVED_CHAT}.jsonl"
            transcript.parent.mkdir(parents=True)
            events = ({"type": "user", "cwd": str(folder)} for folder in (self.spare, self.moved_to))
            transcript.write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")

        with after.each:
            if self.prior_config is None:
                os.environ.pop("CLAUDE_CONFIG_DIR", None)
            else:
                os.environ["CLAUDE_CONFIG_DIR"] = self.prior_config

        with it("should work on the folder the transcript records, not the spare folder"):
            answer = _call(self.chat, "call-outcomes.ledger_folder", self.spare, "unnamed", _CHAT_PROCESS).content[0].text
            expect(answer).to(equal(str(self.moved_to.resolve())))

        with it("should write nothing in the spare folder"):
            _call(self.chat, "call-outcomes.ledger_folder", self.spare, "unnamed", _CHAT_PROCESS)
            expect((self.spare / ".sessions").exists()).to(equal(False))

    # The desktop app can connect a chat while it is still in its spare folder, before it records the chat's id or
    # process, and Claude Code keeps the headers it sent then for the whole connection.
    with context("from a Claude Code chat whose connection named only the spare folder it started in"):
        with before.each:
            self.config = Path(SPEC_FOLDERS.made())
            self.prior_config = os.environ.get("CLAUDE_CONFIG_DIR")
            os.environ["CLAUDE_CONFIG_DIR"] = str(self.config)
            self.spare = self.config / "spares" / "spare-MnOpQr"
            self.spare.mkdir(parents=True)
            self.moved_to = ThrowawayProject().root
            session_file = self.config / "sessions" / f"{os.getpid()}.json"
            session_file.parent.mkdir(parents=True)
            session_file.write_text(json.dumps({"pid": os.getpid(), "sessionId": _MOVED_CHAT, "cwd": str(self.moved_to)}), encoding="utf-8")
            self.listener = socket.create_server(("127.0.0.1", 0))
            self.connection = socket.create_connection(self.listener.getsockname())
            self.accepted, _ = self.listener.accept()
            self.client = self.connection.getsockname()

        with after.each:
            for held in (self.accepted, self.connection, self.listener):
                held.close()
            if self.prior_config is None:
                os.environ.pop("CLAUDE_CONFIG_DIR", None)
            else:
                os.environ["CLAUDE_CONFIG_DIR"] = self.prior_config

        with it("should work on the folder the process holding the connection works in now"):
            answer = _call(self.chat, "call-outcomes.ledger_folder", self.spare, "unnamed", client=self.client).content[0].text
            expect(answer).to(equal(str(self.moved_to.resolve())))

        with it("should answer for the session that process runs now"):
            expect(_call(self.chat, "call-outcomes.clerk", self.spare, "unnamed", client=self.client).content[0].text).to(equal(_MOVED_CHAT))

    with context("from a chat that names only a desktop spare folder"):
        with before.each:
            self.config = Path(SPEC_FOLDERS.made())
            self.prior_config = os.environ.get("CLAUDE_CONFIG_DIR")
            os.environ["CLAUDE_CONFIG_DIR"] = str(self.config)
            self.spare = self.config / "spares" / "spare-GhIjKl"
            self.spare.mkdir(parents=True)

        with after.each:
            if self.prior_config is None:
                os.environ.pop("CLAUDE_CONFIG_DIR", None)
            else:
                os.environ["CLAUDE_CONFIG_DIR"] = self.prior_config

        with it("should refuse the call rather than work in the spare folder"):
            result = _call(self.chat, "call-outcomes.ledger_folder", self.spare)
            expect(result.isError).to(equal(True))
            expect((self.spare / ".sessions").exists()).to(equal(False))

    # Two chats in one checkout each keep their own open session, so the call is answered for the chat that sent it.
    with context("from a chat its request names, though its arguments do not"):
        with it("should answer for that chat"):
            expect(_call(self.chat, "call-outcomes.clerk", self.project, _MOVED_CHAT).content[0].text).to(equal(_MOVED_CHAT))

    with context("with a tool that fails"):
        with before.each:
            self.result = _call(self.chat, "call-outcomes.post_entry", self.project)

        with it("should mark the answer as an error"):
            expect(self.result.isError).to(equal(True))

        with it("should name the failure"):
            expect(self.result.content[0].text).to(contain("LedgerIsLocked: the ledger is locked"))

    with context("with a tool that is not published"):
        with it("should refuse a call made in process, naming the tool"):
            expect(lambda: self.host.dispatch("call-outcomes.audit", {})).to(raise_error(ToolNotEnrolled))

    # A page built from a newer commit called a lane whose server lacked the tool 771 times in one minute, and each call
    # failed alike with no word of which code either side ran (theme 1, 2026-12-16).
    with context("on a lane, with a call naming what its server's code lacks"):
        with before.each:
            self.lanes = ServerLanes(CddHome(Path(SPEC_FOLDERS.made(prefix="lanes-")) / ".cdd"), McpAddress(47990))
            _pin(self.lanes.stable.home, "main", "1111111aaaaaaa")
            _pin(self.lanes.dev.home, "graph-fixes", "e0fc9303ebbbbb")
            self.lane_chat = ChatProtocol(McpHost(self.host.checkout_toolsets, self.lanes, self.lanes.dev.home))
            self.logged = _FailuresLogged()

        with after.each:
            self.logged.stop()
            shutil.rmtree(self.lanes.stable.home.folder.parent, ignore_errors=True)

        with context("whose other lane runs other code"):
            with before.each:
                self.first = _call(self.lane_chat, "call-outcomes.audit", self.project)
                self.second = _call(self.lane_chat, "call-outcomes.audit", self.project)

            with it("should answer the commit each lane runs"):
                expect(self.first.content[0].text).to(contain("commit e0fc9303e of graph-fixes", "commit 1111111aa of main"))

            with it("should answer every such call alike"):
                expect(self.second.content[0].text).to(equal(self.first.content[0].text))

            with it("should log it once, not once for every call"):
                expect(self.logged.lines).to(equal(1))

            # The record of failures told was kept for the server's life, so after a repin the same failure, still
            # met, was never logged again (review of card db0845b49eb4).
            with context("once the other lane is pinned to another commit"):
                with before.each:
                    _pin(self.lanes.stable.home, "main", "2222222bbbbbbbbbbbb")
                    self.repinned = _call(self.lane_chat, "call-outcomes.audit", self.project)

                with it("should answer the commit it runs now"):
                    expect(self.repinned.content[0].text).to(contain("commit 2222222bb of main"))

                with it("should log it again"):
                    expect(self.logged.lines).to(equal(2))

        # Every failing call read git and both lanes' runtime records again to build the same long answer.
        with context("met again while neither lane's code changed"):
            with before.each:
                self.lanes.stable.home.runtime_record.write_text(json.dumps({"source": str(_REPO), "mode": "checkout"}), encoding="utf-8")
                self.first_reads = _reads_of_lanes_and_git(lambda: _call(self.lane_chat, "call-outcomes.audit", self.project))
                self.later_reads = _reads_of_lanes_and_git(lambda: [_call(self.lane_chat, "call-outcomes.audit", self.project) for _ in range(2)])

            with it("should read git for the first answer, from the lane serving a checkout as it stands"):
                expect(self.first_reads["git"]).to(be_above(0))

            with it("should read neither git nor either lane's runtime record for a call met again"):
                expect(self.later_reads).to(equal({"git": 0, "runtime records": 0}))

        with context("with an app no module of its code registers"):
            with it("should answer the commit each lane runs"):
                expect(_call(self.lane_chat, "call-outcomes.open_ledger_app", self.project).content[0].text).to(
                    contain("AppNotRegistered", "Ledger", "commit e0fc9303e of graph-fixes", "commit 1111111aa of main"))

        # A misspelt tool, or one removed from every lane, was told as other code, so nobody learnt it was missing.
        with context("whose other lane runs the same commit"):
            with before.each:
                _pin(self.lanes.stable.home, "main", "e0fc9303ebbbbb")
                self.first = _call(self.lane_chat, "call-outcomes.audit", self.project)
                self.second = _call(self.lane_chat, "call-outcomes.audit", self.project)

            with it("should answer that it is missing from both lanes"):
                expect(self.first.content[0].text).to(contain("call-outcomes.audit", "missing from both lanes"))

            with it("should not send the caller to reload or restart"):
                expect(self.first.content[0].text).not_to(contain("Reload the page"))

            with it("should log it every time"):
                expect(self.logged.lines).to(equal(2))

        with context("while the dev lane serves no feature, so its chats run on the stable lane's code"):
            with before.each:
                self.lanes.dev.home.runtime_record.unlink()
                self.lane_chat = ChatProtocol(McpHost(self.host.checkout_toolsets, self.lanes, self.lanes.stable.home))

            with it("should answer that it is missing from both lanes"):
                expect(_call(self.lane_chat, "call-outcomes.audit", self.project).content[0].text).to(contain("missing from both lanes"))

        # A change log damaged on disk was told as other code, so whoever met it reloaded or restarted and the bad line
        # stayed.
        with context("with a change log damaged on disk"):
            with before.each:
                self.first = _call(self.lane_chat, "call-outcomes.read_ledger_log", self.project)
                self.second = _call(self.lane_chat, "call-outcomes.read_ledger_log", self.project)

            with it("should answer the file and line that do not read"):
                expect(self.first.content[0].text).to(contain("ChangeLogUnreadable", "change-log.jsonl line 3"))

            with it("should not name the code the lanes run"):
                expect(self.first.content[0].text).not_to(contain("commit e0fc9303e"))

            with it("should log it every time"):
                expect(self.logged.lines).to(equal(2))

    with context("with a tool annotated as a long call"):
        with it("should wait the long call's time for it"):
            expect(self.host.checkout_toolsets.call_seconds("call-outcomes.reconcile")).to(equal(LONG_CALL_SECONDS))

        with it("should wait the usual time for any other tool"):
            expect(self.host.checkout_toolsets.call_seconds("call-outcomes.balance")).to(equal(CALL_SECONDS))

    with context("with a tool list asked for twice"):
        with it("should record nothing as skipped"):
            _list(self.chat)
            _list(self.chat)
            expect(self.host.checkout_toolsets.skipped.as_data).to(equal([]))

    # Card 94ec19ac1b39: every chat that opened had the server look up the MCP package's version among every package
    # installed, on the loop every chat's answer waits for, which beside six refreshes held a ping seconds.
    with context("with chats opening one after another"):
        with it("should open each with the options it worked out for the first"):
            protocol = self.chat.protocol
            expect(protocol.create_initialization_options() is protocol.create_initialization_options()).to(equal(True))


# A read the page sends again is one a call can make twice with the same outcome, which the server marks @idempotent, so
# a restart that cuts one off answers it again; the page kept its own list, which nothing held to the marks (review of
# card 6d5bbd5793f6).
with description("the reads the Graph app's page sends again when they get no answer") as self:
    with before.all:
        self.reads = _PanelReads()
        self.toolsets = ProjectToolsets.of_repo(_REPO)

    with it("should list reads"):
        expect(len(self.reads.routes)).to(be_above(0))

    with it("should each be a tool the server marks @idempotent"):
        expect([tool for tool in self.reads.tools if not self.toolsets.is_idempotent(tool)]).to(equal([]))

    with it("should find the session's guidance selection served to the page"):
        expect(self.reads.served("session.guidance_selection_after")).to(equal(True))

    with it("should find a chat's check-in not served to the page, which is sent only a chat's send"):
        expect(self.reads.served("chat.check_in")).to(equal(False))

    with it("should hold every tool the server marks @idempotent that the page's server serves"):
        marked = [name for name in self.toolsets.tools if self.toolsets.is_idempotent(name) and self.reads.served(name)]
        expect(sorted(set(marked) - set(self.reads.tools))).to(equal([]))
