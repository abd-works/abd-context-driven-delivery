"""Content conforms to its schema: every node has each relationship its schema type requires, up to the fidelity its
practice works at, by its practice's schema and the schemas of the patterns its graph applies."""

from expects import have_len, be_empty, contain, equal, expect
from mamba import before, context, description, it

from harness.graph.graph import Graph
from harness.graph.rule_context import RuleCheckContext
from harness.graph.rule_fixture import RuleFixture
from harness.graph.schema_conformance import ConformsToSchema, RequiredRelationship
from harness.graph.schema_edges import SchemaKey
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from cdd_guidance.practices.stories.stories import Stories


def _working_at(graph: Graph, key: str, fidelity: str):
    """The graph's practice called key, working at fidelity, as a session sets it."""
    practice = graph.practices.named(key)
    practice.fidelities.current = practice.fidelities.entries[fidelity]
    return practice


def _node(practice, type: str, name: str):
    return practice.reading.in_graph.add_file(type, f"{name}.py", name)


_STORY_MAP = """\
# Story Map — Checkout

(E) Check Out
    (E) Pay
        (S) Shopper --> Pay For Order
"""

_STORY_TEST = """\
# Sub-epic: Pay

## Story: Pay For Order

#### Scenario: Pay by card

*Given* the cart holds a book
*When* the Shopper pays by card
*Then* the order is paid

#### Scenario: Pay later
"""


def stories_fixture(files: dict[str, str]) -> RuleFixture:
    """The story test files, read by Stories as a live load reads a working copy."""
    return RuleFixture(Stories, files)


def _gaps(practice) -> list[str]:
    """Each gap the rule finds on the nodes of practice, node by node."""
    rule, context = ConformsToSchema(), RuleCheckContext(practice)
    return [finding.message for node in practice.reading.in_graph.nodes() for finding in rule.check(node, context)]


with description("conforms to schema"):
    with description("clean engineering worked at code"):
        with before.each:
            self.graph = Graph()
            self.practice = _working_at(self.graph, "clean_engineering", "code")
            self.cart = _node(self.practice, "OoadClass", "Cart")
            self.clear = _node(self.practice, "Operation", "clear")
            self.graph.edges.link("owns", self.cart, self.clear)
            self.lines = _node(self.practice, "Relationship", "lines")

        with description("a relationship with no target"):
            with it("should fail naming the missing relationship, its target, and the schema requiring it"):
                expect(_gaps(self.practice)).to(contain(
                    "Relationship 'lines' has no target relationship to OoadClass | Class, which the clean_engineering practice schema requires."
                ))

            with it("should record its gap on the node when the graph checks the practice"):
                self.practice.reading.in_graph.rule_run.check()
                recorded = [violation.message for violation in self.lines.rules[ConformsToSchema.slug].violations]
                expect(recorded).to(contain(
                    "Relationship 'lines' has no target relationship to OoadClass | Class, which the clean_engineering practice schema requires."
                ))

        with description("a relationship with its target"):
            with it("should pass"):
                self.graph.edges.relate("target", self.lines, _node(self.practice, "OoadClass", "Line"))
                expect([gap for gap in _gaps(self.practice) if "'lines'" in gap]).to(be_empty)

        with description("an operation with no parameters"):
            with it("should not fail the empty list"):
                expect([gap for gap in _gaps(self.practice) if "parameters" in gap]).to(be_empty)

        with description("a class naming no base class"):
            with it("should not require the optional relationship"):
                expect([gap for gap in _gaps(self.practice) if "baseClass" in gap]).to(be_empty)

        with it("should be checked by every practice without its schema listing it"):
            expect(list(self.practice.reading.checks())).to(contain(ConformsToSchema.slug))

        with it("should be a rule of every node"):
            expect(self.clear.rules.slugs).to(contain(ConformsToSchema.slug))

        with context("with a relationship that leads to two targets"):
            with it("should fail naming both and the schema that lets it lead to one"):
                for name in ("Line", "Payment"):
                    self.graph.edges.relate("target", self.lines, _node(self.practice, "OoadClass", name))
                expect([gap for gap in _gaps(self.practice) if "'lines'" in gap]).to(equal([
                    "Relationship 'lines' leads by target to 2 nodes, Line and Payment, and the clean_engineering practice schema lets it lead to one."
                ]))

        with it("should pass a class with two base classes, as Python writes one"):
            for name in ("Line", "Payment"):
                self.graph.edges.relate("baseClass", self.cart, _node(self.practice, "OoadClass", name))
            expect([gap for gap in _gaps(self.practice) if "baseClass" in gap]).to(be_empty)

        with it("should pass two nodes where the schema lets a relationship lead to many"):
            for name in ("Line", "Payment"):
                self.graph.edges.relate("dependsOn", self.cart, _node(self.practice, "OoadClass", name))
            expect([gap for gap in _gaps(self.practice) if "dependsOn" in gap]).to(be_empty)

    with description("a scenario of a story test read from its file"):
        with before.each:
            self.fixture = stories_fixture({"story-map.md": _STORY_MAP, "check-out/pay/pay_story.test.md": _STORY_TEST})

        with description("with its given, when, and then steps"):
            with it("should hold the steps a scenario requires, each read as its Given, When, or Then"):
                expect([gap for gap in self.fixture.hits(ConformsToSchema()) if "'Pay by card'" in gap]).to(be_empty)

        with description("with no steps"):
            with it("should fail for the steps it lacks"):
                expect(self.fixture.hits(ConformsToSchema())).to(contain(
                    "Scenario 'Pay later' has no steps relationship to Step | Given | When | Then | Background, which the stories practice schema requires."
                ))

    with description("an example demonstrating no class"):
        with before.each:
            self.graph = Graph()
            self.practice = _working_at(self.graph, "stories", "acceptance_tests")
            _node(self.practice, "Example", "a card payment")

        with description("on a graph that reads no Clean Engineering"):
            with it("should not judge the demonstrates it has no class to lead to"):
                expect([gap for gap in _gaps(self.practice) if "demonstrates" in gap]).to(be_empty)

        with description("on a graph that reads Clean Engineering beside it"):
            with it("should fail for the demonstrates it lacks"):
                self.graph.practices.named("clean_engineering")
                expect([gap for gap in _gaps(self.practice) if "demonstrates" in gap]).to(have_len(1))

    with description("a when step invoking nothing, on a graph that reads Clean Engineering beside it"):
        with it("should not require invokes, which only a step backed by code can name (code-steps-invoke-code)"):
            graph = Graph()
            practice = _working_at(graph, "stories", "acceptance_tests")
            _node(practice, "When", "the Shopper pays")
            graph.practices.named("clean_engineering")
            expect([gap for gap in _gaps(practice) if "invokes" in gap]).to(be_empty)

    with description("a relationship a schema requires of the steps of one phase"):
        with before.each:
            self.graph = Graph()
            self.practice = _working_at(self.graph, "stories", "acceptance_tests")
            self.required = RequiredRelationship(SchemaKey("when"), "invokes", ("Operation",), "stories practice", None, None)
            self.context = RuleCheckContext(self.practice)

        with description("with a step that keeps its phase as a saved fact, as a graph restored from its file holds it"):
            with before.each:
                self.pays = _node(self.practice, "Step", "the Shopper pays")
                self.pays.set_fact("phase", "when")
                self.holds = _node(self.practice, "Step", "the cart holds a book")
                self.holds.set_fact("phase", "given")

            with it("should hold the step of that phase to it"):
                expect(self.required.owners(self.context)).to(contain(self.pays))

            with it("should leave out the step of another phase"):
                expect(self.holds in self.required.owners(self.context)).to(equal(False))

    with description("a story with no scenarios"):
        with before.each:
            self.graph = Graph()

        with description("worked at the story map"):
            with it("should not require the scenarios a later fidelity creates"):
                practice = _working_at(self.graph, "stories", "story_map")
                _node(practice, "Story", "Check out")
                expect([gap for gap in _gaps(practice) if "scenarios" in gap]).to(be_empty)

        with description("worked at scenarios"):
            with it("should require its scenarios"):
                practice = _working_at(self.graph, "stories", "scenarios")
                _node(practice, "Story", "Check out")
                expect(_gaps(practice)).to(contain(
                    "Story 'Check out' has no scenarios relationship to Scenario, which the stories practice schema requires."
                ))

    with description("an aggregate with no route"):
        with before.each:
            self.graph = Graph()
            self.practice = _working_at(self.graph, "ddd", "tactics")
            _node(self.practice, "Aggregate", "orders")

        with description("with the LERN pattern applied"):
            with it("should fail naming the pattern whose schema requires the route"):
                self.graph.applied_patterns.apply(["lern_domain_driven"])
                expect(_gaps(self.practice)).to(contain(
                    "Aggregate 'orders' has no route relationship to Route, which the lern_domain_driven pattern schema requires."
                ))

        with description("with no pattern applied"):
            with it("should not require a route"):
                expect([gap for gap in _gaps(self.practice) if "route" in gap]).to(equal([]))

    with description("a node of a type whose schema writes the cardinality of its relationships"):
        with before.each:
            self.graph = Graph()
            self.practice = _working_at(self.graph, "clean_engineering", "code")
            self.graph.applied_patterns.apply(["cdd_tool"])
            self.model = _node(self.practice, "CddGeneratedModel", "Shelf")
            self.shelf = _node(self.practice, "CddDomainClass", "ShelfTools")

        def _extended_by(self, *names: str) -> None:
            kinds = ("CddGeneratedAdapter", "CddGeneratedClient", "CddGeneratedClient")
            for kind, name in zip(kinds, names):
                self.graph.edges.relate("extendedBy", self.model, _node(self.practice, kind, name))

        def _of(self, field: str) -> list[str]:
            return [gap for gap in _gaps(self.practice) if f" by {field} " in gap or f"no {field} " in gap]

        with context("that leads by a relationship to fewer nodes than its cardinality asks"):
            with it("should fail naming the count, the nodes, and the count the schema asks for"):
                self._extended_by("ShelfAdapter")
                expect(self._of("extendedBy")).to(equal([
                    "CddGeneratedModel 'Shelf' leads by extendedBy to 1 node, ShelfAdapter, and the cdd_tool pattern schema asks for 2."
                ]))

        with context("that leads by a relationship to more nodes than its cardinality lets it"):
            with it("should fail naming the count, the nodes, and the count the schema asks for"):
                self._extended_by("ShelfAdapter", "ShelfClientGenerated", "ShelfClient")
                expect(self._of("extendedBy")).to(equal([
                    "CddGeneratedModel 'Shelf' leads by extendedBy to 3 nodes, ShelfAdapter, ShelfClientGenerated and ShelfClient, and the cdd_tool pattern schema asks for 2."
                ]))

        with context("that leads by a relationship to as many nodes as its cardinality asks"):
            with it("should pass"):
                self._extended_by("ShelfAdapter", "ShelfClientGenerated")
                expect(self._of("extendedBy")).to(be_empty)

        with context("that leads by a relationship to a node of a type the schema does not name for it"):
            with it("should fail naming the node, its type, and the types the schema lets it lead to"):
                operation = _node(self.practice, "CddAgenticOperation", "show")
                self.graph.edges.relate("returns", operation, _node(self.practice, "CddMcpTool", "shelf.show"))
                expect(self._of("returns")).to(equal([
                    "CddAgenticOperation 'show' leads by returns to CddMcpTool 'shelf.show', and the cdd_tool pattern schema lets returns lead only to cddDomainClass | class."
                ]))

        with context("that leads by an attribute narrowed from its base type to a node the narrowing leaves out"):
            with it("should fail saying the schema narrows the attribute from the base type"):
                self.graph.edges.relate("baseClass", self.shelf, _node(self.practice, "OoadClass", "Plain"))
                expect(self._of("baseClass")).to(equal([
                    "CddDomainClass 'ShelfTools' leads by baseClass to OoadClass 'Plain', and the cdd_tool pattern schema narrows baseClass from the base type to cddSharedBase."
                ]))

        with context("that leads by a narrowed attribute to a node of the type it is narrowed to"):
            with it("should pass"):
                self.graph.edges.relate("baseClass", self.shelf, _node(self.practice, "CddSharedBase", "ShelfLogTools"))
                expect(self._of("baseClass")).to(be_empty)

        with context("that refines no Clean Engineering node"):
            with it("should fail naming the refines it lacks"):
                expect([gap for gap in self._of("refines") if gap.startswith("CddDomainClass 'ShelfTools' has no refines relationship to OoadClass")]).to(have_len(1))

        with context("of a practice whose schema writes no cardinality"):
            with it("should not judge the type of a node its relationship leads to"):
                lines = _node(self.practice, "Relationship", "lines")
                self.graph.edges.relate("target", lines, _node(self.practice, "Operation", "clear"))
                expect([gap for gap in _gaps(self.practice) if "'lines' leads by target" in gap]).to(be_empty)
