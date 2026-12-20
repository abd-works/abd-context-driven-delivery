"""A tool call one lane's server hands the other, whose server restarts while answering: the stable lane's server hands a
dev-lane chat's call to the dev lane, and a repin or an install restarts the dev lane's server under it, resetting the
connection. The chat hears at once which lane restarted and that the call can be sent again, never a wait."""

import asyncio
import json
import os
import shutil
import sys
import threading
from types import SimpleNamespace
from unittest import mock
import time
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

import anyio
import anyio.to_thread
from expects import be_above, be_below, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.agent_tools.thread_waits import THREAD_WAITS
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.mcp.cdd_home import CddHome
from harness.mcp.mcp_address import LaneConnectionReset, LaneReply, McpAddress
from harness.mcp.mcp_server import ToolNotEnrolled
from harness.mcp.server_lanes import LackingAnswers, LaneCallFailed, LaneRestarted, ServerLane, ServerLanes
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_DEV_PORT = 47901
# Long enough to measure; short enough to keep each example inside the unit tier's budget.
_WAIT_SECONDS = 0.01


class _ResettingAddress(McpAddress):
    """The dev lane's port, whose server closes the connection of every call handed to it, as one restarting does."""

    async def lane_call(self, call, reply_seconds, handed):
        raise LaneConnectionReset(self.port, "[WinError 10054] An existing connection was forcibly closed by the remote host")


class _AnsweringDaemon:
    """The dev lane's server, already answering, so the lane hands the call over at once."""

    def __init__(self) -> None:
        self.address = _ResettingAddress(_DEV_PORT)
        self.port = _DEV_PORT

    def ensure(self) -> None:
        pass


class _MissingToolAddress(McpAddress):
    """The dev lane's port, whose server runs code from before the tool asked for was added."""

    async def lane_call(self, call, reply_seconds, handed):
        return LaneReply(failure={"kind": "ToolNotEnrolled", "message": "ticket.files_under_workpath is not a tool the cdd server publishes"})


class _SlowAnsweringAddress(McpAddress):
    """The dev lane's port, whose server takes a moment to answer every call handed to it."""

    async def lane_call(self, call, reply_seconds, handed):
        handed()
        await asyncio.sleep(_WAIT_SECONDS)
        return LaneReply(answer="answered")


class _StartingDaemon:
    """The dev lane's server, restarting: the lane waits for its start lock before it is ready for the call."""

    def __init__(self) -> None:
        self.address = _SlowAnsweringAddress(_DEV_PORT)
        self.port = _DEV_PORT

    def ensure(self) -> None:
        time.sleep(_WAIT_SECONDS)


def _answered(lane: ServerLane, call: ToolCall) -> object:
    """lane's answer to call, awaited on an event loop of its own."""
    return asyncio.run(lane.answer(call, lambda: None))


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
            expect(lambda: _answered(self.lane, self.call)).to(
                raise_error(LaneRestarted, contain("session.guidance_selection_after", "dev lane", "restarted"))
            )

        with it("should say the call can be sent again"):
            expect(lambda: _answered(self.lane, self.call)).to(raise_error(LaneRestarted, contain("call session.guidance_selection_after again")))

    # Issue 250: the chat was told only that the tool does not exist, though the code the lane names has it.
    with context("that fails there while the dev lane's server runs other code than the lane names"):
        with it("should fail saying which code that server runs"):
            self.lane.daemon.address = _MissingToolAddress(_DEV_PORT)
            self.lane.daemon.servers = SimpleNamespace(shortfall="its server still runs the code in runtime-old")
            expect(lambda: _answered(self.lane, self.call)).to(
                raise_error(LaneCallFailed, contain("is not a tool the cdd server publishes; on the dev lane, its server still runs the code in runtime-old")))

    with context("that waits for the dev lane's server to start and to answer"):
        with before.each:
            self.lane.daemon = _StartingDaemon()

        with it("should answer what the dev lane answered"):
            expect(_answered(self.lane, self.call)).to(equal("answered"))

        with it("should count its wait for the start lock as waiting"):
            expect(_waited_while(self.lane.ready)).to(be_above(_WAIT_SECONDS * 0.9))

        with it("should hold its thread running Python for almost none of its wait for the start lock"):
            began = time.perf_counter()
            waited = _waited_while(self.lane.ready)
            expect(time.perf_counter() - began - waited).to(be_below(_WAIT_SECONDS))

        # Card 9a2a36d62c09: forty calls handed to a dev lane that answered nothing held every shared worker thread.
        with it("should await the answer on the event loop, running nothing on a worker thread"):
            threads_used = []

            async def answered_counting_threads():
                limiter = anyio.to_thread.current_default_thread_limiter()
                waiting = asyncio.create_task(self.lane.answer(self.call, lambda: None))
                await asyncio.sleep(_WAIT_SECONDS / 2)
                threads_used.append(limiter.borrowed_tokens)
                return await waiting

            asyncio.run(answered_counting_threads())
            expect(threads_used).to(equal([0]))


# Older than the moment a file's time is trusted from, so what was read from it is used again.
_SETTLED_SECONDS = 60


def _runtime_record(feature: Path, branch: str) -> str:
    return json.dumps({"source": str(feature), "mode": "checkout", "worktree": str(feature), "branch": branch})


def _set_back(file: Path, seconds: float) -> None:
    """Set file's time back by seconds, as a file nobody has written to for a while is."""
    settled = file.stat().st_mtime - seconds
    os.utime(file, (settled, settled))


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
        self.root = Path(SPEC_FOLDERS.made(prefix="lanes-"))
        self.stable = CddHome(self.root / ".cdd")
        self.lanes = ServerLanes(self.stable, McpAddress(47990))
        self.feature = self.root / "feature"
        self.feature.mkdir()
        self.lanes.dev.home.folder.mkdir(parents=True)
        self.record = self.lanes.dev.home.runtime_record
        self.record.write_text(_runtime_record(self.feature, "feature-a"), encoding="utf-8")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("with nothing written to the dev lane's runtime record for a while since it was read"):
        with before.each:
            _set_back(self.record, _SETTLED_SECONDS)
            self.lanes.other_lane_answering(self.stable, self.feature)

        with it("should read no runtime record"):
            expect(_runtime_files_opened_by(lambda: self.lanes.other_lane_answering(self.stable, self.feature))).to(equal(0))

    # A second write in the same moment as the one read, of as many bytes, leaves the file's time and size as they were,
    # so a record written within the last moments is read again.
    with context("with the dev lane's runtime record written again in the moment it was read, with as many bytes"):
        with before.each:
            self.lanes.other_lane_answering(self.stable, self.feature)
            written = self.record.stat()
            self.record.write_text(_runtime_record(self.feature, "feature-b"), encoding="utf-8")
            os.utime(self.record, ns=(written.st_atime_ns, written.st_mtime_ns))

        with it("should answer what the second write holds"):
            expect(self.lanes.dev.home.served_branch).to(equal("feature-b"))

    with context("with the dev lane's runtime record withdrawn since it was read"):
        with before.each:
            self.lanes.other_lane_answering(self.stable, self.feature)
            self.record.unlink()

        with it("should answer that no feature is served there"):
            expect(self.lanes.dev.home.is_installed).to(equal(False))


def _pinned_record(source: Path, branch: str, commit: str) -> str:
    return json.dumps({"source": str(source), "mode": "pinned", "worktree": str(source), "branch": branch, "commit": commit})


# A page or the chat bar built from one commit calls a lane whose server runs another, and the tool, app or file line it
# names is not in that server's code: 771 calls failed ToolNotEnrolled at 17:16 UTC on 2026-12-16, saying nothing about
# which code each side ran (theme 1 of .sessions/graph-fixes/defect-themes-2026-12-16.md).
with description("a call naming what the code its lane's server runs does not have") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="lanes-"))
        self.stable = CddHome(self.root / ".cdd")
        self.lanes = ServerLanes(self.stable, McpAddress(47990))
        self.stable.folder.mkdir(parents=True)
        self.stable.runtime_record.write_text(_pinned_record(self.root / "main", "main", "1111111aaaaaaa"), encoding="utf-8")
        self.lanes.dev.home.folder.mkdir(parents=True)
        self.lanes.dev.home.runtime_record.write_text(_pinned_record(self.root / "feature", "graph-fixes", "e0fc9303ebbbbb"), encoding="utf-8")
        self.lacking = self.lanes.code_lacking(self.stable, ToolNotEnrolled("fix-sending.tell_failure"))

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should keep the failure it met"):
        expect(str(self.lacking)).to(contain("fix-sending.tell_failure is not a tool the cdd server publishes"))

    with it("should name the commit the lane that answered runs"):
        expect(str(self.lacking)).to(contain("The stable lane's cdd server runs commit 1111111aa of main"))

    with it("should name the commit the other lane runs"):
        expect(str(self.lacking)).to(contain("the dev lane's runs commit e0fc9303e of graph-fixes"))

    with it("should say what to do: reload the caller, or restart the lane on the caller's code"):
        expect(str(self.lacking)).to(contain("Reload the page or the chat", "cdd.restart"))

    with it("should be told first"):
        expect(self.lacking.first_told).to(equal(True))

    with context("met again while neither lane's code changed"):
        with it("should not be told first"):
            expect(self.lanes.code_lacking(self.stable, ToolNotEnrolled("fix-sending.tell_failure")).first_told).to(equal(False))

    # The record of failures told grew with every new wording for the server's whole life.
    with context("once more failures than are kept were told after it"):
        with before.each:
            self.answers = LackingAnswers(kept=2)
            for tool in ("fix-sending.tell_failure", "fix-sending.show", "fix-sending.send"):
                self.answers.answer(ToolNotEnrolled(tool), self.lanes.stable, self.lanes.dev)

        with it("should be told first again"):
            expect(self.answers.answer(ToolNotEnrolled("fix-sending.tell_failure"), self.lanes.stable, self.lanes.dev).first_told).to(equal(True))

        with it("should keep the later ones told"):
            expect(self.answers.answer(ToolNotEnrolled("fix-sending.send"), self.lanes.stable, self.lanes.dev).first_told).to(equal(False))

    with context("whose lane serves a checkout as it stands on disk"):
        with before.each:
            self.stable.runtime_record.write_text(json.dumps({"source": str(self.root / "main"), "mode": "checkout"}), encoding="utf-8")

        with it("should name the checkout it serves"):
            expect(str(self.lanes.code_lacking(self.stable, ToolNotEnrolled("fix-sending.show")))).to(
                contain(f"The stable lane's cdd server runs {self.root / 'main'} as it stands on disk"))
