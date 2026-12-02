"""A tool call one lane's server hands the other, whose server restarts while answering: the stable lane's server hands a
dev-lane chat's call to the dev lane, and a repin or an install restarts the dev lane's server under it, resetting the
connection. The chat hears at once which lane restarted and that the call can be sent again, never a wait."""

import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import contain, expect, raise_error
from mamba import before, context, description, it

from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.mcp.cdd_home import CddHome
from harness.mcp.mcp_address import LaneConnectionReset, McpAddress
from harness.mcp.server_lanes import LaneRestarted, ServerLane

_DEV_PORT = 47901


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
