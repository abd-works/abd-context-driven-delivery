"""Convert the runs the transcripts still hold into run records, for the runs made before the prompt queue recorded
them or while it could not, and place each in its session's run log, merged by run id with the runs already there.

Reads, and changes none of them: the robot and lead transcripts under Claude Code's projects folder, robot-runs.jsonl
under the chats folder for the outcome the queue kept, and git for the commits naming a card.

    python -m harness.evals.traces.converter --repo C:/dev/abd-cdd-graph-fixes --sessions C:/dev/abd-cdd-graph-fixes/.sessions --changed-since 2026-12-16T07:00:00+00:00
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from harness.evals.traces.commits import Commits
from harness.evals.traces.run_log import RunLog
from harness.evals.traces.run_record import RunRecord
from harness.evals.traces.transcript import QUEUE_OUTCOMES, Transcript, TranscriptRun, Transcripts, moment, session_of

BRACKETED_CARD = re.compile(r"\[([0-9a-f]{12})\]")
FIRST_PROMPT_CHARS = 4000
NAME_CHARS = 600
RUN_OUTCOME_WINDOW_SECONDS = 900
ROBOT_NAME = (re.compile(r"You are robot \*\*([\w -]+?)\*\*"), re.compile(r"You are ([\w-]+) robot"), re.compile(r"You are robot ([\w-]+)"))
ROBOT_DESCRIPTION = re.compile(r"^([\w -]{2,30}?)(?: \d+)?:")
ROBOT_AGENTS = ("strategic-robot", "tactical-robot")
ABD_PROJECTS = "C--dev-abd-c*"
# The worktree folders whose runs belong to the main session: the main checkout's worktrees folder, and none at all.
MAIN_SESSION_NAMES = ("abd-context-driven-delivery-worktrees", "unknown")
UNCLEAR = "unclear"
CORRECTION = "correction"


def robot_name(meta: dict, first_prompt: str) -> str:
    for pattern in ROBOT_NAME:
        found = pattern.search(first_prompt[:NAME_CHARS])
        if found:
            return found.group(1).strip()
    found = ROBOT_DESCRIPTION.match(meta.get("description", ""))
    return found.group(1).strip() if found else ""


def is_robot(meta: dict, first_prompt: str) -> bool:
    return (meta.get("agentType") in ROBOT_AGENTS or first_prompt.lstrip().startswith("Card [")
            or bool(ROBOT_NAME[0].search(first_prompt[:NAME_CHARS])) or "queue card" in first_prompt[:NAME_CHARS])


class Converter:
    """Turns the transcripts Claude Code still keeps into run records, for the runs made before the queue recorded them or while it could not, and places each in its session's run log."""

    def __init__(self, commits: Commits, outcomes: QueueOutcomes, labels: dict[str, str]) -> None:
        """labels: each interruption's label by when it happened; one labelled unclear counts as a correction."""
        self.commits = commits
        self.outcomes = outcomes
        self.labels = {at: CORRECTION if label == UNCLEAR else label for at, label in labels.items()}
        self.runs: list[RunRecord] = []

    def read(self, transcript: Transcript) -> None:
        """Every run of transcript that worked a card, as a run record; a sub-agent that is no robot's adds none."""
        (self._read_robot if transcript.kind == "robot" else self._read_lead)(transcript)

    def placed(self, sessions: Path) -> dict[str, int]:
        """Merge the runs read into the run log of each one's session under sessions, by run id, and answer how many
        each session took."""
        folders = _SessionFolders(sessions)
        buckets: dict[Path, list[RunRecord]] = defaultdict(list)
        for run in self.runs:
            folder = folders.of(run.session)
            run.session = folder.name
            buckets[folder].append(run)
        return {folder.name: len(RunLog(folder / "queue-archive").merged(runs)) for folder, runs in buckets.items()}

    def _read_robot(self, transcript: Transcript) -> None:
        robot = None
        for run in transcript.runs():
            if robot is None and not is_robot(transcript.meta, run.first_prompt):
                return
            robot = robot if robot is not None else robot_name(transcript.meta, run.first_prompt)
            cards = sorted(set(BRACKETED_CARD.findall(run.first_prompt[:FIRST_PROMPT_CHARS])) | run.cards_called)
            outcome = self.outcomes.outcome(transcript.chat, cards, moment(run.ended))
            self._add(run, robot, cards, run.why_stopped(run.kind_for(robot), outcome, "robot-runs"))

    def _read_lead(self, transcript: Transcript) -> None:
        for run in transcript.runs():
            self._add(run, "lead", sorted(run.cards_called), run.why_stopped("lead", "", ""))

    def _add(self, run: TranscriptRun, robot: str, cards: list[str], stopped: tuple[str, str]) -> None:
        if cards:
            self.runs.append(run.record(robot, cards, session_of(run.cwd), self.commits, stopped, self.labels))


class QueueOutcomes:
    """The outcome the prompt queue kept for each robot turn in robot-runs.jsonl, matched to a converted run by its chat, card and end."""

    def __init__(self, chats: Path) -> None:
        self._by_chat_card: dict[tuple[str, str], list[tuple[datetime, str]]] = defaultdict(list)
        for kept in chats.glob("*/robot-runs.jsonl"):
            for line in kept.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    run = json.loads(line)
                    self._by_chat_card[(kept.parent.name, run["card"])].append((moment(run["at"]), run["outcome"]))

    def outcome(self, chat: str, cards: list[str], ended: datetime) -> str:
        """Why the queue kept the run of chat on cards ending near ended as stopped; empty when it kept none."""
        best: tuple[float, str] | None = None
        for card in cards:
            for at, outcome in self._by_chat_card.get((chat, card), []):
                gap = abs((at - ended).total_seconds())
                if gap <= RUN_OUTCOME_WINDOW_SECONDS and (best is None or gap < best[0]):
                    best = (gap, outcome)
        return QUEUE_OUTCOMES.get(best[1], "stopped_not_done") if best else ""


class _SessionFolders:
    """The session folders under .sessions and .sessions/_complete, matched to the session a run's folder names, which
    may be a worktree's name cut short."""

    def __init__(self, sessions: Path) -> None:
        self._sessions = sessions
        self._known = {folder.name: folder for folder in sessions.iterdir() if folder.is_dir() and not folder.name.startswith("_")}
        complete = sessions / "_complete"
        if complete.is_dir():
            self._known.update({folder.name: folder for folder in complete.iterdir() if folder.is_dir()})

    def of(self, name: str) -> Path:
        if name in MAIN_SESSION_NAMES:
            return self._sessions / "main"
        if name in self._known:
            return self._known[name]
        matches = [folder for known, folder in self._known.items() if known.startswith(name)]
        return matches[0] if len(matches) == 1 else self._sessions / name


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--sessions", required=True, help="the .sessions folder the runs are placed in")
    parser.add_argument("--since", default="2026-10-01", help="the commits read for joining runs start here")
    parser.add_argument("--changed-since", default="", help="read only transcripts changed since this ISO moment")
    parser.add_argument("--chats", default=str(Path.home() / ".claude" / "cdd-chats"))
    parser.add_argument("--labels", default="", help="interruption-labels.json: each interruption's label by its moment")
    given = parser.parse_args()
    labels = json.loads(Path(given.labels).read_text(encoding="utf-8")) if given.labels else {}
    converter = Converter(Commits.from_git(Path(given.repo), given.since), QueueOutcomes(Path(given.chats)), labels)
    changed_since = moment(given.changed_since).timestamp() if given.changed_since else 0.0
    for transcript in Transcripts.of_claude().every(ABD_PROJECTS, changed_since):
        converter.read(transcript)
    print(json.dumps(converter.placed(Path(given.sessions)), indent=1))


if __name__ == "__main__":
    main()
