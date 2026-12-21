"""Specs for the session log reading a loop back with the chat each line came from."""
import json
import shutil
import sys
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import contain, equal, expect
from mamba import after, before, description, context, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.mcp.mcp_server import ProjectToolsets
from space.session.session import Session
from harness.process.capped_log_file import LOG_SIZE_LIMIT_BYTES, CappedLogFile
from harness.agent_tools.chat_pointer import ChatPointer
from harness.process.log_timestamp import LogTimestamp
from harness.graph.graph_rebuilt import GraphRebuilt
from harness.graph.rules_code import RULES_OF_PRACTICES
from space.session.session_log import LogLine, ParsedLog
from space.session.sessions import SERVED_SESSIONS, Sessions
from space.session.spec_support.throwaway_project import ExampleHome
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# The size the log of a size-limit example rolls at: what rolls is the same at any size.
SMALL_LOG_LIMIT_BYTES = 4 * 1024

# The first practices a process makes read and parse their guidance for every later one; made once here, before any
# example, so no example pays for that first read.
PRACTICE_CATALOGUE.create_all()


def _call_from(repo: Path, chat: str, project: Path | None) -> ToolCall:
    """A call from chat, naming its transcript in repo, so the call never searches the Claude projects folder for it."""
    return ToolCall.sent({"conversation_id": chat, "transcript_path": str(repo / f"{chat}.jsonl")}, project)


def _append_as_another_process(log: Path) -> None:
    """A validate line written to log by another process, such as a hook, while this one gives an answer."""
    log.write_text(log.read_text(encoding="utf-8") + "2026-12-07T10:00:00Z validate second no-chat\n", encoding="utf-8")


# (E) Record Session Log
with description("a session loop"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.home = ExampleHome()

    with after.each:
        home = getattr(self, "home", None)
        if home is not None:
            home.close()
        self.made.remove()

    with context("whose log line points at a chat"):
        with it("should place the transcript text under that line"):
            repo = Path(SPEC_FOLDERS.made())
            work = repo / "work"
            work.mkdir()
            transcript = work / "chat.jsonl"
            transcript.write_text(
                json.dumps({"role": "user", "message": {"content": [{"type": "text", "text": "question"}]}}),
                encoding="utf-8",
            )
            Sessions(repo).switch("alpha", work, create=True)
            session = Sessions(repo).current()
            session.log.record(LogLine("---", subject="1"))
            chat_id = "b4c2a422-7199-47ce-9656-c0429af8adb8"
            session.log.record(LogLine("sketch", paths=[work / "a.py"], chat=ChatPointer(chat_id, transcript, "1")))
            expanded = session.log.loop_at(1).expanded_text()
            expect("question" in expanded and "sketch" in expanded).to(equal(True))

    # A worktree removed while the cdd server still holds its session, as a reset of a ticket's sessions removes it: a
    # folder made again under the worktree's name would stop the next ticket.activate from adding the worktree there.
    with context("whose ticket's worktree was removed"):
        with before.each:
            repo = Path(SPEC_FOLDERS.made())
            Sessions(repo).switch("alpha", repo, create=True)
            self.session = Sessions(repo).current()
            self.worktree = Path(SPEC_FOLDERS.made()) / "cdd-alpha"
            self.session.work_folder = self.worktree / ".sessions" / "alpha"
            self.session.log.record(LogLine("move", subject="alpha Discovery"))

        with it("should write nothing, leaving no folder where the worktree was"):
            expect(self.worktree.exists()).to(equal(False))

    with context("whose graph a chat's call opened again"):
        with it("should keep a graph line naming the reason and the chat"):
            repo = Path(SPEC_FOLDERS.made())
            transcript = repo / "chat.jsonl"
            transcript.write_text("{}\n", encoding="utf-8")
            call = ToolCall.sent({"conversation_id": "chat-g", "transcript_path": str(transcript)}, repo)
            call.session.log.by(call.request.chat).graph_rebuilt(GraphRebuilt("the saved graph is in shape 7, not 8"))
            expect(call.session.log.path.read_text(encoding="utf-8")).to(
                contain(f"graph opened the graph again: the saved graph is in shape 7, not 8 chat-g {transcript} 1")
            )

    with context("marked by a tool call a chat sent"):
        with it("should point its next loop marker at that chat"):
            repo = Path(SPEC_FOLDERS.made())
            transcript = repo / "chat.jsonl"
            transcript.write_text("{}\n", encoding="utf-8")
            call = ToolCall.sent({"conversation_id": "chat-b", "transcript_path": str(transcript)}, repo)
            call.session.log.by(call.request.chat).next_loop()
            expect(call.session.log.path.read_text(encoding="utf-8")).to(contain(f"--- 1 chat-b {transcript} 1"))

    # One board answer asks each ticket's log for its progress, moves, marks, and last activity.
    with context("read while its sessions give an answer"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            (self.repo / ".git").mkdir()
            sessions = Sessions(self.repo)
            sessions.switch("alpha", self.repo, create=True)
            self.session = sessions.current()
            self.answers = sessions.answers
            self.answers.begin()
            self.session.log.record(LogLine("generate", subject="first"))
            self.session.log.reading.lines

        with after.each:
            shutil.rmtree(self.repo, ignore_errors=True)

        with it("should read the lines the answer first read, once for it"):
            _append_as_another_process(self.session.log.path)
            expect([entry.verb for entry in self.session.log.reading.lines][-1]).to(equal("generate"))

        with it("should read what another process appended in the next answer"):
            _append_as_another_process(self.session.log.path)
            self.answers.begin()
            expect([entry.verb for entry in self.session.log.reading.lines][-1]).to(equal("validate"))

        with it("should read a line it wrote itself in the same answer"):
            self.session.log.record(LogLine("render", subject="third"))
            expect([entry.verb for entry in self.session.log.reading.lines][-1]).to(equal("render"))

    with context("read by two calls from two chats"):
        with it("should be one session object, which holds no chat of either"):
            repo = Path(SPEC_FOLDERS.made())
            (repo / ".git").mkdir()
            Sessions(repo).switch("alpha", repo, create=True, call=ToolCall.sent({"conversation_id": "chat-2"}, repo))
            first = ToolCall.sent({"conversation_id": "chat-1"}, repo).session_named(".sessions/alpha/session.json")
            second = ToolCall.sent({"conversation_id": "chat-2"}, repo).session
            expect(first is second).to(equal(True))

    # One Session per folder holds only when every name of one checkout reaches one Sessions, as one Repo does.
    with context("read by a call that names a folder inside the checkout"):
        # Both chats open the session once, and every example reads what the calls after them were answered.
        with before.all:
            self.naming_home = ExampleHome()
            self.repo = Path(SPEC_FOLDERS.made()).resolve()
            (self.repo / ".git").mkdir()
            (self.repo / "docs").mkdir()
            for chat in ("chat-1", "chat-2"):
                Sessions.of_project(self.repo).switch("alpha", self.repo, call=_call_from(self.repo, chat, self.repo), create=True)
            self.session = _call_from(self.repo, "chat-1", self.repo).session
            self.inside = _call_from(self.repo, "chat-2", self.repo / "docs").session
            self.named = _call_from(self.repo, "chat-3", None).session_named(str(self.repo / ".sessions" / "alpha" / "session.json"))
            self.sessions_inside = Sessions.of_project(self.repo / "docs")
            self.sessions_at_top = Sessions.of_project(self.repo)

        # The process lets go of the checkout's sessions, so a run of many examples does not keep each one's.
        with after.all:
            SERVED_SESSIONS.forget_under(self.repo)
            shutil.rmtree(self.repo, ignore_errors=True)
            self.naming_home.close()

        with it("should be the session object a call naming the checkout's top reads"):
            expect(self.inside is self.session).to(equal(True))

        with it("should be the session object a board command naming its session.json with no project reads"):
            expect(self.named is self.session).to(equal(True))

        with it("should be held by one sessions object for the checkout"):
            expect(self.sessions_inside is self.sessions_at_top).to(equal(True))

    with context("whose practice a call reaches"):
        # The guidance's rule files and git's versions of them are listed once for the process, as the server lists them
        # before anyone waits on a graph, so the session's first graph does not wait on git.
        with before.all:
            RULES_OF_PRACTICES.read_ahead()

        with it("should be the practice's own session, the one the call opened"):
            repo = Path(SPEC_FOLDERS.made())
            (repo / ".git").mkdir()
            Sessions(repo).switch("alpha", repo, create=True)
            call = ToolCall.sent({"conversation_id": "chat-v"}, repo)
            expect(call.session.practices["stories"].session is call.session).to(equal(True))

    # A session tool names its session by its session.json, so the session it acts on is found from that argument,
    # not from the session open in the project; the chat that sent the call is still the one its lines point at.
    with context("marked through the session tool a chat calls with the session named"):
        # The server marks the loop once, and every example reads what that one call answered and wrote.
        with before.all:
            self.marking_home = ExampleHome()
            self.repo = Path(SPEC_FOLDERS.made())
            (self.repo / ".git").mkdir()
            Sessions(self.repo).switch("alpha", self.repo, create=True)
            Sessions(self.repo).switch("main")
            self.transcript = self.repo / "chat.jsonl"
            self.transcript.write_text("{}\n", encoding="utf-8")
            chat = {"conversation_id": "chat-m", "transcript_path": str(self.transcript), "transcript_lines": "3"}
            self.server = ProjectToolsets(project=self.repo)
            self.server.start((ToolsetReference.of(Session), ToolsetReference.of(Sessions)))
            call = ToolCall.sent({"session": ".sessions/alpha/session.json", **chat}, self.repo, ToolRequest(tool="session.mark_loop"))
            self.number = self.server.answer("session.mark_loop", call)
            self.log = (self.repo / ".sessions" / "alpha" / "session.log").read_text(encoding="utf-8")

        with after.all:
            self.marking_home.close()
            shutil.rmtree(self.repo, ignore_errors=True)

        with it("should answer the number of the loop it marked"):
            expect(self.number).to(equal("2"))

        with it("should point the loop marker at the chat that called it"):
            expect(self.log).to(contain(f"--- 2 chat-m {self.transcript} 3"))

    # A session's log is written on every tool call; capped, it cannot grow until it fills the disk.
    with context("whose log reached its size limit"):
        with before.each:
            # A log a few kilobytes long rolls as a full-size one does, without writing two 4 MB lines for each example.
            self.small_limit = patch.object(CappedLogFile.__init__, "__defaults__", (SMALL_LOG_LIMIT_BYTES,))
            self.small_limit.start()
            repo = Path(SPEC_FOLDERS.made())
            Sessions(repo).switch("alpha", repo, create=True)
            self.session = Sessions(repo).current()
            self.session.log.record(LogLine("---", subject="3", chat=ChatPointer("chat-a")))
            self.session.log.record(LogLine("generate", practices=["stories"], fidelities=["scenarios"]))
            self.session.log.record(LogLine("validate", practices=["Stories"], fidelities=["scenarios"], detail="graph-rule broken"))
            self.session.log.record(LogLine("validate", practices=["Stories"], fidelities=["scenarios"], detail="passed"))
            self.session.log.record(LogLine("moved-into", subject="Hardening"))
            self.session.log.record(LogLine("tool", subject="x" * SMALL_LOG_LIMIT_BYTES))
            self.session.log.record(LogLine("tool", subject="board.show"))
            self.folder = repo / ".sessions" / "alpha"

        with after.each:
            self.small_limit.stop()

        with it("should keep the earlier lines in session.log.1"):
            expect((self.folder / "session.log.1").read_text(encoding="utf-8")).to(contain("--- 3 chat-a"))

        # A board reads a ticket's progress and moves from session.log alone.
        with it("should start the new session.log with the work and moves a board reads, each with its latest validate"):
            expect([line.written for line in self.session.log.reading.lines if line.verb != "---"]).to(equal(
                ["generate stories scenarios", "validate Stories scenarios passed", "moved-into Hardening"]))

        with it("should keep the work and moves when the new session.log is full in its turn"):
            self.session.log.record(LogLine("tool", subject="x" * SMALL_LOG_LIMIT_BYTES))
            self.session.log.record(LogLine("tool", subject="board.show"))
            expect([line.verb for line in self.session.log.reading.lines if line.verb != "---"]).to(equal(["generate", "validate", "moved-into"]))

        with it("should start the new session.log in the loop it was in"):
            expect(self.session.log.loop_at(3).entries[-1]).to(contain("tool board.show"))

        with it("should number the next loop on from it"):
            expect(self.session.log.by(None).next_loop().number).to(equal(4))

    with context("whose error file reached its size limit"):
        with before.each:
            repo = Path(SPEC_FOLDERS.made())
            Sessions(repo).switch("alpha", repo, create=True)
            self.session = Sessions(repo).current()
            self.folder = repo / ".sessions" / "alpha"
            (self.folder / "session.err").write_text("x" * LOG_SIZE_LIMIT_BYTES, encoding="utf-8")
            self.session.log.by(None).failure(RuntimeError("the call failed"), tool="board.show")

        with it("should keep the earlier traces in session.err.1"):
            expect((self.folder / "session.err.1").stat().st_size).to(equal(LOG_SIZE_LIMIT_BYTES))

        with it("should point the error line at the first line of the new session.err"):
            expect(self.session.log.entries[-1].text).to(contain(f"{self.folder / 'session.err'} 1 "))

    with context("noted through the session tool a chat calls with the session named"):
        with it("should point the note at the chat that called it"):
            repo = Path(SPEC_FOLDERS.made())
            (repo / ".git").mkdir()
            Sessions(repo).switch("alpha", repo, create=True)
            transcript = repo / "chat.jsonl"
            transcript.write_text("{}\n", encoding="utf-8")
            chat = {"conversation_id": "chat-n", "transcript_path": str(transcript), "transcript_lines": "4"}
            server = ProjectToolsets(project=repo)
            server.start((ToolsetReference.of(Session), ToolsetReference.of(Sessions)))
            server.answer("session.append_log", ToolCall.sent({"session": ".sessions/alpha/session.json", "note": "fixed", **chat}, repo, ToolRequest(tool="session.append_log")))
            log = (repo / ".sessions" / "alpha" / "session.log").read_text(encoding="utf-8")
            expect(log).to(contain(f"note loop 1: fixed chat-n {transcript} 4"))


# Every call writes a tool line before its tool runs. Each file system call lets go of the interpreter and waits at least
# the 5 ms switch interval to have it back from the calls running Python beside it, so the ten or so a line takes cost a
# graph.batch a second beside six busy calls on server 19336 (card 41fa7704143d): the call only hands its line over.
with description("a tool line a call logs"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        repo = Path(SPEC_FOLDERS.made())
        Sessions(repo).switch("alpha", repo, create=True)
        self.session = Sessions(repo).current()
        self.session.log.entries
        self.opened_on: list[int] = []
        real_open = Path.open

        def open_noted(path: Path, *args, **kwargs):
            if path.name in ("session.log", "injected-rules.txt"):
                self.opened_on.append(threading.get_ident())
            return real_open(path, *args, **kwargs)

        self.noted = patch.object(Path, "open", open_noted)
        self.noted.start()

    with after.each:
        self.noted.stop()
        self.made.remove()

    with it("should open no file of the log on the call's thread"):
        self.session.log.by(None).tool("graph.batch", ["a.md"])
        expect(threading.get_ident() in self.opened_on).to(equal(False))

    with it("should be read back once the log is read"):
        self.session.log.by(None).tool("graph.batch", ["a.md"])
        expect(self.session.log.entries[-1].text).to(contain("tool graph.batch"))

    with it("should stand before a line written after it"):
        self.session.log.by(None).tool("graph.batch", ["a.md"])
        self.session.log.record(LogLine("note", subject="after"))
        expect([entry.verb for entry in self.session.log.entries[-2:]]).to(equal(["tool", "note"]))

    with it("should name the rules a hook gave since the last line"):
        self.session.log.injected_rules.note(self.session.practices["bdd"].guidance.fidelities["development"].rules, "a.md")
        self.session.log.by(None).tool("graph.batch", ["a.md"])
        expect(self.session.log.entries[-1].text).to(contain("bdd development hierarchy-preservation a.md"))

    with it("should leave no rule for the next line to name"):
        self.session.log.injected_rules.note(self.session.practices["bdd"].guidance.fidelities["development"].rules, "a.md")
        self.session.log.by(None).tool("graph.batch", ["a.md"])
        expect(self.session.log.injected_rules.pending).to(equal([]))


with description("a log timestamp"):
    with context("of a moment in another time zone"):
        with it("should write the moment in UTC to the second, as session logs do"):
            moment = datetime(2026, 11, 7, 18, 30, 5, 900, tzinfo=timezone(timedelta(hours=1)))
            expect(str(LogTimestamp(moment))).to(equal("2026-11-07T17:30:05Z"))

    with context("read back from the text a log wrote"):
        with it("should be the same moment"):
            expect(LogTimestamp.read("2026-11-07T17:30:05Z").moment).to(equal(datetime(2026, 11, 7, 17, 30, 5, tzinfo=timezone.utc)))

    with context("made for now"):
        with it("should be the current moment"):
            before_now = datetime.now(timezone.utc).replace(microsecond=0)
            expect(LogTimestamp.now().moment >= before_now).to(equal(True))


# (E) Record Session Log
with description("a hook log"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.home = ExampleHome()

    with after.each:
        home = getattr(self, "home", None)
        if home is not None:
            home.close()
        self.made.remove()

    with context("of a session that two hooks append to"):
        with before.each:
            repo = Path(SPEC_FOLDERS.made())
            (repo / ".git").mkdir()
            Sessions(repo).switch("alpha", repo, create=True)
            session = Sessions(repo).current()
            session.folder.hook_log("prompt-log.txt").append("== entry under its own stamped header")
            session.folder.hook_log("prompt-log.txt").stamped("dispatch line")
            self.text = (repo / ".sessions" / "alpha" / "logs" / "prompt-log.txt").read_text(encoding="utf-8")

        with it("should keep an entry as it was given"):
            expect(self.text.splitlines()[0]).to(equal("== entry under its own stamped header"))

        with it("should stamp a line with the time it was written"):
            expect(self.text.splitlines()[1]).to(contain("Z dispatch line"))

    with context("that reached its size limit"):
        with before.each:
            repo = Path(SPEC_FOLDERS.made())
            (repo / ".git").mkdir()
            Sessions(repo).switch("alpha", repo, create=True)
            logs = repo / ".sessions" / "alpha" / "logs"
            logs.mkdir(parents=True)
            (logs / "dispatch.debug").write_text("x" * LOG_SIZE_LIMIT_BYTES, encoding="utf-8")
            Sessions(repo).current().folder.hook_log("dispatch.debug").stamped("dispatch line")
            self.logs = logs

        with it("should start a new log with the next line"):
            expect((self.logs / "dispatch.debug").read_text(encoding="utf-8")).to(contain("Z dispatch line"))

        with it("should keep the earlier entries in the previous file"):
            expect((self.logs / "dispatch.debug.1").stat().st_size).to(equal(LOG_SIZE_LIMIT_BYTES))


# (E) Record Session Log
with description("a session a chat switches to"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made())
        (self.repo / ".git").mkdir()

    with after.each:
        home = getattr(self, "home", None)
        if home is not None:
            home.close()
        self.made.remove()

    with context("with no primary area of change yet"):
        with before.each:
            self.answer = Sessions(self.repo).switch("alpha", self.repo, create=True)

        with it("should tell the chat to set up its three areas with session.set_up_areas before generating anything"):
            expect(self.answer).to(contain("session.set_up_areas", "Before generating anything"))

        with it("should tell the chat to read the repository's graph and work the areas out from its links"):
            expect(self.answer).to(contain("repository's graph", "session.work_out_areas"))

        with it("should tell the chat to confirm the areas with the person"):
            expect(self.answer).to(contain("confirm all three with the person"))

        with it("should tell the chat to add new work to the models already there, never a new, empty one"):
            expect(self.answer).to(contain("never to a new, empty one"))

    with context("whose primary area of change is set"):
        with it("should not ask about its areas"):
            Sessions(self.repo).switch("alpha", self.repo, create=True)
            session = Sessions(self.repo).current()
            session.record.update(lambda fields: setattr(fields, "filter", {"primary_area_of_change": {"stories": ["sell-books"]}}), "filter")
            answer = Sessions(self.repo).switch("alpha", self.repo, create=True)
            expect("session.set_up_areas" in answer).to(equal(False))

    with context("that is main"):
        with it("should not ask about its areas"):
            answer = Sessions(self.repo).switch("main")
            expect("session.set_up_areas" in answer).to(equal(False))


with description("a log line"):
    with it("should write its verb, subject, paths, practices, fidelities, formats, detail and chat in that order"):
        line = LogLine("generate", paths=["src/a.py", "src/b.py"], practices=["stories"], fidelities=["scenarios"], formats=["markdown"], chat=ChatPointer("chat-a"))
        expect(line.written).to(equal("generate src/a.py, src/b.py stories scenarios markdown chat-a"))

    with it("should read its time, verb and words back from the line the log holds"):
        read = LogLine.read("2026-10-31T01:00:01Z validate stories scenarios graph-rule map.md:12 no-chat")
        expect([read.time, read.verb, read.words[:2]]).to(equal(["2026-10-31T01:00:01Z", "validate", ["stories", "scenarios"]]))

    # Older logs named a validated practice by its class, which a ticket still reads its progress from.
    with it("should name a fidelity an older validate line names by its practice's class"):
        class Stories:
            key = "stories"

        fidelity = type("Fidelity", (), {"name": "story_map", "practice_guidance": Stories()})()
        expect(LogLine.read("2026-10-31T01:00:01Z validate Stories story_map no-chat").names(fidelity)).to(equal(True))

    # A board read asks every line of a ticket's log whether it names each of some 200 fidelities: seen 2026-12-07,
    # board.show spent 3 of its 5 s writing each line out again for every fidelity it was asked about.
    with context("asked whether it names one fidelity after another"):
        with before.each:
            class Stories:
                key = "stories"

            self.fidelity = lambda name: type("Fidelity", (), {"name": name, "practice_guidance": Stories()})()
            self.line = LogLine("validate", subject="stories scenarios no-chat")
            self.writes = []
            written = LogLine.written
            self.patched = patch.object(LogLine, "written", property(lambda line: self.writes.append(line) or written.fget(line)))
            self.patched.start()

        with after.each:
            self.patched.stop()

        with it("should read its words once"):
            for name in ("story_map", "scenarios", "acceptance_tests"):
                self.line.names(self.fidelity(name))
            expect(len(self.writes)).to(equal(1))

        with it("should read them again once a part of it is set again"):
            self.line.names(self.fidelity("story_map"))
            self.line.subject = "stories story_map no-chat"
            expect(self.line.names(self.fidelity("story_map"))).to(equal(True))


def _write_log(path: Path, *lines: str) -> None:
    """path holding lines, each ended as a log ends it."""
    path.write_bytes("".join(f"{line}\n" for line in lines).encode("utf-8"))


def _append_to_log(path: Path, text: str) -> None:
    """text appended to the log at path, as another process appends a line."""
    path.write_bytes(path.read_bytes() + text.encode("utf-8"))


# Reported 2026-12-12 (#208): board.overview held a server thread for 10 to 28 seconds. Every tool call appends a line
# to main's log of four megabytes, and each board read parsed the whole log again.
with description("a session log read again"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made())
        self.path = self.folder / "session.log"
        self.parsed = ParsedLog(self.path)
        _write_log(self.path, "2026-12-12T00:00:01Z --- 1 no-chat", "2026-12-12T00:00:02Z move Discovery no-chat")
        self.first = self.parsed.read()

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with lines appended since it was read"):
        with before.each:
            _append_to_log(self.path, "2026-12-12T00:00:03Z generate stories scenarios no-chat\n")
            self.reads = []
            read = LogLine.read
            with patch.object(LogLine, "read", side_effect=lambda text: self.reads.append(text) or read(text)):
                self.again = self.parsed.read()

        with it("should read the lines it read before and the appended ones, in order"):
            expect([line.verb for line in self.again.lines]).to(equal(["---", "move", "generate"]))

        with it("should parse only the appended lines"):
            expect(len(self.reads)).to(equal(1))

        with it("should keep the earlier read as it was"):
            expect(len(self.first.lines)).to(equal(2))

        with it("should find where a verb stands among its lines"):
            expect(self.again.places_of_verb("generate")).to(equal([2]))

        with it("should find where a word stands among its lines"):
            expect(self.again.places_holding("scenarios")).to(equal([2]))

        with it("should find nothing appended after an earlier read in that read"):
            expect(self.first.places_of_verb("generate")).to(equal([]))

    # Card 8b800c87c21c: the cdd server kept every session's log parsed line by line, about 90 MB, though a board reads
    # only its moves, marks and the lines naming a fidelity: 265 of the 41,312 lines on disk on 2026-12-14, the rest
    # tool calls and errors.
    with context("with tool calls and errors appended since it was read"):
        with before.each:
            _append_to_log(self.path, "2026-12-12T00:00:03Z tool item.set_steps no-chat\n2026-12-12T00:00:04Z error session.err 3 no-chat\n2026-12-12T00:00:05Z tool board.show no-chat\n")
            self.again = self.parsed.read()

        with it("should keep none of them, since a board never reads them"):
            expect([line.verb for line in self.again.lines]).to(equal(["---", "move"]))

        with it("should count every line of the log"):
            expect(self.again.count).to(equal(5))

        with it("should give the time of the log's last line"):
            expect(self.again.last_time).to(equal("2026-12-12T00:00:05Z"))

    with context("whose last line was read before its end was written"):
        with before.each:
            _append_to_log(self.path, "2026-12-12T00:00:03Z generate stories")
            self.parsed.read()
            _append_to_log(self.path, " scenarios no-chat\n")

        with it("should read that line whole once its end is written"):
            expect(self.parsed.read().lines[-1].words).to(equal(["stories", "scenarios", "no-chat"]))

        with it("should read the line once"):
            expect(len(self.parsed.read().lines)).to(equal(3))

    with context("started again once full"):
        with it("should read only the lines of the new log"):
            _write_log(self.path, "2026-12-12T00:00:09Z --- 1 continued from session.log.1")
            expect([line.verb for line in self.parsed.read().lines]).to(equal(["---"]))

    with context("written anew, longer than it was"):
        with it("should read only the lines it holds now"):
            _write_log(self.path, *(f"2026-12-12T00:01:0{number}Z validate stories scenarios no-chat" for number in range(4)))
            expect([line.verb for line in self.parsed.read().lines]).to(equal(["validate"] * 4))

    with context("removed"):
        with it("should hold no line"):
            self.path.unlink()
            expect(self.parsed.read().lines).to(equal([]))
