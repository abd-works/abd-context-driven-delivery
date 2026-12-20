"""ServerWatch: holds the cdd server's own calls and memory to the targets CDD writes for them, and has somebody told of
a limit passed. It is the one way the server tells of work that is too slow or too large."""
from __future__ import annotations

import logging
import math
import os
import sys
import threading
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from harness.agent_tools.thread_waits import BACKGROUND_RUNS, FIRST_READS, THREAD_WAITS, FirstReads
from harness.agent_tools.tool_call import SESSION_OPENING, OpenGraph, ToolCall
from harness.metrics.limit_break import Break, FoundCause, WatchedWork
from harness.metrics.measure_types import MEMORY
from harness.metrics.target import Target
from harness.metrics.watch import Teller, Watch, WatchedAction
from harness.metrics.watch_clock import WatchClock
from harness.process.heap_collections import HEAP_COLLECTIONS, CollectionsHeld, HeapCollections
from harness.process.process_memory import own_private_megabytes

logger = logging.getLogger(__name__)

# What a call does that a target of its own holds, such as an edit of one node; none for any other call.
WorkNamer = Callable[[ToolCall], WatchedWork | None]
_CHECKOUT = Path(__file__).resolve().parents[2]
_NODE = "harness/mcp/server-watch"
_LONG_ANSWERED = f"{_NODE}/long-answered"
# The limits on the seconds a call runs Python: a break of one is logged, and the call is told of by the time it takes.
_ONLY_LOGGED = frozenset((f"{_NODE}/thread-held", f"{_NODE}/long-thread-held"))
# A call that ran Python for at least this share of its time was slow by its own work; one that ran for less waited.
_OWN_WORK_SHARE = 0.5
# Another run counts as what a call waited beside once it ran Python for this share of the call's time.
_BESIDE_SHARE = 0.1
# A call whose time garbage collections held every thread for at least this share of waited through them.
_COLLECTION_SHARE = 0.5
# The cause of a call that waited through garbage collections, the same however long they took, so it is one cause.
_COLLECTED = "a garbage collection of the heap, which held every thread"
# How many of the places its thread stood in, the innermost first, are told with a break.
_PLACES_TOLD = 8
# The file whose operations only mark that a thread waits: the place that waits is the one that called them.
_MARKS_WAITS = "harness/agent_tools/thread_waits.py"
# How long the cdd server's start lasts, whose seconds are left out of what is told as slow (the person, 2026-12-20:
# server starts are not timed): restoring the open sessions' saved graphs, the first show of each page's story map, and
# clearing what ended servers left behind, which on this repository ends about 60 s after the server answers; twice
# that, so a call begun at the start is told 10 s after it ends, and one that never ends is still told.
STARTING_SECONDS = 120.0


@dataclass(frozen=True)
class RunBeside:
    """Another call running on the server as one passes its limit, or a run in the background, such as the server's
    warm-up, named by what it does; the seconds it has held its thread running Python, since it may be what held the
    interpreter (#136, #207); and whether a target holds its own work, as one that edits or reads the graph again, which
    the calls behind it wait for."""

    name: str
    seconds_held: float
    is_held_to_target: bool = False


class RunOnServer(Protocol):
    """One run of a tool on a worker thread of the server, which every call waiting for it shares: however often a chat
    calls again for its outcome, it is one action."""

    call: ToolCall

    @property
    def thread(self) -> int | None:
        """The worker thread the run is on; none before it starts and once it is over."""

    @property
    def seconds_held(self) -> float:
        """The seconds it has held that thread running Python, the waits left out."""

    @property
    def beside(self) -> list[RunBeside]:
        """Everything else running on the server now."""

    @property
    def awaiting(self) -> str:
        """What the run awaits on the event loop, holding no thread, as the cause of its wait, such as the work of its tool
        on the other lane; nothing while it does not."""


class ServerWatch:
    """The server's one *Watch*. Each run of a chat's call is one action. A run whose work has a target of its own, such
    as an edit of one node, is held to that target by the time that passes. Any other is told of by the time that passes
    too, so one that never ends is told; only a tool that waits for news waits for as long as nothing happens. The
    seconds it runs Python are held to a limit of their own and only logged, since every chat shares the server's one
    interpreter (#113, #125). The
    modules above name a run's work (``names_work_with``), read the targets (``reads_targets_with``) and say who is told
    (``tell_with``), so the server imports none of them. megabytes reads the process's memory and graphs_open the graphs
    it holds for its sessions. The seconds a first read of a graph goes on beside a call, as just after a restart, are
    left out of when it is told (first_reads), up to the minutes a long call may take. The garbage collections of the
    heap a call went through are told with it (collections), and named as its cause when they held every thread for
    most of its time, since none of the calls beside it then ran either (card fa6d7e4925af). The process keeps one
    (``SERVER_WATCH``); until its targets are read it watches nothing."""

    def __init__(self, clock: WatchClock | None = None, megabytes: Callable[[], float | None] = own_private_megabytes,
                 graphs_open: Callable[[], list[OpenGraph]] = SESSION_OPENING.graphs_open, first_reads: FirstReads = FIRST_READS,
                 collections: HeapCollections = HEAP_COLLECTIONS) -> None:
        self._clock = clock or WatchClock()
        self._watch = Watch(clock=self._clock)
        # When the server's start ends, on the watch's clock; none for a watch whose server never started, as in process.
        self._start_ends: float | None = None
        self._megabytes = megabytes
        self._graphs_open = graphs_open
        self._first_reads = first_reads
        self._collections = collections
        # The most a first read is waited for before a call beside it is told after all: the limit of a long call.
        self._longest_first_read = 0.0
        self._named: WorkNamer = lambda call: None
        self._read_targets: Callable[[], Iterable[Target]] = tuple
        self._samples_memory = False
        self.tells_from(lambda target: target.limit)

    def names_work_with(self, named: WorkNamer) -> None:
        """Have named(call) say what work a call does that has a target of its own."""
        self._named = named

    def reads_targets_with(self, read: Callable[[], Iterable[Target]]) -> None:
        """Have read() answer the targets CDD writes for its server, as the server starts."""
        self._read_targets = read

    def tell_with(self, tell: Teller | None) -> Teller | None:
        """Have tell(a break) tell somebody of each limit passed; answers the teller it replaces."""
        return self._watch.tell_with(tell)

    def tells_from(self, told_from: Callable[[Target], float]) -> None:
        """Tell a limit passed only once its figure reaches told_from(its target); a smaller one is logged, and so is
        any limit on the seconds a call runs Python, whose call is told of by the time it takes."""
        self._watch.tells_from(lambda target: math.inf if target.node_path in _ONLY_LOGGED else told_from(target))

    @property
    def breaks(self) -> list[Break]:
        return self._watch.breaks

    def start(self) -> threading.Thread:
        """Read the targets on a thread of its own, as the server starts, and hold its work to them from then on,
        listening for the heap's garbage collections. Answers that thread."""
        self.starting()
        self._collections.listen()
        reading = threading.Thread(target=self._started, name="read-server-targets", daemon=True)
        reading.start()
        return reading

    def starting(self) -> None:
        """The server starts now: the seconds of its start (STARTING_SECONDS) are left out of what is told of any call."""
        self._start_ends = self._clock.now() + STARTING_SECONDS

    def hold_to(self, targets: Iterable[Target]) -> None:
        """Hold each run that starts from now on to targets, and the server's memory."""
        targets = tuple(targets)
        self._watch.hold_to(targets)
        self._longest_first_read = max((target.limit for target in targets if target.node_path == _LONG_ANSWERED), default=0.0)
        work = self.repository_memory()
        if not self._samples_memory and self._watch.holds(work, MEMORY):
            self._samples_memory = True
            self._watch.memory(work, self._megabytes_a_repository, self._found_holding)

    def began(self, run: RunOnServer) -> tuple[WatchedAction, ...]:
        """Start watching run, a tool's run that just began: what is watched of it, for the caller to end with it; none
        for a call made in process, which answers no chat."""
        call = run.call
        if not call.request.answers_a_chat:
            return ()

        read_before = self._first_reads.seconds
        began_at = self._clock.now()

        def found(seconds: float) -> FoundCause:
            return self._found(run, seconds, read_before, began_at)

        work = self._named(call)
        if work is not None and self._watch.holds(work):
            return (self._watch.action(work, found=found),)
        is_long = self._is_long(call)
        held = self._watch.action(self.long_thread_held(call) if is_long else self.thread_held(call), seconds=lambda: run.seconds_held, found=found)
        if self._waits_for_news(call):
            return (held,)
        return held, self._watch.action(self.long_answered(call) if is_long else self.answered(call), found=found)

    def is_held_to_target(self, call: ToolCall) -> bool:
        """Whether a target holds call's own work, such as an edit's."""
        work = self._named(call)
        return work is not None and self._watch.holds(work)

    def thread_held(self, call: ToolCall) -> WatchedWork:
        """The work of running Python for call on a thread of the server.

        Target: speed at most 10 s on dataset one-chat-call"""
        return self._holding(call, "thread-held", "one-chat-call")

    def long_thread_held(self, call: ToolCall) -> WatchedWork:
        """The work of running Python for call, whose operation says it may take minutes (``@long_call``).

        Target: speed at most 600 s on dataset one-long-chat-call"""
        return self._holding(call, "long-thread-held", "one-long-chat-call")

    def answered(self, call: ToolCall) -> WatchedWork:
        """The work of answering call, its waits included: a chat and the person stand still meanwhile, and a call that
        never ends would otherwise be told to nobody (the person, 2026-12-15).

        Target: speed at most 10 s on dataset one-chat-call"""
        return self._answering(call, "answered", "one-chat-call")

    def long_answered(self, call: ToolCall) -> WatchedWork:
        """The work of answering call, its waits included, whose operation says it may take minutes (``@long_call``).

        Target: speed at most 600 s on dataset one-long-chat-call"""
        return self._answering(call, "long-answered", "one-long-chat-call")

    def repository_memory(self) -> WatchedWork:
        """The work of serving one repository for as long as the server runs: all the memory the server's process keeps
        for itself, divided by the repositories whose graph it holds open. A worktree counts with its main clone, and
        every session of one repository shares the one limit. The limit is twice the size of the repository on disk,
        here 250 MB, which is also what the server aims at (the person, 2026-12-14).

        Target: memory at most 500 MB on dataset one-repository-of-250-mb"""
        return WatchedWork(f"{_NODE}/repository-memory", "one-repository-of-250-mb", "the cdd server's memory for each repository it has open")

    def _megabytes_a_repository(self) -> float | None:
        megabytes = self._megabytes()
        return None if megabytes is None else megabytes / max(1, len({graph.repository for graph in self._graphs_open()}))

    def _found_holding(self, _megabytes: float) -> FoundCause:
        """What the server holds as its memory passes the limit: each graph open, with its nodes, by its repository. The
        cause is left unnamed, since memory is one break however many graphs make it."""
        graphs = [(graph.repository, graph.session, graph.count_nodes()) for graph in self._graphs_open()]
        held = "; ".join(
            f"{repository}: " + ", ".join(f"{session} ({nodes:,} nodes)" for of, session, nodes in graphs if of == repository)
            for repository in sorted({repository for repository, _, _ in graphs}))
        return FoundCause("", f"The graphs it holds open: {held or 'none'}. Server process {os.getpid()}.")

    def _holding(self, call: ToolCall, operation: str, dataset: str) -> WatchedWork:
        tool = call.request.tool
        return WatchedWork(f"{_NODE}/{operation}", dataset, "the cdd server's threads", action=f"{tool} running Python on a cdd server thread", asked_by=call.chat_id)

    def _answering(self, call: ToolCall, operation: str, dataset: str) -> WatchedWork:
        return WatchedWork(f"{_NODE}/{operation}", dataset, "the calls the cdd server answers", action=call.request.tool, asked_by=call.chat_id)

    def _waits_for_news(self, call: ToolCall) -> bool:
        host = call.request.mcp_host
        return host is not None and host.checkout_toolsets.waits_for_news(call.request.tool)

    def _is_long(self, call: ToolCall) -> bool:
        host = call.request.mcp_host
        return host is not None and host.checkout_toolsets.is_long_call(call.request.tool)

    def _started(self) -> None:
        with BACKGROUND_RUNS.running("read-server-targets, reading the limits the cdd server is held to"):
            try:
                self.hold_to(self._read_targets())
            except Exception:  # the server goes on without its watch, and its log says so
                logger.exception("the cdd server's targets could not be read, so nothing of it is watched")

    def _found(self, run: RunOnServer, seconds: float, read_before: float, began_at: float) -> FoundCause:
        """What made run slow as it stands now, seconds in: its own work, when it ran Python most of that time; else
        the work of the call that holds the lock it waits for, or of what it waited beside, named as that run's own is, so
        every call behind one long call is one cause with it; else the place in the code it waits in. The seconds first
        reads went on since it began, read_before the seconds of them before, are no news, unless it waits behind a call
        that makes none; so are the seconds of the server's start since it began, at began_at."""
        held, beside, places = run.seconds_held, run.beside, _places_of(run.thread)
        running = ", ".join(f"{other.name} (ran Python for {other.seconds_held:.1f} s)" for other in beside) or "nothing else"
        stood = " < ".join(f"{place.operation} ({place.file}:{place.line})" for place in places) or "no operation of CDD, or it was over by then"
        collected = self._collections.held_within(seconds)
        detail = (f"It ran Python for {held:.1f} s of {seconds:.1f} s. Running beside it: {running}. Its thread stood in: {stood}. "
                  f"{_collections_told(collected)}Server process {os.getpid()}.")
        behind = THREAD_WAITS.waits_behind(run.thread)
        is_elsewhere = behind and not self._first_reads.is_made_by(behind)
        first_read = 0.0 if is_elsewhere else min(self._first_reads.seconds - read_before, self._longest_first_read)
        cause = _COLLECTED if held < seconds * _OWN_WORK_SHARE <= collected.seconds else self._cause(run, seconds, held, behind, beside, places)
        # A first read made during the start is part of it, so the larger of the two is left out, never both.
        return FoundCause(cause, detail, max(first_read, self._starting_seconds_since(began_at)))

    def _starting_seconds_since(self, began_at: float) -> float:
        """The seconds of the server's start that have passed since began_at; none once it began after the start."""
        if self._start_ends is None:
            return 0.0
        return max(0.0, min(self._clock.now(), self._start_ends) - began_at)

    def _cause(self, run: RunOnServer, seconds: float, held: float, waits_behind: str, beside: list[RunBeside], places: list[_Place]) -> str:
        if held >= seconds * _OWN_WORK_SHARE:
            return f"the work of {run.call.request.tool}"
        if waits_behind:
            return f"the work of {waits_behind}"
        if run.thread is None and run.awaiting:
            # It awaits something on the event loop, holding no thread, such as the other lane's answer.
            return run.awaiting
        waited_beside = [other for other in beside if other.is_held_to_target or other.seconds_held >= seconds * _BESIDE_SHARE]
        if waited_beside:
            return f"the work of {max(waited_beside, key=lambda other: other.seconds_held).name}"
        if run.thread is None:
            # It has no worker thread yet: every one it may run on is taken (card bdf717056bba).
            return "it waited for a free worker thread"
        waits_in = next((place for place in places if place.file != _MARKS_WAITS), None)
        return f"it waited in {waits_in.operation}" if waits_in is not None else f"{run.call.request.tool} waited, with nothing else running"


def _collections_told(collected: CollectionsHeld) -> str:
    """The garbage collections a call went through, as its break tells them; nothing when it went through none."""
    if not collected.count:
        return ""
    return f"Garbage collections while it ran: {collected.count}, holding every thread for {collected.seconds:.1f} s, the longest {collected.longest:.1f} s. "


@dataclass(frozen=True)
class _Place:
    """One operation of CDD a thread stands in: its name with its class, its file from the checkout, and the line."""

    operation: str
    file: str
    line: int


def _places_of(thread: int | None) -> list[_Place]:
    """The operations of CDD thread stands in now, the innermost first; none for a thread that has not started."""
    frame = sys._current_frames().get(thread) if thread is not None else None
    places: list[_Place] = []
    while frame is not None and len(places) < _PLACES_TOLD:
        file = Path(frame.f_code.co_filename)
        if file.is_relative_to(_CHECKOUT) and "site-packages" not in file.parts:
            places.append(_Place(frame.f_code.co_qualname, file.relative_to(_CHECKOUT).as_posix(), frame.f_lineno or 0))
        frame = frame.f_back
    return places


SERVER_WATCH = ServerWatch()
