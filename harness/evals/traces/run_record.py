"""A run record: one robot, a review or the lead chat working one or more queue cards, from when work starts until it
stops, as error analysis reads it: why it stopped, what it cost, what it changed, and every signal the person or a tool
gave about it, each kept as a score."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

WHY_STOPPED = ("done", "waiting_on_decision", "waiting_on_chat", "failed", "interrupted", "ran_out", "handed_off", "stopped_not_done", "turn_ended", "unknown")
"""The reasons a run stops. done means the run said its card is finished; a later run or a reopen can still show it was not.
turn_ended is a lead turn that ended by answering the person with nothing stronger to say; unknown is a robot run with no
hard signal, left for a reader to label rather than guessed."""

IDLE_SECONDS = 300
"""A gap between two entries of a transcript longer than this is waiting, not working."""


@dataclass
class RunRecord:
    """One run of a robot, a review or the lead on one or more cards, from when work starts until it stops: what it cost, why it stopped, what it changed, a digest of its transcript, and every signal about it kept as a score."""

    run_id: str
    kind: str
    """robot (a robot working a card), review (a judge or reviewer reading a card's commits) or lead (the lead chat)."""
    session: str
    chat: str
    agent: str
    robot: str
    cards: list[str]
    started: str
    ended: str
    working_seconds: int
    waiting_seconds: int
    output_tokens: int
    peak_context_tokens: int
    why_stopped: str
    why_stopped_source: str
    guidance_commit: str = ""
    commits: list[CommitDelta] = field(default_factory=list)
    digest: Digest = field(default_factory=lambda: Digest())
    transcript: str = ""
    scores: list[Score] = field(default_factory=list)

    def as_json(self) -> dict:
        """The record as one line of a run log keeps it, in the converter's fields."""
        return asdict(self)

    @staticmethod
    def from_json(data: dict) -> RunRecord:
        """The record one line of a run log keeps."""
        given = dict(data)
        given["commits"] = [CommitDelta(**commit) for commit in given.get("commits", [])]
        given["digest"] = Digest(**given.get("digest", {}))
        given["scores"] = [Score(**score) for score in given.get("scores", [])]
        return RunRecord(**given)


@dataclass
class Digest:
    """What a run did, kept in a few kilobytes so the run can be read once Claude Code has deleted its transcript: its tool calls, errors with samples, files read and written, compactions and final report."""

    tool_calls: dict[str, int] = field(default_factory=dict)
    tool_errors: int = 0
    error_samples: list[str] = field(default_factory=list)
    files_read: int = 0
    files_written: list[str] = field(default_factory=list)
    compactions: int = 0
    final_report: str = ""


@dataclass
class Score:
    """One signal on a run: a name, a value that can be counted, who gave it, when, and a note."""

    name: str
    value: object
    by: str
    at: str
    note: str = ""


@dataclass
class CommitDelta:
    """One commit a run made, with what it changed."""

    hash: str
    at: str
    subject: str
    files: int
    added: int
    removed: int
    specs: int
    guidance_files: int
