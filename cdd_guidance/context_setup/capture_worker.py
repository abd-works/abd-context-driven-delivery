"""The worker process that carries out one live-app capture: ``python -m cdd_guidance.context_setup.capture_worker ORDER
ANSWER``.

It reads the *CaptureOrder* in ORDER, drives the browser through the pages it names, and writes the result to ANSWER.
Its progress, one line for each page it captures, goes to its stdout, at most four lines a second, for the server that
started it to pass on."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.mcp.tool_calls import ThrottledReporter
from cdd_guidance.context_setup.capture_order import CaptureOrder


def _report_line(message: str) -> None:
    print(message.replace("\n", " "), flush=True)


def main(arguments: list[str]) -> None:
    if len(arguments) != 2:
        raise SystemExit("usage: python -m cdd_guidance.context_setup.capture_worker ORDER ANSWER")
    order = CaptureOrder.from_text(Path(arguments[0]).read_text(encoding="utf-8"))
    # The capture is this process's one call; whoever started the worker reads its progress lines.
    with CALLS_BEING_ANSWERED.answering(ToolCall(reporter=ThrottledReporter(_report_line))):
        result = order.carried_out()
    Path(arguments[1]).write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
