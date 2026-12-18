"""Specs for the time a thread spends waiting rather than running Python: on a worker process, or for a lock another
call's build holds, so the server watch tells a call that holds the interpreter from one that only waits (#125)."""

import threading
import time
from unittest.mock import patch

from expects import be, be_above, be_below, contain, equal, expect
from mamba import before, context, description, it

from harness.agent_tools import thread_waits
from harness.agent_tools.thread_waits import BACKGROUND_RUNS, CALLS_GO_FIRST_SECONDS, CALLS_SHARE, GIVE_WAY_AFTER_SECONDS, GIVE_WAY_EVERY, GIVE_WAY_SECONDS, THREAD_WAITS, WaitedLock, WaitedTurn
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest

# Long enough to measure; short enough to keep each example inside the unit tier's budget.
WAIT_SECONDS = 0.01
# How far apart Windows updates the time it counts for a thread.
CLOCK_STEP_SECONDS = 0.016


def _waited_while(work) -> float:
    """The seconds this thread spent waiting while work ran."""
    thread = threading.get_ident()
    before_work = THREAD_WAITS.seconds_waited(thread)
    work()
    return THREAD_WAITS.seconds_waited(thread) - before_work


def _held_by_another_thread(lock: WaitedLock, seconds: float) -> threading.Thread:
    """A thread that takes lock, holds it for seconds, then lets it go; started once it holds the lock."""
    taken = threading.Event()

    def hold():
        with lock:
            taken.set()
            time.sleep(seconds)

    holder = threading.Thread(target=hold)
    holder.start()
    taken.wait(1)
    return holder


with description("the time a thread waits"):

    with context("that waits"):

        with it("should count the seconds it waited"):
            expect(_waited_while(lambda: _wait(WAIT_SECONDS))).to(be_above(WAIT_SECONDS * 0.9))

        with it("should count the wait still going when it is asked"):
            thread = threading.get_ident()
            with THREAD_WAITS.waiting():
                started = THREAD_WAITS.seconds_waited(thread)
                time.sleep(WAIT_SECONDS)
                expect(THREAD_WAITS.seconds_waited(thread) - started).to(be_above(WAIT_SECONDS * 0.9))

        with context("inside another wait"):

            with it("should count the time once"):
                def nested():
                    with THREAD_WAITS.waiting():
                        _wait(WAIT_SECONDS)

                expect(_waited_while(nested)).to(be_below(WAIT_SECONDS * 1.9))

    with context("that runs Python"):

        with it("should count no wait"):
            expect(_waited_while(lambda: time.sleep(WAIT_SECONDS))).to(equal(0.0))

    with context("on another thread"):

        with it("should count none of this thread's wait"):
            other = []
            waiter = threading.Thread(target=lambda: other.append(_waited_while(lambda: time.sleep(WAIT_SECONDS))))
            with THREAD_WAITS.waiting():
                waiter.start()
                waiter.join()
            expect(other).to(equal([0.0]))


def _ran_while(work) -> float:
    """The seconds this thread ran, as the system counts them, while work ran."""
    thread = threading.get_ident()
    before_work = THREAD_WAITS.seconds_running(thread)
    work()
    return THREAD_WAITS.seconds_running(thread) - before_work


def _run_python(seconds: float) -> None:
    """Run Python until this thread has had the processor for seconds, however long that takes on a busy machine."""
    until = time.thread_time() + seconds
    while time.thread_time() < until:
        pass


# server-health.report was told as holding a server thread for over 10 seconds while graph.batch and board.overview ran:
# its thread had only queued for the interpreter they held, a wait no code marks.
with description("the time a thread runs"):

    with context("that runs Python"):

        with it("should count the seconds it had the processor"):
            expect(_ran_while(lambda: _run_python(CLOCK_STEP_SECONDS * 2))).to(be_above(CLOCK_STEP_SECONDS * 0.9))

    with context("that stands still without marking a wait, as one queueing for the interpreter does"):

        with it("should count none of the time"):
            expect(_ran_while(lambda: time.sleep(CLOCK_STEP_SECONDS * 2))).to(be_below(CLOCK_STEP_SECONDS * 1.1))

    with context("on a system that does not tell one thread's time from another's"):

        with it("should count the time that passes, less the waits that are marked"):
            def stand_still_then_wait():
                time.sleep(WAIT_SECONDS)
                _wait(WAIT_SECONDS * 3)

            with patch.object(thread_waits, "_processor_seconds", lambda _thread: None):
                ran = _ran_while(stand_still_then_wait)
            expect(ran).to(be_above(WAIT_SECONDS * 0.9))
            expect(ran).to(be_below(WAIT_SECONDS * 2.5))


with description("a lock whose taking counts as waiting"):

    with before.each:
        self.lock = WaitedLock()

    with context("that another thread holds"):

        with it("should count the time spent waiting to take it"):
            holder = _held_by_another_thread(self.lock, WAIT_SECONDS)

            def take():
                with self.lock:
                    pass

            waited = _waited_while(take)
            holder.join()
            expect(waited).to(be_above(WAIT_SECONDS * 0.5))

        # Card 01e03b756548: a graph's catch-up after a restart gives way to every call that waits for the graph.
        with it("should name the thread waiting to take it"):
            expect(_waiters_seen(self.lock)).to(equal("the waiting thread"))

        # Card d2da51596261: the Story UI's poll waits briefly in line for the edit turn, and no longer.
        with it("should be refused to a taking that waits in line for less than the holder holds it"):
            holder = _held_by_another_thread(self.lock, WAIT_SECONDS)
            taken = self.lock.take_within(WAIT_SECONDS / 10)
            holder.join()
            expect(taken).to(equal(False))

        with it("should be given to a taking that waits in line for longer than the holder holds it"):
            holder = _held_by_another_thread(self.lock, WAIT_SECONDS / 10)
            taken = self.lock.take_within(WAIT_SECONDS * 5)
            if taken:
                self.lock.release()
            holder.join()
            expect(taken).to(equal(True))

    # A render after a restart waited seven minutes on another call's whole read of the graph and heard nothing, so
    # Claude Code gave up on it after five (card c68d1011c2f3).
    with context("that another call holds while it reads for longer than a call waits between reports"):
        with before.each:
            self.lock = WaitedLock(report_seconds=WAIT_SECONDS / 2)

        with it("should tell the waiting call's caller which call holds it and what that call last said it is doing"):
            holder = _held_by_a_call(self.lock, WAIT_SECONDS * 3, ToolCall(request=ToolRequest(tool="ux.render_story_canvas")))
            expect(_heard_while_waiting(self.lock, holder)).to(contain("Waiting for ux.render_story_canvas to finish with the graph: Reading the graph"))

        with it("should answer which tool's call the waiting thread waits behind, and none once it has the lock"):
            holder = _held_by_a_call(self.lock, WAIT_SECONDS, ToolCall(request=ToolRequest(tool="ux.render_story_canvas")))
            seen = []
            waiter = threading.Thread(target=lambda: [self.lock.take(), seen.append(THREAD_WAITS.waits_behind(threading.get_ident())), self.lock.release()])
            waiter.start()
            while not self.lock.waiters:
                time.sleep(0.001)
            seen.append(THREAD_WAITS.waits_behind(waiter.ident))
            waiter.join()
            holder.join()
            expect(seen).to(equal(["ux.render_story_canvas", ""]))

        with it("should tell it another change of the graph holds it, when no call holds it"):
            holder = _held_by_a_call(self.lock, WAIT_SECONDS * 3, None)
            expect(_heard_while_waiting(self.lock, holder)).to(contain("Waiting for another change of the graph to finish"))

    # Card 74a760f4e2c9: a class added to a model waited 16 s for the graph while the server's own work held it, and the
    # server log said only that it "waited in GraphReads.taken", naming nothing that held it.
    with context("that a run in the background holds, answering no call"):
        with before.each:
            self.lock = WaitedLock(report_seconds=WAIT_SECONDS / 2)

        with it("should answer the run the waiting thread waits behind"):
            holder = _held_by_a_run(self.lock, WAIT_SECONDS, "catch-up of the rules not run yet")
            expect(_waits_behind_seen(self.lock, holder)).to(equal("catch-up of the rules not run yet"))

        with it("should tell the waiting call's caller which run holds it"):
            holder = _held_by_a_run(self.lock, WAIT_SECONDS * 3, "catch-up of the rules not run yet")
            expect(_heard_while_waiting(self.lock, holder)).to(contain("Waiting for catch-up of the rules not run yet to finish with the graph"))

    with context("that a thread holds that answers no call and runs nothing in the background"):
        with before.each:
            self.lock = WaitedLock()

        with it("should answer the thread the waiting thread waits behind, by its name"):
            holder = _held_by_another_thread(self.lock, WAIT_SECONDS)
            expect(_waits_behind_seen(self.lock, holder)).to(equal(f"the thread {holder.name}"))

    # Card 9b39e3b56078: the Story UI's poll only tries for the graph's reads, so the read of every file, which lets them
    # go only to a thread waiting for them, held them from it for minutes.
    with context("that a thread only tries for, between other work"):

        with it("should name that thread as waiting while it is in line"):
            expect(_named_in_line(self.lock)).to(equal(frozenset({threading.get_ident()})))

        with it("should name it no longer once it left the line"):
            _named_in_line(self.lock)
            expect(self.lock.waiters).to(equal(frozenset()))

    with context("that is free"):

        with it("should name no thread waiting to take it"):
            expect(self.lock.waiters).to(equal(frozenset()))

        with it("should tell the call that takes it nothing"):
            lock = WaitedLock(report_seconds=WAIT_SECONDS / 2)
            let_go = _held_by_a_call(lock, 0, None)
            let_go.join()
            expect(_heard_while_waiting(lock, let_go)).to(equal([]))

    with context("that this thread already holds"):

        with it("should be taken again"):
            with self.lock:
                with self.lock:
                    taken_twice = True
            expect(taken_twice).to(equal(True))

    with context("that this thread took twice and let go of once"):

        with it("should still be held here"):
            self.lock.take()
            self.lock.take()
            self.lock.release()
            held = self.lock.is_held_here
            self.lock.release()
            expect([held, self.lock.is_held_here]).to(equal([True, False]))

        with it("should not be held here by another thread"):
            holder = _held_by_another_thread(self.lock, WAIT_SECONDS)
            held_here = self.lock.is_held_here
            holder.join()
            expect(held_here).to(equal(False))

        with it("should stay held by its holder when another thread releases it"):
            self.lock.take()
            outcome = []

            def release_elsewhere():
                try:
                    self.lock.release()
                except RuntimeError:
                    outcome.append("refused")

            thread = threading.Thread(target=release_elsewhere)
            thread.start()
            thread.join()
            held = self.lock.is_held_here
            self.lock.release()
            expect([outcome, held, self.lock.is_held_here]).to(equal([["refused"], True, False]))

    with context("that is let go"):

        with it("should be free for another thread"):
            with self.lock:
                pass
            holder = _held_by_another_thread(self.lock, 0)
            holder.join()
            expect(holder.is_alive()).to(equal(False))


    # Card efe516485ccf: an after-edit check held the graph's reads through a worker's whole build.
    with context("that this thread holds twice and lets go of wholly for a while"):

        with before.each:
            self.lock.take()
            self.lock.take()
            self.free_meanwhile = _free_while_let_go(self.lock)
            self.held_after = self.lock.is_held_here
            self.lock.release()
            self.lock.release()

        with it("should be free for another thread meanwhile"):
            expect(self.free_meanwhile).to(equal(True))

        with it("should be held as many times again after"):
            expect([self.held_after, self.lock.is_held_here]).to(equal([True, False]))

    with context("that this thread gives way with while another thread waits to take it"):
        with before.each:
            self.taken: list[str] = []

        with it("should be taken by the waiting thread before this thread takes it again"):
            with self.lock:
                waiter = _waiting_for(self.lock, lambda: self.taken.append("the waiting thread"))
            self.lock.give_way()
            with self.lock:
                self.taken.append("this thread")
            waiter.join()
            expect(self.taken).to(equal(["the waiting thread", "this thread"]))


# Issue #197: after-edit checks and a graph.batch waited a minute for a graph's worker, at a plain lock, and the server
# watch counted the whole wait as their thread running Python.
with description("a turn whose wait counts as waiting"):

    with before.each:
        self.turn = WaitedTurn()

    with context("that another thread holds"):

        with it("should count the time spent waiting for it"):
            holder = _held_by_another_thread(self.turn, WAIT_SECONDS)

            def take():
                with self.turn:
                    pass

            waited = _waited_while(take)
            holder.join()
            expect(waited).to(be_above(WAIT_SECONDS * 0.5))

        with it("should not be taken by a thread that will not wait"):
            holder = _held_by_another_thread(self.turn, WAIT_SECONDS)
            taken = self.turn.acquire(blocking=False)
            holder.join()
            expect(taken).to(equal(False))

        with it("should say it is held"):
            holder = _held_by_another_thread(self.turn, WAIT_SECONDS)
            held = self.turn.locked()
            holder.join()
            expect(held).to(equal(True))

        with it("should name the thread waiting for it"):
            expect(_waiters_seen(self.turn)).to(equal("the waiting thread"))

    with context("that is free"):

        with it("should name no thread waiting for it"):
            expect(self.turn.waiters).to(equal(frozenset()))

        with it("should count no wait to take it"):
            def take():
                self.turn.acquire()
                self.turn.release()

            expect(_waited_while(take)).to(equal(0.0))


def _named_in_line(lock: WaitedLock) -> frozenset[int]:
    """The threads lock names as waiting while this thread is in line for it."""
    line = lock.waiting_in_line()
    with line:
        return lock.waiters


def _waiters_seen(lock: WaitedLock | WaitedTurn) -> str:
    """Who lock names as waiting while another thread holds it and a third waits to take it: the waiting thread, or
    what it names instead."""
    holder = _held_by_another_thread(lock, WAIT_SECONDS * 5)
    waiter = threading.Thread(target=lambda: lock.__enter__() and lock.__exit__(None, None, None))
    waiter.start()
    deadline = time.monotonic() + WAIT_SECONDS * 4
    while not lock.waiters and time.monotonic() < deadline:
        time.sleep(WAIT_SECONDS / 10)
    seen = lock.waiters
    holder.join()
    waiter.join()
    return "the waiting thread" if seen == frozenset({waiter.ident}) else f"{seen} instead of {waiter.ident}"


def _waiting_for(lock: WaitedLock, then) -> threading.Thread:
    """A thread waiting to take lock, which calls then once it holds it; started once it waits."""

    def take():
        with lock:
            then()

    waiter = threading.Thread(target=take)
    waiter.start()
    deadline = time.monotonic() + 1
    while not lock.waiters and time.monotonic() < deadline:
        time.sleep(WAIT_SECONDS / 10)
    return waiter


def _free_while_let_go(lock: WaitedLock) -> bool:
    """Whether another thread could take lock and let it go while this thread lets go of it wholly."""
    letting_go = lock.let_go()
    letting_go.__enter__()
    try:
        holder = _held_by_another_thread(lock, 0)
        holder.join(5)
        return not holder.is_alive()
    finally:
        letting_go.__exit__(None, None, None)


def _held_by_a_call(lock: WaitedLock, seconds: float, call: ToolCall | None) -> threading.Thread:
    """A thread answering call, or none, that takes lock, says it is reading the graph, holds the lock for seconds, then
    lets it go; started once it holds the lock."""
    taken = threading.Event()

    def hold():
        if call is None:
            with lock:
                taken.set()
                time.sleep(seconds)
            return
        with CALLS_BEING_ANSWERED.answering(call), lock:
            call.report_progress("Reading the graph")
            taken.set()
            time.sleep(seconds)

    holder = threading.Thread(target=hold)
    holder.start()
    taken.wait(1)
    return holder


def _held_by_a_run(lock: WaitedLock, seconds: float, name: str) -> threading.Thread:
    """A thread making the run in the background called name, answering no call, that takes lock and holds it for
    seconds, then lets it go; started once it holds the lock."""
    taken = threading.Event()

    def hold():
        with BACKGROUND_RUNS.running(name), lock:
            taken.set()
            time.sleep(seconds)

    holder = threading.Thread(target=hold)
    holder.start()
    taken.wait(1)
    return holder


def _waits_behind_seen(lock: WaitedLock, holder: threading.Thread) -> str:
    """What a thread waiting to take lock, which holder holds, is said to wait behind while it waits."""
    waiter = threading.Thread(target=lambda: [lock.take(), lock.release()])
    waiter.start()
    while not lock.waiters:
        time.sleep(0.001)
    seen = THREAD_WAITS.waits_behind(waiter.ident)
    waiter.join()
    holder.join()
    return seen


def _heard_while_waiting(lock: WaitedLock, holder: threading.Thread) -> list[str]:
    """What a call that listens to its progress hears while it takes lock, which holder holds."""
    heard: list[str] = []
    with CALLS_BEING_ANSWERED.answering(ToolCall(reporter=heard.append)), lock:
        pass
    holder.join()
    return heard


def _wait(seconds: float) -> None:
    with THREAD_WAITS.waiting():
        time.sleep(seconds)


class _CallBeside:
    """A call answered on another thread for seconds, running Python or waiting, and when it ended."""

    def __init__(self, seconds: float, waits: bool = False) -> None:
        self.ended = 0.0
        self._seconds = seconds
        self._waits = waits
        self._began = threading.Event()
        self._thread = threading.Thread(target=self._answer)

    def __enter__(self) -> "_CallBeside":
        self._thread.start()
        self._began.wait(1)
        return self

    def __exit__(self, *_exc) -> None:
        self._thread.join(1)

    def _answer(self) -> None:
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(tool="board.overview"))):
            self._began.set()
            if self._waits:
                _wait(self._seconds)
            else:
                time.sleep(self._seconds)
        self.ended = time.perf_counter()


class _CallWaitingBeside:
    """A call answered on another thread that only waits, until the block ends: no sleep, so a spec counting a run's
    pauses in place of sleeping them counts none of the call's."""

    def __init__(self) -> None:
        self._began, self._done = threading.Event(), threading.Event()
        self._thread = threading.Thread(target=self._answer)

    def __enter__(self) -> "_CallWaitingBeside":
        self._thread.start()
        self._began.wait(1)
        return self

    def __exit__(self, *_exc) -> None:
        self._done.set()
        self._thread.join(1)

    def _answer(self) -> None:
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(tool="ooad-class.new_class_after"))), THREAD_WAITS.waiting():
            self._began.set()
            self._done.wait(1)


def _gone_through_in_the_background() -> float:
    """When this thread, running in the background, went through one batch of items and its pause."""
    with BACKGROUND_RUNS.running("warm-up"):
        list(BACKGROUND_RUNS.through(range(GIVE_WAY_EVERY)))
    return time.perf_counter()


def _held_long(items: int) -> list[int]:
    """items items, each holding the interpreter a little longer than a run goes on between two pauses."""
    found = []
    for item in range(items):
        began = time.perf_counter()
        while time.perf_counter() - began < GIVE_WAY_AFTER_SECONDS * 1.2:
            pass
        found.append(item)
    return found


def _long_items_gone_through_in_the_background(items: int) -> float:
    """The seconds this thread, running in the background, took to go through items that each hold it a while."""
    began = time.perf_counter()
    with BACKGROUND_RUNS.running("warm-up"):
        for _ in BACKGROUND_RUNS.through(_long_items(items)):
            pass
    return time.perf_counter() - began


def _long_items(items: int):
    for item in range(items):
        yield _held_long(1)[0] + item


def _turn_held_beside(work) -> None:
    """Run work while another thread, running in the background, holds the background's turn."""
    holding, done = threading.Event(), threading.Event()

    def restore():
        with BACKGROUND_RUNS.running("warm-graph-other"), BACKGROUND_RUNS.one_at_a_time():
            holding.set()
            done.wait(1)

    other = threading.Thread(target=restore)
    other.start()
    holding.wait(1)
    try:
        work()
    finally:
        done.set()
        other.join(1)


def _queued_behind_the_turn() -> None:
    with BACKGROUND_RUNS.running("warm-graph-queued"), BACKGROUND_RUNS.one_at_a_time():
        pass


class Paused:
    """The pauses a run in the background makes to give way, counted in place of sleeping them."""

    def __enter__(self) -> "Paused":
        self._patch = patch("harness.agent_tools.thread_waits.time.sleep")
        self.sleep = self._patch.start()
        return self

    @property
    def count(self) -> int:
        return self.sleep.call_count

    def __exit__(self, *_exc) -> None:
        self._patch.stop()


# #207: the cdd server's warm-up restored a saved graph of 396 000 edges in its own interpreter without a pause, and
# every call reading files beside it waited 5 ms for the interpreter after each read: board.overview took 30 s.
with description("a long run of Python in the background"):

    with context("that this thread runs"):

        with it("should go through every item in order"):
            with BACKGROUND_RUNS.running("warm-up"), Paused():
                expect(list(BACKGROUND_RUNS.through(range(GIVE_WAY_EVERY * 3)))).to(equal(list(range(GIVE_WAY_EVERY * 3))))

        with it("should give way once after each batch of items"):
            with BACKGROUND_RUNS.running("warm-up"), Paused() as paused:
                list(BACKGROUND_RUNS.through(range(GIVE_WAY_EVERY * 3 + 1)))
            expect(paused.count).to(equal(3))

        # #213: a batch of parts of a saved graph held the interpreter several milliseconds, and every call coming back
        # from a system call waited for it.
        with it("should give way once it has gone on a couple of milliseconds, before its batch ends"):
            with BACKGROUND_RUNS.running("warm-up"), Paused() as paused:
                list(BACKGROUND_RUNS.through(_long_items(3)))
            expect(paused.count).to(equal(3))

        with it("should be named among the runs going on"):
            with BACKGROUND_RUNS.running("warm-up"):
                expect([run.name for run in BACKGROUND_RUNS.now]).to(contain("warm-up"))

        with it("should count the time it gives way as waiting, not as running Python"):
            with BACKGROUND_RUNS.running("warm-up"):
                expect(_waited_while(lambda: list(BACKGROUND_RUNS.through(range(GIVE_WAY_EVERY * 5))))).to(be_above(GIVE_WAY_SECONDS * 4))

        with context("inside another run of this thread"):

            with it("should be counted as the outer run"):
                with BACKGROUND_RUNS.running("warm-up"), BACKGROUND_RUNS.running("restore"):
                    expect([run.name for run in BACKGROUND_RUNS.now]).to(equal(["warm-up"]))

        with context("that has ended"):

            with it("should no longer be named among the runs going on"):
                with BACKGROUND_RUNS.running("warm-up"):
                    pass
                expect(BACKGROUND_RUNS.now).to(equal([]))

        # #211: three warm reads restoring large saved graphs at a start stretched board.overview to over 10 s.
        with context("while a call begun under a second ago runs Python on another thread"):

            with it("should wait at its pause until that call ends"):
                with _CallBeside(0.03) as call:
                    finished = _gone_through_in_the_background()
                expect(finished).to(be_above(call.ended))

        with context("while a call on another thread only waits"):

            with it("should not wait for that call"):
                with _CallBeside(0.08, waits=True) as call:
                    finished = _gone_through_in_the_background()
                expect(finished).to(be_below(call.ended))

        # #213: board.overview, running a little over a second, waited over 10 s beside one restore of a saved graph.
        with context("while a call on another thread has run longer than a second"):

            with it("should not wait for that call to end"):
                with patch("harness.agent_tools.thread_waits.CALLS_GO_FIRST_SECONDS", 0.0), _CallBeside(0.08) as call:
                    finished = _gone_through_in_the_background()
                expect(finished).to(be_below(call.ended))

            with it("should leave the interpreter to that call for most of the time it goes on"):
                with patch("harness.agent_tools.thread_waits.CALLS_GO_FIRST_SECONDS", 0.0), _CallBeside(0.08):
                    took = _long_items_gone_through_in_the_background(2)
                expect(took).to(be_above(2 * GIVE_WAY_AFTER_SECONDS * CALLS_SHARE))

        with context("that restores a saved graph while another such run holds the background's turn"):

            with it("should begin only once the other lets go of the turn"):
                began: list[float] = []
                let_go: list[float] = []

                def mine():
                    with BACKGROUND_RUNS.running("warm-graph-mine"), BACKGROUND_RUNS.one_at_a_time():
                        began.append(time.perf_counter())

                def work():
                    waiting = threading.Thread(target=mine)
                    waiting.start()
                    time.sleep(0.02)
                    let_go.append(time.perf_counter())
                    return waiting

                waiting: list[threading.Thread] = []
                _turn_held_beside(lambda: waiting.append(work()))
                waiting[0].join(1)
                expect(began[0]).to(be_above(let_go[0]))

            with it("should not be waited for by a call that waits for it to end"):
                def waited_for() -> None:
                    queued = threading.Thread(target=_queued_behind_the_turn)
                    queued.start()
                    while queued.ident is None or not THREAD_WAITS.is_waiting(queued.ident):
                        time.sleep(0.001)
                    began = time.perf_counter()
                    BACKGROUND_RUNS.joined(queued, lambda: None, 10.0)
                    took.append(time.perf_counter() - began)

                took: list[float] = []
                _turn_held_beside(waited_for)
                expect(took[0]).to(be_below(0.05))

    # 64dc09dd646f: a class diagram drawn after an edit's answer, made to give way, stretched the next edit's answer to
    # 1.9 s no longer, but pausing beside no call it caught up in 80 s rather than 40 s.
    with context("that this thread runs giving way to calls alone"):

        with context("while no call is answered on another thread"):

            with it("should go through its items without a pause"):
                with BACKGROUND_RUNS.running("drawing", gives_way_to_calls_alone=True), Paused() as paused:
                    list(BACKGROUND_RUNS.through(range(GIVE_WAY_EVERY * 3 + 1)))
                expect(paused.count).to(equal(0))

        with context("while a call is answered on another thread"):

            with it("should give way once after each batch of items"):
                with _CallWaitingBeside(), BACKGROUND_RUNS.running("drawing", gives_way_to_calls_alone=True), Paused() as paused:
                    list(BACKGROUND_RUNS.through(range(GIVE_WAY_EVERY * 3 + 1)))
                expect(paused.count).to(equal(3))

    with context("on a thread that answers a call or makes an edit"):

        with it("should never give way"):
            with Paused() as paused:
                list(BACKGROUND_RUNS.through(range(GIVE_WAY_EVERY * 3)))
            expect(paused.count).to(equal(0))

        with it("should be gone through as the items themselves"):
            items = [1, 2, 3]
            expect(BACKGROUND_RUNS.through(items)).to(be(items))

        with context("while another thread runs in the background"):

            with it("should not give way"):
                running, done = threading.Event(), threading.Event()

                def warm_up():
                    with BACKGROUND_RUNS.running("warm-up"):
                        running.set()
                        done.wait(1)

                other = threading.Thread(target=warm_up)
                other.start()
                running.wait(1)
                try:
                    with Paused() as paused:
                        list(BACKGROUND_RUNS.through(range(GIVE_WAY_EVERY * 3)))
                finally:
                    done.set()
                    other.join(1)
                expect(paused.count).to(equal(0))


def _walks_in_the_background() -> bool:
    """Whether this thread, running in the background, may make a collection walking the whole heap now."""
    with BACKGROUND_RUNS.running("put-off-reads"):
        return BACKGROUND_RUNS.may_walk_heap()


# #219: a session's put-off reads settled the whole heap after a worker's answer, a collection of every object the cdd
# server holds that no call can come between, beside chats' calls: board.overview held its thread over 10 s.
with description("a collection walking the whole heap"):

    with context("on a thread answering no call, with no call answered for a quiet moment"):

        with it("should be made at once"):
            with patch("harness.agent_tools.thread_waits.QUIET_SECONDS_BEFORE_HEAP_WALK", 0.0):
                walks = BACKGROUND_RUNS.may_walk_heap()
            expect(walks).to(be(True))

    # #221: the after-edit check settled the whole heap on the thread answering it, once the put-off reads had left the
    # whole settle to do: 10 s in which every other chat's call waited for the interpreter.
    with context("on a thread that answers a call"):

        with it("should wait for a quiet moment"):
            with patch("harness.agent_tools.thread_waits.QUIET_SECONDS_BEFORE_HEAP_WALK", 0.0):
                with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(tool="session.check_changed_artifact"))):
                    walks = BACKGROUND_RUNS.may_walk_heap()
            expect(walks).to(be(False))

    # #221: the idle graph workers' thread, which answers no call and is no run in the background, settled the whole heap
    # as it stopped a worker, whatever calls were answered beside it.
    with context("on a thread answering no call, while a call is answered on another thread"):

        with it("should wait for a quiet moment"):
            with _CallBeside(0.03):
                walks = BACKGROUND_RUNS.may_walk_heap()
            expect(walks).to(be(False))

    with context("asked to wait for no quiet moment, once no call is answered, the last a moment ago"):

        with it("should be made"):
            with _CallBeside(0.0):
                pass
            expect(BACKGROUND_RUNS.may_walk_heap(quiet_seconds=0.0)).to(be(True))

    with context("on a thread running in the background"):

        with context("while a call is answered on another thread"):

            with it("should wait for a quiet moment"):
                with _CallBeside(0.03):
                    walks = _walks_in_the_background()
                expect(walks).to(be(False))

        with context("once a call answered on another thread has ended a moment ago"):

            with it("should still wait for a quiet moment"):
                with _CallBeside(0.0):
                    pass
                expect(_walks_in_the_background()).to(be(False))

        with context("once no call has been answered for a quiet moment"):

            with it("should be made"):
                with _CallBeside(0.0):
                    pass
                with patch("harness.agent_tools.thread_waits.QUIET_SECONDS_BEFORE_HEAP_WALK", 0.0):
                    walks = _walks_in_the_background()
                expect(walks).to(be(True))
