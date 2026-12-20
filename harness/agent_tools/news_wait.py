"""NewsWait: a call held open until something it shows changes, such as a page's ask for the board once it reads other
than the page last read it. It is answered at once when it already does, as soon as this server makes a change and
tells its *News*, when a look every so often finds another process made one, or when its wait runs out.

Called in process, the wait holds its thread, as any call does. The cdd server answers a chat's or a page's call of it
holding no thread while nothing is new: the call is answered on a worker thread as far as its wait, where nothing new yet
raises *NothingNewYet*; the server awaits the news on its event loop, then answers the call again on a thread with no
wait (``NEWS_WAITS``). So the calls pages hold open take none of the threads every chat's calls share."""
from __future__ import annotations

import asyncio
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

import anyio
import anyio.to_thread

from harness.agent_tools.thread_waits import THREAD_WAITS


class News:
    """What tells every call waiting for news that what it shows may have changed: a change this server makes tells it at
    once (``tell``), whether the call waits on a thread or on the event loop."""

    def __init__(self) -> None:
        self._told = threading.Condition()
        # The event of each call awaiting news on an event loop, with its loop, set from whichever thread tells.
        self._awaiting: set[tuple[asyncio.AbstractEventLoop, asyncio.Event]] = set()

    def tell(self) -> None:
        """Wake every call waiting for this news."""
        with self._told:
            self._told.notify_all()
            awaiting = list(self._awaiting)
        for loop, event in awaiting:
            loop.call_soon_threadsafe(event.set)

    def wait(self, seconds: float) -> None:
        """Hold this thread until told or for seconds. The thread holds no interpreter meanwhile, so the time counts as
        waiting (*ThreadWaits*)."""
        with THREAD_WAITS.waiting(), self._told:
            self._told.wait(seconds)

    async def awaited(self, seconds: float) -> None:
        """Await on the event loop until told or for seconds, holding no thread."""
        waiting = (asyncio.get_running_loop(), asyncio.Event())
        with self._told:
            self._awaiting.add(waiting)
        try:
            with anyio.move_on_after(seconds):
                await waiting[1].wait()
        finally:
            with self._told:
                self._awaiting.discard(waiting)


@dataclass(frozen=True)
class NewsWait:
    """One call's wait for news: what tells it of a change this server makes, whether anything is new now, how often it
    looks for a change another process made, and how long it waits in all."""

    news: News
    is_new: Callable[[], bool]
    look_seconds: float
    seconds: float


class NothingNewYet(Exception):
    """Raised by a call's wait for news when nothing is new yet and the server awaits the news off the thread: the server
    then waits on its event loop and answers the call again."""

    def __init__(self, wait: NewsWait) -> None:
        super().__init__("nothing new yet")
        self.wait = wait


_HOLDING_THE_THREAD = "holding the thread"
_AWAITED_OFF_THE_THREAD = "awaited off the thread"
_ANSWERED_NOW = "answered now"


class NewsWaits:
    """How the calls answered in the current context wait for news: holding their thread, as in process; raising
    *NothingNewYet* for the server to await the news off the thread; or answering at once, once it has. The process keeps
    one (``NEWS_WAITS``)."""

    def __init__(self) -> None:
        self._how: ContextVar[str] = ContextVar("news_waits", default=_HOLDING_THE_THREAD)

    def wait(self, wait: NewsWait) -> None:
        """Return once something is new or the wait has run out, as this context waits."""
        how = self._how.get()
        if how == _ANSWERED_NOW or wait.is_new():
            return
        if how == _AWAITED_OFF_THE_THREAD:
            raise NothingNewYet(wait)
        deadline = time.monotonic() + wait.seconds
        while (left := deadline - time.monotonic()) > 0:
            wait.news.wait(min(wait.look_seconds, left))
            if wait.is_new():
                return

    async def awaited(self, wait: NewsWait, threads: anyio.CapacityLimiter | None = None) -> None:
        """Await on the event loop, holding no thread, until something is new or the wait has run out: each look for a
        change another process made is a moment on one of threads, the server's shared worker threads when none."""
        deadline = time.monotonic() + wait.seconds
        while (left := deadline - time.monotonic()) > 0:
            await wait.news.awaited(min(wait.look_seconds, left))
            if await anyio.to_thread.run_sync(wait.is_new, limiter=threads):
                return

    @contextmanager
    def awaited_off_the_thread(self) -> Iterator[None]:
        """Within it, a wait with nothing new raises *NothingNewYet*."""
        with self._as(_AWAITED_OFF_THE_THREAD):
            yield

    @contextmanager
    def answered_now(self) -> Iterator[None]:
        """Within it, a wait answers at once: the call has awaited its news already."""
        with self._as(_ANSWERED_NOW):
            yield

    @contextmanager
    def _as(self, how: str) -> Iterator[None]:
        token = self._how.set(how)
        try:
            yield
        finally:
            self._how.reset(token)


NEWS_WAITS = NewsWaits()
