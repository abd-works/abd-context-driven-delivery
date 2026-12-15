"""A practice schema gives each node type its rules as a rules collection."""

from expects import be, be_a, contain, equal, expect
from mamba import before, context, description, it

from harness.graph.graph import Graph, Node, Source
from harness.graph.violation import Finding
from harness.graph.saved_graph import NodeIdentity
from harness.graph.graph_rules_collection import GraphRulesCollection
from harness.graph.pattern_overlays import PatternOverlays
from harness.graph.schema_rules import PracticeSchema
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays

# The overlay the LERN pattern owns, as a graph applying that pattern holds it.
_LERN = tuple(pattern.graph_overlay for pattern in PatternOverlays(["lern_domain_driven"]).patterns)


with description("schema rules on a node"):
    with before.each:
        self.graph = Graph()
        self.practice = self.graph.practices.named("clean_engineering")
        self.operation = Node(
            self.practice,
            NodeIdentity(type="Operation", node_id="clean_engineering:Operation:op", name="save"),
            Source(".", 1, 5),
        )

    with it("should attach a rules collection from schema.yaml"):
        expect(self.operation.rules).to(be_a(GraphRulesCollection))

    with it("should list limit-operation-parameters for an operation"):
        expect(self.operation.rules.slugs).to(contain("limit-operation-parameters"))

    with it("should expose a specific rule by slug"):
        rule = self.operation.rules["limit-operation-parameters"]
        expect(rule.slug).to(equal("limit-operation-parameters"))

    with it("should record violations on the collection and the rule"):
        self.operation.rules.entries["limit-operation-parameters"].record(Finding(self.operation, "too many parameters"))
        expect(self.operation.failed_rules).to(equal(["limit-operation-parameters"]))
        expect([violation.message for violation in self.operation.rules["limit-operation-parameters"].violations]).to(
            contain("too many parameters")
        )

    with it("should say the rule is failing once it holds a violation"):
        self.operation.rules.entries["limit-operation-parameters"].record(Finding(self.operation, "too many parameters"))
        expect(self.operation.rules["limit-operation-parameters"].is_failing).to(equal(True))

    with it("should place a recorded violation at the node's source"):
        self.operation.rules.entries["limit-operation-parameters"].record(Finding(self.operation, "too many parameters"))
        hit = self.operation.rules["limit-operation-parameters"].violations[0]
        source = self.operation.source
        expect((hit.location, hit.line, hit.end_line)).to(equal((source.file, source.start_line, source.end_line)))

    with it("should list a recorded violation with its rule"):
        self.operation.rules.entries["limit-operation-parameters"].record(Finding(self.operation, "too many parameters"))
        listed = [(violation.rule, violation.message) for violation in self.operation.rules.violations]
        expect(listed).to(contain(("limit-operation-parameters", "too many parameters")))

    with it("should hang slug, prose body, and executable flag on each node rule"):
        rule = self.operation.rules["limit-operation-parameters"]
        expect(rule.slug).to(equal("limit-operation-parameters"))
        expect(rule.body).not_to(equal(""))
        expect(rule.executable).to(equal(True))

    with it("should attach prose-only rules without an executable check"):
        prose = self.operation.rules["write-invariants"]
        expect(prose.executable).to(equal(False))
        expect(prose.body).not_to(equal(""))

    with it("should give an operation its schema's rules"):
        expect(PracticeSchema(PRACTICE_CATALOGUE.create("clean_engineering")).slugs_for("Operation")).to(
            contain("limit-operation-parameters")
        )


with description("DDD schema extends clean engineering"):
    with it("should inherit OoadClass rules on Entity"):
        expect(PracticeSchema(PRACTICE_CATALOGUE.create("ddd")).slugs_for("Entity")).to(contain("keep-classes-single-responsibility"))

    with it("should inherit Module rules on BoundedContext"):
        expect(PracticeSchema(PRACTICE_CATALOGUE.create("ddd")).slugs_for("BoundedContext")).to(contain("named-seam-and-constraint"))

    with it("should resolve ce anchor for tactical class types"):
        expect(PracticeSchema(PRACTICE_CATALOGUE.create("ddd")).anchor_type("ValueObject")).to(equal("OoadClass"))
        expect(PracticeSchema(PRACTICE_CATALOGUE.create("ddd")).anchor_type("BoundedContext")).to(equal("Module"))

    with it("should not list flaccid-data-object on value objects"):
        slugs = PracticeSchema(PRACTICE_CATALOGUE.create("ddd")).slugs_for("ValueObject")
        expect("flaccid-data-object-no-behavior" in slugs).to(equal(False))


with description("a type that is another type, in a practice that extends no other"):
    with before.all:
        self.schema = PracticeSchema(PRACTICE_CATALOGUE.create("ux"))

    with it("should carry the rules its supertype lists"):
        expect(self.schema.slugs_for("StoryDemoControl")).to(contain("shown-links-name-a-node"))

    with it("should keep the rules it lists itself"):
        expect(self.schema.slugs_for("StoryDemoControl")).to(contain("story-demo-control-for-gwt"))

    with it("should be each type its is: chain names, for the checks that name them"):
        expect(self.schema.types_it_is("StoryDemoControl")).to(equal(("StoryDemoControl", "Control")))

    with it("should take only the rules of the schema type it is, not those of types that share its node type"):
        slugs = PracticeSchema(PRACTICE_CATALOGUE.create("stories")).slugs_for("Background")
        expect(("given-only-what-the-system-checks" in slugs, "then-observes-an-example" in slugs)).to(equal((True, False)))

    with context("on a node of that type in a graph"):
        with before.all:
            self.graph = Graph()
            ux = self.graph.practices.named("ux")
            self.control = Node(ux, NodeIdentity(type="StoryDemoControl", node_id="ux:StoryDemoControl:pick", name="pick"), Source(".", 1, 2))

        with it("should run the checks its supertype's rules name"):
            expect(self.control.rules["shown-links-name-a-node"].runs).to(equal(True))


with description("LERN overlay rules"):
    with it("should give NodeRoot the tier rules when the overlay is active"):
        slugs = PracticeSchema(PRACTICE_CATALOGUE.create("ddd"), _LERN).slugs_for("NodeRoot")
        expect(slugs).to(contain("node-decides-next-page"))
        expect(slugs).to(contain("node-tier-uses-node-suffix"))

    with it("should prefix overlay-declared tier rules in qualified labels"):
        expect(
            PracticeSchema(PRACTICE_CATALOGUE.create("ddd"), _LERN).rule_label("NodeRoot", "node-decides-next-page")
        ).to(equal("lern.domain.driven.ddd.NodeRoot.node-decides-next-page"))


with description("a rule label"):
    with it("should name the practice, the node, and the rule"):
        expect(PracticeSchema(PRACTICE_CATALOGUE.create("clean_engineering")).rule_label("Operation", "limit-operation-parameters")).to(
            equal("clean_engineering.Operation.limit-operation-parameters")
        )

    with it("should prefix a pattern node"):
        expect(PracticeSchema(PRACTICE_CATALOGUE.create("ddd"), _LERN).rule_label("Route", "keep-classes-single-responsibility")).to(
            equal("lern.domain.driven.ddd.Route.keep-classes-single-responsibility")
        )


with description("a practice's schema in a graph"):
    with before.all:
        self.graph = Graph()
        self.practice = self.graph.practices.named("ddd")
        self.own_storage = set(vars(self.practice))
        self.schema = self.practice.reading.in_graph.rule_run.schema

    with it("should be made once, by the practice's part of the graph"):
        expect(self.practice.reading.in_graph.rule_run.schema).to(be(self.schema))

    with it("should leave the practice's own storage to the practice"):
        expect(set(vars(self.practice)) - self.own_storage).to(equal(set()))

    with it("should read the extended practice's schema from that practice's part of the same graph"):
        clean = self.graph.practices.named("clean_engineering")
        expect(self.schema.anchor_type("ValueObject")).to(equal("OoadClass"))
        overlays = self.graph.applied_patterns.overlays_for(clean)
        expect(clean.reading.in_graph.rule_run.schema_with(overlays)).to(be(clean.reading.in_graph.rule_run.schema))
