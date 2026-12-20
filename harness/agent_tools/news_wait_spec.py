"""How a call waits for news: holding its thread in process, raising NothingNewYet for the cdd server to await the news
off the thread, and answering at once once it has."""
import asyncio
import sys
import threading
import time
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

import anyio
import anyio.to_thread
from expects import be_below, equal, expect, raise_error
from mamba import before, context, description, it

from harness.agent_tools.news_wait import NEWS_WAITS, News, NewsWait, NothingNewYet

_LONG_SECONDS = 5.0
_SHORT_SECONDS = 0.02


class _Board:
    """What a page waits on: a board whose version a change raises, telling its news."""

    def __init__(self) -> None:
        self.news = News()
        self.version = 0

    def change(self) -> None:
        self.version += 1
        self.news.tell()

    def wait_past(self, version: int, seconds: float = _LONG_SECONDS, look_seconds: float = _LONG_SECONDS) -> int:
        NEWS_WAITS.wait(NewsWait(self.news, lambda: self.version > version, look_seconds, seconds))
        return self.version


with description("a call waiting for news") as self:
    with before.each:
        self.board = _Board()

    with context("called in process"):
        with it("should answer at once when something is new already"):
            self.board.change()
            expect(self.board.wait_past(0)).to(equal(1))

        with it("should answer as soon as this process tells its news"):
            threading.Timer(_SHORT_SECONDS, self.board.change).start()
            began = time.monotonic()
            self.board.wait_past(0)
            expect(time.monotonic() - began).to(be_below(_LONG_SECONDS / 2))

        with it("should find a change another process made at its next look"):
            threading.Timer(_SHORT_SECONDS, lambda: setattr(self.board, "version", 1)).start()
            expect(self.board.wait_past(0, look_seconds=_SHORT_SECONDS)).to(equal(1))

        with it("should answer what it shows once its wait runs out"):
            expect(self.board.wait_past(0, seconds=_SHORT_SECONDS)).to(equal(0))

    with context("answered by the cdd server, which awaits the news off the thread"):
        with it("should raise NothingNewYet while nothing is new"):
            def waited():
                with NEWS_WAITS.awaited_off_the_thread():
                    self.board.wait_past(0)

            expect(waited).to(raise_error(NothingNewYet))

        with it("should answer at once when something is new already"):
            self.board.change()
            with NEWS_WAITS.awaited_off_the_thread():
                expect(self.board.wait_past(0)).to(equal(1))

        with it("should answer at once when called again once the news was awaited"):
            with NEWS_WAITS.answered_now():
                expect(self.board.wait_past(0)).to(equal(0))

        with it("should await the news on the event loop, holding no thread until told"):
            threads_held = []

            async def awaited_then_told():
                wait = NewsWait(self.board.news, lambda: self.board.version > 0, _LONG_SECONDS, _LONG_SECONDS)
                waiting = asyncio.create_task(NEWS_WAITS.awaited(wait))
                await asyncio.sleep(_SHORT_SECONDS)
                threads_held.append(anyio.to_thread.current_default_thread_limiter().borrowed_tokens)
                self.board.change()
                await waiting

            asyncio.run(awaited_then_told())
            expect(threads_held).to(equal([0]))
