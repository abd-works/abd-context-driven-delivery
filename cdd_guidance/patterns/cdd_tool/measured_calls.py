"""MeasuredCalls - how long each CDD tool was measured to take, so the pattern's rules on long calls judge an operation
measured slow as well as one annotated @long_call.

Two sources say it. The speed facts the checkout keeps in ``.context/measured-facts`` (*Measurements*, harness/metrics),
each on a node's path: a tool's facts sit under the path of its domain class and operation, such as
``cdd_guidance/practices/ddd/model/bounded-context/rename/<dataset>``. And the calls the cdd server logged past their
limit (``server.log``, written by *Watch*), each named by its MCP tool, such as ``session.check_changed_artifact``, the
name the server serves it by. Each is joined to the tool by that identity, never by the operation's name alone."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from harness.metrics.commit_history import CommitHistory
from harness.metrics.measure_types import SPEED
from harness.metrics.measured_fact_log import FACTS_FOLDER
from harness.metrics.measurements import Measurements

# A call the cdd server's watch logged past its limit: the tool, then the seconds it took, as Watch writes the line, such
# as "over a limit, with no message sent: session.check_changed_artifact of 1 file (x.py): 9.871 s, past its limit of 5 s".
_LOGGED = re.compile(r"over a limit[^:]*: (?P<tool>[a-z][\w-]*\.\w+)\b.*?: (?P<seconds>\d+(?:\.\d+)?) s, past its limit")


@dataclass(frozen=True)
class Measured:
    """The slowest a tool was measured to take, in seconds, and what measured it."""

    seconds: float
    by: str


class MeasuredCalls:
    """The slowest each tool of one checkout was measured to take, from its measured facts and the cdd server's logs."""

    def __init__(self, root: Path | str, logs: tuple[Path, ...] = (), history: CommitHistory | None = None) -> None:
        self._root = Path(root)
        self._logs = logs
        self._history = history
        # What the facts answered, kept until a file of the facts folder changes its name, size or time.
        self._facts_read: tuple[tuple, dict[str, Measured]] | None = None
        # What each log answered, by log, up to the byte read: the server writes on, so only what it added is read.
        self._logs_read: dict[Path, _LogRead] = {}

    def slowest(self, path: str, tool: str) -> Measured | None:
        """The slowest measure of the tool published as tool from the operation at path: a fact on path or a node under
        it, or a call of tool the server logged; none when neither measured it."""
        found = [measured for node, measured in self._facts().items() if node == path or node.startswith(f"{path}/")]
        logged = self._logged().get(tool)
        found += [logged] if logged is not None else []
        return max(found, key=lambda each: each.seconds) if found else None

    def _facts(self) -> dict[str, Measured]:
        folder = self._root / FACTS_FOLDER
        listing = tuple(sorted((file.name, file.stat().st_size, file.stat().st_mtime) for file in folder.glob("*.jsonl"))) if folder.is_dir() else ()
        if self._facts_read is None or self._facts_read[0] != listing:
            measured: dict[str, Measured] = {}
            for fact in Measurements(self._root, self._history).latest_of_every_node() if listing else []:
                if fact.type.name == SPEED.name and fact.figure > getattr(measured.get(fact.node_path), "seconds", -1.0):
                    measured[fact.node_path] = Measured(fact.figure, f"the measured fact on commit {fact.commit[:9]}")
            self._facts_read = (listing, measured)
        return self._facts_read[1]

    def _logged(self) -> dict[str, Measured]:
        measured: dict[str, Measured] = {}
        for log in self._logs:
            for tool, each in self._logs_read.setdefault(log, _LogRead(log)).measured().items():
                if each.seconds > getattr(measured.get(tool), "seconds", -1.0):
                    measured[tool] = each
        return measured


class _LogRead:
    """The calls one log of the cdd server says went past their limit, read up to the byte last read: the server adds
    to its log all the time, so each read takes only what it added, and the whole log again once it is rotated and
    begins anew."""

    def __init__(self, log: Path) -> None:
        self._log = log
        self._read_to = 0
        self._measured: dict[str, Measured] = {}

    def measured(self) -> dict[str, Measured]:
        size = self._log.stat().st_size if self._log.is_file() else 0
        if size < self._read_to:
            self._read_to, self._measured = 0, {}
        if size > self._read_to:
            with self._log.open("rb") as text:
                text.seek(self._read_to)
                added = text.read(size - self._read_to)
            # Up to the last whole line: one the server is still writing is read whole next time.
            added = added[:added.rfind(b"\n") + 1]
            self._read_to += len(added)
            for line in added.decode("utf-8", errors="replace").splitlines():
                found = _LOGGED.search(line) if "over a limit" in line else None
                if found and float(found["seconds"]) > getattr(self._measured.get(found["tool"]), "seconds", -1.0):
                    self._measured[found["tool"]] = Measured(float(found["seconds"]), f"the cdd server's log ({self._log.name})")
        return self._measured
