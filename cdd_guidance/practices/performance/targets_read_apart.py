"""TargetsReadApart: the targets the cdd server is held to, read in a process of their own as the server starts.

Reading them builds a knowledge graph of the scenarios that write them, a million objects for some twenty limits. Made in
the server, the graphs left it about 180 MB larger for as long as it ran, since the objects it keeps lie among those let
go of and Python gives no such memory back: 325 MB against 148 MB on 2026-12-23, of the 500 MB its limit is. The memory of
a process that ends goes back whole."""
from __future__ import annotations

import json
import tempfile
from dataclasses import asdict
from pathlib import Path
from typing import IO, Iterable, Protocol

from harness.agent_tools.worker_process import WorkerProcess
from harness.metrics.measure_types import MeasureType
from harness.metrics.target import Target

_WORKER = "cdd_guidance.practices.performance.written_targets_worker"


class TargetsUnread(RuntimeError):
    """The process that reads the targets ended without them, for the reason it wrote."""

    def __init__(self, exit_code: int, errors: str) -> None:
        super().__init__(f"the process reading the targets ended with exit code {exit_code}: {errors.strip() or 'it wrote no reason'}")


class Worker(Protocol):
    """What runs a module in a process of its own (*WorkerProcess*)."""

    def run(self, arguments: list[str], errors: IO[str]) -> int: ...


class TargetsReadApart:
    """The targets as a worker writes them to a file and the server reads them from it."""

    def __init__(self, worker: Worker | None = None) -> None:
        self._worker = worker or WorkerProcess(_WORKER)

    def read(self) -> list[Target]:
        """The targets CDD writes for its server; TargetsUnread when the worker ends without them."""
        with tempfile.TemporaryDirectory(prefix="cdd-targets-") as folder:
            written, errors = Path(folder) / "targets.json", Path(folder) / "errors.txt"
            with errors.open("w", encoding="utf-8") as told:
                exit_code = self._worker.run([str(written)], told)
            if exit_code or not written.is_file():
                raise TargetsUnread(exit_code, errors.read_text(encoding="utf-8", errors="replace"))
            return self._from_text(written.read_text(encoding="utf-8"))

    @classmethod
    def write(cls, targets: Iterable[Target], written: Path) -> None:
        """Write targets to written, as ``read`` reads them."""
        written.write_text(json.dumps([{**asdict(target), "type": target.type.name} for target in targets]), encoding="utf-8")

    @staticmethod
    def _from_text(text: str) -> list[Target]:
        return [Target(**{**each, "type": MeasureType.from_name(each["type"])}) for each in json.loads(text)]
