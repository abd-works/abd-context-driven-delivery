"""A UX map kept as the knowledge graph's slice, in a project whose scenarios are read from another folder than the
Stories practice's root, as pml-web keeps them: Stories' root is ``tests/.context`` and its scenarios fidelity reads
``tests``, while the session's graph names each node's file from the project's root. A link the map wrote naming its
step's file from the scenarios' folder is the node's own id with its file named from another folder Stories reads: it is
re-linked to the node with that id once its file is named from the project's root, never matched by its words or its
place, and no link to a file that is there is dropped. Writing the slice back keeps every link it read but those whose
story file is gone, and says so before the write.

The same holds for a link into any other practice, such as a Story Demo control's ``boundField`` edge to the domain
model's property, whose id names the domain model's file from the folder the graph that wrote it read DDD from: the
session's graph names it ``src/.context/domain-model.md``, a graph reading DDD at ``src/.context``, as pml-web's canvas
render does, names it ``domain-model.md``. A link written by one of them is re-linked to the same node when the other
reads the slice, so writing the slice back keeps one link, never a second copy under the other root's id.

A project whose ``.context/config.json`` names a practice's folder, as pml-web names ``tests`` for Stories, has its
links kept in one form: each names its node's file from that folder, whichever graph writes the slice, and a link in
the other form is read by its path and written back in that one."""

import json
import shutil
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import contain, equal, expect  # noqa: E402
from mamba import after, before, context, description, it  # noqa: E402

import cdd_guidance.practices  # noqa: E402, F401
from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice  # noqa: E402
from harness.graph.graph import Graph  # noqa: E402
from harness.graph.saved_graph import SAVED_SHAPE_VERSION  # noqa: E402
from space.session.sessions import Sessions  # noqa: E402
from space.session.spec_support.throwaway_project import ExampleHome  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402

_STORY_MAP = "# (E) Sell Books\n## (S) Customer --> Browse Book List\n"
_SCENARIOS_ROOT = "tests"
# The story file named from the Stories folder, as the map's links name it, and from the project's root, as
# the graph names it.
_STORY_FILE = "story_tests/sell-books/browse-book-list/browse_book_list_story.test.md"
_GONE_FILE = "story_tests/sell-books/gone/gone_story.test.md"
_SCENARIOS = (
    "# Story: Browse Book List\n\n#### Scenario: List every book\n\n"
    "*Given* a Customer\n*When* the Customer opens the book list\n*Then* every book is listed\n"
)
_UX_FILE = "ux/ux.json"
_MAP_ID = "ux:UxMap:ux.json:Shelf"
_SCREEN_ID = "ux:Screen:ux.json:book-shelf"
_INTERACTION_ID = "ux:Interaction:ux.json:book-shelf.open the list"
_SESSION = {
    "name": "main",
    "practices": {
        "stories": {"enabled": True, "fidelities": {"scenarios": {"formats": ["markdown"]}}},
        "ux": {"enabled": True},
        **{key: {"enabled": False} for key in ("bdd", "ddd", "clean_engineering")},
    },
}


def _write(root: Path, relative: str, text: str) -> None:
    (root / relative).parent.mkdir(parents=True, exist_ok=True)
    (root / relative).write_text(text, encoding="utf-8")


def _read_again(session):
    session.session_graph.current(None)
    return session.graph


def _slice(story_id: str, when_ids: list[str], then_ids: list[str]) -> dict:
    """The map's slice as an older read wrote it: its story and the steps its screen's interaction pairs named from
    Stories' own folders, no step keeping the identity fact."""
    edges = [{"parent": _MAP_ID, "child": _SCREEN_ID, "kind": "screens", "order": 0, "display": "relationship"},
             {"parent": _SCREEN_ID, "child": story_id, "kind": "shows", "order": 0, "display": "relationship"},
             {"parent": _SCREEN_ID, "child": _INTERACTION_ID, "kind": "interactions", "order": 1, "display": "relationship"}]
    edges += [{"parent": _INTERACTION_ID, "child": step, "kind": kind, "order": 1, "display": "relationship"}
              for kind, steps in (("whenStep", when_ids), ("thenSteps", then_ids)) for step in steps]
    nodes = [{"node_id": _MAP_ID, "name": "Shelf", "type": "UxMap", "practice": "ux", "stage": "", "facts": {}},
             {"node_id": _SCREEN_ID, "name": "book-shelf", "type": "Screen", "practice": "ux", "stage": "",
              "facts": {"slug": "book-shelf", "state": {"page": "shelf"}}},
             {"node_id": _INTERACTION_ID, "name": "open the list", "type": "Interaction", "practice": "ux", "stage": "",
              "facts": {"state": {"page": "list"}}}]
    return {"version": SAVED_SHAPE_VERSION, "overlays": [], "practices": {"ux": {"source_root": "", "root_facts": {}, "nodes": nodes, "edges": edges}}}


def _paired_steps(written: dict) -> list[str]:
    return [edge["child"] for edge in written["practices"]["ux"]["edges"] if edge["kind"] in ("whenStep", "thenSteps")]


def _story_links(written: dict) -> list[str]:
    """Each link of the written slice into Stories, sorted."""
    return sorted(edge["child"] for edge in written["practices"]["ux"]["edges"] if edge["child"].startswith("stories:"))


def _children(graph, kind: str, parent: str = _SCREEN_ID) -> list[str]:
    return [edge.child.node_id for edge in graph.edges.from_parent(kind, graph.node(parent))]


# A project whose domain model is read from src/.context, as pml-web keeps it, and a Story Demo control of its UX map
# that shows the property Book.title, its bound property a link to the class's heading.
_DOMAIN_ROOT = "src/.context"
_DOMAIN_FILE = "domain-model.md"
_DOMAIN_MODEL = (
    "# Domain Model — Bookshop\n\n## Catalog | custom\n\n### Book\n\n"
    "#### Book <<Aggregate Root>> <<Entity>>\n\n------\n+ title: str\n----\n+ rename(title: str): Book\n"
)
_BOOK_TITLE = f"[title](../{_DOMAIN_ROOT}/{_DOMAIN_FILE}#book-aggregate-root-entity)"
_REGION_ID = "ux:Region:ux.json:book-shelf.Books"
_CONTROL_ID = "ux:StoryDemoControl:ux.json:book-shelf.Books.Titles"
_DDD_SESSION = {
    "name": "main",
    "practices": {
        "ddd": {"enabled": True},
        "ux": {"enabled": True},
        **{key: {"enabled": False} for key in ("stories", "bdd", "clean_engineering")},
    },
}
# The roots a script reads the practices from, each at its own folder, as pml-web's canvas render does.
_OWN_ROOTS = {"ddd": _DOMAIN_ROOT, "ux": "ux"}


def _bound_slice(property_id: str) -> dict:
    """The map's slice as another graph wrote it: a screen whose region holds the control Titles, bound to the property
    by property_id, the id that graph gave it."""
    edges = [{"parent": _MAP_ID, "child": _SCREEN_ID, "kind": "screens", "order": 0, "display": "relationship"},
             {"parent": _SCREEN_ID, "child": _REGION_ID, "kind": "regions", "order": 0, "display": "direct"},
             {"parent": _REGION_ID, "child": _CONTROL_ID, "kind": "controls", "order": 0, "display": "direct"},
             {"parent": _CONTROL_ID, "child": property_id, "kind": "boundField", "order": 7, "display": "relationship"}]
    nodes = [{"node_id": _MAP_ID, "name": "Shelf", "type": "UxMap", "practice": "ux", "stage": "", "facts": {}},
             {"node_id": _SCREEN_ID, "name": "book-shelf", "type": "Screen", "practice": "ux", "stage": "", "facts": {"slug": "book-shelf"}},
             {"node_id": _REGION_ID, "name": "Books", "type": "Region", "practice": "ux", "stage": "", "facts": {"area": "body"}},
             {"node_id": _CONTROL_ID, "name": "Titles", "type": "StoryDemoControl", "practice": "ux", "stage": "",
              "facts": {"control_type": "bound-list", "bound_field": "book.title", "bound_property": _BOOK_TITLE}}]
    return {"version": SAVED_SHAPE_VERSION, "overlays": [], "practices": {"ux": {"source_root": "", "root_facts": {}, "nodes": nodes, "edges": edges}}}


def _domain_project(session: dict | None) -> Path:
    project = Path(SPEC_FOLDERS.made(prefix="slice-reroot-")).resolve()
    (project / ".git").mkdir()
    if session is not None:
        _write(project, ".context/config.json", json.dumps({"practice_folders": {"ddd": _DOMAIN_ROOT}}))
        _write(project, ".sessions/main/session.json", json.dumps(session))
    _write(project, f"{_DOMAIN_ROOT}/{_DOMAIN_FILE}", _DOMAIN_MODEL)
    _write(project, _UX_FILE, json.dumps(_bound_slice("ux:none"), indent=2))
    return project


def _title_of(graph) -> str:
    return next(node.node_id for node in graph.practices.named("ddd").reading.in_graph.nodes("Property") if node.name == "title")


def _bound_ids(written: dict) -> list[str]:
    return [edge["child"] for edge in written["practices"]["ux"]["edges"] if edge["kind"] == "boundField"]


def _own_roots_graph(project: Path) -> Graph:
    graph = Graph()
    graph.load_working_copy(str(project), _OWN_ROOTS, force=True)
    return graph


with description("a UX map kept as the graph's slice") as self:
    with context("in a project whose Stories folder is below its top, its map's links named from that folder"):
        with before.all:
            self.home = ExampleHome()
            self.project = Path(SPEC_FOLDERS.made(prefix="slice-links-")).resolve()
            (self.project / ".git").mkdir()
            _write(self.project, ".context/config.json", json.dumps({"practice_folders": {"stories": _SCENARIOS_ROOT}}))
            _write(self.project, ".sessions/main/session.json", json.dumps(_SESSION))
            _write(self.project, "tests/.context/story-map.md", _STORY_MAP)
            _write(self.project, f"{_SCENARIOS_ROOT}/{_STORY_FILE}", _SCENARIOS)
            session = Sessions(self.project).current()
            graph = _read_again(session)
            stories = graph.practices.named("stories").reading.in_graph
            steps = [node for node in stories.nodes() if node.type in ("Given", "When", "Then")]
            self.story = next(node.node_id for node in stories.nodes("Story"))
            self.when, self.then = (next(step.node_id for step in steps if step.type == kind) for kind in ("When", "Then"))
            # Named from the Stories folder, as a read of the practice from its own folder named them.
            self.old_when = self.when.replace(f":{_SCENARIOS_ROOT}/{_STORY_FILE}:", f":{_STORY_FILE}:")
            self.old_then = self.then.replace(f":{_SCENARIOS_ROOT}/{_STORY_FILE}:", f":{_STORY_FILE}:")
            self.old_story = self.story.replace(":tests/.context/story-map.md:", ":.context/story-map.md:")
            self.gone = self.old_when.replace(_STORY_FILE, _GONE_FILE)
            # The When's id with another checksum: the words of a step the file no longer holds, which no re-rooting matches.
            self.reworded = self.old_when.rsplit(":", 1)[0] + ":1"
            _write(self.project, _UX_FILE, json.dumps(_slice(self.old_story, [self.old_when, self.gone, self.reworded], [self.old_then]), indent=2))
            self.graph = _read_again(session)
            self.links = UxGraphSlice(self.graph).links_of(_UX_FILE)
            self.read_text = (self.project / _UX_FILE).read_text(encoding="utf-8")
            self.lost = UxGraphSlice(self.graph).links_lost(_UX_FILE, self.read_text)
            self.again = UxGraphSlice(self.graph).of_file(_UX_FILE)

        with after.all:
            shutil.rmtree(self.project, ignore_errors=True)
            self.home.close()

        with it("should drop no link to a step whose file is there"):
            expect(self.links.dropped).to(equal([self.gone]))

        with it("should re-link each step the interaction pairs to the node with its own id, its file named from the project's root"):
            expect((_children(self.graph, "whenStep", _INTERACTION_ID), _children(self.graph, "thenSteps", _INTERACTION_ID))).to(
                equal(([self.when], [self.then])))

        with it("should re-link the story the map shows, its file named from the Stories root"):
            expect(_children(self.graph, "shows")).to(equal([self.story]))

        with it("should record each re-linked node from its old id to its new one"):
            expect(sorted(self.links.relinked)).to(equal(sorted([(self.old_story, self.story), (self.old_when, self.when), (self.old_then, self.then)])))

        with it("should name the old and the new id in a warning"):
            expect(" ".join(self.links.warnings)).to(contain(self.old_when, self.when))

        with it("should keep stale a link whose re-rooted id names no node, never matched by its words or its place"):
            expect(self.links.stale).to(equal([self.reworded]))

        with it("should write back every link it read but the one whose story file is gone"):
            expect(_paired_steps(self.again)).to(equal(sorted([self.when, self.then, self.reworded])))

        with it("should say, before the map is written, how many links the write drops and the file of each"):
            expect(self.lost).to(equal([f"Writing {_UX_FILE} keeps 6 of the 7 links it holds: 1 dropped, its story's file deleted: {_GONE_FILE}."]))

    with context("in a project whose domain model is read from another folder than the one a link the map keeps names its file from"):
        with context("read by the session's graph, which names the domain model's file from the project's root"):
            with before.all:
                self.home = ExampleHome()
                self.project = _domain_project(_DDD_SESSION)
                session = Sessions(self.project).current()
                self.title = _title_of(_read_again(session))
                # The id a graph reading DDD at its own folder gave the property, as pml-web's canvas render wrote it.
                self.other = self.title.replace(f":{_DOMAIN_ROOT}/{_DOMAIN_FILE}:", f":{_DOMAIN_FILE}:")
                _write(self.project, _UX_FILE, json.dumps(_bound_slice(self.other), indent=2))
                self.graph = _read_again(session)
                self.links = UxGraphSlice(self.graph).links_of(_UX_FILE)

            with after.all:
                shutil.rmtree(self.project, ignore_errors=True)
                self.home.close()

            with it("should name the property's file from the project's root"):
                expect(self.title).not_to(equal(self.other))

            with it("should link the control to the property once, under the id this graph gives it"):
                expect(_children(self.graph, "boundField", _CONTROL_ID)).to(equal([self.title]))

            with it("should record the link re-linked from the other graph's id, keeping none stale"):
                expect((self.links.relinked, self.links.stale)).to(equal(([(self.other, self.title)], [])))

            with it("should write back one link to the property"):
                expect(_bound_ids(UxGraphSlice(self.graph).of_file(_UX_FILE))).to(equal([self.title]))

        with context("read by a graph that reads the domain model at its own folder, as a canvas render script does"):
            with before.all:
                self.home = ExampleHome()
                self.project = _domain_project(None)
                self.title = _title_of(_own_roots_graph(self.project))
                # The id the session's graph gave the property, as a node tool's write through it wrote it.
                self.other = self.title.replace(f":{_DOMAIN_FILE}:", f":{_DOMAIN_ROOT}/{_DOMAIN_FILE}:")
                _write(self.project, _UX_FILE, json.dumps(_bound_slice(self.other), indent=2))
                self.graph = _own_roots_graph(self.project)
                self.links = UxGraphSlice(self.graph).links_of("ux.json")

            with after.all:
                shutil.rmtree(self.project, ignore_errors=True)
                self.home.close()

            with it("should name the property's file from the domain model's own folder"):
                expect(self.title).not_to(equal(self.other))

            with it("should link the control to the property once, under the id this graph gives it"):
                expect(_children(self.graph, "boundField", _CONTROL_ID)).to(equal([self.title]))

            with it("should record the link re-linked from the other graph's id, keeping none stale"):
                expect((self.links.relinked, self.links.stale)).to(equal(([(self.other, self.title)], [])))

            with it("should write back one link to the property"):
                expect(_bound_ids(UxGraphSlice(self.graph).of_file("ux.json"))).to(equal([self.title]))

    with context("in a project whose config names the Stories practice's folder, as pml-web's names tests"):
        with before.all:
            self.home = ExampleHome()
            self.project = Path(SPEC_FOLDERS.made(prefix="slice-form-")).resolve()
            (self.project / ".git").mkdir()
            _write(self.project, ".context/config.json", json.dumps({"practice_folders": {"stories": _SCENARIOS_ROOT}}))
            _write(self.project, ".sessions/main/session.json", json.dumps(_SESSION))
            _write(self.project, "tests/.context/story-map.md", _STORY_MAP)
            _write(self.project, f"{_SCENARIOS_ROOT}/{_STORY_FILE}", _SCENARIOS)
            self.session = Sessions(self.project).current()
            graph = _read_again(self.session)
            stories = graph.practices.named("stories").reading.in_graph
            self.story = next(node.node_id for node in stories.nodes("Story"))
            self.when, self.then = (next(node.node_id for node in stories.nodes(kind)) for kind in ("When", "Then"))
            # Each link with its file named from the Stories practice's folder, tests, as the slice keeps it.
            self.kept = [self.story.replace(":tests/.context/", ":.context/"),
                         *(step.replace(f":{_SCENARIOS_ROOT}/{_STORY_FILE}:", f":{_STORY_FILE}:") for step in (self.when, self.then))]

        with after.all:
            shutil.rmtree(self.project, ignore_errors=True)
            self.home.close()

        with context("read by the session's graph, which names each file from the project's root"):
            with context("with links named from the Stories practice's folder"):
                with before.all:
                    _write(self.project, _UX_FILE, json.dumps(_slice(self.kept[0], [self.kept[1]], [self.kept[2]]), indent=2))
                    self.graph = _read_again(self.session)
                    self.links = UxGraphSlice(self.graph).links_of(_UX_FILE)
                    self.written = UxGraphSlice(self.graph).of_file(_UX_FILE)

                with it("should link the screen and its interaction to the nodes this graph holds"):
                    expect((_children(self.graph, "shows"), _children(self.graph, "whenStep", _INTERACTION_ID), _children(self.graph, "thenSteps", _INTERACTION_ID))).to(
                        equal(([self.story], [self.when], [self.then])))

                with it("should settle nothing, since each link is in the form the slice keeps"):
                    expect((self.links.relinked, self.links.stale, self.links.dropped)).to(equal(([], [], [])))

                with it("should write each link back with its file named from the Stories practice's folder"):
                    expect(_story_links(self.written)).to(equal(sorted(self.kept)))

            with context("with links an earlier write named from the project's root"):
                with before.all:
                    _write(self.project, _UX_FILE, json.dumps(_slice(self.story, [self.when], [self.then]), indent=2))
                    self.graph = _read_again(self.session)
                    self.written = UxGraphSlice(self.graph).of_file(_UX_FILE)

                with it("should write each link back with its file named from the Stories practice's folder"):
                    expect(_story_links(self.written)).to(equal(sorted(self.kept)))

        with context("read by a graph that reads Stories at its folder, as a canvas render script does"):
            with context("with links an earlier write named from the project's root"):
                with before.all:
                    _write(self.project, _UX_FILE, json.dumps(_slice(self.story, [self.when], [self.then]), indent=2))
                    self.graph = Graph()
                    self.graph.load_working_copy(str(self.project), {"stories": _SCENARIOS_ROOT, "ux": "ux"}, force=True)
                    self.links = UxGraphSlice(self.graph).links_of("ux.json")
                    self.written = UxGraphSlice(self.graph).of_file("ux.json")

                with it("should re-link each to the node with its own id, its file named from the Stories practice's folder"):
                    expect(sorted(new for _, new in self.links.relinked)).to(equal(sorted(self.kept)))

                with it("should write each link back with its file named from the Stories practice's folder"):
                    expect(_story_links(self.written)).to(equal(sorted(self.kept)))
