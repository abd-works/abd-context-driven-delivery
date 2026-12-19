"""A node's source as the graph's source view opens it: the folds of a markdown node's headings, as the graph keeps them on
the File node of its file (*DocumentFiles*), so the source view folds by them instead of searching the text for headings
itself."""

import shutil
from pathlib import Path
from types import SimpleNamespace

from expects import equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.graph.edge import Edge, EdgeType
from harness.graph.explorer import NodeSource
from harness.graph.graph import Graph, Node, PathHeldTwiceError, PracticeNotOpenError
from harness.graph.lines_reached import ReachedOn
from harness.graph.location import Location
from harness.graph.saved_graph import NodeIdentity
from harness.installation.data_class import data_of
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, SHARED_FILE, TWO_STORIES, BoardsProject
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.throwaway_project import OPEN_PROJECTS

# Seed: a story map Stories reads: the epic on line 3 holds a code block with a line that reads as a heading, and the
# sub-epic on line 9.
STORY_MAP = "board/.context/story-map.md"
STORY_MAP_TEXT = "# Story Map — Board\n\n# (E) Move Work On Board\n\n```\n# not a heading\n```\n\n## (E) Display Board\n\n### (S) Person --> Open Board\n"
CODE_TEXT = "# A comment, not a heading\ndef delete(self):\n    return None\n"


def source_of(file: str, text: str, start_line: int) -> NodeSource:
    source = SimpleNamespace(file=file, text=text, start_line=start_line, end_line=start_line + text.count("\n") - 1)
    return NodeSource(SimpleNamespace(node_id=file, name=file, type="Scenario", source=source))


with description("a node's source"):
    with context("that is the whole of a markdown file the graph reads"):
        with before.all:
            self.root = Path(SPEC_FOLDERS.made())
            (self.root / STORY_MAP).parent.mkdir(parents=True)
            (self.root / STORY_MAP).write_text(STORY_MAP_TEXT, encoding="utf-8")
            self.graph = Graph()
            self.graph.load_files(str(self.root), ["stories"], [STORY_MAP])

        with after.all:
            shutil.rmtree(self.root, ignore_errors=True)

        with it("should fold each heading over its section, numbered as the file's lines, the one in the code block left out"):
            folds = NodeSource(self.graph.practices.opened["stories"].reading.in_graph.file_node(STORY_MAP)).heading_folds
            expect([(fold.anchor, fold.start_line, fold.end_line) for fold in folds]).to(equal([("e-move-work-on-board", 3, 11), ("e-display-board", 9, 11)]))

    with context("whose lines are written in a file"):
        with before.all:
            self.root = Path(SPEC_FOLDERS.made())
            (self.root / STORY_MAP).parent.mkdir(parents=True)
            (self.root / STORY_MAP).write_text(STORY_MAP_TEXT, encoding="utf-8")
            self.graph = Graph()
            self.graph.load_files(str(self.root), ["stories"], [STORY_MAP])
            self.epic = next(node for node in self.graph.practices.opened["stories"].reading.in_graph.nodes() if node.name == "Move Work On Board")

        with after.all:
            shutil.rmtree(self.root, ignore_errors=True)

        with it("should name that file as the one it is written in"):
            expect(self.epic.written_files).to(equal([(self.root / STORY_MAP).resolve()]))

        # The Content Viewer shows a chosen epic, sub-epic or story as everything below its heading (review of card
        # c4f072ef9c9d): the graph answers that part, so the page neither slices the file nor matches a heading's text.
        with it("should answer an epic's whole part, from its heading up to the next as high, as its section's lines"):
            part = self.graph.source(self.epic.node_id).whole_part
            expect((part.start_line, part.end_line)).to(equal((3, 11)))

        with it("should answer the text of its whole part as the file holds it"):
            expect(self.graph.source(self.epic.node_id).whole_part.text).to(equal("\n".join(STORY_MAP_TEXT.split("\n")[2:11])))

        with it("should fold each heading of its whole part over its section"):
            folds = self.graph.source(self.epic.node_id).whole_part.heading_folds
            expect([(fold.anchor, fold.start_line, fold.end_line) for fold in folds]).to(equal([("e-move-work-on-board", 3, 11), ("e-display-board", 9, 11)]))

        with it("should answer no whole part for a story whose lines already run to its section's end"):
            story = next(node for node in self.graph.practices.opened["stories"].reading.in_graph.nodes() if node.name == "Open Board")
            expect(self.graph.source(story.node_id).whole_part).to(equal(None))

        # Card 17d7688e8ff0: a page follows a node it shows by the practice and path the change log names each node an
        # edit changed by, and reads it where a chat's rename or move put it, since its old id names it as it was.
        with context("read at its practice and path"):
            with it("should be the source of the node at that path"):
                expect(self.graph.source_at("stories", "move-work-on-board/display-board").node.name).to(equal("Display Board"))

            with it("should be the source of the practice's root at no path"):
                expect(self.graph.source_at("stories", "").node.node_id).to(equal(self.graph.practices.opened["stories"].reading.in_graph.root.node_id))

            with it("should be none at a path no node is at, as once the node was removed"):
                expect(self.graph.source_at("stories", "move-work-on-board/gone")).to(equal(None))

            # The judge of card 17d7688e8ff0, F4: none for a practice not open let a page take a node it shows for removed.
            with it("should be refused, naming the practice, for a practice the graph has not opened"):
                expect(lambda: self.graph.source_at("ddd", "move-work-on-board")).to(raise_error(PracticeNotOpenError, "the graph has not opened the practice 'ddd', so it cannot say what is at move-work-on-board"))

        # The judge of card 17d7688e8ff0, F4: two siblings of one name share one path, which duplicate_paths reports; none
        # there let a page take a node it shows for removed. The two are named apart only by case, as node_path_spec's
        # twins are: a sub-epic is recorded under the path of the epics above it, so two of one exact name are one node
        # (card e7d17b341253), and an empty one was another only while it was recorded at a folder of its own.
        with context("read at a path two siblings of one name share"):
            with before.all:
                self.twice_root = Path(SPEC_FOLDERS.made())
                (self.twice_root / STORY_MAP).parent.mkdir(parents=True)
                (self.twice_root / STORY_MAP).write_text(STORY_MAP_TEXT + "\n## (E) display board\n", encoding="utf-8")
                self.twice = Graph()
                self.twice.load_files(str(self.twice_root), ["stories"], [STORY_MAP])

            with after.all:
                shutil.rmtree(self.twice_root, ignore_errors=True)

            with it("should be refused, naming the path, as two nodes are there"):
                expect(lambda: self.twice.source_at("stories", "move-work-on-board/display-board")).to(raise_error(PathHeldTwiceError, "two stories nodes are at move-work-on-board/display-board, so the graph cannot say which one is meant: give each sibling a name of its own"))

        with context("that is read from a folder, as a module is"):
            with before.all:
                self.epic.place(Location("board", 1))

            with it("should name no file it is written in"):
                expect(self.epic.written_files).to(equal([]))

    with context("that is read from a code file, whose comments open with #"):
        with it("should fold no heading"):
            expect(source_of("space/kanban/ticket.py", CODE_TEXT, 1).heading_folds).to(equal([]))

        with it("should answer no whole part"):
            expect(source_of("space/kanban/ticket.py", CODE_TEXT, 1).whole_part).to(equal(None))


# Card 17d7688e8ff0: after a chat renamed an epic, graph.source answered the line it had read before the rename, so the
# Content Viewer showed the new name over the old heading. Each edit below is made by a chat on the board map, after
# the source of both stories was read once, as a page showing them reads it.
_OPEN, _CLOSE = "show-boards/open-boards/open-any-board", "show-boards/open-boards/close-any-board"
_CLOSED_EVERY = "show-boards/open-boards/close-every-board"


def _text_at(project, path: str) -> str:
    return project.call_from_chat("graph.source_at", practice="stories", path=path)["text"]


def _lines_of(project, story: str) -> str:
    """The lines of the board map the story called story is written on: its heading and the lines under it, up to the
    next heading, the blank lines at their end left out."""
    lines = project.text_of(MAP_FILE).splitlines()
    start = next(at for at, line in enumerate(lines) if line.startswith("### (S) Person --> ") and story in line)
    end = next((at for at in range(start + 1, len(lines)) if lines[at].startswith("#")), len(lines))
    return "\n".join(lines[start:end]).rstrip("\n")


with description("a node's source after a chat's edit of its file") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.project = BoardsProject({file: text for file, text in TWO_STORIES.items() if file != SHARED_FILE})
        self.read_before = (_text_at(self.project, _OPEN), _text_at(self.project, _CLOSE))

    with after.all:
        OPEN_PROJECTS.close_all()
        self.made.remove()

    with context("that renamed it"):
        with before.all:
            self.project.call_from_chat("story.rename", file=MAP_FILE, read_path=_CLOSE, name="Close Every Board")

        with it("should be its lines as the file now holds them, with its new name"):
            expect(_text_at(self.project, _CLOSED_EVERY)).to(equal(_lines_of(self.project, "Close Every Board")))

    with context("that described it"):
        with before.all:
            self.project.call_from_chat("story.edit_description", file=MAP_FILE, read_path=_CLOSED_EVERY, description="Closes the board shown.")

        with it("should be its lines as the file now holds them, with its description"):
            expect(_text_at(self.project, _CLOSED_EVERY)).to(equal(_lines_of(self.project, "Close Every Board")))

    with context("that moved it before its sibling"):
        with before.all:
            self.project.call_from_chat("story.move_before", file=MAP_FILE, read_path=_CLOSED_EVERY, other={"file": MAP_FILE, "read_path": _OPEN})

        with it("should be its lines where the file now holds them"):
            expect(_text_at(self.project, _CLOSED_EVERY)).to(equal(_lines_of(self.project, "Close Every Board")))

        with it("should leave its sibling's lines as the file now holds them"):
            expect(_text_at(self.project, _OPEN)).to(equal(_lines_of(self.project, "Open Any Board")))

    with context("that removed the sibling above it"):
        with before.all:
            self.project.call_from_chat("story.remove", file=MAP_FILE, read_path=_CLOSED_EVERY)

        with it("should be its lines as the file now holds them"):
            expect(_text_at(self.project, _OPEN)).to(equal(_lines_of(self.project, "Open Any Board")))


# Seed: Lamp.switch_on, in desk/lamp.py below the class Bulb on lines 1 to 3, calls Bulb.light on lines 14 and 15, and Lamp reaches the
# class Bulb on line 8, as the graph's invokes and dependsOn edges keep those lines (named_on).
BULB = SimpleNamespace(node_id="desk/lamp.py::Bulb", name="Bulb", type="OoadClass", source=SimpleNamespace(file="desk/lamp.py", start_line=1, end_line=3))
LIGHT = SimpleNamespace(node_id="desk/lamp.py::Bulb.light", name="light", type="Operation", source=SimpleNamespace(file="desk/lamp.py", start_line=2, end_line=3))
CODE = SimpleNamespace(key="clean_engineering")


def node_reaching(name: str, type: str, edges: dict[str, list]) -> SimpleNamespace:
    """A node of desk/lamp.py whose graph holds edges, by their kind, from it."""
    graph = SimpleNamespace(edges=SimpleNamespace(from_parent=lambda kind, parent: edges.get(kind, [])))
    source = SimpleNamespace(file="desk/lamp.py", text="", start_line=1, end_line=16)
    return SimpleNamespace(node_id=f"desk/lamp.py::{name}", name=name, type=type, source=source, graph=graph, practice=CODE)


def edge_to(kind: str, child: SimpleNamespace, lines: list[int]) -> SimpleNamespace:
    return SimpleNamespace(kind=kind, child=child, child_id=child.node_id, named_on=lines)


with description("a node's source that reaches other nodes"):
    with context("that is an operation calling another on two lines"):
        with it("should reach the operation it calls on each line its invokes edge keeps"):
            switch_on = NodeSource(node_reaching("Lamp.switch_on", "Operation", {"invokes": [edge_to("invokes", LIGHT, [14, 15])]}))
            expect([(reach.node_id, reach.kind, reach.line) for reach in switch_on.reaches]).to(equal([(LIGHT.node_id, "call", 14), (LIGHT.node_id, "call", 15)]))

    with context("that is a class reaching another class"):
        with it("should reach the class on each line its dependsOn edge keeps"):
            lamp = NodeSource(node_reaching("Lamp", "OoadClass", {"dependsOn": [edge_to("dependsOn", BULB, [8])]}))
            expect([(reach.node_id, reach.kind, reach.line) for reach in lamp.reaches]).to(equal([(BULB.node_id, "class", 8)]))

    with context("that is sent to a view"):
        with it("should send each reach as the edge it follows and the line it is on"):
            edge = Edge(EdgeType.from_kind("invokes", "relationship"), "desk/lamp.py::Lamp.switch_on", LIGHT.node_id, {"named_on": ["14"]})
            expect(data_of(ReachedOn(edge, 14))).to(equal({"edge": {"kind": "invokes", "display": "relationship", "parent": "desk/lamp.py::Lamp.switch_on", "child": LIGHT.node_id, "facts": {"named_on": ["14"]}}, "line": 14}))


# An increment of a thin slice, or a node a snapshot read with no file, has no source; a removal asks where it is
# written to keep the files that write it (card 6bc5dadbf0fb).
with description("a node read from no file"):
    with before.all:
        self.increment = Node(None, NodeIdentity(type="Increment", node_id="Maybe Later", name="Maybe Later"), None)

    with it("should be written at no place"):
        expect(self.increment.places).to(equal({}))

    with it("should name no file it was read from"):
        expect(self.increment.source_file).to(equal(""))

    with it("should be written in no language"):
        expect(self.increment.file_language).to(equal(None))

    with context("that is a module"):
        with it("should be written in the graph alone"):
            module = Node(None, NodeIdentity(type="Module", node_id="ordering", name="ordering"), None)
            expect(module.file_language).to(equal("graph"))


# Card c80f44153dd9: a UX map node read from ux.json was placed under 'graph', since UX finds its map by path and its
# JSON format named no extension it reads by, so places.get('json') found nothing.
with description("a node read from a file its practice finds by path, as UX finds its map at ux.json"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="node-source-spec-"))
        (self.root / "shop").mkdir()
        (self.root / "shop" / "ux.json").write_text('{"name": "Shop", "screens": [{"name": "Shelf"}]}', encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["ux"], ["shop/ux.json"])
        self.shelf = next(node for node in self.graph.practices.opened["ux"].reading.in_graph.nodes() if node.name == "Shelf")

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should be written in that file's format"):
        expect(list(self.shelf.places)).to(equal(["json"]))
