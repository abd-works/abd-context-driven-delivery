"""The watch that holds a running product to its targets: which break is told, when, and how often."""
import logging
from unittest.mock import patch

from expects import be_none, equal, expect
from mamba import after, before, context, description, it

import harness.metrics.watch as watch_module
from harness.metrics.limit_break import FoundCause, WatchedWork
from harness.metrics.measure_types import MEMORY, SPEED
from harness.metrics.spec_support.fake_watch_clock import FakeWatchClock
from harness.metrics.target import Target
from harness.metrics.watch import Watch

SEARCH = "find-a-book/search-the-catalogue/search-by-title/step-3"
SHOP = "run-the-shop/keep-the-shop-open/serve-a-day/step-3"
CATALOGUE = "fifty-thousand-books"
DAY = "one-day-of-orders"
TARGETS = [Target(SEARCH, SPEED, 2, CATALOGUE), Target(SHOP, MEMORY, 500, DAY)]


with description("a watch over a bookshop whose search may take 2 seconds and whose server may use 500 MB") as self:
    with before.all:
        logging.getLogger("harness.metrics.watch").disabled = True

    with after.all:
        logging.getLogger("harness.metrics.watch").disabled = False

    with before.each:
        self.clock = FakeWatchClock()
        self.watch = Watch(TARGETS, self.clock)
        self.told = []
        self.watch.tell_with(self.told.append)
        self.search = lambda: self.watch.action(WatchedWork(SEARCH, CATALOGUE, "catalogue search"))

        def searched(seconds: float, cause: str = "") -> None:
            action = self.search()
            action.cause = cause
            self.clock.pass_seconds(seconds)
            action.end()
            self.clock.pass_seconds(0)

        self.searched = searched

    with context("a search that ends within its limit"):
        with it("should tell nobody"):
            self.searched(1.5)
            self.clock.pass_seconds(60)
            expect(self.told).to(equal([]))

    with context("a search still running at its limit"):
        with before.each:
            self.action = self.search()
            self.clock.pass_seconds(2.5)

        with it("should be told then, as still running"):
            expect([(each.area, each.figure, each.target.limit, each.is_running) for each in self.told]).to(equal([("catalogue search", 2.0, 2, True)]))

        with it("should say so in one sentence a person can read"):
            expect(self.told[0].said).to(equal("catalogue search: 2 s and still running, past its limit of 2 s on dataset fifty-thousand-books"))

        with it("should not be told again however long it runs"):
            self.clock.pass_seconds(60)
            self.action.end()
            self.clock.pass_seconds(0)
            expect(len(self.told)).to(equal(1))

    with context("a search that passes its limit before anybody looks"):
        with it("should be told as it ends, with the time it took"):
            action = self.search()
            self.clock._now = 3.0
            action.end()
            self.clock.pass_seconds(0)
            expect([(each.figure, each.is_running) for each in self.told]).to(equal([(3.0, False)]))

    with context("one search asked for over three calls, the product waiting on an agent between them"):
        with before.each:
            self.action = self.search()
            for _ in range(2):
                self.clock.pass_seconds(0.8)
                self.action.waits()
                self.clock.pass_seconds(30)
                self.action.goes_on()

        with it("should count its calls together and none of the waits"):
            expect(round(self.action.counted_seconds, 3)).to(equal(1.6))
            expect(self.told).to(equal([]))

        with it("should be told once its calls together reach the limit"):
            self.clock.pass_seconds(0.5)
            expect(len(self.told)).to(equal(1))

        with it("should stay untold while it waits, however long"):
            self.action.waits()
            self.clock.pass_seconds(600)
            expect(self.told).to(equal([]))

    with context("a search whose own seconds the server counts, as it only waits for its turn at first"):
        with before.each:
            self.worked = 0.0
            self.action = self.watch.action(WatchedWork(SEARCH, CATALOGUE, "catalogue search"), seconds=lambda: self.worked)
            self.clock.pass_seconds(60)

        with it("should tell nobody while it waits, however long"):
            expect(self.told).to(equal([]))

        with it("should be told once the seconds it worked reach its limit"):
            self.worked = 2.5
            self.clock.pass_seconds(2)
            expect([each.figure for each in self.told]).to(equal([2.5]))

    with context("a search whose cause is found as it passes its limit"):
        with before.each:
            self.asked = []

            def found(seconds: float) -> FoundCause:
                self.asked.append(seconds)
                return FoundCause("the index is read whole", "it stood in Index.read")

            work = WatchedWork(SEARCH, CATALOGUE, "catalogue search", action="search for 'Dune'", asked_by="Ada")
            self.watched = lambda: self.watch.action(work, found=found)

        with it("should be told with the cause found, what was seen, the search itself and who asked for it"):
            self.watched()
            self.clock.pass_seconds(3)
            told = self.told[0]
            expect([told.cause, told.detail, told.action, told.asked_by]).to(equal(["the index is read whole", "it stood in Index.read", "search for 'Dune'", "Ada"]))
            expect(told.said).to(equal("search for 'Dune': 2 s and still running, past its limit of 2 s on dataset fifty-thousand-books; cause: the index is read whole"))

        with it("should ask for it once"):
            self.watched()
            self.clock.pass_seconds(60)
            expect(self.asked).to(equal([2.0]))

        with it("should count a second search of that cause with the first"):
            for _ in range(2):
                action = self.watched()
                self.clock.pass_seconds(3)
                action.end()
            expect([len(self.told), self.watch.breaks[0].count]).to(equal([1, 2]))

    with context("an action of a node that holds no target for its dataset"):
        with it("should tell nobody, however long it runs"):
            action = self.watch.action(WatchedWork(SEARCH, "ten-books", "catalogue search"))
            self.clock.pass_seconds(60)
            action.end()
            self.clock.pass_seconds(0)
            expect(self.told).to(equal([]))

    with context("the same cause breaking the same limit again"):
        with before.each:
            self.searched(4, "the index is read whole")
            self.searched(5, "the index is read whole")
            self.searched(3, "the index is read whole")

        with it("should be told once"):
            expect(len(self.told)).to(equal(1))

        with it("should keep how often it broke and its worst figure"):
            kept = self.watch.breaks[0]
            expect([kept.count, kept.worst, kept.figure]).to(equal([3, 5.0, 3.0]))

        with it("should be told again at twice the worst figure told, with its count"):
            self.searched(9, "the index is read whole")
            expect([(each.count, each.figure) for each in self.told]).to(equal([(1, 2.0), (4, 8.0)]))

        with it("should say how often it broke, at worst by how much, and its cause"):
            self.searched(9, "the index is read whole")
            expect(self.told[1].said).to(equal("catalogue search: 8 s and still running, past its limit of 2 s on dataset fifty-thousand-books; broken 4 times, at worst 8 s; cause: the index is read whole"))

        with it("should be told again when it comes back after it was fixed"):
            self.watch.fixed("catalogue search", "the index is read whole")
            expect(self.watch.breaks).to(equal([]))
            self.searched(3, "the index is read whole")
            expect([each.count for each in self.told]).to(equal([1, 1]))

        with it("should not keep another cause of the same area from being told"):
            self.searched(3, "the disk is full")
            expect([each.cause for each in self.told]).to(equal(["the index is read whole", "the disk is full"]))

    with context("the server's memory, sampled every 10 seconds"):
        with before.each:
            self.memory = 400.0
            self.watch.memory(WatchedWork(SHOP, DAY, "shop server"), lambda: self.memory)
            self.clock.pass_seconds(20)

        with it("should tell nobody of one sample over its limit"):
            self.memory = 700.0
            self.clock.pass_seconds(10)
            self.memory = 400.0
            self.clock.pass_seconds(60)
            expect(self.told).to(equal([]))

        with context("that stays over its limit"):
            with before.each:
                self.memory = 700.0
                self.clock.pass_seconds(30)

            with it("should be told with its figure and its limit"):
                expect([each.said for each in self.told]).to(equal(["shop server: 700 MB, past its limit of 500 MB on dataset one-day-of-orders"]))

            with it("should not be told again while it stays there"):
                self.clock.pass_seconds(600)
                expect(len(self.told)).to(equal(1))

            with it("should be told again once it has doubled"):
                self.memory = 1500.0
                self.clock.pass_seconds(10)
                expect([each.figure for each in self.told]).to(equal([700.0, 1500.0]))

        with context("whose process is gone"):
            with it("should be sampled no more"):
                self.memory = None
                self.clock.pass_seconds(10)
                self.memory = 700.0
                self.clock.pass_seconds(60)
                expect(self.told).to(equal([]))

    with context("a teller that fails"):
        with before.each:
            def fails(each) -> None:
                self.told.append(each)
                raise ConnectionError("no agent answers")

            self.watch.tell_with(fails)

        with it("should stop neither the action nor the next break"):
            self.searched(3, "the index is read whole")
            self.searched(3, "the disk is full")
            expect(len(self.told)).to(equal(2))

        with it("should have the next break of that cause told, since nobody heard of this one"):
            self.searched(3, "the disk is full")
            self.watch.tell_with(self.told.append)
            self.searched(3, "the disk is full")
            expect([each.count for each in self.told]).to(equal([1, 2]))

        with it("should tell again, a minute later, of an action that still runs, so a hang is heard of once somebody listens"):
            search = self.search()
            with patch.object(watch_module, "logger"):
                self.clock.pass_seconds(62)
            self.watch.tell_with(self.told.append)
            self.clock.pass_seconds(60)
            search.end()
            expect([len(self.told), self.told[-1].is_running]).to(equal([3, True]))

    with context("with nobody to tell"):
        with it("should still keep each break"):
            expect(self.watch.tell_with(None)).not_to(be_none)
            self.searched(3)
            expect(len(self.watch.breaks)).to(equal(1))

    with context("given its targets again, the search's limit tightened"):
        with it("should hold the next search to the new limit"):
            self.watch.hold_to([Target(SEARCH, SPEED, 1, CATALOGUE)])
            self.searched(1.5)
            expect([each.target.limit for each in self.told]).to(equal([1]))

    with context("that tells a search only from 30 seconds"):
        with before.each:
            self.watch.tells_from(lambda target: 30)

        with it("should tell nobody of one that ends before that, and keep it among its breaks with the time it took"):
            with patch.object(watch_module, "logger"):
                self.searched(12)
            expect([self.told, [(each.count, each.worst) for each in self.watch.breaks]]).to(equal([[], [(1, 12.0)]]))

        with it("should log the time it really took"):
            with patch.object(watch_module, "logger") as log:
                self.searched(12)
            expect([call.args[1] for call in log.warning.call_args_list]).to(equal(["catalogue search: 12 s, past its limit of 2 s on dataset fifty-thousand-books"]))

        with it("should tell one that reaches it, with the cause found then"):
            self.watch.action(WatchedWork(SEARCH, CATALOGUE, "catalogue search"), found=lambda seconds: FoundCause("the index is read whole", f"seen at {seconds:g} s"))
            self.clock.pass_seconds(45)
            expect([(each.figure, each.is_running, each.cause, each.detail) for each in self.told]).to(equal([(30.0, True, "the index is read whole", "seen at 30 s")]))

        with it("should tell one whose seconds were partly no news so much later, and not one that ends before"):
            with patch.object(watch_module, "logger"):
                for seconds in (45, 60):
                    action = self.watch.action(WatchedWork(SEARCH, CATALOGUE, "catalogue search"), found=lambda _: FoundCause("the index is read once", seconds_no_news=20))
                    self.clock.pass_seconds(seconds)
                    action.end()
                    self.clock.pass_seconds(0)
            expect([each.figure for each in self.told]).to(equal([50.0]))
