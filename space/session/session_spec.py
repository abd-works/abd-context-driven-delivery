"""BDD development — a session opens each practice with its graph."""
import gc
import json
import logging
import os
import shutil
import sys
import tempfile
import threading
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
for _cat in ("cdd_guidance/practices", "tools", "cdd_guidance/actions"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

import time
from unittest.mock import patch

from expects import be, be_a, contain, end_with, equal, expect, have_len, raise_error
from mamba import after, before, context, description, it

from harness.graph.graph_reads import GraphReads
from harness.process.answer_reads import ANSWER_READS
from harness.installation.context_config import ContextConfig
from harness.graph.render_stamps import RenderedBy
from harness.graph.settled_heap import SETTLED_HEAP
from harness.guidance.guidance import PracticeGuidance
from harness.installation.data_class import data_of
from harness.guidance_actions import GuidanceAction
from harness.hooks.hook_server import HookPayload
from harness.agent_tools.tool_call import SESSION_OPENING, ToolCall, ToolRequest
from harness.mcp.mcp_server import ProjectToolsets
from harness.whiteboard import Whiteboard
from space.repo.mock_repo import MockGit, MockGitFacts
from tools.prompt_queue.prompt_queue import ARCHIVE_FOLDER, WHOLE_FILE_COPY, Queue
from space.repo.repo import Repo
from harness.graph.open_nodes import OpenNode
from space.session import Session, Sessions
from space.session.practices.formats import Formats, UnknownFormatError
from space.session.practices.guidance_selection import UnknownSelectionName, UnknownSelectionPart
from harness.agent_tools.chat_pointer import ChatPointer
from space.session.session_log import LogLine, LoopNotFoundError
from space.session.open_sessions import SessionNameRequiredError
from space.session.session import MainStaysOpenError
from space.session.sessions import SERVED_SESSIONS
from space.session.session_graph import SessionGraph
from space.work_state import WorkState
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue
from space.session.spec_support.throwaway_project import ExampleHome, SPEC_RUN_HOME
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# The first practices a process makes read and parse their guidance for every later one; made once here, before any
# example, so no example pays for that first read.
PRACTICE_CATALOGUE.create_all()

# What is loaded by now lives as long as the run, so it is settled out of the collector's reach once, as the cdd server
# settles its heap after a build: each graph an example makes begins with a collection of what is new
# (SettledHeap.paused), which otherwise walked every module and class loaded, some 150 000 objects, 20 to 80 ms in each
# of 68 examples of this file, so whichever examples made a graph went over the unit budget in turn.
gc.collect()
SETTLED_HEAP.settle_held()


_HANDOFF_WITH_STEPS = """# Handoff

## Approach for Next Agent

1. Read the handoff
2. Run the unit tier
"""


def _chat_in(session: Session, chat_id: str = "spec-chat") -> ChatPointer:
    """A chat called chat_id whose transcript sits in session's folder: the chat a call from it names."""
    chats = session.work_folder / "chats"
    chats.mkdir(parents=True, exist_ok=True)
    transcript = chats / f"{chat_id}.md"
    transcript.write_text("spec transcript\n", encoding="utf-8")
    return ChatPointer.of(chat_id, transcript, "1")


def _chat_arguments(chat_id: str, transcript: Path) -> dict[str, str]:
    """The chat fields an MCP call from chat_id sends with its own arguments."""
    return {"conversation_id": chat_id, "transcript_path": str(transcript), "transcript_lines": "1"}


# (E) Open Work Session
# (E) Hold Process Session
def read_beside_branch(spec, branch: str):
    """The closed session alpha read again, as a board reads it in a call of its own (a new answer), once another ticket
    works on branch in a worktree of its own, kept in ``spec.others``."""
    spec.others = Path(SPEC_FOLDERS.made()).resolve()
    spec.held.add_worktree(branch, spec.others / branch.replace("/", "-"))
    spec.home.begin_answer()
    return spec.home.sessions(spec.repo).named("alpha")


with description("a session"):
    # Most examples make a project of their own, so each removes what it made once its sessions are let go.
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.home = ExampleHome()

    with after.each:
        home = getattr(self, "home", None)
        if home is not None:
            home.close()
        self.made.remove()

    # (S) Session --> Persist Hook Session
    with context("that a hook event reads"):
        with before.each:
            self.root = Path(SPEC_FOLDERS.made())
            self.event = lambda: HookPayload({"hook_event_name": "stop"}, self.root)

        with it("should be the main session until another is open on the repo"):
            expect(self.event().session.name).to(equal("main"))

        with context("with a named session opened after the hook server started"):
            with before.all:
                # The first session a process opens reads every practice's guidance for its graph, which takes most of a
                # second; opened once here, outside the examples' time, so no example pays for that first read.
                warm_home = ExampleHome()
                warm_root = Path(SPEC_FOLDERS.made())
                (warm_root / "work").mkdir()
                warm_home.sessions(warm_root).switch("alpha", warm_root / "work", create=True)
                HookPayload({"hook_event_name": "stop"}, warm_root).session.practices["stories"].guidance
                warm_home.close()

            with before.each:
                self.work = self.root / "work"
                self.work.mkdir()
                self.home.sessions(self.root).switch("alpha", self.work, create=True)

            with it("should be that session"):
                expect(self.event().session.name).to(equal("alpha"))

            with it("should open that practice's guidance"):
                expect(self.event().session.practices["stories"].guidance).to(be_a(PracticeGuidance))

            with it("should open the session's graph, which holds that practice"):
                expect(self.event().session.graph.practices.held["stories"]).to(be(self.event().session.practices["stories"].guidance))

            with it("should open the same graph on the next call in that session"):
                expect(self.event().session.graph).to(be(self.event().session.graph))

            with context("that has closed"):
                with it("should be the main session again"):
                    self.home.sessions(self.root).current().close(ToolCall())
                    expect(self.event().session.name).to(equal("main"))

    # (S) Session --> Read Call Session
    with context("that a tool call reads"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            (self.repo / ".git").mkdir()

        with it("should be the main session until another is open on the repo"):
            expect(ToolCall({}, self.repo).session.name).to(equal("main"))

        with it("should agree with a hook event on the same repo"):
            expect(ToolCall({}, self.repo).session.record_folder).to(equal(HookPayload({"cwd": str(self.repo)}).session.record_folder))

        with it("should agree with the session opened for the project without a call"):
            expect(ToolCall({}, self.repo).session.record_folder).to(equal(SESSION_OPENING.saved_in(self.repo).record_folder))

        with context("with a named session open"):
            with before.each:
                self.work = self.repo / "work"
                self.work.mkdir()
                self.home.sessions(self.repo).switch("alpha", self.work, create=True)

            with it("should be that session"):
                expect(ToolCall({}, self.repo).session.record_folder).to(equal(self.repo.resolve() / ".sessions" / "alpha"))

            with it("should be that session when the call's project is the workpath folder"):
                expect(ToolCall({}, self.work).session.name).to(equal("alpha"))

            with it("should be the one session its sessions hold, whichever call reads it"):
                expect(ToolCall({}, self.repo).session is ToolCall({}, self.repo).session).to(equal(True))

        # Card 03161d30b750: at its start the cdd server opened a whole graph for every session a chat had open, about
        # 1,700 MB on 2026-12-14 that nothing had asked for in 25 minutes.
        with context("with a chat working there on another session, as the cdd server starts"):
            with before.each:
                self.home.sessions(self.repo).switch("alpha", self.repo / "work", create=True)
                self.home.sessions(self.repo).switch("main")
                WorkState(self.repo, "chat-on-alpha").session = "alpha"
                self.warmed = []
                with patch.object(SessionGraph, "warm", autospec=True, side_effect=lambda graph, call=None: self.warmed.append(graph._session.name)):
                    SESSION_OPENING.warm_open_in(ToolCall(project=self.repo, request=ToolRequest(answers_a_chat=True)))

            with it("should open only the graph of the session open in the checkout, leaving the chat's until it is asked for"):
                expect(self.warmed).to(equal(["main"]))

        # Reported 2026-12-02 from pml-web: a session created with workpath "systems" saved
        # "C:/Users/jeffa/.cdd/runtime/systems", the folder read from the cdd server's own working folder, so its root
        # fell back to the whole repository and every graph build read all of it.
        with context("with a session created with a relative workpath, by a server working in another folder"):
            with before.each:
                (self.repo / "systems").mkdir()
                self.server_folder = Path(SPEC_FOLDERS.made(prefix="server-cwd-"))
                self.was = os.getcwd()
                os.chdir(self.server_folder)
                try:
                    self.home.sessions(self.repo).switch("mid-tier", Path("systems"), create=True)
                finally:
                    os.chdir(self.was)

            with it("should keep the workpath as the project's folder, read from the project, not the server's folder"):
                expect(self.home.sessions(self.repo).named("mid-tier").workpath).to(equal(self.repo.resolve() / "systems"))

    # (S:system) Cdd Server --> Queue Handoff Steps On Session Start
    # The switch and the handoff's queue are made once; each example reads what they left, and the last switches again.
    with context("that a chat switches to it with a handoff written"):
        with before.all:
            self.repo = Path(SPEC_FOLDERS.made())
            # The chat's queue goes in a folder of the spec's own, never the person's ~/.claude/cdd-chats.
            self.chats_folder = os.environ.get("CDD_CHATS_FOLDER")
            os.environ["CDD_CHATS_FOLDER"] = str(self.repo / "chats")
            work = self.repo / "work"
            work.mkdir()
            Sessions(self.repo).switch("alpha", work, create=True)
            Sessions(self.repo).current().handoffs.write(_HANDOFF_WITH_STEPS)
            self.chat = f"queue-chat-{time.time_ns()}"
            self.call = ToolCall.sent({}, self.repo, ToolRequest(ChatPointer.from_request(self.chat)))
            self.instructions = Sessions(self.repo).switch("alpha", call=self.call, create=True)

        with it("should queue the handoff's steps on the chat's prompt queue, in order"):
            expect([prompt.text for prompt in Queue.of_chat(self.chat).prompts]).to(equal(["Read the handoff", "Run the unit tier"]))

        with it("should tell the agent to work through them, marking each one done"):
            expect(self.instructions).to(contain("item.done"))

        with it("should queue them once, however often the chat switches to it again"):
            self.home.sessions(self.repo).switch("alpha", call=self.call, create=True)
            expect(len(Queue.of_chat(self.chat).prompts)).to(equal(2))

        with after.all:
            if self.chats_folder is None:
                os.environ.pop("CDD_CHATS_FOLDER", None)
            else:
                os.environ["CDD_CHATS_FOLDER"] = self.chats_folder
            SERVED_SESSIONS.forget_under(self.repo)
            shutil.rmtree(self.repo, ignore_errors=True)

    # (S:system) Cdd Server --> Keep Queue Across Handoff
    with context("that a chat writes a handoff while its prompt queue holds cards"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.chats_folder = os.environ.get("CDD_CHATS_FOLDER")
            os.environ["CDD_CHATS_FOLDER"] = str(self.repo / "chats")
            work = self.repo / "work"
            work.mkdir()
            self.home.sessions(self.repo).switch("alpha", work, create=True)
            stamp = time.time_ns()
            self.writer, self.next_chat = f"writer-{stamp}", f"next-{stamp}"
            writing = Queue.of_chat(self.writer)
            writing.new_bot("Spark", "Runs the tiers", [{"text": "Run the heavy tier", "steps": ["Run it", "Fix it"], "title": "Run the heavy tier"}])
            writing.new_item("Write the scenarios", title="Write the scenarios")
            writing.item(writing.prompts[-1].id).attach("sketch.png", "image/png", "aGk=")
            self.attached = writing.prompts[-1].attachments[0]
            writing.switch_on()
            self.left = [prompt.record for prompt in writing.prompts]
            writer_call = ToolCall.sent({}, self.repo, ToolRequest(ChatPointer.from_request(self.writer)))
            self.handoff = Path(self.home.sessions(self.repo).current().write_handoff(_HANDOFF_WITH_STEPS, call=writer_call))
            self.next_call = ToolCall.sent({}, self.repo, ToolRequest(ChatPointer.from_request(self.next_chat)))

        with it("should save the chat's queue beside the handoff without being asked"):
            expect(self.handoff.with_name(self.handoff.stem + ".prompt-queue.json").is_file()).to(equal(True))

        # Card 74d64f49ecf1: once handed off, only the chat that takes the handoff up works the cards.
        with it("should keep a copy of the writing chat's whole queue in its queue archive"):
            copies = (self.repo / "chats" / self.writer / ARCHIVE_FOLDER).glob(f"{WHOLE_FILE_COPY}*.json")
            expect([json.loads(copy.read_text(encoding="utf-8"))["prompts"] for copy in copies]).to(contain(self.left))

        # Card aa3e6c4e03fd: one copy of the whole queue, and the files attached to its cards stay for the next chat.
        with it("should keep no other copy in the writing chat's queue archive"):
            kept = (self.repo / "chats" / self.writer / ARCHIVE_FOLDER).glob("*.json")
            expect([copy.name.startswith(WHOLE_FILE_COPY) for copy in kept]).to(equal([True]))

        with it("should give a chat that switches to the session each card's attached file, still there to open"):
            self.home.sessions(self.repo).switch("alpha", call=self.next_call, create=True)
            attached = [path for prompt in Queue.of_chat(self.next_chat).prompts for path in prompt.attachments]
            expect([attached, Path(self.attached).is_file()]).to(equal([[self.attached], True]))

        with it("should leave the writing chat's queue with no card"):
            expect(Queue.of_chat(self.writer).prompts).to(equal([]))

        with it("should switch the writing chat's queue off"):
            expect(Queue.of_chat(self.writer).is_on).to(equal(False))

        with it("should load that queue exactly into the queue of a chat that switches to the session"):
            self.home.sessions(self.repo).switch("alpha", call=self.next_call, create=True)
            expect([prompt.record for prompt in Queue.of_chat(self.next_chat).prompts]).to(equal(self.left))

        with it("should load each bot's theme with it"):
            self.home.sessions(self.repo).switch("alpha", call=self.next_call, create=True)
            expect(Queue.of_chat(self.next_chat).themes).to(equal({"Spark": "Runs the tiers"}))

        with it("should tell the chat the handoff's queue is loaded"):
            expect(self.home.sessions(self.repo).switch("alpha", call=self.next_call, create=True)).to(contain("Handoff queue loaded"))

        with it("should queue the handoff's steps instead when every saved card is done"):
            # The first handoff emptied the writer's queue; it queues a card again and finishes it before the next one.
            writing = Queue.of_chat(self.writer)
            writing.new_item("Write the scenarios", title="Write the scenarios")
            for prompt in writing.prompts:
                prompt.done()
            self.home.sessions(self.repo).current().handoffs.write(_HANDOFF_WITH_STEPS, self.writer)
            self.home.sessions(self.repo).switch("alpha", call=self.next_call, create=True)
            expect([prompt.text for prompt in Queue.of_chat(self.next_chat).prompts]).to(equal(["Read the handoff", "Run the unit tier"]))

        with after.each:
            if self.chats_folder is None:
                os.environ.pop("CDD_CHATS_FOLDER", None)
            else:
                os.environ["CDD_CHATS_FOLDER"] = self.chats_folder

    # A session record copied with its repository into a clone, as a person copies .sessions to a new checkout, can
    # keep the absolute workpath an older save wrote into the first checkout. The clone's session works in its own
    # checkout, at the same folder from its top, and saves that folder from the top (ryder-02).
    with context("whose session.json keeps an absolute workpath in another copy of the repository"):
        with before.each:
            self.place = Path(SPEC_FOLDERS.made(prefix="copied-"))
            self.first = self.place / "first"
            self.clone = self.place / "clone"
            for checkout in (self.first, self.clone):
                (checkout / ".git").mkdir(parents=True)
                (checkout / "harness").mkdir()
                for name in ("main", "alpha"):
                    (checkout / ".sessions" / name).mkdir(parents=True)

        with after.each:
            shutil.rmtree(self.place, ignore_errors=True)

        def saved_with(self, name: str, workpath: str) -> Session:
            (self.clone / ".sessions" / name / "session.json").write_text(json.dumps({"name": name, "workpath": workpath}), encoding="utf-8")
            return self.home.sessions(self.clone).named(name)

        with context("that is the first copy's own folder"):
            with before.each:
                self.session = self.saved_with("main", str(self.first))

            with it("should work in the whole clone"):
                expect(self.session.work_root).to(equal(self.clone.resolve()))

            with it("should save no folder of its own, so the record names the whole checkout wherever it is read"):
                self.session.record.save()
                expect(self.session.record.fields.workpath).to(equal(""))

        with context("that is a folder in the first copy"):
            with before.each:
                self.session = self.saved_with("alpha", str(self.first / "harness"))

            with it("should work in the same folder in the clone"):
                expect(self.session.work_root).to(equal(self.clone.resolve() / "harness"))

            with it("should save that folder from the repository's top"):
                self.session.record.save()
                expect(self.session.record.fields.workpath).to(equal("harness"))

        with context("in a first copy no longer there"):
            with before.each:
                shutil.rmtree(self.first)
                self.session = self.saved_with("alpha", str(self.first / "harness"))

            with it("should work in the whole clone"):
                expect(self.session.work_root).to(equal(self.clone.resolve()))

        with context("that no folder can be"):
            with it("should work in the whole clone"):
                expect(self.saved_with("alpha", "C:bad\x00name|*").work_root).to(equal(self.clone.resolve()))

    # (E) Open Named Session
    # (S) Session --> Open New Session
    with context("that is new"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.called = self.repo
            self.work = self.repo / "work"
            self.work.mkdir()
            self.instructions = self.home.sessions(self.repo).switch("alpha", self.work, create=True)

        with it("should return how to keep its log to the agent"):
            expect(self.instructions).to(contain("Keeping the session log"))

        with it("should keep the name, the workpath, and the repo path"):
            session = self.home.sessions(self.called).current()
            expect(session.name).to(equal("alpha"))
            expect(session.workpath).to(equal(self.work))
            expect(session.checkout.root).to(equal(self.repo.resolve()))
            expect(session.record_folder).to(equal(self.repo.resolve() / ".sessions" / "alpha"))

        with it("should write --- 1 as the first line of a new session.log"):
            first = (self.home.sessions(self.called).current().work_folder / "session.log").read_text(encoding="utf-8").splitlines()[0]
            expect("--- 1" in first).to(equal(True))

        with it("should keep the name as the open session under the cdd home"):
            expect(WorkState(self.repo).session).to(equal("alpha"))

        with it("should write no open-session pointer in the checkout"):
            expect((self.repo / ".sessions" / "session.json").exists()).to(equal(False))

    with context("whose session.json holds a board ticket's title, scope, and parent"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.called = self.repo
            self.work = self.repo / "work"
            self.work.mkdir()
            folder = self.repo / ".sessions" / "alpha"
            folder.mkdir(parents=True)
            (folder / "session.json").write_text(
                json.dumps({"name": "alpha", "title": "Pet visits", "scope": "feature", "parent": "pawplace"}),
                encoding="utf-8",
            )
            self.home.sessions(self.repo).switch("alpha", self.work, create=True)

        with it("should keep the ticket's title, scope, and parent after it is switched to"):
            stored = json.loads((self.repo / ".sessions" / "alpha" / "session.json").read_text(encoding="utf-8"))
            expect((stored.get("title"), stored.get("scope"), stored.get("parent"))).to(equal(("Pet visits", "feature", "pawplace")))

    with context("that is closed"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.called = self.repo
            self.work = self.repo / "work"
            self.work.mkdir()
            self.home.sessions(self.repo).switch("alpha", self.work, create=True)
            self.home.sessions(self.called).current().close(ToolCall())

        with it("should clear the open session kept under the cdd home"):
            expect(WorkState(self.repo).session).to(equal(""))

        with it("should go back to the main session"):
            expect(self.home.sessions(self.called).current().name).to(equal("main"))

    # (S) Person --> Close Active Session
    # Exploratory testing, gizmo-11: closing main answered nothing, while ticket.close refused it.
    with context("that is main and is closed"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())

        with it("should refuse the close, saying main stays open"):
            main = self.home.sessions(self.repo).current()
            expect(lambda: main.close(ToolCall())).to(raise_error(MainStaysOpenError, "main is the default session and stays open; it cannot close"))

    # (S) Session --> Select Existing Session
    with context("that is selected"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.called = self.repo
            self.work = self.repo / "work"
            self.work.mkdir()
            self.home.sessions(self.repo).switch("alpha", self.work, create=True)

        with context("with only a name"):
            with before.each:
                self._prior_repo = os.environ.get("CDD_REPO")
                self._prior_project = os.environ.get("CDD_PROJECT")
                (self.repo / ".git").mkdir()
                os.environ["CDD_REPO"] = str(Path(SPEC_FOLDERS.made()))
                os.environ["CDD_PROJECT"] = str(self.repo / "other")
                self.instructions = self.home.sessions(self.called).switch("alpha", create=True)

            with it("should bind the existing session from the environment"):
                session = self.home.sessions(self.called).current()
                expect(session.name).to(equal("alpha"))
                expect(session.checkout.root).to(equal(self.repo.resolve()))
                expect(session.record_folder).to(equal(self.repo.resolve() / ".sessions" / "alpha"))

            with it("should use the workpath stored on that session"):
                expect(self.home.sessions(self.called).current().workpath).to(equal(self.work.resolve()))

            with it("should return how to keep its log to the agent"):
                expect(self.instructions).to(contain("Keeping the session log"))

            with after.each:
                if self._prior_repo is None:
                    os.environ.pop("CDD_REPO", None)
                else:
                    os.environ["CDD_REPO"] = self._prior_repo
                if self._prior_project is None:
                    os.environ.pop("CDD_PROJECT", None)
                else:
                    os.environ["CDD_PROJECT"] = self._prior_project

        # A session's name is its folder and its branch, and git refuses a space in a branch name.
        with context("with a name that has spaces and capitals"):
            with before.each:
                self.home.sessions(self.repo).switch("Chat UI", self.work, create=True)

            with it("should name the session by its slug"):
                expect(self.home.sessions(self.called).current().name).to(equal("chat-ui"))

            with it("should keep the session in a folder named by its slug"):
                expect((self.repo / ".sessions" / "chat-ui" / "session.json").is_file()).to(equal(True))

        # A session.json committed in one checkout names that checkout's worktree, and a clone of the repository, or a
        # copy moved to a new folder, reads the same record: a folder git does not list among this repository's
        # worktrees is another repository's checkout, never the ticket's, so the board reads none of its reports
        # (Ledger-6, card e50b34df6abc).
        with context("whose record names a worktree that is another repository's checkout"):
            with before.each:
                held = MockGit(self.repo.resolve())
                held.make_clone()
                self.home.sessions(self.repo).create("beta")
                self.foreign = Path(SPEC_FOLDERS.made()).resolve() / "beta"
                (self.foreign / ".sessions" / "beta").mkdir(parents=True)
                self.home.sessions(self.repo).named("beta").record.update(lambda fields: setattr(fields, "worktree", str(self.foreign)), "worktree")
                self.session = self.home.sessions(self.repo).named("beta")

            with after.each:
                shutil.rmtree(self.foreign.parent, ignore_errors=True)

            with it("should take the repository's own folder as its checkout"):
                expect(self.session.checkout.root).to(equal(self.repo.resolve()))

            with it("should keep its work in its record folder, not in the other checkout"):
                expect(self.session.work_folder).to(equal(self.session.record_folder))

        # A chat in a ticket's own worktree works on that ticket; every ticket's record stays in the repository's own
        # .sessions, and the ticket's worktree carries only its work.
        with context("from the linked worktree of a ticket"):
            with before.each:
                # The repository and its worktree held in memory: what is checked out where is all these examples ask git.
                self.held = held = MockGit(self.repo.resolve())
                held.make_clone()
                self.home.sessions(self.repo).create("alpha")
                self.worktree = Path(SPEC_FOLDERS.made()).resolve() / "alpha"
                held.add_worktree("alpha", self.worktree)
                self.home.begin_answer()
                self.called = self.worktree

            with after.each:
                shutil.rmtree(self.worktree.parent, ignore_errors=True)

            with it("should work on that ticket's session"):
                expect(self.home.sessions(self.called).current().name).to(equal("alpha"))

            # The board lists the ticket and tracks where it stands from its record, which stays on main; everything
            # else the session writes goes with its work, in the ticket's worktree.
            with it("should keep its record in the ticket's folder in the repository's own .sessions"):
                expect(self.home.sessions(self.called).current().record_folder).to(equal(self.repo.resolve() / ".sessions" / "alpha"))

            with it("should keep its work in the ticket's folder in its worktree's .sessions"):
                expect(self.home.sessions(self.called).current().work_folder).to(equal(self.worktree / ".sessions" / "alpha"))

            # Each edit of a batch names its files from the session's checkout, and every file another call writes
            # begins an answer, so a worktree found again for each answer asked git and read every session's record
            # many times in each edit (card 7f9846c66401). The worktree is found once and kept.
            with context("whose worktree its edits ask for while other calls write"):
                with before.each:
                    session = self.home.sessions(self.called).current()
                    session.checkout.own_worktree
                    self.git_asked = []
                    asked = {name: getattr(MockGitFacts, name) for name in ("has_ref", "branch_names", "worktrees", "head_branch")}
                    self.patched = [
                        patch.object(MockGitFacts, name, lambda facts, *named, name=name: self.git_asked.append(name) or asked[name](facts, *named))
                        for name in asked
                    ]
                    for patched in self.patched:
                        patched.start()
                    self.found = []
                    for _edit in range(6):
                        session.sessions.answers.begin()
                        ANSWER_READS.begin()
                        self.found.append(session.checkout.own_worktree.root.resolve())

                with after.each:
                    for patched in self.patched:
                        patched.stop()

                with it("should find its worktree for each edit"):
                    expect(self.found).to(equal([self.worktree] * 6))

                with it("should ask git nothing for it"):
                    expect(self.git_asked).to(equal([]))

            with context("that works"):
                with before.each:
                    self.session = self.home.sessions(self.called).current()
                    self.session.mark_loop(ToolCall())
                    self.handoff = Path(self.session.write_handoff("Next steps"))
                    self.session.record.extra("ticket").save(stage="Specification")

                with it("should log into its work folder"):
                    expect((self.worktree / ".sessions" / "alpha" / "session.log").read_text(encoding="utf-8")).to(contain("--- 1"))

                with it("should write its handoffs into its work folder"):
                    expect(self.handoff.parent).to(equal(self.worktree / ".sessions" / "alpha"))

                with it("should keep its validation reports in its work folder"):
                    expect(self.session.reports_folder).to(equal(self.worktree / ".sessions" / "alpha" / "validation-reports"))

                with it("should save its session.json in its record folder"):
                    saved = json.loads((self.repo / ".sessions" / "alpha" / "session.json").read_text(encoding="utf-8"))
                    expect(saved["stage"]).to(equal("Specification"))

                with it("should write no session.json into its work folder"):
                    expect((self.worktree / ".sessions" / "alpha" / "session.json").exists()).to(equal(False))

            # Opening a ticket records the branch and worktree it works in, as the board's open does.
            with context("that closes with its work in its worktree"):
                with before.each:
                    self.session = self.home.sessions(self.called).current()
                    self.session.checkout.record_opened()
                    self.session.mark_loop(ToolCall())
                    self.session.folder.move_to_closed()

                with it("should move its record among the closed sessions"):
                    expect(self.session.record_folder).to(equal(self.repo.resolve() / ".sessions" / "_complete" / "alpha"))

                with it("should leave its work in its worktree"):
                    expect(self.session.work_folder).to(equal(self.worktree / ".sessions" / "alpha"))

                # Deleting the worktree is a close step the person may leave unticked: a later read of the closed
                # session, such as the board's, still finds its work, its log among it, in the worktree kept.
                with context("that the board reads again"):
                    with before.each:
                        self.home.begin_answer()
                        self.read_again = self.home.sessions(self.repo).named("alpha")

                    with it("should keep its worktree as its own"):
                        expect(self.read_again.checkout.own_worktree.root.resolve()).to(equal(self.worktree))

                    with it("should read its work in its worktree"):
                        expect(self.read_again.work_folder).to(equal(self.worktree / ".sessions" / "alpha"))

                    with it("should read the log its work wrote there"):
                        expect(any("--- 1" in entry.text for entry in self.read_again.log.entries)).to(equal(True))

                # A record from before the worktree was recorded names only the branch: the worktree that exact branch
                # is open in is still the closed session's own. A regression guard: the closed session matches its
                # recorded branch by exact name alone since 58e3812231d8, and this keeps that match from being lost.
                with context("whose record names only its branch"):
                    with before.each:
                        self.session.record.update(lambda fields: setattr(fields, "worktree", ""), "worktree forgotten")
                        self.read_again = self.home.sessions(self.repo).named("alpha")

                    with it("should keep the worktree its branch is open in as its own"):
                        expect(self.read_again.checkout.own_worktree.root.resolve()).to(equal(self.worktree))

            # Card 17d7688e8ff0, fifth judge, fault 4: which nodes each page showed open is view state of an open
            # session, so a closed session keeps none of it.
            with context("that closes once a page kept the nodes it shows open"):
                with before.each:
                    self.session = self.home.sessions(self.called).current()
                    self.session.checkout.record_opened()
                    self.session.mark_loop(ToolCall())
                    self.held.remove_worktree(self.worktree)
                    self.home.begin_answer()
                    self.session.open_nodes_of("knowledge-graph").opened([OpenNode("stories", "orders")])
                    self.session.folder.move_to_closed()

                with it("should keep no open nodes among the closed sessions"):
                    expect((self.session.work_folder / "open-nodes").exists()).to(equal(False))

            # Closing a ticket merges its branch first, which brings its work folder beside its record, then deletes the
            # worktree; the record's move then takes that work along.
            with context("that closes once its worktree is gone"):
                with before.each:
                    self.session = self.home.sessions(self.called).current()
                    self.session.checkout.record_opened()
                    self.session.mark_loop(ToolCall())
                    self.held.remove_worktree(self.worktree)
                    self.home.begin_answer()
                    self.session.folder.move_to_closed()

                with it("should keep its work beside its record among the closed sessions"):
                    expect(self.session.work_folder).to(equal(self.repo.resolve() / ".sessions" / "_complete" / "alpha"))

                # A board read places every session, most of them closed, and asking git for each closed one's branch,
                # long removed, held board.overview for a third of its time (#208).
                with context("that the board reads again"):
                    with before.each:
                        self.branches_asked = []
                        asked = {"has_ref": MockGitFacts.has_ref, "branch_names": MockGitFacts.branch_names}
                        self.patched = [
                            patch.object(MockGitFacts, name, lambda facts, *named, name=name: self.branches_asked.append((name, *named)) or asked[name](facts, *named))
                            for name in asked
                        ]
                        for patched in self.patched:
                            patched.start()
                        # The board's read is a call of its own: its new answer lists the worktrees again, so the
                        # listing's own questions are counted too.
                        self.home.begin_answer()
                        self.read_again = self.home.sessions(self.repo).named("alpha")
                        self.worktree_found = self.read_again.checkout.own_worktree

                    with after.each:
                        for patched in self.patched:
                            patched.stop()

                    with it("should have no worktree of its own"):
                        expect(self.worktree_found).to(equal(None))

                    with it("should ask git about no branch, the worktrees' listing's questions among them"):
                        expect(self.branches_asked).to(equal([]))

                # Another ticket whose branch holds the closed one's name as a word, such as alpha-2 or one the desktop
                # app named claude/alpha-cef4bc, works in its own worktree: the closed ticket never takes it for its own,
                # or the board would show it with the other ticket's progress and write its work there.
                with context("beside another ticket whose branch holds its name after it"):
                    with before.each:
                        self.read_again = read_beside_branch(self, "alpha-2")

                    with after.each:
                        shutil.rmtree(self.others, ignore_errors=True)

                    with it("should have no worktree of its own"):
                        expect(self.read_again.checkout.own_worktree).to(equal(None))

                    with it("should keep its work beside its record"):
                        expect(self.read_again.work_folder).to(equal(self.repo.resolve() / ".sessions" / "_complete" / "alpha"))

                with context("beside another ticket whose branch the desktop app named around its name"):
                    with before.each:
                        self.read_again = read_beside_branch(self, "claude/alpha-cef4bc")

                    with after.each:
                        shutil.rmtree(self.others, ignore_errors=True)

                    with it("should have no worktree of its own"):
                        expect(self.read_again.checkout.own_worktree).to(equal(None))

            # The board and the chat bar name the active ticket by the open session's name, so it follows the worktree
            # as current does: the ticket's own chat shows the ticket, not main.
            with it("should name that ticket as the session open"):
                expect(self.home.sessions(self.called).opened.name_for("")).to(equal("alpha"))

            with context("that a chat in the repository's own folder switches to"):
                with before.each:
                    self.instructions = self.home.sessions(self.repo).switch("alpha", call=ToolCall({}, self.repo), create=True)

                with it("should say the chat works outside the ticket's worktree"):
                    expect(self.instructions).to(contain(f"This chat works in {self.repo.resolve()}, but alpha's worktree is {self.worktree.resolve()}"))

                with it("should say to start a chat in the worktree"):
                    expect(self.instructions).to(contain(f"start_session with cwd {self.worktree.resolve()}"))

            with context("that a chat in the ticket's worktree switches to"):
                with it("should give no warning"):
                    instructions = self.home.sessions(self.worktree).switch("alpha", call=ToolCall({}, self.worktree), create=True)
                    expect(instructions).not_to(contain("This chat works in"))

            # A session's root has to be in its own worktree: a workpath saved into the repository's own folder, as
            # older saves wrote it, names the same folder in the ticket's worktree.
            with context("with a workpath stored in the repository's own folder"):
                with before.each:
                    (self.repo / "harness").mkdir()
                    (self.worktree / "harness").mkdir()
                    stored = self.repo / ".sessions" / "alpha" / "session.json"
                    fields = json.loads(stored.read_text(encoding="utf-8"))
                    fields.update(workpath=str(self.repo.resolve() / "harness"), repo_path=str(self.repo.resolve()))
                    stored.write_text(json.dumps(fields), encoding="utf-8")
                    self.session = self.home.sessions(self.repo).named("alpha")

                with it("should work in that folder in the ticket's worktree"):
                    expect(self.session.work_root).to(equal(self.worktree.resolve() / "harness"))

                with it("should take the ticket's worktree as its repository"):
                    expect(self.session.checkout.root).to(equal(self.worktree.resolve()))

                with context("that is saved"):
                    with before.each:
                        self.session.record.save()

                    with it("should keep its workpath from the repository's top"):
                        expect(self.session.record.fields.workpath).to(equal("harness"))

                    with it("should keep working in that folder in the ticket's worktree"):
                        expect(self.home.sessions(self.repo).named("alpha").work_root).to(equal(self.worktree.resolve() / "harness"))

            # The ticket's branch carries its own .context/config.json, which can name other practice folders and
            # default formats than main's: the ticket reads its own, whichever checkout's sessions read the ticket.
            with context("that the repository's own sessions read, with a config.json of its own in its worktree"):
                with before.each:
                    ContextConfig(self.repo).update(practice_folders={"stories": "main-stories"})
                    ContextConfig(self.worktree).update(practice_folders={"stories": "ticket-stories"})
                    self.session = self.home.sessions(self.repo).named("alpha")

                with it("should take each practice's folder from its worktree's config.json"):
                    expect(self.session.context_config.practice_folder("stories")).to(equal("ticket-stories"))

            # The worktree holds only its ticket's work, so a chat there always opens the ticket's session.
            with context("that a chat in the ticket's worktree switches naming no session"):
                with before.each:
                    self.instructions = self.home.sessions(self.worktree).switch(call=ToolCall({}, self.worktree))

                with it("should open the ticket's session"):
                    expect(self.home.sessions(self.worktree).current().name).to(equal("alpha"))

                with it("should return how to keep its log"):
                    expect(self.instructions).to(contain("Keeping the session log"))

            with context("that a chat in the ticket's worktree switches to main"):
                with before.each:
                    self.instructions = self.home.sessions(self.worktree).switch("main", call=ToolCall({}, self.worktree))

                with it("should open the ticket's session"):
                    expect(self.home.sessions(self.worktree).current().name).to(equal("alpha"))

                with it("should say the worktree belongs to the ticket"):
                    expect(self.instructions).to(contain("This chat works in alpha's own worktree, so its session is alpha, not main"))

            with context("that a chat in the ticket's worktree switches to another ticket"):
                with before.each:
                    self.home.sessions(self.repo).create("beta")
                    self.instructions = self.home.sessions(self.worktree).switch("beta", call=ToolCall({}, self.worktree), create=True)

                with it("should open the worktree's ticket"):
                    expect(self.home.sessions(self.worktree).current().name).to(equal("alpha"))

                with it("should say the worktree belongs to the ticket"):
                    expect(self.instructions).to(contain("so its session is alpha, not beta"))

        # A server can serve a worktree that is no ticket's own, such as a scratch worktree a spec made: a session placed
        # there works on that worktree's files, so its graph, log and progress cache stay in the worktree. Kept in the
        # main clone's .sessions/main, a server on the worktree read the live graph, found its roots another
        # checkout's, and saved the worktree's whole graph over it (card 9bdc641bb67d).
        with context("from a linked worktree that is no ticket's own"):
            with before.each:
                held = MockGit(self.repo.resolve())
                held.make_clone()
                self.home.sessions(self.repo).create("beta")
                self.home.sessions(self.repo).named("beta").folder.move_to_closed()
                self.worktree = Path(SPEC_FOLDERS.made()).resolve() / "scratch"
                held.add_worktree("scratch", self.worktree)
                self.home.begin_answer()
                self.main = self.home.sessions(self.worktree).named("main")

            with after.each:
                shutil.rmtree(self.worktree.parent, ignore_errors=True)

            with it("should keep main's record in the repository's own .sessions"):
                expect(self.main.record_folder).to(equal(self.repo.resolve() / ".sessions" / "main"))

            with it("should keep main's work in the worktree's .sessions"):
                expect(self.main.work_folder).to(equal(self.worktree / ".sessions" / "main"))

            with it("should save main's graph in the worktree"):
                expect(self.main.session_graph.saved_file).to(equal(self.worktree / ".sessions" / "main" / "graph.json"))

            with it("should keep an open ticket's work in the worktree's .sessions"):
                expect(self.home.sessions(self.worktree).named("alpha").work_folder).to(equal(self.worktree / ".sessions" / "alpha"))

            # A closed session's work was brought beside its record when it closed, so it is read there from any checkout.
            with it("should keep a closed session's work beside its record"):
                expect(self.home.sessions(self.worktree).named("beta").work_folder).to(equal(self.repo.resolve() / ".sessions" / "_complete" / "beta"))

            with it("should keep main's work beside its record when read from the repository's own folder"):
                expect(self.home.sessions(self.repo).named("main").work_folder).to(equal(self.repo.resolve() / ".sessions" / "main"))

        with context("with a repo path"):
            with before.each:
                self.instructions = self.home.sessions(self.repo).switch("alpha", create=True)

            with it("should keep its record under that repo at sessions and the name"):
                expect(self.home.sessions(self.called).current().record_folder).to(equal(self.repo.resolve() / ".sessions" / "alpha"))

            # A session with no worktree of its own keeps its work beside its record.
            with it("should keep its work in its record folder"):
                expect(self.home.sessions(self.called).current().work_folder).to(equal(self.repo.resolve() / ".sessions" / "alpha"))

            with it("should read the workpath from that session"):
                expect(self.home.sessions(self.called).current().workpath).to(equal(self.work.resolve()))

        with context("that another client of the same chat switches"):
            with it("should reload the named session instead of keeping stale memory"):
                self.home.sessions(self.repo).switch("alpha", self.work, create=True)
                self.home.sessions(self.repo).switch("beta", self.work, create=True)
                expect(self.home.sessions(self.called).current().name).to(equal("beta"))
                WorkState(self.repo).session = "alpha"
                expect(self.home.sessions(self.called).current().name).to(equal("alpha"))

    # (S) Session --> Open Session Loop
    with context("that opens a loop"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.called = self.repo
            self.work = self.repo / "work"
            self.work.mkdir()
            self.home.sessions(self.repo).switch("alpha", self.work, create=True)

        with it("should seed loop 1 in session.log when the session is new"):
            log = (self.home.sessions(self.called).current().work_folder / "session.log").read_text(encoding="utf-8")
            expect("--- 1" in log).to(equal(True))

        with it("should mark loops via mark_loop when a session is current"):
            expect(self.home.sessions(self.called).current().mark_loop(ToolCall())).to(equal("2"))

    with context("that resumes loop numbering from session.log"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.called = self.repo
            self.work = self.repo / "work"
            self.work.mkdir()
            self.home.sessions(self.repo).switch("alpha", self.work, create=True)
            self.home.sessions(self.called).current().log.record(LogLine("---", subject="2"))

        with it("should append the next loop after switch without in-memory loops"):
            self.home.sessions(self.repo).switch("alpha", self.work, create=True)
            expect(self.home.sessions(self.called).current().mark_loop(ToolCall())).to(equal("3"))

    # A ticket's moves and marks are lines of its session's log, which the log answers rather than its readers scanning it.
    with context("whose log records moves and marks on the board's stages"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.home.sessions(self.repo).switch("alpha", self.repo, create=True)
            self.log = self.home.sessions(self.repo).current().log
            for verb, stage in (("move", "Discovery"), ("done", "Discovery"), ("move", "Specification"), ("in-progress", "Specification")):
                self.log.record(LogLine(verb, subject=stage))

        with it("should answer the latest line of a verb"):
            expect(self.log.latest("move").stage).to(equal("Specification"))

        with it("should answer the latest line of several verbs that names a stage"):
            expect(self.log.latest("move", "done", "in-progress", stage="Discovery").verb).to(equal("done"))

        with it("should answer none for a verb the log has no line of"):
            expect(self.log.latest("review")).to(equal(None))

    # (E) Record Session Log
    # (S) Session --> Record Session Error
    with context("that logs an error"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.called = self.repo
            self.work = self.repo / "work"
            self.work.mkdir()
            self.home.sessions(self.repo).switch("alpha", self.work, create=True)
            self.failure = RuntimeError("boom")

        with it("should write the trace to session.err"):
            self.home.sessions(self.called).current().log.by(None).failure(self.failure)
            err = (self.home.sessions(self.called).current().work_folder / "session.err").read_text(encoding="utf-8")
            expect("boom" in err).to(equal(True))

        with it("should point the session.log line at that session.err file"):
            self.home.sessions(self.called).current().log.by(None).failure(self.failure)
            log = (self.home.sessions(self.called).current().work_folder / "session.log").read_text(encoding="utf-8")
            expect("session.err" in log).to(equal(True))

        with it("should append a second failure without overwriting session.err"):
            session = self.home.sessions(self.called).current()
            session.log.by(None).failure(RuntimeError("first"))
            session.log.by(None).failure(RuntimeError("second"))
            err = (session.work_folder / "session.err").read_text(encoding="utf-8")
            expect("first" in err and "second" in err).to(equal(True))

    with context("that records MCP tool failures on dispatch"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.called = self.repo
            self.work = self.repo / "work"
            self.work.mkdir()
            self.home.sessions(self.repo).switch("alpha", self.work, create=True)
            self.session = self.home.sessions(self.called).current()

        with it("should append session.err and session.log when an agent tool raises"):
            from harness.mcp.mcp_server import McpHost

            host = McpHost.from_refs(
                ("space.session.session:Session",),
                repo=str(self.repo),
                project=str(self.repo),
            )
            try:
                host.dispatch("session.append_log", {"session": self.session.session_file_from_project, "note": "late", "loop": 99}, self.called)
            except LookupError:
                pass
            log = (self.session.work_folder / "session.log").read_text(encoding="utf-8")
            err = (self.session.work_folder / "session.err").read_text(encoding="utf-8")
            expect(
                "error" in log
                and "session.append_log" in log
                and "session.err" in log
                and "loop 99 not found" in err
            ).to(equal(True))

    with context("that logs enrolled MCP tools on dispatch"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.called = self.repo
            self.work = self.repo / "work"
            self.work.mkdir()
            self.home.sessions(self.repo).switch("alpha", self.work, create=True)
            self.session = self.home.sessions(self.called).current()
            self.transcript = _chat_in(self.session, "mcp-dispatch-chat").transcript

        with it("should append a tool line when the MCP host invokes an agent tool"):
            from harness.mcp.mcp_server import McpHost

            host = McpHost.from_refs(
                ("space.session.session:Session",),
                repo=str(self.repo),
                project=str(self.repo),
            )
            host.dispatch("session.mark_loop", {"session": self.session.session_file_from_project, **_chat_arguments("mcp-dispatch-chat", self.transcript)}, self.called)
            log = (self.session.work_folder / "session.log").read_text(encoding="utf-8")
            expect("tool session.mark_loop" in log and "mcp-dispatch-chat" in log).to(equal(True))

    with context("that records a loop correction note"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.called = self.repo
            self.work = self.repo / "work"
            self.work.mkdir()
            self.home.sessions(self.repo).switch("alpha", self.work, create=True)
            self.session = self.home.sessions(self.called).current()
            self.chat_log = self.session.log.by(_chat_in(self.session, "note-chat"))

        with it("should append a note line with message paths and chat pointer"):
            touched = self.work / "repo.py"
            self.chat_log.note("close_branch must push merge checkout main", [touched])
            log = (self.session.work_folder / "session.log").read_text(encoding="utf-8")
            expect(
                "note close_branch must push merge checkout main" in log
                and str(touched) in log
                and "note-chat" in log
            ).to(equal(True))

        with it("should append via append_log with loop number and chat fields"):
            call = ToolCall(request=ToolRequest(_chat_in(self.session, "append-chat")))
            result = self.session.append_log(call, "correction recorded", loop=1, paths=[str(self.work / "session.py")])
            log = (self.session.work_folder / "session.log").read_text(encoding="utf-8")
            expect(
                "appended note" in result
                and "loop 1: correction recorded" in log
                and "append-chat" in log
            ).to(equal(True))

    # (S) Session --> Record Session Action
    with context("that logs an action"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.called = self.repo
            self.work = self.repo / "work"
            self.work.mkdir()
            self.home.sessions(self.repo).switch("alpha", self.work, create=True)
            self.session = self.home.sessions(self.called).current()
            self.chat_log = self.session.log.by(_chat_in(self.session))
            self.edited = self.work / "cart.py"
            self.edited.write_text("class Cart:\n    pass\n", encoding="utf-8")

        # Every tool call from a chat the server cannot name logs this way, so a note per line in session.err grew it without end.
        with context("with no chat known"):
            with before.each:
                bare = Path(SPEC_FOLDERS.made())
                work = bare / "work"
                work.mkdir()
                self.home.sessions(bare).switch("alpha", work, create=True)
                self.bare_session = self.home.sessions(self.called).current()
                self.bare_session.log.by(None).action("sketch", [work / "x.py"])

            with it("should log the action as from no chat"):
                log = (self.bare_session.work_folder / "session.log").read_text(encoding="utf-8")
                expect(log.rstrip().endswith("x.py no-chat")).to(equal(True))

            with it("should write nothing to session.err"):
                expect((self.bare_session.work_folder / "session.err").exists()).to(equal(False))

            with context("with the server's environment naming a chat"):
                with before.each:
                    transcript = Path(SPEC_FOLDERS.made()) / "other.jsonl"
                    transcript.write_text("{}\n", encoding="utf-8")
                    os.environ.update(CDD_CONVERSATION_ID="other-chat", CDD_TRANSCRIPT_PATH=str(transcript))
                    self.bare_session.log.by(None).action("generate", [Path("y.py")])

                with after.each:
                    os.environ.pop("CDD_CONVERSATION_ID", None)
                    os.environ.pop("CDD_TRANSCRIPT_PATH", None)

                with it("should still log the action as from no chat, not the chat the environment names"):
                    log = (self.bare_session.work_folder / "session.log").read_text(encoding="utf-8")
                    expect(log.rstrip().endswith("y.py no-chat")).to(equal(True))

        with context("with paths passed in"):
            with it("should append a timestamped line that names the action and the path"):
                self.chat_log.action("sketch", [self.edited])
                log = (self.session.work_folder / "session.log").read_text(encoding="utf-8")
                expect("sketch" in log and str(self.edited) in log and "T" in log).to(equal(True))

        with context("with the practice it worked on"):
            with it("should name the practice graph root"):
                self.chat_log.action("sketch", [self.edited], [self.session.practices["bdd"].guidance.fidelities["behavior"].session_output])
                log = (self.session.work_folder / "session.log").read_text(encoding="utf-8")
                expect("bdd" in log).to(equal(True))

        with context("with rules injected from a inject rules hook"):
            with before.each:
                rules = self.session.practices["bdd"].guidance.fidelities["development"].rules
                self.session.log.injected_rules.note(rules, str(self.edited))

            with it("should log that practice, fidelity, rule, and matched file"):
                self.chat_log.action("sketch", [self.edited])
                log = (self.session.work_folder / "session.log").read_text(encoding="utf-8")
                expect(
                    "bdd development hierarchy-preservation" in log and str(self.edited) in log
                ).to(equal(True))

            with it("should omit a rule that was not injected"):
                self.chat_log.action("sketch", [self.edited])
                log = (self.session.work_folder / "session.log").read_text(encoding="utf-8")
                expect("stories-story-map" in log).to(equal(False))

        with context("with a chat transcript"):
            with it("should point at the chat id, the transcript file, and the line numbers"):
                transcript = self.work / "chat.md"
                transcript.write_text("hello\n", encoding="utf-8")
                self.session.log.by(ChatPointer("chat-1", transcript, "1-2")).action("sketch", [self.edited])
                log = (self.session.work_folder / "session.log").read_text(encoding="utf-8")
                expect("chat-1" in log and str(transcript) in log and "1-2" in log).to(equal(True))

    # (S) Session --> Select Existing Session
    with context("that is loaded from its folder"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.called = self.repo
            (self.repo / ".git").mkdir()
            self.work = self.repo / "work"
            self.work.mkdir()
            self.home.sessions(self.repo).switch("alpha", self.work, create=True)
            self.record_folder = self.home.sessions(self.called).current().record_folder

        with it("should read the repo path and the workpath from that session"):
            session = self.home.sessions(self.repo).held.load(self.record_folder)
            expect(session.checkout.root).to(equal(self.repo.resolve()))
            expect(session.workpath).to(equal(self.work.resolve()))

    # (S) Session --> Select Existing Session
    with context("with a workpath"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.called = self.repo
            (self.repo / ".git").mkdir()
            self.work = self.repo / "work"
            self.work.mkdir()
            self.home.sessions(self.repo).switch("alpha", self.work, create=True)

        with it("should keep the given workpath and take the repo root from it"):
            self.home.sessions(self.work).switch("alpha", self.work, create=True)
            session = self.home.sessions(self.called).current()
            expect(session.workpath).to(equal(self.work.resolve()))
            expect(session.checkout.root).to(equal(self.repo.resolve()))


# (E) Open Work Session
# (E) Open Named Session
# (S) Session --> Open Session Loop
with description("a loop"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.home = ExampleHome()

    with after.each:
        home = getattr(self, "home", None)
        if home is not None:
            home.close()
        self.made.remove()

    with context("that is opened"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.called = self.repo
            self.work = self.repo / "work"
            self.work.mkdir()
            self.home.sessions(self.repo).switch("alpha", self.work, create=True)
            self.first = self.home.sessions(self.called).current().log.by(None).next_loop()
            self.second = self.home.sessions(self.called).current().log.by(None).next_loop()

        with it("should take the next loop number"):
            expect(self.second.number).to(equal(self.first.number + 1))

        with it("should append the loop marker to session.log"):
            log = (self.home.sessions(self.called).current().work_folder / "session.log").read_text(encoding="utf-8")
            expect(f"--- {self.second.number}" in log).to(equal(True))

    with context("that has log entries"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.called = self.repo
            self.work = self.repo / "work"
            self.work.mkdir()
            self.home.sessions(self.repo).switch("alpha", self.work, create=True)
            self.session = self.home.sessions(self.called).current()
            chat_log = self.session.log.by(_chat_in(self.session, "loop-chat"))
            self.opened = chat_log.next_loop()
            chat_log.action("sketch", [self.work / "cart.py"])

        with it("should return the log lines for that loop number"):
            expect(any("sketch" in line for line in self.session.log.loop_at(self.opened.number).entries)).to(equal(True))

        with it("should put the loop marker line first when loaded from session.log"):
            reloaded = self.session.log.loop_at(self.opened.number)
            expect(reloaded.entries[0]).to(contain(f"--- {reloaded.number}"))

        with it("should reload log lines from session.log when accessed by loop number"):
            self.home.sessions(self.repo).switch("alpha", create=True)
            reloaded = self.home.sessions(self.called).current().log.loop_at(self.opened.number)
            expect(any("sketch" in line for line in reloaded.entries)).to(equal(True))

        with it("should read a loop with transcripts via read_loop"):
            chat = self.work / "chat.jsonl"
            chat.write_text(
                '{"role": "user", "message": {"content": [{"type": "text", "text": "loop read"}]}}\n',
                encoding="utf-8",
            )
            chat_id = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
            self.session.log.by(ChatPointer(chat_id, chat, "1")).action("validate", [self.work / "cart.py"])
            body = self.home.sessions(self.called).current().read_loop(self.opened.number)
            expect("loop read" in body and "validate" in body).to(equal(True))

        with context("that is asked for a loop it has not marked"):
            with before.each:
                self.asked = self.opened.number + 3
                try:
                    self.session.read_loop(self.asked)
                    self.refusal = None
                except LoopNotFoundError as refusal:
                    self.refusal = refusal

            with it("should refuse, naming the loop asked for and the highest loop marked"):
                expect((self.refusal.asked, self.refusal.highest_marked)).to(equal((self.asked, self.opened.number)))


# (E) Open Work Session
# (E) Record Session Log
with description("an action"):
    with after.each:
        home = getattr(self, "home", None)
        if home is not None:
            home.close()
        self.made.remove()

    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made())
        self.called = self.repo
        self.work = self.repo / "work"
        self.work.mkdir()
        self.home.sessions(self.repo).switch("alpha", self.work, create=True)
        self.session = self.home.sessions(self.called).current()
        self.chat_log = self.session.log.by(_chat_in(self.session, "action-chat"))

    # (S) Session --> Record Validation Run
    with context("that calls validate"):
        with before.each:
            self.practice = self.session.practices["bdd"].guidance.fidelities["behavior"].session_output

        with context("with a practice and a fidelity"):
            with it("should log that practice and that fidelity"):
                self.chat_log.validation(self.practice, [])
                log = (self.session.work_folder / "session.log").read_text(encoding="utf-8")
                expect(" validate Bdd behavior " in log).to(equal(True))

        with context("with a violation"):
            with it("should log the rule, the synopsis, and the correction"):
                self.chat_log.validation(self.practice, 
                    ["hierarchy-preservation synopsis: flattened tree correction: keep the nesting"],
                )
                log = (self.session.work_folder / "session.log").read_text(encoding="utf-8")
                expect("hierarchy-preservation" in log and "synopsis" in log and "correction" in log).to(
                    equal(True)
                )

    # (S) Session --> Record Session Action
    with context("that names an action"):
        with it("should log that action"):
            action = GuidanceAction(self.session)
            action._work_on("a note")
            action.run(lambda item: None, action="sketch")
            log = (self.session.work_folder / "session.log").read_text(encoding="utf-8")
            expect("sketch" in log).to(equal(True))

        with it("should log workpath and practice context for listed guidance"):
            from harness.guidance_actions import GuidanceAction

            action = GuidanceAction(self.session)
            action._work_on(["bdd"])
            action.run(lambda item: None, action="generate")
            log = (self.session.work_folder / "session.log").read_text(encoding="utf-8")
            expect("generate" in log and str(self.work) in log and "bdd" in log).to(equal(True))

        with context("with MCP host session binding like session.switch"):
            with it("should log generate and validate with practice context"):
                import os

                from harness.mcp.mcp_server import ProjectToolsets
                from cdd_guidance.actions.validate.validate import Validate

                (self.repo / ".git").mkdir(exist_ok=True)
                os.environ["CDD_REPO"] = str(self.repo.resolve())
                os.environ["CDD_PROJECT"] = str(self.work.resolve())
                ProjectToolsets(repo=self.repo, project=self.work)
                action = GuidanceAction(self.session)
                action._work_on(["bdd"])
                action.run(lambda _item: None, action="generate")
                Validate(self.session).validate(["bdd"])
                log = (self.session.work_folder / "session.log").read_text(encoding="utf-8")
                expect(
                    "generate" in log
                    and "bdd" in log
                    and " validate Bdd " in log
                ).to(equal(True))

        with context("after inject_rules records rules on the session"):
            with it("should name those rules on the next log_action line"):
                from harness.guidance.fixtures.sample_tool.sample_tool_host import (
                    SamplePracticeGuidance,
                )

                guidance = SamplePracticeGuidance(format="markdown")
                edited = self.work / "pkg" / "foo_sample_bar.py"
                edited.parent.mkdir(parents=True, exist_ok=True)
                edited.write_text("x = 1\n", encoding="utf-8")
                guidance.rules.inject_rules(
                    HookPayload({
                        "hook_event_name": "afterFileEdit",
                        "file_path": edited.as_posix(),
                        "cwd": str(self.repo),
                    })
                )
                self.chat_log.action("sketch", [edited])
                log = (self.session.work_folder / "session.log").read_text(encoding="utf-8")
                expect("sample-rule-one" in log and str(edited) in log).to(equal(True))

    with context("that names no action"):
        with it("should leave session.log unchanged"):
            log_path = self.session.work_folder / "session.log"
            before = log_path.read_text(encoding="utf-8") if log_path.is_file() else ""
            action = GuidanceAction(self.session)
            action._work_on("a note")
            action.run(lambda item: None)
            after_log = log_path.read_text(encoding="utf-8") if log_path.is_file() else ""
            expect(after_log).to(equal(before))


# (E) Open Work Session
# (E) Hold Process Session
# (S) Session --> Load Practice Guideline
with description("a practice"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.home = ExampleHome()

    with after.each:
        home = getattr(self, "home", None)
        if home is not None:
            home.close()
        self.made.remove()

    # One project for every example here, made once: each reads what the session and the calls after it answered and
    # changes nothing, and making a project on disk and switching to its session for each example took one of them past
    # the unit budget on a loaded machine (162 ms, card 301b0a3138e6).
    with context("that a practice has been invoked, then asked for by the calls after it"):
        with before.all:
            self.asked_home = ExampleHome()
            self.asked_repo = Path(SPEC_FOLDERS.made())
            # Marked as a project's root, so finding the checkout that holds it stops here instead of climbing the temp folder.
            (self.asked_repo / ".git").mkdir()
            self.asked_work = self.asked_repo / "work"
            self.asked_work.mkdir()
            Sessions.of_project(self.asked_repo).switch("alpha", self.asked_work, create=True)
            self.asked = Sessions.of_project(self.asked_repo).current()
            self.asked_practice = self.asked.practices["bdd"]
            self.asked_graph = self.asked.graph
            self.next_call = Sessions.of_project(self.asked_repo).current()
            self.next_practice = self.next_call.practices["bdd"]
            self.extending = self.asked.practices["ddd"].guidance.working_set.extended
            self.extended = self.asked.practices["clean_engineering"].guidance

        # The process lets go of the project's sessions, and with them its graph and practices, so a run of many
        # examples does not keep them to its end.
        with after.all:
            SERVED_SESSIONS.forget_under(self.asked_repo)
            shutil.rmtree(self.asked_repo, ignore_errors=True)
            self.asked_home.close()

        with it("should hold that practice's guidance in memory"):
            expect(isinstance(self.asked_practice.guidance, PracticeGuidance)).to(equal(True))

        with it("should be the one practice the session's graph holds"):
            expect(self.asked_graph.practices.held["bdd"]).to(be(self.asked_practice.guidance))

        with it("should know the session's graph"):
            expect(self.asked_practice.guidance.reading.graph).to(be(self.asked_graph))

        with it("should be the same practice the next call in the session works with"):
            expect(self.next_practice.guidance).to(be(self.asked_practice.guidance))

        with it("should hold the practice it extends from the same session"):
            expect(self.extending).to(be(self.extended))

        with it("should open its graph on its workpath"):
            expect(self.asked_practice.guidance.reading.in_graph.source_root).to(equal(str(self.asked_work.resolve())))

        with it("should be the same graph on the next call in the session"):
            expect(self.next_call.graph).to(be(self.asked_graph))

        with it("should have one output for that practice, whichever call asks"):
            expect(self.next_call.practices["bdd"]).to(be(self.asked_practice))

        with it("should return that same practice on the next ask"):
            expect(self.asked.practices["bdd"] is self.asked_practice).to(equal(True))

        with it("should list every practice CDD has, opened or not"):
            expect(sorted(practice.name for practice in self.asked.practices.every)).to(equal(["bdd", "clean_engineering", "ddd", "stories", "ux"]))

        with it("should start with the practice enabled"):
            expect(self.asked_practice.enabled).to(equal(True))

    with context("that a practice has been invoked"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            # Marked as a project's root, so finding the checkout that holds it stops here instead of climbing the temp folder.
            (self.repo / ".git").mkdir()
            self.called = self.repo
            self.work = self.repo / "work"
            self.work.mkdir()
            Sessions.of_project(self.called).switch("alpha", self.work, create=True)
            self.session = Sessions.of_project(self.called).current()
            self.opened = self.session.practices["bdd"]

        # The process lets go of the project's sessions, and with them its graph and practices, so a run of many
        # examples does not keep each one's to its end.
        with after.each:
            SERVED_SESSIONS.forget_under(self.repo)
            shutil.rmtree(self.repo, ignore_errors=True)

        # (S) Session --> Read Saved Graph When First Opened
        with context("with a class written in its workpath"):
            with before.each:
                (self.work / "order.py").write_text("class Order:\n    def place(self) -> None:\n        pass\n", encoding="utf-8")

            # A session's graph opens by names (card baf9af6cecfc): it reads a class's file when the file is opened,
            # not from a saved graph. Another process opening the session first, which builds every practice again
            # from the files, is in session_graph_heavy_spec.py.
            with it("should hold the class once the class's file is opened"):
                graph = self.session.graph
                graph.reads.open_files([self.work / "order.py"])
                practice = graph.practices.held["clean_engineering"]
                expect([node.name for node in practice.reading.in_graph.nodes()]).to(contain("Order"))

        with context("with the practice default folders"):
            with it("should point that practice's folder at its default workspace folder under workpath"):
                expect(Path(self.opened.folder).resolve()).to(equal((self.work / "src").resolve()))

        with context("with a fidelity's outputs resolved for the session"):
            with before.each:
                self.stories = self.session.practices["stories"]
                self.fidelity = self.stories.guidance.fidelities["story_map"]
                # Written by hand, as another process would, and read by the next call, which begins an answer of its own.
                self.write_overrides = lambda overrides: (
                    (self.session.record_folder / "session.json").write_text(
                        json.dumps({"name": "alpha", "outputs": overrides}), encoding="utf-8"
                    ),
                    Sessions.of_project(self.called),
                )

            with it("should put each format's file under the practice's root folder"):
                outputs = self.fidelity.session_output.written.output_paths()
                expect(outputs["markdown"]).to(equal([(self.work / ".context" / "story-map.md").resolve().as_posix()]))

            with context("whose validation reports its session output keeps"):
                with it("should save a new report in the session's reports folder"):
                    expect(self.fidelity.session_output.validation_reports.new().file.parent).to(equal(self.session.reports_folder))

                with it("should name a new report by the fidelity's slug"):
                    expect(self.fidelity.session_output.validation_reports.new().name).to(contain("stories-story-map-"))

                with it("should hold the fidelity a new report validates, rather than read it from the name"):
                    expect(self.fidelity.session_output.validation_reports.new().fidelity).to(equal(self.fidelity))

                with it("should list the reports saved there"):
                    saved = self.fidelity.session_output.validation_reports.new()
                    expect([report.file for report in self.fidelity.session_output.validation_reports.listed()]).to(equal([saved.file]))

                # Two validates of one fidelity can start in the same second; each claims a file of its own.
                with it("should give a second report made in the same second the next number"):
                    reports = self.fidelity.session_output.validation_reports
                    first, second = reports.new(), reports.new()
                    expect(second.is_newer_than(first) or first.made_at.moment != second.made_at.moment).to(equal(True))

                with it("should read when a report was made from its name"):
                    saved = self.fidelity.session_output.validation_reports.new()
                    expect(saved.name).to(contain(saved.made_at.moment.strftime("%Y%m%dT%H%M%S")))

                # A validate cut off before it saves its result, such as by its cdd server restarting, leaves the
                # report it claimed; that report must never read as a clean one.
                with it("should read a report claimed but not yet written as not finished"):
                    expect(self.fidelity.session_output.validation_reports.new().is_finished).to(equal(False))

                with it("should say in a claimed report that its validate has not finished"):
                    expect(self.fidelity.session_output.validation_reports.new().text).to(contain("not finished"))

                with it("should read an empty report, as an earlier validate claimed one, as not finished"):
                    claimed = self.fidelity.session_output.validation_reports.new()
                    claimed.file.write_text("", encoding="utf-8")
                    expect(claimed.is_finished).to(equal(False))

                with it("should read a report once its result is written as finished"):
                    claimed = self.fidelity.session_output.validation_reports.new()
                    claimed.write("# Graph rule validation\n")
                    expect(claimed.is_finished).to(equal(True))

                with it("should leave no other file beside a report once its result is written"):
                    claimed = self.fidelity.session_output.validation_reports.new()
                    claimed.write("# Graph rule validation\n")
                    expect([path.name for path in claimed.file.parent.iterdir()]).to(equal([claimed.name]))

            with context("whose file is written"):
                with it("should be read by the session's file manager, though the practice's own folder is elsewhere"):
                    (self.work / ".context").mkdir()
                    (self.work / ".context" / "story-map.md").write_text("# Map\n", encoding="utf-8")
                    expect(self.session.session_files.file_manager.read(".context/story-map.md").text).to(equal("# Map\n"))

            with context("with the repository's config naming a folder for the practice"):
                with before.each:
                    ContextConfig(self.repo).update(practice_folders={"stories": "docs/stories"})

                with it("should write the practice's files under that folder"):
                    outputs = self.fidelity.session_output.written.output_paths()
                    expect(outputs["markdown"]).to(equal([(self.work / "docs/stories/.context/story-map.md").resolve().as_posix()]))

            with context("with the repository's config naming a folder inside .context for the practice"):
                with before.each:
                    ContextConfig(self.repo).update(practice_folders={"stories": ".context/stories"})

                with it("should write the practice's documents in that folder itself"):
                    outputs = self.fidelity.session_output.written.output_paths()
                    expect(outputs["markdown"]).to(equal([(self.work / ".context" / "stories" / "story-map.md").resolve().as_posix()]))

                with it("should write the scenarios in the story_tests beside that .context"):
                    outputs = self.stories.guidance.fidelities["scenarios"].session_output.written.output_paths()
                    expect(outputs["markdown"]).to(equal([
                        (self.work / "story_tests" / "{epic}/{sub-epic}/{story_snake}_story.test.md").resolve().as_posix(),
                        (self.work / "story_tests" / "{epic}/{epic_snake}_story.test.md").resolve().as_posix(),
                    ]))

                with it("should let the session's file manager read the story tests in that story_tests"):
                    story_test = self.work / "story_tests" / "manage-orders" / "place-order" / "place-order.story.shared.py"
                    story_test.parent.mkdir(parents=True)
                    story_test.write_text("shared_stories = None\n", encoding="utf-8")
                    expect(self.session.session_files.file_manager.read("story_tests/manage-orders/place-order/place-order.story.shared.py").text).to(equal("shared_stories = None\n"))

            with context("whose session.json an older CDD wrote, naming a root folder for the practice and for a fidelity"):
                with before.each:
                    self.write_overrides({"stories": {"root": "docs/stories", "story_map": {"root": "docs/map"}}})

                with it("should write where the repository's config says, here the session's own folder"):
                    outputs = self.fidelity.session_output.written.output_paths()
                    expect(outputs["drawio"]).to(equal([(self.work / ".context/story-map.drawio").resolve().as_posix()]))

            with context("with session.json naming a file for a single-file output"):
                with before.each:
                    self.write_overrides({"stories": {"story_map": {"markdown": "our-map.md"}}})

                with it("should use that file name"):
                    outputs = self.fidelity.session_output.written.output_paths()
                    expect(outputs["markdown"]).to(equal([(self.work / ".context" / "our-map.md").resolve().as_posix()]))

                with it("should keep the declared name for the other formats"):
                    outputs = self.fidelity.session_output.written.output_paths()
                    expect(outputs["drawio"]).to(equal([(self.work / ".context" / "story-map.drawio").resolve().as_posix()]))

            with context("with session.json naming a file for a patterned output"):
                with before.each:
                    self.fidelity = self.stories.guidance.fidelities["scenarios"]
                    self.write_overrides({"stories": {"scenarios": {"python": "one-file.py"}}})

                with it("should keep the declared pattern"):
                    outputs = self.fidelity.session_output.written.output_paths()
                    expect(outputs["python"][0]).to(contain("{story_snake}_story.test.py"))

        with context("with config.json practice_folders pointing a practice at the workpath"):
            with before.each:
                ContextConfig(self.repo).update(practice_folders={"bdd": "."})
                self.home.sessions(self.repo).switch("alpha", create=True)
                self.session = self.home.sessions(self.called).current()
                self.opened = self.session.practices["bdd"]

            with it("should point that practice's folder at the workpath"):
                expect(Path(self.opened.folder).resolve()).to(equal(self.work.resolve()))

        with context("with config.json formats switching on the diagram formats for every fidelity"):
            with before.each:
                ContextConfig(self.repo).update(formats={"*": {"switched_on": ["current", "diagram"], "diagram": ["drawio", "claude_artifact"]}, "stories.scenarios": {"switched_on": ["code"], "code": ["python"]}})
                self.home.sessions(self.repo).switch("alpha", create=True)
                self.stories = self.home.sessions(self.called).current().practices["stories"]

            with it("should choose a fidelity's current group and the diagram formats it writes until the session chooses"):
                expect(self.stories.guidance.fidelities["story_map"].session_output.chosen_formats).to(equal(["markdown", "drawio", "claude_artifact"]))

            with it("should choose what the project switches on for that one fidelity over what it switches on for every fidelity"):
                expect(self.stories.guidance.fidelities["scenarios"].session_output.chosen_formats).to(equal(["python"]))

            with it("should keep what the session chooses over what the project switches on"):
                chosen = self.stories.guidance.fidelities["story_map"].session_output.choose_format("claude_artifact", False)
                expect(chosen.chosen_formats).to(equal(["markdown", "drawio"]))

        with context("with the repository's config naming a folder for the practice"):
            with before.each:
                self.custom = self.repo / "custom-bdd"
                self.custom.mkdir()
                ContextConfig(self.repo).update(practice_folders={"bdd": str(self.custom)})
                self.home.sessions(self.repo).switch("alpha", create=True)
                self.session = self.home.sessions(self.called).current()
                self.opened = self.session.practices["bdd"]

            with it("should point that practice's folder at that folder"):
                expect(Path(self.opened.folder).resolve()).to(equal(self.custom.resolve()))


    # The practice is turned off once, and every example reads what that one change saved and shows.
    with context("with a practice turned off"):
        with before.all:
            self.turned_off_home = ExampleHome()
            self.turned_off_repo = Path(SPEC_FOLDERS.made())
            (self.turned_off_repo / ".git").mkdir()
            Sessions.of_project(self.turned_off_repo).switch("alpha", self.turned_off_repo, create=True)
            self.turned_off = Sessions.of_project(self.turned_off_repo).current()
            self.turned_off.practices["ddd"].enable(False)
            self.saved = json.loads((self.turned_off.record_folder / "session.json").read_text(encoding="utf-8"))
            self.later = Sessions(self.turned_off_repo).held.load(self.turned_off.record_folder).practices["ddd"].enabled
            self.working = sorted(self.turned_off.practices.working)
            self.held = sorted(self.turned_off.graph.practices.held)
            self.shown = next(practice for practice in data_of(self.turned_off.show())["practices"]["every"] if practice["name"] == "ddd")
            self.colour = self.turned_off.practices["ddd"].guidance.colour

        with after.all:
            SERVED_SESSIONS.forget_under(self.turned_off_repo)
            shutil.rmtree(self.turned_off_repo, ignore_errors=True)
            self.turned_off_home.close()

        with it("should save it in the session's session.json"):
            expect(self.saved["practices"]["ddd"]["enabled"]).to(equal(False))

        with it("should read as turned off from the same folder later"):
            expect(self.later).to(equal(False))

        with it("should be left out of the practices switched on for the session"):
            expect(self.working).to(equal(["bdd", "clean_engineering", "stories", "ux"]))

        with it("should stay in the session's graph, which holds every practice, so switching it off builds nothing"):
            expect(self.held).to(equal(["bdd", "clean_engineering", "ddd", "stories", "ux"]))

        with it("should still be shown, turned off, so a toggle can turn it on again"):
            expect(self.shown["enabled"]).to(equal(False))

        with it("should name its own fidelities, so a page can hide their files"):
            expect(self.shown["fidelity_slugs"]).to(equal(["ddd-bounded-context", "ddd-model", "ddd-tactics"]))

        with it("should be shown in its practice's colour"):
            expect(self.shown["colour"]).to(equal(self.colour))

        with context("that is turned on again"):
            with before.all:
                self.turned_off.practices["ddd"].enable(True)
                self.working_again = sorted(self.turned_off.practices.working)

            with it("should be among the practices switched on for the session"):
                expect(self.working_again).to(equal(["bdd", "clean_engineering", "ddd", "stories", "ux"]))

    with context("with harness/guidance as the tree for clean engineering, stories, and bdd"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.called = self.repo
            self.work = self.repo / "work"
            self.work.mkdir()
            self.tree = _REPO_ROOT / "harness" / "guidance"
            self.home.sessions(self.repo).switch("alpha", self.work, create=True)
            self.session = self.home.sessions(self.called).current()
            ContextConfig(self.repo).update(practice_folders={practice: str(self.tree) for practice in ("clean_engineering", "stories", "bdd")})
            self.home.sessions(self.repo).switch("alpha", create=True)
            self.session = self.home.sessions(self.called).current()
            started = time.perf_counter()
            self.opened = [self.session.practices[name] for name in ("clean_engineering", "stories", "bdd")]
            self.elapsed = time.perf_counter() - started

        with it("should point those practices' folders at harness/guidance"):
            roots = [Path(item.folder).resolve() for item in self.opened]
            expect(all(root == self.tree.resolve() for root in roots)).to(equal(True))

        with it("should open them within 5 seconds"):
            expect(self.elapsed < 5).to(equal(True))


with description("a session with no folder of its own, on a project inside its checkout") as self:
    with before.each:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made(prefix="session-root-")).resolve()
        (self.repo / ".git").mkdir()
        self.project = self.repo / "app"
        self.project.mkdir()
        self.session = ToolCall({}, self.project).session

    with after.each:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with it("should work in the whole repository"):
        expect(self.session.work_root).to(equal(self.repo))

    with it("should keep each practice's folder under its root"):
        stories = self.session.practices["stories"]
        expect(stories.folder).to(equal(self.session.work_root / stories.guidance.default_workspace_folder))


with description("a session working in a folder of its own, holding an aggregate's files") as self:
    with before.each:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made(prefix="session-declared-")).resolve()
        (self.repo / ".git").mkdir()
        self.work = self.repo / "work"
        for name in ("client.ts", "helpers.ts"):
            (self.work / "sales" / "client").mkdir(parents=True, exist_ok=True)
            (self.work / "sales" / "client" / name).write_text("export class Client {}\n", encoding="utf-8")
        self.home.sessions(self.repo).switch("alpha", self.work, create=True)
        self.model = self.home.sessions(self.repo).current().practices["ddd"].guidance.fidelities["model"]

    with after.each:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with it("should list the file named for its aggregate's folder"):
        expect([entry.path for entry in self.model.session_output.written.files()["typescript"]]).to(equal(["work/sales/client/client.ts"]))

    with it("should find the declared file there"):
        expect(self.model.session_output.written.has_found_output()).to(equal(True))


# Main works on the whole repository, so a practice nobody gave a folder lists its documents from every .context folder,
# as its patterns already find its tests anywhere.
with description("a session working on the whole repository, whose story map is in a module's .context folder") as self:
    with before.each:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made(prefix="session-whole-")).resolve()
        (self.repo / ".git").mkdir()
        story_map = self.repo / "harness" / ".context" / "stories" / "story-map.md"
        story_map.parent.mkdir(parents=True)
        story_map.write_text("# (E) Review Work\n", encoding="utf-8")
        session = ToolCall({}, self.repo).session
        session.session_files.branch_changes.files = lambda: set()
        self.story_map = session.practices["stories"].guidance.fidelities["story_map"]

    with after.each:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with it("should list that story map as the story map's markdown"):
        expect([entry.path for entry in self.story_map.session_output.written.files()["markdown"]]).to(equal(["harness/.context/stories/story-map.md"]))

    with context("with a thin slice beside it"):
        with before.each:
            (self.repo / "harness" / ".context" / "stories" / "thin-slice.md").write_text("# Thin Slice\n", encoding="utf-8")

        with it("should list the thin slice as the story map's thin slice"):
            expect([entry.path for entry in self.story_map.session_output.written.files()["thin_slice"]]).to(contain("harness/.context/stories/thin-slice.md"))

    with context("with the project's config naming the repository's own folder for stories"):
        with before.each:
            (self.repo / ".context" / "config.json").parent.mkdir(exist_ok=True)
            (self.repo / ".context" / "config.json").write_text('{"practice_folders": {"stories": "."}}', encoding="utf-8")
            session = ToolCall({}, self.repo).session
            session.session_files.branch_changes.files = lambda: set()
            self.story_map = session.practices["stories"].guidance.fidelities["story_map"]

        with it("should still list that story map as the story map's markdown"):
            expect([entry.path for entry in self.story_map.session_output.written.files()["markdown"]]).to(equal(["harness/.context/stories/story-map.md"]))


def _changed_code_repo() -> tuple[Path, Path, list[Path]]:
    """A repository whose folder work/ holds orders/ and billing/, with the files a branch changed in orders/ and one
    beside work/: the repository, its work folder, and the changed files."""
    repo = Path(SPEC_FOLDERS.made(prefix="session-code-")).resolve()
    (repo / ".git").mkdir()
    work = repo / "work"
    changed = [work / "orders" / "order.py", work / "orders" / "order_view.tsx", work / "orders" / "notes.md", work / "orders" / "order_spec.py", work / "orders" / "order-view.spec.tsx", repo / "elsewhere.py"]
    for file in [*changed, work / "billing" / "invoice.py"]:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("x" + chr(10), encoding="utf-8")
    return repo, work, changed


def _session_changing(home: ExampleHome, repo: Path, work: Path, changed: list[Path]) -> Session:
    """The session alpha of repo working in work, whose branch changed the files changed, as home's sessions hold it."""
    home.sessions(repo).switch("alpha", work, create=True)
    session = home.sessions(repo).current()
    session.session_files.branch_changes.files = lambda: {file.resolve() for file in changed}
    return session


# A fidelity that declares a folder per module, as Clean Engineering's code does with ``{module}/``, lists all the
# production code under its roots, each file saying whether the session's branch changed it: Session files is every
# file of a fidelity, and only Changed narrows to the branch's changes (the person, 2026-12-05). Git is the boundary, so
# the branch's changes are given, not read.
with description("a session whose branch changed code in the folder it works in") as self:
    # The examples only read what the code lists, so the session lists it once here.
    with before.all:
        self.home = ExampleHome()
        self.repo, work, changed = _changed_code_repo()
        self.listed = _session_changing(self.home, self.repo, work, changed).practices["clean_engineering"].guidance.fidelities["code"].session_output.written.files()

    with after.all:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with it("should list the Python under its folder as the code's Python, the unchanged included"):
        expect([entry.path for entry in self.listed["python"]]).to(equal(["work/billing/invoice.py", "work/orders/order.py"]))

    with it("should say which of the code's files the branch changed"):
        expect({entry.path: entry.is_changed for entry in self.listed["python"]}).to(equal({"work/billing/invoice.py": False, "work/orders/order.py": True}))

    with it("should leave the Python outside its folder out of the code"):
        listed = [entry.path for entries in self.listed.values() for entry in entries]
        expect(listed).not_to(contain("elsewhere.py"))

    with it("should list the changed TypeScript, components included, as the code's TypeScript"):
        expect([entry.path for entry in self.listed["typescript"]]).to(equal(["work/orders/order_view.tsx"]))

    # Specs and tests are the acceptance tests' and the development specs' files, not production code.
    with it("should leave the changed specs out of the code"):
        listed = [entry.path for entries in self.listed.values() for entry in entries]
        expect(listed).not_to(contain("work/orders/order_spec.py"))

    # The file the fidelity declares in that folder, ``{module}/{module}.py``, is where a render writes a module's
    # classes: it is listed once among the code under the folder.
    with context("that holds a module's own file the branch changed and another's it did not"):
        with before.all:
            self.module_repo, work, _ = _changed_code_repo()
            for module in ("orders", "billing"):
                (work / module / f"{module}.py").write_text("x" + chr(10), encoding="utf-8")
            written = _session_changing(self.home, self.module_repo, work, [work / "orders" / "orders.py"]).practices["clean_engineering"].guidance.fidelities["code"].session_output.written
            self.module_files = [entry.path for entry in written.files()["python"]]
            (work / "orders" / "orders.py").unlink()
            self.has_found_output = written.has_found_output()

        with after.all:
            shutil.rmtree(self.module_repo, ignore_errors=True)

        with it("should list each module file once, the unchanged one included"):
            expect(self.module_files).to(equal(["work/billing/billing.py", "work/billing/invoice.py", "work/orders/order.py", "work/orders/orders.py"]))

        with it("should not count the unchanged module file as output the fidelity already has"):
            expect(self.has_found_output).to(equal(False))


# UX's front-end code is reviewed against the screens it was built from: its view code is Clean Engineering's code to
# review, so the files a person reviews for it are the IA's and the mockup's, the design canvas opening at its link.
# UX is read from its UX map, ux.json, so the information architecture's drawing is only rendered: it is the IA's because
# ia's render stamped it, as the graph's render stamps say, and a drawing no UX render stamped is no UX fidelity's.
_CHECKOUT_SITE_MAP = '<mxfile host="drawio-ux"><diagram name="Site Map"><mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/></root></mxGraphModel></diagram></mxfile>'


with description("a session whose UX work has an information architecture, a published design canvas, and view code") as self:
    # The examples only read what the front-end code reviews, so the session reads it once here.
    with before.all:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made(prefix="session-ux-")).resolve()
        (self.repo / ".git").mkdir()
        self.work = self.repo / "work"
        canvas = self.work / "ux" / "design-canvas"
        written = {
            self.work / "checkout" / ".context" / "information-architecture.drawio": _CHECKOUT_SITE_MAP,
            canvas / "version-1" / "project" / "canvas.json": "{}",
            canvas / "versions.json": json.dumps({"version-1": "https://claude.ai/artifact/checkout-canvas"}),
            self.work / "checkout" / "OrderView.tsx": "export function OrderView() {}",
        }
        for file, text in written.items():
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(text, encoding="utf-8")
        self.home.sessions(self.repo).switch("alpha", self.work, create=True)
        session = self.home.sessions(self.repo).current()
        site_map = self.work / "checkout" / ".context" / "information-architecture.drawio"
        session.graph.render_stamps.stamp(site_map, _CHECKOUT_SITE_MAP, RenderedBy("ux", "ia"))
        ux = session.practices["ux"]
        self.reviewed = ux.guidance.fidelities["front_end_code"].session_output.written.files_to_review()
        self.design_view = ux.design_view

    with after.all:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with it("should review the information architecture's diagram"):
        expect([entry.path for entry in self.reviewed["drawio"]]).to(contain("work/checkout/.context/information-architecture.drawio"))

    # The canvas is kept in the UX practice's root (``ux`` under the workpath by default), as story_canvas.md says.
    with it("should review the design canvas at the link it is published at"):
        expect([(entry.path, entry.link) for entry in self.reviewed["claude_artifact"]]).to(
            equal([("work/ux/design-canvas/version-1/project/canvas.json", "https://claude.ai/artifact/checkout-canvas")])
        )

    with it("should open the design view of the canvas in the UX root"):
        expect(self.design_view).to(equal("https://claude.ai/artifact/checkout-canvas"))

    with it("should leave its view code to Clean Engineering's review"):
        reviewed = [entry.path for entries in self.reviewed.values() for entry in entries]
        expect(reviewed).not_to(contain("work/checkout/OrderView.tsx"))


# A whiteboard file opens the board in Claude it was published to, whose address the file keeps in its board field;
# requested 2026-11-16: "whiteboard file entries don't open those files, they open the actual whiteboard".
def _publish(file: Path, board: str) -> None:
    """Keep board in the whiteboard file at file as the board it was published to, as render.record_board does."""
    file.write_text(Whiteboard.published_to(file.read_text(encoding="utf-8"), board), encoding="utf-8")


with description("a session whose story map is drawn on a whiteboard") as self:
    with before.each:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made(prefix="session-whiteboard-")).resolve()
        (self.repo / ".git").mkdir()
        self.work = self.repo / "work"
        (self.work / ".context").mkdir(parents=True)
        (self.work / ".context" / "story-map.whiteboard").write_text(Whiteboard("Story Map").save(), encoding="utf-8")
        self.home.sessions(self.repo).switch("alpha", self.work, create=True)
        self.story_map = self.home.sessions(self.repo).current().practices["stories"].guidance.fidelities["story_map"]

    with after.each:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with context("that was published to a board"):
        with before.each:
            _publish(self.work / ".context" / "story-map.whiteboard", "https://claude.ai/artifact/story-board")

        with it("should list the whiteboard file at its board's address"):
            expect([(entry.path, entry.link) for entry in self.story_map.session_output.written.files()["claude_artifact"]]).to(
                equal([("work/.context/story-map.whiteboard", "https://claude.ai/artifact/story-board")])
            )

    with context("that was never published"):
        with it("should list the whiteboard file at no address"):
            expect([entry.link for entry in self.story_map.session_output.written.files()["claude_artifact"]]).to(equal([""]))

    # A board regenerated after people edited the first one is published as a new version beside it
    # (story-map.version-2.whiteboard), so their edits survive; requested 2026-11-18: "no whiteboard link there for
    # story map at all" while the Files app still opened version 1.
    with context("that was regenerated as a later version"):
        with before.each:
            first, second = self.work / ".context" / "story-map.whiteboard", self.work / ".context" / "story-map.version-2.whiteboard"
            second.write_text(Whiteboard("Story Map").save(), encoding="utf-8")
            _publish(first, "https://claude.ai/artifact/story-board")
            _publish(second, "https://claude.ai/artifact/story-board-2")

        with it("should list the latest version at its board's address"):
            expect([(entry.path, entry.link) for entry in self.story_map.session_output.written.files()["claude_artifact"]]).to(
                equal([("work/.context/story-map.version-2.whiteboard", "https://claude.ai/artifact/story-board-2")])
            )


class _GuidanceProject:
    """A project of its own, in a cdd home of its own, whose session alpha is switched to and selects Discovery and
    Stories: what a context makes once in its before.all, so its examples read what one press left instead of each
    paying the switch, the selection and the press again, 50 to 100 ms that put examples over the unit budget."""

    def __init__(self) -> None:
        self._home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made(prefix="session-guidance-")).resolve()
        (self.repo / ".git").mkdir()
        (self.repo / "work").mkdir()
        sessions = self._home.sessions(self.repo)
        sessions.switch("alpha", self.repo / "work", create=True)
        self.session = sessions.current()
        self.session.guidance.select(["discovery"], ["stories"], None)

    def close(self) -> None:
        shutil.rmtree(self.repo, ignore_errors=True)
        self._home.close()


# The chat bar's stage buttons, practice dots, and format chips, and the Files app's toggles, are one selection the
# session holds; every change raises its version, which a page waits on.
with description("a session's guidance selection") as self:
    with before.each:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made(prefix="session-guidance-")).resolve()
        (self.repo / ".git").mkdir()
        (self.repo / "work").mkdir()
        # One Sessions switches and answers the session, so its practices are made once, not again for a second Sessions.
        sessions = self.home.sessions(self.repo)
        sessions.switch("alpha", self.repo / "work", create=True)
        self.session = sessions.current()

    with after.each:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with it("should name its repository, branch, and root, as a page heads them"):
        expect([self.session.repo_name, self.session.branch, self.session.root]).to(equal([self.repo.name, "alpha", str((self.repo / "work").resolve())]))

    # Reported 2026-11-18 (Nov 18 demo): the Files app's This session lists what the branch changed, and a plain folder
    # has no branch, so the page falls back to the session's own files there.
    with it("should say it works in no git repository when its project is a plain folder"):
        expect(self.session.is_repository).to(equal(False))

    with context("that nothing has selected yet"):
        with it("should have no stage chosen"):
            expect(self.session.guidance_selection().is_stage_chosen).to(equal(False))

        with it("should have every practice selected, as the session works on each until one is turned off"):
            expect(all(practice.enabled for practice in self.session.guidance_selection().practices)).to(equal(True))

    # Requested 2026-11-16: "make sure design canvas is a filter option for UX". Since CDR 0006 the design canvas is the
    # Claude artifact the UX mockup draws, filtered as a diagram.
    with context("that has Specification and UX selected"):
        with it("should offer the design canvas the UX mockup writes under the diagram filter"):
            self.session.guidance.select(["specification"], ["ux"], None)
            selected = self.session.guidance
            expect([name for format in selected.formats["diagram"] for name in format.used]).to(contain("claude_artifact"))

    # Reported 2026-12-06 (issue #144): pressing code on the chat bar was refused as a whole because scenarios held python
    # as its only format. The chip is a filter, so the press flips it whatever that check finds.
    with context("that has Specification and Stories selected, with scenarios holding python alone"):
        with before.each:
            self.session.guidance.select(["specification"], ["stories"], None)
            scenarios = self.session.practices["stories"].guidance.fidelities.entries["scenarios"].session_output
            scenarios.choose_formats(["python"], True)
            scenarios.choose_formats(["markdown"], False)

        with context("that has the code chip pressed off"):
            with it("should raise nothing"):
                expect(lambda: self.session.toggle_guidance("format", "code")).not_to(raise_error(Exception))

            with it("should read the code chip as not chosen"):
                self.session.toggle_guidance("format", "code")
                chips = {name: name in self.home.sessions(self.repo).current().guidance_selection().formats.enabled for name in self.home.sessions(self.repo).current().guidance_selection().formats.names}
                expect(chips["code"]).to(equal(False))

            with it("should read the code chip as chosen again when pressed again"):
                self.session.toggle_guidance("format", "code")
                self.session.toggle_guidance("format", "code")
                chips = {name: name in self.home.sessions(self.repo).current().guidance_selection().formats.enabled for name in self.home.sessions(self.repo).current().guidance_selection().formats.names}
                expect(chips["code"]).to(equal(True))

            # Reported 2026-12-07 (issue #146): the chip switches, and a fidelity whose only format is in the group keeps it.
            with it("should keep python chosen for the scenarios, its only format"):
                self.session.toggle_guidance("format", "code")
                expect(self.home.sessions(self.repo).current().practices["stories"].guidance.fidelities.entries["scenarios"].session_output.chosen_formats).to(equal(["python"]))

            with it("should leave python out of the command the play button runs"):
                self.session.toggle_guidance("format", "code")
                expect(self.home.sessions(self.repo).current().guidance_selection().command("generate")).not_to(contain("python"))

    # Reported 2026-12-07 (issue #146): with every stage and practice switched off the chat bar covers every fidelity, and
    # pressing the code chip off was refused because the UX mockup writes only html. Every press of a chip switches it, and
    # each fidelity whose formats cannot follow keeps them. The stages are switched off here, not left unchosen: a process
    # that loads the board shows the stage the session's ticket stands in until stages are chosen (card e5301884d7eb).
    with context("that has every stage and practice switched off and the code chip pressed on and off"):
        with before.each:
            self.session.guidance.select([], [], None)
            self.session.toggle_guidance("format", "code")
            self.selected = self.session.toggle_guidance("format", "code")

        with it("should turn the code chip off"):
            expect({name: name in self.selected.formats.enabled for name in self.selected.formats.names}["code"]).to(equal(False))

        with it("should keep html chosen for the UX mockup, its only format"):
            expect(self.home.sessions(self.repo).current().practices["ux"].guidance.fidelities.entries["mockup"].session_output.chosen_formats).to(equal(["html"]))

        with it("should still switch a stage pressed next"):
            expect([stage.name for stage in self.session.toggle_guidance("stage", "discovery").stages if stage.is_selected]).to(equal(["discovery"]))

        with it("should still switch a practice pressed next"):
            expect([practice.name for practice in self.session.toggle_guidance("practice", "ux").practices if practice.enabled]).to(equal(["ux"]))

    # Requested 2026-12-07 (issue #146): "toggles need to be independant of the filtering if the filter fails for ny
    # reason the chips still need to toggle". A press records the chip, stage or practice first; changing each fidelity's
    # formats comes after it and never undoes it, so the play button runs on what the chips show.
    # The press is made once for the context's examples, in a project of its own (_GuidanceProject), read through the
    # session it was made in; the example that presses again runs last.
    with context("that has Discovery and Stories selected, with the fidelities' formats failing to change"):
        with before.all:
            self.pressed_project = _GuidanceProject()
            self.pressed = self.pressed_project.session
            self.failing = patch.object(Formats, "_chosen_by_fidelity", side_effect=RuntimeError("the formats did not change"))
            self.failing.start()
            self.selected = self.pressed.toggle_guidance("format", "diagram")

        with after.all:
            self.failing.stop()
            self.pressed_project.close()

        with it("should turn the diagram chip on"):
            expect({name: name in self.selected.formats.enabled for name in self.selected.formats.names}["diagram"]).to(equal(True))

        with it("should keep the story map's formats as they were"):
            expect(self.pressed.practices["stories"].guidance.fidelities.entries["story_map"].session_output.chosen_formats).to(equal(["markdown"]))

        with it("should name the diagram's formats in the command the play button runs"):
            expect(self.pressed.guidance_selection().command("generate")).to(contain("drawio"))

        with it("should still switch a stage pressed next"):
            expect([stage.name for stage in self.pressed.toggle_guidance("stage", "specification").stages if stage.is_selected]).to(equal(["discovery", "specification"]))

    with context("that has Discovery and Stories selected"):
        with before.each:
            self.session.guidance.select(["discovery"], ["stories"], None)
            self.selected = self.session.guidance

        with it("should cover Stories' Discovery fidelity alone"):
            expect(self.selected.fidelities).to(equal(["stories-story-map"]))

        with it("should turn every other practice off for the session"):
            expect(self.session.practices["ddd"].enabled).to(equal(False))

        with it("should raise the version once"):
            expect(self.selected.version).to(equal(1))

        with it("should keep the stages for the next read"):
            expect([stage.name for stage in self.home.sessions(self.repo).current().guidance_selection().stages if stage.is_selected]).to(equal(["discovery"]))

        # A press names one stage, practice, or format group; the session works out the selection it leaves.
        with context("that has Specification pressed"):
            with before.each:
                self.selected = self.session.toggle_guidance("stage", "specification")

            with it("should select Specification beside Discovery"):
                expect([stage.name for stage in self.selected.stages if stage.is_selected]).to(equal(["discovery", "specification"]))

            with it("should raise the version once more"):
                expect(self.selected.version).to(equal(2))

        with context("that has Stories pressed"):
            with it("should turn Stories off, leaving no practice selected"):
                expect([practice.name for practice in self.session.toggle_guidance("practice", "stories").practices if practice.enabled]).to(equal([]))

        # Reported 2026-11-26 (pip-1): two presses at the same moment, from two chats or the chat bar and the Files app,
        # each worked out the selection from what it read before the other wrote, so the second put the first back.
        # Both presses are made once for the context's examples, in a project of its own (_GuidanceProject); the
        # examples read the file both wrote through a chat's session read anew.
        with context("that has two format chips pressed at the same moment"):
            with before.all:
                self.pressed_project = _GuidanceProject()
                session = self.pressed_project.session
                other_chat = Sessions(self.pressed_project.repo).current()
                record = session.record
                write = record.update
                pressed = []

                def pressed_by_the_other_chat_first(change, said) -> None:
                    if not pressed:
                        pressed.append(other_chat.toggle_guidance("format", "diagram"))
                    write(change, said)

                record.update = pressed_by_the_other_chat_first
                session.toggle_guidance("format", "markdown")
                record.update = write
                self.read_anew = Sessions(self.pressed_project.repo).current().guidance_selection()

            with after.all:
                self.pressed_project.close()

            with it("should keep both presses, diagram on and markdown off"):
                chips = {name: name in self.read_anew.formats.enabled for name in self.read_anew.formats.names}
                expect(chips).to(equal({"diagram": True, "markdown": False}))

            # Each format belongs to one fidelity; the chips are its names, those on, the master made and those leading.
            with it("should send the session's formats with each fidelity's format"):
                expect((sorted(data_of(self.read_anew.formats)), sorted(data_of(self.read_anew.formats.every[0])))).to(equal((
                    ["enabled", "every", "leading", "master", "names"], ["behind", "enabled", "failure", "fidelity", "master", "name", "used"])))

        with context("that has a part pressed there is none of"):
            with it("should refuse it, naming the parts"):
                expect(lambda: self.session.toggle_guidance("colour", "red")).to(raise_error(UnknownSelectionPart))

        # Reported 2026-12-06 (issue #144): a format chip is a filter, and pressing it always flips it. Whether a fidelity
        # still has a format chosen is a check of its own, so it never refuses the press.
        with context("that has the story map's only chosen format pressed off"):
            with before.each:
                self.session.toggle_guidance("format", "markdown")

            with it("should turn the markdown chip off"):
                chips = {name: name in self.home.sessions(self.repo).current().guidance_selection().formats.enabled for name in self.home.sessions(self.repo).current().guidance_selection().formats.names}
                expect(chips["markdown"]).to(equal(False))

            with it("should turn the markdown chip on again when pressed again"):
                self.session.toggle_guidance("format", "markdown")
                chips = {name: name in self.home.sessions(self.repo).current().guidance_selection().formats.enabled for name in self.home.sessions(self.repo).current().guidance_selection().formats.names}
                expect(chips["markdown"]).to(equal(True))

            # Reported 2026-12-07 (issue #146): leaving the story map no format at all is what pip-4 fixed, so it keeps it.
            with it("should keep markdown chosen for the story map"):
                expect(self.home.sessions(self.repo).current().practices["stories"].guidance.fidelities.entries["story_map"].session_output.chosen_formats).to(equal(["markdown"]))

            with it("should leave markdown out of the command the play button runs"):
                expect(self.home.sessions(self.repo).current().guidance_selection().command("generate")).not_to(contain("markdown"))

            with it("should name markdown again in that command when pressed again"):
                self.session.toggle_guidance("format", "markdown")
                expect(self.home.sessions(self.repo).current().guidance_selection().command("generate")).to(contain("format=markdown"))

        # Reported 2026-11-26 (pip-2): a name no chip, practice or stage has changed nothing, yet raised the version and
        # answered as if the press landed.
        with context("that has a name pressed that no chip, practice or stage has"):
            with it("should refuse a format no chip stands for, naming the chips"):
                expect(lambda: self.session.toggle_guidance("format", "drawio")).to(raise_error(UnknownFormatError, contain("diagram, markdown")))

            with it("should refuse a practice by any name but its key"):
                expect(lambda: self.session.toggle_guidance("practice", "Stories")).to(raise_error(UnknownSelectionName))

            with it("should refuse a stage by its title"):
                expect(lambda: self.session.toggle_guidance("stage", "Discovery")).to(raise_error(UnknownSelectionName))

            with it("should leave the version as it was"):
                try:
                    self.session.toggle_guidance("format", "astrology")
                except UnknownFormatError:
                    pass
                expect(self.home.sessions(self.repo).current().guidance_selection().version).to(equal(1))

        # The one place a command and its format= are written.
        with context("that writes the command an action runs on the fidelities selected"):
            with it("should name the fidelities and the session"):
                expect(self.selected.command("validate")).to(equal(f"/actions-validate stories-story-map session={self.session.session_file_from_project}"))

            with it("should name the formats chosen for an action that takes them, the story map's markdown by default"):
                expect(self.selected.command("generate")).to(end_with(" format=markdown"))

            with it("should name the same chosen formats for sketch, iterate and document as for generate"):
                expect([self.selected.command(action).rsplit(" ", 1)[-1] for action in ("sketch", "iterate", "document")]).to(equal(["format=markdown"] * 3))

            with it("should name no format while no chip is chosen for every fidelity selected"):
                self.session.toggle_guidance("practice", "ux")
                expect(self.session.guidance.command("generate")).not_to(contain("format="))

            with it("should name no format for an action that takes none"):
                expect(self.selected.command("validate")).not_to(contain("format="))

            with it("should answer a command for every action run on a fidelity"):
                expect(list(self.selected.commands)).to(equal(["partition", "generate", "validate", "iterate", "sketch", "render", "document"]))

        with context("that has every stage turned off"):
            with before.each:
                self.session.guidance.select([], None, None)

            with it("should keep the stages chosen"):
                expect(self.selected.is_stage_chosen).to(equal(True))

            with it("should cover Stories' fidelities of every stage, as no stage filter"):
                expect(self.selected.fidelities).to(equal(["stories-story-map", "stories-scenarios", "stories-acceptance-tests", "stories-hardening"]))

        with context("that has every practice turned off"):
            with before.each:
                self.session.guidance.select(None, [], None)

            with it("should cover every practice's Discovery fidelity, as no practice filter"):
                expect(self.selected.fidelities).to(equal(["stories-story-map", "ddd-bounded-context", "ux-ia", "clean-engineering-modules", "bdd-behavior"]))

    with context("that a page waits on at version 0"):
        with it("should answer at once once the selection is past it"):
            self.session.toggle_guidance("stage", "discovery")
            expect(self.session.guidance_selection_after(0).version).to(equal(1))

        with it("should answer as soon as another call changes the selection"):
            changer = threading.Timer(0.01, lambda: self.home.sessions(self.repo).current().guidance.select(["specification"], None, None))
            changer.start()
            answered = self.session.guidance_selection_after(0)
            changer.join()
            expect([stage.name for stage in answered.stages if stage.is_selected]).to(equal(["specification"]))


# (E) Open Work Session
# (S) Session --> Switch Session
with description("a session on an MCP host whose CDD_REPO is the CDD checkout, not the project"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self._prior_repo = os.environ.get("CDD_REPO")
        self._prior_project = os.environ.get("CDD_PROJECT")
        self.home = ExampleHome()
        self.cdd = Path(SPEC_FOLDERS.made(prefix="checkout-"))
        (self.cdd / ".git").mkdir()
        self.home.sessions(self.cdd).switch("overlay", Path.home(), create=True)
        self.project = Path(SPEC_FOLDERS.made(prefix="project-"))
        (self.project / ".git").mkdir()
        os.environ["CDD_REPO"] = str(self.cdd)
        os.environ["CDD_PROJECT"] = str(self.project)

    with after.each:
        for key, prior in (("CDD_REPO", self._prior_repo), ("CDD_PROJECT", self._prior_project)):
            if prior is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = prior
        home = getattr(self, "home", None)
        if home is not None:
            home.close()
        self.made.remove()

    with context("with a session named on the project"):
        with before.each:
            self.home.sessions(self.project).switch("beta", self.project, create=True)

        with it("should bind the project's session, not the CDD checkout's"):
            session = self.home.sessions(self.project).current()
            expect(session.name).to(equal("beta"))
            expect(session.record_folder).to(equal(self.project.resolve() / ".sessions" / "beta"))
            expect(session.workpath).to(equal(self.project.resolve()))

        with it("should give the project's session folder"):
            expect(self.home.sessions(self.project).current().record_folder).to(equal(self.project.resolve() / ".sessions" / "beta"))

        with it("should append log notes to the project's session log"):
            session = self.home.sessions(self.project).current()
            session.append_log(ToolCall(request=ToolRequest(_chat_in(session, "project-chat"))), "project note", loop=1)
            log = (self.project / ".sessions" / "beta" / "session.log").read_text(encoding="utf-8")
            cdd_log = self.cdd / ".sessions" / "overlay" / "session.log"
            cdd_text = cdd_log.read_text(encoding="utf-8") if cdd_log.is_file() else ""
            expect("project note" in log and "project note" not in cdd_text).to(equal(True))

        with it("should mark loops on the project's session log"):
            session = self.home.sessions(self.project).current()
            session.mark_loop(ToolCall(request=ToolRequest(_chat_in(session, "project-loop-chat"))))
            log = (self.project / ".sessions" / "beta" / "session.log").read_text(encoding="utf-8")
            expect("--- " in log).to(equal(True))

        with it("should close the project's session and leave the CDD checkout's current"):
            self.home.sessions(self.project).current().close(ToolCall())
            expect(WorkState(self.project).session).to(equal(""))
            expect(WorkState(self.cdd).session).to(equal("overlay"))

        with it("should bind the project's session when the MCP host dispatches"):
            from harness.mcp.mcp_server import McpHost

            host = McpHost.from_refs(
                ("space.session.session:Session",),
                repo=str(self.cdd),
                project=str(self.project),
            )
            session = self.home.sessions(self.project).current()
            transcript = _chat_in(session, "project-dispatch-chat").transcript
            host.dispatch("session.mark_loop", {"session": session.session_file_from_project, **_chat_arguments("project-dispatch-chat", transcript)})
            log = (self.project / ".sessions" / "beta" / "session.log").read_text(encoding="utf-8")
            expect("tool session.mark_loop" in log).to(equal(True))

    with context("with no session named on the project"):
        with it("should be in the main session"):
            expect(self.home.sessions(self.project).current().name).to(equal("main"))

        with it("should keep the main session in the project's main session folder"):
            expect(self.home.sessions(self.project).current().record_folder).to(equal(self.project.resolve() / ".sessions" / "main"))

        with it("should work on the whole repository"):
            expect(self.home.sessions(self.project).current().workpath).to(equal(self.project.resolve()))

        with it("should give the project's main session folder"):
            expect(self.home.sessions(self.project).current().record_folder).to(equal(self.project.resolve() / ".sessions" / "main"))

        with it("should leave the session unnamed in .sessions/session.json"):
            self.home.sessions(self.project).current()
            expect(WorkState(self.project).session).to(equal(""))


with description("a session switched to without a name"):
    with before.each:
        self.home = ExampleHome()

    with after.each:
        self.home.close()

    with context("with nothing saved in .sessions/session.json"):
        with before.each:
            self.repo = Path(SPEC_FOLDERS.made())
            self.called = self.repo

        with after.each:
            shutil.rmtree(self.repo, ignore_errors=True)

        with it("should refuse to switch"):
            expect(lambda: self.home.sessions(self.repo).switch()).to(raise_error(SessionNameRequiredError))




def open_beside(spec, ticket: str, branch: str, recorded: bool = True) -> None:
    """Another open ticket, ticket, working on branch in a worktree of its own kept in ``spec.others``, its branch
    recorded as the board's open records it, unless recorded is false: a chat the desktop app started has a worktree
    before any open records it. Git makes the worktree, as another process, so a new answer begins once it is made."""
    spec.home.sessions(spec.repo).create(ticket)
    spec.held.add_worktree(branch, spec.others / branch.replace("/", "-"))
    spec.home.begin_answer()
    if recorded:
        spec.home.sessions(spec.repo).named(ticket).record.update(lambda fields: setattr(fields, "branch", branch), f"branch {branch}")


def unreadable(spec, folder: str) -> None:
    """The record in folder, from the project, left half written, as a writer killed partway leaves it."""
    (spec.repo / folder / "session.json").write_text("{ half written", encoding="utf-8")


def record_opening(spec, ticket: str, branch: str, worktree: Path) -> None:
    """The ticket's record names branch and worktree, as SessionCheckout.record_opened writes them when it opens there."""

    def opened(fields) -> None:
        fields.branch = branch
        fields.worktree = str(worktree)

    spec.home.sessions(spec.repo).named(ticket).record.update(opened, f"branch {branch}, worktree {worktree}")


def record_branch(spec, ticket: str, branch: str) -> None:
    """The open or closed ticket's record names branch as its own, as the board's open records it."""
    spec.home.sessions(spec.repo).named(ticket).record.update(lambda fields: setattr(fields, "branch", branch), f"branch {branch}")


class LoggedWarnings(logging.Handler):
    """The warnings one logger writes while the block runs, as text."""

    def __init__(self, logger_name: str) -> None:
        super().__init__(logging.WARNING)
        self._logger = logging.getLogger(logger_name)
        self.text = ""

    def emit(self, record: logging.LogRecord) -> None:
        self.text += record.getMessage() + "\n"

    def __enter__(self) -> "LoggedWarnings":
        self._logger.addHandler(self)
        return self

    def __exit__(self, *failure) -> None:
        self._logger.removeHandler(self)


def linked(link: Path, folder: Path) -> None:
    """A link at link to folder: a junction on Windows, which needs no right to make, else a symbolic link."""
    if sys.platform == "win32":
        import _winapi
        _winapi.CreateJunction(str(folder.resolve()), str(link))
    else:
        link.symlink_to(folder.resolve(), target_is_directory=True)


def unlinked(link: Path) -> None:
    """The link at link taken away, leaving the folder it led to."""
    if sys.platform == "win32":
        os.rmdir(link)
    else:
        link.unlink()


# A ticket whose own branch is checked out in no worktree works in the repository's own folder: the worktree of another
# open ticket, whose branch only holds its name as a word, is that ticket's, and a session that took it would read and
# write that ticket's log and handoffs. The desktop app's branch made for the ticket, claude/<name>-<suffix>, is the
# ticket's own while no other open ticket owns it.
# Git makes each worktree and branch here, as the desktop app or another chat does: another process, so each context
# begins a new answer once git has made them (ExampleHome.begin_answer), as the next call would.
with description("a ticket's session whose own branch is checked out in no worktree") as self:
    with before.each:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made()).resolve()
        self.held = MockGit(self.repo)
        self.held.make_clone()
        self.others = Path(SPEC_FOLDERS.made()).resolve()
        self.home.sessions(self.repo).create("alpha")

    with after.each:
        self.home.close()
        shutil.rmtree(self.others, ignore_errors=True)
        shutil.rmtree(self.repo, ignore_errors=True)

    with context("beside another open ticket whose name holds its own"):
        with before.each:
            open_beside(self, "alpha-2", "alpha-2")

        with it("should have no worktree of its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree).to(equal(None))

        with it("should keep its work beside its record"):
            expect(self.home.sessions(self.repo).named("alpha").work_folder).to(equal(self.repo / ".sessions" / "alpha"))

    with context("beside the desktop app's branch of another open ticket whose name holds its own"):
        with before.each:
            open_beside(self, "alpha-2", "claude/alpha-2-cef4bc")

        with it("should have no worktree of its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree).to(equal(None))

    with context("beside another open ticket that recorded a branch holding its name"):
        with before.each:
            open_beside(self, "gamma", "claude/alpha-cef4bc")

        with it("should have no worktree of its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree).to(equal(None))

    # A ticket's name held more fully by another's is that ticket's even before its record names its branch.
    with context("beside another open ticket whose name holds its own, that recorded no branch yet"):
        with before.each:
            open_beside(self, "alpha-2", "alpha-2", recorded=False)

        with it("should have no worktree of its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree).to(equal(None))

    with context("beside the desktop app's branch of another open ticket whose name holds its own, that recorded no branch yet"):
        with before.each:
            open_beside(self, "alpha-2", "claude/alpha-2-cef4bc", recorded=False)

        with it("should have no worktree of its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree).to(equal(None))

    # A ticket closed with its worktree kept still owns its branch: the open ticket would read and write in the closed
    # one's folder.
    with context("beside a closed ticket whose name holds its own, whose worktree its close kept"):
        with before.each:
            open_beside(self, "alpha-2", "alpha-2")
            self.home.sessions(self.repo).named("alpha-2").folder.move_to_closed()

        with it("should have no worktree of its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree).to(equal(None))

    with context("beside a closed ticket that recorded a branch holding its name, whose worktree its close kept"):
        with before.each:
            open_beside(self, "gamma", "claude/alpha-cef4bc")
            self.home.sessions(self.repo).named("gamma").folder.move_to_closed()

        with it("should have no worktree of its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree).to(equal(None))

    # Whose a branch holding the name of a ticket whose record nobody can read is cannot be told, so nobody takes it; a
    # record nobody can read leaves every other branch as it was.
    with context("beside another open ticket whose record nobody can read, whose name the branch holds"):
        with before.each:
            open_beside(self, "alpha-2", "claude/alpha-2-cef4bc", recorded=False)
            unreadable(self, ".sessions/alpha-2")

        with it("should have no worktree of its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree).to(equal(None))

    with context("beside another open ticket whose record nobody can read, and the desktop app's branch made for it"):
        with before.each:
            self.home.sessions(self.repo).create("gamma")
            unreadable(self, ".sessions/gamma")
            self.worktree = self.others / "claude-alpha-cef4bc"
            self.held.add_worktree("claude/alpha-cef4bc", self.worktree)
            self.home.begin_answer()

        with it("should take that branch's worktree as its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree.root).to(equal(self.worktree))

    with context("beside a closed ticket whose record nobody can read, and the desktop app's branch made for it"):
        with before.each:
            self.home.sessions(self.repo).create("gamma")
            self.home.sessions(self.repo).named("gamma").folder.move_to_closed()
            unreadable(self, ".sessions/_complete/gamma")
            self.worktree = self.others / "claude-alpha-cef4bc"
            self.held.add_worktree("claude/alpha-cef4bc", self.worktree)
            self.home.begin_answer()

        with it("should take that branch's worktree as its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree.root).to(equal(self.worktree))

    # An open ticket's claim wins over a closed one's: the closed ticket's work is done, the open one's is going on.
    with context("whose own record names a branch a closed ticket's record names too"):
        with before.each:
            open_beside(self, "gamma", "claude/alpha-cef4bc")
            self.home.sessions(self.repo).named("gamma").folder.move_to_closed()
            record_branch(self, "alpha", "claude/alpha-cef4bc")

        with it("should take that branch's worktree as its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree.root).to(equal(self.others / "claude-alpha-cef4bc"))

    with context("beside a closed ticket that recorded the branch named as it"):
        with before.each:
            open_beside(self, "gamma", "alpha")
            self.home.sessions(self.repo).named("gamma").folder.move_to_closed()

        with it("should take that branch's worktree as its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree.root).to(equal(self.others / "alpha"))

    with context("whose own record names a branch that holds no ticket's name"):
        with before.each:
            self.held.add_worktree("claude/zeta-cef4bc", self.others / "claude-zeta-cef4bc")
            self.home.begin_answer()
            record_branch(self, "alpha", "claude/zeta-cef4bc")

        with it("should still count that branch as its own"):
            names = [branch.name for branch in self.home.sessions(self.repo).named("alpha").checkout.candidate_branches]
            expect(names).to(equal(["claude/zeta-cef4bc"]))

    # Two records naming one branch leave it to the ticket it is named for, or whose name it holds most fully, so that
    # ticket keeps it and its worktree, and opening the other records its own branch: neither is left stuck.
    with context("whose own record names a branch and worktree another open ticket's record names too"):
        with before.each:
            self.worktree = self.others / "claude-alpha-cef4bc"
            self.held.add_worktree("claude/alpha-cef4bc", self.worktree)
            self.home.begin_answer()
            self.home.sessions(self.repo).create("gamma")
            record_opening(self, "gamma", "claude/alpha-cef4bc", self.worktree)
            record_opening(self, "alpha", "claude/alpha-cef4bc", self.worktree)

        with it("should keep the worktree as its own, since the branch holds its name"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree.root).to(equal(self.worktree))

        with it("should leave the other ticket no worktree"):
            expect(self.home.sessions(self.repo).named("gamma").checkout.own_worktree).to(equal(None))

        with it("should answer that branch as its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.branch.name).to(equal("claude/alpha-cef4bc"))

        with it("should not answer that branch as the other ticket's"):
            expect(self.home.sessions(self.repo).named("gamma").checkout.branch.name).to(equal("gamma"))

        with it("should say nothing of its branch"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.branch_refused).to(equal(""))

        with it("should log no clash"):
            with LoggedWarnings("space.session.branch_owners") as logged:
                self.home.sessions(self.repo).listing.branch_owners()
            expect(logged.text).to(equal(""))

    # Two records naming a branch named for neither, nor holding either's name, leave it nobody's: a chat there works
    # on neither, and the clash is logged once while it stands.
    with context("whose own record names a branch and worktree named for neither, that another open ticket's record names too"):
        with before.each:
            self.worktree = self.others / "claude-shared-cef4bc"
            self.held.add_worktree("claude/shared-cef4bc", self.worktree)
            self.home.begin_answer()
            self.home.sessions(self.repo).create("gamma")
            record_opening(self, "gamma", "claude/shared-cef4bc", self.worktree)
            record_opening(self, "alpha", "claude/shared-cef4bc", self.worktree)

        with it("should have no worktree of its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree).to(equal(None))

        with it("should leave the other ticket no worktree either"):
            expect(self.home.sessions(self.repo).named("gamma").checkout.own_worktree).to(equal(None))

        with it("should still answer the branch named as it"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.branch.name).to(equal("alpha"))

        with it("should still count no branch as its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.candidate_branches).to(equal([]))

        with it("should log the branch both records name once while they both name it"):
            sessions = self.home.sessions(self.repo)
            with LoggedWarnings("space.session.branch_owners") as logged:
                sessions.answers.begin()
                sessions.named("alpha").checkout.own_worktree
                sessions.named("gamma").checkout.own_worktree
                sessions.answers.begin()
                sessions.named("alpha").checkout.own_worktree
            expect([line for line in logged.text.splitlines() if "claude/shared-cef4bc" in line]).to(have_len(1))

        with it("should log the branch both records name as soon as the records are read"):
            sessions = self.home.sessions(self.repo)
            with LoggedWarnings("space.session.branch_owners") as logged:
                sessions.listing.branch_owners()
            expect(logged.text).to(contain("claude/shared-cef4bc"))

    # Closed records that clash over the branch named as an open ticket leave it that ticket's, so nothing is withheld.
    with context("beside two closed tickets whose records name the branch named as it"):
        with before.each:
            self.worktree = self.others / "alpha"
            self.held.add_worktree("alpha", self.worktree)
            self.home.begin_answer()
            for closed in ("gamma", "delta"):
                folder = self.repo / ".sessions" / "_complete" / closed
                folder.mkdir(parents=True)
                (folder / "session.json").write_text(json.dumps({"name": closed, "branch": "alpha"}), encoding="utf-8")

        with it("should still take that branch's worktree as its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree.root).to(equal(self.worktree))

        with it("should log no clash"):
            with LoggedWarnings("space.session.branch_owners") as logged:
                self.home.sessions(self.repo).listing.branch_owners()
            expect(logged.text).to(equal(""))

    # A ticket opened again keeps its closed namesake's record beside it: the open one's record is the one that counts.
    with context("opened again on its branch, beside its closed namesake whose record names the same branch"):
        with before.each:
            self.worktree = self.others / "alpha"
            self.held.add_worktree("alpha", self.worktree)
            self.home.begin_answer()
            closed = self.repo / ".sessions" / "_complete" / "alpha"
            closed.mkdir(parents=True)
            (closed / "session.json").write_text(json.dumps({"name": "alpha", "branch": "alpha", "worktree": str(self.worktree)}), encoding="utf-8")
            record_opening(self, "alpha", "alpha", self.worktree)

        with it("should take that branch's worktree as its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree.root).to(equal(self.worktree))

        with it("should log no clash"):
            with LoggedWarnings("space.session.branch_owners") as logged:
                self.home.sessions(self.repo).named("alpha").checkout.own_worktree
            expect(logged.text).to(equal(""))

    # The record comes first, for the board as for a chat in the worktree: a branch another ticket recorded is that
    # ticket's, even when it is named as this one.
    with context("beside another open ticket that recorded the branch named as it"):
        with before.each:
            open_beside(self, "gamma", "alpha")

        with it("should have no worktree of its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree).to(equal(None))

        with it("should still leave the worktree to the ticket that recorded it"):
            expect(self.home.sessions(self.repo).named("gamma").checkout.own_worktree.root).to(equal(self.others / "alpha"))

        with it("should say it has no branch of its own, naming the ticket whose record names it"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.branch_refused).to(contain("alpha", "gamma"))

        with it("should leave the ticket that recorded it nothing to say"):
            expect(self.home.sessions(self.repo).named("gamma").checkout.branch_refused).to(equal(""))

        # Both records name the branch now, and the ticket it is named for wins the clash.
        with context("after it was opened on that branch itself"):
            with before.each:
                record_opening(self, "alpha", "alpha", self.others / "alpha")

            with it("should take the worktree as its own"):
                expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree.root).to(equal(self.others / "alpha"))

            with it("should leave the ticket that recorded it no worktree either"):
                expect(self.home.sessions(self.repo).named("gamma").checkout.own_worktree).to(equal(None))

    with context("beside another open ticket that recorded a branch holding its name by its full ref"):
        with before.each:
            open_beside(self, "gamma", "claude/alpha-cef4bc")
            record_branch(self, "gamma", "refs/heads/claude/alpha-cef4bc")

        with it("should have no worktree of its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree).to(equal(None))

    # A ticket's worktree stays its own while the branch git has out there is nobody else's: a branch renamed, or no
    # branch at all while a rebase runs.
    with context("whose recorded worktree has a branch out that no session owns"):
        with before.each:
            self.worktree = self.others / "claude-alpha-cef4bc"
            self.held.add_worktree("claude/alpha-cef4bc", self.worktree)
            self.home.begin_answer()
            record_opening(self, "alpha", "claude/alpha-cef4bc", self.worktree)
            self.held.check_out(self.worktree.resolve(), "zeta-renamed")
            self.home.begin_answer()

        with it("should keep that worktree as its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree.root).to(equal(self.worktree))

    with context("whose recorded worktree has another ticket's branch out, while its own branch is open in another"):
        with before.each:
            self.first = self.others / "claude-alpha-cef4bc"
            self.held.add_worktree("claude/alpha-cef4bc", self.first)
            self.home.begin_answer()
            record_opening(self, "alpha", "claude/alpha-cef4bc", self.first)
            self.home.sessions(self.repo).create("gamma")
            self.held.check_out(self.first.resolve(), "gamma")
            self.home.begin_answer()
            self.second = self.others / "alpha-again"
            self.held.add_worktree("claude/alpha-cef4bc", self.second)
            self.home.begin_answer()

        with it("should take the worktree its own branch is open in"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree.root).to(equal(self.second))

    with context("whose recorded worktree git lists on no branch, as while a rebase runs"):
        with before.each:
            self.worktree = self.others / "claude-alpha-cef4bc"
            self.held.add_worktree("claude/alpha-cef4bc", self.worktree)
            self.home.begin_answer()
            record_opening(self, "alpha", "claude/alpha-cef4bc", self.worktree)
            self.held.detach(self.worktree.resolve())
            self.home.begin_answer()

        with it("should keep that worktree as its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree.root).to(equal(self.worktree))

    # A rebase leaves the branch it runs on; a worktree on no branch whose branch is gone is a folder in the way.
    with context("whose recorded worktree git lists on no branch once its branch is deleted"):
        with before.each:
            self.worktree = self.others / "claude-alpha-cef4bc"
            self.held.add_worktree("claude/alpha-cef4bc", self.worktree)
            self.home.begin_answer()
            record_opening(self, "alpha", "claude/alpha-cef4bc", self.worktree)
            self.held.detach(self.worktree.resolve())
            self.held.branches.delete("claude/alpha-cef4bc")
            self.home.begin_answer()

        with it("should have no worktree of its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree).to(equal(None))

    with context("beside the desktop app's branch made for it, which no other open ticket owns"):
        with before.each:
            self.worktree = self.others / "claude-alpha-cef4bc"
            self.held.add_worktree("claude/alpha-cef4bc", self.worktree)
            self.home.begin_answer()

        with it("should say nothing of its branch"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.branch_refused).to(equal(""))

        with it("should take that branch's worktree as its own"):
            expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree.root).to(equal(self.worktree))

        # The desktop app's suffix is no ticket's name, even when a ticket is called by a word of it.
        with context("beside an open ticket called by a word of the branch's suffix"):
            with before.each:
                self.home.sessions(self.repo).create("cef4bc")

            with it("should still take that branch's worktree as its own"):
                expect(self.home.sessions(self.repo).named("alpha").checkout.own_worktree.root).to(equal(self.worktree))


# The Claude desktop app names a chat's worktree branch around its ticket's name, claude/<name>-<suffix>: a chat there
# works on the ticket whose recorded branch it is, else the one whose name the branch holds most fully, never on two
# at once, which would leave it on none.
with description("a chat in a worktree the desktop app made") as self:
    with before.each:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made()).resolve()
        self.held = MockGit(self.repo)
        self.held.make_clone()
        self.others = Path(SPEC_FOLDERS.made()).resolve()
        self.home.sessions(self.repo).create("alpha")
        self.home.sessions(self.repo).create("alpha-2")

    with after.each:
        self.home.close()
        shutil.rmtree(self.others, ignore_errors=True)
        shutil.rmtree(self.repo, ignore_errors=True)

    with context("on a branch holding two open tickets' names"):
        with before.each:
            self.worktree = self.others / "claude-alpha-2-cef4bc"
            self.held.add_worktree("claude/alpha-2-cef4bc", self.worktree)
            self.home.begin_answer()

        with it("should work on the ticket whose name the branch holds most fully"):
            expect(self.home.sessions(self.worktree).current().name).to(equal("alpha-2"))

    with context("on a branch an open ticket recorded as its own"):
        with before.each:
            self.home.sessions(self.repo).create("gamma")
            self.home.sessions(self.repo).named("gamma").record.update(lambda fields: setattr(fields, "branch", "claude/alpha-cef4bc"), "branch")
            self.worktree = self.others / "claude-alpha-cef4bc"
            self.held.add_worktree("claude/alpha-cef4bc", self.worktree)
            self.home.begin_answer()

        with it("should work on the ticket that recorded it"):
            expect(self.home.sessions(self.worktree).current().name).to(equal("gamma"))

    with context("on a branch holding one open ticket's name"):
        with before.each:
            self.worktree = self.others / "claude-alpha-cef4bc"
            self.held.add_worktree("claude/alpha-cef4bc", self.worktree)
            self.home.begin_answer()

        with it("should work on that ticket"):
            expect(self.home.sessions(self.worktree).current().name).to(equal("alpha"))

        with context("beside an open ticket called by a word of the branch's suffix"):
            with before.each:
                self.home.sessions(self.repo).create("cef4bc")

            with it("should still work on the ticket the branch starts with"):
                expect(self.home.sessions(self.worktree).current().name).to(equal("alpha"))

        with context("beside another open ticket whose record nobody can read, whose name the branch does not hold"):
            with before.each:
                self.home.sessions(self.repo).create("gamma")
                unreadable(self, ".sessions/gamma")

            with it("should still work on the ticket the branch starts with"):
                expect(self.home.sessions(self.worktree).current().name).to(equal("alpha"))

    with context("on a branch holding the name of an open ticket whose record nobody can read"):
        with before.each:
            unreadable(self, ".sessions/alpha-2")
            self.worktree = self.others / "claude-alpha-2-cef4bc"
            self.held.add_worktree("claude/alpha-2-cef4bc", self.worktree)
            self.home.begin_answer()

        with it("should work on no ticket"):
            expect(self.home.sessions(self.worktree).current().name).to(equal("main"))

        with it("should log which record nobody can read"):
            with LoggedWarnings("space.session.branch_owners") as logged:
                self.home.sessions(self.worktree).current()
            expect(logged.text).to(contain(str(Path(".sessions") / "alpha-2" / "session.json")))

        with context("while answers are served"):
            with before.each:
                self.sessions = self.home.sessions(self.worktree)

            with it("should log it once while the record cannot be read"):
                with LoggedWarnings("space.session.branch_owners") as logged:
                    self.sessions.answers.begin()
                    self.sessions.current()
                    self.sessions.answers.begin()
                    self.sessions.current()
                expect([line for line in logged.text.splitlines() if "alpha-2" in line]).to(have_len(1))

            with it("should log it again once the record is read and then cannot be read again"):
                with LoggedWarnings("space.session.branch_owners") as logged:
                    self.sessions.answers.begin()
                    self.sessions.current()
                    (self.repo / ".sessions" / "alpha-2" / "session.json").write_text(json.dumps({"name": "alpha-2"}), encoding="utf-8")
                    self.sessions.answers.begin()
                    self.sessions.current()
                    unreadable(self, ".sessions/alpha-2")
                    self.sessions.answers.begin()
                    self.sessions.current()
                    self.sessions.answers.begin()
                    self.sessions.current()
                expect([line for line in logged.text.splitlines() if "alpha-2" in line]).to(have_len(2))

    # A record nobody can read takes nothing from a readable record of the same name, nor a closed one from an open one.
    with context("on a branch holding an open ticket's name, beside its closed namesake whose record nobody can read"):
        with before.each:
            closed = self.repo / ".sessions" / "_complete" / "alpha-2"
            closed.mkdir(parents=True)
            (closed / "session.json").write_text("{ half written", encoding="utf-8")
            self.worktree = self.others / "claude-alpha-2-cef4bc"
            self.held.add_worktree("claude/alpha-2-cef4bc", self.worktree)
            self.home.begin_answer()

        with it("should work on the open ticket"):
            expect(self.home.sessions(self.worktree).current().name).to(equal("alpha-2"))

    with context("on a branch holding an open ticket's name and a longer closed ticket's name whose record nobody can read"):
        with before.each:
            self.home.sessions(self.repo).named("alpha-2").folder.move_to_closed()
            unreadable(self, ".sessions/_complete/alpha-2")
            self.worktree = self.others / "claude-alpha-2-cef4bc"
            self.held.add_worktree("claude/alpha-2-cef4bc", self.worktree)
            self.home.begin_answer()

        with it("should work on the open ticket"):
            expect(self.home.sessions(self.worktree).current().name).to(equal("alpha"))

    # A record nobody can read withholds only a branch its ticket's name could be the fullest name of.
    with context("on a branch holding a longer open ticket's name than one whose record nobody can read"):
        with before.each:
            unreadable(self, ".sessions/alpha")
            self.worktree = self.others / "claude-alpha-2-cef4bc"
            self.held.add_worktree("claude/alpha-2-cef4bc", self.worktree)
            self.home.begin_answer()

        with it("should work on the ticket whose name it holds most fully"):
            expect(self.home.sessions(self.worktree).current().name).to(equal("alpha-2"))

    # An open ticket comes before a closed one at every step, its name held in the branch too.
    with context("on a branch holding an open ticket's name and a longer closed ticket's name, that no record names"):
        with before.each:
            self.home.sessions(self.repo).named("alpha-2").folder.move_to_closed()
            self.worktree = self.others / "claude-alpha-2-cef4bc"
            self.held.add_worktree("claude/alpha-2-cef4bc", self.worktree)
            self.home.begin_answer()

        with it("should work on the open ticket"):
            expect(self.home.sessions(self.worktree).current().name).to(equal("alpha"))

    with context("in an open ticket's recorded worktree that git lists on no branch, as while a rebase runs"):
        with before.each:
            self.worktree = self.others / "claude-alpha-cef4bc"
            self.held.add_worktree("claude/alpha-cef4bc", self.worktree)
            self.home.begin_answer()
            record_opening(self, "alpha", "claude/alpha-cef4bc", self.worktree)
            self.held.detach(self.worktree.resolve())
            self.home.begin_answer()

        with it("should work on that ticket"):
            expect(self.home.sessions(self.worktree).current().name).to(equal("alpha"))

    with context("on a branch an open and a closed ticket's records name"):
        with before.each:
            self.home.sessions(self.repo).create("gamma")
            self.home.sessions(self.repo).create("delta")
            record_branch(self, "gamma", "claude/alpha-cef4bc")
            record_branch(self, "delta", "claude/alpha-cef4bc")
            self.home.sessions(self.repo).named("delta").folder.move_to_closed()
            self.worktree = self.others / "claude-alpha-cef4bc"
            self.held.add_worktree("claude/alpha-cef4bc", self.worktree)
            self.home.begin_answer()

        with it("should work on the open ticket"):
            expect(self.home.sessions(self.worktree).current().name).to(equal("gamma"))

    with context("on the branch named as an open ticket, that a closed ticket recorded"):
        with before.each:
            self.home.sessions(self.repo).create("gamma")
            record_branch(self, "gamma", "alpha")
            self.home.sessions(self.repo).named("gamma").folder.move_to_closed()
            self.worktree = self.others / "alpha"
            self.held.add_worktree("alpha", self.worktree)
            self.home.begin_answer()

        with it("should work on the open ticket named as it"):
            expect(self.home.sessions(self.worktree).current().name).to(equal("alpha"))

    with context("on a branch two open tickets' records name"):
        with before.each:
            self.home.sessions(self.repo).create("gamma")
            self.home.sessions(self.repo).create("delta")
            self.worktree = self.others / "claude-alpha-cef4bc"
            self.held.add_worktree("claude/alpha-cef4bc", self.worktree)
            self.home.begin_answer()
            record_opening(self, "gamma", "claude/alpha-cef4bc", self.worktree)
            record_opening(self, "delta", "claude/alpha-cef4bc", self.worktree)

        with it("should work on none of them"):
            expect(self.home.sessions(self.worktree).current().name).to(equal("main"))

    with context("on the branch named as one open ticket, that another open ticket recorded"):
        with before.each:
            self.home.sessions(self.repo).create("gamma")
            record_branch(self, "gamma", "alpha")
            self.worktree = self.others / "alpha"
            self.held.add_worktree("alpha", self.worktree)
            self.home.begin_answer()

        with it("should still work on the ticket that recorded it"):
            expect(self.home.sessions(self.worktree).current().name).to(equal("gamma"))

    with context("on a branch an open ticket recorded by its full ref"):
        with before.each:
            self.home.sessions(self.repo).create("gamma")
            record_branch(self, "gamma", "refs/heads/claude/alpha-cef4bc")
            self.worktree = self.others / "claude-alpha-cef4bc"
            self.held.add_worktree("claude/alpha-cef4bc", self.worktree)
            self.home.begin_answer()

        with it("should work on the ticket that recorded it"):
            expect(self.home.sessions(self.worktree).current().name).to(equal("gamma"))

    with context("on a branch a closed ticket recorded, whose worktree its close kept"):
        with before.each:
            self.home.sessions(self.repo).create("gamma")
            self.home.sessions(self.repo).named("gamma").record.update(lambda fields: setattr(fields, "branch", "claude/alpha-cef4bc"), "branch")
            self.home.sessions(self.repo).named("gamma").folder.move_to_closed()
            self.worktree = self.others / "claude-alpha-cef4bc"
            self.held.add_worktree("claude/alpha-cef4bc", self.worktree)
            self.home.begin_answer()

        with it("should not work on the open ticket whose name the branch holds"):
            expect(self.home.sessions(self.worktree).current().name).not_to(equal("alpha"))


# One board answer asks whose each branch is many times, so it is worked out once for each answer: a record written
# begins a new answer, and a session folder made or moved is seen once the listing is told to forget.
with description("the owners of a checkout's branches, while answers are served") as self:
    with before.each:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made()).resolve()
        MockGit(self.repo).make_clone()
        self.home.sessions(self.repo).create("alpha")
        self.sessions = self.home.sessions(self.repo)
        self.sessions.answers.begin()
        self.sessions.listing.branch_owners()

    with after.each:
        self.home.close()
        shutil.rmtree(self.repo, ignore_errors=True)

    with context("that a session's record names a branch as its own since they were read"):
        with before.each:
            self.sessions.named("alpha").record.update(lambda fields: setattr(fields, "branch", "claude/zeta-cef4bc"), "branch")

        with it("should still give that branch to the session"):
            expect(self.sessions.listing.branch_owners().owner_of("claude/zeta-cef4bc")).to(equal("alpha"))

    with context("that a session was made by another process since they were read"):
        with before.each:
            folder = self.repo / ".sessions" / "gamma"
            folder.mkdir(parents=True)
            (folder / "session.json").write_text(json.dumps({"name": "gamma", "branch": "claude/zeta-cef4bc"}), encoding="utf-8")

        with it("should still give the branch it records to no one until the listing forgets"):
            expect(self.sessions.listing.branch_owners().owner_of("claude/zeta-cef4bc")).to(equal(None))

        with it("should still give the branch it records to it once the listing forgets"):
            self.sessions.listing.forget()
            expect(self.sessions.listing.branch_owners().owner_of("claude/zeta-cef4bc")).to(equal("gamma"))


with description("a session read for a board") as self:
    # Each example makes its own project, so each removes it, after the sessions that hold it are let go.
    with after.each:
        self.home.close()
        shutil.rmtree(self.repo, ignore_errors=True)

    with before.each:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made(prefix="session-board-"))
        (self.repo / ".git").mkdir()
        self.home.sessions(self.repo).switch("alpha", self.repo, create=True)
        self.home.sessions(self.repo).create("beta", self.repo, title="Beta")
        self.beta = self.home.sessions(self.repo).held.load(self.repo / ".sessions" / "beta")

    with context("that was opened without becoming current"):
        with it("should leave the current session as it was"):
            expect(self.home.sessions(self.repo).current().name).to(equal("alpha"))

        with it("should keep the title it was opened with"):
            expect(self.beta.title).to(equal("Beta"))

    with context("that is not the current session and marks a loop"):
        with before.each:
            self.beta.mark_loop(ToolCall())

        with it("should mark the loop in its own log"):
            expect((self.repo / ".sessions" / "beta" / "session.log").read_text(encoding="utf-8")).to(contain("--- 2"))

        with it("should leave the current session's log as it was"):
            expect((self.repo / ".sessions" / "alpha" / "session.log").read_text(encoding="utf-8")).not_to(contain("--- 2"))

    with context("that is not the current session and has closed"):
        with before.each:
            self.beta.close(ToolCall())

        with it("should leave the current session as it was"):
            expect(self.home.sessions(self.repo).current().name).to(equal("alpha"))

    # A record folder can be named through a link, such as a junction to another checkout's .sessions: the session held
    # for it is the one of the folder the link leads to now, so a link made or turned since it was first asked for
    # never keeps the session of the folder it led to then.
    with context("that is asked for through a link to its record folder"):
        with before.each:
            self.held = self.home.sessions(self.repo).held
            self.link = Path(SPEC_FOLDERS.made(prefix="session-link-")) / "linked"

        with after.each:
            shutil.rmtree(self.link.parent, ignore_errors=True)

        with context("that was asked for before the link was made"):
            with before.each:
                self.held.at(self.link)
                linked(self.link, self.repo / ".sessions" / "beta")

            with it("should be the session of the folder it leads to"):
                expect(self.held.at(self.link)).to(be(self.held.at(self.repo / ".sessions" / "beta")))

        with context("that was turned to another session's folder"):
            with before.each:
                linked(self.link, self.repo / ".sessions" / "alpha")
                self.held.at(self.link)
                unlinked(self.link)
                linked(self.link, self.repo / ".sessions" / "beta")

            with it("should be the session of the folder it leads to now"):
                expect(self.held.at(self.link)).to(be(self.held.at(self.repo / ".sessions" / "beta")))

    with context("that has moved to the closed sessions"):
        with before.each:
            self.moved = self.beta.folder.move_to_closed()

        with it("should keep its log and title in the new folder"):
            expect(self.moved.title).to(equal("Beta"))

        with it("should stay the same session"):
            expect(self.moved).to(be(self.beta))

        with it("should be kept in the closed sessions' folder"):
            expect(self.beta.record_folder).to(equal(self.repo.resolve() / ".sessions" / "_complete" / "beta"))

        with it("should write its handoffs into that folder"):
            expect(Path(self.beta.write_handoff("moved")).parent).to(equal(self.beta.work_folder))

        # A cache written for it before the move, or a folder Windows would not let go of, can leave its old folder behind.
        with context("with its old folder left among the open sessions"):
            with before.each:
                left = self.repo / ".sessions" / "beta"
                left.mkdir()
                (left / "progress-cache.json").write_text("{}", encoding="utf-8")

            with it("should be listed once, among the closed sessions"):
                listed = [session.record_folder for session in self.home.sessions(self.repo).all() if session.name == "beta"]
                expect(listed).to(equal([self.repo.resolve() / ".sessions" / "_complete" / "beta"]))

    with context("that its sessions loaded"):
        with before.each:
            self.sessions = self.home.sessions(self.repo)
            self.loaded = self.sessions.named("beta")

        with it("should hold those sessions"):
            expect(self.loaded.sessions).to(be(self.sessions))

        with it("should hold their repository"):
            expect(self.loaded.repo).to(be(self.sessions.repo))

        with it("should make each practice once"):
            expect(self.loaded.practices["stories"]).to(be(self.loaded.practices["stories"]))

        with it("should keep its decision records under the workpath it moves to"):
            (self.repo / "billing").mkdir()
            self.loaded.choose_workpath("billing")
            written = Path(self.loaded.write_cdr(slug="moved", content="# Moved"))
            expect(written.parent).to(equal(self.repo.resolve() / "billing" / ".context" / "cdr"))

    with context("whose checkout's files are listed"):
        with it("should list them through one file manager"):
            sessions = self.home.sessions(self.repo)
            expect(sessions.file_manager).to(be(sessions.file_manager))

    with context("that keeps a file a person wrote, such as a started backlog item's idea"):
        with before.each:
            self.idea = self.repo / "gift-cards.md"
            self.idea.write_text("# Gift cards\n", encoding="utf-8")
            self.kept = self.beta.folder.keep_file(self.idea)

        with it("should hold the file in its session folder"):
            expect(self.kept).to(equal(self.beta.record_folder / "gift-cards.md"))

        with it("should leave nothing where the file was"):
            expect(self.idea.exists()).to(equal(False))


# One graph per session: two calls that first ask for it at once must not each make their own.
with description("a session whose graph two calls first ask for at once"):
    # The two calls race once, made slow on purpose, and every example reads what that one race left.
    with before.all:
        SPEC_RUN_HOME.ensure()
        self.repo = Path(SPEC_FOLDERS.made())
        session = Sessions(self.repo).current()
        self.original = GraphReads.open_names
        self.made: list[object] = []
        opened = self.original

        def slow_open(reads, folder):
            # A slow read of the names, so both calls are inside their first ask together.
            self.made.append(reads)
            time.sleep(0.2)
            return opened(reads, folder)

        GraphReads.open_names = slow_open
        gate = threading.Barrier(2)
        self.graphs: list[object] = []

        def ask() -> None:
            gate.wait()
            self.graphs.append(session.graph)

        callers = [threading.Thread(target=ask) for _ in range(2)]
        for caller in callers:
            caller.start()
        for caller in callers:
            caller.join()

        GraphReads.open_names = self.original

    with after.all:
        shutil.rmtree(self.repo, ignore_errors=True)

    with it("should give both calls the one graph"):
        expect(self.graphs[0]).to(be(self.graphs[1]))

    with it("should make the graph once"):
        expect(len(self.made)).to(equal(1))


# (S) Process --> Let Go Of A Removed Project's Sessions
# A process that serves many short-lived projects, such as a spec run's throwaway projects, lets go of each one's
# sessions once its folder is removed, so their graphs and practices are not kept, and scanned by every collection,
# for as long as the process runs.
with description("the sessions this process serves"):
    with before.each:
        self.home = ExampleHome()
        self.folder = Path(SPEC_FOLDERS.made())
        self.held = Sessions.of_project(self.folder)

    with after.each:
        self.home.close()
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("let go of for the folder holding their project"):
        with before.each:
            SERVED_SESSIONS.forget_under(self.folder.parent / self.folder.name)

        with it("should make new sessions the next time a call works in that project"):
            expect(Sessions.of_project(self.folder)).not_to(be(self.held))

    with context("let go of for another folder"):
        with before.each:
            SERVED_SESSIONS.forget_under(Path(tempfile.gettempdir()) / "cdd-no-such-project")

        with it("should keep its sessions"):
            expect(Sessions.of_project(self.folder)).to(be(self.held))
