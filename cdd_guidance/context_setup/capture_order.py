"""CaptureOrder and WorkerCapture: a live-app capture driven in a worker process, so its browser never holds the cdd
server's interpreter.

Every chat shares the cdd server's one interpreter. A scout or a complete capture drives a Playwright browser through
every page it is given, which takes a minute or more, and run on the thread answering the call it holds that thread,
and the interpreter whenever Python runs, while other chats' calls time out (defect #113, #120). So the server writes
the capture it was asked for as a *CaptureOrder*, a worker process (*WorkerProcess*) drives the browser and writes the
result it got to an answer file, and the server reads that back as the call's answer.
"""

from __future__ import annotations

import dataclasses
import json
import tempfile
from enum import Enum
from pathlib import Path
from typing import Any

from harness.agent_tools.worker_process import WorkerProcess
from cdd_guidance.context_setup.live_app_capture import CaptureFailed, CaptureResult, LiveAppCapture, ScoutResult

# The module a worker process runs, which carries out one capture.
WORKER_MODULE = "cdd_guidance.context_setup.capture_worker"


class CaptureStep(str, Enum):
    """What a capture does: the first scout of the application's pages, or the capture of pages a scout missed."""

    SCOUT = "scout"
    COMPLETE = "complete"


class CaptureOrder:
    """One capture as a worker process carries it out: the step, and the application to capture with the folders it
    writes to already read from the session's project, since the worker opens no session."""

    def __init__(self, document: dict[str, Any]) -> None:
        self._document = document

    @classmethod
    def of(cls, capture: LiveAppCapture, step: CaptureStep) -> CaptureOrder:
        return cls({"step": step.value, "capture": dataclasses.asdict(capture)})

    @classmethod
    def from_text(cls, text: str) -> CaptureOrder:
        return cls(json.loads(text))

    @property
    def text(self) -> str:
        return json.dumps(self._document)

    def carried_out(self) -> dict[str, Any]:
        """Run the capture the order asks for in this process, and answer its result as JSON data."""
        capture = LiveAppCapture(**self._document["capture"])
        if CaptureStep(self._document["step"]) is CaptureStep.SCOUT:
            return dataclasses.asdict(capture.scout())
        return dataclasses.asdict(capture.complete())


class WorkerCapture:
    """A live-app capture carried out by a worker process, while the thread that asked for it only waits for the
    answer. A worker that exits with an error raises *CaptureFailed*, naming the last line it wrote, which is the error
    it raised."""

    def __init__(self, capture: LiveAppCapture) -> None:
        self._capture = capture

    def scout(self) -> ScoutResult:
        return ScoutResult.from_data(self._answer(CaptureStep.SCOUT))

    def complete(self) -> CaptureResult:
        return CaptureResult.from_data(self._answer(CaptureStep.COMPLETE))

    def _answer(self, step: CaptureStep) -> dict[str, Any]:
        with tempfile.TemporaryDirectory(prefix="cdd-capture-") as folder:
            order_file, answer_file, errors_file = (Path(folder) / name for name in ("order.json", "answer.json", "errors.txt"))
            order_file.write_text(CaptureOrder.of(self._capture, step).text, encoding="utf-8")
            with open(errors_file, "w", encoding="utf-8") as errors:
                exit_code = WorkerProcess(WORKER_MODULE).run([str(order_file), str(answer_file)], errors)
            if exit_code != 0:
                raise CaptureFailed(self._failure(exit_code, errors_file.read_text(encoding="utf-8", errors="replace")))
            return json.loads(answer_file.read_text(encoding="utf-8"))

    def _failure(self, exit_code: int, errors: str) -> str:
        written = [line.strip() for line in errors.splitlines() if line.strip()]
        return f"the live-app capture's worker process exited with {exit_code}: {written[-1] if written else 'it wrote no error'}"
