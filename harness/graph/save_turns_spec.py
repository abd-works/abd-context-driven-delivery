"""The turns a save of a graph takes between its nodes, edges and document parts (*SaveTurns*): a save made by a run in
the background that gives way to calls stops, writing nothing, once a call waits for the graph, since a catch-up's save
held the graph's reads 3 to 7 s and a check arriving meanwhile waited it out (card c62eddea46ce)."""

import threading

from expects import equal, expect, raise_error
from mamba import before, context, description, it

from harness.graph.save_turns import LOOK_EVERY, SaveGaveWay, SaveTurns


class Waiting:
    """Whether a call waits for the graph, as a save that gives way asks it: none until the save has taken after items,
    then one, counting each time it is asked."""

    def __init__(self, turns: SaveTurns, after: int) -> None:
        self._turns = turns
        self._after = after
        self.taken = 0
        self.asked = 0

    def __call__(self) -> bool:
        self.asked += 1
        return self.taken >= self._after

    def save(self, items: int) -> list[int]:
        """The items a save takes of items, each counted as it is taken."""
        saved = []
        for item in self._turns.through(range(items)):
            self.taken += 1
            saved.append(item)
        return saved


with description("the turns a save of a graph takes"):

    with before.each:
        self.turns = SaveTurns()

    with context("on a thread whose save does not give way, such as a call's own save"):

        with it("should take every item however long a call waits"):
            expect(len(Waiting(self.turns, 0).save(3 * LOOK_EVERY))).to(equal(3 * LOOK_EVERY))

    with context("on a thread whose save gives way, with no call waiting"):

        with before.each:
            turns = self.turns
            self.waiting = Waiting(turns, 10 * LOOK_EVERY)
            with turns.giving_way_while(self.waiting):
                self.saved = self.waiting.save(3 * LOOK_EVERY)

        with it("should take every item"):
            expect(len(self.saved)).to(equal(3 * LOOK_EVERY))

        with it("should ask whether a call waits once every few hundred items, not at each"):
            expect(self.waiting.asked).to(equal(3))

    with context("on a thread whose save gives way, a call coming to wait part way"):

        with before.each:
            self.waiting = Waiting(self.turns, LOOK_EVERY + 10)

        with it("should stop the save at its next look"):
            turns = self.turns
            with turns.giving_way_while(self.waiting):
                expect(lambda: self.waiting.save(5 * LOOK_EVERY)).to(raise_error(SaveGaveWay))
            expect(self.waiting.taken).to(equal(2 * LOOK_EVERY))

    with context("once the thread's save no longer gives way"):

        with it("should take every item again"):
            turns = self.turns
            waiting = Waiting(turns, 0)
            with turns.giving_way_while(waiting):
                pass
            expect(len(waiting.save(2 * LOOK_EVERY))).to(equal(2 * LOOK_EVERY))

    with context("on another thread while one thread's save gives way"):

        with it("should take every item on the other thread"):
            turns = self.turns
            waiting = Waiting(turns, 0)
            saved = []
            with turns.giving_way_while(waiting):
                other = threading.Thread(target=lambda: saved.extend(Waiting(turns, 0).save(2 * LOOK_EVERY)))
                other.start()
                other.join(10)
            expect(len(saved)).to(equal(2 * LOOK_EVERY))
