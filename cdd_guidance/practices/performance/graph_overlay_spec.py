"""The target notation the Performance overlay reads: a figure written in a Then step or on an operation's docstring
line, with its measure type, limit and dataset; and the graph of a project outside git, read whole with its target."""
from expects import be_none, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.performance.graph_overlay import PerformanceOverlay, WrittenTarget
from cdd_guidance.practices.performance.performance import Performance
from cdd_guidance.practices.performance.rules import BY_SLUG
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.rule_fixture import RuleFixture
from harness.metrics.measure_types import SPEED
from harness.metrics.measured_fact import PerformanceMeasurement
from harness.metrics.target import Target

RENAME = "rename-story/rename-a-story/then-the-story-is-renamed"
# A project's story map and the scenarios of its one story, whose Then step writes a target.
_PROJECT = {
    ".context/story-map.md": "# (E) Edit Story Map\n\n## (E) Change Stories\n\n### (S) Agent --> Rename Story\n",
    "story_tests/edit-story-map/change-stories/change_stories_story.test.md": (
        "# Sub-epic: Change Stories\n\n## Story: Rename Story\n\n#### Scenario: Rename a story\n\n*When* the agent renames the story\n"
        "*Then* the story is renamed on the map (target: speed at most 0.3 s on dataset cdd-story-map)  \n"
        "  *And* its scenarios stay under it\n"
    ),
}

with description("a written target") as self:
    with context("in a Then step"):
        with it("should read its type, limit, unit and dataset"):
            written = WrittenTarget.found_in("the story is renamed on the map (target: speed at most 0.3 s on dataset cdd-story-map)")
            expect(written).to(equal(WrittenTarget("speed", 0.3, "s", "cdd-story-map")))

        with it("should read no dataset when it names none"):
            expect(WrittenTarget.found_in("the story is renamed (target: speed at most 0.3 s)").dataset).to(equal(""))

        with it("should find none in a step with no notation"):
            expect(WrittenTarget.found_in("the story is renamed on the map")).to(be_none)

    with context("on an operation's docstring line"):
        with it("should read a memory target"):
            written = WrittenTarget.found_in("Target: memory at most 6 MB on dataset twenty-story-edits")
            expect(written).to(equal(WrittenTarget("memory", 6.0, "MB", "twenty-story-edits")))

    with context("put on a node"):
        with it("should be a target of its type on that node, with its dataset"):
            expect(WrittenTarget("speed", 0.3, "s", "cdd-story-map").on(RENAME, "x.md")).to(equal(Target(RENAME, SPEED, 0.3, "cdd-story-map", "x.md")))

        with it("should be none for a type no measure has"):
            expect(WrittenTarget("sped", 0.3, "s", "cdd-story-map").on(RENAME, "x.md")).to(be_none)

with description("a target raised past its last measured limit") as self:
    with it("should be reported when no person's word is recorded"):
        fact = PerformanceMeasurement(RENAME, SPEED, 0.17, "c2", 0.3, machine="jeff-laptop", dataset="cdd-story-map")
        expect(PerformanceOverlay(Performance()).raised_without_person(Target(RENAME, SPEED, 0.5, "cdd-story-map"), fact)).to(
            equal("its limit went from 0.3 s to 0.5 s with no person's word recorded"))

    with it("should pass when the person's word is recorded"):
        fact = PerformanceMeasurement(RENAME, SPEED, 0.4, "c3", 0.5, "the person, 2026-12-15", machine="jeff-laptop", dataset="cdd-story-map")
        expect(PerformanceOverlay(Performance()).raised_without_person(Target(RENAME, SPEED, 0.5, "cdd-story-map"), fact)).to(equal(""))

    with it("should pass a target tightened below its last limit"):
        fact = PerformanceMeasurement(RENAME, SPEED, 0.17, "c2", 0.3, machine="jeff-laptop", dataset="cdd-story-map")
        expect(PerformanceOverlay(Performance()).raised_without_person(Target(RENAME, SPEED, 0.2, "cdd-story-map"), fact)).to(equal(""))

with description("the graph of a project that is no git repository, one of its Then steps holding a target") as self:
    with before.all:
        self.fixture = RuleFixture(Stories, _PROJECT)
        self.then = next(iter(self.fixture.practice.reading.in_graph.nodes("Then")))

    with it("should hold the target on the step"):
        expect(self.then.get_fact("performance_target")["limit"]).to(equal(0.3))

    with it("should hold no measured fact for it"):
        expect(self.then.get_fact("latest_measurement")).to(be_none)

    with it("should report that no budget test recorded it, once: the And line under the step holds no target of its own"):
        expect(len(self.fixture.hits(BY_SLUG["target-has-budget-test"]))).to(equal(1))
