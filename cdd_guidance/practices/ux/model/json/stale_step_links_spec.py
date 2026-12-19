"""A UX map kept as the knowledge graph's slice whose links to steps name ids the graph no longer holds: an edge written
before edges kept their step's place (``step_path``), such as pml-web's old ``showsSteps`` and its interactions' pairs,
whose step was reworded since, so its checksum changed and no read can match it again. ``step-links-reach-a-step``
names each such link, and ``ux-map.relink_stale_step`` points it at the step now at its place in the same scenario: the
scenario its old id names, the place the edge kept or the one the call names, never a step matched by its words. The
rest of a pair a stale link broke is written back as it was, so the relink finds it whole."""

import inspect
import json
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice
from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import MAP_FILE as SHOP_MAP, STALE_TOOL, ShopProject, stale_slice
from cdd_guidance.practices.ux.model.json.nodes import JsonScreen, JsonUxMap
from cdd_guidance.practices.ux.model.slice_links import NoStepAtPlace, PlaceNotKept, StepLinkNotStale
from cdd_guidance.practices.ux.rules.screen_rules import StepLinksReachAStep
from harness.graph.graph import Graph
from harness.graph.rule_context import RuleCheckContext
from harness.graph.rule_fixture import SchemaRuleRun
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_STORY_MAP = "# (E) Sell Books\n## (S) Customer --> Browse Book List\n"
_STORY_FILE = "story_tests/sell-books/browse-book-list/browse_book_list_story.test.md"
_SCENARIOS = (
    "# Story: Browse Book List\n\n#### Scenario: List every book\n\n"
    "*Given* a Customer\n*When* the Customer opens the book list\n*Then* every book is listed\n"
)
_PATH = "sell-books/browse-book-list"
_KEY = "Browse Book List › List every book › "
_UX_MAP = {"name": "Shelf", "screens": [{
    "name": "Book Shelf", "shows": [f"[Browse Book List](#{_PATH})"], "state": {"page": "shelf"},
    "interactions": [{"type": "Interaction", "name": "open the list", "trigger": "", "effect": "", "destination": None,
                      "pair": {"when": f"[{_KEY}the Customer opens the book list](#{_PATH}/list-every-book/step-2)",
                               "thens": [f"[{_KEY}every book is listed](#{_PATH}/list-every-book/step-3)"]},
                      "state": {"page": "list"}}],
    "regions": [],
}]}
# Both steps reworded in their places.
_REWORDED = _SCENARIOS.replace("opens the book list", "opens the shelf").replace("every book is listed", "all the books are listed")
_SCREEN_ID = "ux:Screen:ux/ux.json:Book Shelf"


def _write(root: Path, relative: str, text: str) -> None:
    (root / relative).parent.mkdir(parents=True, exist_ok=True)
    (root / relative).write_text(text, encoding="utf-8")


def _graph_of(root: Path) -> Graph:
    graph = Graph()
    graph.load_files(str(root), ["stories", "ux"], [".", str(root / "ux")])
    return graph


def _step(graph: Graph, words: str):
    return next(node for node in graph.practices.named("stories").reading.in_graph.nodes() if node.name == words)


class _OldSlice:
    """The shelf's map kept as the graph's slice by a write older than step places: its interaction's When written with
    no step_path, and its screen showing the Then on its own by an old showsSteps edge with none; then both steps
    reworded, so neither link names a step the graph holds."""

    def __init__(self) -> None:
        self._folder = SPEC_FOLDERS.temporary()
        self.root = Path(self._folder.name).resolve()
        _write(self.root, ".context/story-map.md", _STORY_MAP)
        _write(self.root, _STORY_FILE, _SCENARIOS)
        _write(self.root, "ux/ux.json", json.dumps(_UX_MAP, indent=2) + "\n")
        graph = _graph_of(self.root)
        self.old_when = _step(graph, "when the Customer opens the book list").node_id
        self.old_then = _step(graph, "then every book is listed").node_id
        written = UxGraphSlice(graph).of_file("ux/ux.json")
        edges = written["practices"]["ux"]["edges"]
        for edge in edges:
            if edge["kind"] == "when":
                edge.pop("facts", None)
        edges.append({"parent": _SCREEN_ID, "child": self.old_then, "kind": "showsSteps", "order": 7, "display": "relationship"})
        _write(self.root, "ux/ux.json", json.dumps(written, indent=2) + "\n")
        _write(self.root, _STORY_FILE, _REWORDED)
        self.read_again()
        self.new_then = _step(self.graph, "then all the books are listed").node_id

    def read_again(self) -> "_OldSlice":
        self.graph = _graph_of(self.root)
        return self

    def close(self) -> None:
        self._folder.cleanup()

    @property
    def held(self) -> dict:
        return json.loads((self.root / "ux/ux.json").read_text(encoding="utf-8"))

    def edges(self, kind: str) -> list[dict]:
        return [edge for edge in self.held["practices"]["ux"]["edges"] if edge["kind"] == kind]

    @property
    def map_node(self):
        return next(iter(self.graph.practices.named("ux").reading.in_graph.nodes("UxMap")))

    @property
    def tool_map(self) -> JsonUxMap:
        return JsonUxMap.from_graph_node(self.map_node, self.graph.practices.named("ux"), "ux/ux.json")

    def relink(self, link: str, place: str = "") -> None:
        tool = self.tool_map
        inspect.unwrap(type(tool).relink_stale_step)(tool, link, place)

    def paired_again(self) -> None:
        """Give the shelf's interaction its reworded pair through its screen's own tool."""
        screen = JsonScreen.from_graph_node(self.graph.node(_SCREEN_ID), self.graph.practices.named("ux"), "ux/ux.json")
        inspect.unwrap(type(screen).set_interaction_pair)(screen, "open the list", f"[{_KEY}the Customer opens the shelf](#{_PATH}/list-every-book/step-2)",
                                                          [f"[{_KEY}all the books are listed](#{_PATH}/list-every-book/step-3)"], {"page": "list"})

    def findings(self) -> list[str]:
        return SchemaRuleRun(StepLinksReachAStep(), RuleCheckContext(self.graph.practices.named("ux"))).hits()

    def paired(self) -> list[str]:
        interaction = next(iter(self.graph.practices.named("ux").reading.in_graph.nodes("Interaction")))
        return [edge.child.node_id for kind in ("when", "thens") for edge in self.graph.edges.from_parent(kind, interaction)]


with description("a UX map kept as the graph's slice whose step links name steps reworded since, with no place kept"):
    with context("read again"):
        with before.all:
            self.old = _OldSlice()

        with after.all:
            self.old.close()

        with it("should name the interaction's stale When link in a finding"):
            expect(" ".join(self.old.findings())).to(contain("open the list", self.old.old_when))

        with it("should name the screen's stale showsSteps link in a finding"):
            expect(" ".join(self.old.findings())).to(contain("Book Shelf", self.old.old_then))

        with it("should say the link keeps no place, so the relink must name one"):
            expect(" ".join(self.old.findings())).to(contain("ux-map.relink_stale_step", "keeps no place"))

        with it("should write back the interaction's Then, matched by its place though the read linked none of its pair, beside its stale When"):
            written = UxGraphSlice(self.old.graph).of_file("ux/ux.json")["practices"]["ux"]["edges"]
            expect([edge["child"] for edge in written if edge["kind"] == "thens"]).to(equal([self.old.new_then]))

    with context("whose stale When is relinked to step-2 of its scenario"):
        with before.all:
            self.old = _OldSlice()
            self.old.relink(self.old.old_when, "step-2")
            self.new_when = _step(self.old.graph, "when the Customer opens the shelf").node_id

        with after.all:
            self.old.close()

        with it("should write the interaction's when edge to the reworded When"):
            expect([edge["child"] for edge in self.old.edges("when")]).to(equal([self.new_when]))

        with it("should write the When's place on the edge, so the next rewording is matched by its path"):
            expect([edge["facts"]["step_path"] for edge in self.old.edges("when")]).to(equal([[f"{_PATH}/list-every-book/step-2"]]))

        with it("should keep the interaction's Then in the slice"):
            expect([edge["child"] for edge in self.old.edges("thens")]).to(equal([self.old.new_then]))

        with it("should name only the screen's stale link once the slice is read again"):
            findings = self.old.read_again().findings()
            expect((len(findings), " ".join(findings))).to(equal((1, findings[0])))
            expect(findings[0]).to(contain(self.old.old_then))

        with it("should link the interaction's When on the graph once the slice is read again"):
            expect(self.old.paired()[0]).to(equal(self.new_when))

    with context("whose stale showsSteps link is relinked to step-3 of its scenario"):
        with before.all:
            self.old = _OldSlice()
            self.old.relink(self.old.old_then, "step-3")

        with after.all:
            self.old.close()

        with it("should write the screen's showsSteps edge to the reworded Then"):
            expect([edge["child"] for edge in self.old.edges("showsSteps")]).to(equal([self.old.new_then]))

        with it("should keep the interaction's Then link"):
            expect([edge["child"] for edge in self.old.edges("thens")]).to(equal([self.old.new_then]))

    with context("whose stale When and Then are both relinked"):
        with before.all:
            self.old = _OldSlice()
            self.old.relink(self.old.old_when, "step-2")
            self.old.relink(self.old.old_then, "step-3")
            self.old.read_again()

        with after.all:
            self.old.close()

        with it("should name no stale link"):
            expect(self.old.findings()).to(equal([]))

        with it("should pair the interaction with the reworded When and its Then"):
            expect(self.old.paired()).to(equal([_step(self.old.graph, "when the Customer opens the shelf").node_id, self.old.new_then]))

    with context("whose broken interaction is given its reworded pair through its screen"):
        with before.all:
            self.old = _OldSlice()
            self.old.paired_again()

        with after.all:
            self.old.close()

        with it("should write the interaction's new When alone"):
            expect([edge["child"] for edge in self.old.edges("when")]).to(equal([_step(self.old.graph, "when the Customer opens the shelf").node_id]))

        with it("should write its Then once"):
            expect([edge["child"] for edge in self.old.edges("thens")]).to(equal([self.old.new_then]))

    with context("relinked with no place, which the link does not keep"):
        with before.all:
            self.old = _OldSlice()
            self.before = (self.old.root / "ux/ux.json").read_text(encoding="utf-8")

        with after.all:
            self.old.close()

        with it("should refuse, asking for the step's place in its scenario"):
            expect(lambda: self.old.relink(self.old.old_when)).to(raise_error(PlaceNotKept))

        with it("should write no line"):
            expect((self.old.root / "ux/ux.json").read_text(encoding="utf-8")).to(equal(self.before))

    with context("relinked to a place its scenario holds no step at"):
        with before.all:
            self.old = _OldSlice()

        with after.all:
            self.old.close()

        with it("should refuse, naming the places the scenario holds"):
            expect(lambda: self.old.relink(self.old.old_when, "step-9")).to(raise_error(NoStepAtPlace, contain("step-1", "step-2", "step-3")))

    with context("relinked by a link the map holds no stale"):
        with before.all:
            self.old = _OldSlice()

        with after.all:
            self.old.close()

        with it("should refuse, naming the stale links the map holds"):
            held = _step(self.old.graph, "given a Customer").node_id
            expect(lambda: self.old.relink(held, "step-1")).to(raise_error(StepLinkNotStale, contain(self.old.old_when)))


with description("a UX map kept as the graph's slice, on a graph opened by names, whose stale When names a story file nobody opened"):
    with before.all:
        stale = stale_slice()
        self.project = ShopProject("", stale.ux_map, files=stale.files)
        self.refused = self.project.call_from_chat(STALE_TOOL, {"file": SHOP_MAP, "read_path": "shop", "place": "step-2", "link": stale.old_when})

    with it("should read the story file and relink the When to the step at its place"):
        expect(self.refused).to(equal(""))
