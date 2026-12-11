"""Specs for the time a thread spends waiting rather than running Python: on a worker process, or for a lock another
call's build holds, so the slow-call watch tells a call that holds the interpreter from one that only waits (#125)."""

import threading
import time

from expects import be_above, be_below, contain, equal, expect
from mamba import before, context, description, it

from harness.agent_tools.thread_waits import THREAD_WAITS, WaitedLock, WaitedTurn
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest

# Long enough to measure; short enough to keep each example inside the unit tier's budget.
WAIT_SECONDS = 0.01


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

    # A render after a restart waited seven minutes on another call's whole read of the graph and heard nothing, so
    # Claude Code gave up on it after five (card c68d1011c2f3).
    with context("that another call holds while it reads for longer than a call waits between reports"):
        with before.each:
            self.lock = WaitedLock(report_seconds=WAIT_SECONDS / 2)

        with it("should tell the waiting call's caller which call holds it and what that call last said it is doing"):
            holder = _held_by_a_call(self.lock, WAIT_SECONDS * 3, ToolCall(request=ToolRequest(tool="ux.render_story_canvas")))
            expect(_heard_while_waiting(self.lock, holder)).to(contain("Waiting for ux.render_story_canvas to finish with the graph: Reading the graph"))

        with it("should tell it another change of the graph holds it, when no call holds it"):
            holder = _held_by_a_call(self.lock, WAIT_SECONDS * 3, None)
            expect(_heard_while_waiting(self.lock, holder)).to(contain("Waiting for another change of the graph to finish"))

    with context("that is free"):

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
            self.lock.taken_unless(lambda: False)
            self.lock.taken_unless(lambda: False)
            self.free_meanwhile = _free_while_let_go(self.lock)
            self.held_after = self.lock._lock._is_owned()
            self.lock.release()
            self.lock.release()

        with it("should be free for another thread meanwhile"):
            expect(self.free_meanwhile).to(equal(True))

        with it("should be held as many times again after"):
            expect([self.held_after, self.lock._lock._is_owned()]).to(equal([True, False]))


# Issue #197: after-edit checks and a graph.batch waited a minute for a graph's worker, at a plain lock, and the slow-call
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

    with context("that is free"):

        with it("should count no wait to take it"):
            def take():
                self.turn.acquire()
                self.turn.release()

            expect(_waited_while(take)).to(equal(0.0))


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
