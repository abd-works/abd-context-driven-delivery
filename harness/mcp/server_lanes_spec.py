"""A tool call one lane's server hands the other, whose server restarts while answering: the stable lane's server hands a
dev-lane chat's call to the dev lane, and a repin or an install restarts the dev lane's server under it, resetting the
connection. The chat hears at once which lane restarted and that the call can be sent again, never a wait."""

import json
import shutil
import sys
import tempfile
import threading
from unittest import mock
import time
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import be_above, be_below, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.agent_tools.thread_waits import THREAD_WAITS
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.mcp.cdd_home import CddHome
from harness.mcp.mcp_address import LaneConnectionReset, LaneReply, McpAddress
from harness.mcp.server_lanes import LaneRestarted, ServerLane, ServerLanes

_DEV_PORT = 47901
# Long enough to measure; short enough to keep each example inside the unit tier's budget.
_WAIT_SECONDS = 0.01


class _ResettingAddress(McpAddress):
    """The dev lane's port, whose server closes the connection of every call handed to it, as one restarting does."""

    def send_lane_call(self, call, reply_seconds):
        raise LaneConnectionReset(self.port, "[WinError 10054] An existing connection was forcibly closed by the remote host")


class _AnsweringDaemon:
    """The dev lane's server, already answering, so the lane hands the call over at once."""

    def __init__(self) -> None:
        self.address = _ResettingAddress(_DEV_PORT)
        self.port = _DEV_PORT

    def ensure(self) -> None:
        pass


class _SlowAnsweringAddress(McpAddress):
    """The dev lane's port, whose server takes a moment to answer every call handed to it."""

    def send_lane_call(self, call, reply_seconds):
        time.sleep(_WAIT_SECONDS)
        return LaneReply(answer="answered")


class _StartingDaemon:
    """The dev lane's server, restarting: the lane waits for its start lock before it hands the call over."""

    def __init__(self) -> None:
        self.address = _SlowAnsweringAddress(_DEV_PORT)
        self.port = _DEV_PORT

    def ensure(self) -> None:
        time.sleep(_WAIT_SECONDS)


def _waited_while(work) -> float:
    """The seconds this thread spent waiting while work ran."""
    thread = threading.get_ident()
    before_work = THREAD_WAITS.seconds_waited(thread)
    work()
    return THREAD_WAITS.seconds_waited(thread) - before_work


with description("a tool call handed to the dev lane") as self:
    with before.each:
        self.lane = ServerLane("dev", CddHome(Path("unused-cdd-home") / "dev"), McpAddress(_DEV_PORT))
        self.lane.daemon = _AnsweringDaemon()
        self.call = ToolCall(request=ToolRequest(tool="session.guidance_selection_after"))

    with context("that the dev lane's server restarts while answering"):
        with it("should fail naming the lane, the tool and that its server restarted"):
            expect(lambda: self.lane.answer(self.call)).to(
                raise_error(LaneRestarted, contain("session.guidance_selection_after", "dev lane", "restarted"))
            )

        with it("should say the call can be sent again"):
            expect(lambda: self.lane.answer(self.call)).to(raise_error(LaneRestarted, contain("call session.guidance_selection_after again")))

    with context("that waits for the dev lane's server to start and to answer"):
        with before.each:
            self.lane.daemon = _StartingDaemon()

        with it("should answer what the dev lane answered"):
            expect(self.lane.answer(self.call)).to(equal("answered"))

        with it("should count its wait for the start lock and for the answer as waiting"):
            expect(_waited_while(lambda: self.lane.answer(self.call))).to(be_above(_WAIT_SECONDS * 1.8))

        with it("should hold its thread running Python for almost none of the call"):
            began = time.perf_counter()
            waited = _waited_while(lambda: self.lane.answer(self.call))
            expect(time.perf_counter() - began - waited).to(be_below(_WAIT_SECONDS))


def _runtime_files_opened_by(read) -> int:
    """How many times read opened a lane's runtime record."""
    real = Path.open
    opened: list[Path] = []

    def opening(path, *args, **kwargs):
        if Path(path).name == "runtime.json":
            opened.append(Path(path))
        return real(path, *args, **kwargs)

    # Started and stopped rather than a with block, which Mamba reads as an example group.
    patcher = mock.patch.object(Path, "open", opening)
    patcher.start()
    try:
        read()
    finally:
        patcher.stop()
    return len(opened)


# The stable lane asks on every call whether the dev lane answers it, so the dev lane's runtime record is read again only
# once the file changes (#189).
with description("the stable lane asked whether the dev lane answers a project's calls") as self:
    with before.each:
        self.root = Path(tempfile.mkdtemp(prefix="cdd-lanes-"))
        self.stable = CddHome(self.root / ".cdd")
        self.lanes = ServerLanes(self.stable, McpAddress(47990))
        self.feature = self.root / "feature"
        self.feature.mkdir()
        self.lanes.dev.home.folder.mkdir(parents=True)
        self.record = self.lanes.dev.home.runtime_record
        self.record.write_text(json.dumps({"source": str(self.feature), "mode": "checkout", "worktree": str(self.feature)}), encoding="utf-8")
        self.lanes.other_lane_answering(self.stable, self.feature)

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("with nothing changed in the dev lane's runtime record since it was read"):
        with it("should read no runtime record"):
            expect(_runtime_files_opened_by(lambda: self.lanes.other_lane_answering(self.stable, self.feature))).to(equal(0))

    with context("with the dev lane's runtime record withdrawn since it was read"):
        with it("should answer that no feature is served there"):
            self.record.unlink()
            expect(self.lanes.dev.home.is_installed).to(equal(False))
