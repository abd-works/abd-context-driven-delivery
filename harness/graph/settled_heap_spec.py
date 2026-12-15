import gc
import threading
import time
import weakref

from expects import be_above, be_false, be_none, be_true, contain, equal, expect
from mamba import after, before, describe, it

from harness.graph.settled_heap import FROZEN_GROWTH_FORCING_WALK, FROZEN_GROWTH_WORTH_SETTLING, SETTLED_HEAP, QUIET_MULTIPLE_OF_LAST_WALK, SettledHeap


class Held:
    def __init__(self) -> None:
        self.other: Held | None = None


class _Collector:
    """The collector a heap settles through, counting the objects made since its last freeze (young) and those it holds
    frozen, and noting each call, so an example settles nothing of the process's own heap."""

    def __init__(self) -> None:
        self.young = 0
        self.frozen = 0
        self.calls: list[str] = []
        # Whether the frozen objects are given back to the collector, so a collection walks them too.
        self.unfrozen = False
        # The generations whose objects were listed, each listing an object of every object in it.
        self.listed: list[int] = []
        self.enabled = True

    def isenabled(self) -> bool:
        return self.enabled

    def disable(self) -> None:
        self.enabled = False

    def enable(self) -> None:
        self.enabled = True

    def get_count(self) -> tuple[int, int, int]:
        return self.young, 0, 0

    def get_freeze_count(self) -> int:
        self.calls.append("count frozen")
        return self.frozen

    def get_objects(self, generation: int) -> list[object]:
        self.listed.append(generation)
        return [object()] * self.young if generation == 0 else []

    def freeze(self) -> None:
        self.calls.append("freeze")
        self.unfrozen = False
        self.frozen += self.young
        self.young = 0

    def unfreeze(self) -> None:
        self.calls.append("unfreeze")
        self.unfrozen = True

    def collect(self, generation: int = 2) -> int:
        self.calls.append(_collection(generation, self.unfrozen))
        return 0


def _collection(generation: int, unfrozen: bool) -> str:
    """How a call notes a collection: a whole walk ("collect") once the frozen objects are given back, one of every
    generation that leaves them out ("collect new"), or one of a single younger generation ("collect 0")."""
    if generation != 2:
        return f"collect {generation}"
    return "collect" if unfrozen else "collect new"


def _eventually(happened, seconds: float = 2.0) -> bool:
    """Whether happened comes true within seconds, looking every millisecond."""
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        if happened():
            return True
        time.sleep(0.001)
    return happened()


with describe("the heap settled after a graph is built"):

    with after.each:
        gc.unfreeze()

    # A whole settle walks every object the process holds, hundreds of thousands in a unit tier's process: what it
    # frees is settled_heap_heavy_spec's. These settle what is held without walking it first (``settle_held``), so a
    # collection walks only what the example made.

    # Card 03161d30b750: the cdd server held 604 boards and 38,000 tickets 40 minutes after its start. Each board is a
    # cycle a collection frees, but it lived through a collection of the youngest objects while its call used it, and a
    # settle that collected only the youngest froze it dead, until a whole settle a busy server rarely gets.
    with describe("with a cycle made since the last settle, kept through a collection, then let go of"):

        with before.each:
            SETTLED_HEAP.settle_held()
            first, second = Held(), Held()
            first.other, second.other = second, first
            self.cycle = weakref.ref(first)
            gc.collect(0)
            del first, second

        with it("frees it when only what is new is settled"):
            SETTLED_HEAP.settle_new()
            expect(self.cycle()).to(be_none)

        # A restore makes a whole graph with the collector paused and freezes it without walking it (``settle_held``),
        # so what a call let go of before the restore began is collected as the pause begins, or it is frozen dead.
        with it("frees it as the collector is paused for a graph to be made"):
            with SETTLED_HEAP.paused():
                pass
            expect(self.cycle()).to(be_none)

    with describe("with a cycle made and let go of since the last settle"):

        with before.each:
            SETTLED_HEAP.settle_held()
            first, second = Held(), Held()
            first.other, second.other = second, first
            self.cycle = weakref.ref(first)
            del first, second

        with it("frees it when only what is new is settled"):
            SETTLED_HEAP.settle_new()
            expect(self.cycle()).to(be_none)

    # Card e7b35642083b: each check and node tool's read on this repository's graph left about 23,000 objects of garbage
    # frozen, a whole Stories model among them, which settle_new never frees, and the nodes those reads replaced counted
    # towards no whole settle, so a cdd server grew with every edit.
    with describe("with objects frozen by settles of what is new since the last whole settle"):

        with before.each:
            self.collector = _Collector()
            # Every settle here comes at a quiet moment, so the heap may be walked whenever it is due.
            self.heap = SettledHeap(self.collector, lambda quiet_seconds=None: True)
            self.heap.settle()
            self.collector.calls.clear()

        with describe("fewer than are worth a whole settle"):

            with it("settles only what is new"):
                self.collector.young = FROZEN_GROWTH_WORTH_SETTLING - 1
                self.heap.settle_new()
                self.heap.settle_new()
                expect(self.collector.calls).to(equal(["collect new", "freeze", "collect new", "freeze"]))

        with describe("more than are worth a whole settle"):

            with it("settles the whole heap at the next settle, so the garbage frozen among them is freed"):
                self.collector.young = FROZEN_GROWTH_WORTH_SETTLING + 1
                self.heap.settle_new()
                self.heap.settle_new()
                expect(self.collector.calls).to(equal(["collect new", "freeze", "unfreeze", "collect", "freeze"]))

        with describe("after a restore settled without walking it"):

            with it("counts only what is frozen after the restore"):
                self.collector.young = FROZEN_GROWTH_WORTH_SETTLING * 3
                self.heap.settle_held()
                self.collector.young = FROZEN_GROWTH_WORTH_SETTLING - 1
                self.heap.settle_new()
                self.heap.settle_new()
                expect(self.collector.calls).to(equal(["freeze", "collect new", "freeze", "collect new", "freeze"]))

        # Card 0a45fcb26c4c: counting every frozen object (gc.get_freeze_count walks them all) took 0.09 s of each batch
        # of the rules a catch-up runs, on this repository's graph of 2.9 million objects, whatever the batch ran.
        with describe("each settle of what is new"):

            with it("counts only what it freezes, never every object frozen"):
                self.collector.young = 10
                self.heap.settle_new()
                expect(self.collector.calls).not_to(contain("count frozen"))

            # #228: after the rest of a graph read whole was taken, with the collector paused, the youngest generation
            # held every object of the answer, and listing them to count them was one call into the collector that
            # no other thread could come between.
            with it("counts what it freezes without listing the objects made since the last freeze"):
                self.collector.young = 10
                self.heap.settle_new()
                expect(self.collector.listed).not_to(contain(0))

    # Issue #219: a session's put-off reads, run in the background, settled the whole heap after a worker's answer, one
    # collection of every object the cdd server holds that no call can come between, while chats' calls were answered.
    with describe("asked to settle whole on a thread that may not walk the heap now"):

        with before.each:
            self.collector = _Collector()
            self.walks = False
            self.walks_without_quiet = False
            self.now = 100.0
            self.looks = 0
            # The heap looks for a quiet moment only once a minute, so an example asks it to settle before it looks.
            self.heap = SettledHeap(self.collector, self._walks, look_seconds=60.0, longest_wait_seconds=60.0)
            self.collector.young = 10
            self.heap.settle()

        with after.each:
            self.walks = True
            self.heap.stop_waiting()

        with it("freezes what is new without walking it"):
            expect(self.collector.calls).to(equal(["freeze"]))

        with describe("then asked to settle what is new on a thread that may walk it"):

            with it("settles the whole heap it was left to settle"):
                self.collector.calls.clear()
                self.walks = True
                self.heap.settle_new()
                expect(self.collector.calls).to(equal(["unfreeze", "collect", "freeze"]))

        # #221: the after-edit check, answering a chat, settled on its own thread the whole heap the put-off reads had
        # left to settle: 10 s in which every other chat's call waited for the interpreter.
        with describe("then asked to settle what is new on a thread that may not walk it, such as a call's"):

            with it("settles only what is new"):
                self.collector.calls.clear()
                self.heap.settle_new()
                expect(self.collector.calls).to(equal(["collect new", "freeze"]))

        with describe("then a quiet moment comes, with no call answered"):

            with it("walks the whole heap on a thread of its own"):
                self._settled_by_a_heap_looking_often(longest_wait_seconds=60.0)
                self.walks = True
                expect(_eventually(lambda: "collect" in self.collector.calls)).to(be_true)

        # Card 594188cee54d: on a busy server the walk made at the first moment between two calls held the call that
        # came next for the whole walk, about 10 s on the live heap, so board.overview and a ping took 12 to 24 s.
        with describe("then no quiet moment comes for the longest wait, though at moments no call is answered"):

            with it("walks nothing at such a moment"):
                self._settled_by_a_heap_looking_often(longest_wait_seconds=0.0)
                self.walks_without_quiet = True
                self.looks = 0
                expect(_eventually(lambda: self.looks >= 3)).to(be_true)
                expect(self.collector.calls).not_to(contain("collect"))

            with describe("with more objects frozen since the last whole settle than force a walk"):

                with it("walks the whole heap at such a moment"):
                    self._settled_by_a_heap_looking_often(longest_wait_seconds=0.0)
                    self.collector.young = FROZEN_GROWTH_FORCING_WALK + 1
                    self.heap.settle_new()
                    self.walks_without_quiet = True
                    expect(_eventually(lambda: "collect" in self.collector.calls)).to(be_true)

                with it("walks it only once the longest wait has passed on the heap's clock"):
                    self._settled_by_a_heap_looking_often(longest_wait_seconds=60.0)
                    self.collector.young = FROZEN_GROWTH_FORCING_WALK + 1
                    self.heap.settle_new()
                    self.walks_without_quiet = True
                    self.looks = 0
                    expect(_eventually(lambda: self.looks >= 3)).to(be_true)
                    expect(self.collector.calls).not_to(contain("collect"))
                    self.now += 60.0
                    expect(_eventually(lambda: "collect" in self.collector.calls)).to(be_true)

                with it("walks it when only settle, never settle_new, froze them"):
                    self._settled_by_a_heap_looking_often(longest_wait_seconds=60.0)
                    self.collector.young = FROZEN_GROWTH_FORCING_WALK + 1
                    self.heap.settle()
                    self.walks_without_quiet = True
                    self.now += 60.0
                    expect(_eventually(lambda: "collect" in self.collector.calls)).to(be_true)

        def _settled_by_a_heap_looking_often(self, longest_wait_seconds: float) -> None:
            self.heap.stop_waiting()
            self.heap = SettledHeap(self.collector, self._walks, look_seconds=0.001, longest_wait_seconds=longest_wait_seconds, clock=lambda: self.now)
            self.heap.settle()
            self.collector.calls.clear()

        def _walks(self, quiet_seconds: float | None = None) -> bool:
            self.looks += 1
            return self.walks or (quiet_seconds == 0.0 and self.walks_without_quiet)

    # Card 594188cee54d: a walk of the whole heap no call can come between took 1.3 s on a clone's server and about 10 s
    # on the live one, and a quiet moment of 2 s before it did not keep the next call from arriving part way.
    with describe("after a whole settle that walked the heap for seconds"):

        with before.each:
            self.collector = _Collector()
            self.now = 100.0
            self.quiets_asked: list[float | None] = []
            self.collector.collect = self._collected_in_five_seconds
            self.heap = SettledHeap(self.collector, self._walks_asked, clock=lambda: self.now)
            self.heap.settle()
            self.quiets_asked.clear()

        with it("walks the heap again only after no call was answered for several times as long"):
            self.heap.settle()
            expect(self.quiets_asked).to(equal([5.0 * QUIET_MULTIPLE_OF_LAST_WALK]))

        def _collected_in_five_seconds(self, generation: int = 2) -> int:
            self.collector.calls.append(_collection(generation, self.collector.unfrozen))
            if generation == 2:
                self.now += 5.0
            return 0

        def _walks_asked(self, quiet_seconds: float | None = None) -> bool:
            self.quiets_asked.append(quiet_seconds)
            return True

    # Issue #210: settling after a warm read restored a 214 MB saved graph walked every object of the cdd server, over a
    # second in which every call waited for the interpreter.
    with describe("with what a restore made held, settled without walking it"):

        with before.each:
            gc.unfreeze()
            self.frozen_before = SETTLED_HEAP.frozen
            self.made = [Held() for _ in range(100)]
            self.collections = []
            gc.callbacks.append(self._counted)
            SETTLED_HEAP.settle_held()

        with after.each:
            gc.callbacks.remove(self._counted)

        with it("keeps what it made out of the collector's reach"):
            expect(SETTLED_HEAP.frozen).to(be_above(self.frozen_before + 99))

        with it("runs no collection"):
            expect(self.collections).to(equal([]))

        def _counted(self, phase, info):
            self.collections.append(phase)

    # Issue #207: the cdd server's warm-up restored the saved graph with the collector running, and the collections the
    # objects it made set off took 6.4 s of the 10.4 s restore, while every call waited for the interpreter.
    with describe("with the collector paused while a graph is made"):

        with before.each:
            # The pause collects what was made since the last freeze, so the spec process's own heap is frozen first.
            SETTLED_HEAP.settle_held()

        with it("keeps the collector from running inside the block"):
            with SETTLED_HEAP.paused():
                expect(gc.isenabled()).to(be_false)

        with it("runs the collector again after the block"):
            with SETTLED_HEAP.paused():
                pass
            expect(gc.isenabled()).to(be_true)

        with it("keeps it paused until the last of two blocks on two threads ends"):
            first_ended, second_began = threading.Event(), threading.Event()
            seen = []

            def second() -> None:
                with SETTLED_HEAP.paused():
                    second_began.set()
                    first_ended.wait(5)
                    seen.append(gc.isenabled())

            other = threading.Thread(target=second)
            with SETTLED_HEAP.paused():
                other.start()
                second_began.wait(5)
            first_ended.set()
            other.join(5)
            expect(seen).to(equal([False]))

        with it("leaves the collector off after the block when it was off before"):
            gc.disable()
            try:
                with SETTLED_HEAP.paused():
                    pass
                expect(gc.isenabled()).to(be_false)
            finally:
                gc.enable()

    # Card 498e030004f5: a validate decoding the checked graph it wrote, 2.8 MB, and the board reading each validation
    # report's graph paused the collector as a restore does, collecting every generation first: 1.5 s of a 5 s validate on
    # the cdd server, and 4.9 s of whole collections in 25 s on other threads, each holding the interpreter for every call.
    # Nothing a decode makes is frozen without being walked, so it has no garbage of before to collect first.
    with describe("with the collector paused while a saved document is decoded"):

        with before.each:
            self.collector = _Collector()
            self.heap = SettledHeap(collector=self.collector)

        with it("collects nothing as the block begins"):
            heap = self.heap
            with heap.paused_while_decoding():
                pass
            expect(self.collector.calls).to(equal([]))

        with it("keeps the collector from running inside the block"):
            heap = self.heap
            with heap.paused_while_decoding():
                expect(self.collector.enabled).to(be_false)

        with it("runs the collector again after the block"):
            heap = self.heap
            with heap.paused_while_decoding():
                pass
            expect(self.collector.enabled).to(be_true)

        with it("collects what is new first when a restore pauses the collector inside it, since the restore's objects are frozen unwalked"):
            heap = self.heap
            with heap.paused_while_decoding():
                with heap.paused():
                    pass
            expect(self.collector.calls).to(equal(["collect new"]))
