"""The CDD architecture's rule node-tools-cover-the-schema, checked over every practice CDD ships: each edit that applies
to what a practice's model/schema.yaml names on its nodes, a fact changed, a link added, changed and removed, a child
added, moved and removed, has a node tool, or its node class marks the fact as one no tool edits, such as one derived from
the source. An edit no tool makes can only be made by writing the file by hand. This spec starts red, naming the whole of
what is missing; each card that declares or builds a tool turns its edits green."""

from expects import contain, equal, expect
from mamba import description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.guidance.node_tool_coverage import NodeToolCoverage
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE


def _missing_in(key: str) -> list[str]:
    return NodeToolCoverage(PRACTICE_CATALOGUE.create(key, fidelity=None)).missing()


with description("the node tools of every practice CDD ships"):
    with it("should make every edit of a fact, a link and a child of the Stories schema"):
        expect(_missing_in("stories")).to(equal([]))

    with it("should make every edit of a fact, a link and a child of the DDD schema"):
        expect(_missing_in("ddd")).to(equal([]))

    with it("should make every edit of a fact, a link and a child of the UX schema"):
        expect(_missing_in("ux")).to(equal([]))

    with it("should make every edit of a fact, a link and a child of the Clean Engineering schema"):
        expect(_missing_in("clean_engineering")).to(equal([]))

    with it("should make every edit of a fact, a link and a child of the BDD schema"):
        expect(_missing_in("bdd")).to(equal([]))


# A format is asked to write only the nodes of the fidelities that declare it (the person, 2026-12-14: "drawio HAS NO
# STEPS OR SCENARIOS OR EXAMPLES"), so no tool is built to write a node into a format that does not hold it.
with description("the formats that hold a node of a practice"):
    with it("should hold a story in the story map's drawing and whiteboard"):
        expect(NodeToolCoverage(PRACTICE_CATALOGUE.create("stories", fidelity=None)).formats_of("story")).to(contain("drawio", "claude_artifact"))

    with it("should hold no scenario, step or example in a drawing or a whiteboard"):
        coverage = NodeToolCoverage(PRACTICE_CATALOGUE.create("stories", fidelity=None))
        held = {format for key in ("scenario", "step", "example") for format in coverage.formats_of(key)}
        expect(held & {"drawio", "claude_artifact"}).to(equal(set()))

    with it("should hold a scenario, step and example in the scenarios file and the story test code"):
        coverage = NodeToolCoverage(PRACTICE_CATALOGUE.create("stories", fidelity=None))
        for key in ("scenario", "step", "example"):
            expect(coverage.formats_of(key)).to(contain("markdown", "python", "typescript"))
