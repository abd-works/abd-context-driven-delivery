"""The CDD architecture's rule node-tools-cover-the-schema, checked over every practice CDD ships: each fact and relation
a practice's model/schema.yaml names on its nodes has a node tool, or its node class marks it as one no tool edits, such
as a fact derived from the source. A fact no tool sets can only be changed by writing the file by hand. This spec starts
red, naming each fact the node tool coverage table (.sessions/main/node-tool-coverage.md) marks MISSING; each card that
builds a tool turns its facts green."""

from expects import equal, expect
from mamba import description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.guidance.node_tools import NodeToolCoverage
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE


def _missing_in(key: str) -> list[str]:
    return NodeToolCoverage(PRACTICE_CATALOGUE.create(key, fidelity=None)).missing()


with description("the node tools of every practice CDD ships"):
    with it("should edit every fact and relation of the Stories schema"):
        expect(_missing_in("stories")).to(equal([]))

    with it("should edit every fact and relation of the DDD schema"):
        expect(_missing_in("ddd")).to(equal([]))

    with it("should edit every fact and relation of the UX schema"):
        expect(_missing_in("ux")).to(equal([]))

    with it("should edit every fact and relation of the Clean Engineering schema"):
        expect(_missing_in("clean_engineering")).to(equal([]))

    with it("should edit every fact and relation of the BDD schema"):
        expect(_missing_in("bdd")).to(equal([]))
