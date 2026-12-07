"""A graph rebuilt whole says why (CDR 0005 §5): the progress a caller sees, the answer a load gives, and the words a
session's log keeps, each naming the reason, never a silent fallback."""

from expects import be_empty, contain, equal, expect
from mamba import before, context, description, it

from harness.graph.explorer import GraphLoaded
from harness.graph.graph_build import GraphBuildFailed
from harness.graph.graph_rebuilt import GraphRebuilt


with description("a graph rebuilt whole"):
    with context("because the saved graph is in another shape"):
        with before.all:
            self.rebuilt = GraphRebuilt("the saved graph is in shape 7, not 8")

        with it("should report its progress with the reason"):
            expect(self.rebuilt.progress).to(equal("Rebuilding the whole graph: the saved graph is in shape 7, not 8"))

    with context("because the graph key differs in several ways"):
        with it("should name every difference"):
            rebuilt = GraphRebuilt.from_reasons(["the saved graph is in shape 7, not 8", "the saved graph applied no overlay, not lern_domain_driven"])
            expect(rebuilt.reason).to(equal("the saved graph is in shape 7, not 8; the saved graph applied no overlay, not lern_domain_driven"))

    with context("because a refresh failed"):
        with before.all:
            self.rebuilt = GraphRebuilt.from_failure(GraphBuildFailed(3, "Traceback (most recent call last):\nValueError: bad heading\n"))

        with it("should say the last refresh failed"):
            expect(self.rebuilt.reason).to(contain("the last refresh failed"))

        with it("should name how the build failed"):
            expect(self.rebuilt.reason).to(contain("the graph build's worker process exited with 3"))

        with it("should keep the reason to one line, for the progress and the log"):
            expect(self.rebuilt.reason).not_to(contain("\n"))

    with context("because more than a quarter of the files changed"):
        with it("should say how many of the files changed"):
            rebuilt = GraphRebuilt.from_changes(30, 100)
            expect(rebuilt.reason).to(equal("30 of the 100 files the graph reads changed, more than a quarter of them"))


with description("the answer of a load"):
    with context("that rebuilt the whole graph"):
        with before.all:
            self.loaded = GraphLoaded("Loaded the working copies.", GraphRebuilt("there is no saved graph"))

        with it("should say why in its message"):
            expect(self.loaded.message).to(equal("Loaded the working copies. Rebuilt the whole graph: there is no saved graph."))

        with it("should name the reason on its own"):
            expect(self.loaded.rebuilt_because).to(equal("there is no saved graph"))

    with context("that read the saved graph"):
        with before.all:
            self.loaded = GraphLoaded("Loaded the saved graph.")

        with it("should keep its message"):
            expect(self.loaded.message).to(equal("Loaded the saved graph."))

        with it("should name no reason to rebuild"):
            expect(self.loaded.rebuilt_because).to(be_empty)
