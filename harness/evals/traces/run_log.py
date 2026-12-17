"""A session's run records and queue events, beside its card archives."""
from __future__ import annotations

import io
import json
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from harness.evals.traces.commits import Commits
from harness.evals.traces.queue_event import QueueEvent
from harness.evals.traces.run_record import RunRecord
from harness.evals.traces.transcript import RunStarts, Transcript, TranscriptRun
from harness.process.file_swap import FileSwap
from harness.process.lock_file import LockFile

RUNS_FILE = "runs.jsonl"
EVENTS_FILE = "events.jsonl"
# How far each transcript was read for its runs, kept for the session on this machine and never committed: it names
# Claude Code's transcripts by their paths on this machine.
TRANSCRIPT_READS_FILE = "transcript-reads.json"
SESSIONS_FOLDER = ".sessions"
# What follows a log file's name in the name of the lock file beside it, as beside each JSON file the queue changes.
LOCK_SUFFIX = ".lock"
# How long a change waits for another holder of the log to let go, as a change of the queue's own files waits.
HOLD_SECONDS = 30.0


class RunLogUnreadable(ValueError):
    """A line of a run log that is not a run record or a queue event: refused, naming the file and line, so a log
    nobody could read is never written over."""

    def __init__(self, file: Path, line: int, reason: str) -> None:
        super().__init__(f"{file}, line {line}, is not a record of the run log: {reason}")
        self.file = file
        self.line = line


class RunLog:
    """A session's run records and queue events, kept in its queue-archive folder as runs.jsonl and events.jsonl, committed with the session. Every change holds the lock file beside the file it changes, as each change of the queue's own files does (JsonFile.held), so two turns ending at once, or a turn ending while the converter merges, never lose each other's runs; a run new to the log is appended, and a log changed in place is written beside it and swapped in, so a reader never meets half of it."""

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

    def last_run_of(self, transcript: Transcript) -> TranscriptRun | None:
        """The run of transcript that ended last, read on from where the session's last read of it stopped, as kept in
        transcript-reads.json beside the log, so a turn's end after a cdd server restart reads only what was written
        since; none for a transcript with no entry, or while another turn's end reads it."""
        return self._starts.last_run(transcript)

    def runs_since_recorded_of(self, transcript: Transcript) -> list[TranscriptRun]:
        """The run of transcript the last recording ended in, read again whole, as its last lines may have been
        written after that recording read it, then each run started since; none while another turn's end reads it."""
        return self._starts.runs_since_recorded(transcript)

    def cards_of(self, run_id: str) -> list[str]:
        """The cards the log keeps the run run_id on; none for a run it does not keep."""
        kept = self._kept(run_id)
        return list(kept.get("cards", [])) if kept is not None else []

    @property
    def _starts(self) -> RunStarts:
        return RunStarts(self.archive / TRANSCRIPT_READS_FILE)

    def recorded(self, run: RunRecord) -> RunRecord:
        """Keep run: in place of the record of the same run, as a run recorded at one turn's end and again at the
        next, else after the others."""
        with self._held(RUNS_FILE):
            if self._has(run.run_id):
                self._replaced([run])
            else:
                self._appended(RUNS_FILE, run.as_json())
        return run

    def merged(self, runs: list[RunRecord]) -> list[RunRecord]:
        """Keep each of runs, each in place of the record of the same run, the rest added; the log ordered by when
        each run started, as the converter writes it."""
        with self._held(RUNS_FILE):
            self._replaced(runs)
        return runs

    def happened(self, event: QueueEvent) -> QueueEvent:
        """Keep event after the others."""
        with self._held(EVENTS_FILE):
            self._appended(EVENTS_FILE, event.as_json())
        return event

    @contextmanager
    def _held(self, name: str) -> Iterator[None]:
        """Hold the log file name for one change, from its read to its write, waiting while another caller holds it."""
        with LockFile(self.archive / f"{name}{LOCK_SUFFIX}", HOLD_SECONDS).held():
            yield

    def _has(self, run_id: str) -> bool:
        """Whether a run of the log has the id run_id."""
        return self._kept(run_id) is not None

    def _kept(self, run_id: str) -> dict | None:
        """The record the log keeps of the run run_id: only lines naming it are parsed, since a session's log holds
        megabytes and is asked at the end of every turn."""
        named = json.dumps(run_id)
        return next((kept for line in self._lines(RUNS_FILE) if named in line and (kept := json.loads(line)).get("run_id") == run_id), None)

    def _replaced(self, runs: list[RunRecord]) -> None:
        kept = {run.run_id: run for run in self.runs}
        kept.update({run.run_id: run for run in runs})
        self._swapped(RUNS_FILE, [run.as_json() for run in sorted(kept.values(), key=lambda run: run.started)])

    def _appended(self, name: str, line: dict) -> None:
        """Keep line after the others; a file whose last line was cut short as it was written is first written again
        with its whole lines, so the line is never joined onto the cut one."""
        kept = self.archive / name
        if not _ends_whole(kept):
            self._swapped(name, [*self._read(name), line])
            return
        self.archive.mkdir(parents=True, exist_ok=True)
        with kept.open("a", encoding="utf-8") as appended:
            appended.write(json.dumps(line, ensure_ascii=False) + "\n")

    def _swapped(self, name: str, lines: list[dict]) -> None:
        """Write lines as the whole file name, beside it first and then swapped in."""
        FileSwap(self.archive / name).write_text("".join(json.dumps(line, ensure_ascii=False) + "\n" for line in lines))

    def _lines(self, name: str) -> Iterator[str]:
        """The file's whole lines, one at a time, leaving out a last line cut short as it was written, which ends with
        no newline and holds no record; none when there is no file. The file is opened as FileSwap.opened_to_read opens
        it, so a recording swaps a new file in while it is read, and the reader reads on in the file it opened: on
        Windows a plain open refuses the swap until the reader lets go, and a recording that waits out its tries fails."""
        kept = self.archive / name
        if not kept.is_file():
            return
        with io.TextIOWrapper(FileSwap(kept).opened_to_read(), encoding="utf-8", newline="") as lines:
            for line in lines:
                if line.endswith("\n"):
                    yield line.rstrip("\r\n")
                elif _is_record(line):
                    yield line

    def _read(self, name: str) -> Iterator[dict]:
        """Each record of the file, read one line at a time while the file is open."""
        for number, line in enumerate(self._lines(name), 1):
            if not line.strip():
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as unreadable:
                raise RunLogUnreadable(self.archive / name, number, str(unreadable)) from unreadable


def _ends_whole(file: Path) -> bool:
    """Whether file ends with a whole line, read from its last byte alone; a missing or empty file does."""
    if not file.is_file() or not file.stat().st_size:
        return True
    with open(file, "rb") as kept:
        kept.seek(-1, 2)
        return kept.read(1) == b"\n"


def _is_record(line: str) -> bool:
    try:
        json.loads(line)
    except json.JSONDecodeError:
        return False
    return True
