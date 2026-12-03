"""Specs for the time a thread spends waiting rather than running Python: on a worker process, or for a lock another
call's build holds, so the slow-call watch tells a call that holds the interpreter from one that only waits (#125)."""

import threading
import time

from expects import be_above, be_below, equal, expect
from mamba import before, context, description, it

from harness.agent_tools.thread_waits import THREAD_WAITS, WaitedLock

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


def _wait(seconds: float) -> None:
    with THREAD_WAITS.waiting():
        time.sleep(seconds)
