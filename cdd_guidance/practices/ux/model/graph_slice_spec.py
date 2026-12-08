"""A UX map kept as the knowledge graph's slice, read again after the scenarios it links were changed: a reworded step
keeps its showsSteps link, matched by its path, its scenario's and its place there, never by its words; a link nothing
matches, such as one to a step moved by hand to another place, is kept and reported stale under its old id; a link to a
story whose file is deleted is dropped and named. No link leaves ux.json without the reading saying so."""

import json
import sys
import tempfile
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

_STORY_MAP = "# (E) Sell Books\n## (S) Customer --> Browse Book List\n"
_STORY_FILE = "story_tests/sell-books/browse-book-list/browse_book_list_story.test.md"
_GONE_FILE = "story_tests/sell-books/gone/gone_story.test.md"
_SCENARIOS = (
    "# Story: Browse Book List\n\n#### Scenario: List every book\n\n"
    "*Given* a Customer\n*When* the Customer opens the book list\n*Then* every book is listed\n"
)
# The When reworded in its place; a When written after it, at the Then's place, which moves the Then down a place; the
# Then reworded.
_REWORDED = (
    "# Story: Browse Book List\n\n#### Scenario: List every book\n\n"
    "*Given* a Customer\n*When* the Customer opens the shelf\n*When* the Customer sorts the books by title\n"
    "*Then* all the books are listed\n"
)
_KEY = "Browse Book List › List every book › "
_BROWSE_PATH = "sell-books/browse-book-list"
_BROWSE = f"[Browse Book List](#{_BROWSE_PATH})"


_PLACES = {"the Customer opens the book list": 2, "every book is listed": 3}


def _step_link(words: str) -> str:
    """The link a map writes to the step of List every book with words: to its scenario's path and the step's place
    there, as the scenarios first write it (*_PLACES*)."""
    return f"[{_KEY}{words}](#{_BROWSE_PATH}/list-every-book/step-{_PLACES[words]})"


_UX_MAP = {"name": "Shelf", "screens": [{
    "name": "Book Shelf", "story_keys": [_BROWSE], "state": {"page": "shelf"},
    "step_keys": [_step_link("the Customer opens the book list"), _step_link("every book is listed")],
    "step_states": [{"step": _step_link("the Customer opens the book list"), "state": {"page": "list"}}],
    "regions": [],
}]}


def _graph_of(root: Path) -> Graph:
    graph = Graph()
    graph.load_working_copy(str(root), {"stories": str(root), "ux": str(root / "ux")}, force=True)
    return graph


def _write(root: Path, relative: str, text: str) -> None:
    (root / relative).parent.mkdir(parents=True, exist_ok=True)
    (root / relative).write_text(text, encoding="utf-8")


def _step(graph: Graph, words: str):
    return next(node for node in graph.practices.named("stories").reading.in_graph.nodes() if node.name == words)


def _shows_steps(slice_: dict) -> list[dict]:
    return [edge for edge in slice_["practices"]["ux"]["edges"] if edge["kind"] == "showsSteps"]


with description("a UX map kept as the graph's slice, read again after the steps it shows were reworded") as self:
    with before.all:
        self._folder = tempfile.TemporaryDirectory()
        root = Path(self._folder.name).resolve()
        _write(root, ".context/story-map.md", _STORY_MAP)
        _write(root, _STORY_FILE, _SCENARIOS)
        _write(root, "ux/ux.json", json.dumps(_UX_MAP, indent=2) + "\n")
        before_graph = _graph_of(root)
        self.old_when = _step(before_graph, "when the Customer opens the book list").node_id
        self.old_then = _step(before_graph, "then every book is listed").node_id
        written = UxGraphSlice(before_graph).of_file("ux.json")
        when_edge = next(edge for edge in _shows_steps(written) if edge["child"] == self.old_when)
        # A link to a step of a story whose file is deleted since, and one to a step of a scenario no file holds now, each
        # keeping the state of the When's link but no path.
        self.gone = self.old_when.replace(_STORY_FILE, _GONE_FILE)
        self.stale = self.old_when.replace(":List every book:", ":List no book:")
        unplaced = dict(when_edge, facts={"state": when_edge["facts"]["state"]})
        written["practices"]["ux"]["edges"] += [dict(unplaced, child=self.gone), dict(unplaced, child=self.stale)]
        _write(root, "ux/ux.json", json.dumps(written, indent=2) + "\n")
        _write(root, _STORY_FILE, _REWORDED)
        self.graph = _graph_of(root)
        self.screen = next(node for node in self.graph.practices.named("ux").reading.in_graph.nodes("Screen"))
        self.when = _step(self.graph, "when the Customer opens the shelf")
        self.then = _step(self.graph, "then all the books are listed")
        self.sorts = _step(self.graph, "when the Customer sorts the books by title")
        self.again = UxGraphSlice(self.graph).of_file("ux.json")
        self.links = UxGraphSlice(self.graph).links_of("ux.json")

    with after.all:
        self._folder.cleanup()

    with it("should link the step now at the place a moved step's path names, since a step is named by its place, never by its words"):
        expect((self.sorts in [edge.child for edge in self.graph.edges.from_parent("showsSteps", self.screen)],
                self.then in [edge.child for edge in self.graph.edges.from_parent("showsSteps", self.screen)])).to(equal((True, False)))

    with it("should keep the link of a step reworded at its place, matched by its path"):
        expect([edge.child for edge in self.graph.edges.from_parent("showsSteps", self.screen)]).to(contain(self.when))

    with it("should write the re-linked step under its new id, not its old id"):
        children = [edge["child"] for edge in _shows_steps(self.again)]
        expect((self.when.node_id in children, self.old_when in children)).to(equal((True, False)))

    with it("should keep a link nothing matches, under its old id and with its state"):
        kept = [edge for edge in _shows_steps(self.again) if edge["child"] == self.stale]
        expect([json.loads(edge["facts"]["state"][0]) for edge in kept]).to(equal([{"page": "list"}]))

    with it("should drop the link to a step of a deleted story"):
        expect([edge["child"] for edge in _shows_steps(self.again)]).not_to(contain(self.gone))

    with it("should report each re-linked step from its old id to its new one"):
        expect(sorted(self.links.relinked)).to(equal(sorted([(self.old_when, self.when.node_id), (self.old_then, self.sorts.node_id)])))

    with it("should report each link nothing matches as stale, by its old id"):
        expect(self.links.stale).to(equal([self.stale]))

    with it("should name the dropped link"):
        expect(self.links.dropped).to(equal([self.gone]))

    with it("should say each in a warning a person reads"):
        expect(" ".join(self.links.warnings)).to(contain(self.old_when, self.when.node_id, self.old_then, self.sorts.node_id, self.stale, self.gone))


# A Then written above the Then the map shows, which becomes an And with its words unchanged.
_HEADING_ABOVE = (
    "# Story: Browse Book List\n\n#### Scenario: List every book\n\n"
    "*Given* a Customer\n*When* the Customer opens the book list\n*Then* the list is headed Books\n*And* every book is listed\n"
)
_MOVED_FILE = "story_tests/sell-books/book-list/browse_book_list_story.test.md"
_THEN_STATE_MAP = {"name": "Shelf", "screens": [{
    "name": "Book Shelf", "story_keys": [_BROWSE],
    "step_keys": [_step_link("every book is listed")],
    "step_states": [{"step": _step_link("every book is listed"), "state": {"page": "list"}}],
    "regions": [],
}]}


def _slice_read_after(root: Path, change, scenarios: str = _SCENARIOS) -> Graph:
    """The graph read from root after change, made to the story files, once the map was written as the graph's slice
    of scenarios as they were, whose Then shows the list."""
    _write(root, ".context/story-map.md", _STORY_MAP)
    _write(root, _STORY_FILE, scenarios)
    _write(root, "ux/ux.json", json.dumps(_THEN_STATE_MAP, indent=2) + "\n")
    written = UxGraphSlice(_graph_of(root)).of_file("ux.json")
    _write(root, "ux/ux.json", json.dumps(written, indent=2) + "\n")
    change(root)
    return _graph_of(root)


def _move_story_file(root: Path) -> None:
    _write(root, _MOVED_FILE, (root / _STORY_FILE).read_text(encoding="utf-8"))
    (root / _STORY_FILE).unlink()


with description("a UX map kept as the graph's slice, read again after a step was written by hand above a step it shows") as self:
    with before.all:
        self._folder = tempfile.TemporaryDirectory()
        root = Path(self._folder.name).resolve()
        self.graph = _slice_read_after(root, lambda root: _write(root, _STORY_FILE, _HEADING_ABOVE))
        self.screen = next(node for node in self.graph.practices.named("ux").reading.in_graph.nodes("Screen"))
        self.shown = _step(self.graph, "and every book is listed")
        self.inserted = _step(self.graph, "then the list is headed Books")
        self.links = UxGraphSlice(self.graph).links_of("ux.json")

    with after.all:
        self._folder.cleanup()

    with it("should link the step now at the place its path names, since a step is named by its place, never by its words"):
        expect([edge.child for edge in self.graph.edges.from_parent("showsSteps", self.screen)]).to(equal([self.inserted]))

    with it("should name the re-link in a warning a person reads, so a person can move the link back to its step"):
        expect(" ".join(self.links.warnings)).to(contain(self.inserted.node_id))


with description("a UX map kept as the graph's slice, read again after the story file of a step it shows moved") as self:
    with before.all:
        self._folder = tempfile.TemporaryDirectory()
        root = Path(self._folder.name).resolve()
        self.graph = _slice_read_after(root, _move_story_file, _SCENARIOS)
        self.screen = next(node for node in self.graph.practices.named("ux").reading.in_graph.nodes("Screen"))
        self.shown = _step(self.graph, "then every book is listed")
        self.links = UxGraphSlice(self.graph).links_of("ux.json")

    with after.all:
        self._folder.cleanup()

    with it("should keep no state on the step in the file's new folder, which is at another path"):
        expect(ShownPlaces(self.graph).state_at(self.shown, self.screen)).to(equal(None))

    with it("should name the link to the moved file's step, which its old path no longer reaches"):
        expect(len(self.links.dropped) + len(self.links.stale)).to(equal(1))


# The scenarios with a line of description written under the story's heading, which leaves every node's id as it was.
_DESCRIBED = _SCENARIOS.replace("# Story: Browse Book List\n", "# Story: Browse Book List\n\nA Customer looks over the shelf.\n")


with description("a UX map kept as the graph's slice, after a refresh of the story file whose steps it shows") as self:
    with before.all:
        self._folder = tempfile.TemporaryDirectory()
        root = Path(self._folder.name).resolve()
        _write(root, ".context/story-map.md", _STORY_MAP)
        _write(root, _STORY_FILE, _SCENARIOS)
        _write(root, "ux/ux.json", json.dumps(_THEN_STATE_MAP, indent=2) + "\n")
        _write(root, "ux/ux.json", json.dumps(UxGraphSlice(_graph_of(root)).of_file("ux.json"), indent=2) + "\n")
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

    with it("should keep the screen's state at the step it shows, which the story canvas walks"):
        expect(ShownPlaces(self.graph).state_at(self.shown, self.screen)).to(equal({"page": "list"}))
