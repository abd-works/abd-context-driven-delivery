"""A session's run records and queue events, beside its card archives."""
from __future__ import annotations

import json
from pathlib import Path

from harness.evals.traces.commits import Commits
from harness.evals.traces.queue_event import QueueEvent
from harness.evals.traces.run_record import RunRecord

RUNS_FILE = "runs.jsonl"
EVENTS_FILE = "events.jsonl"
SESSIONS_FOLDER = ".sessions"


class RunLogUnreadable(ValueError):
    """A line of a run log that is not a run record or a queue event: refused, naming the file and line, so a log
    nobody could read is never written over."""

    def __init__(self, file: Path, line: int, reason: str) -> None:
        super().__init__(f"{file}, line {line}, is not a record of the run log: {reason}")
        self.file = file
        self.line = line


class RunLog:
    """A session's run records and queue events, kept in its queue-archive folder as runs.jsonl and events.jsonl, committed with the session."""

    def __init__(self, archive: Path) -> None:
        """archive: the session's queue-archive folder, such as .sessions/graph-fixes/queue-archive."""
        self.archive = archive

    @property
    def session(self) -> str:
        """The session whose log this is, named by its folder."""
        return self.archive.parent.name

    @property
    def checkout(self) -> Path | None:
        """The checkout the session works in, the folder holding its .sessions; none for an archive kept elsewhere."""
        return next((folder.parent for folder in self.archive.parents if folder.name == SESSIONS_FOLDER), None)

    def commits_since(self, started: str) -> Commits:
        """The checkout's commits since started, which runs ending now are joined to."""
        return Commits.from_git(self.checkout, started) if self.checkout is not None else Commits([])

    @property
    def runs(self) -> list[RunRecord]:
        """Every run recorded, in the order the log keeps them."""
        return [RunRecord.from_json(line) for line in self._read(RUNS_FILE)]

    @property
    def events(self) -> list[QueueEvent]:
        """Every queue event, in the order they happened."""
        return [QueueEvent.from_json(line) for line in self._read(EVENTS_FILE)]

    def runs_of(self, card: str) -> list[RunRecord]:
        return [run for run in self.runs if card in run.cards]

    def recorded(self, run: RunRecord) -> RunRecord:
        """Keep run: in place of the record of the same run, as a run recorded at one turn's end and again at the
        next, else after the others."""
        return self.merged([run])[0] if self._has(run.run_id) else self._appended(run)

    def merged(self, runs: list[RunRecord]) -> list[RunRecord]:
        """Keep each of runs, each in place of the record of the same run, the rest added; the log ordered by when
        each run started, as the converter writes it."""
        kept = {run.run_id: run for run in self.runs}
        kept.update({run.run_id: run for run in runs})
        self._write(RUNS_FILE, [run.as_json() for run in sorted(kept.values(), key=lambda run: run.started)])
        return runs

    def happened(self, event: QueueEvent) -> QueueEvent:
        """Keep event after the others."""
        self.archive.mkdir(parents=True, exist_ok=True)
        with (self.archive / EVENTS_FILE).open("a", encoding="utf-8") as kept:
            kept.write(json.dumps(event.as_json(), ensure_ascii=False) + "\n")
        return event

    def _has(self, run_id: str) -> bool:
        return any(line.get("run_id") == run_id for line in self._read(RUNS_FILE))

    def _appended(self, run: RunRecord) -> RunRecord:
        self.archive.mkdir(parents=True, exist_ok=True)
        with (self.archive / RUNS_FILE).open("a", encoding="utf-8") as kept:
            kept.write(json.dumps(run.as_json(), ensure_ascii=False) + "\n")
        return run

    def _write(self, name: str, lines: list[dict]) -> None:
        self.archive.mkdir(parents=True, exist_ok=True)
        (self.archive / name).write_text("".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines), encoding="utf-8")

    def _read(self, name: str) -> list[dict]:
        kept = self.archive / name
        if not kept.is_file():
            return []
        lines = []
        for number, line in enumerate(kept.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                lines.append(json.loads(line))
            except json.JSONDecodeError as unreadable:
                raise RunLogUnreadable(kept, number, str(unreadable)) from unreadable
        return lines
