"""SessionLog — a session's ``session.log`` and ``session.err``: what each action, tool call, note, and loop wrote."""

from __future__ import annotations

import atexit
import bisect
import logging
import re
import threading
import traceback
from collections import deque
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterable

from harness.agent_tools.chat_pointer import NO_CHAT, ChatPointer
from harness.agent_tools.thread_waits import THREAD_WAITS
from harness.process.capped_log_file import CappedLogFile
from harness.process.log_timestamp import LogTimestamp
from space.repo.cdd_written import INJECTED_RULES_FILE, SESSION_ERROR_FILE
from space.work_state import SESSIONS_FOLDER

if TYPE_CHECKING:
    from harness.graph.graph_rebuilt import GraphRebuilt
    from harness.guidance.guidance import FidelityGuidance
    from harness.guidance.rule import RulesCollection
    from space.session.practices.practice_session_output import FidelitySessionOutput
    from space.session.session import Session

logger = logging.getLogger(__name__)

LOG_FILE = "session.log"
# How an agent keeps the log: the text sessions.switch answers with.
_INSTRUCTIONS_FILE = Path(__file__).parent / "SESSION-LOG.md"
# The verb of the line a tool call writes first, naming the tool: every line that call writes follows it.
_TOOL_VERB = "tool"
# The verb of the line that says the session's graph was rebuilt whole, and why.
_GRAPH_VERB = "graph"
# The verb of a correction or a decision, kept in the loop it was made in.
_NOTE_VERB = "note"
# The verb of a validate's line, which names the practice and the fidelity it checked first.
_VALIDATE_VERB = "validate"
# The verb of the marker line that starts a loop: ``--- N``.
_LOOP_VERB = "---"
_LOOP_MARKER = re.compile(r"---\s+(\d+)(?:\s|$)")


class LoopNotFoundError(LookupError):
    """A loop was asked for that the session log has not marked, such as loop 4 of a log marked up to 3: it carries
    the loop asked for, none when the latest was asked for, and the highest loop the log has marked."""

    def __init__(self, detail: str, asked: int | None, highest_marked: int) -> None:
        super().__init__(detail)
        self.asked = asked
        self.highest_marked = highest_marked


class HookLog:
    """A log a hook appends to while a session is open, such as ``dispatch.debug`` or the prompt log, in the ``logs``
    folder of the session's work folder: the one place that writes such a log, so its entries are appended one way."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def append(self, text: str) -> None:
        """Append text, an entry that carries its own time, such as a prompt log entry under its stamped header; a log
        that reached its size starts again, its earlier entries kept in its previous file."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        CappedLogFile(self.path).roll_when_full()
        with self.path.open("a", encoding="utf-8") as log:
            log.write(text if text.endswith("\n") else f"{text}\n")

    def stamped(self, line: str) -> None:
        """Append line stamped with the time it was written."""
        self.append(f"{LogTimestamp.now()} {line}")


class LogLine:
    """*LogLine* is one line of a session log: when it was written, its verb, and what the verb acted on (its subject,
    such as a tool's name, a note, a loop's number or a stage; the paths it worked on; the practices, fidelities and
    formats it names; a detail, such as a validate's findings; the rules a hook gave the agent since the last line; and
    the chat that caused it). It writes itself
    (``written``, which the log stamps with the time) and reads itself back (``LogLine.read``). A line read back keeps
    its words in order but not which part each came from, since an older log wrote some parts in another order: a
    validate line named its practice by its class (`CleanEngineering`), and ``names`` still recognises it."""

    def __init__(self, verb: str, *, subject: str = "", paths: Iterable[str | Path] = (), practices: Iterable[str] = (),
                 fidelities: Iterable[str] = (), formats: Iterable[str] = (), detail: str = "", rules: str = "",
                 chat: ChatPointer | None = None, time: str = "") -> None:
        # Set in one step: no words are kept yet for ``__setattr__`` to forget, and a log of tens of thousands of lines
        # spent most of its parse forgetting them.
        self.__dict__.update(
            verb=verb, subject=(subject or "").strip(), detail=(detail or "").strip(), paths=[str(path) for path in paths],
            practices=list(practices), fidelities=list(fidelities), formats=list(formats), rules=rules, chat=chat, time=time,
        )

    def __setattr__(self, name: str, value: object) -> None:
        # A part set again changes the line's words, so the words kept for ``names`` are worked out again.
        super().__setattr__(name, value)
        self.__dict__.pop("words", None)
        self.__dict__.pop("word_set", None)

    @classmethod
    def read(cls, text: str) -> LogLine:
        """The line as the log holds it, ``<time> <verb> <words...>``: its time, its verb, and the rest of its words."""
        parts = text.split()
        line = cls(parts[1] if len(parts) > 1 else "", subject=" ".join(parts[2:]), time=parts[0] if parts else "")
        # A line read back holds only its verb and subject, so its words are the subject's, taken from the parts already
        # split: working them out from ``written`` joined and split each line again, most of a long log's parse.
        line.__dict__["words"] = [word.rstrip(",") for word in parts[2:]]
        return line

    @property
    def written(self) -> str:
        """The line as the log writes it after its time: its verb, its subject, the paths it worked on, the practices,
        fidelities and formats it names, its detail, the rules a hook gave, and the chat's pointer, each part left out
        when empty."""
        listed = (", ".join(names) for names in (self.paths, self.practices, self.fidelities, self.formats))
        parts = (self.verb, self.subject, *listed, self.detail, self.rules, str(self.chat) if self.chat is not None else "")
        return " ".join(part for part in parts if part)

    @property
    def text(self) -> str:
        """The line as the log holds it, its time first."""
        return " ".join(part for part in (self.time, self.written) if part)

    @cached_property
    def words(self) -> list[str]:
        """The words after the verb, without the commas that join the paths and names a line lists; split once, since a
        board reads them for every fidelity of every ticket on each poll (#159)."""
        return [word.rstrip(",") for word in self.written.split()[1:]]

    @cached_property
    def word_set(self) -> frozenset[str]:
        """The words after the verb, each once, as ``names`` matches them."""
        return frozenset(self.words)

    @property
    def stage(self) -> str:
        """The stage a move or a mark names: the first word after its verb."""
        words = self.words
        return words[0] if words else ""

    @property
    def loop_number(self) -> int | None:
        """The loop a ``--- N`` marker line starts; none for any other line."""
        match = _LOOP_MARKER.search(self.written)
        return int(match.group(1)) if match else None

    def names(self, fidelity: FidelityGuidance) -> bool:
        """Whether this line names fidelity and its practice, by its key or, in an older validate line, its class."""
        words = self.word_set
        if fidelity.name not in words:
            return False
        practice = fidelity.practice_guidance
        return bool({practice.key, type(practice).__name__} & words)


class Loop:
    """One span of context, generation, and evaluation inside a session, read from its log: the ``--- N`` marker line
    and every line written after it until the next marker."""

    def __init__(self, number: int, entries: list[str] | None = None) -> None:
        self.number = number
        self.entries: list[str] = list(entries or [])

    def expanded_text(self) -> str:
        """Log lines for this loop, each followed by the transcript lines its chat pointer covers. A transcript range
        that an earlier line already showed is named, not repeated."""
        parts: list[str] = []
        seen: set[tuple[str, str]] = set()
        for line in self.entries:
            parts.append(line)
            chat = ChatPointer.in_log_line(line)
            if chat is None:
                continue
            transcript = chat.transcript
            key = (str(transcript.resolve()) if transcript.exists() else str(transcript), chat.lines)
            if key in seen:
                parts.append(f"    (chat {chat.id} {chat.lines} — see above)")
                continue
            seen.add(key)
            parts.append(f"--- chat {chat} ---")
            parts.extend(chat.transcript_text())
        return "\n".join(parts)


class InjectedRules:
    """The rules a hook gave the agent for the files it edited since the last log line, kept in the session folder's
    ``injected-rules.txt`` until the next line names them. The hook server notes them and the cdd server writes the
    line, so the file is how the two processes hand them over."""

    def __init__(self, log: SessionLog) -> None:
        self._log = log

    @property
    def _path(self) -> Path | None:
        """``injected-rules.txt`` beside the log, wherever the session's work folder is now; none before it has one."""
        log_path = self._log.path
        return log_path.with_name(INJECTED_RULES_FILE) if log_path is not None else None

    def note(self, rules: RulesCollection, matched_path: str) -> None:
        """Note that rules were given for the edited file at matched_path, each named with its practice and fidelity."""
        if self._path is None or not matched_path:
            return
        named = {" ".join(part for part in (rules.practice_key, rules.fidelity_name, rule.slug, matched_path) if part) for rule in rules}
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text("\n".join(sorted(named | set(self.pending))) + "\n", encoding="utf-8")

    @property
    def pending(self) -> list[str]:
        """The rules noted since the last log line, those a line handed over named left out; none when none were."""
        HANDED_LOG_LINES.written()
        return self._path.read_text(encoding="utf-8").splitlines() if self._path is not None and self._path.is_file() else []

    @property
    def text(self) -> str:
        """The pending rules as a log line writes them."""
        return " ".join(sorted(self.pending))

    def clear(self) -> None:
        """Forget the pending rules, once a log line has named them."""
        if self._path is not None:
            self._path.unlink(missing_ok=True)


# The verbs of the lines a board never reads, a tool call and a failure: 40,872 of the 41,312 lines of the logs on disk
# on 2026-12-14, none naming a fidelity, which the cdd server kept parsed, about 90 MB (card 8b800c87c21c).
_LINES_NO_BOARD_READS = frozenset({_TOOL_VERB, "error"})
# The verbs of the lines that stay with the loop they were written in when a full log's lines move to its previous file.
_LINES_OF_THEIR_LOOP = frozenset({_LOOP_VERB, _NOTE_VERB, _GRAPH_VERB})


class KeptLines:
    """The lines of one session log a board reads, parsed so far, oldest first, which only grow, and where each verb and
    each word stands among them: a verb's places worked out the first time it is asked about, every word's in one pass
    through the lines the first time any word is, and both kept up with each line appended after. A board asks every
    ticket's log for its moves and for the lines naming each fidelity on each read. A tool call's line and a failure's
    are counted, and the last line's time kept, but not the lines: main's log holds tens of thousands of them, which a
    board never reads."""

    def __init__(self) -> None:
        self._lines: list[LogLine] = []
        # How many lines the log holds, those not kept included, and the time of its last line.
        self.count = 0
        self.last_time = ""
        # For each verb asked about: how many lines were looked through, and the places of those whose verb it is.
        self._places: dict[str, tuple[int, list[int]]] = {}
        # The places of the lines holding each word after its verb, and how many lines were looked through for them.
        self._word_places: dict[str, list[int]] = {}
        self._words_looked = 0
        self._lock = threading.Lock()

    def __len__(self) -> int:
        return len(self._lines)

    def append(self, lines: Iterable[LogLine]) -> None:
        """Add lines after those kept, keeping only those a board reads, and count them all. Each line is let go of as
        soon as it is passed over, so a log of tens of thousands of lines is never held parsed whole: parsing the logs
        on disk into one list first left the process 22 MB larger once they were freed."""
        with self._lock:
            for line in lines:
                self.count += 1
                self.last_time = line.time
                if line.verb not in _LINES_NO_BOARD_READS:
                    self._lines.append(line)

    def first(self, count: int) -> list[LogLine]:
        """The first count lines."""
        return self._lines[:count]

    def places_of_verb(self, verb: str, count: int) -> list[int]:
        """The places, among the first count lines, of each line whose verb is verb, in log order."""
        with self._lock:
            looked, places = self._places.get(verb, (0, []))
            lines = self._lines
            places = places + [place for place in range(looked, len(lines)) if lines[place].verb == verb] if looked < len(lines) else places
            self._places[verb] = (len(lines), places)
        return places[:bisect.bisect_left(places, count)]

    def places_holding(self, word: str, count: int) -> list[int]:
        """The places, among the first count lines, of each line holding word after its verb, in log order."""
        with self._lock:
            self._look_through_words()
            places = self._word_places.get(word, [])
            return places[:bisect.bisect_left(places, count)]

    def _look_through_words(self) -> None:
        # A board asks for the lines naming each fidelity of a stage, so placing every word in one pass reads each
        # line's words once, where looking for each word read them once for each fidelity.
        word_places = self._word_places
        for place in range(self._words_looked, len(self._lines)):
            for word in self._lines[place].words:
                places = word_places.setdefault(word, [])
                if not places or places[-1] != place:
                    places.append(place)
        self._words_looked = len(self._lines)


class LogReading:
    """One session log as one read found it: its lines, and where a verb or a word stands among them. Lines appended
    to the log after the read are not in it, so what an answer reads from it agrees with itself."""

    def __init__(self, kept: KeptLines, count: int, lines_in_log: int = 0, last_time: str = "") -> None:
        self._kept = kept
        self._count = count
        # How many lines the log held when it was read, tool calls and failures included, and its last line's time.
        self.count = lines_in_log
        self.last_time = last_time

    @property
    def lines(self) -> list[LogLine]:
        """Every line the read found that a board reads, oldest first: no tool call's and no failure's."""
        return self._kept.first(self._count)

    @property
    def ticket_lines(self) -> list[LogLine]:
        """The lines a ticket's progress and moves are read from, oldest first: each action, move and mark, and of the
        validates of one fidelity only the latest, which alone says whether it passed."""
        lines = [line for line in self.lines if line.verb not in _LINES_OF_THEIR_LOOP]
        latest = {tuple(line.words[:2]): line for line in lines if line.verb == _VALIDATE_VERB}
        return [line for line in lines if line.verb != _VALIDATE_VERB or latest[tuple(line.words[:2])] is line]

    def places_of_verb(self, verb: str) -> list[int]:
        """Where, among ``lines``, each line recording verb is, such as each move of a ticket, in log order."""
        return self._kept.places_of_verb(verb, self._count)

    def places_holding(self, word: str) -> list[int]:
        """Where, among ``lines``, each line holding word after its verb is, such as each naming a fidelity, in log order."""
        return self._kept.places_holding(word, self._count)


# A reading of a log not there yet, which holds no line.
NO_LOG_READ = LogReading(KeptLines(), 0)


class ParsedLog:
    """One session log's lines, parsed once and kept: read again after lines were appended to it, as every tool call
    appends one, it parses only those lines. A log written anew, such as one started again once full, or one shorter
    than what was read, is read whole again. Parsing main's whole log of four megabytes again after each line held the
    board's read for a quarter of a second, and its overview, called after every call, for longer (#208)."""

    # The bytes kept from the start of the log, which tell a log appended to from one written anew whose size has
    # passed what was read.
    _START_BYTES = 256

    def __init__(self, path: Path) -> None:
        self._path = path
        self._kept = KeptLines()
        # The log's modification time and size when it was last read.
        self._status: tuple[int, int] | None = None
        # How far the log was read, in bytes: the end of its last whole line.
        self._read_to = 0
        # Whether the last line kept had no line end yet when it was read, so the next read reads it again.
        self._ends_in_part = False
        self._start = b""
        self._lock = threading.Lock()

    def read(self) -> LogReading:
        """The log as it is now, oldest line first; no line when it is not there."""
        try:
            status = self._path.stat()
        except FileNotFoundError:
            return NO_LOG_READ
        with self._lock:
            stamp = (status.st_mtime_ns, status.st_size)
            if stamp != self._status:
                self._read_since(status.st_size)
                self._status = stamp
            return LogReading(self._kept, len(self._kept), self._kept.count, self._kept.last_time)

    def _read_since(self, size: int) -> None:
        with self._path.open("rb") as log:
            start = log.read(self._START_BYTES)
            if size < self._read_to or not start.startswith(self._start) or self._ends_in_part:
                self._begin_again()
            log.seek(self._read_to)
            appended = log.read()
        self._start = start
        whole, _, part = appended.rpartition(b"\n")
        whole = whole + b"\n" if appended.count(b"\n") else b""
        self._read_to += len(whole)
        self._ends_in_part = bool(part.strip())
        # The part after the last line end may stop inside a character; it is read again whole once its line ends.
        text = whole.decode("utf-8") + part.decode("utf-8", errors="replace")
        self._kept.append(LogLine.read(line) for line in text.splitlines() if line.strip())

    def _begin_again(self) -> None:
        """Read the log from its first line again: it was written anew, or its last line was read before its end was."""
        self._kept = KeptLines()
        self._read_to = 0
        self._ends_in_part = False


class ParsedLogs:
    """Each session log this process has read, parsed and kept (*ParsedLog*): a board reads every ticket's log on each
    read, and parsing them all again took most of a second (``PARSED_LOGS``)."""

    def __init__(self) -> None:
        self._held: dict[Path, ParsedLog] = {}
        self._lock = threading.Lock()

    def read(self, log: Path | None) -> LogReading:
        """The log at log as it is now; no line when there is no log."""
        if log is None:
            return NO_LOG_READ
        with self._lock:
            parsed = self._held.get(log)
            if parsed is None:
                parsed = self._held[log] = ParsedLog(log)
        return parsed.read()

    def forget(self) -> None:
        """Let go of every log read, so the next read of each parses it whole, as a process just started does."""
        with self._lock:
            self._held = {}


PARSED_LOGS = ParsedLogs()


class HandedToolLine:
    """A tool line a call handed over: the log it goes in, the line made with the rules a hook gave since the last line,
    and the time the call made it."""

    def __init__(self, log: SessionLog, made: Callable[[str], LogLine], stamp: LogTimestamp) -> None:
        self.log = log
        self.made = made
        self.stamp = stamp


class HandedLogLines:
    """The tool lines calls hand over to be written in their session's log, written in the order handed on one thread of
    the process, those of one log waiting together in one write. Every call writes a tool line before its tool runs, and
    each file system call a line takes lets go of the interpreter and waits at least the 5 ms switch interval to have it
    back from the calls running Python beside it: the ten or so of one line cost a graph.batch a second beside six busy
    calls (card 41fa7704143d). A line written at once and a read of a log wait first for the lines handed over before
    them, so the log keeps its order. The process keeps one (``HANDED_LOG_LINES``)."""

    def __init__(self) -> None:
        self._handed: deque[HandedToolLine] = deque()
        self._unwritten = 0
        self._changed = threading.Condition()
        self._writer: threading.Thread | None = None

    def hand_over(self, line: HandedToolLine) -> None:
        """Have line written after the lines handed over before it, on the writer thread."""
        with self._changed:
            self._handed.append(line)
            self._unwritten += 1
            if self._writer is None:
                self._started()
            self._changed.notify_all()

    def written(self) -> None:
        """Wait until every line handed over so far is written; at once on the writer thread itself, which writes them."""
        if threading.current_thread() is self._writer:
            return
        with self._changed:
            if not self._unwritten:
                return
            with THREAD_WAITS.waiting():
                self._changed.wait_for(lambda: not self._unwritten)

    def _write_each(self) -> None:
        """Write the lines waiting, each log's run of them in one write, as they are handed over. Lines the disk refuses
        are told in the server's log and the next are written; any other failure ends the thread, which hands what is
        left to a writer started in its place."""
        try:
            while True:
                with self._changed:
                    self._changed.wait_for(lambda: bool(self._handed))
                    run = self._run_of_one_log()
                try:
                    run[0].log.record_handed(run)
                except OSError:
                    logger.exception("session log lines could not be written")
                finally:
                    with self._changed:
                        self._unwritten -= len(run)
                        self._changed.notify_all()
        finally:
            with self._changed:
                self._writer = None
                if self._handed:
                    self._started()

    def _run_of_one_log(self) -> list[HandedToolLine]:
        """The lines waiting first, as long as they go in one log."""
        run = [self._handed.popleft()]
        while self._handed and self._handed[0].log is run[0].log:
            run.append(self._handed.popleft())
        return run

    def _started(self) -> None:
        self._writer = threading.Thread(target=self._write_each, name="session log lines", daemon=True)
        self._writer.start()


HANDED_LOG_LINES = HandedLogLines()
atexit.register(HANDED_LOG_LINES.written)


class SessionLog:
    """The log of one session: ``session.log``, one timestamped line per action, tool call, note, and loop marker, each
    ending with a pointer to the chat that caused it, and ``session.err``, the full trace of each failure a log line
    points at. A session without a folder has a log that writes nothing. A session is one object for every call made
    in it, from any chat, so a chat writes its lines through ``by(chat)``, which points each of them at that chat."""

    def __init__(self, session: Session) -> None:
        self._session = session
        # The rules a hook gave the agent since the last line, which the next line names. The file it keeps them in is
        # shared with the hook server, so it is read on each ask.
        self.injected_rules = InjectedRules(self)
        # The answer the session was giving when session.log was last read, the file read, and that read: one board
        # answer asks a ticket's log for its progress, its moves, its marks, and its last activity.
        self._held_reading: tuple[int, Path | None, LogReading] | None = None

    @property
    def session(self) -> Session:
        return self._session

    @property
    def path(self) -> Path | None:
        """The session's session.log; none before the session has a folder."""
        folder = self._session.work_folder
        return folder / LOG_FILE if folder is not None else None

    @property
    def error_path(self) -> Path | None:
        """The session's session.err, which keeps the full trace of each failure that session.log points at."""
        folder = self._session.work_folder
        return folder / SESSION_ERROR_FILE if folder is not None else None

    @property
    def entries(self) -> list[LogLine]:
        """Every line of session.log, oldest first, parsed for this ask and kept by nothing; none before anything is
        logged. A board reads ``reading``, which keeps only the lines it reads (card 8b800c87c21c)."""
        HANDED_LOG_LINES.written()
        path = self.path
        try:
            text = path.read_text(encoding="utf-8", errors="replace") if path is not None else ""
        except FileNotFoundError:
            return []
        return [LogLine.read(line) for line in text.splitlines() if line.strip()]

    @property
    def reading(self) -> LogReading:
        """session.log as read for the answer the session is giving, its lines and where each verb and word stands among
        them: read once for each answer and again after this process writes a line, parsing only the lines appended
        since the log was last read; a session that gives no answer reads it every time."""
        HANDED_LOG_LINES.written()
        answer = self._session.answer
        path = self.path
        held = self._held_reading
        if answer is not None and held is not None and held[0] == answer and held[1] == path:
            return held[2]
        read = PARSED_LOGS.read(path)
        if answer is not None:
            self._held_reading = (answer, path, read)
        return read

    def latest(self, *verbs: str, stage: str = "") -> LogLine | None:
        """The latest line recording one of verbs, such as a ticket's latest move; with stage, the latest of them that
        names stage. None when the log has no such line. Read from the lines a board reads (``reading``), so never a tool
        call's or a failure's."""
        return next((entry for entry in reversed(self.reading.lines) if entry.verb in verbs and entry.stage == (stage or entry.stage)), None)


    @property
    def _is_writable(self) -> bool:
        """Whether the checkout the session works in is still there: a ticket's worktree can be removed while the cdd
        server still holds its session, and a log line making its folder again would stand where the next worktree of
        that name must be added."""
        folder = self._session.work_folder
        if folder is None:
            return False
        checkout = next((parent.parent for parent in folder.parents if parent.name == SESSIONS_FOLDER), folder.parent)
        return checkout.is_dir()

    def record(self, line: LogLine) -> None:
        """Append line to session.log, after the lines calls handed over before it, stamped with the time it was written;
        nothing once the session's checkout is gone."""
        HANDED_LOG_LINES.written()
        if not self._is_writable:
            return
        # A project's main session has no folder until something is written in it.
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._roll_when_full()
        self._append(line.written)

    def record_handed(self, handed: list[HandedToolLine]) -> None:
        """Append the tool lines handed, in one write: the first names the rules a hook gave since the last line, which
        are then forgotten; nothing once the session's checkout is gone."""
        if not self._is_writable:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._roll_when_full()
        rules = self.injected_rules.text
        self._append_all([(line.made(rules if index == 0 else "").written, line.stamp) for index, line in enumerate(handed)])
        if rules:
            self.injected_rules.clear()

    def _append(self, line: str) -> None:
        self._append_all([(line, LogTimestamp.now())])

    def _append_all(self, lines: list[tuple[str, LogTimestamp | str]]) -> None:
        """Append each line, stamped with its time, in one write."""
        self._held_reading = None
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write("".join(f"{stamp} {line}\n" for line, stamp in lines))

    def _roll_when_full(self) -> None:
        """Move a full session.log's lines to session.log.1 and start the new one with the lines its ticket's progress
        and moves are read from, each with its own time, since a board reads session.log alone and the next roll replaces
        session.log.1; then in the loop it was in, so loops number on and that loop's next lines are read with it."""
        capped = CappedLogFile(self.path)
        if not capped.is_full:
            return
        loop = self.last_loop_number
        ticket_lines = PARSED_LOGS.read(self.path).ticket_lines
        if not capped.roll_when_full():
            return
        self._append_all([(line.written, line.time) for line in ticket_lines])
        if loop:
            self._append(f"--- {loop} continued from {capped.previous.name}")

    def by(self, chat: ChatPointer | None) -> ChatLog:
        """The lines chat writes in this log, each pointing at it; ``no-chat`` when no chat is known, such as for work
        run in process."""
        return ChatLog(self, chat)

    def append_trace(self, failure: BaseException, tool: str) -> int:
        """Append failure's trace to session.err; the line its header is on, 0 once the session's checkout is gone."""
        if not self._is_writable:
            return 0
        err = self.error_path
        err.parent.mkdir(parents=True, exist_ok=True)
        CappedLogFile(err).roll_when_full()
        line_number = len(err.read_text(encoding="utf-8").splitlines()) + 1 if err.is_file() else 1
        trace = "".join(traceback.format_exception(type(failure), failure, failure.__traceback__))
        header = f"{LogTimestamp.now()} {tool} {type(failure).__name__}: {failure}".strip()
        with err.open("a", encoding="utf-8") as handle:
            handle.write(f"{header}\n{trace}")
            if not trace.endswith("\n"):
                handle.write("\n")
        return line_number

    @property
    def last_loop_number(self) -> int:
        """The highest ``--- N`` marker in session.log; 0 before a loop is marked."""
        return max((number for number in self._loop_numbers() if number is not None), default=0)

    def _loop_numbers(self) -> list[int | None]:
        return [entry.loop_number for entry in self.entries]

    def seed_first_loop(self) -> None:
        """Start a new session's log with ``--- 1`` before any action."""
        if self.path is not None and self.last_loop_number < 1:
            self.record(LogLine(_LOOP_VERB, subject="1"))

    def loop_at(self, number: int) -> Loop:
        """Loop number with its lines read from session.log; no lines when the log has not marked it."""
        return Loop(number, self._lines_of_loop(number))

    def _lines_of_loop(self, number: int) -> list[str]:
        entries = self.entries
        numbers = [entry.loop_number for entry in entries]
        if number not in numbers:
            return []
        start = numbers.index(number)
        end = next((index for index in range(start + 1, len(entries)) if numbers[index] not in (None, number)), len(entries))
        return [entry.text for entry in entries[start:end]]

    @property
    def latest_loop_with_entries(self) -> int:
        """The highest marked loop that has lines; 0 when none has."""
        return next((number for number in range(self.last_loop_number, 0, -1) if self._lines_of_loop(number)), 0)

    def read_loop(self, number: int | None = None) -> str:
        """Loop number, the latest with lines when none is named, with each line's chat transcript put under it."""
        loop_number = self.latest_loop_with_entries if number is None else number
        if loop_number < 1:
            raise LoopNotFoundError("no loops in session.log; run mark-loop first", number, self.last_loop_number)
        opened = self.loop_at(loop_number)
        if not opened.entries:
            raise LoopNotFoundError(f"loop {loop_number} not found (missing --- {loop_number} in session.log?)", loop_number, self.last_loop_number)
        return f"# Loop {loop_number} ({self._session.name})\n\n" + opened.expanded_text()

    def loop_to_note(self, loop: int | None) -> int:
        """The loop a note goes in: loop, which the log must have marked, else the latest with lines, else the latest."""
        if loop is not None:
            if loop < 1 or self.last_loop_number < loop:
                raise LoopNotFoundError(f"loop {loop} not found in session.log (no --- {loop} marker)", loop, self.last_loop_number)
            return loop
        chosen = self.latest_loop_with_entries or self.last_loop_number
        if chosen < 1:
            raise LoopNotFoundError("no loop in session.log; run mark-loop first", loop, self.last_loop_number)
        return chosen

    def instructions(self) -> str:
        """How an agent keeps this log: what every line points at, how loops are marked and read, and where the
        session's files go."""
        guide = _INSTRUCTIONS_FILE.read_text(encoding="utf-8").strip()
        return f"{guide}\n\nLog file: {self.path or LOG_FILE}. Errors: {self.error_path or SESSION_ERROR_FILE}."


class ChatLog:
    """The lines one chat writes in a session's log: each action, tool call, note, failure, and loop marker of a call
    from that chat, each ending with its pointer, so ``session.read_loop`` can put that chat's words back under the
    line. One session serves calls from many chats at once, so the chat is held here, by what one call writes, and
    never on the session."""

    def __init__(self, log: SessionLog, chat: ChatPointer | None) -> None:
        self._log = log
        self._chat = chat or NO_CHAT

    @property
    def chat(self) -> ChatPointer:
        return self._chat

    def _record(self, line: LogLine) -> None:
        """Write line, which this chat's operation made, and forget the rules a hook gave since the last line."""
        self._log.record(line)
        self._log.injected_rules.clear()

    def validation(self, worked: FidelitySessionOutput, violations: list[str]) -> None:
        """Log a validate of the fidelity worked, as its practice and its name, with each violation's synopsis; no
        violations is a validate that passed. A validate line names its practice by its class (`CleanEngineering`), as
        every validate line has, where an action line names it by its folder."""
        self._record(LogLine(_VALIDATE_VERB, practices=[type(worked.practice.guidance).__name__], fidelities=[worked.fidelity.name], detail=" ".join(violations), chat=self._chat))

    def action(self, action: str, paths: list[Path], worked: list[FidelitySessionOutput] | None = None) -> None:
        """Log action with the paths it worked on and, for each fidelity it worked at, its practice, its name, and the
        format it worked in."""
        worked_on = list(worked or [])
        self._record(LogLine(
            action,
            paths=paths,
            practices=[entry.practice.name for entry in worked_on],
            fidelities=[entry.fidelity.name for entry in worked_on],
            formats=[entry.fidelity.format for entry in worked_on if entry.fidelity.format],
            rules=self._log.injected_rules.text,
            chat=self._chat,
        ))

    def guidance_action(self, action: str, worked: list[FidelitySessionOutput]) -> None:
        """Log a guidance action on the fidelities worked, with the session's workpath and each one's practice's folder
        as the paths it worked on."""
        workpath = self._log.session.workpath
        work = [Path(workpath).resolve()] if workpath is not None else []
        folders = [entry.practice.folder for entry in worked]
        self.action(action, list(dict.fromkeys([*work, *folders])), worked)

    def tool(self, tool_name: str, paths: list[str] | None = None) -> None:
        """Append a ``tool ...`` line for a tool call, with the paths its arguments name (``ToolCall.named_paths``)."""
        name = (tool_name or "").strip()
        if self._log.path is None or not name:
            return
        # A tool line names its chat only when one is known; most tool calls come from a chat the server can name.
        chat = None if self._chat.is_missing else self._chat
        named = [Path(path) for path in paths or []]
        # Handed over, so the call's thread makes none of the file system calls the line takes (HandedLogLines).
        HANDED_LOG_LINES.hand_over(HandedToolLine(self._log, lambda rules: LogLine(_TOOL_VERB, subject=name, paths=named, rules=rules, chat=chat), LogTimestamp.now()))

    def graph_rebuilt(self, rebuilt: GraphRebuilt) -> None:
        """Log that the session's graph was rebuilt whole from the working copy, and why, so a rebuild is never silent."""
        self.graph_event(f"rebuilt the whole graph: {rebuilt.reason}")

    def graph_event(self, what: str) -> None:
        """Log what happened to the session's graph that is neither a failure nor asked for by a call, such as a warm
        the server's stop cut off, as a ``graph ...`` line."""
        self._record(LogLine(_GRAPH_VERB, subject=what, chat=self._chat))

    def note(self, message: str, paths: list[Path] | None = None) -> None:
        """Record a correction or decision in the current loop."""
        text = (message or "").strip()
        if not text:
            return
        self._log.record(LogLine(_NOTE_VERB, subject=text, paths=paths or [], chat=self._chat))

    def append_note(self, note: str, loop: int | None = None, paths: list[str] | None = None) -> str:
        """Append note to loop, the latest with lines when none is named, with the paths it names."""
        text = (note or "").strip()
        if not text:
            return "nothing appended: the note is empty"
        loop_number = self._log.loop_to_note(loop)
        body = text if text.lower().startswith(f"loop {loop_number}") else f"loop {loop_number}: {text}"
        self.note(body, [Path(item) for item in (paths or []) if str(item).strip()] or None)
        return f"appended note to {self._log.path or LOG_FILE} (loop {loop_number})"

    def failure(self, failure: BaseException, *, tool: str = "") -> None:
        """Append the full trace of failure to session.err and a line pointing at it to session.log; nothing for a
        session without a folder, whose log writes nothing."""
        line_number = self._log.append_trace(failure, tool)
        named = [tool.strip()] if tool.strip() else []
        self._log.record(LogLine("error", subject=" ".join([*named, str(self._log.error_path), str(line_number)]), chat=self._chat))

    def next_loop(self) -> Loop:
        """Mark the next loop, one past the highest marked, pointing at this chat."""
        number = self._log.last_loop_number + 1
        self._log.record(LogLine(_LOOP_VERB, subject=str(number), chat=self._chat))
        return self._log.loop_at(number)
