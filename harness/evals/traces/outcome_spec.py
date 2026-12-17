from mamba import before, description, it

from expects import equal, expect

from harness.evals.traces.outcome import Outcome
from harness.graph.graph_history import GraphDelta

CARD = "0a1b2c3d4e5f"
LATER_CARD = "9f8e7d6c5b4a"


def delta(cards: list[str], added: list[str] = (), removed: list[str] = (), measures: dict | None = None,
          violations_added: dict | None = None, violations_removed: dict | None = None) -> GraphDelta:
    made = GraphDelta("h", "s" * 40, "subject", cards)
    made.nodes_added, made.nodes_removed = list(added), list(removed)
    made.measures_changed = measures or {}
    made.violations_added, made.violations_removed = violations_added or {}, violations_removed or {}
    return made


with description("a card's outcome") as self:
    with description("of a card whose commits added a class and a violation and made a method harder to follow"):
        with before.each:
            self.own = [delta([CARD], added=["Checkout"], measures={"pay": {"paths_through": 3}}, violations_added={"small": 2}),
                        delta([CARD], violations_removed={"small": 1})]

        with it("should count the nodes it touched, the method's own body among them"):
            expect(Outcome(CARD, self.own, []).nodes_touched).to(equal(2))

        with it("should net the violations it added and removed by rule"):
            expect(Outcome(CARD, self.own, []).violations_by_rule).to(equal({"small": 1}))

        with it("should add up the measures it made worse"):
            expect(Outcome(CARD, self.own, []).measures_worse).to(equal({"paths_through": 3}))

        with description("that another card's later commit changed and removed"):
            with before.each:
                self.later = [delta([LATER_CARD], removed=["Checkout"], measures={"pay": {"line_count": 4}})]

            with it("should count the nodes the later card reworked"):
                expect(Outcome(CARD, self.own, self.later).reworked_by).to(equal({LATER_CARD: 2}))

            with it("should count the node it added that the later commit tore out"):
                expect(Outcome(CARD, self.own, self.later).torn_out).to(equal(1))

            with it("should give the scores error analysis flags the card by"):
                names = [score.name for score in Outcome(CARD, self.own, self.later).signals()]
                expect(names).to(equal(["reworked", "torn_out", "violations_added", "measures_worse"]))
