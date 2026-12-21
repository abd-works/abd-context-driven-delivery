from __future__ import annotations

import threading
import time
from pathlib import Path
from unittest.mock import patch

from expects import be_below, be_none, contain, equal, expect

import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue, which a ticket's stage reads
import cdd_guidance.patterns  # noqa: F401 - registers the patterns a session overlays on its graph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.agent_tools.progress import report_progress
from harness.agent_tools.thread_waits import BACKGROUND_RUNS, THREAD_WAITS
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session import Sessions
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.throwaway_project import ExampleHome
from story_test import and_, but_, given, pending, scenario, story, then, when

PRACTICE_CATALOGUE.create_all()

# Seed: the session checkout-flow, working in work/, whose kanban folder holds the ticket code.
CHECKOUT_FLOW = "checkout-flow"
TICKET_FILE = "work/kanban/ticket.py"
TICKET_TEXT = "class Ticket:\n    def activate(self) -> None:\n        return None\n"
# What the session log says when the whole graph was read again (*GraphRebuilt*).
WHOLE_READ_LINE = "graph opened the graph again"
# Interaction: what the warm read says it is doing, and why its worker process failed.
READING_CLASSES = "Reading classes"
WORKER_ENDED = "the graph worker process ended before the read finished"
# The seconds between reports to a view waiting on the warm read, shortened from WAIT_REPORT_SECONDS (10 s) so the
# view waits past it in milliseconds.
REPORT_SECONDS = 0.02
# The longest an example waits for a thread of its own to reach the point it waits on.
LONGEST_WAIT_SECONDS = 5.0
# The longest a view behind another session's warm read takes to make its own graph current.
AT_ONCE_SECONDS = 0.5
# Why the scenarios that count checkout-flow's four violations are pending.
FOUR_VIOLATIONS_NOT_SEEDED = (
    "Seeding the four checkout-flow violations (a story map, an information architecture drawing and ticket.py, "
    "with a saved graph) takes a whole read, beyond the unit tier's budget; the counts from the live graph are proved "
    "by check_graph_rules_when_an_artifact_changes_story.test.py"
)


def _checkout_flow() -> Path:
    """A project of its own holding the session checkout-flow, working in work/, with no saved graph."""
    repo = Path(SPEC_FOLDERS.made())
    (repo / ".git").mkdir()
    (repo / "work" / "kanban").mkdir(parents=True)
    (repo / TICKET_FILE).write_text(TICKET_TEXT, encoding="utf-8")
    Sessions(repo).switch(CHECKOUT_FLOW, repo / "work", create=True)
    return repo


def _chat_call() -> ToolCall:
    """A call a chat sent, which warms the session it opens."""
    return ToolCall(request=ToolRequest(answers_a_chat=True))


class _HeldWarmRead:
    """Graph.load_json patched so the warm read reports progress and waits until released; every read is recorded with
    the thread it ran on and whether it began after the warm read ended. Fails the warm read when told to."""

    def __init__(self, fails_with: str = "") -> None:
        self.reads: list[tuple[str, bool]] = []
        self.under_way = threading.Event()
        self.released = threading.Event()
        self.warm_ended = threading.Event()
        self._fails_with = fails_with
        self._patch = patch.object(Graph, "load_json", side_effect=self._read)

    def __enter__(self) -> _HeldWarmRead:
        self._patch.start()
        return self

    def __exit__(self, *_exc) -> None:
        self.released.set()
        self._patch.stop()

    def _read(self, *_arguments):
        thread = threading.current_thread().name
        self.reads.append((thread, self.warm_ended.is_set()))
        if not thread.startswith("warm-graph-"):
            return None
        try:
            report_progress(READING_CLASSES)
            self.under_way.set()
            self.released.wait(LONGEST_WAIT_SECONDS)
            if self._fails_with:
                raise RuntimeError(self._fails_with)
            return None
        finally:
            self.warm_ended.set()

    @property
    def warm_reads(self) -> int:
        return sum(1 for thread, _ in self.reads if thread.startswith("warm-graph-"))


# Epic: Check Work In Generate
# Orders: 0.13.1.1

# Story: Load Graph And Show Violations When A Session Opens
# Actor: Session
# Kind: system
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
# | ### Domain terms
# |
# | - ++saved graph++ — the session's knowledge graph as last saved in its work folder (`graph.json`), with the manifest of the files it read, so a session opened again reads only the files changed since (`space/session/session_graph.py` *SessionGraph*, CDR 0005).
# | - ++warm read++ — the read that makes the session's graph current as a chat opens the session, on a thread of its own, so the first view finds it under way (`SessionGraph.warm`).
# | - ++violation count++ — how many violations a fidelity or a session has, shown on the board's tiles and beside the chat bar's practice dots.
# |
# | ### Evidence
# |
# | | Source | Note |
# | |--------|------|
# | | `.context/story-map.md`, Load Graph And Show Violations When A Session Opens | Requested (`board-enhancements.md`, "load up from on session open show all violations as a result of graph no need for explicit run"); a file changed afterwards refreshes only that file and updates the counts |
# | | commit 6498be9a8 (2026-12-07), `SessionGraph.warm`, `Sessions.warm_open_in`, `OpenSessions._warmed` | Built: a session's graph warms as a chat opens it, held from the saved graph with only the files changed since read again; a view asked for while the warm read runs waits for it instead of starting a second read; a failure of the warm read is written to the session's log |
# | | `harness/graph/page_opened_by_names_spec.py`, "the Graph app's page opened on a project"; `SessionGraph._graph_made` | Observed (2026-12-17): with no saved graph the session's graph opens by the names its files give (`GraphReads.open_names`) and reads no file whole, so a view finds it open at once |
# | | `space/kanban/ticket.py` `FidelityProgress.violation_count` | Built (2026-12-16): the counts come from the live graph with no validate run, with the judged findings of the latest report |
# A chat opens a session through Sessions.switch -> OpenSessions._warmed -> SessionGraph.warm; the Story UI's read of the
# story map makes the graph current through SessionGraph.current, as story-map.show does.
with story("Load Graph And Show Violations When A Session Opens"):
    with scenario("Opening a session shows its graph's violations with no validate run"):
        with given("the session checkout-flow has a ++saved graph++ holding the violations ++Ticket Archive name++, ++Ticket details budget++ and ++Activate Ticket name++"):
            pending(FOUR_VIOLATIONS_NOT_SEEDED)
        with and_("`.context/story-map.md` was changed since the graph was saved, so it now breaks verb-noun-format as ++Delete Ticket name++ too"):
            pending(FOUR_VIOLATIONS_NOT_SEEDED)
        with but_("nobody has run validate since"):
            pending(FOUR_VIOLATIONS_NOT_SEEDED)
        with when("a chat opens the session checkout-flow"):
            pending(FOUR_VIOLATIONS_NOT_SEEDED)
        with then("the session's graph is read from the saved graph, with only `.context/story-map.md` read again"):
            pending(FOUR_VIOLATIONS_NOT_SEEDED)
        with and_("the guidance panel counts 4 violations for checkout-flow"):
            pending(FOUR_VIOLATIONS_NOT_SEEDED)
        with and_("the chat bar counts 2 violations beside Stories, 1 beside UX and 1 beside Clean Engineering"):
            pending(FOUR_VIOLATIONS_NOT_SEEDED)
    with scenario("Opening a session with no saved graph opens it by names, reading nothing whole"):
        with given("the session checkout-flow has no ++saved graph++"):
            self.home = ExampleHome()
            self.repo = _checkout_flow()
            self.sessions = Sessions(self.repo)
            expect(self.sessions.named(CHECKOUT_FLOW).session_graph.saved_file.is_file()).to(equal(False))
        with when("a chat opens the session checkout-flow"):
            self.sessions.switch(CHECKOUT_FLOW, call=_chat_call())
            self.session = self.sessions.named(CHECKOUT_FLOW)
            self.session.session_graph._warming.join(LONGEST_WAIT_SECONDS)
        with then("the session's graph opens by the names its files give, and no file is read whole"):
            expect(self.session.session_graph.current()).to(be_none)
        with and_("the session's log holds no line of a whole graph read"):
            expect(self.session.log.path.read_text(encoding="utf-8")).not_to(contain(WHOLE_READ_LINE))
        with and_("the guidance panel and the chat bar count the 4 violations of checkout-flow"):
            self.home.close()
            pending(FOUR_VIOLATIONS_NOT_SEEDED)
    with scenario("A file changed after the session opened updates the counts"):
        with given("the session checkout-flow is open, its graph holding 4 violations"):
            pending(FOUR_VIOLATIONS_NOT_SEEDED)
        with when("`.context/story-map.md` is changed so Ticket Archive is renamed Archive Ticket"):
            pending(FOUR_VIOLATIONS_NOT_SEEDED)
        with then("the session's graph reads `.context/story-map.md` again and no other file"):
            pending(FOUR_VIOLATIONS_NOT_SEEDED)
        with and_("the chat bar counts 1 violation beside Stories, and the guidance panel counts 3 for checkout-flow"):
            pending(FOUR_VIOLATIONS_NOT_SEEDED)
    with scenario("A view asked for while the session's graph loads waits for that load"):
        with given("a chat opened the session checkout-flow and its ++warm read++ is still under way"):
            self.home = ExampleHome()
            self.sessions = Sessions(_checkout_flow())
            self.held = _HeldWarmRead().__enter__()
            self.sessions.switch(CHECKOUT_FLOW, call=_chat_call())
            self.session = self.sessions.named(CHECKOUT_FLOW)
            self.held.under_way.wait(LONGEST_WAIT_SECONDS)
        with when("the Story UI asks for the story map of checkout-flow"):
            threading.Timer(REPORT_SECONDS, self.held.released.set).start()
            self.answered = self.session.session_graph.current()
            self.session.session_graph._warming.join(LONGEST_WAIT_SECONDS)
            self.held.__exit__()
        with then("the Story UI is answered from the graph the warm read made current"):
            expect([began_after_warm for thread, began_after_warm in self.held.reads if not thread.startswith("warm-graph-")]).to(equal([True]))
        with but_("no second read of the working copy is started"):
            expect((self.held.warm_reads, self.answered)).to(equal((1, None)))
            self.home.close()
    with scenario("A warm read that fails is written to the session's log"):
        with given("the cdd server cannot read the working copy of checkout-flow, its worker process ending before the read finishes"):
            self.home = ExampleHome()
            self.sessions = Sessions(_checkout_flow())
            self.held = _HeldWarmRead(fails_with=WORKER_ENDED).__enter__()
        with when("a chat opens the session checkout-flow and its ++warm read++ fails"):
            with patch.object(threading, "excepthook", lambda _failure: None):
                self.sessions.switch(CHECKOUT_FLOW, call=_chat_call())
                self.session = self.sessions.named(CHECKOUT_FLOW)
                self.held.released.set()
                self.session.session_graph._warming.join(LONGEST_WAIT_SECONDS)
            self.held.__exit__()
        with then("the session's log holds the failure and its reason, named as the session graph warm"):
            logged = self.session.log.path.read_text(encoding="utf-8") + self.session.log.error_path.read_text(encoding="utf-8")
            expect((logged.count("session graph warm") > 0, WORKER_ENDED in logged)).to(equal((True, True)))
            self.home.close()
    with scenario("Another chat opening the session starts no second warm read"):
        with given("a chat opened the session checkout-flow and its ++warm read++ is still under way"):
            self.home = ExampleHome()
            self.sessions = Sessions(_checkout_flow())
            self.held = _HeldWarmRead().__enter__()
            self.sessions.switch(CHECKOUT_FLOW, call=_chat_call())
            self.session = self.sessions.named(CHECKOUT_FLOW)
            self.held.under_way.wait(LONGEST_WAIT_SECONDS)
            self.first_warm_read = self.session.session_graph._warming
        with when("another chat opens the session checkout-flow"):
            self.sessions.switch(CHECKOUT_FLOW, call=_chat_call())
            self.held.released.set()
            self.session.session_graph._warming.join(LONGEST_WAIT_SECONDS)
            self.held.__exit__()
        with then("the ++warm read++ already under way is the only read of checkout-flow's working copy"):
            expect((self.held.warm_reads, self.session.session_graph._warming is self.first_warm_read)).to(equal((1, True)))
            self.home.close()
    with scenario("A view waiting for a slow warm read is told what the warm read is doing"):
        with given("a chat opened the session checkout-flow and its ++warm read++ says it is Reading classes"):
            self.home = ExampleHome()
            self.sessions = Sessions(_checkout_flow())
            self.held = _HeldWarmRead().__enter__()
            self.sessions.switch(CHECKOUT_FLOW, call=_chat_call())
            self.session = self.sessions.named(CHECKOUT_FLOW)
            self.held.under_way.wait(LONGEST_WAIT_SECONDS)
        with when("the Story UI asks for the story map of checkout-flow and waits on the ++warm read++ for longer than the few seconds between reports"):
            self.told: list[str] = []
            story_ui_call = ToolCall(reporter=self.told.append)
            threading.Timer(REPORT_SECONDS * 5, self.held.released.set).start()
            with patch("space.session.session_graph.WAIT_REPORT_SECONDS", REPORT_SECONDS), CALLS_BEING_ANSWERED.answering(story_ui_call):
                self.session.session_graph.current()
            self.session.session_graph._warming.join(LONGEST_WAIT_SECONDS)
            self.held.__exit__()
        with then("the Story UI's call is told Waiting for the session's graph read begun as it opened: Reading classes"):
            expect(self.told).to(contain("Waiting for the session's graph read begun as it opened: Reading classes"))
            self.home.close()
    with scenario("A view behind another session's warm read makes its own graph current at once"):
        with given("the cdd server restores the session main's saved graph in its ++warm read++"):
            self.home = ExampleHome()
            self.sessions = Sessions(_checkout_flow())
            self.main_restoring, self.main_restored = threading.Event(), threading.Event()

            def main_restore() -> None:
                with BACKGROUND_RUNS.running("warm-graph-main"), BACKGROUND_RUNS.one_at_a_time():
                    self.main_restoring.set()
                    self.main_restored.wait(LONGEST_WAIT_SECONDS)

            self.main = threading.Thread(target=main_restore, daemon=True)
            self.main.start()
            self.main_restoring.wait(LONGEST_WAIT_SECONDS)
        with and_("checkout-flow's ++warm read++ waits its turn behind main's"):
            self.load_json = patch.object(Graph, "load_json", return_value=None)
            self.load_json.start()
            self.sessions.switch(CHECKOUT_FLOW, call=_chat_call())
            self.session = self.sessions.named(CHECKOUT_FLOW)
            deadline = time.monotonic() + LONGEST_WAIT_SECONDS
            while not THREAD_WAITS.is_waiting(self.session.session_graph._warming.ident) and time.monotonic() < deadline:
                time.sleep(0.001)
        with when("the Story UI asks for the story map of checkout-flow"):
            began = time.perf_counter()
            self.session.session_graph.current()
            self.took = time.perf_counter() - began
            self.main_restored.set()
            self.main.join(LONGEST_WAIT_SECONDS)
            self.session.session_graph._warming.join(LONGEST_WAIT_SECONDS)
            self.load_json.stop()
        with then("checkout-flow's graph is made current for the Story UI at once, without waiting for main's ++warm read++ to end"):
            expect(self.took).to(be_below(AT_ONCE_SECONDS))
            self.home.close()
    with scenario("A view asked for after the warm read failed makes the graph current itself"):
        with given("checkout-flow's ++warm read++ failed, its failure written to the session's log"):
            self.home = ExampleHome()
            self.sessions = Sessions(_checkout_flow())
            self.held = _HeldWarmRead(fails_with=WORKER_ENDED).__enter__()
            with patch.object(threading, "excepthook", lambda _failure: None):
                self.sessions.switch(CHECKOUT_FLOW, call=_chat_call())
                self.session = self.sessions.named(CHECKOUT_FLOW)
                self.held.released.set()
                self.session.session_graph._warming.join(LONGEST_WAIT_SECONDS)
        with when("the Story UI asks for the story map of checkout-flow"):
            self.session.session_graph.current()
            self.held.__exit__()
        with then("checkout-flow's graph is made current on the Story UI's own call"):
            expect([thread for thread, _ in self.held.reads]).to(equal([f"warm-graph-{CHECKOUT_FLOW}", threading.current_thread().name]))
            self.home.close()
