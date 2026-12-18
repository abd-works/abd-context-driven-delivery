"""The transcripts Claude Code keeps of each chat and each of its sub-agents, read into runs: where a run starts, its
digest, the cards its queue calls named, its tokens and seconds, its interruptions and why it stopped. Read only:
nothing of CDD's is written under Claude Code's folder."""
from __future__ import annotations

import json
import re
from datetime import datetime
from functools import cached_property
from pathlib import Path
from typing import Iterable, Iterator

from harness.evals.traces.commits import CARD, Commits
from harness.evals.traces.run_record import IDLE_SECONDS, Digest, RunRecord, Score
from harness.installation.json_file import JsonFile
from harness.process.lock_file import LockFile
from harness.process.claude_chat_process import claude_config_folder

QUEUE_TOOL = re.compile(r"(item_|item-step_|prompt-queue_|queue_|bot_)")
WRITE_TOOLS = {"Edit", "Write", "NotebookEdit", "MultiEdit"}
INTERRUPTED = "[Request interrupted by user"
CONTINUED = "This session is being continued"
REPORT_CHARS = 1500
ERROR_SAMPLES = 5
ERROR_SAMPLE_CHARS = 200
FILES_WRITTEN_KEPT = 30
QUEUE_CALL_CHARS = 400
FOLLOW_UP_SECONDS = 600
# What opens a robot's run: the lead's first hand-out, a message the lead sends it again, or a card handed to it.
ROBOT_RUN_OPENINGS = ("The coordinator sent a message", "You are robot", "Card [")
# What a user entry holds that is no message starting work: Claude Code's own notes and a compacted chat's summary.
NOT_A_START = ("<system-reminder>", CONTINUED, INTERRUPTED, "<local-command", "<command-name>/compact")
# How Claude Code writes an entry line and a user's entry, as the lines are read before any is parsed: every user
# entry holds USER_MARK, so a line without it starts no run and is never parsed.
ENTRY_START = '{"parentUuid"'
ENTRY_START_BYTES = ENTRY_START.encode()
USER_MARK = '"type":"user"'
USER_MARK_BYTES = USER_MARK.encode()
HUMAN_MARK = '"kind":"human"'
# Where a session keeps the mark of each transcript being read for its runs, beside how far each was read, and what
# ends a mark's name after the transcript's own.
READING_FOLDER = "transcript-reading"
READING_SUFFIX = ".lock"
LEAD_RUN_ORIGINS = ("human", "plugin", "peer", "task-notification", None)
REVIEW_OPENINGS = re.compile(r"^\s*(Review the commits of card|You are a short-lived reviewer|You are Judge|Judge the)", re.IGNORECASE)
CHECKOUT = re.compile(r"[\\/]dev[\\/](abd-[^\\/]+)", re.IGNORECASE)
MAIN_CHECKOUT = "abd-context-driven-delivery"
WORKTREE_PREFIX = "abd-cdd-"
# Each run's outcome the queue kept, as robot-runs.jsonl spells it, and as a run record spells why it stopped.
QUEUE_OUTCOMES = {
    "done": "done",
    "waiting on the person": "waiting_on_decision",
    "waiting on another chat": "waiting_on_chat",
    "stopped, card not done": "stopped_not_done",
    "handed off": "handed_off",
}


def moment(stamp: str) -> datetime:
    """The moment a transcript's or git's ISO stamp names."""
    return datetime.fromisoformat(stamp.replace("Z", "+00:00"))


def text_of(content) -> str:
    """The text blocks of a message's content, joined; a string content is its own text."""
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    return "\n".join(block.get("text", "") for block in content if isinstance(block, dict) and block.get("type") == "text")


def session_of(cwd: str) -> str:
    """The CDD session a folder works in: main for the main checkout, else the ticket its worktree is named for; a folder
    below a checkout, such as a robot's own worktree under .claude/worktrees, belongs to that checkout."""
    found = CHECKOUT.search(cwd or "")
    name = found.group(1) if found else ""
    if not name:
        return "unknown"
    if name == MAIN_CHECKOUT:
        return "main"
    return name[len(WORKTREE_PREFIX):] if name.startswith(WORKTREE_PREFIX) else name


def _entry_of(line: str) -> dict | None:
    """The user or assistant entry line holds; none for a line of another kind or one cut short as it was written."""
    try:
        entry = json.loads(line)
    except json.JSONDecodeError:
        return None
    return entry if entry.get("type") in ("user", "assistant") and entry.get("timestamp") else None


def is_review(robot: str, first_prompt: str) -> bool:
    """A review: a judge or reviewer reading a card's commits, never the card being worked again."""
    return bool(REVIEW_OPENINGS.match(first_prompt)) or robot.lower().startswith(("judge", "review"))


class Transcript:
    """One chat's or one sub-agent's transcript as Claude Code writes it, split into the runs it holds: a robot's run starts at each message the lead sends it, a lead's at each message from the person, a plugin, a peer or a task notice."""

    def __init__(self, path: Path, kind: str, chat: str, agent: str = "") -> None:
        """kind is robot for a sub-agent's transcript, lead for the chat's own; a robot's runs that are reviews say so
        themselves (TranscriptRun.kind_for)."""
        self.path = path
        self.kind = kind
        self.chat = chat
        self.agent = agent

    @property
    def meta(self) -> dict:
        """What Claude Code keeps beside a sub-agent's transcript: its agent type and description; empty for a chat's own."""
        kept = self.path.with_name(self.path.name[:-len(".jsonl")] + ".meta.json")
        return json.loads(kept.read_text(encoding="utf-8")) if kept.is_file() else {}

    def entries(self) -> Iterator[dict]:
        """Each user or assistant entry, in order, read one line at a time, since a lead's transcript can hold gigabytes,
        mostly request copies, which are skipped unread."""
        with open(self.path, encoding="utf-8", errors="replace") as lines:
            for line in lines:
                entry = _entry_of(line) if line.startswith(ENTRY_START) else None
                if entry is not None:
                    yield entry

    def runs(self) -> Iterator[TranscriptRun]:
        """Each run, in order: the entries from a message that starts work until the next one, held one run at a time."""
        return self._runs_in(self.entries(), 0)

    def runs_from(self, offset: int, number: int) -> list[TranscriptRun]:
        """The runs written from the byte offset on, where a run starts, the first numbered number."""
        return list(self._runs_in(self.entries_from(offset), number))

    def _runs_in(self, entries: Iterable[dict], number: int) -> Iterator[TranscriptRun]:
        """The runs entries hold, split where starts_run says a run starts, the first numbered number."""
        held: list[dict] = []
        for entry in entries:
            if held and self.starts_run(entry):
                yield TranscriptRun(self, number, held)
                held, number = [], number + 1
            held.append(entry)
        if held:
            yield TranscriptRun(self, number, held)

    def person_said_after(self, at: str) -> str:
        """The person's next message within FOLLOW_UP_SECONDS of at, the words an interruption carries."""
        start = moment(at)
        for entry in self._persons_messages:
            gap = (moment(entry["timestamp"]) - start).total_seconds()
            if gap < 0:
                continue
            if gap > FOLLOW_UP_SECONDS:
                return ""
            words = text_of(entry["message"].get("content")).strip()
            if words:
                return words
        return ""

    @cached_property
    def _persons_messages(self) -> list[dict]:
        """Each message the person typed, read once for every interruption of the transcript."""
        with open(self.path, encoding="utf-8", errors="replace") as lines:
            entries = [_entry_of(line) for line in lines if line.startswith(ENTRY_START) and HUMAN_MARK in line]
        return [entry for entry in entries if entry is not None and entry["type"] == "user" and (entry.get("origin") or {}).get("kind") == "human"]

    def entries_from(self, offset: int) -> list[dict]:
        """The entries written from the byte offset on."""
        with open(self.path, "rb") as kept:
            kept.seek(offset)
            lines = [line.decode("utf-8", errors="replace") for line in kept if line.startswith(ENTRY_START_BYTES)]
        return [entry for entry in map(_entry_of, lines) if entry is not None]

    def starts_run(self, entry: dict | None) -> bool:
        """Whether entry is a message that starts a run of this transcript: the one test of where a run starts, for a
        read of the whole transcript and a read on from where the last one stopped alike, so both number a run the
        same."""
        if entry is None or entry["type"] != "user" or entry.get("toolUseResult") is not None:
            return False
        message = text_of(entry["message"].get("content")).lstrip()
        if not message or message.startswith(NOT_A_START):
            return False
        if self.kind == "robot":
            return message.startswith(ROBOT_RUN_OPENINGS)
        return (entry.get("origin") or {}).get("kind") in LEAD_RUN_ORIGINS


class RunStarts:
    """Where each transcript's runs start, read once and then only from where the last read stopped, so recording a run at the end of every turn reads what that turn wrote, not a lead's whole transcript, which can hold gigabytes. How far each transcript was read, where its runs start and how many started are kept in a file of the session's (kept), never beside Claude Code's transcripts, so a turn's end after a cdd server restart reads on from there too. One read of a transcript at a time: a read holds the transcript's reading mark, and a turn's end that finds it held reads nothing, leaving its run to the next turn's end, which reads on from where the last read stopped."""

    def __init__(self, kept: Path) -> None:
        """kept: the file holding how far each transcript was read, such as the session's queue-archive/transcript-reads.json;
        the reading marks are kept in the folder beside it named READING_FOLDER."""
        self._kept = JsonFile(kept)
        self._reading = kept.parent / READING_FOLDER

    def reading_mark(self, transcript: Transcript) -> LockFile:
        """The mark a read of transcript holds while it reads, so a second turn's end never starts the same read, as two
        turn ends would both read a lead's whole transcript on the first read in a session."""
        return LockFile(self._reading / f"{transcript.path.stem}{READING_SUFFIX}", 0.0)

    def last_run(self, transcript: Transcript) -> TranscriptRun | None:
        """The last run of transcript, numbered as Transcript.runs numbers it; none for a transcript with no entry, or
        while another read of it is under way."""
        runs = self.runs_since_recorded(transcript)
        return runs[-1] if runs else None

    def runs_since_recorded(self, transcript: Transcript) -> list[TranscriptRun]:
        """The run the last read ended in, read again whole, since its last lines may have been written after that read,
        then each run started since, numbered as Transcript.runs numbers them. A first read answers only the last run,
        so the first turn's end in a session never takes in the transcript's whole past. A transcript shorter than the
        kept read, as one Claude Code wrote again, is read from its start. None for a transcript with no entry, or while
        another read of it is under way."""
        mark = self.reading_mark(transcript)
        if not mark.try_claim():
            return []
        try:
            before = _StartsRead.from_json(self._kept.read().get(str(transcript.path), {}))
            if transcript.path.stat().st_size < before.offset:
                before = _StartsRead()
            read = _StartsRead.from_json(before.as_json())
            read.read_on(transcript)
            self._keep(transcript, read)
        finally:
            mark.release()
        if read.first_entry is None:
            return []
        since = before if before.first_entry is not None else read
        return transcript.runs_from(since.last_start, since.number_of_last)

    def _keep(self, transcript: Transcript, read: _StartsRead) -> None:
        """Keep read for transcript, unless another call has kept a read that reached further meanwhile; the
        transcript is read outside the hold, so a first read of a large transcript keeps no other call waiting."""
        with self._kept.held():
            reads = self._kept.read()
            known = reads.get(str(transcript.path))
            if known is not None and known.get("offset", 0) >= read.offset:
                return
            reads[str(transcript.path)] = read.as_json()
            self._kept.write(reads)


class _StartsRead:
    """How far one transcript was read, where its first entry and its run starts are, and how many runs started."""

    def __init__(self, offset: int = 0, first_entry: int | None = None, first_start: int | None = None, last_start: int = 0, starts: int = 0) -> None:
        self.offset = offset
        self.first_entry = first_entry
        self.first_start = first_start
        self.last_start = last_start
        self.starts = starts

    @staticmethod
    def from_json(kept: dict) -> _StartsRead:
        """The read kept as as_json keeps it; a read from the start for an empty one."""
        return _StartsRead(**kept)

    def as_json(self) -> dict:
        return {"offset": self.offset, "first_entry": self.first_entry, "first_start": self.first_start, "last_start": self.last_start, "starts": self.starts}

    @property
    def number_of_last(self) -> int:
        """The last run's number: the entries before the first start, when there are any, make run 0."""
        opened_before = 0 if self.first_start is not None and self.first_start == self.first_entry else 1
        return self.starts - 1 + opened_before

    def read_on(self, transcript: Transcript) -> None:
        """Read the whole lines written since the last read, noting the first entry and each run start."""
        with open(transcript.path, "rb") as kept:
            kept.seek(self.offset)
            for line in kept:
                if not line.endswith(b"\n"):
                    return
                self._note(transcript, line, self.offset)
                self.offset += len(line)

    def _note(self, transcript: Transcript, line: bytes, at: int) -> None:
        if not line.startswith(ENTRY_START_BYTES):
            return
        if self.first_entry is None:
            self.first_entry = self.last_start = at
        if USER_MARK_BYTES in line and transcript.starts_run(_entry_of(line.decode("utf-8", errors="replace"))):
            self.starts += 1
            self.last_start = at
            self.first_start = at if self.first_start is None else self.first_start


class TranscriptRun:
    """The entries of one run of a transcript, read into its digest, the cards its queue calls named, its tokens and seconds, its interruptions and why it stopped."""

    def __init__(self, transcript: Transcript, number: int, entries: list[dict]) -> None:
        self.transcript = transcript
        self.number = number
        self.entries = entries
        self.digest = Digest()
        self.cards_called: set[str] = set()
        self.queue_calls: list[tuple[str, list[str], str]] = []
        self.output_tokens = 0
        self.peak_context_tokens = 0
        for entry in entries:
            (self._read_assistant if entry["type"] == "assistant" else self._read_user)(entry["message"])
        self.digest.files_written = self.digest.files_written[:FILES_WRITTEN_KEPT]

    @property
    def run_id(self) -> str:
        """The run's id, the same whether recorded as it ended or converted later from the same transcript."""
        return f"{self.transcript.chat[:8]}-{self.transcript.agent[:8] or 'lead'}-{self.number}"

    @property
    def first_prompt(self) -> str:
        return text_of(self.entries[0]["message"].get("content"))

    @property
    def started(self) -> str:
        return self.entries[0]["timestamp"]

    @property
    def ended(self) -> str:
        return self.entries[-1]["timestamp"]

    @property
    def cwd(self) -> str:
        return next((entry.get("cwd") for entry in self.entries if entry.get("cwd")), "")

    @property
    def seconds(self) -> tuple[int, int]:
        """Working and waiting seconds: a gap between entries longer than IDLE_SECONDS is waiting."""
        working = waiting = 0.0
        times = [moment(entry["timestamp"]) for entry in self.entries]
        for before, after in zip(times, times[1:]):
            gap = (after - before).total_seconds()
            if gap > IDLE_SECONDS:
                waiting += gap
            else:
                working += max(gap, 0)
        return int(working), int(waiting)

    @cached_property
    def interruptions(self) -> list[tuple[str, str]]:
        """When the person interrupted the run, and the words they sent after."""
        return [(entry["timestamp"], self.transcript.person_said_after(entry["timestamp"])) for entry in self.entries
                if entry["type"] == "user" and text_of(entry["message"].get("content")).lstrip().startswith(INTERRUPTED)]

    @property
    def ended_cleanly(self) -> bool:
        """Whether its last answer handed back or ended its turn, rather than stopping mid-work."""
        for entry in reversed(self.entries):
            if entry["type"] != "assistant":
                continue
            message = entry["message"]
            names = [block.get("name") for block in message.get("content") or [] if isinstance(block, dict) and block.get("type") == "tool_use"]
            return "SubagentHandback" in names or message.get("stop_reason") == "end_turn"
        return False

    def kind_for(self, robot: str) -> str:
        """lead for a lead's run; review for a robot run reading a card's commits; robot otherwise."""
        if self.transcript.kind == "lead":
            return "lead"
        return "review" if is_review(robot, self.first_prompt) else "robot"

    def why_stopped(self, kind: str, queue_outcome: str, source: str) -> tuple[str, str]:
        """Why the run stopped, from hard signals only: the queue's own record, a done or wait call, an interruption, or
        a transcript that ends mid-work. Anything else is unknown, to be labelled by reading the run, never guessed."""
        if queue_outcome:
            return queue_outcome, source
        names = [call[0].split("__")[-1] for call in self.queue_calls]
        if self.interruptions:
            return "interrupted", "transcript"
        if any(name.endswith(("item_done", "prompt-queue_done")) for name in names):
            return "done", "transcript"
        if any(name.endswith("item_wait_on_person") for name in names):
            return "waiting_on_decision", "transcript"
        if any(name.endswith("item_wait_on_chat") for name in names):
            return "waiting_on_chat", "transcript"
        if kind != "lead" and not self.ended_cleanly:
            return "ran_out", "transcript"
        return ("turn_ended", "transcript") if kind == "lead" else ("unknown", "")

    def scores(self, labels: dict[str, str]) -> list[Score]:
        """Each signal the run holds: a reopen, an interruption filed, an answer, and each interruption by the person,
        labelled a correction unless labels says otherwise."""
        named = {"item_reopen": ("reopened", "lead"), "prompt-queue_reopen": ("reopened", "lead"),
                 "item_add_interruption": ("interruption_filed", "lead"), "item_answer": ("answered", "person")}
        scores = []
        for name, _, given in self.queue_calls:
            short = next((key for key in named if name.split("__")[-1].endswith(key)), "")
            if short:
                scores.append(Score(named[short][0], 1, named[short][1], "", given[:300]))
        scores += [Score("interrupted", labels.get(at, "correction"), "person", at, words[:300]) for at, words in self.interruptions]
        return scores

    def record(self, robot: str, cards: list[str], session: str, commits: Commits, stopped: tuple[str, str], labels: dict[str, str] | None = None) -> RunRecord:
        """The run as a run record of the cards it worked, in session, joined to the commits it made."""
        started, ended = moment(self.started), moment(self.ended)
        working, waiting = self.seconds
        return RunRecord(
            run_id=self.run_id, kind=self.kind_for(robot), session=session, chat=self.transcript.chat,
            agent=self.transcript.agent, robot=robot, cards=sorted(set(cards)), started=self.started, ended=self.ended,
            working_seconds=working, waiting_seconds=waiting, output_tokens=self.output_tokens,
            peak_context_tokens=self.peak_context_tokens, why_stopped=stopped[0], why_stopped_source=stopped[1],
            guidance_commit=commits.guidance_at(started), commits=commits.made_during(cards, started, ended),
            digest=self.digest, transcript=str(self.transcript.path), scores=self.scores(labels or {}))

    def _read_assistant(self, message: dict) -> None:
        usage = message.get("usage") or {}
        self.output_tokens += usage.get("output_tokens", 0) or 0
        context = sum(usage.get(key, 0) or 0 for key in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        self.peak_context_tokens = max(self.peak_context_tokens, context)
        for block in message.get("content") or []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text" and block.get("text", "").strip():
                self.digest.final_report = block["text"][:REPORT_CHARS]
            if block.get("type") == "tool_use":
                self._read_tool_call(block.get("name", ""), block.get("input") or {})

    def _read_tool_call(self, name: str, given: dict) -> None:
        self.digest.tool_calls[name] = self.digest.tool_calls.get(name, 0) + 1
        if name == "Read":
            self.digest.files_read += 1
        if name in WRITE_TOOLS and given.get("file_path") and given["file_path"] not in self.digest.files_written:
            self.digest.files_written.append(given["file_path"])
        if name == "SubagentHandback":
            self.digest.final_report = str(given.get("message", ""))[:REPORT_CHARS]
        if QUEUE_TOOL.search(name):
            named = set(CARD.findall(json.dumps(given)))
            self.cards_called.update(named)
            self.queue_calls.append((name, sorted(named), json.dumps(given)[:QUEUE_CALL_CHARS]))

    def _read_user(self, message: dict) -> None:
        content = message.get("content")
        if isinstance(content, str) and content.startswith(CONTINUED):
            self.digest.compactions += 1
        if not isinstance(content, list):
            return
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "text" and block.get("text", "").startswith(CONTINUED):
                self.digest.compactions += 1
            if block.get("type") == "tool_result" and block.get("is_error"):
                self._note_error(block)

    def _note_error(self, block: dict) -> None:
        self.digest.tool_errors += 1
        if len(self.digest.error_samples) < ERROR_SAMPLES:
            self.digest.error_samples.append(text_of(block.get("content"))[:ERROR_SAMPLE_CHARS] or str(block.get("content"))[:ERROR_SAMPLE_CHARS])


class Transcripts:
    """Where Claude Code keeps the transcripts: the lead chat's and each of its sub-agents', in the folder of the project the chat started in. Read only; nothing of CDD's is written there."""

    def __init__(self, projects: Path) -> None:
        self.projects = projects

    @staticmethod
    def of_claude() -> Transcripts:
        """The transcripts in Claude Code's own projects folder (CLAUDE_CONFIG_DIR, else ~/.claude)."""
        return Transcripts(claude_config_folder() / "projects")

    def of_lead(self, chat: str) -> Transcript | None:
        """The transcript of the chat whose id is chat; none when Claude Code keeps none."""
        found = next(self.projects.glob(f"*/{chat}.jsonl"), None) if chat and self.projects.is_dir() else None
        return Transcript(found, "lead", chat) if found is not None else None

    def of_robot(self, chat: str, agent: str) -> Transcript | None:
        """The transcript of the sub-agent agent of the chat chat; none when Claude Code keeps none."""
        if not chat or not agent or not self.projects.is_dir():
            return None
        found = next(self.projects.glob(f"*/{chat}/subagents/agent-{agent}.jsonl"), None)
        return Transcript(found, "robot", chat, agent) if found is not None else None

    def every(self, projects_like: str, changed_since: float = 0.0) -> list[Transcript]:
        """Every robot's and every lead's transcript in the projects whose folder names match projects_like, robots
        first, leaving out those last changed before changed_since (seconds since the epoch)."""
        folders = list(self.projects.glob(projects_like))
        robots = [Transcript(path, "robot", path.parent.parent.name, path.stem.replace("agent-", "")) for folder in folders for path in folder.glob("*/subagents/agent-*.jsonl")]
        leads = [Transcript(path, "lead", path.stem) for folder in folders for path in folder.glob("*.jsonl")]
        return [transcript for transcript in robots + leads if transcript.path.stat().st_mtime >= changed_since]
