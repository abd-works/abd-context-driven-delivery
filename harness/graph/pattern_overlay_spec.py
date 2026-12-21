"""Pattern overlays extend practice query packs without replacing them."""

from pathlib import Path

_HERE = Path(__file__).resolve().parent

from expects import equal, expect
from harness.installation.data_class import data_of  # noqa: E402
from harness.graph.spec_support import node_sent
from mamba import before, context, description, it

from harness.graph.edge import EdgeType
from harness.graph.graph import Graph, Node, Source
from harness.graph.saved_graph import NodeIdentity
from harness.graph.pattern_overlays import GraphOverlay, PatternOverlays
from harness.graph.practice_rule import PracticeGraphRule
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree


def _sample_copy() -> Path:
    """A throwaway copy of the example working copy, so the graph a load saves in its ``.context`` never lands in the
    shared sample that other specs, such as validate's, copy and read back."""
    import shutil

    copy = Path(SPEC_FOLDERS.made(prefix="graph-spec-")) / "input"
    copy_tree(_HERE / "_examples" / "input", copy, ignore=shutil.ignore_patterns("graph.json"))
    return copy


with description("pattern overlays") as self:
    with it("should resolve a pattern name and a practices folder path to the same root"):
        named = PatternOverlays(["lern_domain_driven"]).paths
        folder = _HERE.parents[1] / "cdd_guidance" / "patterns" / "lern_domain_driven"
        expect(PatternOverlays([str(folder)]).paths).to(equal(named))

    with it("should rebuild the tree from edges that still point at the practice root"):
        graph = Graph()
        graph.reads.open(Path("."))
        practice = graph.practices.named("ddd")
        root = practice.reading.in_graph.root
        child = Node(
            practice,
            NodeIdentity(type="Aggregate", node_id="ddd:Aggregate:src/account", name="account"),
            Source("src/account.ts", 1, 10),
        )
        child.practice.reading.in_graph.hold(child)
        graph.edges.record(EdgeType("owns", 2, "direct"), root, child)
        practice.reading.in_graph.root.tree.rebuild()
        expect(len(root.children)).to(equal(1))
        expect(root.children[0].node_id).to(equal(child.node_id))

    # Every example here only reads the graph, so the example is loaded once for them all.
    with context("with the lern overlay applied to a copy of the example"):
        with before.all:
            sample = _sample_copy()
            self.graph = Graph()
            roots = {name: str(sample) for name in ("clean_engineering", "stories", "ddd", "bdd", "ux")}
            data_of(self.graph.load_files(str(sample), list(roots), list(dict.fromkeys(roots.values())), overlays=["lern_domain_driven"]))

        with it("should add the lern nodes"):
            names = {node.type for node in self.graph.practices.named("ddd").reading.in_graph.nodes()}
            expect("NodeRoot" in names).to(equal(True))
            expect("ClientRoot" in names).to(equal(True))
            story_types = {node.type for node in self.graph.practices.named("stories").reading.in_graph.nodes()}
            expect("StoryShared" in story_types).to(equal(True))

        with it("should load the full source file for a lern domain node"):
            domain_nodes = [node for node in self.graph.practices.named("ddd").reading.in_graph.nodes() if node.type == "NodeRoot"]
            expect(len(domain_nodes) > 0).to(equal(True))
            node = domain_nodes[0]
            expect(node.source.end_line > 1).to(equal(True))
            expect(len(node.source.text.splitlines()) > 1).to(equal(True))

        with it("should parent lern tier files on their aggregate in the explorer tree"):
            ddd_tree = data_of(self.graph.practices.named("ddd").reading.in_graph.root.tree.serialize())

            def walk(node):
                yield node
                for child in node.get("children") or []:
                    yield from walk(child)

            aggregate = next(
                item for item in walk(ddd_tree) if node_sent(item).get("type") == "Aggregate" and node_sent(item).get("name") == "account-credentials"
            )
            child_names = [node_sent(child).get("name") for child in aggregate.get("children") or []]
            expect("account-credentials-node" in child_names).to(equal(True))
            expect("account-credentials-client" in child_names).to(equal(True))


def _pattern_building_on(base: str, folder: str) -> type:
    """A pattern class kept in the shipped pattern folder named folder that builds on the pattern named base."""
    from harness.annotations.class_folder import _HELD_AS
    from cdd_guidance.patterns.pattern import Pattern

    built = type("BuildingPattern", (Pattern,), {"pattern": folder, "builds_on": (base,)})
    setattr(built, _HELD_AS, _HERE.parents[1] / "cdd_guidance" / "patterns" / folder)
    return built


with description("pattern overlays of a pattern that builds on another") as self:
    with before.all:
        from harness.annotations.class_registry import ClassRegistry
        from harness.graph.pattern_overlays import REGISTERED_PATTERNS

        self.registry = ClassRegistry(lambda pattern: pattern.pattern)
        self.registry.register(REGISTERED_PATTERNS.named("cdd_tool"), _pattern_building_on("cdd_tool", "cdd_architecture"))

    with it("should apply the pattern it builds on before it, so the schema of each is read for the practice"):
        applied = PatternOverlays(["cdd_architecture"], self.registry)
        expect([pattern.pattern for pattern in applied.patterns]).to(equal(["cdd_tool", "cdd_architecture"]))

    with it("should apply the pattern it builds on once when both are named"):
        applied = PatternOverlays(["cdd_architecture", "cdd_tool"], self.registry)
        expect([pattern.pattern for pattern in applied.patterns]).to(equal(["cdd_tool", "cdd_architecture"]))


with description("pattern overlays recording what content is generated with") as self:
    with it("should give each pattern's roles from its layer table"):
        overlay = PatternOverlays(["cdd_architecture"]).patterns[0].graph_overlay
        expect(overlay.roles).to(equal(["1. Node schema (YAML)", "2. Python domain", "3. MCP tool", "4. Generated TypeScript", "5. Base components", "6. Practice presentation", "7. App"]))


class _StaticCheck(PracticeGraphRule):
    """A practice's check of a rule a pattern replaces with its own text: it finds every static operation."""

    slug = "prefer-instance-operations"
    node_types = ("Operation",)


class _Rule:
    def __init__(self, slug: str) -> None:
        self.slug = slug


class _Pattern:
    """A pattern whose shared rules replace prefer-instance-operations in text alone, with no graph rule of its own."""

    rules = [_Rule("prefer-instance-operations"), _Rule("root-owns-its-lifecycle")]

    def __init__(self) -> None:
        self.graph_overlay = GraphOverlay(self)


class _Reading:
    graph_checks = {"prefer-instance-operations": _StaticCheck(), "keep-operations-small-focused": PracticeGraphRule()}


class _Practice:
    key = "clean_engineering"
    reading = _Reading()

    class working_set:
        supplements = ()


with description("pattern overlays replacing a practice's rule in text") as self:
    with before.all:
        overlays = PatternOverlays()
        overlays.patterns = [_Pattern()]
        self.checks = overlays.checks_of(_Practice())

    with it("should run the practice's check of a rule the pattern replaces in text as judged, so what it finds is read against the pattern's rule"):
        expect((self.checks["prefer-instance-operations"].requires_judge, _Reading.graph_checks["prefer-instance-operations"].requires_judge)).to(equal((True, False)))

    with it("should keep the practice's checks of rules the pattern does not replace as they are"):
        expect(self.checks["keep-operations-small-focused"]).to(equal(_Reading.graph_checks["keep-operations-small-focused"]))
