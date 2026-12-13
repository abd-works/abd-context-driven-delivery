"""A UX map kept as the knowledge graph's slice, read again after the scenarios it links were changed. Each interaction
keeps its When→Then pair as whenStep and thenSteps edges, each matched by its path, its scenario's and its place there,
never by its words, so a reworded step keeps its link under its new id and the re-link is named. A change that leaves the
pair no When→Then pair, such as a When written between the When and its Then, a Then written above the one it holds,
or the story file moved so its links reach no step, links none of the pair's steps and keeps on the interaction why,
naming it (``step_pair_broken``), which a rule reports: a pair is never dropped or kept broken quietly, and never stops
the whole read."""

import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import contain, equal, expect  # noqa: E402
from mamba import after, before, description, it  # noqa: E402

import cdd_guidance.practices  # noqa: E402, F401
from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice  # noqa: E402
from cdd_guidance.practices.ux.model.shown_places import ShownPlaces  # noqa: E402
from harness.graph.graph import Graph  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402

_STORY_MAP = "# (E) Sell Books\n## (S) Customer --> Browse Book List\n"
_STORY_FILE = "story_tests/sell-books/browse-book-list/browse_book_list_story.test.md"
_SCENARIOS = (
    "# Story: Browse Book List\n\n#### Scenario: List every book\n\n"
    "*Given* a Customer\n*When* the Customer opens the book list\n*Then* every book is listed\n"
)
_KEY = "Browse Book List › List every book › "
_BROWSE_PATH = "sell-books/browse-book-list"
_BROWSE = f"[Browse Book List](#{_BROWSE_PATH})"
_WHEN = f"[{_KEY}the Customer opens the book list](#{_BROWSE_PATH}/list-every-book/step-2)"
_THEN = f"[{_KEY}every book is listed](#{_BROWSE_PATH}/list-every-book/step-3)"
_UX_MAP = {"name": "Shelf", "screens": [{
    "name": "Book Shelf", "story_keys": [_BROWSE], "state": {"page": "shelf"},
    "interactions": [{"type": "Interaction", "name": "open the list", "trigger": "", "effect": "", "destination": None,
                      "pair": {"when": _WHEN, "thens": [_THEN]}, "state": {"page": "list"}}],
    "regions": [],
}]}
# Both steps reworded in their places.
_REWORDED = _SCENARIOS.replace("opens the book list", "opens the shelf").replace("every book is listed", "all the books are listed")
# A When written between the When and its Then, so the Then answers it and the map's When has none.
_WHEN_BETWEEN = _SCENARIOS.replace("*Then* every", "*When* the Customer sorts the books by title\n*Then* every")
# A Then written above the Then the map holds, which becomes an And of it with its words unchanged.
_THEN_ABOVE = _SCENARIOS.replace("*Then* every book is listed", "*Then* the list is headed Books\n*And* every book is listed")
_MOVED_FILE = "story_tests/sell-books/book-list/browse_book_list_story.test.md"


def _pair_broken(graph: Graph) -> str:
    """Why the slice's one interaction carries out no whole When→Then pair, as the read keeps it."""
    return next(iter(graph.practices.named("ux").reading.in_graph.nodes("Interaction"))).get_fact("step_pair_broken")


def _graph_of(root: Path) -> Graph:
    graph = Graph()
    graph.load_working_copy(str(root), {"stories": str(root), "ux": str(root / "ux")}, force=True)
    return graph


def _write(root: Path, relative: str, text: str) -> None:
    (root / relative).parent.mkdir(parents=True, exist_ok=True)
    (root / relative).write_text(text, encoding="utf-8")


def _step(graph: Graph, words: str):
    return next(node for node in graph.practices.named("stories").reading.in_graph.nodes() if node.name == words)


def _kept_as_slice(root: Path) -> Graph:
    """The graph of root once the map is written as the graph's slice of the scenarios as first written."""
    _write(root, ".context/story-map.md", _STORY_MAP)
    _write(root, _STORY_FILE, _SCENARIOS)
    _write(root, "ux/ux.json", json.dumps(_UX_MAP, indent=2) + "\n")
    graph = _graph_of(root)
    _write(root, "ux/ux.json", json.dumps(UxGraphSlice(graph).of_file("ux.json"), indent=2) + "\n")
    return graph


def _with_story_file(text: str):
    return lambda root: _write(root, _STORY_FILE, text)


def _move_story_file(root: Path) -> None:
    _write(root, _MOVED_FILE, (root / _STORY_FILE).read_text(encoding="utf-8"))
    (root / _STORY_FILE).unlink()


def _paired(graph: Graph, kind: str) -> list:
    interaction = next(iter(graph.practices.named("ux").reading.in_graph.nodes("Interaction")))
    return [edge.child for edge in graph.edges.from_parent(kind, interaction)]


with description("a UX map kept as the graph's slice, read again after the steps its interaction pairs were reworded in their places") as self:
    with before.all:
        self._folder = SPEC_FOLDERS.temporary()
        root = Path(self._folder.name).resolve()
        before_graph = _kept_as_slice(root)
        self.old_when = _step(before_graph, "when the Customer opens the book list").node_id
        self.old_then = _step(before_graph, "then every book is listed").node_id
        _write(root, _STORY_FILE, _REWORDED)
        self.graph = _graph_of(root)
        self.when = _step(self.graph, "when the Customer opens the shelf")
        self.then = _step(self.graph, "then all the books are listed")
        self.again = UxGraphSlice(self.graph).of_file("ux.json")
        self.links = UxGraphSlice(self.graph).links_of("ux.json")

    with after.all:
        self._folder.cleanup()

    with it("should keep the interaction's When at the step now at its place, matched by its path"):
        expect(_paired(self.graph, "whenStep")).to(equal([self.when]))

    with it("should keep the interaction's Then at the step now at its place"):
        expect(_paired(self.graph, "thenSteps")).to(equal([self.then]))

    with it("should write each re-linked step under its new id, not its old id"):
        children = [edge["child"] for edge in self.again["practices"]["ux"]["edges"] if edge["kind"] in ("whenStep", "thenSteps")]
        expect(sorted(children)).to(equal(sorted([self.when.node_id, self.then.node_id])))

    with it("should report each re-linked step from its old id to its new one"):
        expect(sorted(self.links.relinked)).to(equal(sorted([(self.old_when, self.when.node_id), (self.old_then, self.then.node_id)])))

    with it("should say each in a warning a person reads"):
        expect(" ".join(self.links.warnings)).to(contain(self.old_when, self.when.node_id, self.old_then, self.then.node_id))


with description("a UX map kept as the graph's slice, read again after a story change that leaves its interaction's pair no When→Then pair") as self:
    with before.each:
        self._folder = SPEC_FOLDERS.temporary()
        self.root = Path(self._folder.name).resolve()
        _kept_as_slice(self.root)

    with after.each:
        self._folder.cleanup()

    with it("should report on the interaction a When written between the When and its Then, naming it"):
        _write(self.root, _STORY_FILE, _WHEN_BETWEEN)
        expect(_pair_broken(_graph_of(self.root))).to(contain("ux.json, interaction open the list", "no Then"))

    with it("should report on the interaction a Then written above the one it holds, which it now leaves out"):
        _write(self.root, _STORY_FILE, _THEN_ABOVE)
        expect(_pair_broken(_graph_of(self.root))).to(contain("leaves out"))

    with it("should report on the interaction that the story file moved, so its pair's links reach no step"):
        _move_story_file(self.root)
        expect(_pair_broken(_graph_of(self.root))).to(contain("no longer at the place"))


# The scenarios with a line of description written under the story's heading, which leaves every node's id as it was.
_DESCRIBED = _SCENARIOS.replace("# Story: Browse Book List\n", "# Story: Browse Book List\n\nA Customer looks over the shelf.\n")


with description("a UX map kept as the graph's slice, after a refresh of the story file whose steps its interaction pairs") as self:
    with before.all:
        self._folder = SPEC_FOLDERS.temporary()
        root = Path(self._folder.name).resolve()
        _kept_as_slice(root)
        self.graph = _graph_of(root)
        self.held = UxGraphSlice(self.graph).of_file("ux.json")["practices"]["ux"]["edges"]
        _write(root, _STORY_FILE, _DESCRIBED)
        self.graph.refresh([str(root / _STORY_FILE)])
        self.screen = next(node for node in self.graph.practices.named("ux").reading.in_graph.nodes("Screen"))
        self.shown = _step(self.graph, "then every book is listed")
        self.written = UxGraphSlice(self.graph).of_file("ux.json")["practices"]["ux"]["edges"]

    with after.all:
        self._folder.cleanup()

    with it("should keep every link the slice held when it is written back"):
        expect(self.written).to(equal(self.held))

    with it("should keep the screen's state at the Then its interaction's pair holds, which the story canvas walks"):
        expect(ShownPlaces(self.graph).state_at(self.shown, self.screen)).to(equal({"page": "list"}))


# Card a9b751363a0e: the steps a screen or a control still serves alone survive the graph both ways, as the slice keeps
# them and as the map followed from the graph writes them back, so the rule reports them until a tool takes them out.
_LONE_STATES = {_WHEN: {"page": "list"}, _THEN: {"page": "list", "sheetOpen": True}}
_ALONE_MAP = {"name": "Shelf", "screens": [{
    "name": "Book Shelf", "story_keys": [_BROWSE], "step_keys": [_WHEN],
    "regions": [{"name": "Books", "controls": [{"name": "Open", "control_type": "button", "step_states": _LONE_STATES}]}],
}]}


def _fields_alone(graph: Graph) -> list:
    ux = graph.practices.named("ux").reading.in_graph
    return [ux.nodes(kind)[0].get_fact("steps_served_alone") for kind in ("Screen", "Control")]


with description("a UX map whose screen and control still serve steps alone, read into the graph") as self:
    with before.all:
        self._folder = SPEC_FOLDERS.temporary()
        root = Path(self._folder.name).resolve()
        _write(root, ".context/story-map.md", _STORY_MAP)
        _write(root, _STORY_FILE, _SCENARIOS)
        _write(root, "ux/ux.json", json.dumps(_ALONE_MAP, indent=2) + "\n")
        graph = _graph_of(root)
        self.followed = json.loads(UxGraphSlice(graph).ux_map_of("ux.json").save())["screens"][0]
        _write(root, "ux/ux.json", UxGraphSlice(graph).text_of("ux.json"))
        self.again = _fields_alone(_graph_of(root))

    with after.all:
        self._folder.cleanup()

    with it("should write the screen's field back as it was, from the map the graph is followed into"):
        expect(self.followed["step_keys"]).to(equal([_WHEN]))

    with it("should write the control's mapping back as it was"):
        expect(self.followed["regions"][0]["controls"][0]["step_states"]).to(equal(_LONE_STATES))

    with it("should keep both fields on their nodes once the map is kept as the graph's slice and read again"):
        expect(self.again).to(equal([{"step_keys": [_WHEN]}, {"step_states": _LONE_STATES}]))
