"""A chat's call that waits on a real worker process past the budget: its thread only waits, so no chat is told (#125)."""
import sys
import tempfile
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

import anyio
from expects import equal, expect
from mamba import before, description, it

from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.agent_tools.worker_process import WorkerProcess
from harness.mcp import tool_calls
from harness.mcp.tool_calls import _ToolCalls

# The budget a run may hold its thread for, and how long its caller waits; the worker runs well past it.
BUDGET_SECONDS = 0.1
# How long the worker process runs, after it has started.
WORKER_SECONDS = 0.5


def _waits_on_a_worker(_call: ToolCall, _reporter) -> object:
    """A tool's work that runs a worker process, as a graph build for a chat's call does, and waits for it to exit."""
    with tempfile.TemporaryFile("w+", encoding="utf-8") as errors:
        return WorkerProcess("timeit").run(["-n", "1", "-r", "1", f"import time; time.sleep({WORKER_SECONDS})"], errors)


with description("a chat's call that waits on a worker process past the budget"):

    with before.each:
        self.told = []
        replaced = tool_calls.SLOW_CALLS.tell_with(lambda call, seconds, _others: self.told.append((call.request.tool, seconds)))
        calls = _ToolCalls(_waits_on_a_worker, budget=BUDGET_SECONDS)
        call = ToolCall.sent({"paths": ["src"]}, Path("project"), ToolRequest(tool="validate.validate", answers_a_chat=True))

        async def outlive_then_collect():
            await calls.run(call, BUDGET_SECONDS, None)
            with anyio.fail_after(30):
                while not all(running.has_ended for running in calls._promised.values()):
                    await anyio.sleep(0.01)
            return await calls.run(call, BUDGET_SECONDS, None)

        try:
            self.exit_code = anyio.run(outlive_then_collect)
        finally:
            tool_calls.SLOW_CALLS.tell_with(replaced)

    with it("should run the worker to the end"):
        expect(self.exit_code).to(equal(0))

    with it("should tell no one, since its thread only waited"):
        expect(self.told).to(equal([]))
