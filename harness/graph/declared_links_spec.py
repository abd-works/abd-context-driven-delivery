"""How the knowledge graph keeps each relationship the five practices' schemas declare (*DeclaredLinks*): every one is a
child's placing, a back record of another link, worked out from the source, or written by the kind that loads its source,
so a removal, a move or a rename of the node at either end has one way to keep it right (the person, 2026-12-15: "you
remove a node, you remove its edges. FULL STOP")."""

from expects import be_empty, contain, equal, expect
from mamba import before, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.graph.declared_links import BACK, DERIVED, PLACING, WRITTEN, DeclaredLinks
from harness.graph.graph import Graph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE

# The schemas whose written relationships still lack a writer, each with what it lacks and the card that adds it:
# UX on card 0b14034d3d3b's last step, DDD on 86b0e5bf2987, Clean Engineering on 39fc0381a21e. Each card takes its
# practice out of here as it covers it.
NOT_YET_COVERED = {
    "ddd": ["contextMapping.local", "contextMapping.remote", "entityRoot.identity", "domainEvent.producer", "domainEvent.payload"],
    "clean_engineering": ["module.dependsOn", "class.baseClass", "class.relationships", "relationship.target", "operation.returnType",
                          "operation.invokes", "property.hasType", "property.invokes"],
}


def _relationship(practice, key: str, name: str):
    return next(each for each in practice.schema.types[key].relationships if each.name == name)


with description("a relationship a practice's schema declares between its nodes and others") as self:
    with before.all:
        self.practices = {practice.key: practice for practice in Graph(PRACTICE_CATALOGUE.create_all()).practices.held.values()}
        self.links = DeclaredLinks(self.practices.values())

    with it("should be kept one of the four ways in every schema covered"):
        unkept = {key: self.links.unkept(practice) for key, practice in self.practices.items() if key not in NOT_YET_COVERED}
        expect({key: found for key, found in unkept.items() if found}).to(be_empty)

    with it("should be covered in every practice of the five"):
        expect(sorted(self.practices)).to(contain(*NOT_YET_COVERED))

    with it("should leave unkept in a schema not yet covered only what it waits for"):
        expect({key: self.links.unkept(self.practices[key]) for key in NOT_YET_COVERED}).to(equal(NOT_YET_COVERED))

    with description("of each way"):
        with it("should be a placing for the scenarios a story holds"):
            expect(self.links.how_kept(self.practices["stories"], "story", _relationship(self.practices["stories"], "story", "scenarios"))).to(equal(PLACING))

        with it("should be written for a screen's domain terms, as the UX schema's written block says"):
            expect(self.links.how_kept(self.practices["ux"], "screen", _relationship(self.practices["ux"], "screen", "domain_terms"))).to(equal(WRITTEN))

        with it("should be a placing for the regions of a screen, which no child list names"):
            expect(self.links.how_kept(self.practices["ux"], "screen", _relationship(self.practices["ux"], "screen", "regions"))).to(equal(PLACING))

        with it("should be written for the scenarios a screen shows"):
            expect(self.links.how_kept(self.practices["ux"], "screen", _relationship(self.practices["ux"], "screen", "shows_scenarios"))).to(equal(WRITTEN))

        with it("should be the back record of the screens showing a story"):
            expect(self.links.how_kept(self.practices["stories"], "story", _relationship(self.practices["stories"], "story", "shownOn"))).to(equal(BACK))

        with it("should be worked out from the source for the code a step's test calls"):
            expect(self.links.how_kept(self.practices["stories"], "given", _relationship(self.practices["stories"], "given", "invokes"))).to(equal(DERIVED))

        with it("should be worked out from the source for the Givens a background holds"):
            expect(self.links.how_kept(self.practices["stories"], "background", _relationship(self.practices["stories"], "background", "given"))).to(equal(DERIVED))

        with it("should be no back record for a class's base beside its dependencies, both links of one class to another"):
            expect(self.links.how_kept(self.practices["clean_engineering"], "class", _relationship(self.practices["clean_engineering"], "class", "baseClass"))).to(equal(""))
