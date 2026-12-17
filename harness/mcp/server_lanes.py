"""The two cdd servers: the stable lane runs main for chats in a main checkout, the dev lane runs the one served feature
for every other chat (``.context/cdr/0003-two-lanes-main-stable-features-dev.md``)."""
from __future__ import annotations

import logging
import threading
from collections import OrderedDict
from pathlib import Path
from typing import Any

from harness.agent_tools.served_code import MissingFromServedCode
from harness.agent_tools.thread_waits import THREAD_WAITS
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.git.checkout import Checkout
from harness.mcp.cdd_home import CddHome
from harness.mcp.lane_front_door import LaneFrontDoor
from harness.mcp.mcp_address import BUILTIN_LIST_TOOLS, DEV_LANE_FOLDER, DEV_PORT_AFTER_STABLE, LaneConnectionReset, LaneReply, McpAddress
from harness.mcp.mcp_daemon import McpDaemon, ServedCheckout

# How long the stable lane waits for the dev lane to answer one tool call. The chat is told a call is still running at
# the tool's own time limit; this only bounds how long the stable lane's worker thread keeps waiting after that.
LANE_CALL_SECONDS = 60 * 60

logger = logging.getLogger(__name__)


class LaneCallFailed(Exception):
    """The dev lane's server answered a tool call with a failure; the failure keeps the kind and message it had there, and
    says when that server runs other code than its lane names, which a tool missing there comes from."""

    def __init__(self, lane: str, tool: str, failure: dict[str, str], shortfall: str = "") -> None:
        told = f"; on the {lane} lane, {shortfall}" if shortfall else ""
        super().__init__(f"{tool} failed on the {lane} lane: {failure.get('kind', 'Exception')}: {failure.get('message', '')}{told}")
        self.lane = lane
        self.tool = tool
        self.kind = failure.get("kind", "")


class ServedCodeLacks(Exception):
    """What a caller is answered when its call names something the code its lane's server runs does not have, such as a
    tool a page built from a newer commit calls: the failure met, the code each lane's server runs, and what to do.
    ``first_told`` is whether this server answers it for the first time since either lane's code last changed, which
    alone its logs keep, so a page calling it again and again fills no log."""

    def __init__(self, answer: str, failure: MissingFromServedCode, first_told: bool = True) -> None:
        super().__init__(answer)
        self.failure = failure
        self.first_told = first_told


class MissingFromBothLanes(ServedCodeLacks):
    """What a caller is answered when what its call names is missing from the code of both lanes, such as a misspelt tool
    or one removed from every lane: no reload or restart finds it, so it is told as missing, and logged every time."""

    def __init__(self, answer: str, failure: MissingFromServedCode) -> None:
        super().__init__(answer, failure, first_told=True)


class LackingAnswers:
    """The answers this server gave calls that named what its code lacks, each kept by the failure's kind and words and
    the code each lane runs (``CddHome.served_code_version``): a call met again while neither lane's code changed is
    answered in the same words without reading either lane's runtime record or git again, and is not logged again; once
    a lane is pinned or restarted it is told, and logged, afresh. The last ``kept`` answers are kept, oldest dropped
    first, so a stream of new wordings never grows it past that."""

    KEPT = 256

    def __init__(self, kept: int = KEPT) -> None:
        self._kept = kept
        self._answers: OrderedDict[tuple[object, ...], tuple[type[ServedCodeLacks], str]] = OrderedDict()
        self._lock = threading.Lock()

    def answer(self, failure: MissingFromServedCode, lane: ServerLane, other: ServerLane) -> ServedCodeLacks:
        """The answer to a call that met failure on lane's server: told afresh the first time, the same words after."""
        key = (type(failure).__name__, str(failure), lane.home.served_code_version, other.home.served_code_version)
        with self._lock:
            told = self._answers.get(key)
            if told is not None:
                self._answers.move_to_end(key)
        if told is not None:
            kind, words = told
            return kind(words, failure) if kind is MissingFromBothLanes else kind(words, failure, first_told=False)
        answer = self._told_afresh(failure, lane, other)
        with self._lock:
            self._answers[key] = (type(answer), str(answer))
            while len(self._answers) > self._kept:
                self._answers.popitem(last=False)
        return answer

    def _told_afresh(self, failure: MissingFromServedCode, lane: ServerLane, other: ServerLane) -> ServedCodeLacks:
        """The answer built from the code each lane runs now: missing from both lanes when the other lane runs the same
        code as lane, or serves none, so its chats run on lane's; else the code each runs and what to do."""
        said = f"{type(failure).__name__}: {failure}."
        runs = f"The {lane.name} lane's cdd server runs {lane.home.served_code}"
        if not other.home.is_installed:
            return MissingFromBothLanes(f"{said} It is missing from both lanes: {runs}, and the {other.name} lane serves no code, so its chats "
                                        f"run on that one. Check the name the call gives; no reload or restart finds it.", failure)
        if lane.home.runs_same_code_as(other.home):
            return MissingFromBothLanes(f"{said} It is missing from both lanes: {runs}, and the {other.name} lane's runs the same code. "
                                        f"Check the name the call gives; no reload or restart finds it.", failure)
        return ServedCodeLacks(
            f"{said} {runs}, and the {other.name} lane's runs {other.home.served_code}: the page or the chat that named it "
            f"comes from other code than this server runs. Reload the page or the chat so it calls the lane serving the code "
            f"it was built from, or restart this lane's server on that code (merge or pin it, then cdd.restart).",
            failure,
        )


class LaneRestarted(Exception):
    """The lane's server restarted, or stopped, while answering a tool call handed to it, resetting the connection: the
    chat hears which lane and which tool at once, and that the call can be sent again once the lane answers."""

    def __init__(self, lane: str, tool: str, reset: LaneConnectionReset) -> None:
        super().__init__(
            f"{tool} got no answer from the {lane} lane: its cdd server on port {reset.port} restarted while answering it"
            f" ({reset}); call {tool} again once the {lane} lane answers"
        )
        self.lane = lane
        self.tool = tool


class ServerLane:
    """One cdd server: the home whose runtime record names the code it runs, the port it answers on, and how far the
    app servers its chats start sit from the ports their ports files give them, so the two lanes' apps never meet."""

    def __init__(self, name: str, home: CddHome, address: McpAddress, app_port_offset: int = 0) -> None:
        self.name = name
        self.daemon = McpDaemon(home, address)
        self._app_port_offset = app_port_offset

    @classmethod
    def from_home(cls, home: CddHome | None = None) -> ServerLane:
        """The lane the server running from home serves, by default the home this process runs from: the dev lane when
        home is the dev lane's, else the stable lane."""
        running_from = home or CddHome()
        return ServerLanes.from_serving(running_from).lane_of(running_from)

    @property
    def home(self) -> CddHome:
        return self.daemon.home

    @property
    def front_door(self) -> LaneFrontDoor:
        """The front door that owns this lane's port."""
        return self.daemon.front_door

    @property
    def port(self) -> int:
        return self.daemon.port

    def app_ports(self, ports: tuple[int, ...]) -> tuple[int, ...]:
        """The ports an app server whose ports file gives it ports answers on in this lane."""
        return tuple(port + self._app_port_offset for port in ports)

    def served_checkout(self, checkout: Path) -> ServedCheckout:
        """``checkout`` as this lane installs and serves it."""
        return ServedCheckout(self.daemon, checkout)

    def return_to_main_when_feature_gone(self) -> str:
        """When the worktree this lane's served feature came from is gone, serve no feature, so the lane's chats run on
        main, and stop its server, which still runs the removed feature's code; answer what was done, or nothing."""
        said = self.home.return_to_main_when_feature_gone()
        if said:
            self.daemon.stop("the worktree of the feature it served is gone")
        return said

    def tools_for(self, project: Path) -> list[dict[str, Any]]:
        """The tools this lane's server serves, as data, listed for a chat working on project, starting the server first
        when none answers."""
        self._started()
        listing = ToolCall(project=project, request=ToolRequest(tool=BUILTIN_LIST_TOOLS))
        reply = self._sent(listing)
        if reply.failure:
            raise LaneCallFailed(self.name, BUILTIN_LIST_TOOLS, reply.failure, self.daemon.servers.shortfall)
        return list(reply.answer or [])

    def answer(self, call: ToolCall) -> object:
        """Have this lane's server answer call, starting it first when none answers."""
        self._started()
        reply = self._sent(call)
        if reply.failure:
            raise LaneCallFailed(self.name, call.request.tool, reply.failure, self.daemon.servers.shortfall)
        return reply.answer

    def _started(self) -> None:
        """Start this lane's server when none answers. The thread waits for the server's start lock, held while another
        call starts it, and for the server to answer, so the time counts as waiting (*ThreadWaits*), not as running
        Python."""
        with THREAD_WAITS.waiting():
            self.daemon.ensure()

    def _sent(self, call: ToolCall) -> LaneReply:
        """The reply of this lane's server to call; a server that restarts while answering raises *LaneRestarted*. The
        thread only waits for the other server's answer, so the time counts as waiting (*ThreadWaits*), behind the work
        of the call on this lane: the watch names that as the cause of a call slow here, where it named only the place
        it waited in, McpAddress.send_lane_call, while the dev lane's story.rename waited on its drawings (card
        4a59321f0013). The lane's own watch names what the call waited for there. Only once the lane has the call: a wait
        to reach it is not its work, so the watch names the place it waits in (card 999bee98868e)."""
        handed = threading.Event()
        try:
            with THREAD_WAITS.waiting(lambda: f"{call.request.tool} on the {self.name} lane" if handed.is_set() else ""):
                return self.daemon.address.send_lane_call(call, LANE_CALL_SECONDS, handed)
        except LaneConnectionReset as reset:
            raise LaneRestarted(self.name, call.request.tool, reset) from reset


class ServerLanes:
    """Which lane a project's chats run on. A main checkout, the folder whose ``.git`` is a directory, runs on the stable
    lane; every other project, a ticket's worktree or a folder outside any checkout, runs on the dev lane. The lane
    follows from the folder, so no chat has to choose it."""

    STABLE = "stable"
    DEV = "dev"
    # The dev lane's app servers answer this far above the stable lane's, on ports no app's ports file names, so a
    # feature's Files, board, and Graph servers run beside main's.
    DEV_APP_PORT_OFFSET = 1000

    def __init__(self, home: CddHome | None = None, address: McpAddress | None = None, dev_address: McpAddress | None = None) -> None:
        stable_home = home or CddHome()
        stable_address = address or McpAddress()
        self.stable = ServerLane(self.STABLE, stable_home, stable_address)
        self.dev = ServerLane(
            self.DEV,
            CddHome(stable_home.folder / DEV_LANE_FOLDER),
            dev_address or McpAddress(stable_address.port + DEV_PORT_AFTER_STABLE),
            self.DEV_APP_PORT_OFFSET,
        )
        self._lacking_answers = LackingAnswers()

    @classmethod
    def from_serving(cls, home: CddHome, address: McpAddress | None = None) -> ServerLanes:
        """The lanes as the server running from home on address sees them, whichever of the two it is; with no address,
        on the lanes' own ports."""
        if not home.is_dev_lane:
            return cls(home, address)
        stable_address = McpAddress(address.port - DEV_PORT_AFTER_STABLE) if address is not None else None
        return cls(CddHome(home.lanes_folder), stable_address)

    def lane_of(self, home: CddHome) -> ServerLane:
        """The lane whose server runs from home: the dev lane when home is the dev lane's, else the stable lane."""
        return self.dev if self.dev.home.folder == home.folder else self.stable

    def for_project(self, project: Path) -> ServerLane:
        if Checkout.holding(project).is_main:
            return self.stable
        return self.dev

    def code_lacking(self, serving: CddHome, failure: MissingFromServedCode) -> ServedCodeLacks:
        """The answer to a call that met failure on the server running from serving: what it named is not in that
        server's code, so the answer names the code each lane runs and what to do, or that both lanes lack it. The same
        failure met again while neither lane's code changed is answered in the same words, not to be logged again."""
        lane = self.lane_of(serving)
        return self._lacking_answers.answer(failure, lane, self.stable if lane is self.dev else self.dev)

    def other_lane_answering(self, serving: CddHome, project: Path | None) -> ServerLane | None:
        """The lane that answers project's calls instead of the server running from serving: the dev lane, when serving
        is the stable lane, project belongs to the dev lane, and a feature is served there. Until one is, the dev
        lane's chats run on main, so the stable lane answers them itself, as it does once the served feature's worktree
        is gone, which it then says in its log."""
        if project is None or serving.folder != self.stable.home.folder:
            return None
        returned = self.dev.home.return_to_main_when_feature_gone()
        if returned:
            logger.warning("%s", returned)
        if self.for_project(project) is not self.dev or not self.dev.home.is_installed:
            return None
        return self.dev
