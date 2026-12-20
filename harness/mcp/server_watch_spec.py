"""The server watch: what the cdd server holds each chat's call to, and what is told of one that passes its limit."""
import logging
import os
import sys
import threading
import time
from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import contain, equal, expect
from mamba import after, before, context, description, it

import harness.metrics.watch as watch_module
from harness.agent_tools.chat_pointer import ChatPointer
from harness.agent_tools.thread_waits import FirstReads, WaitedLock
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, OpenGraph, ToolCall, ToolRequest
from harness.mcp.server_watch import STARTING_SECONDS, RunBeside, ServerWatch
from harness.mcp.tool_calls import ThrottledReporter
from harness.metrics.limit_break import WatchedWork
from harness.metrics.measure_types import MEMORY, SPEED
from harness.metrics.spec_support.fake_watch_clock import FakeWatchClock
from harness.metrics.target import Target
from harness.process.heap_collections import HeapCollections

BOOK_RENAMED = "sell-books/keep-catalogue/rename-book/step-3"


class FakeRun:
    """A run of a tool on the server, with the seconds it ran Python and what ran beside it as the spec sets them."""

    def __init__(self, tool: str, held: float = 0.0, beside: tuple[RunBeside, ...] = (), thread: int | None = None, answers_a_chat: bool = True, tools: SimpleNamespace | None = None) -> None:
        self.call = ToolCall.sent({}, Path("project"), ToolRequest(tool=tool, chat=ChatPointer("ada"), answers_a_chat=answers_a_chat, mcp_host=tools))
        self.seconds_held = held
        self.beside = list(beside)
        self.thread = thread
        self.awaiting = ""


def _graph_of(repository: str, session: str, nodes: int) -> OpenGraph:
    return OpenGraph(Path(repository), session, lambda: nodes)


def _tools(is_long: bool = False, waits_for_news: bool = False) -> SimpleNamespace:
    """The server's host, whose every tool may take minutes, or only waits for news."""
    return SimpleNamespace(checkout_toolsets=SimpleNamespace(is_long_call=lambda tool: is_long, waits_for_news=lambda tool: waits_for_news))


def _renames_books(call: ToolCall) -> WatchedWork | None:
    return WatchedWork(BOOK_RENAMED, "one-book", "node edits", action="book.rename of 1 book", asked_by=call.chat_id) if call.request.tool == "book.rename" else None


@contextmanager
def _waiting_behind(tool: str) -> Iterator[int]:
    """A thread that waits for a lock a call of tool holds, which is let go of as the block ends."""
    lock, waits = WaitedLock(), threading.Event()

    def waiting() -> None:
        waits.set()
        with lock:
            pass

    with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(tool=tool))), lock:
        thread = threading.Thread(target=waiting)
        thread.start()
        waits.wait(5)
        while not lock.waiters:
            time.sleep(0.001)
        yield thread.ident
    thread.join(5)


def _first_read(first_reads: FirstReads) -> AbstractContextManager[None]:
    """A first read of a graph, made by this thread until the block ends."""
    return first_reads.reading()


with description("the server watch") as self:
    with before.each:
        self.clock, self.told = FakeWatchClock(), []
        self.first_reads = FirstReads(self.clock.now)
        self.collections = HeapCollections(self.clock.now)
        self.watch = ServerWatch(self.clock, first_reads=self.first_reads, collections=self.collections)
        self.watch.tell_with(self.told.append)
        self.watch.names_work_with(_renames_books)
        call = FakeRun("board.show").call
        self.targets = [
            Target(BOOK_RENAMED, SPEED, 1, "one-book"),
            Target(self.watch.thread_held(call).node_path, SPEED, 10, "one-chat-call"),
            Target(self.watch.answered(call).node_path, SPEED, 10, "one-chat-call"),
            Target(self.watch.long_answered(call).node_path, SPEED, 600, "one-long-chat-call"),
        ]

    with context("before its targets are read"):
        with it("should tell nobody of any call"):
            self.watch.began(FakeRun("book.rename", held=60))
            self.clock.pass_seconds(60)
            expect(self.told).to(equal([]))

    with context("holding an edit to its own target"):
        with before.each:
            self.watch.hold_to(self.targets)

            def told_of(run: FakeRun):
                self.watch.began(run)
                self.clock.pass_seconds(2)
                return self.told[0]

            self.told_of = told_of

        with it("should tell of the time that passes, with the edit, its size and the chat that asked"):
            told = self.told_of(FakeRun("book.rename"))
            expect([told.action, told.asked_by, told.figure, told.target.limit]).to(equal(["book.rename of 1 book", "ada", 1, 1]))

        with it("should name the edit's own work as the cause when it ran Python most of that time"):
            expect(self.told_of(FakeRun("book.rename", held=0.9, beside=(RunBeside("board.show", 0.8),))).cause).to(equal("the work of book.rename"))

        with it("should name the call beside it that ran Python longest when the edit itself waited"):
            beside = (RunBeside("board.show", 0.2), RunBeside("graph.synch", 0.6), RunBeside("chat.show", 0.01))
            expect(self.told_of(FakeRun("book.rename", held=0.1, beside=beside)).cause).to(equal("the work of graph.synch"))

        with it("should name another edit beside it, which holds the turn it waits for, however little Python that ran"):
            beside = (RunBeside("chat.show", 0.01), RunBeside("shelf.rename", 0.02, is_held_to_target=True))
            expect(self.told_of(FakeRun("book.rename", beside=beside)).cause).to(equal("the work of shelf.rename"))

        # Card bdf717056bba: an edit that never got a worker thread was told as one that "waited, with nothing else
        # running", and every call behind it as waiting on its work, while the pages' long polls held every thread.
        with it("should say an edit not yet given a worker thread waited for one"):
            expect(self.told_of(FakeRun("book.rename")).cause).to(equal("it waited for a free worker thread"))

        with context("that waits with nothing else running"):
            with before.each:
                self.released, self.waits = threading.Event(), threading.Event()

                def waits(_message: str) -> None:
                    self.waits.set()
                    self.released.wait(5)

                self.thread = threading.Thread(target=ThrottledReporter(waits), args=("the book is found",))
                self.thread.start()
                self.waits.wait(5)

            with after.each:
                self.released.set()
                self.thread.join(5)

            with it("should name the place in the code it waits in, and say where its thread stood"):
                told = self.told_of(FakeRun("book.rename", thread=self.thread.ident))
                expect(told.cause).to(equal("it waited in ThrottledReporter.__call__"))
                expect(told.detail).to(contain("harness/mcp/tool_calls.py:", f"Server process {os.getpid()}", "It ran Python for 0.0 s of 1.0 s"))

    with context("holding a call with no target of its own"):
        with before.each:
            self.watch.hold_to(self.targets)

        with it("should tell of one that only waits and never ends, as it reaches 10 seconds"):
            self.watch.began(FakeRun("board.show"))
            self.clock.pass_seconds(600)
            expect([(each.action, each.figure, each.cause, each.is_running) for each in self.told]).to(equal([("board.show", 10, "it waited for a free worker thread", True)]))

        with context("that waited through a garbage collection of the heap"):
            with before.each:
                def waited_through(seconds: float) -> None:
                    self.watch.began(FakeRun("chat.check_in"))
                    self.clock.pass_seconds(2)
                    self.collections.called("start", {"generation": 2})
                    self.clock.pass_seconds(seconds)
                    self.collections.called("stop", {"generation": 2})
                    self.clock.pass_seconds(60)

                self.waited_through = waited_through

            with it("should name the collection as the cause when it held every thread for most of the wait"):
                self.waited_through(7)
                expect([(each.figure, each.cause) for each in self.told]).to(equal([(10, "a garbage collection of the heap, which held every thread")]))

            with it("should say how many collections ran while it waited and how long they held every thread"):
                self.waited_through(7)
                expect(self.told[0].detail).to(contain("Garbage collections while it ran: 1, holding every thread for 7.0 s, the longest 7.0 s."))

            with it("should keep the cause it had when a collection held every thread for only a little of the wait"):
                self.waited_through(1)
                expect([(each.cause, "Garbage collections while it ran: 1, holding every thread for 1.0 s" in each.detail) for each in self.told]).to(
                    equal([("it waited for a free worker thread", True)]))

        with it("should keep one that ran Python for its limit among the breaks, and tell nobody before it lasts 10 seconds"):
            with patch.object(watch_module, "logger"):
                for watched in self.watch.began(FakeRun("board.show", held=12)):
                    watched.end()
                self.clock.pass_seconds(1)
            expect([self.told, [(each.action, each.figure) for each in self.watch.breaks]]).to(equal([[], [("board.show running Python on a cdd server thread", 12)]]))

        with it("should tell once of one that ran Python all that time"):
            self.watch.began(FakeRun("board.show", held=31))
            self.clock.pass_seconds(60)
            expect([(each.action, each.cause) for each in self.told]).to(equal([("board.show", "the work of board.show")]))

        # The person, 2026-12-15: whoever waits 10 seconds is stopped, however ordinary the work they wait behind is.
        with it("should tell at 10 seconds of one that waits behind a call that may take minutes, by that call's work"):
            self.watch.began(FakeRun("validate.validate", held=1, tools=_tools(is_long=True)))
            with _waiting_behind("validate.validate") as thread:
                self.watch.began(FakeRun("board.show", thread=thread))
                self.clock.pass_seconds(31)
            expect([(each.action, each.figure, each.cause) for each in self.told]).to(equal([("board.show", 10, "the work of validate.validate")]))

        # The person, 2026-12-15: a wait only just after a restart, or on the first read of a repository, is no news.
        with it("should leave out the seconds a first read went on beside it, and tell of it 10 seconds after that ended"):
            with _first_read(self.first_reads):
                self.watch.began(FakeRun("board.show"))
                self.clock.pass_seconds(45)
            told_before = len(self.told)
            self.clock.pass_seconds(60)
            expect([told_before, [each.figure for each in self.told]]).to(equal([0, [55]]))

        with it("should tell of one beside a first read that never ends once a long call would be told too"):
            with _first_read(self.first_reads):
                self.watch.began(FakeRun("board.show"))
                self.clock.pass_seconds(3600)
            expect([each.figure for each in self.told]).to(equal([610]))

        with it("should tell at 10 seconds of one that waits behind a call that makes no first read, though one goes on"):
            with _first_read(self.first_reads), _waiting_behind("validate.validate") as thread:
                self.watch.began(FakeRun("board.show", thread=thread))
                self.clock.pass_seconds(31)
            expect([(each.figure, each.cause) for each in self.told]).to(equal([(10, "the work of validate.validate")]))

        with it("should leave out the wait behind the call that makes the first read"):
            with _waiting_behind("board.show") as thread, CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(tool="board.show"))), _first_read(self.first_reads):
                self.watch.began(FakeRun("chat.show", thread=thread))
                self.clock.pass_seconds(31)
                expect(self.told).to(equal([]))

        with it("should tell of one that says it may take minutes only after 10 minutes"):
            self.watch.began(FakeRun("board.show", tools=_tools(is_long=True)))
            self.clock.pass_seconds(599)
            told_before = len(self.told)
            self.clock.pass_seconds(1)
            expect([told_before, [each.figure for each in self.told]]).to(equal([0, [600]]))

        with it("should tell nobody of one that waits for news, which waits for as long as nothing happens"):
            self.watch.began(FakeRun("board.show", tools=_tools(waits_for_news=True)))
            self.clock.pass_seconds(3600)
            expect(self.told).to(equal([]))

    # The person, 2026-12-20, on session.guidance_selection told at 10 s beside the first story-map.open_in_session of a
    # server just started: the server's start is left out of the timings.
    with context("just after the server started"):
        with before.each:
            self.watch.starting()
            self.watch.hold_to(self.targets)

        with it("should leave out the seconds of the server's start, and tell of a call 10 seconds after the start ended"):
            self.watch.began(FakeRun("session.guidance_selection"))
            self.clock.pass_seconds(STARTING_SECONDS)
            told_before = len(self.told)
            self.clock.pass_seconds(60)
            expect([told_before, [each.figure for each in self.told]]).to(equal([0, [STARTING_SECONDS + 10]]))

        with it("should tell at 10 seconds of a call begun once the start is over"):
            self.clock.pass_seconds(STARTING_SECONDS)
            self.watch.began(FakeRun("session.guidance_selection"))
            self.clock.pass_seconds(31)
            expect([each.figure for each in self.told]).to(equal([10]))

    with context("given a call made in process, answering no chat"):
        with it("should not watch it"):
            self.watch.hold_to(self.targets)
            expect(self.watch.began(FakeRun("book.rename", answers_a_chat=False))).to(equal(()))

    with context("with a memory target for the server"):
        with before.each:
            self.megabytes, self.graphs = 900.0, [_graph_of("bookshop", "main", 1200), _graph_of("bookshop", "new-shelf", 1250)]
            self.watch = ServerWatch(self.clock, megabytes=lambda: self.megabytes, graphs_open=lambda: self.graphs)
            self.watch.tell_with(self.told.append)
            work = self.watch.repository_memory()
            self.watch.hold_to([*self.targets, Target(work.node_path, MEMORY, 500, work.dataset)])

        with it("should tell of all it keeps when two sessions of one repository have their graphs open"):
            self.clock.pass_seconds(30)
            expect([each.figure for each in self.told]).to(equal([900.0]))

        with it("should tell which graphs it holds, each with its nodes"):
            self.clock.pass_seconds(30)
            expect(self.told[0].detail).to(contain("bookshop: main (1,200 nodes), new-shelf (1,250 nodes)"))

        with it("should share it out between the repositories it has open"):
            self.graphs.append(_graph_of("library", "main", 80))
            self.clock.pass_seconds(60)
            expect(self.told).to(equal([]))

        with it("should count what it keeps with no graph open as one repository's"):
            self.graphs.clear()
            self.clock.pass_seconds(30)
            expect([each.figure for each in self.told]).to(equal([900.0]))

    with context("with no memory target written yet"):
        with it("should sample no memory"):
            self.watch.hold_to(self.targets)
            self.clock.pass_seconds(600)
            expect(self.told).to(equal([]))

    with context("whose targets cannot be read"):
        with before.each:
            logging.getLogger("harness.mcp.server_watch").disabled = True

        with after.each:
            logging.getLogger("harness.mcp.server_watch").disabled = False

        with it("should watch nothing and leave the server running"):
            def unreadable():
                raise OSError("the scenarios file is gone")

            self.watch.reads_targets_with(unreadable)
            self.watch.start().join(5)
            self.watch.began(FakeRun("book.rename"))
            self.clock.pass_seconds(60)
            expect(self.told).to(equal([]))
