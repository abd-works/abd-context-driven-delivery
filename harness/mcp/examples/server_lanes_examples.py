"""The examples the Serve CDD Code In Lanes stories share: a throwaway pair of lanes, and the folders whose chats they
serve, laid out the way git leaves them.

Scenarios: story_tests/register-and-install-toolsets/serve-cdd-code-in-lanes/, one folder per story.
"""
from __future__ import annotations

import asyncio
import threading
from collections.abc import Callable
from pathlib import Path

import anyio
import anyio.to_thread

from harness.agent_tools.chat_pointer import ChatPointer
from harness.agent_tools.thread_waits import FirstReads
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.mcp.cdd_home import CddHome
from harness.mcp.front_door import LANE_CALL_PATH
from harness.mcp.mcp_address import DEV_PORT_AFTER_STABLE, LaneReply, McpAddress, SentCall
from harness.mcp.mcp_server import ChatProtocol, HttpEndpoints, McpHost
from harness.mcp.server_lanes import ServerLanes
from harness.mcp.server_watch import RunBeside, ServerWatch
from harness.metrics.limit_break import Break
from harness.metrics.measure_types import SPEED
from harness.metrics.spec_support.fake_watch_clock import FakeWatchClock
from harness.metrics.target import Target
from harness.process.heap_collections import HeapCollections

# Seed: the port a throwaway stable lane answers on. Real lanes use 47800 and 47801; a spec takes its own pair so specs
# can run side by side.
STABLE_PORT = 48600
DEV_PORT = STABLE_PORT + DEV_PORT_AFTER_STABLE
# Seed: the ticket whose worktree the dev lane serves, and the branch it has out.
CHECKOUT_FLOW = "checkout-flow"
MAIN_BRANCH = "main"
# Seed: the toolset both lanes' hosts serve in a spec: a ledger whose tools answer, name the folder they work in, or fail.
CALL_OUTCOMES = "harness.mcp._examples.call_outcomes.call_outcomes:CallOutcomes"
CHECKOUT_REPO = Path(__file__).resolve().parents[3]
# Interaction: the tool a chat calls, the one whose ledger is locked, and the failure the chat sees from it.
LEDGER_FOLDER_TOOL = "call-outcomes.ledger_folder"
LOCKED_LEDGER_TOOL = "call-outcomes.post_entry"
LEDGER_IS_LOCKED = "LedgerIsLocked"
# Seed: a toolset the feature served on the dev lane adds, which main does not have yet, and one tool of it.
FEATURE_TOOLSET = "harness.mcp._examples.hosting_demo.hosting_demo:HostingDemo"
FEATURE_TOOL = "hosting-demo.increment"


# Seed: the IDE folder an install writes the language adapters under, and one adapter it wrote there.
IDE_FOLDER = ".claude"
ADAPTER_FILE = "typescript/cdd-shared.ts"
ADAPTER_TEXT = "export const shared = true\n"
# A file an install generates for the Stories practice, in its web package, which git does not carry either.
GENERATED_PRACTICE_FILE = "cdd_guidance/practices/stories/web/generated/model/story.ts"
GENERATED_PRACTICE_TEXT = "export class Story {}\n"


def seed_written_language_adapters(checkout: Path) -> Path:
    """The language adapters an install from checkout wrote under its IDE folder, as the folder that holds them, with
    the Stories practice's generated file it wrote into the practice's web package."""
    adapters = checkout / IDE_FOLDER / "language-adapters"
    (adapters / ADAPTER_FILE).parent.mkdir(parents=True, exist_ok=True)
    (adapters / ADAPTER_FILE).write_text(ADAPTER_TEXT, encoding="utf-8")
    (checkout / GENERATED_PRACTICE_FILE).parent.mkdir(parents=True, exist_ok=True)
    (checkout / GENERATED_PRACTICE_FILE).write_text(GENERATED_PRACTICE_TEXT, encoding="utf-8")
    return adapters


def seed_lanes(root: Path) -> ServerLanes:
    """A stable lane whose home is ``root/.cdd``, and the dev lane beside it."""
    return ServerLanes(CddHome(root / ".cdd"), McpAddress(STABLE_PORT))


def seed_main_checkout(root: Path) -> Path:
    """A main checkout as git leaves it: its ``.git`` is a folder, with main out."""
    checkout = root / "abd-context-driven-delivery"
    (checkout / ".git").mkdir(parents=True)
    (checkout / ".git" / "HEAD").write_text(f"ref: refs/heads/{MAIN_BRANCH}\n", encoding="utf-8")
    (checkout / "harness" / "mcp").mkdir(parents=True)
    return checkout


def seed_ticket_worktree(root: Path, main_checkout: Path) -> Path:
    """checkout-flow's worktree as git leaves it: its ``.git`` is a file naming its folder in the main checkout, whose
    ``HEAD`` has the branch checkout-flow out."""
    worktree = root / "worktrees" / CHECKOUT_FLOW
    worktree.mkdir(parents=True)
    git_folder = main_checkout / ".git" / "worktrees" / CHECKOUT_FLOW
    git_folder.mkdir(parents=True)
    (git_folder / "HEAD").write_text(f"ref: refs/heads/{CHECKOUT_FLOW}\n", encoding="utf-8")
    (worktree / ".git").write_text(f"gitdir: {git_folder}\n", encoding="utf-8")
    return worktree


def seed_folder_outside_any_checkout(root: Path) -> Path:
    folder = root / "notes"
    folder.mkdir(parents=True)
    return folder


def seed_host(project: Path, lanes: ServerLanes | None = None) -> McpHost:
    """A cdd server's MCP side serving the ledger toolset, its chats working on project; with lanes, answering as the
    server running from the stable lane's home."""
    home = lanes.stable.home if lanes is not None else None
    return McpHost.from_refs((CALL_OUTCOMES,), repo=str(CHECKOUT_REPO), project=str(project), lanes=lanes, home=home)


def seed_feature_host(project: Path) -> McpHost:
    """The dev lane's MCP side on a feature that adds FEATURE_TOOLSET beside the ledger, its chats working on project."""
    return McpHost.from_refs((CALL_OUTCOMES, FEATURE_TOOLSET), repo=str(CHECKOUT_REPO), project=str(project))


class DevLaneInProcess(McpAddress):
    """A stub of the HTTP boundary between the lanes: the dev lane's server, reached by handing each tool call to a real
    host's ``/lane-call`` route in this process instead of over a port. It keeps every call it was handed."""

    def __init__(self, dev_host: McpHost) -> None:
        super().__init__(DEV_PORT)
        from starlette.testclient import TestClient

        self._client = TestClient(HttpEndpoints(dev_host).app(DEV_PORT))
        self.handed_over: list[SentCall] = []

    def ping_answer(self, reply_seconds: float) -> dict:
        return {"ok": True, "pid": 0, "source": "", "projects": []}

    def asked(self, method: str, path: str, body: bytes | None, seconds: float) -> tuple[int, str]:
        """No front door stands before the dev lane's server here, so nothing answers its paths, as a closed port's
        would, without the seconds a real refused connection takes on Windows."""
        raise ConnectionRefusedError(f"no front door on port {self.port} in this process")

    async def lane_call(self, call: SentCall, reply_seconds: float, handed: Callable[[], None]) -> LaneReply:
        self.handed_over.append(call)
        handed()
        return await anyio.to_thread.run_sync(self._answered, call)

    def _answered(self, call: SentCall) -> LaneReply:
        """The dev lane's reply to call, once it has the call."""
        return LaneReply.read(self._client.post(LANE_CALL_PATH, json=call.as_sent()).json())


class DevLaneHoldingCalls(DevLaneInProcess):
    """The dev lane in this process, holding each call handed to it until the spec lets it go (``let_go``), as a dev lane
    busy with an edit holds the stable lane's thread that waits for its answer. A dev lane not reached (is_reached
    false) holds each call before it has it, as a connection to a dev lane not yet made does."""

    def __init__(self, dev_host: McpHost, is_reached: bool = True) -> None:
        super().__init__(dev_host)
        self.holding = threading.Event()
        self._let_go = threading.Event()
        self._is_reached = is_reached

    def let_go(self) -> None:
        self._let_go.set()

    async def lane_call(self, call: SentCall, reply_seconds: float, handed: Callable[[], None]) -> LaneReply:
        if not self._is_reached:
            self.holding.set()
            await anyio.to_thread.run_sync(self._let_go.wait, 5)
        return await super().lane_call(call, reply_seconds, handed)

    def _answered(self, call: SentCall) -> LaneReply:
        if self._is_reached:
            self.holding.set()
            self._let_go.wait(5)
        return super()._answered(call)


def seed_stable_lane_routing(root: Path, dev_lane: DevLaneInProcess) -> tuple[ServerLanes, McpHost]:
    """The stable lane's host, answering as the server running from the stable lane's home, with the dev lane reached
    through dev_lane."""
    lanes = ServerLanes(CddHome(root / ".cdd"), McpAddress(STABLE_PORT), dev_lane)
    return lanes, seed_host(seed_main_checkout(root), lanes)


def answered_on(host: McpHost, tool: str, project: Path) -> object:
    """host's answer to a chat's call of tool on project, as its chat protocol answers it, awaited on an event loop of
    its own: a call the other lane answers is handed to it there."""
    return asyncio.run(ChatProtocol(host).answered(host.call_sent({}, project, host.tool_request(tool))))


def tools_listed_on(host: McpHost, project: Path) -> list[str]:
    """The names of the tools host lists a chat working on project."""
    return [tool["name"] for tool in asyncio.run(host.tools_listed(project))]


class CallAwaitingTheDevLane:
    """A chat's call of tool on project, answered by host on an event loop of a thread of its own while dev_lane holds
    it, so a spec reads what the run says it awaits."""

    def __init__(self, host: McpHost, tool: str, project: Path, dev_lane: DevLaneHoldingCalls) -> None:
        self._chat = ChatProtocol(host)
        self._call = host.call_sent({}, project, host.tool_request(tool))
        self._dev_lane = dev_lane
        self._thread = threading.Thread(target=lambda: asyncio.run(self._chat.answered(self._call)), daemon=True)

    def awaiting_once_held(self) -> str:
        """What the run awaits once the dev lane holds the call, after which the dev lane lets it go."""
        self._thread.start()
        try:
            self._dev_lane.holding.wait(5)
            running = list(self._chat.runs)
            return running[0].awaiting if running else ""
        finally:
            self._dev_lane.let_go()
            self._thread.join(5)


class _CallRunning:
    """A chat's call of tool running on the stable lane's thread, which has run no Python of its own."""

    def __init__(self, tool: str, awaiting: str) -> None:
        self.call = ToolCall.sent({}, Path("project"), ToolRequest(tool=tool, chat=ChatPointer("ada"), answers_a_chat=True))
        self.thread = None
        self.seconds_held = 0.0
        self.beside: list[RunBeside] = []
        self.awaiting = awaiting


def told_past_its_limit(tool: str, awaiting: str) -> Break:
    """What the stable lane's watch tells of a call of tool, awaiting what awaiting says on the event loop, holding no
    thread, once it passes the 10 s a chat's call may take: the watch's clock is the spec's, so no second really
    passes."""
    clock, told = FakeWatchClock(), []
    watch = ServerWatch(clock, first_reads=FirstReads(clock.now), collections=HeapCollections(clock.now))
    watch.tell_with(told.append)
    run = _CallRunning(tool, awaiting)
    watch.hold_to([Target(watch.answered(run.call).node_path, SPEED, 10, "one-chat-call")])
    watch.began(run)
    clock.pass_seconds(11)
    return told[0]
