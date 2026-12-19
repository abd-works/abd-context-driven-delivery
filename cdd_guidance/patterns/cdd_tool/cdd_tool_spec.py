"""The CDD tool pattern: offered as an overlay of the graph, with the schema it lays over each practice."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import before, context, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns
from harness.graph.pattern_overlays import PatternOverlays

_PROJECT = Path(__file__).resolve().parents[3]

with description("the CDD tool pattern"):
    with before.each:
        self.overlays = PatternOverlays.from_project(_PROJECT)

    with context("that the patterns package registered"):
        with it("should be offered as an overlay by its folder's name"):
            expect(self.overlays.available).to(contain("cdd_tool"))

        with context("and a graph applies"):
            with before.each:
                self.overlays.apply(["cdd_tool"])

            with it("should refuse nothing"):
                expect(self.overlays.refused).to(equal([]))

            with it("should give the graph one overlay named cdd_tool"):
                expect([overlay.name for overlay in self.overlays.graph_overlays]).to(equal(["cdd_tool"]))

            with it("should keep a schema for each practice it is laid over"):
                overlay = self.overlays.graph_overlays[0]
                kept = [practice for practice in ("clean_engineering", "stories", "ux") if overlay.practice_file(practice, "schema.yaml").is_file()]
                expect(kept).to(equal(["clean_engineering", "stories", "ux"]))
